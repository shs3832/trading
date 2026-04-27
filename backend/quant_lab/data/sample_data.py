from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quant_lab.data.storage import raw_path, write_csv


@dataclass(frozen=True)
class SampleDataPaths:
    prices: str
    universe: str
    benchmark: str


def make_sample_universe() -> pd.DataFrame:
    rows = [
        ("000001", "Alpha전자", "KOSPI", "반도체", "common"),
        ("000002", "Bravo금융", "KOSPI", "금융", "common"),
        ("000003", "Charlie소재", "KOSPI", "소재", "common"),
        ("000004", "Delta산업", "KOSPI", "산업재", "common"),
        ("000005", "Echo소비재", "KOSPI", "소비재", "common"),
        ("000006", "Foxtrot헬스", "KOSDAQ", "바이오", "common"),
        ("000007", "Golf장비", "KOSDAQ", "2차전지", "common"),
        ("000008", "Hotel부품", "KOSDAQ", "반도체", "common"),
        ("000009", "India우", "KOSPI", "금융", "preferred"),
        ("000010", "Juliet스팩", "KOSDAQ", "스팩", "spac"),
        ("000011", "KiloETF", "KOSPI", "ETF", "etf"),
        ("000012", "Lima정지의심", "KOSDAQ", "기타", "common"),
        ("000013", "Mike저유동", "KOSPI", "소비재", "common"),
        ("000014", "November급등", "KOSDAQ", "테마", "common"),
        ("000015", "Oscar급락", "KOSDAQ", "바이오", "common"),
    ]
    return pd.DataFrame(rows, columns=["ticker", "name", "market", "sector", "security_type"])


def make_sample_prices() -> pd.DataFrame:
    universe = make_sample_universe()
    dates = pd.bdate_range("2023-01-02", periods=340)
    rng = np.random.default_rng(42)
    frames: list[pd.DataFrame] = []

    for index, row in universe.iterrows():
        ticker = row["ticker"]
        base = 10000 + index * 700
        drift = 0.00035 + index * 0.00002
        vol = 0.012 + (index % 4) * 0.004
        returns = rng.normal(drift, vol, len(dates))

        if ticker == "000012":
            returns[-60:] = 0.0
        if ticker == "000013":
            returns = rng.normal(0.0001, 0.006, len(dates))
        if ticker == "000014":
            returns[-60:] += 0.015
            returns[-5] = 0.31
        if ticker == "000015":
            returns[-60:] -= 0.012

        close = base * np.cumprod(1 + returns)
        volume = rng.integers(200_000, 900_000, len(dates)).astype(float)
        if ticker == "000013":
            volume = rng.integers(2_000, 7_000, len(dates)).astype(float)
        trading_value = close * volume

        frames.append(
            pd.DataFrame(
                {
                    "date": dates.strftime("%Y-%m-%d"),
                    "ticker": ticker,
                    "close": close.round(2),
                    "volume": volume.astype(int),
                    "trading_value": trading_value.round(0).astype(int),
                }
            )
        )

    return pd.concat(frames, ignore_index=True)


def make_sample_benchmark() -> pd.DataFrame:
    dates = pd.bdate_range("2023-01-02", periods=340)
    rng = np.random.default_rng(7)
    returns = rng.normal(0.00025, 0.009, len(dates))
    close = 32000 * np.cumprod(1 + returns)
    return pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "symbol": "KOSPI200", "close": close.round(2)})


def write_sample_data() -> SampleDataPaths:
    prices_path = write_csv(make_sample_prices(), raw_path("sample_prices.csv"))
    universe_path = write_csv(make_sample_universe(), raw_path("sample_universe.csv"))
    benchmark_path = write_csv(make_sample_benchmark(), raw_path("sample_benchmark.csv"))
    return SampleDataPaths(str(prices_path), str(universe_path), str(benchmark_path))
