"""Unit tests for the Nexgile analytics framework (in-memory fixtures ONLY).

None of these fixtures touch data/ or represent real company data.
They strictly validate math, invariants, join safety, streaming, and report schema.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.dashboards import compute_mature_retention_30d, scan_dashboard_queries
from analysis.events_tickets import stream_event_daily_summary, summarize_support_tickets
from analysis.initiatives import (
    audit_onboarding_experiment,
    audit_referral_programme,
    evaluate_europe_price_increase,
)
from analysis.io_utils import assert_no_fanout, assert_unique_key
from analysis.revenue_bridge import (
    BridgeItem,
    blocked_revenue_bridge,
    build_exact_bridge,
    summarize_payment_quarters,
)
from analysis.stats_utils import (
    bootstrap_diff_means,
    chi2_sf,
    chi_square_independence,
    chi_square_srm,
    did_ols_hc1,
    mix_rate_decomposition,
    two_proportion_z_test,
    wilson_ci,
)


class TestStatisticalLibrary(unittest.TestCase):
    def test_chi2_sf_known_values(self) -> None:
        # P(Chi2_1 >= 3.84146) == 0.05
        self.assertAlmostEqual(chi2_sf(3.8414588, 1), 0.05, places=4)
        # P(Chi2_2 >= 5.99146) == 0.05
        self.assertAlmostEqual(chi2_sf(5.9914645, 2), 0.05, places=4)
        # Zero statistic -> p = 1.0
        self.assertEqual(chi2_sf(0.0, 3), 1.0)

    def test_wilson_ci_bounds(self) -> None:
        lo, hi = wilson_ci(50, 100)
        self.assertGreater(lo, 0.39)
        self.assertLess(hi, 0.61)
        self.assertAlmostEqual((lo + hi) / 2, 0.5, places=3)

    def test_two_proportion_z_test_detects_gap(self) -> None:
        res = two_proportion_z_test(40, 200, 80, 200)
        self.assertAlmostEqual(res["diff_b_minus_a"], 0.20, places=6)
        self.assertTrue(res["significant_05"])
        self.assertLess(res["p_value"], 1e-4)

    def test_chi_square_srm_flags_imbalance(self) -> None:
        balanced = chi_square_srm([500, 505], [0.5, 0.5])
        self.assertFalse(balanced["srm_flagged_001"])
        skewed = chi_square_srm([400, 600], [0.5, 0.5])
        self.assertTrue(skewed["srm_flagged_001"])

    def test_chi_square_independence(self) -> None:
        res = chi_square_independence([[50, 10], [10, 50]])
        self.assertTrue(res["significant_05"])
        self.assertAlmostEqual(res["df"], 1)

    def test_bootstrap_deterministic(self) -> None:
        r1 = bootstrap_diff_means([1, 2, 3, 4], [5, 6, 7, 8], n_boot=500, seed=42)
        r2 = bootstrap_diff_means([1, 2, 3, 4], [5, 6, 7, 8], n_boot=500, seed=42)
        self.assertEqual(r1, r2)
        self.assertGreater(r1["ci_low"], 0.0)

    def test_did_ols_hc1_recovers_exact_effect(self) -> None:
        # True effect = +15.0 on treated*post
        treated = np.array([0] * 10 + [1] * 10 + [0] * 10 + [1] * 10)
        post = np.array([0] * 20 + [1] * 20)
        y = 100.0 + 10.0 * treated + 5.0 * post + 15.0 * (treated * post)
        res = did_ols_hc1(y, treated, post)
        self.assertAlmostEqual(res["did_estimate"], 15.0, places=6)

    def test_mix_rate_decomposition_exact_identity(self) -> None:
        res = mix_rate_decomposition(
            {"A": 80, "B": 20},
            {"A": 100, "B": 50},
            {"A": 50, "B": 50},
            {"A": 110, "B": 40},
        )
        self.assertAlmostEqual(res["check_residual"], 0.0, places=9)


class TestJoinSafetyAndBridge(unittest.TestCase):
    def test_unique_key_and_fanout_guard(self) -> None:
        df = pd.DataFrame({"workspace_id": ["w1", "w2", "w2"]})
        chk = assert_unique_key(df, ["workspace_id"], "test_tbl")
        self.assertEqual(chk["duplicate_extra_rows"], 1)
        self.assertEqual(chk["is_unique"], 0)
        with self.assertRaises(ValueError):
            assert_no_fanout(100, 105, "payments x referrals")
        ok = assert_no_fanout(100, 100, "payments x unique_ws")
        self.assertEqual(ok["fanout_rows"], 0)

    def test_bridge_adds_exactly_to_target(self) -> None:
        items = [
            BridgeItem("Cause A", -2.5, -3.0, -2.0, "High", "ev", "m"),
            BridgeItem("Cause B", -1.5, -2.0, -1.0, "Medium", "ev", "m"),
        ]
        bridge = build_exact_bridge(-6.0, items)
        self.assertAlmostEqual(bridge["unexplained_pp"], -2.0, places=6)
        self.assertAlmostEqual(bridge["check_sum_pp"], -6.0, places=6)

    def test_blocked_bridge_retains_minus_six(self) -> None:
        blk = blocked_revenue_bridge()
        self.assertEqual(blk["status"], "blocked_missing_data")
        self.assertAlmostEqual(blk["bridge"]["check_sum_pp"], -6.0, places=6)
        self.assertAlmostEqual(blk["bridge"]["unexplained_pp"], -6.0, places=6)

    def test_summarize_payment_quarters_identity(self) -> None:
        df = pd.DataFrame([
            {"payment_date": "2026-04-15", "amount": 100.0, "status": "succeeded", "type": "charge"},
            {"payment_date": "2026-05-15", "amount": 100.0, "status": "failed", "type": "charge"},
            {"payment_date": "2026-06-01", "amount": 20.0, "status": "succeeded", "type": "refund"},
            {"payment_date": "2026-07-15", "amount": 90.0, "status": "succeeded", "type": "charge"},
            {"payment_date": "2026-08-15", "amount": 15.0, "status": "succeeded", "type": "refund"},
        ])
        res = summarize_payment_quarters(df, "payment_date", "amount", "status", "type")
        self.assertAlmostEqual(res["q2"]["net_cash_collected"], 80.0, places=6)
        self.assertAlmostEqual(res["q3"]["net_cash_collected"], 75.0, places=6)
        self.assertAlmostEqual(
            res["bridge"]["check_sum_pp"], res["net_cash_change_pct"], places=4
        )


class TestInitiativesDashboardsAndStreaming(unittest.TestCase):
    def test_onboarding_audit_detects_crossover_and_srm(self) -> None:
        df = pd.DataFrame([
            {"ws": "1", "arm": "control", "conv": 0, "ret": 0, "country": "DE"},
            {"ws": "1", "arm": "treatment", "conv": 1, "ret": 1, "country": "DE"},
            {"ws": "2", "arm": "control", "conv": 0, "ret": 0, "country": "FR"},
            {"ws": "3", "arm": "control", "conv": 1, "ret": 1, "country": "FR"},
        ])
        res = audit_onboarding_experiment(df, "ws", "arm", "conv", "ret", "country")
        self.assertEqual(res["crossover_workspaces"], 1)
        self.assertEqual(res["duplicate_assignment_rows"], 1)

    def test_europe_did_helper(self) -> None:
        rows = []
        for i in range(10):
            rows.append({"date": "2026-08-10", "country": "US", "rev": 100.0 + (i % 2)})
            rows.append({"date": "2026-08-10", "country": "DE", "rev": 90.0 + (i % 2)})
            rows.append({"date": "2026-09-10", "country": "US", "rev": 102.0 + (i % 2)})
            rows.append({"date": "2026-09-10", "country": "DE", "rev": 97.0 + (i % 2)})
        res = evaluate_europe_price_increase(pd.DataFrame(rows), "rev", "country", "date", "2026-09-01")
        self.assertEqual(res["status"], "computed")
        self.assertAlmostEqual(res["did_hc1"]["did_estimate"], 5.0, places=4)

    def test_referral_audit_flags_duplicates(self) -> None:
        df = pd.DataFrame([
            {"ws": "a", "payout": 50.0, "rev": 120.0, "partner": "p1"},
            {"ws": "a", "payout": 50.0, "rev": 120.0, "partner": "p1"},
            {"ws": "b", "payout": 50.0, "rev": 20.0, "partner": "p2"},
        ])
        res = audit_referral_programme(df, "ws", "payout", "rev", "partner", n_boot=200)
        self.assertEqual(res["duplicate_referred_workspace_rows"], 1)
        self.assertAlmostEqual(res["duplicate_payout_exposure"], 50.0, places=6)

    def test_mature_retention_excludes_immature(self) -> None:
        signups = pd.DataFrame([
            {"ws": "old_ret", "signup_date": "2026-07-01"},
            {"ws": "old_churn", "signup_date": "2026-07-01"},
            {"ws": "too_new", "signup_date": "2026-09-20"},
        ])
        events = pd.DataFrame([
            {"ws": "old_ret", "event_date": "2026-08-01"},
            {"ws": "too_new", "event_date": "2026-09-25"},
        ])
        res = compute_mature_retention_30d(
            signups, events, "ws", "signup_date", "event_date", "2026-09-30"
        )
        self.assertEqual(res["mature_eligible"], 2)
        self.assertEqual(res["excluded_immature"], 1)
        self.assertAlmostEqual(res["retention_rate_pct"], 50.0, places=2)

    def test_streaming_events_and_tickets_and_sql_scan(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ev_dir = root / "events"
            ev_dir.mkdir()
            (ev_dir / "2026-08-01.csv").write_text(
                "ts,event_type,ws\n2026-08-01T10:00:00Z,task_create,w1\n2026-08-01T11:00:00Z,login,w2\n",
                encoding="utf-8",
            )
            ev_res = stream_event_daily_summary(ev_dir, "ts", "event_type", "ws", chunksize=1)
            self.assertEqual(ev_res["total_rows_scanned"], 2)
            self.assertEqual(ev_res["partition_count"], 1)

            tk = root / "tickets.csv"
            tk.write_text(
                "created_at,body\n2026-09-02,Why did my EUR price increase?\n2026-08-05,Card failed\n",
                encoding="utf-8",
            )
            tk_res = summarize_support_tickets(tk, "created_at", "body")
            self.assertEqual(tk_res["theme_counts_by_month"]["price_increase"]["2026-09"], 1)

            dash_dir = root / "dashboards"
            dash_dir.mkdir()
            (dash_dir / "rev.sql").write_text(
                "SELECT * FROM a INNER JOIN b ON a.id=b.id WHERE a.dt <= CURRENT_DATE",
                encoding="utf-8",
            )
            d_res = scan_dashboard_queries(dash_dir)
            self.assertEqual(d_res["file_count"], 1)
            self.assertGreaterEqual(len(d_res["files"][0]["flags"]), 2)

    def test_report_md_has_exact_five_sections_in_order(self) -> None:
        from analysis.config import RuntimeConfig
        from analysis.report_builder import render_report_md
        from run_all import execute_pipeline

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = RuntimeConfig(
                repo_root=root,
                data_dir=root / "data",
                dashboards_dir=root / "dashboards",
                scripts_dir=root / "scripts",
                outputs_dir=root / "outputs",
                report_path=root / "REPORT.md",
            )
            results = execute_pipeline(cfg, write_outputs=False)
            md = render_report_md(results)
            headings = [line.strip() for line in md.splitlines() if line.startswith("## SECTION ")]
            self.assertEqual(
                headings,
                [
                    "## SECTION 1: MEMO TO THE CEO",
                    "## SECTION 2: REVENUE BRIDGE",
                    "## SECTION 3: EVIDENCE FOR EACH INITIATIVE",
                    "## SECTION 4: WHAT THE AGENT GOT WRONG",
                    "## SECTION 5: NOT DONE AND NOT KNOWN",
                ],
            )
            self.assertIn("`python run_all.py`", md.splitlines()[0])


if __name__ == "__main__":
    unittest.main()
