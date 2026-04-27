import json
from pathlib import Path

import pandas as pd

from quant_lab.backtest.engine import run_backtest
from quant_lab.config import load_config
from quant_lab.data.sample_data import make_sample_benchmark, make_sample_prices, make_sample_universe
from quant_lab.data.storage import result_path
from quant_lab.strategy.filters import apply_risk_filters


def _sample_backtest(write_results: bool = False):
    return run_backtest(
        make_sample_prices(),
        make_sample_universe(),
        make_sample_benchmark(),
        load_config(),
        source="sample",
        write_results=write_results,
    )


def test_backtest_rebalances_at_most_once_per_month():
    result = _sample_backtest()
    monthly = result.monthly_returns.copy()
    monthly["date"] = pd.to_datetime(monthly["date"])

    periods = monthly["date"].dt.to_period("M")
    assert periods.is_unique
    assert len(monthly) >= 2
    assert monthly["date"].is_monotonic_increasing

    selected = result.selected_stocks.copy()
    selected["rebalance_date"] = pd.to_datetime(selected["rebalance_date"])
    rebalance_periods = selected["rebalance_date"].dt.to_period("M").drop_duplicates()
    assert rebalance_periods.is_unique


def test_transaction_costs_reduce_after_cost_returns():
    result = _sample_backtest()
    monthly = result.monthly_returns

    assert (monthly["transaction_cost"] >= 0).all()
    assert (monthly["transaction_cost"] > 0).any()
    after_cost = monthly["strategy_return_before_cost"] - monthly["transaction_cost"]
    pd.testing.assert_series_equal(
        monthly["strategy_return_after_cost"],
        after_cost,
        check_names=False,
    )
    assert result.summary["performance"]["cost_impact"] > 0


def test_benchmark_comparison_is_recorded():
    result = _sample_backtest()

    assert "benchmark_return" in result.monthly_returns.columns
    assert "benchmark_equity" in result.equity_curve.columns
    assert "benchmark_cumulative_return" in result.summary["performance"]
    assert "excess_return" in result.summary["performance"]


def test_risk_filters_emit_core_exclusion_reasons():
    _, excluded = apply_risk_filters(
        make_sample_prices(),
        make_sample_universe(),
        load_config(),
        "2024-04-19",
    )
    reasons = "; ".join(excluded["reasons"].tolist())

    assert "low_liquidity" in reasons
    assert "high_volatility_20d" in reasons
    assert "overheated_20d" in reasons


def test_result_csvs_and_reliability_grade_are_written():
    result = _sample_backtest(write_results=True)

    expected_files = {
        "selected_stocks.csv",
        "excluded_stocks.csv",
        "risk_warnings.csv",
        "monthly_returns.csv",
        "equity_curve.csv",
        "backtest_summary.json",
        "reliability_grade.json",
    }
    for filename in expected_files:
        assert Path(result_path(filename)).exists()

    selected = pd.read_csv(result_path("selected_stocks.csv"), dtype={"ticker": "string"})
    excluded = pd.read_csv(result_path("excluded_stocks.csv"), dtype={"ticker": "string"})
    warnings = pd.read_csv(result_path("risk_warnings.csv"))
    assert {"ticker", "name", "market", "sector", "score", "weight", "selection_reason", "rebalance_date", "selected_rank"}.issubset(selected.columns)
    assert {"ticker", "name", "reasons", "reason_descriptions", "date"}.issubset(excluded.columns)
    assert {"category", "severity", "metric", "value", "message"}.issubset(warnings.columns)
    assert excluded["reason_descriptions"].str.len().gt(0).all()
    assert warnings["message"].str.len().gt(0).all()

    grade = json.loads(Path(result_path("reliability_grade.json")).read_text(encoding="utf-8"))
    assert grade["grade"] == result.summary["reliability"]["grade"]
    assert grade["grade"] in {"C", "D"}


def test_summary_contains_risk_summary_for_report_header():
    result = _sample_backtest()
    risk_summary = result.summary["risk_summary"]

    assert risk_summary["total_exclusions"] == len(result.excluded_stocks)
    assert "exclusion_reason_counts" in risk_summary
    assert "latest_kosdaq_weight" in risk_summary
    assert "latest_max_sector_weight" in risk_summary
