from __future__ import annotations

import math

import pandas as pd


def build_equal_weight_portfolio(scored: pd.DataFrame, config: dict, risk_off: bool = False) -> pd.DataFrame:
    if scored.empty:
        return scored.assign(weight=pd.Series(dtype=float))

    portfolio_config = config["portfolio"]
    target_size = int(config["rebalance"]["portfolio_size"])
    max_kosdaq_weight = float(portfolio_config["max_kosdaq_weight"])
    cash_weight = float(portfolio_config["min_cash_weight_risk_off"] if risk_off else portfolio_config["min_cash_weight_normal"])
    stock_weight = max(0.0, 1.0 - cash_weight)
    max_position_weight = float(portfolio_config["max_position_weight"])
    per_stock = min(max_position_weight, stock_weight / target_size)
    effective_size = min(target_size, max(1, math.floor(stock_weight / per_stock)))
    max_kosdaq_count = math.floor(max_kosdaq_weight / per_stock + 1e-9)
    max_sector_weight = float(portfolio_config["max_sector_weight"])
    max_sector_count_by_weight = math.floor(max_sector_weight / per_stock + 1e-9)
    max_same_sector_count = _max_same_sector_count(config)

    selected: list[pd.Series] = []
    kosdaq_count = 0
    sector_counts: dict[str, int] = {}
    for _, row in scored.iterrows():
        if len(selected) >= effective_size:
            break
        is_kosdaq = row.get("market") == "KOSDAQ"
        if is_kosdaq and kosdaq_count >= max_kosdaq_count:
            continue
        sector = str(row.get("sector", "UNKNOWN") or "UNKNOWN")
        sector_limit = min(max_sector_count_by_weight, max_same_sector_count)
        if sector != "UNKNOWN" and sector_counts.get(sector, 0) >= sector_limit:
            continue
        selected.append(row)
        if is_kosdaq:
            kosdaq_count += 1
        sector_counts[sector] = sector_counts.get(sector, 0) + 1

    portfolio = pd.DataFrame(selected)
    if portfolio.empty:
        return portfolio.assign(weight=pd.Series(dtype=float))
    portfolio["weight"] = per_stock
    portfolio["cash_weight"] = cash_weight
    return portfolio.reset_index(drop=True)


def _max_same_sector_count(config: dict) -> int:
    concentration = config.get("risk_config", {}).get("concentration", {})
    value = concentration.get("max_same_sector_count")
    if value is None:
        return 10**9
    return int(value)
