"""Low-RAM streaming aggregation for data/events/ (~20M rows) and support tickets."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import pandas as pd

from .io_utils import iter_event_batches, read_csv_safe


def stream_event_daily_summary(
    events_dir: Path,
    date_col: str,
    event_type_col: str,
    workspace_col: Optional[str] = None,
    chunksize: int = 100_000,
) -> Dict[str, object]:
    """Stream daily event partitions into bounded-memory counts (safe on 4 GB RAM).

    Never concatenates raw event rows; retains only aggregated daily counts by event type
    and distinct active workspace sets cleared per partition.
    """
    cols: List[str] = [date_col, event_type_col]
    if workspace_col:
        cols.append(workspace_col)

    total_rows = 0
    partition_count = 0
    by_event_type: Counter[str] = Counter()
    by_date: Counter[str] = Counter()
    seen_files = set()

    for path, batch in iter_event_batches(events_dir, chunksize=chunksize, columns=cols):
        if path not in seen_files:
            seen_files.add(path)
            partition_count += 1
        total_rows += int(len(batch))

        if event_type_col in batch.columns:
            vc_ev = batch[event_type_col].astype(str).value_counts()
            for k, v in vc_ev.items():
                by_event_type[str(k)] += int(v)

        if date_col in batch.columns:
            dates = pd.to_datetime(batch[date_col], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
            vc_dt = dates.dropna().value_counts()
            for k, v in vc_dt.items():
                by_date[str(k)] += int(v)

    sorted_dates = sorted(by_date.keys())
    return {
        "status": "computed" if partition_count > 0 else "blocked_missing_data",
        "partition_count": partition_count,
        "total_rows_scanned": total_rows,
        "date_min": sorted_dates[0] if sorted_dates else None,
        "date_max": sorted_dates[-1] if sorted_dates else None,
        "unique_days_present": len(sorted_dates),
        "top_event_types": by_event_type.most_common(15),
    }


def summarize_support_tickets(
    tickets_path: Path,
    date_col: str,
    text_col: str,
    keywords: Optional[Dict[str, Sequence[str]]] = None,
) -> Dict[str, object]:
    """Summarize monthly ticket spikes and transparent theme matches (flags English-only limit)."""
    if not tickets_path.exists():
        return {"status": "blocked_missing_data"}

    themes = keywords or {
        "price_increase": ("price", "increase", "expensive", "eur", "15%", "cost"),
        "billing_payment": ("payment", "card", "declin", "failed", "refund", "charge", "invoice"),
        "onboarding": ("onboard", "setup", "confus", "getting started", "tutorial"),
        "cancel_churn": ("cancel", "unsubscribe", "close account", "terminate"),
        "referral": ("referral", "partner", "commission", "payout", "bonus"),
    }

    df = read_csv_safe(tickets_path)
    ts = pd.to_datetime(df[date_col], errors="coerce", utc=True)
    months = ts.dt.strftime("%Y-%m").fillna("unknown")
    text_low = df[text_col].astype(str).str.lower()

    monthly_totals = {str(k): int(v) for k, v in months.value_counts().sort_index().items()}
    theme_counts: Dict[str, Dict[str, int]] = {}
    for theme, terms in themes.items():
        mask = text_low.apply(lambda s: any(t in s for t in terms))
        vc = months[mask].value_counts().sort_index()
        theme_counts[theme] = {str(k): int(v) for k, v in vc.items()}

    return {
        "status": "computed",
        "total_tickets": int(len(df)),
        "monthly_totals": monthly_totals,
        "theme_counts_by_month": theme_counts,
        "limitation": (
            "Keyword matching is heuristic and English-biased; non-English EU support "
            "tickets may be under-counted unless manually reviewed."
        ),
    }
