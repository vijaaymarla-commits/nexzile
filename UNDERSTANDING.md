# UNDERSTANDING.md — Pre-Analysis Assessment & Investigation Plan

> **Document Status:** `PHASE 1 — DRAFT FOR HAND-IN (LOCKED AFTER SUBMISSION)`  
> **Created:** `2026-12-29` (IST)  
> **Project:** Nexgile System Test · Question 2 — *"Why is revenue down?"*  
> **Analysis Gate:** **NO revenue analysis has been started.** No calculations, models, or data transformations have been executed. This document will **not** be modified after hand-in; all subsequent updates, corrections, and changes of direction will be recorded exclusively in `DECISIONS.md`.

---

## Epistemic Status Legend

To keep verified facts strictly separated from assumptions and unknowns, every factual statement in this document is tagged:

| Tag | Meaning |
| :--- | :--- |
| `[CONFIRMED — BRIEF]` | Stated directly in the 3-page Nexgile System Test candidate copy (`c:\Users\Vijay Marla\Downloads\New folder\WhatsApp Image 2026-12-29 at 3.59.51 PM*.jpeg`). Note: brief claims themselves may be incomplete or wrong and must be tested against raw data. |
| `[CONFIRMED — CHECKED]` | Verified directly via read-only command execution on this machine / repository during Phase 1. |
| `[HYPOTHESIS]` | Pre-data working theory to be tested, confirmed, or falsified once raw data is available. |
| `[UNKNOWN — BLOCKED]` | Cannot be verified yet because the starter repository files, schemas, and dashboard queries are not currently present (see Section G). |

---

## Executive Pre-Analysis Summary

The company sells subscription project-management software to small businesses (SMBs) on monthly and annual plans. Management faces an apparent paradox: **Q3 revenue reportedly fell 6.0% versus Q2**, even though **sign-ups rose 22%** and the **retention dashboard reports 30-day retention rising from 41% to 52%** `[CONFIRMED — BRIEF]`. Over the same quarter, the company launched three initiatives—a global **new onboarding flow** (1 August), a **partner referral programme** (1 August), and a **15% European price increase** (1 September)—and three stakeholders are already pointing fingers in conflicting directions `[CONFIRMED — BRIEF]`.

**Critical Phase 1 Blocker Discovered Before Analysis:** A read-only inspection confirmed that neither the local workspace (`c:\Users\Vijay Marla\Desktop\nexigle`) nor the target GitHub repository (`https://github.com/vijaaymarla-commits/nexzile`) currently contains the starter dataset files, `dashboards/`, `scripts/`, or `README.md` `[CONFIRMED — CHECKED]`. Furthermore, `duckdb`, `pyarrow`, `fastparquet`, and `scipy` are **not installed** in the default Python 3.14.6 environment `[CONFIRMED — CHECKED]`, contradicting the brief's assumption that DuckDB is pre-installed. **No schemas, column names, SQL queries, or numeric results have been fabricated here.** Every item requiring raw-file inspection is explicitly marked `[UNKNOWN — BLOCKED]` with a concrete verification checklist ready to execute the moment the starter repository is supplied and `UNDERSTANDING.md` is locked.

---

## A. Business Understanding

### A.1 Revenue & Subscription Business Model

- **Product & Customer:** Project-management SaaS sold to **small businesses (SMBs)** `[CONFIRMED — BRIEF]`.
- **Unit of Account:** Customer **workspaces** (each workspace represents a customer/account context; whether one company can hold multiple workspaces or whether free/trial workspaces exist is `[UNKNOWN — BLOCKED]`).
- **Pricing & Billing Plans:** Both **monthly** and **annual** plans `[CONFIRMED — BRIEF]`. Tier structure, seat-based vs flat pricing, discounts, coupons, free trials, taxes/VAT, and currency mix are `[UNKNOWN — BLOCKED]`.
- **Core SaaS Accounting Distinction (Critical for Explaining "-6.0%"):**
  In a mixed monthly/annual subscription business, four different metrics are routinely mislabeled as "revenue"—and they can move in **opposite directions** during the exact same quarter:
  1. **Bookings / Contract Value (TCV/ACV):** Total value committed at sign-up/renewal. Sensitive to annual-vs-monthly mix and new deal counts.
  2. **Invoiced / Billed Revenue:** Gross invoices issued in the period (before or after credits/taxes, depending on definition).
  3. **Recognized Revenue (Accrual / MRR-equivalent):** Revenue earned evenly over the service period (e.g., an annual plan paid up front recognizes 1/12 per month).
  4. **Cash Collected (Net Cash):** Actual succeeded charges minus refunds and chargebacks, excluding failed payments.
  - *Implication:* Until we inspect `dashboards/`, we **do not know** which of these four metrics the headline **-6.0%** measures `[UNKNOWN — BLOCKED]`.

### A.2 Reported Q2 vs Q3 Headline Paradox

| Headline Metric | Reported Q2 → Q3 Change | Status | Why This Might Be Misleading |
| :--- | :--- | :--- | :--- |
| Company revenue | **-6.0%** vs Q2 | `[CONFIRMED — BRIEF]` | Metric definition unknown (cash vs billed vs recognized vs net of refunds); calendar cutoffs and FX unverified. |
| Sign-ups | **+22%** vs Q2 | `[CONFIRMED — BRIEF]` | May include unpaid trials, duplicate/incentivized referral accounts, or low-ARPU segments that do not offset core churn. |
| 30-day retention | **41% → 52%** (+11 pp) | `[CONFIRMED — BRIEF]` | Late-Q3 cohorts (Aug/Sep) are right-censored or immature; denominators, eligibility filters, or "active" definitions may have shifted. |

*(Calendar note: exact start/end dates of Q2 and Q3, and whether Q3 is complete through 30 September or truncated, are `[UNKNOWN — BLOCKED]` pending timestamp inspection.)*

### A.3 The Three Q3 Business Initiatives & Timing

```mermaid
flowchart LR
    Q2["Q2 Baseline (Exact dates TBD)"] --> T1["Prior to 1 Aug: Onboarding A/B Test (2 countries)"]
    T1 --> A1["1 Aug (Q3): New Onboarding Global Rollout"]
    T1 --> A2["1 Aug (Q3): Partner Referral Programme Launch"]
    A1 --> S1["1 Sep (Q3): Europe 15% Price Increase"]
    A2 --> S1
    S1 --> Q3E["End of Q3 (Exact cutoff TBD)"]
```

| Initiative | Stated Timing | Scope & Mechanics | Exposure Window Inside Q3 | Key Immediate Doubt |
| :--- | :--- | :--- | :--- | :--- |
| **1. New onboarding flow** | Tested in 2 countries, then rolled out **everywhere on 1 Aug** `[CONFIRMED — BRIEF]` | Product flow change intended to improve activation/retention | ~2 months post-launch (if Q3 ends 30 Sep) | Did the 2-country test suffer from selection bias, contamination, novelty, or wrong primary metric? Does it generalize globally? |
| **2. European 15% price increase** | Launched **1 Sep** `[CONFIRMED — BRIEF]` | 15% price rise in Europe | **At most ~1 month** (1/3 of Q3!) | Mechanically too late in Q3 to explain a full **-6.0%** quarterly drop alone unless European share is huge and immediate cancellations/refunds spiked—or unless renewals/annual prepayments collapsed or pulled forward. |
| **3. Partner referral programme** | Launched **1 Aug** `[CONFIRMED — BRIEF]` | Pays partners per new workspace brought in | ~2 months post-launch | Paying **per new workspace** (rather than retained/paid LTV) creates textbook adverse incentives: low-intent sign-ups, duplicates, self-referrals, and payout drag. |

### A.4 Stakeholder Perspectives — Claims to Challenge, Not Accept

| Stakeholder | Stated View `[CONFIRMED — BRIEF]` | Likely Incentive / Blind Spot | Evidence Needed to Test |
| :--- | :--- | :--- | :--- |
| **Head of Growth** | Credits onboarding flow & referrals for `+22%` sign-ups and `41% → 52%` retention | Judged on top-of-funnel volume & dashboard retention; may ignore paid conversion, ARPU, churn, payouts, and cohort maturity | Randomized experiment audit, post-launch paid conversion, LTV/payback net of payouts, cohort-matched retention |
| **Europe Sales** | Blames the 1 Sep price rise and wants it **reversed** | Closely exposed to customer complaints & deal friction; may confuse vocal objections or normal seasonality with causal revenue loss | Pre/post Europe vs non-Europe control (DiD), price vs volume decomposition, support ticket text, cancellation & renewal rates |
| **Finance** | Wants the referral programme **stopped** | Focused on cash outflows (partner payouts) without necessarily measuring incremental contribution margin | Incremental retained revenue per referred workspace vs payout + CAC + fraud/duplicate rate vs organic/paid baseline |

*Key principle:* **Reversing the price increase or killing the referral programme prematurely is costly and hard to undo.** Every recommendation (`KEEP`, `CHANGE`, `STOP`) will weigh revenue impact, net contribution, statistical uncertainty, and reversibility.

---

## B. Data Understanding (Brief Specification vs Verified Reality)

> **Honesty Notice:** None of the files listed in the brief currently exist on disk (`c:\Users\Vijay Marla\Desktop\nexigle`) or on the remote GitHub repository (`vijaaymarla-commits/nexzile`) `[CONFIRMED — CHECKED]`. Therefore, **all column names, primary keys, foreign keys, row counts, and date formats below are explicitly unverified** and will be populated immediately upon starter-repo inspection (before any revenue modeling).

### B.1 Expected Files & On-Disk Audit Matrix

| Expected Path | Stated Purpose `[CONFIRMED — BRIEF]` | On-Disk Status `[CONFIRMED — CHECKED]` | Expected Key Entities / Join Candidates (To Verify) | Priority Data-Quality Risks to Audit Immediately |
| :--- | :--- | :--- | :--- | :--- |
| `data/workspaces.parquet` | One row per customer workspace, with country, plan, and sign-up details | `[UNKNOWN — BLOCKED]` (missing; also `pyarrow`/`fastparquet`/`duckdb` missing) | `workspace_id`, country, initial/current plan, sign-up timestamp, channel/source | Duplicate `workspace_id` rows; internal/test accounts; country nulls or code changes (e.g., UK vs GB vs EU scope); timezone drift; mutable "current plan" overwriting historical plan |
| `data/events/` | Product events, **~20M rows**, in daily files | `[UNKNOWN — BLOCKED]` (missing) | Event timestamp, `workspace_id`, user ID, event name, properties | Missing/partial daily partitions; schema drift across dates; duplicate retried events; bot/automated traffic; logging outage or instrumentation change around 1 Aug; event-time vs ingestion-time lag; **4 GB RAM constraint** (must stream/aggregate per day) |
| `data/subscriptions.csv` | Plans, prices, renewals, and cancellations | `[UNKNOWN — BLOCKED]` (missing) | `subscription_id`, `workspace_id`, plan/tier, billing interval (monthly/annual), price/currency, start/renewal/cancel timestamps, status | Multiple overlapping subscriptions per workspace; retroactive edits/backfills; price-change grandfathering flags; annual-to-monthly switches; currency symbols/FX mixing; cancellations scheduled vs effective dates |
| `data/payments.csv` | Charges, refunds, and failed payments | `[UNKNOWN — BLOCKED]` (missing) | `payment_id`, `subscription_id` or `workspace_id`, amount, currency, type (charge/refund/chargeback), status (succeeded/failed), payment timestamp, processor/error code | Duplicate charge retries inflating gross totals; positive vs negative sign convention for refunds; partial refunds; currency mismatches (EUR/GBP/USD); orphaned payments with no workspace; dunning/retry cascades; invoice date vs settlement date |
| `data/experiment.csv` | Which workspaces were in each arm of the onboarding test | `[UNKNOWN — BLOCKED]` (missing) | `workspace_id`, arm/variant (control/treatment), assignment timestamp, country/stratum | **Sample Ratio Mismatch (SRM)**; assignment after sign-up/exposure (leakage); workspaces outside the 2 test countries; users appearing in both arms (crossover); duplicate rows; rollout contamination on/after 1 Aug |
| `data/referrals.csv` | Referral links, referred workspaces, and partner payouts | `[UNKNOWN — BLOCKED]` (missing) | `referral_id`, partner ID, referral link, referred `workspace_id`, attribution timestamp, payout amount/status/date | Duplicate referrals for the same workspace; self-referrals (same email domain/IP/company); payouts for unpaid, cancelled, or refunded workspaces; retroactive attribution stealing organic sign-ups; multi-touch double-counting |
| `data/support_tickets.csv` | Support tickets, with their text | `[UNKNOWN — BLOCKED]` (missing) | `ticket_id`, `workspace_id`, created timestamp, category/tags, free text, status | Missing `workspace_id` links; spike dates (billing outage, price-increase complaints, onboarding confusion, login bugs); PII handling; non-English EU tickets (avoid naive English-only keyword counts) |
| `dashboards/` | Queries behind current revenue and retention dashboards | `[UNKNOWN — BLOCKED]` (missing) | SQL / query files, filters, CTEs, date windows | Unstated `WHERE` clauses; `INNER JOIN` fan-outs causing double counting; wrong denominators; hardcoded dates; `CURRENT_DATE` leakage; stale snapshots |
| `scripts/` | Analytics team's scripts and notes | `[UNKNOWN — BLOCKED]` (missing) | ETL / transform / reporting scripts | Undocumented exclusions, silent `fillna(0)` / `dropna()`, timezone bugs, copy-paste SQL errors |
| `README.md`, `data/README.md` | Analytics team's documentation and schema notes | `[UNKNOWN — BLOCKED]` (missing) | Dictionary, known caveats, definitions | Docs may be outdated or contradict actual data/code — **verify every claim against raw rows** |

### B.2 Conceptual Data Relationships (Pending Schema Confirmation)

```mermaid
erDiagram
    WORKSPACES ||--o{ SUBSCRIPTIONS : "expected join on workspace_id (TBD)"
    WORKSPACES ||--o{ PAYMENTS : "expected join via workspace_id or subscription_id (TBD)"
    SUBSCRIPTIONS ||--o{ PAYMENTS : "expected 1-to-many charges/refunds (TBD)"
    WORKSPACES ||--o{ EVENTS : "expected 1-to-many daily logs (TBD)"
    WORKSPACES ||--o| EXPERIMENT : "expected 0-or-1 test assignment (TBD)"
    WORKSPACES ||--o{ REFERRALS : "expected attribution/payout link (TBD)"
    WORKSPACES ||--o{ SUPPORT_TICKETS : "expected 0-to-many tickets (TBD)"
```

*Join-safety rule for Phase 2:* Never assume any relationship above is strictly 1-to-1 or 1-to-many. Before every join, assert key uniqueness (`COUNT(*) == COUNT(DISTINCT key)`), unmatched-key rate, and post-join row-count invariance so we **cannot accidentally double-count revenue**.

### B.3 Systematic Timestamp & Data-Quality Checks Planned

1. **Uniqueness & Deduplication:** Exact duplicates and business-key duplicates across every CSV/parquet table and sampled event partitions.
2. **Completeness & Null Rates:** Null/empty rates per column, stratified by **month** and **country** (to catch sudden instrumentation regressions).
3. **Date Bounds & Continuity:** Min/max timestamps, daily row-count time series for gaps/spikes, timezone offsets (UTC vs local EU/US), and date-boundary alignment (inclusive vs exclusive Q2/Q3 cutoffs).
4. **Domain & Sign Sanity:** Negative/zero prices, extreme outliers, currency codes, refund sign conventions, future timestamps, `cancel_date < start_date`, `payment_date < signup_date`.
5. **Entity Integrity & Leakage:** Orphaned `workspace_id` / `subscription_id` references across tables; test/demo/internal accounts; cross-table country disagreements.
6. **Join Fan-Out Audit:** Check `referrals.csv` and `subscriptions.csv` for multi-row workspaces before aggregating revenue.

---

## C. Dashboard Understanding & Doubt Register

> **Honesty Notice:** The actual dashboard queries inside `dashboards/` have **not yet been inspected** `[UNKNOWN — BLOCKED]`. Once supplied, we will read every line, reproduce the dashboard outputs verbatim, and compare them against independent clean-room calculations.

Before trusting *any* dashboard headline, we explicitly flag these methodological doubts:

### C.1 Revenue Dashboard (`-6.0%` Q3 vs Q2) — What We Doubt

| Question / Potential Trap | Failure Mechanism | How We Will Check |
| :--- | :--- | :--- |
| **Metric definition** | Is it gross charges, net cash collected, invoiced, bookings, or accrued/recognized revenue? | Read `dashboards/` SQL verbatim and compute all four definitions side by side from `payments.csv` + `subscriptions.csv`. |
| **Annual vs monthly timing** | A shift from annual upfront plans to monthly plans sharply depresses Q3 **cash collected** even if underlying MRR is flat or growing. | Decompose Q2 vs Q3 cash vs recognized MRR split by billing interval (`monthly` vs `annual`). |
| **Refunds, chargebacks & retries** | Including failed attempts overstates revenue; netting refunds in payment month vs original charge month shifts revenue across Q2/Q3. | Separate gross succeeded charges, failed payments, refunds (by refund date vs charge date), and chargebacks. |
| **Partner payout deduction** | Did Finance or a dashboard subtract referral payouts as "contra-revenue", or omit them completely? | Check whether `referrals.csv` is joined into revenue SQL; report both pre-payout revenue and post-payout contribution. |
| **Join fan-out / double counting** | Joining `payments` to `subscriptions` or `referrals` on a non-unique key inflates Q2 or Q3 unpredictably. | Compare row counts and sum of amounts before and after every join. |
| **Currency / FX handling** | Summing raw EUR, GBP, and USD numbers without conversion—or applying a single Q3 FX rate—creates phantom drops. | Inspect currency column(s) and check FX trends across Q2/Q3 if multi-currency. |
| **Date boundaries / partial quarter** | Incomplete Q3 data (missing late-September days), off-by-one `<` vs `<=` filters, or timezone drift shifting 1 Jul / 30 Sep. | Check daily payment/event counts through Q2 and Q3 boundaries; compare exact day counts (91 vs 92 days). |

### C.2 Retention Dashboard (`41% → 52%` 30-day retention) — What We Doubt

| Question / Potential Trap | Failure Mechanism | How We Will Check |
| :--- | :--- | :--- |
| **Cohort maturity / right-censoring** | Workspaces signed up in September have **not yet lived 30 days** by end of Q3; excluding or misclassifying them biases the rate upward. | Require a full 30-day observation window for every workspace in both Q2 and Q3 cohorts; compare identical mature windows. |
| **Changed denominator** | Filtering out bounced/unactivated sign-ups, non-paying accounts, or referral accounts raises retention mechanically without real improvement. | Recompute with strict all-sign-ups denominator vs paid-only vs onboarding-completed denominators. |
| **Changed "active" event definition** | New onboarding flow (1 Aug) may emit extra automated events on signup/day-30, or dashboards may count email/system events as user activity. | Inspect event types before vs after 1 Aug in `data/events/`; compare "any event" vs meaningful core product action (e.g., task/project update). |
| **Calendar vs rolling window / overlap** | Counting activity in `[day 1, day 30]` vs `[day 30, day 60]` vs `>= day 30` (ever returned) inflates retention for older cohorts. | Replicate exact query window and compare with standard Day-30 / Day-28-to-35 cohort retention. |
| **Selection bias / survivorship** | If the dashboard joins `workspaces` inner-joined to `payments` or `experiment`, churned/failed customers vanish from the denominator. | Check `INNER JOIN` vs `LEFT JOIN` and verify eligible cohort counts match raw sign-ups. |
| **Unit of retention (user vs workspace vs revenue)** | Higher logo/workspace retention for tiny/free/referral accounts can coincide with **falling revenue retention** if big/annual accounts churn. | Compute workspace retention, paid retention, AND **Net Revenue Retention (NRR)** / Gross Revenue Retention (GRR). |

### C.3 Sign-Ups Headline (`+22%`) — What We Doubt

- Are duplicates, bot/spam accounts, free/unpaid trials, or partner-gamed referrals inflating raw sign-ups `[HYPOTHESIS]`?
- Did **paid** new workspaces actually grow 22%, or only **total** workspaces `[UNKNOWN — BLOCKED]`?

---

## D. Ranked Hypotheses (Pre-Data Priors)

> These hypotheses are ranked **before seeing any raw data**, based solely on the brief's clues, SaaS revenue mechanics, and initiative launch dates. Ranks and priors **will** change immediately when evidence arrives—all updates will be logged in `DECISIONS.md`.

| Rank | Hypothesis | Pre-Data Likelihood | Could It Explain -6.0% Alone? | Explains `+22%` Sign-Ups & `41%→52%` Retention Paradox? | Confirming Evidence | Disconfirming Evidence | First Check (Phase 2) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Billing Interval / Plan Mix Shift (Annual → Monthly) or Timing Distortion** (incl. cash vs recognized gap) | **High** | Yes (for cash/bookings; partial for accrued) | **Yes** — more sign-ups & retained logos on cheaper monthly plans cut upfront Q3 cash sharply | Drop in annual plan share or renewal prepayments in Q3; Q3 **cash** drops much more than normalized **MRR**; lower revenue per new/renewing workspace | Annual share and MRR-to-cash ratio are stable Q2→Q3, and recognized MRR also falls ~6.0% | Split Q2 & Q3 revenue by `monthly` vs `annual` and compare cash vs recognized revenue |
| **2** | **Dashboard Metric / Cohort / Event-Definition Artifacts** (immature cohorts, numerator/denominator shift, automated events) | **High** | Unlikely for revenue alone; **very high** for retention `41%→52%` | **Yes** — directly explains why dashboards contradict business reality | Dashboard SQL contains right-censoring, inner-join drops, duplicate fan-outs, or counts new onboarding/system events as "active"; corrected retention shows flat/lower rate | Independent clean-room SQL reproduces both `-6.0%` and `41%→52%` on mature, identical cohorts & meaningful events | Read `dashboards/` SQL & independently rebuild Q2/Q3 revenue and cohort retention |
| **3** | **Payment Failures, Refunds, or Chargeback Spike** (e.g., EU gateway/SCA/card issue, billing bug, or price-hike chargebacks) | **Medium–High** | Yes (potentially large if gateway outage/bug) | **Yes** — workspaces look "signed up" or "active" in product events even while payments fail | Jump in failed payment rate, specific error codes, retry drops, or refund/chargeback amounts clustered in Q3 dates/regions; support tickets citing billing errors | Failed/refunded share and error codes remain flat Q2→Q3; gross vs net revenue fall identically | Daily time series of payment statuses, error codes, refunds, and chargebacks by country |
| **4** | **Core / Legacy Cohort Churn, Non-Renewals, or Downgrades** (masked by `+22%` new sign-ups) | **Medium–High** | Yes | **Yes** — influx of new cohorts masks elevated churn or tier downgrades among high-ARPU legacy/annual Q2 customers | Higher cancellation/non-renewal rate or downgrade volume in established/annual/high-value cohorts; GRR/NRR drop below Q2 baseline | Legacy-cohort GRR/NRR and downgrade rates are flat or improving | Cohort revenue waterfall (Starting + New + Expansion − Contraction − Churn) |
| **5** | **Partner Referral Programme Quality / Abuse / Attribution / Payout Drag** (launched 1 Aug) | **Medium** | Unlikely alone for top-line revenue (unless payouts netted as contra-revenue); **high** for net contribution | **Yes** — explains `+22%` sign-ups with weak monetization and/or duplicate/incentivized accounts | Spike in low-ARPU, zero-payment, duplicate, or self-referred workspaces after 1 Aug; payout costs exceed net retained revenue; organic cannibalization | Referred cohorts convert, retain, and pay at/above other channels with clean attribution and positive ROI | Audit `referrals.csv` duplicates, conversion, churn, ARPU, and net contribution vs channels |
| **6** | **New Onboarding Flow Regression / Flawed Experiment Rollout** (launched 1 Aug) | **Medium** | Moderate (2 months exposure on *new* cohorts only—unlikely to sink entire base by 6% unless it also affected existing users or trials) | Partially — could boost **event-based** 30-day retention while hurting paid conversion / activation-to-paid | SRM/contamination/selection bias in `experiment.csv`; treatment lowers paid conversion or annual plan selection despite higher event counts; global rollout diverges from 2-country test | Clean, balanced RCT shows treatment lifts *both* paid conversion and retained revenue globally post-1 Aug | Audit `experiment.csv` balance/SRM/dates; compare conversion, plan mix & revenue per entrant |
| **7** | **European 15% Price Increase Backlash** (launched 1 Sep) | **Low–Medium** (for Q3 total; **High** risk going into Q4) | **Low alone** (only 1 month of Q3 exposure—check math once EU share is known!) | Partially — EU cancellations/refunds hurt Sep revenue without necessarily lowering Jul–Aug sign-ups | Disproportionate Sep spike in EU cancellations, refunds, failed renewals, or downgrades vs non-EU control; EU revenue falls net of +15% price effect; ticket spike on price | EU revenue holds flat or rises in Sep (price gain ≥ volume loss); EU trend mirrors non-EU control | DiD comparison: Europe vs non-Europe pre/post 1 Sep; decompose price vs volume vs mix |
| **8** | **Customer Mix Shift (Geography / SMB Size / Plan Tier / Channel Dilution)** | **Medium** | Partial (compounding factor) | **Yes** — shifting toward smaller/cheaper geographies or channels lifts logo counts while cutting ARPU | Lower average revenue per paying workspace across Q3 cohorts driven by composition (e.g., Mix effect > Rate effect) | Within-segment ARPU drops equally across every country, plan, and channel | Oaxaca/kitagawa-style Mix vs Rate decomposition on Q2→Q3 ARPU |
| **9** | **Data Engineering / Logging / Join / Cutoff Bugs** (missing files, duplicate rows, timezone shift) | **Low–Medium** | Yes (if missing days or broken join) | **Yes** — missing Sep days or broken partition cuts Q3 revenue while skewing retention | Gaps in daily payment/event files, duplicate Q2 rows, schema changes, truncated Q3 end date | Complete daily continuity, balanced 91/92-day quarters, clean unique keys | Row-count & date-continuity audit on every file |
| **10** | **Seasonality, Macro/Competitive Pressure, or FX Fluctuations** | **Low–Medium** | Partial | Partially (summer SMB slowdown affects renewals/expansions; unlikely to cause `+22%` sign-ups alone) | Uniform slowdown across non-initiative countries/cohorts in Jul–Aug; FX rate shift between EUR/GBP and reporting currency | Sharp step-changes exactly aligned to 1 Aug / 1 Sep initiative dates or specific segments | Check country-level monthly trends & FX rates (if multi-currency) |

---

## E. Analytical Approaches — Comparing Genuinely Different Options

We evaluate **three genuinely different ways** to investigate the `-6.0%` decline and the three initiatives:

| Dimension | Approach 1: **Top-Down Financial Waterfall & Cohort-Normalized Decomposition** | Approach 2: **Quasi-Experimental / Causal Bottom-Up Initiative Attribution** | Approach 3: **Event-Log-First Behavioral Funnel & Micro-Simulation** |
| :--- | :--- | :--- | :--- |
| **Core Idea** | Start from `payments.csv` + `subscriptions.csv`. Reconcile cash vs billed vs recognized revenue and build an exact additive bridge (`Starting + New + Expansion − Contraction − Churn − Refunds/Failures ± Mix ± FX`). | Start from `experiment.csv`, `referrals.csv`, and EU/non-EU panels. Estimate causal treatment effects via RCT checks, Difference-in-Differences (DiD), Interrupted Time Series (ITS), and incremental margin analysis. | Start from the ~20M rows in `data/events/`. Reconstruct step-by-step user funnels, activation milestones, and session behavior across Q2/Q3 to explain *why* retention rose and where users drop off. |
| **Primary Strengths** | Guarantees the bridge **adds up exactly to -6.0 pp** with no double-counting; immediately spots accounting/timing/refund/mix distortions; ultra-low RAM (small CSVs). | Best for **KEEP / CHANGE / STOP** decisions; directly separates initiative effects from seasonality and confounding; quantifies statistical uncertainty (CIs, tests). | Uncovers silent product bugs, instrumentation changes, automated-event inflation, and UX friction invisible in billing tables. |
| **Primary Weaknesses** | Descriptive, not causal—cannot isolate whether EU churn was caused by the price rise or macro trend, or whether referrals cannibalized organic sign-ups. | Blind to aggregate accounting bugs, payment outages, or legacy churn outside the 3 initiatives; risk of summing overlapping causal estimates past `-6.0 pp`. | **Very expensive on 4 GB RAM & nearly full disk** (~20M rows); slow iteration; high risk of losing weeks in behavioral noise before confirming whether revenue actually fell. |
| **Memory / Compute Fit** | **Excellent** (KB–MB working sets) | **Very Good** (aggregated workspace-level panels) | **Poor if run naively** (requires daily partitioned streaming) |
| **Falsifiability** | High (exact arithmetic reconciliation) | High (placebo tests, SRM, pre-trend checks) | Medium (requires clear event dictionary first) |

### Preferred Approach: **Sequenced Hybrid (`Approach 1 → Approach 2 → Targeted Approach 3`)**

**Why this sequence wins:**
1. **Never diagnose causes before verifying the accounting.** Running Approach 1 first confirms *exactly what `-6.0%` measures*, reconciles all four revenue metrics, eliminates join/duplicate bugs, and bounds every major bucket (new, renewal, churn, expansion, contraction, refunds, failed payments, mix). That guarantees our final revenue bridge adds up strictly to **`-6.0 pp`** (with any residual shown transparently as **Unexplained**).
2. **Use Approach 2 for decisions, not speculation.** Once the buckets are clean, apply targeted causal/quasi-experimental methods to each initiative (`experiment.csv` audit for onboarding, DiD/pre-post price-vs-volume for Europe, incrementality & unit economics for referrals) to produce defensible `KEEP` / `CHANGE` / `STOP` recommendations with uncertainty ranges.
3. **Run Approach 3 surgically, not exhaustively.** Touch `data/events/` **only** via daily streaming/partitioned aggregations (never loading 20M rows into RAM) to answer specific questions raised by Approaches 1 & 2—most importantly validating the `41% → 52%` retention dashboard and checking for 1 Aug instrumentation/onboarding changes.
4. **Add qualitative triangulation via `support_tickets.csv`** after quantitative anomaly dates are identified, to confirm real customer-reported mechanisms (billing errors, EU price pushback, onboarding confusion).

---

## F. Priority-Ordered Investigation Plan

| Priority | Phase / Workstream | Core Actions | Exit Criterion / Deliverable |
| :--- | :--- | :--- | :--- |
| **P0** | **Data Access, Environment & Schema Audit** *(Blocked until starter repo supplied)* | Inspect all files, `README.md`, `data/README.md`, `dashboards/`, `scripts/`. Confirm exact columns, row counts, date ranges, currencies, null rates, duplicates, and join cardinality. Verify parquet/query tooling without adding unauthorized dependencies. | Verified data dictionary + DQ issues log (any gaps vs brief logged in `DECISIONS.md`). |
| **P1** | **Dashboard Reproduction & Metric Definition Lock** | Read `dashboards/` SQL verbatim. Independently reproduce `-6.0%` revenue, `+22%` sign-ups, and `41% → 52%` 30-day retention. Compare gross vs net vs cash vs recognized vs bookings. Lock consistent Q2/Q3 boundaries. | Exact reconciliation showing what dashboards actually measure and every bug/bias found. |
| **P2** | **Top-Down Revenue Bridge (Core `-6.0 pp` Explanation)** | Build additive Q2→Q3 revenue bridge: billing interval (`monthly` vs `annual`), new, renewal, expansion, contraction, churn, refunds, failed payments, FX, country/channel/tier mix. Quantify uncertainty ranges (bootstrap/sensitivity where estimated). | Complete bridge summing to **exactly `-6.0 pp`**, with honest `Unexplained` bar if needed. |
| **P3** | **Initiative A — New Onboarding Flow** | Audit `experiment.csv` (SRM via chi-square, covariate balance, country restriction, assignment timing, crossover, 1 Aug contamination). Compare conversion, plan mix, ARPU, and retention (mature cohorts). Compare RCT vs global post-1 Aug actuals. | Evidence-backed `KEEP` / `CHANGE` / `STOP` + monitoring metrics + CIs. |
| **P4** | **Initiative B — Europe 15% Price Increase** | Compare Europe vs non-Europe control pre/post 1 Sep (DiD check with pre-trend test). Decompose revenue change into price effect vs volume/churn/downgrade/failed-renewal effect vs mix. Check segment heterogeneity (monthly vs annual, legacy vs new). | Evidence-backed `KEEP` / `CHANGE` / `STOP` + Q4 annualized risk estimate. |
| **P5** | **Initiative C — Partner Referral Programme** | Audit `referrals.csv` for duplicates, self-referrals, retroactive attribution, unpaid payouts. Compare referred vs organic/other channels on conversion, retention, ARPU, churn, and **net contribution after payouts**. Test incrementality/cannibalization. | Evidence-backed `KEEP` / `CHANGE` / `STOP` + payout redesign note if applicable. |
| **P6** | **Targeted Events & Support-Ticket Triangulation** | Stream `data/events/` **one daily file at a time** (low-RAM mode) to verify retention event definitions, activation funnels, and 1 Aug logging changes. Summarize `support_tickets.csv` spikes/themes around anomaly dates (mindful of non-English EU tickets). | Behavioral validation of retention paradox + customer voice confirmation. |
| **P7** | **Statistical Validation, Reproducibility & Final Reporting** | Run appropriate tests (proportion z-tests, chi-square SRM/independence, bootstrap CIs, DiD with robust SEs) with plain-English CEO interpretations. Package single-command reproducible pipeline. Draft `REPORT.md` (5 exact sections), update `DECISIONS.md`, preserve `agent-conversation/`, verify clean-checkout run, commit intact history. | Final hand-in package passing every checklist item. |

### F.1 Low-Memory (4 GB RAM) & Low-Disk Execution Strategy

Even though this host currently has more RAM/disk (see Section G), **all analysis code will be engineered to respect the brief's 4 GB RAM / nearly-full disk constraint** so it reproduces reliably anywhere:

- **Zero full-load of `events/`:** Never concatenate all daily event files into a single pandas DataFrame; stream day-by-day, selecting only needed columns and aggregating immediately to compact `(date, workspace_id, event_type)` summaries.
- **No unnecessary copies of raw data:** Never rewrite raw CSV/parquet datasets into duplicate staging files on disk; keep intermediate outputs compact (aggregated summary tables only, KB–low MB).
- **Explicit memory hygiene:** Use categorical/compact dtypes where pandas is used, `chunksize` for large CSVs if needed, and deterministic seeds for any bootstrap CIs.
- **Single-command reproducibility:** All numbers in `REPORT.md` will be generated programmatically by one CLI command documented at the top of `REPORT.md`, without modifying raw data or adding new dependencies.

### F.2 Planned Statistical Interpretation Standard

For every test run in Phases 2–6, we will report in plain business English:
1. **What was tested** (e.g., paid conversion rate, SRM, EU vs non-EU trend).
2. **Why it was tested** (specific decision at stake).
3. **Result + effect size + uncertainty range** (not just a p-value; distinguish statistical significance from business materiality).
4. **Assumption limits & causal discipline** (explicitly refusing to claim causation from observational comparisons alone).

---

## G. Verified Environment & Readiness Audit (Blockers Before Phase 2)

All entries below were directly checked on `2026-12-29` `[CONFIRMED — CHECKED]`:

| Check | Brief / Prompt Expectation | Actual Verified State | Impact & Action Needed |
| :--- | :--- | :--- | :--- |
| **Local workspace** (`c:\Users\Vijay Marla\Desktop\nexigle`) | Contains starter repository (`data/`, `dashboards/`, `scripts/`, `README.md`, `data/README.md`) | **Empty directory** (no files, no `.git`) | **Blocker:** Starter repository/data must be placed or cloned before Phase 2 can inspect real schemas & run analysis. |
| **Target GitHub remote** (`https://github.com/vijaaymarla-commits/nexzile`) | Repository to develop and push work into | **Reachable but empty** (`git ls-remote` returned zero refs/commits) | Initialize cleanly with full un-squashed history starting from this `UNDERSTANDING.md` commit. Confirm whether starter data lives in another repo/folder. |
| **Assessment brief** (`c:\Users\Vijay Marla\Downloads\New folder`) | Task instructions | **Found:** 3 JPEGs — Nexgile System Test · Question 2 (Pages 1–3 of 3) | Fully read and aligned with prompt instructions. |
| **Python & packages** | "Python with pandas and DuckDB installed; do not add new dependencies" | `Python 3.14.6`, `pandas 3.1.1`, `numpy 2.5.5`, `sqlite3 3.50.4` (stdlib), `psutil 7.2.2`. **`duckdb: NOT installed`**, **`pyarrow: NOT installed`**, **`fastparquet: NOT installed`**, **`scipy: NOT installed`** | **Blocker for parquet & DuckDB:** Without adding dependencies, `data/workspaces.parquet` cannot be read directly, and statistical functions must use `numpy`/stdlib (feasible) or an alternate venv that already has `duckdb`/`pyarrow`. Need user guidance on which Python environment to use. |
| **Host hardware** | "4 GB of memory, and the disk is nearly full" | `RAM: 16.82 GB total (7.27 GB available, 56.8% used)` · `Disk C: 509.72 GB total (350.81 GB free, 31.2% used)` | Discrepancy noted honestly. Code will still be optimized strictly for **4 GB RAM / minimal disk** per brief requirements. |
| **Git tooling & identity** | Commit regularly; never squash/rewrite | `git 2.56.1.windows.1`; user configured locally | Ready to commit Phase 1 cleanly. |

### Items Required to Unlock Phase 2

1. **Starter repository / raw data path or URL** containing `data/`, `dashboards/`, `scripts/`, `README.md`, and `data/README.md`.
2. **Environment confirmation:** Whether another Python venv/machine has `duckdb` (and parquet support) installed, or how to proceed without adding new dependencies.
3. **Explicit confirmation** that `UNDERSTANDING.md` has been handed in and locked (per assessment rule: *do not start revenue analysis until confirmed*).

---

## Hand-In Lock Declaration

- **Phase 1 complete:** Business framing, stakeholder audit, expected-data & quality matrix, dashboard doubt register, 10 ranked pre-data hypotheses, 3 distinct analytical approaches, priority-ordered low-RAM investigation plan, and verified environment/blocker audit.
- **Zero analysis executed:** No revenue calculations, hypothesis tests, initiative evaluations, or fabricated schema assumptions are included.
- **Immutability commitment:** Once confirmed handed in, **`UNDERSTANDING.md` will remain untouched**. Any new information discovered when the actual repository/data arrives will be recorded as a formal entry in `DECISIONS.md`.
