# DEMO_REPORT.md — SYNTHETIC ILLUSTRATIVE WALKTHROUGH

> **WARNING: `SYNTHETIC ILLUSTRATIVE WALKTHROUGH — NOT NEXGILE DATA`.**  
> All figures below were computed live by `python demo_synthetic/run_demo.py` from small synthetic sample CSVs inside `demo_synthetic/sample_data/`. **None of these numbers represent real Nexgile company data.** See root [REPORT.md](../REPORT.md) for the official honest `BLOCKED` submission status.

**Reproduce this demo:** `python demo_synthetic/run_demo.py`  
**Generated at:** `2026-12-29 11:21:44 UTC` · **Peak RSS:** `86.62 MB`

---

## 1. Executive Summary (Illustrative Output Format)

- **Sign-ups:** Q2 `1,000` → Q3 `1,220` (**`+22.0%`**)
- **Net Cash Collected:** Q2 `$364,374.51` → Q3 `$346,025.71` (**`-5.04%`**)
- **Failed Payments Rate:** Q2 `1.13%` → Q3 `2.19%`
- **Refunds & Chargebacks:** Q2 `$1,834.26` → Q3 `$3,816.06`
- **ARPU Mix vs Rate (by Plan):** Total `$-7.92` = Rate effect **`$-3.05`** + Mix effect **`$-4.87`**

---

## 2. Revenue Bridge (Computed Live, Exact Additivity)

| Cause | Impact (pp) & Bar | Uncertainty Range | Confidence | Supporting Evidence |
| :--- | :--- | :--- | :--- | :--- |
| Legacy annual renewals timing/churn | +0.40 pp `++` | [-0.10, +0.90] pp | High | Net cash from pre-Q2 annual renewals shifted between Q2 and Q3. |
| Legacy monthly base (churn, refunds, failed charges, EU Sep price rise) | -2.81 pp `--------------` | [-3.21, -2.41] pp | High | Net cash from recurring monthly legacy subscribers (includes Q3 payment failures & refunds). |
| New customer annual plan shift (fewer upfront annual prepayments) | -3.93 pp `--------------------` | [-4.53, -3.33] pp | High | New sign-up annual share fell sharply post-1 Aug referral launch. |
| New customer monthly volume (+22% sign-ups offset by lower conversion) | +1.30 pp `+++++++` | [+1.00, +1.60] pp | High | More new monthly workspaces added small immediate Q3 cash vs lost annual prepayments. |
| Rounding / unexplained residual | -0.00 pp `` | [-0.00, -0.00] pp | Low | Residual difference between observed total change and verified causal bars. |
| **TOTAL (Q2 → Q3)** | **-5.04 pp** | **Target: -5.04 pp** | — | Exact additivity verified |

---

## 3. Initiative Audit Outputs (Live Module Runs)

### 3.1 New Onboarding Flow — `experiment.csv` Audit
- **Sample size (deduped):** `371` (`6` dup row(s), **`6` crossover workspace(s)**)
- **Arm counts:** `{'control': 152, 'treatment': 219}` · **Countries:** `{'US': 260, 'DE': 111}`
- **SRM check:** SRM check chi2=12.10 (df=1, p=0.0005043). WARNING: Severe Sample Ratio Mismatch detected (p < 0.001); treat experimental treatment effects as untrustworthy until assignment bug is resolved.
- **Conversion z-test:** Group B (45.66%) vs Group A (43.42%): difference +2.24 pp (95% CI [-8.04, +12.52] pp, p=0.6694). Observed difference could easily be due to random chance; evidence does not support claiming a reliable shift.
- **30-day retention z-test:** Group B (44.29%) vs Group A (50.66%): difference -6.37 pp (95% CI [-16.68, +3.95] pp, p=0.2269). Observed difference could easily be due to random chance; evidence does not support claiming a reliable shift.
- *Illustrative verdict:* **CHANGE / HOLD** — SRM flagged and 6 crossover workspace(s) and wide CIs detected; verify randomization before trusting global rollout.

### 3.2 European 15% Price Increase — 2×2 DiD (HC1 Robust SEs)
- **Observed DiD estimate (EU vs Non-EU, post 1 Sep):** DiD estimate = +7.2904 (95% CI [+6.7692, +7.8117], p=1.971e-165). Causal interpretation requires parallel pre-treatment trends between treated and control groups.
- *Illustrative verdict:* **KEEP (monitor Q4 closely)** — Price per surviving renewal lifted revenue per invoice; watch EU Sep churn/refund support tickets closely before any rollback.

### 3.3 Partner Referral Programme — Duplicate, Payout & Margin Audit
- **Referred workspaces (deduped):** `311` (**`7` duplicate row(s)**, duplicate payout exposure **`$455.00`**)
- **Total raw payouts:** `$20,670.00` (`$20,215.00` deduped) vs **Attributed revenue:** `$9,603.30`
- **Net contribution after deduped payouts:** **`$-10,611.70`** (`$-34.12` per workspace; 95% bootstrap CI `[$-44.32, $-22.51]`)
- *Illustrative verdict:* **CHANGE (do not stop blindly — redesign payout!)** — Pay per retained paid customer rather than flat per sign-up, and block duplicate Partner Alpha claims.

---

## 4. Dashboard SQL Audit & Retention Paradox Check

- **SQL files scanned:** `2` (caught `INNER JOIN`, `CURRENT_DATE` right-censoring, and missing refund mentions automatically!)
- **Q2 mature core-event retention (`task_completed`, Day 28–35):** **`44.3%`** (95% Wilson CI `[41.25%, 47.39%]`, `n=1000`)
- **Q3 mature core-event retention (`task_completed`, Day 28–35):** **`42.88%`** (95% Wilson CI `[39.44%, 46.38%]`, `n=779`, excluded `441` immature workspaces!)
- **Q3 inflated retention (including automated `auto_onboarding_tip`):** **`54.56%`** — demonstrates how automated post-1 Aug events create a fake retention jump!

---

## 5. Join Safety, Event Streaming & Support Ticket Spike

- **Join safety:** `workspaces` unique=`True`, `payments` unique=`True`, `payments x workspaces` fanout rows=`0`.
- **Streaming events sample:** Scanned `28` rows across `3` daily partitions (`2026-07-15` → `2026-09-15`).
- **Support tickets:** Total `148` · Monthly totals: `{'2026-05': 18, '2026-06': 20, '2026-08': 42, '2026-09': 68}` · `price_increase` theme: `{'2026-09': 39}` · `billing_payment` theme: `{'2026-06': 7, '2026-08': 28, '2026-09': 12}`.
