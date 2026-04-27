from __future__ import annotations

import pandas as pd


def is_risk_off(benchmark: pd.DataFrame, as_of: str | pd.Timestamp, moving_average_days: int) -> bool:
    if benchmark.empty:
        return False
    data = benchmark.copy()
    data["date"] = pd.to_datetime(data["date"])
    data = data[data["date"] <= pd.Timestamp(as_of)].sort_values("date")
    if len(data) < moving_average_days:
        return False
    latest = float(data["close"].iloc[-1])
    moving_average = float(data["close"].tail(moving_average_days).mean())
    return latest < moving_average
