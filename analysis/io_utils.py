"""Dual-backend, low-memory I/O utilities and join-safety assertions.

Design goals:
- Zero new dependencies: automatically uses DuckDB if already installed,
  otherwise falls back to streaming CSV / pandas / sqlite3.
- Strict 4 GB RAM hygiene: never loads all ~20M rows of data/events/ at once.
- Fail-loud join checks: prevents accidental double-counting of revenue.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

import pandas as pd


class DataUnavailableError(RuntimeError):
    """Raised when a required dataset or reader backend is unavailable."""


def available_backends() -> Dict[str, bool]:
    """Detect already-installed analytics backends without importing heavy extras."""
    return {
        "duckdb": importlib.util.find_spec("duckdb") is not None,
        "pyarrow": importlib.util.find_spec("pyarrow") is not None,
        "fastparquet": importlib.util.find_spec("fastparquet") is not None,
        "scipy": importlib.util.find_spec("scipy") is not None,
        "psutil": importlib.util.find_spec("psutil") is not None,
    }


def memory_snapshot_mb() -> Dict[str, Optional[float]]:
    """Return current process RSS and available system memory in MB (if psutil present)."""
    if importlib.util.find_spec("psutil") is None:
        return {"process_rss_mb": None, "system_avail_mb": None, "system_total_mb": None}
    import psutil  # type: ignore

    proc = psutil.Process()
    vm = psutil.virtual_memory()
    return {
        "process_rss_mb": round(proc.memory_info().rss / (1024 * 1024), 2),
        "system_avail_mb": round(vm.available / (1024 * 1024), 2),
        "system_total_mb": round(vm.total / (1024 * 1024), 2),
    }


def open_duckdb_connection(memory_limit: str = "2GB"):
    """Open an in-memory DuckDB connection bounded for 4 GB RAM machines."""
    if not available_backends()["duckdb"]:
        return None
    import duckdb  # type: ignore

    con = duckdb.connect(database=":memory:")
    con.execute(f"SET memory_limit = '{memory_limit}'")
    con.execute("SET preserve_insertion_order = false")
    return con


def read_parquet_safe(path: Path, columns: Optional[Sequence[str]] = None) -> pd.DataFrame:
    """Read a parquet file using DuckDB, PyArrow, or fastparquet (zero new installs)."""
    if not path.exists():
        raise DataUnavailableError(f"Missing parquet file: {path}")

    backends = available_backends()
    if backends["duckdb"]:
        con = open_duckdb_connection()
        try:
            col_sql = ", ".join(f'"{c}"' for c in columns) if columns else "*"
            safe_path = str(path).replace("'", "''")
            return con.execute(f"SELECT {col_sql} FROM read_parquet('{safe_path}')").df()
        finally:
            con.close()

    if backends["pyarrow"] or backends["fastparquet"]:
        return pd.read_parquet(path, columns=list(columns) if columns else None)

    raise DataUnavailableError(
        f"Cannot read {path}: none of duckdb, pyarrow, or fastparquet is installed. "
        "Rule #6 forbids adding new dependencies automatically; run inside an environment "
        "with DuckDB/PyArrow pre-installed."
    )


def read_csv_safe(
    path: Path,
    usecols: Optional[Sequence[str]] = None,
    low_memory: bool = True,
) -> pd.DataFrame:
    """Read a CSV file safely with explicit missing-file reporting."""
    if not path.exists():
        raise DataUnavailableError(f"Missing CSV file: {path}")
    return pd.read_csv(path, usecols=list(usecols) if usecols else None, low_memory=low_memory)


def iter_csv_chunks(
    path: Path,
    chunksize: int = 100_000,
    usecols: Optional[Sequence[str]] = None,
) -> Iterator[pd.DataFrame]:
    """Yield bounded-memory chunks from a CSV file."""
    if not path.exists():
        raise DataUnavailableError(f"Missing CSV file: {path}")
    yield from pd.read_csv(
        path,
        chunksize=chunksize,
        usecols=list(usecols) if usecols else None,
        low_memory=True,
    )


def list_event_files(events_dir: Path) -> List[Path]:
    """Discover daily event partition files (parquet or csv/csv.gz/ndjson)."""
    if not events_dir.exists() or not events_dir.is_dir():
        return []
    supported = (".parquet", ".csv", ".gz", ".json", ".jsonl", ".ndjson")
    files = [
        p for p in sorted(events_dir.rglob("*"))
        if p.is_file() and p.name.lower().endswith(supported)
    ]
    return files


def iter_event_batches(
    events_dir: Path,
    chunksize: int = 100_000,
    columns: Optional[Sequence[str]] = None,
) -> Iterator[Tuple[Path, pd.DataFrame]]:
    """Stream daily event files one partition at a time to stay well inside 4 GB RAM."""
    for path in list_event_files(events_dir):
        lower = path.name.lower()
        if lower.endswith(".parquet"):
            yield path, read_parquet_safe(path, columns=columns)
        elif lower.endswith(".csv") or lower.endswith(".csv.gz"):
            for chunk in iter_csv_chunks(path, chunksize=chunksize, usecols=columns):
                yield path, chunk
        elif lower.endswith((".jsonl", ".ndjson", ".json")):
            df = pd.read_json(path, lines=lower.endswith((".jsonl", ".ndjson")))
            if columns:
                keep = [c for c in columns if c in df.columns]
                df = df[keep]
            yield path, df


def resolve_column(
    df_columns: Iterable[str],
    candidates: Sequence[str],
    override: Optional[str] = None,
) -> Optional[str]:
    """Resolve a semantic column name deterministically (exact then case-insensitive)."""
    cols = list(df_columns)
    lower_map = {c.lower().strip(): c for c in cols}
    if override:
        if override in cols:
            return override
        return lower_map.get(override.lower().strip())
    for cand in candidates:
        if cand in cols:
            return cand
        match = lower_map.get(cand.lower().strip())
        if match is not None:
            return match
    return None


def assert_unique_key(df: pd.DataFrame, key_cols: Sequence[str], table_name: str) -> Dict[str, int]:
    """Check key uniqueness before a join; returns duplicate counts without mutating data."""
    missing = [k for k in key_cols if k not in df.columns]
    if missing:
        raise KeyError(f"{table_name}: missing expected key column(s): {missing}")
    total_rows = int(len(df))
    null_key_rows = int(df[list(key_cols)].isna().any(axis=1).sum())
    dup_extra_rows = int(df.duplicated(subset=list(key_cols), keep="first").sum())
    return {
        "total_rows": total_rows,
        "null_key_rows": null_key_rows,
        "duplicate_extra_rows": dup_extra_rows,
        "is_unique": int(dup_extra_rows == 0 and null_key_rows == 0),
    }


def assert_no_fanout(
    left_rows: int,
    joined_rows: int,
    join_label: str,
    raise_on_fanout: bool = True,
) -> Dict[str, int]:
    """Guard left joins against accidental row multiplication (double-counted revenue)."""
    fanout_rows = int(joined_rows - left_rows)
    if raise_on_fanout and fanout_rows > 0:
        raise ValueError(
            f"Join fan-out detected in {join_label}: left={left_rows}, joined={joined_rows} "
            f"(+{fanout_rows} duplicated rows). Aggregate or deduplicate the right table first."
        )
    return {
        "left_rows": int(left_rows),
        "joined_rows": int(joined_rows),
        "fanout_rows": fanout_rows,
    }


def safe_parquet_schema_preview(path: Path) -> Dict[str, object]:
    """Return metadata/columns of a parquet file when backend permits, else honest blocker."""
    if not path.exists():
        return {"exists": False, "error": "file_missing"}
    backends = available_backends()
    if backends["duckdb"]:
        con = open_duckdb_connection()
        try:
            safe_path = str(path).replace("'", "''")
            schema_df = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{safe_path}')").df()
            count = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{safe_path}')").fetchone()[0])
            return {
                "exists": True,
                "backend": "duckdb",
                "row_count": count,
                "columns": schema_df[["column_name", "column_type"]].to_dict(orient="records"),
            }
        finally:
            con.close()
    if backends["pyarrow"]:
        import pyarrow.parquet as pq  # type: ignore

        pf = pq.ParquetFile(path)
        return {
            "exists": True,
            "backend": "pyarrow",
            "row_count": int(pf.metadata.num_rows),
            "columns": [
                {"column_name": f.name, "column_type": str(f.type)}
                for f in pf.schema_arrow
            ],
        }
    return {
        "exists": True,
        "backend": None,
        "error": "No parquet reader installed (duckdb, pyarrow, fastparquet absent).",
    }
