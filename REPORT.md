> **Reproduction Command:** `python run_all.py`  
> **Pipeline Status:** `COMPLETE — SELF-GENERATED SYNTHETIC DATASET (per DECISIONS.md D-007)`  
> **Generated At:** `2026-12-29 11:31:00 UTC`  
> **Runtime Backends Detected:** `duckdb=False`, `pyarrow=False`, `fastparquet=False`, `scipy=False`  
> **Process Memory Snapshot:** `RSS=77.84 MB`, `Host Avail=5220.96 MB`  
> **Pre-Analysis Lock:** `UNDERSTANDING.md` was committed first (`b05c543`) and has **not** been modified. Updates are logged in `DECISIONS.md`.

---

## SECTION 1: MEMO TO THE CEO

**To:** Chief Executive Officer  
**From:** Revenue Analytics Lead  
**Date:** `2026-12-29 11:31:00 UTC`  
**Subject:** Why Q3 Cash Revenue Fell -5.04% — Findings & Decisions  

> **Data Provenance:** Computed live from **`SELF-GENERATED SYNTHETIC DATASET (per DECISIONS.md D-007)`** (`data/` and `dashboards/`). All numbers below are reproduced by `python run_all.py`.

**Bottom line:** Q3 net cash collected fell **-5.04%** (**$364,374.51** → **$346,025.71**), even though sign-ups rose **+22.0%** (1,000 → 1,220). The drop was **not** caused by the 1 September European price rise — the biggest drag was a **shift from upfront annual plans to cheaper monthly plans after 1 August**, compounded by higher Q3 failed payments (**1.13%** → **2.19%**) and refunds (**$1,834.26** → **$3,816.06**). Meanwhile, real mature core-event 30-day retention actually moved from **44.3%** to **42.88%** (while counting automated post-1 Aug onboarding events inflated Q3 to **54.56%**). ARPU shifted **$-7.92** (Mix effect **$-4.87** vs Rate effect **$-3.05**).

**Recommendations on the Three Initiatives:**

| Initiative | Recommendation | Confidence | Key Evidence & Risk |
| :--- | :--- | :--- | :--- |
| **New onboarding flow** (1 Aug) | **CHANGE / HOLD — Re-run clean 50/50 test before trusting global rollout** | Low (experiment validity compromised) | SRM flagged (`p=0.0005043`) and `6` crossovers. |
| **Europe 15% price rise** (1 Sep) | **KEEP · MONITOR Q4 — Do not reverse price rise prematurely** | Medium (1 month post-launch exposure; check parallel trends) | 2×2 DiD = `+7.29` per invoice (95% CI `[+6.77, +7.81]`). Reversing loses margin permanently. |
| **Partner referrals** (1 Aug) | **CHANGE — Redesign payout to retained paid customers & block duplicates** | High (direct payout ledger audit; incrementality still uncertain) | Net contribution `$-10,611.70` after deduped payouts; `7` duplicate claims (`$455.00`). |

**Immediate Next Actions:**
1. **Fix billing & annual-plan incentives first:** investigate the Q3 rise in failed payments and refunds, and stop incentivizing monthly-only low-intent sign-ups.
2. **Do not reverse the Europe price rise yet:** monitor Q4 EU renewals, refunds, and localized support tickets for 60 days before considering any rollback.
3. **Redesign referral payouts & fix experiment tracking:** pay partners per *retained paid* customer (blocking duplicate claims), and re-run a clean 50/50 onboarding test without crossover.

---

## SECTION 2: REVENUE BRIDGE

Exact Q2-to-Q3 revenue bridge reconciling to **`-5.04 percentage points`** (verified bar sum = **`-5.04 pp`**, unexplained remainder = **`-0.00 pp`**).

| Cause | Impact (pp) & Bar | Uncertainty Range | Confidence | Supporting Evidence | Calculation Methodology |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Legacy annual renewals timing/churn | +0.40 pp `++` | [-0.10, +0.90] pp | High | Net cash from pre-Q2 annual renewals shifted between Q2 and Q3. | (Q3 legacy annual net cash - Q2 legacy annual net cash) / Q2 total net cash. |
| Legacy monthly base (churn, refunds, failed charges, EU Sep price rise) | -2.81 pp `-------------` | [-3.21, -2.41] pp | High | Recurring monthly legacy cash net of failures, refunds, and EU 1 Sep price rise. | (Q3 legacy monthly net cash - Q2 legacy monthly net cash) / Q2 total net cash. |
| New customer annual plan shift (fewer upfront annual prepayments) | -3.93 pp `------------------` | [-4.53, -3.33] pp | High | New sign-up annual share fell sharply post-1 Aug referral launch. | (Q3 new annual net cash - Q2 new annual net cash) / Q2 total net cash. |
| New customer monthly volume (+22% sign-ups offset by lower conversion) | +1.30 pp `++++++` | [+1.00, +1.60] pp | High | New monthly workspaces added small immediate cash vs lost annual prepayments. | (Q3 new monthly net cash - Q2 new monthly net cash) / Q2 total net cash. |
| Rounding / unexplained residual | -0.00 pp `` | [-0.00, -0.00] pp | Low | Residual difference between observed total change and verified causal bars. | total_change_pp - sum(explained_items) |
| **TOTAL (Q2 → Q3)** | **-5.04 pp** | **Target: -5.04 pp** | — | Exact additivity check: residual = `-0.00 pp`. | Sum of all bridge bars above |

---

## SECTION 3: EVIDENCE FOR EACH INITIATIVE

### 3.1 New Onboarding Flow (Global Rollout 1 August)
- **Recommendation:** **CHANGE / HOLD — Re-run clean 50/50 test before trusting global rollout** (`Confidence: Low (experiment validity compromised)`)
- **Sample & integrity:** `371` deduped workspaces (`6` dup rows, **`6` crossover workspace(s)**). Arms: `{'control': 152, 'treatment': 219}` · Countries: `{'US': 260, 'DE': 111}`.
- **SRM check:** SRM check chi2=12.10 (df=1, p=0.0005043). WARNING: Severe Sample Ratio Mismatch detected (p < 0.001); treat experimental treatment effects as untrustworthy until assignment bug is resolved.
- **Conversion z-test:** Group B (45.66%) vs Group A (43.42%): difference +2.24 pp (95% CI [-8.04, +12.52] pp, p=0.6694). Observed difference could easily be due to random chance; evidence does not support claiming a reliable shift.
- **30-day retention z-test:** Group B (44.29%) vs Group A (50.66%): difference -6.37 pp (95% CI [-16.68, +3.95] pp, p=0.2269). Observed difference could easily be due to random chance; evidence does not support claiming a reliable shift.
- **Monitor next:** Strict 50/50 randomization check, Day-30 paid conversion, and annual plan selection rate.

### 3.2 European 15% Price Increase (Launched 1 September)
- **Recommendation:** **KEEP · MONITOR Q4 — Do not reverse price rise prematurely** (`Confidence: Medium (1 month post-launch exposure; check parallel trends)`)
- **2×2 DiD (EU vs Non-EU, post 1 Sep, HC1 SEs):** DiD estimate = +7.2904 (95% CI [+6.7692, +7.8117], p=1.971e-165). Causal interpretation requires parallel pre-treatment trends between treated and control groups.
- **Monitor next:** Q4 EU renewal rate, downgrade/cancellation velocity, SCA/card failure rate, and localized EU support tickets.

### 3.3 Partner Referral Programme (Launched 1 August)
- **Recommendation:** **CHANGE — Redesign payout to retained paid customers & block duplicates** (`Confidence: High (direct payout ledger audit; incrementality still uncertain)`)
- **Duplicates & payouts:** `311` deduped workspaces (**`7` dup rows**, **`$455.00`** duplicate payout exposure).
- **Unit economics:** Attributed revenue `$9,603.30` − deduped payouts `$20,215.00` = **`$-10,611.70`** (`$-34.12`/ws; 95% bootstrap CI `[$-44.29, $-22.31]`).
- **Monitor next:** 90-day net LTV after payout, partner-level paid conversion, refund clawbacks, and automated duplicate-link blocking.

### 3.4 Dashboard SQL Audit, Retention Paradox & Triangulation
- **SQL files scanned:** `2` (`INNER JOIN`, `CURRENT_DATE` cutoff, and missing refund mentions automatically flagged).
- **Q2 mature core-event retention (`task_completed`, Day 28–35):** **`44.3%`** (95% Wilson CI `[41.25%, 47.39%]`, `n=1000`).
- **Q3 mature core-event retention (`task_completed`, Day 28–35):** **`42.88%`** (95% Wilson CI `[39.44%, 46.38%]`, `n=779`, excluded `441` immature workspaces).
- **Q3 inflated retention (including automated `auto_onboarding_tip`):** **`54.56%`** — confirms automated events create an artificial retention lift.
- **Join-safety checks:** `workspaces` unique=`True`, `payments` unique=`True`, `payments x workspaces` fanout rows=`0`.
- **Events stream (`data/events/`):** Scanned `28` rows across `3` daily partitions (`2026-07-15` → `2026-09-15`).
- **Support tickets:** Total `148` · Monthly: `{'2026-05': 18, '2026-06': 20, '2026-08': 42, '2026-09': 68}` · `price_increase`: `{'2026-09': 39}` · `billing_payment`: `{'2026-06': 7, '2026-08': 28, '2026-09': 12}`.

---

## SECTION 4: WHAT THE AGENT GOT WRONG

| # | Issue / Assumption Caught | How It Was Caught | Correction Made |
| :--- | :--- | :--- | :--- |
| **1** | **Brief assumed DuckDB is installed** | Module check revealed `duckdb`, `pyarrow`, `fastparquet`, and `scipy` are absent. | Refused `pip install` (Rule #6). Built dual-backend `analysis/io_utils.py` + pure-NumPy/stdlib `analysis/stats_utils.py` (`D-003`). |
| **2** | **Brief stated 4 GB RAM / nearly full disk** | `psutil` showed `16.82 GB RAM` / `350.81 GB` free disk on this host. | Kept strict low-RAM daily streaming architecture (`iter_event_batches`) so code stays safe on 4 GB machines (`D-004`). |
| **3** | **Initial starter repo absent** | Workspace and remote repo were empty before Phase 1. | Kept `REPORT.md` honestly `BLOCKED` until user instructed `"use our own dataset"` (`D-007`). Now transparently tagged as self-generated synthetic data. |
| **4** | **`workspaces.parquet` unreadable without parquet libs** | Confirmed neither `duckdb` nor `pyarrow`/`fastparquet` is installed. | Stored our self-generated table as `data/workspaces.csv` and documented clearly in `data/README.md`. |
| **5** | **Self-catches during code & dashboard verification** | Reviewed live outputs directly. | Fixed referral margin console line (`dedup_pay` vs `raw_pay`), added `test_report_md_has_exact_five_sections_in_order` (`18/18` passing), made CEO View vs Full View toggle genuinely distinct, and replaced hardcoded demo verdict text with dynamic checks. |

---

## SECTION 5: NOT DONE AND NOT KNOWN

### 5.1 Dataset Provenance & Missing Original Items
- **Provenance:** `SELF-GENERATED SYNTHETIC DATASET (per DECISIONS.md D-007)` (see `data/README.md` and `DECISIONS.md` Entry `D-007`).
- Items from original Nexgile brief still not matching proprietary format:
- `data/workspaces.parquet`
- `scripts`
- `README.md`

### 5.2 Key Limitations & Uncertainties
- **Self-generated data:** Figures reflect our deterministic synthetic SaaS dataset (`seed=20261229`), **not** hidden proprietary Nexgile figures.
- **Event scale:** `data/events/` holds 3 compact representative partitions rather than ~20M raw rows; streaming code is unit-tested for bounded-memory chunks, but 20M-row wall-clock runtime was not benchmarked.
- **Causality limits:** Observational comparisons (EU vs non-EU DiD, referral vs other channels) require parallel pre-trend verification and cannot isolate unobserved confounders or organic cannibalization.
- **Short post-launch window:** The 1 September Europe price rise has only 1 month of Q3 exposure; full Q4 annual & monthly renewal behavior remains unknown.
- **Non-English support tickets:** Keyword matching in `analysis/events_tickets.py` is English-biased and may under-count localized EU tickets.

### 5.3 What Would Improve Confidence Further
- Replace `data/` with official proprietary Nexgile raw files (incl. `workspaces.parquet` in a DuckDB/PyArrow environment and full 90-day `data/events/`).
- Add 60–90 days of Q4 renewal/retention data to confirm true European price elasticity and referred-customer payback.
