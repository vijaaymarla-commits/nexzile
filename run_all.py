#!/usr/bin/env python3
"""Single-command reproducible pipeline for the Nexgile Q2-to-Q3 investigation.

Usage:
    python run_all.py
    python run_all.py --check-only

Strict guarantees:
- Never modifies raw data inside data/.
- Zero new external Python dependencies required.
- Safe for 4 GB RAM / nearly-full disk environments (streams data/events/ daily).
- Emits outputs/audit_summary.json, outputs/results.json, and REPORT.md.
- Never fabricates numbers when raw data is missing (reports blocked status honestly).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

from analysis.audit import run_audit
from analysis.config import RuntimeConfig
from analysis.dashboards import scan_dashboard_queries
from analysis.initiatives import blocked_initiatives_summary
from analysis.io_utils import read_csv_safe, resolve_column
from analysis.report_builder import render_report_md
from analysis.revenue_bridge import blocked_revenue_bridge, summarize_payment_quarters


def execute_pipeline(cfg: RuntimeConfig, write_outputs: bool = True) -> Dict[str, object]:
    """Run audit, dashboard scan, revenue bridge, initiatives, and REPORT.md build."""
    audit = run_audit(cfg)
    dash = scan_dashboard_queries(cfg.dashboards_dir)

    payments_path = cfg.data_dir / "payments.csv"
    if payments_path.exists():
        payments = read_csv_safe(payments_path)
        date_col = resolve_column(payments.columns, ("payment_date", "created_at", "paid_at", "date", "timestamp"))
        amt_col = resolve_column(payments.columns, ("amount", "amount_usd", "gross_amount", "net_amount", "total"))
        status_col = resolve_column(payments.columns, ("status", "payment_status", "state"))
        type_col = resolve_column(payments.columns, ("type", "payment_type", "transaction_type", "kind"))
        if date_col and amt_col:
            rev = summarize_payment_quarters(
                payments,
                date_col=date_col,
                amount_col=amt_col,
                status_col=status_col,
                type_col=type_col,
            )
            rev = {"status": "computed", "revenue_metrics": rev, "bridge": rev["bridge"]}
        else:
            rev = blocked_revenue_bridge()
            rev["schema_warning"] = (
                f"payments.csv found but required columns unresolved (date={date_col}, amount={amt_col}). "
                f"Columns present: {list(payments.columns)}"
            )
    else:
        rev = blocked_revenue_bridge()

    # Initiatives require confirmed schema columns across multiple tables; stay honest if absent.
    init = blocked_initiatives_summary()

    results: Dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "pipeline_version": "1.0.0",
        "audit": audit,
        "dashboards": dash,
        "revenue": rev,
        "initiatives": init,
    }

    if write_outputs:
        cfg.outputs_dir.mkdir(parents=True, exist_ok=True)
        (cfg.outputs_dir / "audit_summary.json").write_text(
            json.dumps(audit, indent=2), encoding="utf-8"
        )
        (cfg.outputs_dir / "results.json").write_text(
            json.dumps(results, indent=2), encoding="utf-8"
        )
        report_md = render_report_md(results)
        cfg.report_path.write_text(report_md, encoding="utf-8")

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Nexgile Q2-to-Q3 revenue investigation.")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Run read-only audit without writing outputs/ or REPORT.md.",
    )
    args = parser.parse_args()

    cfg = RuntimeConfig()
    results = execute_pipeline(cfg, write_outputs=not args.check_only)
    layout = results["audit"]["layout"]
    bridge = results["revenue"]["bridge"]

    print(f"Pipeline status : {'READY' if layout['data_ready'] else 'BLOCKED_MISSING_RAW_DATA'}")
    print(f"Missing items   : {len(layout['missing_items'])}")
    print(f"Bridge total    : {bridge['check_sum_pp']:+.2f} pp (target {bridge['total_change_pp']:+.2f} pp)")
    print(f"Unexplained bar : {bridge['unexplained_pp']:+.2f} pp")
    if not args.check_only:
        print(f"Wrote           : {cfg.outputs_dir / 'audit_summary.json'}")
        print(f"Wrote           : {cfg.outputs_dir / 'results.json'}")
        print(f"Wrote           : {cfg.report_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
