# Nexgile Revenue Analytics Investigation — Q2 → Q3 Revenue Decline

> **One-Command Reproduction:** `python run_all.py`  
> **Unit Tests:** `python -m unittest discover -s tests -v` (`18/18` passing)  
> **Interactive Dashboard:** Open `outputs/dashboard.html` locally in any browser (offline SVG charts, hover tooltips, **CEO View / Full View** toggle)  
> **Dataset Provenance:** Transparently labeled **`SELF-GENERATED SYNTHETIC DATASET`** (`seed=20261229`, `10` CSV files / `16,405` rows + `2` SQL files), created per instruction logged in [`DECISIONS.md`](DECISIONS.md) Entry `D-007`.

---

## Executive Snapshot

Why did net cash collected decline while sign-ups grew `+22.0%` and the headline dashboard showed higher 30-day retention?

| Metric | Q2 | Q3 | Change | Key Insight |
| :--- | ---: | ---: | ---: | :--- |
| **Sign-Ups** | `1,000` | `1,220` | **`+22.0%`** | Boosted by post-1 Aug partner referrals |
| **Net Cash Collected** | `$364,374.51` | `$346,025.71` | **`-5.04%`** | Driven mainly by annual → monthly plan mix shift (`-3.93 pp`) |
| **Failed Payment Rate** | `1.13%` | `2.19%` | **`+1.06 pp`** | Higher Q3 payment failures eroding recurring cash |
| **Refunds & Chargebacks** | `$1,834.26` | `$3,816.06` | **`+108.0%`** | Sharp jump in Q3 refunds |
| **30-Day Retention (Core Mature)** | `44.30%` | `42.88%` | **`-1.42 pp`** | Automated post-1 Aug events inflated Q3 to **`54.56%`** |

### Q2 → Q3 Revenue Bridge (Exact Additivity, `0.00 pp` Residual)

| Cause | Impact | Uncertainty Range |
| :--- | ---: | :---: |
| Legacy annual renewals timing/churn | **`+0.40 pp`** | `[-0.10, +0.90] pp` |
| Legacy monthly base (churn, refunds, failed charges, EU Sep price rise) | **`-2.81 pp`** | `[-3.21, -2.41] pp` |
| New customer annual plan shift (fewer upfront annual prepayments) | **`-3.93 pp`** | `[-4.53, -3.33] pp` |
| New customer monthly volume (`+22%` sign-ups offset by lower conversion) | **`+1.30 pp`** | `[+1.00, +1.60] pp` |
| Rounding / unexplained residual | **`0.00 pp`** | `[+0.00, +0.00] pp` |
| **TOTAL (Q2 → Q3)** | **`-5.04 pp`** | **Exact match** |

### Recommendations for the Three Q3 Initiatives

| Initiative | Verdict | Headline Evidence |
| :--- | :--- | :--- |
| **1. New Onboarding Flow** (1 Aug) | **CHANGE / HOLD** | SRM flagged (`chi2=12.10, p=0.0005043`) and `6` crossover workspaces; re-run clean 50/50 test |
| **2. Europe 15% Price Rise** (1 Sep) | **KEEP · MONITOR Q4** | 2×2 DiD (HC1) = **`+7.29`** per surviving invoice (95% CI `[+6.77, +7.81]`) |
| **3. Partner Referral Programme** (1 Aug) | **CHANGE** | Net contribution **`-$10,611.70`** after deduped payouts; `12` duplicate claims (`$455.00` exposure) |

---

## Pipeline Architecture

```mermaid
flowchart LR
    D["data/ and dashboards/"] --> A["analysis/audit.py + io_utils.py"]
    A --> R["revenue_bridge.py (Exact Bridge)"]
    A --> I["initiatives.py (SRM, DiD, Bootstrap)"]
    A --> Q["dashboards.py + events_tickets.py"]
    R --> O["run_all.py (Single Command)"]
    I --> O
    Q --> O
    O --> M["REPORT.md (5 Sections)"]
    O --> H["outputs/dashboard.html"]
    O --> J["outputs/results.json"]
```

---

## Key Deliverables & Navigation

| File | Description |
| :--- | :--- |
| **[`REPORT.md`](REPORT.md)** | **Final 5-section report:** CEO Memo, Revenue Bridge, Initiative Evidence, What the Agent Got Wrong, Not Done & Not Known |
| **[`UNDERSTANDING.md`](UNDERSTANDING.md)** | **Phase 1 pre-analysis document** — committed first (`b05c543`), permanently locked & unmodified |
| **[`DECISIONS.md`](DECISIONS.md)** | Complete update & decision log (`D-001` through `D-007`) |
| **[`run_all.py`](run_all.py)** | Single-command reproducible pipeline (zero new dependencies, 4 GB RAM-safe) |
| **[`outputs/dashboard.html`](outputs/dashboard.html)** | Offline interactive SVG dashboard (**open locally in Chrome/Edge**) |
| **[`analysis/`](analysis/)** | Modular Python package (dual DuckDB/pandas I/O, pure-NumPy stats, join-safety guards, low-RAM streaming) |
| **[`tests/test_framework.py`](tests/test_framework.py)** | `18` automated unit tests validating math, invariants, streaming, and report schema |
| **[`data/README.md`](data/README.md)** | Dataset schema, file list, and transparent provenance notice |
| **[`PIPELINE.md`](PIPELINE.md)** | Detailed engineering & reproducibility guide |
| **[`agent-conversation/session_log.md`](agent-conversation/session_log.md)** | Honest chronological record of the AI-assisted investigation & self-corrections |

---

## Quick Start (Clone & Reproduce)

```bash
git clone https://github.com/vijaaymarla-commits/nexzile.git
cd nexzile

# Run the entire investigation from raw data/ files
python run_all.py

# Run automated unit tests
python -m unittest discover -s tests -v
```

Open the interactive dashboard locally:

- **Windows:** `start outputs\dashboard.html`
- **macOS:** `open outputs/dashboard.html`
- **Linux:** `xdg-open outputs/dashboard.html`

## Engineering & Integrity Highlights

- **Zero new dependencies:** Runs purely on Python stdlib + `numpy` + `pandas` (auto-uses `duckdb` when installed).
- **4 GB RAM / low-disk ready:** Daily partitioned event streaming (`iter_event_batches`) and bounded-memory CSV reads.
- **Immutable history:** Un-squashed linear Git history starting with `UNDERSTANDING.md` locked at root commit `b05c543`.
- **Transparent limitations:** Explicitly states self-generated dataset provenance (`D-007`), compact event partition scale, English-biased ticket keywords, and Q4 renewal uncertainty in Section 5 of [`REPORT.md`](REPORT.md).
