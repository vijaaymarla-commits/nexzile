"""Phase 3: Evidence-based evaluation modules for the three Q3 initiatives.

1. New onboarding flow (randomized experiment audit + post-launch check).
2. European 15% price increase (DiD comparison + price/volume decomposition).
3. Partner referral programme (duplicate/abuse audit + net contribution margin).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from .config import EUROPE_COUNTRY_TOKENS
from .stats_utils import (
    bootstrap_diff_means,
    chi_square_srm,
    did_ols_hc1,
    two_proportion_z_test,
)


def is_europe_country(value: object) -> bool:
    """Conservative Europe detector — ALWAYS confirm exact mapping against raw values."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return False
    return str(value).strip().lower() in EUROPE_COUNTRY_TOKENS


def audit_onboarding_experiment(
    experiment_df: pd.DataFrame,
    workspace_col: str,
    arm_col: str,
    outcome_converted_col: Optional[str] = None,
    outcome_retained_col: Optional[str] = None,
    country_col: Optional[str] = None,
    expected_split: Sequence[float] = (0.5, 0.5),
) -> Dict[str, object]:
    """Audit onboarding RCT validity (SRM, duplicates, crossover, countries) & outcomes."""
    dup_rows = int(experiment_df.duplicated(subset=[workspace_col]).sum())
    arm_counts_per_ws = experiment_df.groupby(workspace_col)[arm_col].nunique()
    crossover_ws = int((arm_counts_per_ws > 1).sum())

    # Deduplicate conservatively for arm counts while reporting contamination.
    dedup = experiment_df.drop_duplicates(subset=[workspace_col], keep="first").copy()
    arms = dedup[arm_col].astype(str).str.lower().str.strip()
    vc = arms.value_counts().sort_index()
    srm = None
    if len(vc) == len(expected_split) and len(vc) >= 2:
        srm = chi_square_srm(vc.tolist(), list(expected_split))

    countries = {}
    if country_col and country_col in dedup.columns:
        countries = {
            str(k): int(v)
            for k, v in dedup[country_col].value_counts(dropna=False).items()
        }

    tests: Dict[str, object] = {}
    arm_names = list(vc.index)
    if len(arm_names) == 2:
        a_name, b_name = arm_names[0], arm_names[1]
        mask_a = arms == a_name
        mask_b = arms == b_name
        if outcome_converted_col and outcome_converted_col in dedup.columns:
            ca = pd.to_numeric(dedup.loc[mask_a, outcome_converted_col], errors="coerce").dropna()
            cb = pd.to_numeric(dedup.loc[mask_b, outcome_converted_col], errors="coerce").dropna()
            if len(ca) > 0 and len(cb) > 0:
                tests["conversion"] = {
                    "arm_a": a_name,
                    "arm_b": b_name,
                    **two_proportion_z_test(int(ca.sum()), int(len(ca)), int(cb.sum()), int(len(cb))),
                }
        if outcome_retained_col and outcome_retained_col in dedup.columns:
            ra = pd.to_numeric(dedup.loc[mask_a, outcome_retained_col], errors="coerce").dropna()
            rb = pd.to_numeric(dedup.loc[mask_b, outcome_retained_col], errors="coerce").dropna()
            if len(ra) > 0 and len(rb) > 0:
                tests["retention_30d"] = {
                    "arm_a": a_name,
                    "arm_b": b_name,
                    **two_proportion_z_test(int(ra.sum()), int(len(ra)), int(rb.sum()), int(len(rb))),
                }

    return {
        "status": "computed",
        "total_rows": int(len(experiment_df)),
        "unique_workspaces": int(len(dedup)),
        "duplicate_assignment_rows": dup_rows,
        "crossover_workspaces": crossover_ws,
        "arm_counts": {str(k): int(v) for k, v in vc.items()},
        "countries": countries,
        "srm_check": srm,
        "outcome_tests": tests,
    }


def evaluate_europe_price_increase(
    panel_df: pd.DataFrame,
    revenue_col: str,
    country_col: str,
    date_col: str,
    launch_date: str,
) -> Dict[str, object]:
    """Compare Europe vs non-Europe pre/post price increase using 2x2 DiD with HC1 SEs."""
    df = panel_df.copy()
    df["_ts"] = pd.to_datetime(df[date_col], errors="coerce", utc=True)
    df["_rev"] = pd.to_numeric(df[revenue_col], errors="coerce").fillna(0.0)
    df = df.dropna(subset=["_ts"])
    cutoff = pd.Timestamp(launch_date, tz="UTC")
    df["_is_eu"] = df[country_col].map(is_europe_country).astype(int)
    df["_post"] = (df["_ts"] >= cutoff).astype(int)

    if df["_is_eu"].nunique() < 2 or df["_post"].nunique() < 2 or len(df) < 8:
        return {
            "status": "insufficient_variation",
            "n_obs": int(len(df)),
            "eu_groups": int(df["_is_eu"].nunique()),
            "time_periods": int(df["_post"].nunique()),
        }

    did = did_ols_hc1(df["_rev"].to_numpy(), df["_is_eu"].to_numpy(), df["_post"].to_numpy())
    cell_means = (
        df.groupby(["_is_eu", "_post"])["_rev"]
        .agg(["count", "mean", "sum"])
        .reset_index()
        .to_dict(orient="records")
    )
    return {
        "status": "computed",
        "launch_date_utc": launch_date,
        "cell_summary": cell_means,
        "did_hc1": did,
    }


def audit_referral_programme(
    referrals_df: pd.DataFrame,
    workspace_col: str,
    payout_col: str,
    revenue_col: Optional[str] = None,
    partner_col: Optional[str] = None,
    n_boot: int = 2000,
    seed: int = 20261229,
) -> Dict[str, object]:
    """Audit referral duplicates, partner payouts, and net contribution."""
    dup_ws_rows = int(referrals_df.duplicated(subset=[workspace_col]).sum())
    payouts = pd.to_numeric(referrals_df[payout_col], errors="coerce").fillna(0.0)
    total_payout = float(payouts.sum())
    dedup = referrals_df.drop_duplicates(subset=[workspace_col], keep="first").copy()
    dedup_payout = float(pd.to_numeric(dedup[payout_col], errors="coerce").fillna(0.0).sum())

    result: Dict[str, object] = {
        "status": "computed",
        "total_rows": int(len(referrals_df)),
        "unique_referred_workspaces": int(len(dedup)),
        "duplicate_referred_workspace_rows": dup_ws_rows,
        "total_payout_raw": round(total_payout, 2),
        "total_payout_dedup_ws": round(dedup_payout, 2),
        "duplicate_payout_exposure": round(total_payout - dedup_payout, 2),
    }

    if partner_col and partner_col in referrals_df.columns:
        top_partners = (
            referrals_df.assign(_pay=payouts)
            .groupby(partner_col)["_pay"]
            .agg(["count", "sum"])
            .sort_values("sum", ascending=False)
            .head(10)
            .reset_index()
            .to_dict(orient="records")
        )
        result["top_partners_by_payout"] = top_partners

    if revenue_col and revenue_col in dedup.columns:
        rev = pd.to_numeric(dedup[revenue_col], errors="coerce").fillna(0.0)
        pay = pd.to_numeric(dedup[payout_col], errors="coerce").fillna(0.0)
        net = rev - pay
        ci = bootstrap_diff_means(pay.to_numpy(), rev.to_numpy(), n_boot=n_boot, seed=seed)
        result["total_attributed_revenue"] = round(float(rev.sum()), 2)
        result["net_contribution_after_payout"] = round(float(net.sum()), 2)
        result["mean_net_per_workspace"] = round(float(net.mean()), 2)
        result["bootstrap_rev_minus_payout_per_ws"] = ci

    return result


def blocked_initiatives_summary() -> Dict[str, object]:
    """Honest blocked placeholder when raw datasets are not yet present."""
    pending = {
        "status": "blocked_missing_data",
        "recommendation": "DEFER — DO NOT CHANGE YET (insufficient evidence; raw data absent)",
        "confidence": "None (Blocked)",
        "reason": "Raw dataset files are not present in the repository.",
    }
    return {
        "onboarding_flow": {**pending, "next_check": "Audit experiment.csv SRM, country restriction, conversion, ARPU, and mature retention."},
        "europe_price_increase": {**pending, "next_check": "Run EU vs non-EU DiD pre/post 1 Sep; decompose price vs churn/downgrade/failed renewals."},
        "referral_programme": {**pending, "next_check": "Audit referrals.csv duplicates/self-referrals, payout drag, and channel-matched net LTV."},
    }
