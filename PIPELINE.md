# PIPELINE.md — Reproducible Investigation Guide

> This guide documents the zero-dependency analytics pipeline built for **Nexgile System Test · Question 2 ("Why is revenue down?")**.  
> `README.md` is intentionally left uncommitted so the starter repository's original `README.md` will drop in cleanly without merge conflicts.

## Single Reproduction Command

```bash
python run_all.py
```

Read-only audit mode (writes nothing):

```bash
python run_all.py --check-only
```

Unit tests (uses isolated in-memory test fixtures strictly inside `tests/`):

```bash
python -m unittest discover -s tests -v
```

## Repository Layout

| Path | Purpose |
| :--- | :--- |
| `UNDERSTANDING.md` | **Phase 1 pre-analysis document** (committed first at `b05c543`, locked/immutable) |
| `DECISIONS.md` | Chronological log of updates, discoveries, blockers, and changes of direction |
| `REPORT.md` | Final 5-section report generated programmatically by `python run_all.py` |
| `run_all.py` | Single-command reproducible pipeline entrypoint |
| `analysis/config.py` | Immutable paths, constants, initiative dates, and low-RAM guardrails |
| `analysis/io_utils.py` | DuckDB-first / streaming CSV+pandas fallback I/O & join-safety assertions |
| `analysis/stats_utils.py` | Dependency-free statistics (Wilson CI, z-test, exact chi-square SRM, bootstrap, DiD HC1) |
| `analysis/audit.py` | Schema, null-rate, duplicate, date-bound, and backend readiness audit |
| `analysis/revenue_bridge.py` | Cash/refund/failed-payment reconciliation & exact additive Q2→Q3 bridge |
| `analysis/initiatives.py` | Onboarding RCT, Europe price-rise DiD, and referral contribution auditors |
| `analysis/dashboards.py` | Dashboard SQL risk scanner & right-censoring-safe Day 28–35 retention |
| `analysis/events_tickets.py` | Bounded-memory daily streaming for `data/events/` (~20M rows) & support tickets |
| `analysis/report_builder.py` | Programmatic 5-section `REPORT.md` renderer |
| `tests/test_framework.py` | Unit tests validating math, invariants, streaming, and report contract |
| `agent-conversation/` | Preserved record of the AI-assisted investigation session |

## Design Guarantees

1. **Zero new Python dependencies** — runs with stdlib + `numpy` + `pandas`, and automatically uses `duckdb` when installed.
2. **4 GB RAM / nearly-full disk safe** — streams `data/events/` one daily partition at a time; never copies raw datasets.
3. **Never modifies raw data** — strictly read-only on `data/`, `dashboards/`, and `scripts/`.
4. **Honesty by construction** — when raw files are absent, `REPORT.md` explicitly prints **`BLOCKED`** with `-6.00 pp Unexplained / Blocked` rather than fabricating figures.
