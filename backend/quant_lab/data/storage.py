from __future__ import annotations

from pathlib import Path

import pandas as pd

from quant_lab.paths import RAW_DATA_DIR, RESULTS_DIR


def ensure_data_dirs() -> None:
    for directory in [RAW_DATA_DIR, RESULTS_DIR, RAW_DATA_DIR.parent / "processed"]:
        directory.mkdir(parents=True, exist_ok=True)


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing data file: {path}")
    return pd.read_csv(path, dtype={"ticker": "string", "symbol": "string"})


def write_csv(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def raw_path(filename: str) -> Path:
    return RAW_DATA_DIR / filename


def result_path(filename: str) -> Path:
    return RESULTS_DIR / filename
