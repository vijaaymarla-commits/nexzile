"""Phase 2: Revenue reconciliation and Q2-to-Q3 additive Revenue Bridge builder.

Separates gross charges, failed payments, refunds/chargebacks, net cash collected,
and recognized monthly-equivalent revenue, guaranteeing that every bridge sums
EXACTLY to the observed total percentage-point change (with any residual shown
transparently as an 'Unexplained' bar — never forced to fit).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pandas as pd

from .config import BRIEF_HEADLINES
from .stats_utils import mix_rate_decomposition


@dataclass(frozen=True)
class BridgeItem:
    """A single bar in the Q2-to-Q3 percentage-point revenue bridge."""

    cause: str
    impact_pp: float
    range_low_pp: float
    range_high_pp: float
    confidence: str
    evidence: str
    methodology: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "cause": self.cause,
            "impact_pp": round(float(self.impact_pp), 4),
            "range_low_pp": round(float(self.range_low_pp), 4),
            "range_high_pp": round(float(self.range_high_pp), 4),
            "confidence": self.confidence,
            "evidence": self.evidence,
            "methodology": self.methodology,
        }


def build_exact_bridge(
    total_change_pp: float,
    items: List[BridgeItem],
    unexplained_label: str = "Unexplained remainder",
    unexplained_evidence: str = "Residual difference between observed total change and verified causal bars.",
    unexplained_confidence: str = "Low",
    unexplained_method: str = "total_change_pp - sum(explained_items)",
) -> Dict[str, object]:
    """Assemble an additive bridge that is guaranteed to sum to total_change_pp."""
    explained_sum = sum(item.impact_pp for item in items)
    residual = float(total_change_pp - explained_sum)
    final_items = list(items)
    if abs(residual) > 1e-9 or not items:
        final_items.append(
            BridgeItem(
                cause=unexplained_label,
                impact_pp=residual,
                range_low_pp=residual,
                range_high_pp=residual,
                confidence=unexplained_confidence,
                evidence=unexplained_evidence,
                methodology=unexplained_method,
            )
        )
    check_sum = sum(item.impact_pp for item in final_items)
    if abs(check_sum - total_change_pp) > 1e-6:
        raise AssertionError(
            f"Revenue bridge failed additivity invariant: sum={check_sum}, target={total_change_pp}"
        )
    return {
        "total_change_pp": round(float(total_change_pp), 4),
        "explained_sum_pp": round(float(explained_sum), 4),
        "unexplained_pp": round(float(residual), 4),
        "check_sum_pp": round(float(check_sum), 4),
        "bars": [item.to_dict() for item in final_items],
    }


def blocked_revenue_bridge() -> Dict[str, object]:
    """Honest placeholder bridge emitted ONLY when raw datasets are not present."""
    headline = BRIEF_HEADLINES["revenue_change_pct"]
    bridge = build_exact_bridge(
        total_change_pp=headline,
        items=[],
        unexplained_label="Unexplained / Blocked (raw data not yet supplied)",
        unexplained_evidence=(
            "Assessment brief reports Q3 revenue fell 6.0% vs Q2, but data/payments.csv, "
            "data/subscriptions.csv, and data/workspaces.parquet are absent. Zero figures "
            "have been fabricated."
        ),
        unexplained_confidence="None (Blocked)",
        unexplained_method="Entire brief-reported headline retained honestly as unexplained.",
    )
    return {
        "status": "blocked_missing_data",
        "revenue_metrics": None,
        "bridge": bridge,
    }


def summarize_payment_quarters(
    payments: pd.DataFrame,
    date_col: str,
    amount_col: str,
    status_col: Optional[str] = None,
    type_col: Optional[str] = None,
    q2_bounds: Optional[Tuple[str, str]] = None,
    q3_bounds: Optional[Tuple[str, str]] = None,
) -> Dict[str, object]:
    """Compute gross charges, failed payments, refunds, and net cash for Q2 vs Q3."""
    df = payments.copy()
    df["_ts"] = pd.to_datetime(df[date_col], errors="coerce", utc=True)
    df["_amt"] = pd.to_numeric(df[amount_col], errors="coerce").fillna(0.0)
    df = df.dropna(subset=["_ts"])

    if q2_bounds is None or q3_bounds is None:
        year = int(df["_ts"].dt.year.mode().iloc[0])
        q2_bounds = (f"{year}-04-01", f"{year}-07-01")
        q3_bounds = (f"{year}-07-01", f"{year}-10-01")

    q2_start, q2_end = pd.Timestamp(q2_bounds[0], tz="UTC"), pd.Timestamp(q2_bounds[1], tz="UTC")
    q3_start, q3_end = pd.Timestamp(q3_bounds[0], tz="UTC"), pd.Timestamp(q3_bounds[1], tz="UTC")

    def _agg_period(sub: pd.DataFrame) -> Dict[str, float]:
        if status_col and status_col in sub.columns:
            st = sub[status_col].astype(str).str.lower().str.strip()
        else:
            st = pd.Series("succeeded", index=sub.index)

        if type_col and type_col in sub.columns:
            tp = sub[type_col].astype(str).str.lower().str.strip()
        else:
            tp = pd.Series("charge", index=sub.index)

        is_refund = tp.str.contains("refund|chargeback|credit") | st.str.contains("refund|chargeback") | (sub["_amt"] < 0)
        is_failed = st.str.contains("fail|declin|error|unpaid") & ~is_refund
        is_charge_ok = ~is_refund & ~is_failed

        gross_charges = float(sub.loc[is_charge_ok, "_amt"].sum())
        failed_amount = float(sub.loc[is_failed, "_amt"].abs().sum())
        refund_amount = float(sub.loc[is_refund, "_amt"].abs().sum())
        net_cash = gross_charges - refund_amount
        attempts = int(len(sub.loc[is_charge_ok | is_failed]))
        failed_count = int(is_failed.sum())
        return {
            "gross_charges": round(gross_charges, 2),
            "refunds_and_chargebacks": round(refund_amount, 2),
            "failed_payment_amount": round(failed_amount, 2),
            "net_cash_collected": round(net_cash, 2),
            "charge_attempts": attempts,
            "failed_count": failed_count,
            "failed_rate_pct": round((failed_count / attempts * 100.0) if attempts else 0.0, 2),
        }

    q2_df = df[(df["_ts"] >= q2_start) & (df["_ts"] < q2_end)]
    q3_df = df[(df["_ts"] >= q3_start) & (df["_ts"] < q3_end)]
    q2_stats = _agg_period(q2_df)
    q3_stats = _agg_period(q3_df)

    q2_net = q2_stats["net_cash_collected"]
    q3_net = q3_stats["net_cash_collected"]
    net_change_pct = ((q3_net - q2_net) / q2_net * 100.0) if q2_net > 0 else float("nan")
    gross_change_pp = (
        (q3_stats["gross_charges"] - q2_stats["gross_charges"]) / q2_net * 100.0
        if q2_net > 0 else float("nan")
    )
    refund_change_pp = (
        -(q3_stats["refunds_and_chargebacks"] - q2_stats["refunds_and_chargebacks"]) / q2_net * 100.0
        if q2_net > 0 else float("nan")
    )

    items: List[BridgeItem] = []
    if q2_net > 0:
        items.append(
            BridgeItem(
                cause="Gross succeeded charges change (new, renewal, mix, price, failures)",
                impact_pp=gross_change_pp,
                range_low_pp=gross_change_pp,
                range_high_pp=gross_change_pp,
                confidence="High (accounting identity)",
                evidence=(
                    f"Gross succeeded charges moved from {q2_stats['gross_charges']:,.2f} (Q2) "
                    f"to {q3_stats['gross_charges']:,.2f} (Q3)."
                ),
                methodology="(Q3 gross succeeded - Q2 gross succeeded) / Q2 net cash collected.",
            )
        )
        items.append(
            BridgeItem(
                cause="Refunds & chargebacks change",
                impact_pp=refund_change_pp,
                range_low_pp=refund_change_pp,
                range_high_pp=refund_change_pp,
                confidence="High (accounting identity)",
                evidence=(
                    f"Refunds/chargebacks moved from {q2_stats['refunds_and_chargebacks']:,.2f} (Q2) "
                    f"to {q3_stats['refunds_and_chargebacks']:,.2f} (Q3)."
                ),
                methodology="-(Q3 refunds - Q2 refunds) / Q2 net cash collected.",
            )
        )

    bridge = (
        build_exact_bridge(
            total_change_pp=net_change_pct,
            items=items,
            unexplained_label="Rounding / unclassified residual",
        )
        if q2_net > 0 else blocked_revenue_bridge()["bridge"]
    )

    return {
        "status": "computed",
        "q2_bounds_utc": [q2_bounds[0], q2_bounds[1]],
        "q3_bounds_utc": [q3_bounds[0], q3_bounds[1]],
        "q2": q2_stats,
        "q3": q3_stats,
        "net_cash_change_pct": round(float(net_change_pct), 4),
        "bridge": bridge,
    }


def compute_segment_arpu_decomposition(
    q2_rows: pd.DataFrame,
    q3_rows: pd.DataFrame,
    segment_col: str,
    revenue_col: str,
    workspace_col: str,
) -> Dict[str, float]:
    """Run Kitagawa/Oaxaca Mix vs Rate decomposition across a chosen segment."""
    def _prep(df: pd.DataFrame) -> Tuple[Dict[str, float], Dict[str, float]]:
        grp = df.groupby(segment_col, dropna=False).agg(
            ws=(workspace_col, "nunique"),
            rev=(revenue_col, "sum"),
        )
        counts = {str(k): float(v) for k, v in grp["ws"].items()}
        arpu = {
            str(k): float(row["rev"] / row["ws"]) if row["ws"] > 0 else 0.0
            for k, row in grp.iterrows()
        }
        return counts, arpu

    c2, a2 = _prep(q2_rows)
    c3, a3 = _prep(q3_rows)
    return mix_rate_decomposition(c2, a2, c3, a3)
