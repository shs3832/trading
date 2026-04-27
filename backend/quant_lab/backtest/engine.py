from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from quant_lab.backtest.performance import summarize_monthly_returns
from quant_lab.backtest.reliability import reliability_grade
from quant_lab.data.storage import result_path, write_csv
from quant_lab.report.summary import write_html_report, write_summary_json
from quant_lab.risk.explanations import (
    build_risk_summary,
    build_structured_risk_warnings,
    enrich_exclusion_reasons,
)
from quant_lab.risk.market_regime import is_risk_off
from quant_lab.strategy.factors import score_candidates
from quant_lab.strategy.filters import apply_risk_filters
from quant_lab.strategy.portfolio import build_equal_weight_portfolio


@dataclass(frozen=True)
class BacktestResult:
    summary: dict
    monthly_returns: pd.DataFrame
    equity_curve: pd.DataFrame
    selected_stocks: pd.DataFrame
    excluded_stocks: pd.DataFrame


def run_backtest(
    prices: pd.DataFrame,
    universe: pd.DataFrame,
    benchmark: pd.DataFrame,
    config: dict,
    start: str | None = None,
    end: str | None = None,
    source: str = "sample",
    write_results: bool = True,
) -> BacktestResult:
    prices = _normalize_prices(prices)
    universe = universe.copy()
    benchmark = _normalize_benchmark(benchmark)
    if start:
        prices = prices[prices["date"] >= pd.Timestamp(start)]
        benchmark = benchmark[benchmark["date"] >= pd.Timestamp(start)]
    if end:
        prices = prices[prices["date"] <= pd.Timestamp(end)]
        benchmark = benchmark[benchmark["date"] <= pd.Timestamp(end)]

    rebalance_dates = _monthly_rebalance_dates(prices)
    if len(rebalance_dates) < 2:
        raise ValueError("Need at least two monthly rebalance dates")

    old_weights: dict[str, float] = {}
    monthly_rows: list[dict] = []
    selected_rows: list[pd.DataFrame] = []
    excluded_rows: list[pd.DataFrame] = []
    sector_rows: list[dict] = []

    for current_date, next_date in zip(rebalance_dates[:-1], rebalance_dates[1:]):
        risk_off = _risk_off(config, benchmark, current_date)
        eligible, excluded = apply_risk_filters(prices, universe, config, current_date)
        scored = score_candidates(eligible, config["factors"]["mvp1_weights"])
        portfolio = build_equal_weight_portfolio(scored, config, risk_off=risk_off)
        if not portfolio.empty:
            portfolio = portfolio.copy()
            portfolio["rebalance_date"] = current_date.strftime("%Y-%m-%d")
            selected_rows.append(portfolio)
            sector_rows.extend(_sector_exposure_rows(portfolio, current_date))
        if not excluded.empty:
            excluded_rows.append(excluded)

        new_weights = {row["ticker"]: float(row["weight"]) for _, row in portfolio.iterrows()} if not portfolio.empty else {}
        period_return = _portfolio_period_return(prices, new_weights, current_date, next_date)
        benchmark_return = _benchmark_period_return(benchmark, current_date, next_date)
        turnover = _turnover(old_weights, new_weights)
        cost = _transaction_cost(old_weights, new_weights, config["trading_cost"])
        monthly_rows.append(
            {
                "date": next_date.strftime("%Y-%m-%d"),
                "risk_off": risk_off,
                "strategy_return_before_cost": period_return,
                "transaction_cost": cost,
                "strategy_return_after_cost": period_return - cost,
                "benchmark_return": benchmark_return,
                "turnover": turnover,
                "selected_count": len(new_weights),
                "kosdaq_weight": _market_weight(portfolio, "KOSDAQ"),
            }
        )
        old_weights = new_weights

    monthly = pd.DataFrame(monthly_rows)
    monthly["equity"] = (1 + monthly["strategy_return_after_cost"]).cumprod()
    monthly["benchmark_equity"] = (1 + monthly["benchmark_return"]).cumprod()
    evaluated_monthly, evaluation = _evaluation_window(monthly)
    equity = monthly[["date", "equity", "benchmark_equity"]].copy()
    selected = _prepare_selected_stocks(pd.concat(selected_rows, ignore_index=True) if selected_rows else pd.DataFrame())
    excluded_all = pd.concat(excluded_rows, ignore_index=True) if excluded_rows else pd.DataFrame(columns=["date", "ticker", "name", "market", "reasons"])
    excluded_all = enrich_exclusion_reasons(excluded_all)
    sector = pd.DataFrame(sector_rows)
    reliability = reliability_grade(source)
    risk_summary = build_risk_summary(monthly, excluded_all, sector, evaluation, config)
    risk_warnings = _risk_warnings(monthly, excluded_all, source, evaluation, risk_summary)
    summary = {
        "project": config["project"],
        "period": {"start": str(prices["date"].min().date()), "end": str(prices["date"].max().date())},
        "evaluation": evaluation,
        "performance": summarize_monthly_returns(evaluated_monthly),
        "full_period_performance": summarize_monthly_returns(monthly),
        "risk_summary": risk_summary,
        "reliability": {
            "grade": reliability.grade,
            "reason": reliability.reason,
            "limitations": reliability.limitations,
        },
        "risk_warnings": risk_warnings,
        "config_used": {
            "rebalance": config["rebalance"],
            "filters": config["filters"],
            "trading_cost": config["trading_cost"],
            "safety": config["safety"],
        },
    }

    if write_results:
        _write_results(summary, monthly, equity, selected, excluded_all, sector)
    return BacktestResult(summary, monthly, equity, selected, excluded_all)


def _normalize_prices(prices: pd.DataFrame) -> pd.DataFrame:
    data = prices.copy()
    data["date"] = pd.to_datetime(data["date"])
    return data.sort_values(["date", "ticker"]).reset_index(drop=True)


def _normalize_benchmark(benchmark: pd.DataFrame) -> pd.DataFrame:
    data = benchmark.copy()
    data["date"] = pd.to_datetime(data["date"])
    return data.sort_values("date").reset_index(drop=True)


def _monthly_rebalance_dates(prices: pd.DataFrame) -> list[pd.Timestamp]:
    dates = prices[["date"]].drop_duplicates().sort_values("date")
    return list(dates.groupby(dates["date"].dt.to_period("M"))["date"].max())


def _risk_off(config: dict, benchmark: pd.DataFrame, current_date: pd.Timestamp) -> bool:
    regime = config.get("market_regime", {})
    if not regime.get("enabled", False):
        return False
    return is_risk_off(benchmark, current_date, int(regime["moving_average_days"]))


def _portfolio_period_return(prices: pd.DataFrame, weights: dict[str, float], current_date: pd.Timestamp, next_date: pd.Timestamp) -> float:
    if not weights:
        return 0.0
    current = prices[prices["date"] == current_date].set_index("ticker")["close"]
    future = prices[prices["date"] == next_date].set_index("ticker")["close"]
    total = 0.0
    for ticker, weight in weights.items():
        if ticker not in current or ticker not in future or current[ticker] == 0:
            continue
        total += weight * float(future[ticker] / current[ticker] - 1)
    return total


def _benchmark_period_return(benchmark: pd.DataFrame, current_date: pd.Timestamp, next_date: pd.Timestamp) -> float:
    current = benchmark[benchmark["date"] <= current_date].tail(1)
    future = benchmark[benchmark["date"] <= next_date].tail(1)
    if current.empty or future.empty or float(current["close"].iloc[0]) == 0:
        return 0.0
    return float(future["close"].iloc[0] / current["close"].iloc[0] - 1)


def _turnover(old: dict[str, float], new: dict[str, float]) -> float:
    tickers = set(old) | set(new)
    return float(sum(abs(new.get(ticker, 0.0) - old.get(ticker, 0.0)) for ticker in tickers) / 2)


def _transaction_cost(old: dict[str, float], new: dict[str, float], cost_config: dict) -> float:
    tickers = set(old) | set(new)
    buys = sum(max(new.get(ticker, 0.0) - old.get(ticker, 0.0), 0.0) for ticker in tickers)
    sells = sum(max(old.get(ticker, 0.0) - new.get(ticker, 0.0), 0.0) for ticker in tickers)
    buy_rate = float(cost_config["buy_fee"]) + float(cost_config["slippage"])
    sell_rate = float(cost_config["sell_fee"]) + float(cost_config["sell_tax"]) + float(cost_config["slippage"])
    return float(buys * buy_rate + sells * sell_rate)


def _market_weight(portfolio: pd.DataFrame, market: str) -> float:
    if portfolio.empty:
        return 0.0
    return float(portfolio.loc[portfolio["market"] == market, "weight"].sum())


def _sector_exposure_rows(portfolio: pd.DataFrame, date: pd.Timestamp) -> list[dict]:
    rows: list[dict] = []
    if portfolio.empty or "sector" not in portfolio:
        return rows
    grouped = portfolio.groupby("sector")["weight"].sum()
    for sector, weight in grouped.items():
        rows.append({"date": date.strftime("%Y-%m-%d"), "sector": sector, "weight": float(weight)})
    return rows


def _prepare_selected_stocks(selected: pd.DataFrame) -> pd.DataFrame:
    if selected.empty:
        return selected
    prepared = selected.copy()
    prepared["selected_rank"] = prepared.groupby("rebalance_date")["score"].rank(method="first", ascending=False).astype(int)
    priority = [
        "rebalance_date",
        "selected_rank",
        "ticker",
        "name",
        "market",
        "sector",
        "weight",
        "cash_weight",
        "score",
        "selection_reason",
        "momentum_6m_score",
        "liquidity_20d_score",
        "volatility_60d_inverse_score",
        "overheat_penalty_score",
    ]
    return prepared[[column for column in priority if column in prepared.columns] + [column for column in prepared.columns if column not in priority]]


def _evaluation_window(monthly: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    if monthly.empty:
        return monthly, {
            "start": None,
            "end": None,
            "warmup_months": 0,
            "evaluated_months": 0,
            "note": "평가 가능한 월별 수익률이 없습니다.",
        }

    active = monthly.index[monthly["selected_count"] > 0].tolist()
    if not active:
        return monthly.iloc[0:0].copy(), {
            "start": None,
            "end": None,
            "warmup_months": len(monthly),
            "evaluated_months": 0,
            "note": "최소 가격 이력 조건을 통과한 포트폴리오가 없어 성과 평가는 비어 있습니다.",
        }

    first_active = active[0]
    evaluated = monthly.iloc[first_active:].copy()
    return evaluated, {
        "start": str(evaluated["date"].iloc[0]),
        "end": str(evaluated["date"].iloc[-1]),
        "warmup_months": int(first_active),
        "evaluated_months": int(len(evaluated)),
        "note": "핵심 성과는 첫 포트폴리오 편입 이후 구간만 사용합니다. 이전 구간은 가격 이력 확보용 warm-up입니다.",
    }


def _risk_warnings(monthly: pd.DataFrame, excluded: pd.DataFrame, source: str, evaluation: dict, risk_summary: dict) -> list[str]:
    warnings = [
        "수익률보다 MDD, 회전율, 거래비용 반영 후 성과를 우선 확인하세요.",
        "현재 결과는 투자 조언 또는 수익 보장이 아닙니다.",
    ]
    if source == "sample":
        warnings.append("샘플 데이터 기반 결과이므로 전략 성과 판단에는 사용할 수 없습니다.")
    if evaluation.get("warmup_months", 0):
        warnings.append(f"초기 {evaluation['warmup_months']}개월은 가격 이력 확보용 warm-up으로 핵심 성과 계산에서 제외했습니다.")
    if not monthly.empty and monthly["risk_off"].any():
        warnings.append("일부 구간에서 시장 레짐 위험 국면이 감지되어 현금 비중이 확대되었습니다.")
    if not excluded.empty:
        top_reasons = list(risk_summary["exclusion_reason_counts"].items())[:3]
        warnings.append("주요 제외 사유: " + ", ".join(f"{key} {value}건" for key, value in top_reasons))
    warnings.append(
        f"최종 포트폴리오 코스닥 비중 {risk_summary['latest_kosdaq_weight']:.2%}, "
        f"최대 업종 비중 {risk_summary['latest_max_sector_weight']:.2%}입니다."
    )
    warnings.append("TODO: KRX/KIND 관리종목, 거래정지, 투자경고 이력은 MVP 1 이후 별도 연동이 필요합니다.")
    return warnings


def _write_results(summary: dict, monthly: pd.DataFrame, equity: pd.DataFrame, selected: pd.DataFrame, excluded: pd.DataFrame, sector: pd.DataFrame) -> None:
    write_summary_json(summary, result_path("backtest_summary.json"))
    write_summary_json(summary["reliability"], result_path("reliability_grade.json"))
    write_csv(equity, result_path("equity_curve.csv"))
    write_csv(monthly, result_path("monthly_returns.csv"))
    write_csv(selected, result_path("selected_stocks.csv"))
    write_csv(excluded, result_path("excluded_stocks.csv"))
    write_csv(build_structured_risk_warnings(summary), result_path("risk_warnings.csv"))
    write_csv(sector, result_path("sector_exposure.csv"))
    write_html_report(summary, monthly, selected, excluded, result_path("report.html"))
