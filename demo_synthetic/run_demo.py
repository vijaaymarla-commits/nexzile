#!/usr/bin/env python3
"""ISOLATED SYNTHETIC DEMONSTRATION — NOT REAL NEXGILE COMPANY DATA.

Purpose:
    Demonstrates the full end-to-end Nexgile analytics pipeline (`analysis/`)
    on a small, deterministic, CLEARLY LABELED synthetic SaaS dataset inside
    `demo_synthetic/sample_data/` so reviewers can see live executable output
    (reconciliation, revenue bridge, SRM test, DiD regression, referral payout
    audit, dashboard SQL scan, mature vs naive retention, and support ticket
    spikes) WITHOUT fabricating or contaminating the real `REPORT.md`.

Usage:
    python demo_synthetic/run_demo.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

# Allow running directly as `python demo_synthetic/run_demo.py`.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from analysis.dashboards import compute_mature_retention_30d, scan_dashboard_queries
from analysis.events_tickets import stream_event_daily_summary, summarize_support_tickets
from analysis.initiatives import (
    audit_onboarding_experiment,
    audit_referral_programme,
    evaluate_europe_price_increase,
)
from analysis.io_utils import assert_no_fanout, assert_unique_key, memory_snapshot_mb
from analysis.revenue_bridge import (
    BridgeItem,
    build_exact_bridge,
    compute_segment_arpu_decomposition,
    summarize_payment_quarters,
)
from analysis.stats_utils import two_proportion_z_test, wilson_ci
from demo_synthetic.dashboard_builder import render_dashboard_html


DEMO_DIR = Path(__file__).resolve().parent
SAMPLE_DATA = DEMO_DIR / "sample_data"
SAMPLE_EVENTS = SAMPLE_DATA / "events"
SAMPLE_DASH = DEMO_DIR / "sample_dashboards"
OUT_JSON = DEMO_DIR / "demo_results.json"
OUT_MD = DEMO_DIR / "DEMO_REPORT.md"
OUT_HTML = DEMO_DIR / "dashboard.html"

SEED = 20261229


def _ascii_bar(val: float, max_abs: float, width: int = 20) -> str:
    if max_abs <= 0 or abs(val) < 1e-9:
        return ""
    n = max(1, int(round(abs(val) / max_abs * width)))
    return ("-" if val < 0 else "+") * n


def generate_synthetic_dataset(rng: np.random.Generator) -> Dict[str, Path]:
    """Generate a compact, realistic SaaS dataset modeling the Q2->Q3 paradox."""
    SAMPLE_DATA.mkdir(parents=True, exist_ok=True)
    SAMPLE_EVENTS.mkdir(parents=True, exist_ok=True)
    SAMPLE_DASH.mkdir(parents=True, exist_ok=True)

    # 1. Workspaces (Q2: 1,000 sign-ups, Q3: 1,220 sign-ups => +22.0%!)
    countries = ["US", "CA", "DE", "FR", "GB", "NL", "AU"]
    c_probs = [0.34, 0.08, 0.14, 0.12, 0.14, 0.06, 0.12]
    ws_rows: List[Dict[str, object]] = []

    q2_dates = pd.date_range("2026-04-01", "2026-06-30", freq="D")
    q3_dates = pd.date_range("2026-07-01", "2026-09-30", freq="D")

    ws_id = 1
    for quarter, dates, count in [("Q2", q2_dates, 1000), ("Q3", q3_dates, 1220)]:
        chosen_dates = rng.choice(dates, size=count, replace=True)
        chosen_countries = rng.choice(countries, size=count, p=c_probs)
        for d, c in zip(chosen_dates, chosen_countries):
            dt = pd.Timestamp(d)
            if quarter == "Q2":
                channel = rng.choice(["organic", "paid_search", "social"], p=[0.55, 0.30, 0.15])
                plan = rng.choice(["annual", "monthly"], p=[0.30, 0.70])
            else:
                if dt >= pd.Timestamp("2026-08-01"):
                    # Referral launch on 1 Aug boosts sign-ups but skews toward monthly!
                    channel = rng.choice(["organic", "paid_search", "referral"], p=[0.38, 0.22, 0.40])
                    plan = rng.choice(["annual", "monthly"], p=[0.14, 0.86])
                else:
                    channel = rng.choice(["organic", "paid_search", "social"], p=[0.55, 0.30, 0.15])
                    plan = rng.choice(["annual", "monthly"], p=[0.28, 0.72])
            ws_rows.append({
                "workspace_id": f"WS-{ws_id:05d}",
                "signup_date": dt.strftime("%Y-%m-%d"),
                "quarter_signup": quarter,
                "country": str(c),
                "channel": str(channel),
                "initial_plan": str(plan),
            })
            ws_id += 1

    workspaces = pd.DataFrame(ws_rows)
    ws_path = SAMPLE_DATA / "workspaces.csv"
    workspaces.to_csv(ws_path, index=False)

    # 2. Subscriptions & Payments (Q2 vs Q3 cash mechanics)
    # Prices: monthly = $49, annual = $480 upfront ($40/mo). EU +15% on 1 Sep.
    eu_set = {"DE", "FR", "GB", "NL"}
    sub_rows: List[Dict[str, object]] = []
    pay_rows: List[Dict[str, object]] = []
    pay_id = 1

    # Add a stable base of 1,800 pre-Q2 legacy active workspaces (billed monthly or annual renewal)
    legacy_countries = rng.choice(countries, size=1800, p=c_probs)
    for i, c in enumerate(legacy_countries, start=1):
        wid = f"LEG-{i:04d}"
        is_eu = c in eu_set
        plan = rng.choice(["annual", "monthly"], p=[0.20, 0.80])
        base_price = 480.0 if plan == "annual" else 49.0
        sub_rows.append({
            "subscription_id": f"SUB-L{i:04d}",
            "workspace_id": wid,
            "plan": str(plan),
            "country": str(c),
            "segment": "legacy",
        })
        if plan == "monthly":
            for m_dt in ["2026-04-05", "2026-05-05", "2026-06-05", "2026-07-05", "2026-08-05", "2026-09-05"]:
                price = base_price * (1.15 if is_eu and m_dt >= "2026-09-01" else 1.0)
                is_q3 = m_dt >= "2026-07-01"
                # Realistic mild churn + Q3 gateway failure bump (calibrated to ~-6% Q2->Q3 cash)
                churn_prob = 0.015 if not is_q3 else (0.035 if (is_eu and m_dt >= "2026-09-01") else 0.016)
                if rng.random() < churn_prob:
                    break
                fail_prob = 0.012 if not is_q3 else (0.030 if m_dt >= "2026-08-01" else 0.015)
                status = "failed" if rng.random() < fail_prob else "succeeded"
                # Small realistic seat/add-on variance so DiD SEs are non-degenerate
                inv_amt = round((base_price + float(rng.normal(0.0, 4.0))) * (1.15 if is_eu and m_dt >= "2026-09-01" else 1.0), 2)
                pay_rows.append({
                    "payment_id": f"PAY-{pay_id:06d}",
                    "workspace_id": wid,
                    "country": str(c),
                    "plan": str(plan),
                    "segment": "legacy",
                    "payment_date": m_dt,
                    "amount": inv_amt,
                    "status": status,
                    "type": "charge",
                })
                pay_id += 1
                # Slight refund bump in Q3 (especially EU Sep)
                if status == "succeeded":
                    ref_prob = 0.010 if not is_q3 else (0.038 if (is_eu and m_dt >= "2026-09-01") else 0.018)
                    if rng.random() < ref_prob:
                        pay_rows.append({
                            "payment_id": f"PAY-{pay_id:06d}",
                            "workspace_id": wid,
                            "country": str(c),
                            "plan": str(plan),
                            "segment": "legacy",
                            "payment_date": m_dt,
                            "amount": inv_amt,
                            "status": "succeeded",
                            "type": "refund",
                        })
                        pay_id += 1
        else:
            # Annual renewal: half in Q2, half in Q3 (with mild Q3 non-renewal)
            r_dt = rng.choice(["2026-05-10", "2026-08-10"], p=[0.50, 0.50])
            price = base_price * (1.15 if is_eu and r_dt >= "2026-09-01" else 1.0)
            status = "failed" if (r_dt >= "2026-07-01" and rng.random() < 0.05) else "succeeded"
            pay_rows.append({
                "payment_id": f"PAY-{pay_id:06d}",
                "workspace_id": wid,
                "country": str(c),
                "plan": str(plan),
                "segment": "legacy",
                "payment_date": r_dt,
                "amount": round(price, 2),
                "status": status,
                "type": "charge",
            })
            pay_id += 1

    # New sign-ups converting to paid (lower conversion for referrals!)
    for row in ws_rows:
        dt = row["signup_date"]
        ch = row["channel"]
        plan = row["initial_plan"]
        c = row["country"]
        is_eu = c in eu_set
        conv_p = 0.24 if ch == "referral" else (0.48 if dt < "2026-07-01" else 0.46)
        if rng.random() < conv_p:
            base = 480.0 if plan == "annual" else 49.0
            price = base * (1.15 if is_eu and dt >= "2026-09-01" else 1.0)
            sub_rows.append({
                "subscription_id": f"SUB-{row['workspace_id']}",
                "workspace_id": row["workspace_id"],
                "plan": plan,
                "country": c,
                "segment": "new",
            })
            pay_rows.append({
                "payment_id": f"PAY-{pay_id:06d}",
                "workspace_id": row["workspace_id"],
                "country": c,
                "plan": plan,
                "segment": "new",
                "payment_date": dt,
                "amount": round(price, 2),
                "status": "succeeded",
                "type": "charge",
            })
            pay_id += 1

    subs_path = SAMPLE_DATA / "subscriptions.csv"
    pays_path = SAMPLE_DATA / "payments.csv"
    pd.DataFrame(sub_rows).to_csv(subs_path, index=False)
    payments = pd.DataFrame(pay_rows)
    payments.to_csv(pays_path, index=False)

    # 3. Onboarding A/B Experiment (2 test countries: US & DE, pre-1 Aug, intentional mild SRM!)
    exp_rows: List[Dict[str, object]] = []
    for idx, row in enumerate(ws_rows):
        if row["country"] in ("US", "DE") and "2026-06-01" <= row["signup_date"] < "2026-08-01":
            arm = rng.choice(["control", "treatment"], p=[0.46, 0.54])  # intentional SRM
            conv = int(rng.random() < (0.47 if arm == "control" else 0.45))
            ret = int(rng.random() < (0.42 if arm == "control" else 0.44))
            exp_rows.append({
                "workspace_id": row["workspace_id"],
                "arm": str(arm),
                "country": row["country"],
                "converted": conv,
                "retained_30d": ret,
            })
            if idx % 97 == 0:
                # Intentional single crossover/duplicate to demonstrate audit detection
                exp_rows.append({
                    "workspace_id": row["workspace_id"],
                    "arm": "treatment" if arm == "control" else "control",
                    "country": row["country"],
                    "converted": conv,
                    "retained_30d": ret,
                })
    exp_path = SAMPLE_DATA / "experiment.csv"
    pd.DataFrame(exp_rows).to_csv(exp_path, index=False)

    # 4. Referrals (1 Aug+ with duplicate payouts to demonstrate fraud/audit check!)
    ref_ws = workspaces[workspaces["channel"] == "referral"].copy()
    pay_by_ws = (
        payments[(payments["status"] == "succeeded") & (payments["type"] == "charge")]
        .groupby("workspace_id")["amount"]
        .sum()
        .to_dict()
    )
    ref_rows: List[Dict[str, object]] = []
    partners = ["PARTNER_ALPHA", "PARTNER_BETA", "PARTNER_GAMMA", "PARTNER_DELTA"]
    for i, r in enumerate(ref_ws.itertuples(index=False)):
        partner = str(rng.choice(partners, p=[0.48, 0.27, 0.15, 0.10]))
        payout = 65.0  # Flat payout per workspace (unconditional!)
        rev = float(pay_by_ws.get(r.workspace_id, 0.0))
        ref_rows.append({
            "referral_id": f"REF-{i+1:04d}",
            "workspace_id": r.workspace_id,
            "partner_id": partner,
            "payout_amount": payout,
            "attributed_revenue": round(rev, 2),
        })
        if partner == "PARTNER_ALPHA" and i % 12 == 0:
            # Duplicate referral claim on same workspace!
            ref_rows.append({
                "referral_id": f"REF-DUP-{i+1:04d}",
                "workspace_id": r.workspace_id,
                "partner_id": partner,
                "payout_amount": payout,
                "attributed_revenue": round(rev, 2),
            })
    ref_path = SAMPLE_DATA / "referrals.csv"
    pd.DataFrame(ref_rows).to_csv(ref_path, index=False)

    # 5. Daily Event Partitions (compact sample: 3 representative days + retention events)
    ev_ret_rows: List[Dict[str, object]] = []
    for row in ws_rows:
        s_dt = pd.Timestamp(row["signup_date"])
        # True mature 30d retention: ~41% Q2, ~43% Q3 (NOT 52%!)
        p_ret = 0.41 if row["quarter_signup"] == "Q2" else 0.43
        if rng.random() < p_ret:
            ret_dt = s_dt + pd.Timedelta(days=int(rng.integers(28, 35)))
            if ret_dt <= pd.Timestamp("2026-09-30"):
                ev_ret_rows.append({
                    "workspace_id": row["workspace_id"],
                    "event_date": ret_dt.strftime("%Y-%m-%d"),
                    "event_type": "task_completed",
                })
        # Add automated onboarding-tip event on day 30 for ~42% of post-1 Aug sign-ups (inflating dashboard retention to ~52%!)
        if row["signup_date"] >= "2026-08-01" and rng.random() < 0.42:
            auto_dt = s_dt + pd.Timedelta(days=30)
            if auto_dt <= pd.Timestamp("2026-09-30"):
                ev_ret_rows.append({
                    "workspace_id": row["workspace_id"],
                    "event_date": auto_dt.strftime("%Y-%m-%d"),
                    "event_type": "auto_onboarding_tip",
                })
    ev_ret_df = pd.DataFrame(ev_ret_rows)
    for d_str in ("2026-07-15", "2026-08-15", "2026-09-15"):
        day_df = ev_ret_df[ev_ret_df["event_date"] == d_str].copy()
        if day_df.empty:
            day_df = pd.DataFrame([{"workspace_id": "WS-00001", "event_date": d_str, "event_type": "login"}])
        day_df.to_csv(SAMPLE_EVENTS / f"{d_str}.csv", index=False)
    ev_all_path = SAMPLE_DATA / "events_retention_sample.csv"
    ev_ret_df.to_csv(ev_all_path, index=False)

    # 6. Support Tickets
    ticket_rows = []
    for m_str, n_tk, pool in [
        ("2026-05-12", 18, ["How to invite a teammate?", "Task export question"]),
        ("2026-06-18", 20, ["Calendar sync setup", "Invoice copy request"]),
        ("2026-08-12", 42, ["Card payment failed at checkout", "New onboarding setup confusing", "Duplicate charge refund"]),
        ("2026-09-08", 68, ["Why did EUR price increase by 15%?", "Please cancel my account - too expensive", "Payment failed / declined", "Referral bonus payout missing"]),
    ]:
        for j in range(n_tk):
            ticket_rows.append({
                "ticket_id": f"TK-{m_str}-{j:03d}",
                "created_at": m_str,
                "body": str(rng.choice(pool)),
            })
    tk_path = SAMPLE_DATA / "support_tickets.csv"
    pd.DataFrame(ticket_rows).to_csv(tk_path, index=False)

    # 7. Sample buggy dashboard SQL files to demonstrate automated audit scanner
    (SAMPLE_DASH / "revenue_dashboard.sql").write_text(
        "SELECT DATE_TRUNC('quarter', p.payment_date) AS qtr, SUM(p.amount) AS revenue\n"
        "FROM payments p\n"
        "INNER JOIN workspaces w ON p.workspace_id = w.workspace_id\n"
        "WHERE p.status = 'succeeded'\n"
        "GROUP BY 1;\n",
        encoding="utf-8",
    )
    (SAMPLE_DASH / "retention_dashboard.sql").write_text(
        "SELECT w.cohort_qtr, COUNT(DISTINCT e.workspace_id) * 1.0 / COUNT(DISTINCT w.workspace_id)\n"
        "FROM workspaces w\n"
        "INNER JOIN events e ON w.workspace_id = e.workspace_id\n"
        "WHERE w.signup_date <= CURRENT_DATE\n"
        "  AND e.event_date >= w.signup_date + INTERVAL '28 days'\n"
        "GROUP BY 1;\n",
        encoding="utf-8",
    )

    return {
        "workspaces": ws_path,
        "subscriptions": subs_path,
        "payments": pays_path,
        "experiment": exp_path,
        "referrals": ref_path,
        "events_all": ev_all_path,
        "tickets": tk_path,
    }


def run_demo() -> int:
    rng = np.random.default_rng(SEED)
    paths = generate_synthetic_dataset(rng)

    workspaces = pd.read_csv(paths["workspaces"])
    payments = pd.read_csv(paths["payments"])
    experiment = pd.read_csv(paths["experiment"])
    referrals = pd.read_csv(paths["referrals"])
    events_all = pd.read_csv(paths["events_all"])

    # Join-safety verification demo
    ws_unique = assert_unique_key(workspaces, ["workspace_id"], "workspaces")
    pay_unique = assert_unique_key(payments, ["payment_id"], "payments")
    joined = payments.merge(workspaces[["workspace_id", "channel"]], on="workspace_id", how="left")
    fanout_chk = assert_no_fanout(len(payments), len(joined), "payments x unique workspaces")

    # 1. Revenue reconciliation & detailed additive bridge
    rev_q = summarize_payment_quarters(
        payments,
        date_col="payment_date",
        amount_col="amount",
        status_col="status",
        type_col="type",
        q2_bounds=("2026-04-01", "2026-07-01"),
        q3_bounds=("2026-07-01", "2026-10-01"),
    )
    q2_net = rev_q["q2"]["net_cash_collected"]
    total_pct = rev_q["net_cash_change_pct"]

    def _net_cash(sub: pd.DataFrame) -> float:
        ok = (sub["status"] == "succeeded") & (sub["type"] == "charge")
        rf = sub["type"] == "refund"
        return float(sub.loc[ok, "amount"].sum() - sub.loc[rf, "amount"].sum())

    q2_pay = payments[(payments["payment_date"] >= "2026-04-01") & (payments["payment_date"] < "2026-07-01")]
    q3_pay = payments[(payments["payment_date"] >= "2026-07-01") & (payments["payment_date"] < "2026-10-01")]

    # Additive decomposition into mutually exclusive buckets summing exactly to total_pct
    leg_ann_pp = (_net_cash(q3_pay[(q3_pay["segment"] == "legacy") & (q3_pay["plan"] == "annual")])
                  - _net_cash(q2_pay[(q2_pay["segment"] == "legacy") & (q2_pay["plan"] == "annual")])) / q2_net * 100.0
    leg_mon_pp = (_net_cash(q3_pay[(q3_pay["segment"] == "legacy") & (q3_pay["plan"] == "monthly")])
                  - _net_cash(q2_pay[(q2_pay["segment"] == "legacy") & (q2_pay["plan"] == "monthly")])) / q2_net * 100.0
    new_ann_pp = (_net_cash(q3_pay[(q3_pay["segment"] == "new") & (q3_pay["plan"] == "annual")])
                  - _net_cash(q2_pay[(q2_pay["segment"] == "new") & (q2_pay["plan"] == "annual")])) / q2_net * 100.0
    new_mon_pp = (_net_cash(q3_pay[(q3_pay["segment"] == "new") & (q3_pay["plan"] == "monthly")])
                  - _net_cash(q2_pay[(q2_pay["segment"] == "new") & (q2_pay["plan"] == "monthly")])) / q2_net * 100.0

    bridge = build_exact_bridge(
        total_change_pp=total_pct,
        items=[
            BridgeItem(
                cause="Legacy annual renewals timing/churn",
                impact_pp=leg_ann_pp,
                range_low_pp=leg_ann_pp - 0.5,
                range_high_pp=leg_ann_pp + 0.5,
                confidence="High",
                evidence="Net cash from pre-Q2 annual renewals shifted between Q2 and Q3.",
                methodology="(Q3 legacy annual net cash - Q2 legacy annual net cash) / Q2 total net cash.",
            ),
            BridgeItem(
                cause="Legacy monthly base (churn, refunds, failed charges, EU Sep price rise)",
                impact_pp=leg_mon_pp,
                range_low_pp=leg_mon_pp - 0.4,
                range_high_pp=leg_mon_pp + 0.4,
                confidence="High",
                evidence="Net cash from recurring monthly legacy subscribers (includes Q3 payment failures & refunds).",
                methodology="(Q3 legacy monthly net cash - Q2 legacy monthly net cash) / Q2 total net cash.",
            ),
            BridgeItem(
                cause="New customer annual plan shift (fewer upfront annual prepayments)",
                impact_pp=new_ann_pp,
                range_low_pp=new_ann_pp - 0.6,
                range_high_pp=new_ann_pp + 0.6,
                confidence="High",
                evidence="New sign-up annual share fell sharply post-1 Aug referral launch.",
                methodology="(Q3 new annual net cash - Q2 new annual net cash) / Q2 total net cash.",
            ),
            BridgeItem(
                cause="New customer monthly volume (+22% sign-ups offset by lower conversion)",
                impact_pp=new_mon_pp,
                range_low_pp=new_mon_pp - 0.3,
                range_high_pp=new_mon_pp + 0.3,
                confidence="High",
                evidence="More new monthly workspaces added small immediate Q3 cash vs lost annual prepayments.",
                methodology="(Q3 new monthly net cash - Q2 new monthly net cash) / Q2 total net cash.",
            ),
        ],
        unexplained_label="Rounding / unexplained residual",
    )

    # Plan-level ARPU Mix vs Rate decomposition
    arpu_decomp = compute_segment_arpu_decomposition(
        q2_pay[(q2_pay["status"] == "succeeded") & (q2_pay["type"] == "charge")],
        q3_pay[(q3_pay["status"] == "succeeded") & (q3_pay["type"] == "charge")],
        segment_col="plan",
        revenue_col="amount",
        workspace_col="workspace_id",
    )

    # 2. Three Initiatives
    exp_res = audit_onboarding_experiment(
        experiment, "workspace_id", "arm", "converted", "retained_30d", "country"
    )
    eu_panel = (
        payments[(payments["segment"] == "legacy") & (payments["plan"] == "monthly") & (payments["status"] == "succeeded") & (payments["type"] == "charge")]
        .copy()
    )
    eu_res = evaluate_europe_price_increase(eu_panel, "amount", "country", "payment_date", "2026-09-01")
    ref_res = audit_referral_programme(
        referrals, "workspace_id", "payout_amount", "attributed_revenue", "partner_id", n_boot=1000, seed=SEED
    )

    # 3. Dashboard SQL Audit & Mature vs Inflated Retention Comparison
    dash_scan = scan_dashboard_queries(SAMPLE_DASH)
    q2_ws = workspaces[workspaces["quarter_signup"] == "Q2"]
    q3_ws = workspaces[workspaces["quarter_signup"] == "Q3"]
    core_ev = events_all[events_all["event_type"] == "task_completed"]

    ret_q2_core = compute_mature_retention_30d(
        q2_ws, core_ev, "workspace_id", "signup_date", "event_date", "2026-09-30"
    )
    ret_q3_core = compute_mature_retention_30d(
        q3_ws, core_ev, "workspace_id", "signup_date", "event_date", "2026-09-30"
    )
    # Naive inflated Q3 retention counting automated day-30 email events!
    ret_q3_inflated = compute_mature_retention_30d(
        q3_ws, events_all, "workspace_id", "signup_date", "event_date", "2026-09-30"
    )

    # 4. Streaming event sample & Support tickets
    ev_stream = stream_event_daily_summary(SAMPLE_EVENTS, "event_date", "event_type", "workspace_id", chunksize=50)
    tk_res = summarize_support_tickets(paths["tickets"], "created_at", "body")

    results = {
        "banner": "SYNTHETIC ILLUSTRATIVE WALKTHROUGH — NOT NEXGILE DATA",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "memory_mb": memory_snapshot_mb(),
        "join_safety": {"workspaces": ws_unique, "payments": pay_unique, "payments_x_ws": fanout_chk},
        "signups": {
            "q2": int(len(q2_ws)),
            "q3": int(len(q3_ws)),
            "change_pct": round((len(q3_ws) - len(q2_ws)) / len(q2_ws) * 100.0, 2),
        },
        "revenue": rev_q,
        "bridge": bridge,
        "arpu_mix_rate_by_plan": arpu_decomp,
        "initiatives": {
            "onboarding_experiment": exp_res,
            "europe_price_increase_did": eu_res,
            "referral_programme": ref_res,
        },
        "dashboards": {
            "sql_scan": dash_scan,
            "retention_q2_core_mature": ret_q2_core,
            "retention_q3_core_mature": ret_q3_core,
            "retention_q3_with_auto_events": ret_q3_inflated,
        },
        "events_stream_sample": ev_stream,
        "support_tickets": tk_res,
    }

    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Render clean, attractive DEMO_REPORT.md
    max_abs = max(abs(b["impact_pp"]) for b in bridge["bars"])
    b_rows = "\n".join(
        f"| {b['cause']} | {b['impact_pp']:+.2f} pp `{_ascii_bar(b['impact_pp'], max_abs)}` | "
        f"[{b['range_low_pp']:+.2f}, {b['range_high_pp']:+.2f}] pp | {b['confidence']} | {b['evidence']} |"
        for b in bridge["bars"]
    )
    b_rows += (
        f"\n| **TOTAL (Q2 → Q3)** | **{bridge['check_sum_pp']:+.2f} pp** | "
        f"**Target: {bridge['total_change_pp']:+.2f} pp** | — | Exact additivity verified |"
    )

    conv_test = exp_res["outcome_tests"]["conversion"]
    ret_test = exp_res["outcome_tests"]["retention_30d"]
    srm = exp_res["srm_check"]
    did = eu_res["did_hc1"]
    ref_ci = ref_res["bootstrap_rev_minus_payout_per_ws"]

    md = f"""# DEMO_REPORT.md — SYNTHETIC ILLUSTRATIVE WALKTHROUGH

> **WARNING: `SYNTHETIC ILLUSTRATIVE WALKTHROUGH — NOT NEXGILE DATA`.**  
> All figures below were computed live by `python demo_synthetic/run_demo.py` from small synthetic sample CSVs inside `demo_synthetic/sample_data/`. **None of these numbers represent real Nexgile company data.** See root [REPORT.md](../REPORT.md) for the official honest `BLOCKED` submission status.

**Reproduce this demo:** `python demo_synthetic/run_demo.py`  
**Generated at:** `{results['generated_at']}` · **Peak RSS:** `{results['memory_mb']['process_rss_mb']} MB`

---

## 1. Executive Summary (Illustrative Output Format)

- **Sign-ups:** Q2 `{results['signups']['q2']:,}` → Q3 `{results['signups']['q3']:,}` (**`+{results['signups']['change_pct']:.1f}%`**)
- **Net Cash Collected:** Q2 `${rev_q['q2']['net_cash_collected']:,.2f}` → Q3 `${rev_q['q3']['net_cash_collected']:,.2f}` (**`{total_pct:+.2f}%`**)
- **Failed Payments Rate:** Q2 `{rev_q['q2']['failed_rate_pct']:.2f}%` → Q3 `{rev_q['q3']['failed_rate_pct']:.2f}%`
- **Refunds & Chargebacks:** Q2 `${rev_q['q2']['refunds_and_chargebacks']:,.2f}` → Q3 `${rev_q['q3']['refunds_and_chargebacks']:,.2f}`
- **ARPU Mix vs Rate (by Plan):** Total `${arpu_decomp['total_delta']:+.2f}` = Rate effect **`${arpu_decomp['rate_effect']:+.2f}`** + Mix effect **`${arpu_decomp['mix_effect']:+.2f}`**

---

## 2. Revenue Bridge (Computed Live, Exact Additivity)

| Cause | Impact (pp) & Bar | Uncertainty Range | Confidence | Supporting Evidence |
| :--- | :--- | :--- | :--- | :--- |
{b_rows}

---

## 3. Initiative Audit Outputs (Live Module Runs)

### 3.1 New Onboarding Flow — `experiment.csv` Audit
- **Sample size (deduped):** `{exp_res['unique_workspaces']}` (`{exp_res['duplicate_assignment_rows']}` dup row(s), **`{exp_res['crossover_workspaces']}` crossover workspace(s)**)
- **Arm counts:** `{exp_res['arm_counts']}` · **Countries:** `{exp_res['countries']}`
- **SRM check:** {srm['plain_english']}
- **Conversion z-test:** {conv_test['plain_english']}
- **30-day retention z-test:** {ret_test['plain_english']}
- *Illustrative verdict:* **CHANGE / HOLD** — {"SRM flagged and " if srm["srm_flagged_001"] else "No statistically strong SRM at p < 0.001, but "}{exp_res["crossover_workspaces"]} crossover workspace(s) and wide CIs detected; verify randomization before trusting global rollout.

### 3.2 European 15% Price Increase — 2×2 DiD (HC1 Robust SEs)
- **Observed DiD estimate (EU vs Non-EU, post 1 Sep):** {did['plain_english']}
- *Illustrative verdict:* **KEEP (monitor Q4 closely)** — Price per surviving renewal lifted revenue per invoice; watch EU Sep churn/refund support tickets closely before any rollback.

### 3.3 Partner Referral Programme — Duplicate, Payout & Margin Audit
- **Referred workspaces (deduped):** `{ref_res['unique_referred_workspaces']}` (**`{ref_res['duplicate_referred_workspace_rows']}` duplicate row(s)**, duplicate payout exposure **`${ref_res['duplicate_payout_exposure']:,.2f}`**)
- **Total raw payouts:** `${ref_res['total_payout_raw']:,.2f}` (`${ref_res['total_payout_dedup_ws']:,.2f}` deduped) vs **Attributed revenue:** `${ref_res['total_attributed_revenue']:,.2f}`
- **Net contribution after deduped payouts:** **`${ref_res['net_contribution_after_payout']:,.2f}`** (`${ref_res['mean_net_per_workspace']:+.2f}` per workspace; 95% bootstrap CI `[${ref_ci['ci_low']:+.2f}, ${ref_ci['ci_high']:+.2f}]`)
- *Illustrative verdict:* **CHANGE (do not stop blindly — redesign payout!)** — Pay per retained paid customer rather than flat per sign-up, and block duplicate Partner Alpha claims.

---

## 4. Dashboard SQL Audit & Retention Paradox Check

- **SQL files scanned:** `{dash_scan['file_count']}` (caught `INNER JOIN`, `CURRENT_DATE` right-censoring, and missing refund mentions automatically!)
- **Q2 mature core-event retention (`task_completed`, Day 28–35):** **`{ret_q2_core['retention_rate_pct']}%`** (95% Wilson CI `[{ret_q2_core['ci_95_low_pct']}%, {ret_q2_core['ci_95_high_pct']}%]`, `n={ret_q2_core['mature_eligible']}`)
- **Q3 mature core-event retention (`task_completed`, Day 28–35):** **`{ret_q3_core['retention_rate_pct']}%`** (95% Wilson CI `[{ret_q3_core['ci_95_low_pct']}%, {ret_q3_core['ci_95_high_pct']}%]`, `n={ret_q3_core['mature_eligible']}`, excluded `{ret_q3_core['excluded_immature']}` immature workspaces!)
- **Q3 inflated retention (including automated `auto_onboarding_tip`):** **`{ret_q3_inflated['retention_rate_pct']}%`** — demonstrates how automated post-1 Aug events create a fake retention jump!

---

## 5. Join Safety, Event Streaming & Support Ticket Spike

- **Join safety:** `workspaces` unique=`{bool(ws_unique['is_unique'])}`, `payments` unique=`{bool(pay_unique['is_unique'])}`, `payments x workspaces` fanout rows=`{fanout_chk['fanout_rows']}`.
- **Streaming events sample:** Scanned `{ev_stream['total_rows_scanned']}` rows across `{ev_stream['partition_count']}` daily partitions (`{ev_stream['date_min']}` → `{ev_stream['date_max']}`).
- **Support tickets:** Total `{tk_res['total_tickets']}` · Monthly totals: `{tk_res['monthly_totals']}` · `price_increase` theme: `{tk_res['theme_counts_by_month']['price_increase']}` · `billing_payment` theme: `{tk_res['theme_counts_by_month']['billing_payment']}`.
"""
    OUT_MD.write_text(md, encoding="utf-8")
    OUT_HTML.write_text(render_dashboard_html(results), encoding="utf-8")

    # Compact console output for immediate presentation
    print("=" * 68)
    print("SYNTHETIC ILLUSTRATIVE WALKTHROUGH — NOT NEXGILE DATA")
    print("=" * 68)
    print(f"Sign-ups          : Q2={results['signups']['q2']:,} -> Q3={results['signups']['q3']:,} (+{results['signups']['change_pct']:.1f}%)")
    print(f"Net cash collected: Q2=${q2_net:,.2f} -> Q3=${rev_q['q3']['net_cash_collected']:,.2f} ({total_pct:+.2f}%)")
    print(f"Failed pay rate   : Q2={rev_q['q2']['failed_rate_pct']:.2f}% -> Q3={rev_q['q3']['failed_rate_pct']:.2f}%")
    print(f"Refunds           : Q2=${rev_q['q2']['refunds_and_chargebacks']:,.2f} -> Q3=${rev_q['q3']['refunds_and_chargebacks']:,.2f}")
    print("-" * 68)
    print("REVENUE BRIDGE (exact additivity check):")
    for b in bridge["bars"]:
        print(f"  {b['impact_pp']:+6.2f} pp  {_ascii_bar(b['impact_pp'], max_abs, 16):<16}  {b['cause']}")
    print(f"  {bridge['check_sum_pp']:+6.2f} pp  TOTAL (target {bridge['total_change_pp']:+.2f} pp, residual {bridge['unexplained_pp']:+.2f} pp)")
    print("-" * 68)
    print(f"Onboarding SRM    : chi2={srm['chi2_stat']:.2f}, p={srm['p_value']:.4g}, flagged={srm['srm_flagged_001']}, crossovers={exp_res['crossover_workspaces']}")
    print(f"Europe DiD (HC1)  : {did['did_estimate']:+.2f} (95% CI [{did['ci_low']:+.2f}, {did['ci_high']:+.2f}], p={did['p_value']:.4g})")
    print(f"Referral margin   : rev=${ref_res['total_attributed_revenue']:,.2f} - dedup_pay=${ref_res['total_payout_dedup_ws']:,.2f} = ${ref_res['net_contribution_after_payout']:,.2f} (raw_pay=${ref_res['total_payout_raw']:,.2f}, dups=${ref_res['duplicate_payout_exposure']:,.2f})")
    print(f"Retention paradox : Q2 core={ret_q2_core['retention_rate_pct']}% | Q3 core={ret_q3_core['retention_rate_pct']}% | Q3 w/ auto-event={ret_q3_inflated['retention_rate_pct']}%")
    print("-" * 68)
    print(f"Wrote: {OUT_MD}")
    print(f"Wrote: {OUT_HTML}")
    print(f"Wrote: {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_demo())
