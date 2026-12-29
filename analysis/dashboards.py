"""Phase 4: Dashboard query inspection and cohort-matched retention audit."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List

import pandas as pd

from .stats_utils import wilson_ci


_SQL_RISK_PATTERNS = {
    "inner_join": re.compile(r"\bINNER\s+JOIN\b", re.IGNORECASE),
    "distinct_missing_note": re.compile(r"\bJOIN\b", re.IGNORECASE),
    "current_date_leakage": re.compile(r"\b(CURRENT_DATE|NOW\(|GETDATE\()", re.IGNORECASE),
    "date_trunc": re.compile(r"\bDATE_TRUNC\b", re.IGNORECASE),
    "status_filter": re.compile(r"\bWHERE\b", re.IGNORECASE),
    "refund_mention": re.compile(r"refund|chargeback", re.IGNORECASE),
    "failed_mention": re.compile(r"fail|declin", re.IGNORECASE),
    "trial_mention": re.compile(r"trial|free", re.IGNORECASE),
}


def scan_dashboard_queries(dashboards_dir: Path) -> Dict[str, object]:
    """Read and flag methodological risk patterns in existing dashboard SQL/scripts."""
    if not dashboards_dir.exists():
        return {"status": "blocked_missing_dir", "files": []}

    findings: List[Dict[str, object]] = []
    for path in sorted(dashboards_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in (".sql", ".py", ".md", ".txt", ".json", ".yaml", ".yml"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        hits = {
            name: len(pattern.findall(text))
            for name, pattern in _SQL_RISK_PATTERNS.items()
        }
        findings.append({
            "file": str(path.name),
            "line_count": len(text.splitlines()),
            "pattern_hits": hits,
            "flags": [
                flag for flag, msg_cond in [
                    ("Possible survivorship / row drop via INNER JOIN", hits["inner_join"] > 0),
                    ("Possible moving cutoff / right-censoring via CURRENT_DATE/NOW()", hits["current_date_leakage"] > 0),
                    ("No refund/chargeback mention found", hits["refund_mention"] == 0 and path.suffix.lower() == ".sql"),
                ] if msg_cond
            ],
        })

    return {
        "status": "scanned" if findings else "empty_dir",
        "file_count": len(findings),
        "files": findings,
    }


def compute_mature_retention_30d(
    signups_df: pd.DataFrame,
    active_events_df: pd.DataFrame,
    workspace_col: str,
    signup_date_col: str,
    event_date_col: str,
    data_end_date: str,
    window_start_day: int = 28,
    window_end_day: int = 35,
) -> Dict[str, object]:
    """Compute right-censoring-safe 30-day cohort retention (mature workspaces only).

    Workspaces without a full `window_end_day` observation horizon before
    `data_end_date` are EXCLUDED from the denominator so late-Q3 cohorts cannot
    artificially distort the retention rate.
    """
    end_ts = pd.Timestamp(data_end_date, tz="UTC")
    ws = signups_df[[workspace_col, signup_date_col]].drop_duplicates(subset=[workspace_col]).copy()
    ws["_signup_ts"] = pd.to_datetime(ws[signup_date_col], errors="coerce", utc=True)
    ws = ws.dropna(subset=["_signup_ts"])

    eligible = ws[(end_ts - ws["_signup_ts"]).dt.days >= window_end_day].copy()
    immature_count = int(len(ws) - len(eligible))

    ev = active_events_df[[workspace_col, event_date_col]].copy()
    ev["_event_ts"] = pd.to_datetime(ev[event_date_col], errors="coerce", utc=True)
    ev = ev.dropna(subset=["_event_ts"])

    merged = ev.merge(eligible[[workspace_col, "_signup_ts"]], on=workspace_col, how="inner")
    merged["_day_offset"] = (merged["_event_ts"] - merged["_signup_ts"]).dt.days
    retained_ids = set(
        merged.loc[
            (merged["_day_offset"] >= window_start_day) & (merged["_day_offset"] <= window_end_day),
            workspace_col,
        ].tolist()
    )

    n_elig = int(len(eligible))
    n_ret = int(eligible[workspace_col].isin(retained_ids).sum())
    rate = (n_ret / n_elig) if n_elig > 0 else float("nan")
    ci_lo, ci_hi = wilson_ci(n_ret, n_elig) if n_elig > 0 else (float("nan"), float("nan"))

    return {
        "total_signups": int(len(ws)),
        "mature_eligible": n_elig,
        "excluded_immature": immature_count,
        "retained_count": n_ret,
        "retention_rate_pct": round(rate * 100.0, 2) if n_elig > 0 else None,
        "ci_95_low_pct": round(ci_lo * 100.0, 2) if n_elig > 0 else None,
        "ci_95_high_pct": round(ci_hi * 100.0, 2) if n_elig > 0 else None,
        "window_days": [window_start_day, window_end_day],
    }
