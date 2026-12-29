"""Phase 2 (P0) repository, schema, and data-quality audit."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from .config import EXPECTED_ITEMS, RuntimeConfig
from .io_utils import (
    available_backends,
    list_event_files,
    memory_snapshot_mb,
    read_csv_safe,
    safe_parquet_schema_preview,
)


def inspect_expected_layout(cfg: RuntimeConfig) -> Dict[str, object]:
    """Check presence and size of every expected starter item from the brief."""
    items: List[Dict[str, object]] = []
    missing: List[str] = []
    for rel_path, kind in EXPECTED_ITEMS:
        full = cfg.repo_root / rel_path
        exists = full.is_dir() if kind == "dir" else full.is_file()
        size_bytes = None
        child_count = None
        if exists and kind == "file":
            size_bytes = int(full.stat().st_size)
        elif exists and kind == "dir":
            children = list(full.rglob("*"))
            child_count = sum(1 for c in children if c.is_file())
            size_bytes = int(sum(c.stat().st_size for c in children if c.is_file()))
        if not exists:
            missing.append(rel_path)
        items.append({
            "path": rel_path,
            "expected_kind": kind,
            "exists": exists,
            "size_bytes": size_bytes,
            "file_count": child_count,
        })

    return {
        "items": items,
        "missing_items": missing,
        "data_ready": len(
            [m for m in missing if m.startswith("data/") and m != "data/README.md"]
        ) == 0,
    }


def _profile_csv(path: Path) -> Dict[str, object]:
    """Lightweight schema, null-rate, duplicate, and date-bound audit for a CSV."""
    if not path.exists():
        return {"exists": False}
    df = read_csv_safe(path)
    exact_dups = int(df.duplicated().sum())
    null_rates = {
        col: round(float(df[col].isna().mean() * 100.0), 2)
        for col in df.columns
        if df[col].isna().any()
    }
    date_bounds: Dict[str, Dict[str, str]] = {}
    for col in df.columns:
        low = col.lower()
        if any(tok in low for tok in ("date", "_at", "time", "month", "period")):
            parsed = pd.to_datetime(df[col], errors="coerce", utc=True)
            valid = parsed.dropna()
            if not valid.empty:
                date_bounds[col] = {
                    "min": valid.min().isoformat(),
                    "max": valid.max().isoformat(),
                    "unparseable_rows": int(parsed.isna().sum() - df[col].isna().sum()),
                }
    return {
        "exists": True,
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "columns": [str(c) for c in df.columns],
        "dtypes": {str(k): str(v) for k, v in df.dtypes.items()},
        "exact_duplicate_rows": exact_dups,
        "columns_with_nulls_pct": null_rates,
        "date_bounds_utc": date_bounds,
    }


def run_audit(cfg: RuntimeConfig) -> Dict[str, object]:
    """Execute complete read-only P0 audit without modifying any raw file."""
    layout = inspect_expected_layout(cfg)
    backends = available_backends()
    csv_profiles = {}
    for name in (
        "subscriptions.csv",
        "payments.csv",
        "experiment.csv",
        "referrals.csv",
        "support_tickets.csv",
    ):
        csv_profiles[name] = _profile_csv(cfg.data_dir / name)

    event_files = list_event_files(cfg.data_dir / "events")
    return {
        "backends": backends,
        "memory_mb": memory_snapshot_mb(),
        "layout": layout,
        "workspaces_parquet": safe_parquet_schema_preview(cfg.data_dir / "workspaces.parquet"),
        "events_partition_count": len(event_files),
        "events_sample_files": [str(p.relative_to(cfg.repo_root)) for p in event_files[:10]],
        "csv_profiles": csv_profiles,
        "dashboard_files": [
            str(p.relative_to(cfg.repo_root))
            for p in sorted(cfg.dashboards_dir.rglob("*"))
            if p.is_file()
        ] if cfg.dashboards_dir.exists() else [],
        "script_files": [
            str(p.relative_to(cfg.repo_root))
            for p in sorted(cfg.scripts_dir.rglob("*"))
            if p.is_file()
        ] if cfg.scripts_dir.exists() else [],
    }
