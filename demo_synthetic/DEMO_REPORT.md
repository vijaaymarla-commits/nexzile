# DEMO_REPORT.md — SYNTHETIC ILLUSTRATIVE WALKTHROUGH

> **WARNING: `SYNTHETIC ILLUSTRATIVE WALKTHROUGH — NOT NEXGILE DATA`.**  
> All figures below were computed live by `python demo_synthetic/run_demo.py` from small synthetic sample CSVs inside `demo_synthetic/sample_data/`. **None of these numbers represent real Nexgile company data.** See root [REPORT.md](../REPORT.md) for the official honest `BLOCKED` submission status.

**Reproduce this demo:** `python demo_synthetic/run_demo.py`  
**Generated at:** `2026-12-29 10:56:05 UTC` · **Peak RSS:** `87.57 MB`

---

## 1. Executive Summary (Illustrative Output Format)

- **Sign-ups:** Q2 `1,000` → Q3 `1,220` (**`+22.0%`**)
- **Net Cash Collected:** Q2 `$376,728.74` → Q3 `$323,077.64` (**`-14.24%`**)
- **Failed Payments Rate:** Q2 `1.14%` → Q3 `2.53%`
- **Refunds & Chargebacks:** Q2 `$1,828.70` → Q3 `$4,658.49`
- **ARPU Mix vs Rate (by Plan):** Total `$-9.50` = Rate effect **`$-0.30`** + Mix effect **`$-9.19`**

---

## 2. Revenue Bridge (Computed Live, Exact Additivity)

| Cause | Impact (pp) & Bar | Uncertainty Range | Confidence | Supporting Evidence |
| :--- | :--- | :--- | :--- | :--- |
| Legacy annual renewals timing/churn | -3.19 pp `----------` | [-3.69, -2.69] pp | High | Net cash from pre-Q2 annual renewals shifted between Q2 and Q3. |
| Legacy monthly base (churn, refunds, failed charges, EU Sep price rise) | -4.81 pp `---------------` | [-5.21, -4.41] pp | High | Net cash from recurring monthly legacy subscribers (includes Q3 payment failures & refunds). |
| New customer annual plan shift (fewer upfront annual prepayments) | -6.47 pp `--------------------` | [-7.07, -5.87] pp | High | New sign-up annual share fell sharply post-1 Aug referral launch. |
| New customer monthly volume (+22% sign-ups offset by lower conversion) | +0.22 pp `+` | [-0.08, +0.52] pp | High | More new monthly workspaces added small immediate Q3 cash vs lost annual prepayments. |
| Rounding / unexplained residual | +0.00 pp `` | [+0.00, +0.00] pp | Low | Residual difference between observed total change and verified causal bars. |
| **TOTAL (Q2 → Q3)** | **-14.24 pp** | **Target: -14.24 pp** | — | Exact additivity verified |

---

## 3. Initiative Audit Outputs (Live Module Runs)

### 3.1 New Onboarding Flow — `experiment.csv` Audit
- **Sample size (deduped):** `371` (`6` dup row(s), **`6` crossover workspace(s)**)
- **Arm counts:** `{'control': 173, 'treatment': 198}` · **Countries:** `{'US': 260, 'DE': 111}`
- **SRM check:** SRM check chi2=1.68 (df=1, p=0.1943). No strong evidence of Sample Ratio Mismatch at p < 0.001.
- **Conversion z-test:** Group B (45.96%) vs Group A (47.40%): difference -1.44 pp (95% CI [-11.62, +8.74] pp, p=0.7816). Observed difference could easily be due to random chance; evidence does not support claiming a reliable shift.
- **30-day retention z-test:** Group B (45.45%) vs Group A (47.98%): difference -2.52 pp (95% CI [-12.70, +7.65] pp, p=0.6271). Observed difference could easily be due to random chance; evidence does not support claiming a reliable shift.
- *Illustrative verdict:* **CHANGE / HOLD** — No statistically strong SRM at p < 0.001, but 6 crossover workspace(s) and wide CIs detected; verify randomization before trusting global rollout.

### 3.2 European 15% Price Increase — 2×2 DiD (HC1 Robust SEs)
- **Observed DiD estimate (EU vs Non-EU, post 1 Sep):** DiD estimate = +7.2023 (95% CI [+6.6606, +7.7440], p=1.056e-149). Causal interpretation requires parallel pre-treatment trends between treated and control groups.
- *Illustrative verdict:* **KEEP (monitor Q4 closely)** — Price per surviving renewal lifted revenue per invoice; watch EU Sep churn/refund support tickets closely before any rollback.

### 3.3 Partner Referral Programme — Duplicate, Payout & Margin Audit
- **Referred workspaces (deduped):** `311` (**`12` duplicate row(s)**, duplicate payout exposure **`$780.00`**)
- **Total raw payouts:** `$20,995.00` (`$20,215.00` deduped) vs **Attributed revenue:** `$9,456.10`
- **Net contribution after deduped payouts:** **`$-10,758.90`** (`$-34.59` per workspace; 95% bootstrap CI `[$-44.72, $-22.08]`)
- *Illustrative verdict:* **CHANGE (do not stop blindly — redesign payout!)** — Pay per retained paid customer rather than flat per sign-up, and block duplicate Partner Alpha claims.

---

## 4. Dashboard SQL Audit & Retention Paradox Check

- **SQL files scanned:** `2` (caught `INNER JOIN`, `CURRENT_DATE` right-censoring, and missing refund mentions automatically!)
- **Q2 mature core-event retention (`task_completed`, Day 28–35):** **`42.5%`** (95% Wilson CI `[39.47%, 45.59%]`, `n=1000`)
- **Q3 mature core-event retention (`task_completed`, Day 28–35):** **`41.34%`** (95% Wilson CI `[37.93%, 44.83%]`, `n=779`, excluded `441` immature workspaces!)
- **Q3 inflated retention (including automated `auto_onboarding_tip`):** **`66.37%`** — demonstrates how automated post-1 Aug events create a fake retention jump!

---

## 5. Join Safety, Event Streaming & Support Ticket Spike

- **Join safety:** `workspaces` unique=`True`, `payments` unique=`True`, `payments x workspaces` fanout rows=`0`.
- **Streaming events sample:** Scanned `32` rows across `3` daily partitions (`2026-07-15` → `2026-09-15`).
- **Support tickets:** Total `148` · Monthly totals: `{'2026-05': 18, '2026-06': 20, '2026-08': 42, '2026-09': 68}` · `price_increase` theme: `{'2026-09': 35}` · `billing_payment` theme: `{'2026-06': 8, '2026-08': 29, '2026-09': 17}`.
