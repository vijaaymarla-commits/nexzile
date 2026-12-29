# Data Directory (`data/README.md`)

> **Provenance Notice (see `DECISIONS.md` Entry `D-007`):**  
> Per user instruction on `2026-12-29` (*"use our own dataset"*), these files are a deterministic, **self-generated synthetic SaaS dataset** (`seed=20261229`) modeling Nexgile Question 2's Q2→Q3 business problem. They are **not** confidential/proprietary Nexgile customer records. Treat them as immutable raw inputs — `run_all.py` never modifies files in `data/`.

## Files

| File | Description | Format Note |
| :--- | :--- | :--- |
| `workspaces.csv` | One row per new Q2/Q3 workspace (`2,220` rows) | Stored as CSV instead of `.parquet` because `duckdb`, `pyarrow`, and `fastparquet` are not installed (Rule #6 forbids adding dependencies) |
| `subscriptions.csv` | Legacy & new subscription plan records (`2,787` rows) | CSV |
| `payments.csv` | Charges, failed attempts, and refunds (`9,559` rows) | CSV |
| `experiment.csv` | Two-country onboarding A/B test assignments & outcomes (`377` rows, incl. intentional duplicate/crossover rows for audit testing) | CSV |
| `referrals.csv` | Partner referral attributions & flat payouts (`318` rows, incl. duplicate Partner Alpha claims for audit testing) | CSV |
| `events/` | Daily event partitions (`2026-07-15.csv`, `2026-08-15.csv`, `2026-09-15.csv`) | Compact representative partitions for low-RAM streaming verification |
| `events_retention_sample.csv` | Workspace-level core (`task_completed`) & automated (`auto_onboarding_tip`) day-30 events (`968` rows) | CSV |
| `support_tickets.csv` | Monthly support tickets with text bodies (`148` rows) | CSV |

## Regeneration

The deterministic generator lives in `demo_synthetic/run_demo.py` (`SEED = 20261229`). Raw files inside `data/` are kept unchanged during analysis.
