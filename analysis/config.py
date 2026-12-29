"""Configuration and immutable paths for the Nexgile investigation."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Tuple


REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
DASHBOARDS_DIR = REPO_ROOT / "dashboards"
SCRIPTS_DIR = REPO_ROOT / "scripts"
OUTPUTS_DIR = REPO_ROOT / "outputs"
REPORT_PATH = REPO_ROOT / "REPORT.md"

# Deterministic RNG seed for all bootstrap intervals and resampling.
RANDOM_SEED = 20261229
BOOTSTRAP_ITERATIONS = 2000

# Reported headline benchmarks from the assessment brief (used ONLY for comparison,
# never as substitutes for raw-data calculations).
BRIEF_HEADLINES = {
    "revenue_change_pct": -6.0,
    "signup_change_pct": 22.0,
    "retention_30d_q2_pct": 41.0,
    "retention_30d_q3_pct": 52.0,
}

# Expected initiative launch month-day pairs (exact year inferred from raw data).
INITIATIVE_MONTH_DAYS: Dict[str, Tuple[int, int]] = {
    "onboarding_global_launch": (8, 1),   # 1 August
    "referral_programme_launch": (8, 1),  # 1 August
    "europe_price_increase": (9, 1),      # 1 September
}

# Expected starter files from the assessment brief.
EXPECTED_ITEMS = [
    ("data/workspaces.parquet", "file"),
    ("data/events", "dir"),
    ("data/subscriptions.csv", "file"),
    ("data/payments.csv", "file"),
    ("data/experiment.csv", "file"),
    ("data/referrals.csv", "file"),
    ("data/support_tickets.csv", "file"),
    ("dashboards", "dir"),
    ("scripts", "dir"),
    ("README.md", "file"),
    ("data/README.md", "file"),
]

# Conservative ISO-2 / name sets for European market detection (verified against raw
# country values during Phase 2 audit before being relied upon).
EUROPE_COUNTRY_TOKENS = frozenset({
    "at", "austria", "be", "belgium", "bg", "bulgaria", "ch", "switzerland",
    "cy", "cyprus", "cz", "czechia", "czech republic", "de", "germany",
    "dk", "denmark", "ee", "estonia", "es", "spain", "eu", "europe",
    "fi", "finland", "fr", "france", "gb", "uk", "united kingdom", "gr", "greece",
    "hr", "croatia", "hu", "hungary", "ie", "ireland", "is", "iceland",
    "it", "italy", "lt", "lithuania", "lu", "luxembourg", "lv", "latvia",
    "mt", "malta", "nl", "netherlands", "no", "norway", "pl", "poland",
    "pt", "portugal", "ro", "romania", "se", "sweden", "si", "slovenia",
    "sk", "slovakia",
})

# Low-memory guardrails matching the 4 GB RAM target environment.
DEFAULT_CSV_CHUNKSIZE = 100_000
MAX_SAMPLE_ROWS_AUDIT = 50_000


@dataclass(frozen=True)
class RuntimeConfig:
    """Resolved runtime parameters for a single reproducible pipeline run."""

    repo_root: Path = REPO_ROOT
    data_dir: Path = DATA_DIR
    dashboards_dir: Path = DASHBOARDS_DIR
    scripts_dir: Path = SCRIPTS_DIR
    outputs_dir: Path = OUTPUTS_DIR
    report_path: Path = REPORT_PATH
    random_seed: int = RANDOM_SEED
    bootstrap_iters: int = BOOTSTRAP_ITERATIONS
    csv_chunksize: int = DEFAULT_CSV_CHUNKSIZE
    column_overrides: Dict[str, Dict[str, str]] = field(default_factory=dict)
