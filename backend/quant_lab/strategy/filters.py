from __future__ import annotations

import pandas as pd


def prepare_prices(prices: pd.DataFrame) -> pd.DataFrame:
    required = {"date", "ticker", "close", "volume", "trading_value"}
    missing = required.difference(prices.columns)
    if missing:
        raise ValueError(f"prices missing columns: {sorted(missing)}")
    prepared = prices.copy()
    prepared["date"] = pd.to_datetime(prepared["date"])
    prepared = prepared.sort_values(["ticker", "date"]).reset_index(drop=True)
    prepared["daily_return"] = prepared.groupby("ticker")["close"].pct_change()
    return prepared


def metric_snapshot(prices: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    prepared = prepare_prices(prices)
    history = prepared[prepared["date"] <= as_of]
    rows: list[dict[str, float | str]] = []
    for ticker, group in history.groupby("ticker"):
        group = group.sort_values("date")
        closes = group["close"]
        returns = closes.pct_change()
        last20 = group.tail(20)
        last60 = group.tail(60)
        rows.append(
            {
                "ticker": ticker,
                "history_days": float(len(group)),
                "last_close": float(closes.iloc[-1]),
                "avg_trading_value_20d": float(last20["trading_value"].mean()),
                "volatility_20d": float(returns.tail(20).std(ddof=0) or 0.0),
                "volatility_60d": float(returns.tail(60).std(ddof=0) or 0.0),
                "return_20d": _window_return(last20["close"]),
                "return_60d": _window_return(last60["close"]),
                "momentum_6m": _window_return(group.tail(126)["close"]),
                "limit_up_count_20d": float((last20["daily_return"] >= 0.295).sum()),
                "recent_limit_up_5d": float((group.tail(5)["daily_return"] >= 0.295).any()),
                "stale_days": float(_stale_tail_days(closes)),
            }
        )
    metrics = pd.DataFrame(rows)
    if metrics.empty:
        return metrics
    metrics["volatility_20d_percentile"] = metrics["volatility_20d"].rank(pct=True)
    metrics["volatility_60d_percentile"] = metrics["volatility_60d"].rank(pct=True)
    return metrics


def apply_risk_filters(
    prices: pd.DataFrame,
    universe: pd.DataFrame,
    config: dict,
    as_of: str | pd.Timestamp,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    as_of_ts = pd.Timestamp(as_of)
    filters = config["filters"]
    metrics = metric_snapshot(prices, as_of_ts)
    candidates = universe.merge(metrics, on="ticker", how="left")
    exclusions: list[dict[str, str]] = []

    for _, row in candidates.iterrows():
        reasons = _exclusion_reasons(row, filters, config.get("market", {}))
        if reasons:
            exclusions.append(
                {
                    "date": as_of_ts.strftime("%Y-%m-%d"),
                    "ticker": row["ticker"],
                    "name": row.get("name", ""),
                    "market": row.get("market", ""),
                    "reasons": "; ".join(reasons),
                }
            )

    excluded_tickers = {item["ticker"] for item in exclusions}
    eligible = candidates[~candidates["ticker"].isin(excluded_tickers)].copy()
    return eligible.reset_index(drop=True), pd.DataFrame(exclusions)


def _exclusion_reasons(row: pd.Series, filters: dict, market_config: dict) -> list[str]:
    reasons: list[str] = []
    security_type = str(row.get("security_type", "common")).lower()

    if market_config.get("exclude_preferred_shares", True) and security_type == "preferred":
        reasons.append("preferred_share")
    if market_config.get("exclude_spac", True) and security_type == "spac":
        reasons.append("spac")
    if market_config.get("exclude_etf_etn", True) and security_type in {"etf", "etn"}:
        reasons.append("etf_etn")
    if pd.isna(row.get("history_days")):
        reasons.append("missing_price_history")
        return reasons
    if row["history_days"] < filters["min_price_history_days"]:
        reasons.append("insufficient_price_history")
    if row["avg_trading_value_20d"] < filters["min_avg_trading_value_20d"]:
        reasons.append("low_liquidity")
    if row["volatility_20d_percentile"] > filters["max_volatility_20d_percentile"] / 100:
        reasons.append("high_volatility_20d")
    if row["volatility_60d_percentile"] > filters["max_volatility_60d_percentile"] / 100:
        reasons.append("high_volatility_60d")
    if row["return_20d"] > filters["exclude_return_20d_above"]:
        reasons.append("overheated_20d")
    if row["return_60d"] > filters["exclude_return_60d_above"]:
        reasons.append("overheated_60d")
    if row["return_20d"] < filters["exclude_return_20d_below"]:
        reasons.append("crash_risk_20d")
    if row["return_60d"] < filters["exclude_return_60d_below"]:
        reasons.append("crash_risk_60d")
    if filters.get("exclude_recent_limit_up", True) and row["recent_limit_up_5d"] >= 1:
        reasons.append("recent_limit_up")
    if row["limit_up_count_20d"] > filters["max_limit_up_count_20d"]:
        reasons.append("too_many_limit_up_days")
    if row["stale_days"] >= filters.get("stale_price_days", 20):
        reasons.append("stale_price_suspension_suspected")
    return reasons


def _window_return(series: pd.Series) -> float:
    clean = series.dropna()
    if len(clean) < 2 or clean.iloc[0] == 0:
        return 0.0
    return float(clean.iloc[-1] / clean.iloc[0] - 1)


def _stale_tail_days(series: pd.Series) -> int:
    clean = series.dropna()
    if clean.empty:
        return 0
    last = clean.iloc[-1]
    count = 0
    for value in reversed(clean.tolist()):
        if value == last:
            count += 1
        else:
            break
    return count
