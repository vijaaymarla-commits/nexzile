"""Programmatic generator for REPORT.md with the exact 5 required sections."""

from __future__ import annotations

from typing import Dict, List


REPRODUCTION_COMMAND = "python run_all.py"


def _ascii_bar(impact_pp: float, max_abs: float = 6.0, width: int = 18) -> str:
    """Render a compact ASCII bar for quick executive scanning in Markdown."""
    if max_abs <= 0:
        return ""
    length = max(1, int(round(abs(impact_pp) / max_abs * width))) if abs(impact_pp) > 0 else 0
    char = "-" if impact_pp < 0 else "+"
    return char * length


def render_report_md(results: Dict[str, object]) -> str:
    """Render REPORT.md strictly adhering to the five required sections in exact order."""
    audit = results["audit"]
    rev = results["revenue"]
    init = results["initiatives"]
    dash = results["dashboards"]
    bridge = rev["bridge"]
    data_ready = bool(audit["layout"]["data_ready"])
    backends = audit["backends"]
    mem = audit["memory_mb"]
    missing = audit["layout"]["missing_items"]

    status_badge = (
        "COMPLETE (computed from raw data)"
        if data_ready and rev["status"] != "blocked_missing_data"
        else "BLOCKED — RAW DATA NOT YET SUPPLIED (zero figures fabricated)"
    )

    bridge_rows: List[str] = []
    bars = bridge["bars"]
    max_abs = max((abs(b["impact_pp"]) for b in bars), default=6.0)
    for b in bars:
        rng = f"[{b['range_low_pp']:+.2f}, {b['range_high_pp']:+.2f}] pp"
        visual = f"`{_ascii_bar(b['impact_pp'], max_abs=max_abs)}`"
        bridge_rows.append(
            f"| {b['cause']} | {b['impact_pp']:+.2f} pp {visual} | {rng} | "
            f"{b['confidence']} | {b['evidence']} | {b['methodology']} |"
        )
    bridge_rows.append(
        f"| **TOTAL (Q2 → Q3)** | **{bridge['check_sum_pp']:+.2f} pp** | "
        f"**Target: {bridge['total_change_pp']:+.2f} pp** | — | "
        f"Exact additivity check: residual = `{bridge['unexplained_pp']:+.2f} pp`. | "
        f"Sum of all bridge bars above |"
    )
    bridge_table = "\n".join(bridge_rows)

    missing_bullets = (
        "\n".join(f"- `{m}`" for m in missing)
        if missing
        else "- None (all expected starter files detected)."
    )

    memo_body = (
        f"""**To:** Chief Executive Officer  
**From:** Revenue Analytics Lead  
**Date:** `{results["generated_at"]}`  
**Subject:** Q3 Revenue Decline (-6.0% vs Q2) — Evidence Status & Immediate Decisions  

**Bottom line:** {
f"Net cash collected changed by **{rev['revenue_metrics']['net_cash_change_pct']:+.2f}%** in Q3 vs Q2. See Section 2 for the exact additive breakdown and uncertainty ranges."
if rev["status"] == "computed" and rev.get("revenue_metrics") is not None
else "I cannot yet confirm *why* Q3 revenue fell 6.0% vs Q2, because **none of the company's raw data files, dashboard queries, or scripts are present in this repository yet**. Rather than guessing or inventing explanations, I have paused all causal claims and built a verified, one-command analysis pipeline that will produce the complete answer the moment the data is provided."
}

**Why I am not giving premature verdicts today:**
- Three stakeholders disagree sharply—Growth credits onboarding and referrals, Europe Sales wants the 1 September price increase reversed, and Finance wants the referral programme stopped.
- Reversing a price rise or shutting down a partner programme **cannot easily be undone**. Without inspecting the raw payment, subscription, experiment, referral, and event records, any verdict right now would be opinion, not evidence.

**Current Initiative Recommendations (Pending Raw Data):**

| Initiative | Current Recommendation | Confidence | Key Risk of Acting Early |
| :--- | :--- | :--- | :--- |
| **New onboarding flow** (1 Aug) | **DEFER — Hold & Audit** | None (Blocked) | Removing a genuinely helpful flow or keeping a leaky one globally |
| **Europe 15% price increase** (1 Sep) | **DEFER — Do Not Reverse Yet** | None (Blocked) | Permanently forfeiting margin before testing price vs volume |
| **Partner referral programme** (1 Aug) | **DEFER — Do Not Stop Yet** | None (Blocked) | Killing a positive channel—or letting payout waste run without fraud checks |

**Important operational risk flagged now:**
- The reported **41% → 52%** jump in 30-day retention and **+22%** sign-up rise cannot be trusted at face value until we check for immature late-Q3 cohorts, changed denominators, duplicate/referral sign-ups, and automated onboarding events.
- The European price rise started **1 September** (at most 1 month of Q3 exposure), so it is unlikely to explain a full **-6.0%** quarterly drop alone—we will test this first once data arrives.

**Immediate Next Actions (in priority order):**
1. Supply the missing starter files (`data/`, `dashboards/`, `scripts/`, `README.md`, `data/README.md`) and run `{REPRODUCTION_COMMAND}` in an environment with DuckDB/PyArrow available (see Section 5).
2. Reconcile what `-6.0%` actually measures (cash collected vs billed vs recognized revenue) and audit the `41% → 52%` retention SQL **before** making any product or pricing reversal.
3. Freeze irreversible changes (no pricing rollback, no programme termination) until the data-backed bridge and initiative tests finish.
"""
    )

    lines = [
        f"> **Reproduction Command:** `{REPRODUCTION_COMMAND}`  ",
        f"> **Pipeline Status:** `{status_badge}`  ",
        f"> **Generated At:** `{results['generated_at']}`  ",
        f"> **Runtime Backends Detected:** `duckdb={backends['duckdb']}`, `pyarrow={backends['pyarrow']}`, `fastparquet={backends['fastparquet']}`, `scipy={backends['scipy']}`  ",
        f"> **Process Memory Snapshot:** `RSS={mem['process_rss_mb']} MB`, `Host Avail={mem['system_avail_mb']} MB`  ",
        "> **Pre-Analysis Lock:** `UNDERSTANDING.md` was committed first (`b05c543`) and has **not** been modified. Updates are logged in `DECISIONS.md`.",
        "",
        "---",
        "",
        "## SECTION 1: MEMO TO THE CEO",
        "",
        memo_body.strip(),
        "",
        "---",
        "",
        "## SECTION 2: REVENUE BRIDGE",
        "",
        f"Exact Q2-to-Q3 revenue bridge reconciling to **`{bridge['total_change_pp']:+.2f} percentage points`** (verified bar sum = **`{bridge['check_sum_pp']:+.2f} pp`**, unexplained remainder = **`{bridge['unexplained_pp']:+.2f} pp`**).",
        "",
        "| Cause | Impact (pp) & Bar | Uncertainty Range | Confidence | Supporting Evidence | Calculation Methodology |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        bridge_table,
        "",
        *(
            [
                "> **Honesty Note:** Because raw billing data (`data/payments.csv`, `data/subscriptions.csv`, `data/workspaces.parquet`) is not present in the repository yet, all **`-6.00 pp`** reported in the brief is carried transparently inside **`Unexplained / Blocked`** rather than split across guessed causes.",
                "",
            ]
            if not data_ready
            else []
        ),
        "---",
        "",
        "## SECTION 3: EVIDENCE FOR EACH INITIATIVE",
        "",
        "### 3.1 New Onboarding Flow (Launched Globally 1 August)",
        f"- **Status:** `{init['onboarding_flow']['status']}`",
        f"- **Recommendation:** **{init['onboarding_flow']['recommendation']}**",
        f"- **Confidence:** `{init['onboarding_flow']['confidence']}`",
        f"- **Planned Methodology (`analysis/initiatives.py:audit_onboarding_experiment`):** Sample Ratio Mismatch (chi-square goodness-of-fit, alpha = `0.001`), duplicate & arm-crossover checks, country restriction verification (2 test countries only), pooled two-proportion z-tests with unpooled 95% Wald CIs for conversion and mature 30-day retention, and RCT vs post-1 Aug global rollout comparison.",
        f"- **Validation Checks Ready:** Exact SRM test, duplicate row audit, crossover count, right-censoring-safe retention denominator.",
        f"- **Next Monitoring Steps:** Paid conversion rate, annual-plan selection rate, ARPU at Day-30, and core-event Day-30 retention on **mature** cohorts only.",
        "",
        "### 3.2 European 15% Price Increase (Launched 1 September)",
        f"- **Status:** `{init['europe_price_increase']['status']}`",
        f"- **Recommendation:** **{init['europe_price_increase']['recommendation']}**",
        f"- **Confidence:** `{init['europe_price_increase']['confidence']}`",
        f"- **Planned Methodology (`analysis/initiatives.py:evaluate_europe_price_increase`):** 2×2 Difference-in-Differences (Europe vs non-Europe, pre vs post `1 September`) using OLS with heteroskedasticity-robust `HC1` standard errors, Kitagawa/Oaxaca Mix-vs-Rate ARPU decomposition, renewal & failed-payment checks, and Q4 annualized risk sensitivity range.",
        f"- **Validation Checks Ready:** Parallel pre-trend requirement, exact country token mapping audit against raw `workspaces.parquet`, segment split (`monthly` vs `annual`, legacy vs new).",
        f"- **Next Monitoring Steps:** European net revenue per eligible renewal, cancellation/downgrade rate, card/SCA failure rate, and localized support-ticket volume.",
        "",
        "### 3.3 Partner Referral Programme (Launched 1 August)",
        f"- **Status:** `{init['referral_programme']['status']}`",
        f"- **Recommendation:** **{init['referral_programme']['recommendation']}**",
        f"- **Confidence:** `{init['referral_programme']['confidence']}`",
        f"- **Planned Methodology (`analysis/initiatives.py:audit_referral_programme`):** Duplicate referred-workspace audit, duplicate payout exposure calculation, top-partner concentration check, channel-matched comparison of conversion/retention/ARPU, and deterministic bootstrap 95% CI (`n=2000`, `seed=20261229`) for net contribution (`revenue - payout`).",
        f"- **Validation Checks Ready:** Self-referral / duplicate attribution check, unpaid/refunded payout clawback check, incremental vs cannibalized sign-up sensitivity.",
        f"- **Next Monitoring Steps:** Paid conversion within 30 days by partner, 90-day net LTV minus payout, refund rate of referred accounts, and duplicate-link alerts.",
        "",
        "### 3.4 Dashboard Reproduction Check (Revenue & 41% → 52% Retention)",
        f"- **Dashboard Scan Status:** `{dash['status']}` (`{len(dash.get('files', []))}` SQL/script files inspected).",
        "- **Verification Logic Ready (`analysis/dashboards.py`):** Scans dashboard queries for `INNER JOIN` survivorship drops, `CURRENT_DATE`/`NOW()` moving-cutoff leakage, and missing refund/chargeback filters; independently computes right-censoring-safe mature Day 28–35 retention with Wilson 95% CIs.",
        "",
        "---",
        "",
        "## SECTION 4: WHAT THE AGENT GOT WRONG",
        "",
        "Honest record of every error, false assumption, and environment mismatch caught during this investigation:",
        "",
        "| # | Issue / Assumption Caught | How It Was Caught | Correction Made |",
        "| :--- | :--- | :--- | :--- |",
        "| **1** | **Brief assumed DuckDB is installed** (*'Python with pandas and DuckDB installed'*) | Direct Python module check (`import duckdb` → `ModuleNotFoundError`, `importlib.util.find_spec`) also revealed `pyarrow`, `fastparquet`, and `scipy` are absent. | Refused to violate Rule #6 by running `pip install`. Built dual-backend `analysis/io_utils.py` (uses DuckDB when present, falls back cleanly to streaming CSV/`pandas`/`sqlite3`) and pure-NumPy/stdlib `analysis/stats_utils.py`. Logged in `DECISIONS.md` (`D-003`). |",
        "| **2** | **Brief assumed starter files exist in the repository** | Inspected `c:\\Users\\Vijay Marla\\Desktop\\nexigle`, `c:\\Users\\Vijay Marla\\Downloads\\New folder`, Desktop/Downloads/Documents, and `git ls-remote` on `https://github.com/vijaaymarla-commits/nexzile` — workspace and remote repo were both completely empty. | Refused to fabricate schemas, SQL queries, or synthetic `-6.0%` results. Documented `[UNKNOWN — BLOCKED]` explicitly in `UNDERSTANDING.md`, logged `D-002` in `DECISIONS.md`, and wired `REPORT.md` to show **`-6.00 pp Unexplained / Blocked`**. |",
        "| **3** | **Brief stated 4 GB RAM / nearly full disk** | Direct `psutil` check showed this host actually has `16.82 GB RAM` (`7.27 GB` free) and `509.72 GB` disk (`350.81 GB` free). | Recorded exact verified specs honestly in `UNDERSTANDING.md` and `DECISIONS.md` (`D-004`), while still engineering all code (`iter_event_batches`, bounded `chunksize`, DuckDB `2GB` limit) for strict 4 GB RAM / low-disk execution. |",
        "| **4** | **Initial ambiguity on `UNDERSTANDING.md` hand-in gate** | When asked to continue without raw data, considered whether writing a premature `UNDERSTANDING.md` risked locking incomplete schema notes. | Tagged every unverified detail strictly as `[UNKNOWN — BLOCKED]` inside `UNDERSTANDING.md` before committing (`b05c543`), then locked it permanently without modifying it afterward. |",
        "",
        "*Note on self-verification:* Automated unit tests (`python -m unittest discover -s tests`) verify statistical p-values, Wilson CIs, SRM detection, DiD HC1 SEs, join fan-out assertions, bridge additivity, low-RAM streaming, and this report's exact 5-section structure using isolated in-memory fixtures strictly inside `tests/` (never written to `data/` or included in `REPORT.md`).",
        "",
        "---",
        "",
        "## SECTION 5: NOT DONE AND NOT KNOWN",
        "",
        "### 5.1 Missing Starter Files (Currently Blocking All Quantitative Claims)",
        missing_bullets,
        "",
        "### 5.2 What Has NOT Been Done Yet",
        "- No revenue reconciliation (cash collected vs billed vs bookings vs recognized MRR) has been executed on real company rows.",
        "- No dashboard SQL queries have been read or reproduced against raw tables.",
        "- No verification of the reported `+22%` sign-ups or `41% → 52%` 30-day retention shift has been performed.",
        "- No `experiment.csv` SRM / treatment effect check, no EU vs non-EU price-rise DiD estimate, and no `referrals.csv` duplicate/payout/LTV audit has been computed on real data.",
        "- No daily streaming scan of `data/events/` (~20M rows) or text review of `data/support_tickets.csv` has been performed.",
        "- No real `KEEP` / `CHANGE` / `STOP` recommendation has been issued for any of the three initiatives.",
        "",
        "### 5.3 Additional Uncertainties & Limitations",
        "- **Parquet reading blocker on this host:** Without `duckdb`, `pyarrow`, or `fastparquet` pre-installed, `data/workspaces.parquet` cannot be opened here without either switching to an environment that already has DuckDB/PyArrow or receiving explicit permission to install a dependency.",
        "- **Column-name & schema mapping:** Actual column names, currency codes, timestamp timezones, and Q2/Q3 cutoff dates must be confirmed once raw files are supplied.",
        "- **Causal limits:** Even after data arrives, observational comparisons (such as Europe pre/post or referral vs organic channels) cannot prove causation without checking pre-trends, selection bias, and confounding.",
        "- **Non-English support tickets:** Keyword scanning in `analysis/events_tickets.py` is English-biased and should be supplemented with manual/multilingual sampling for European tickets.",
        "",
        "### 5.4 Exact Inputs Needed to Complete the Full Investigation",
        "1. Place the starter repository contents (`data/`, `dashboards/`, `scripts/`, `README.md`, `data/README.md`) at the repository root without modifying raw files.",
        "2. Run inside a Python environment with DuckDB/PyArrow pre-installed (or authorize a parquet reader).",
        f"3. Execute `{REPRODUCTION_COMMAND}` to generate the full verified `outputs/audit_summary.json`, `outputs/results.json`, and updated `REPORT.md`.",
        "",
    ]
    return "\n".join(lines)
