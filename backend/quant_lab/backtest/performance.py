from __future__ import annotations

import math

import pandas as pd


def max_drawdown(equity: pd.Series) -> float:
    if equity.empty:
        return 0.0
    peak = equity.cummax()
    drawdown = equity / peak - 1
    return float(drawdown.min())


def summarize_monthly_returns(monthly: pd.DataFrame) -> dict[str, float]:
    if monthly.empty:
        return {
            "cumulative_return": 0.0,
            "cagr": 0.0,
            "mdd": 0.0,
            "volatility": 0.0,
            "sharpe": 0.0,
            "win_rate": 0.0,
            "worst_1m_return": 0.0,
            "worst_3m_return": 0.0,
            "turnover": 0.0,
            "cost_impact": 0.0,
            "benchmark_cumulative_return": 0.0,
            "excess_return": 0.0,
        }

    returns = monthly["strategy_return_after_cost"].astype(float)
    equity = (1 + returns).cumprod()
    periods = len(monthly)
    years = max(periods / 12, 1 / 12)
    cumulative = float(equity.iloc[-1] - 1)
    cagr = float(equity.iloc[-1] ** (1 / years) - 1) if equity.iloc[-1] > 0 else -1.0
    volatility = float(returns.std(ddof=0) * math.sqrt(12))
    sharpe = float((returns.mean() * 12) / volatility) if volatility else 0.0
    benchmark_equity = (1 + monthly["benchmark_return"].astype(float)).cumprod()

    rolling_3m = (1 + returns).rolling(3).apply(lambda values: float(values.prod() - 1), raw=False)
    worst_3m = rolling_3m.min()
    return {
        "cumulative_return": cumulative,
        "cagr": cagr,
        "mdd": max_drawdown(equity),
        "volatility": volatility,
        "sharpe": sharpe,
        "win_rate": float((returns > 0).mean()),
        "worst_1m_return": float(returns.min()),
        "worst_3m_return": float(worst_3m if pd.notna(worst_3m) else returns.min()),
        "turnover": float(monthly["turnover"].mean()),
        "cost_impact": float((monthly["strategy_return_before_cost"] - returns).sum()),
        "benchmark_cumulative_return": float(benchmark_equity.iloc[-1] - 1),
        "excess_return": cumulative - float(benchmark_equity.iloc[-1] - 1),
    }
