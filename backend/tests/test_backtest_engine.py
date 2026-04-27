from pathlib import Path

from quant_lab.backtest.engine import run_backtest
from quant_lab.config import load_config
from quant_lab.data.sample_data import make_sample_benchmark, make_sample_prices, make_sample_universe
from quant_lab.data.storage import result_path


def test_run_backtest_writes_expected_result_files():
    config = load_config()
    result = run_backtest(
        make_sample_prices(),
        make_sample_universe(),
        make_sample_benchmark(),
        config,
        source="sample",
        write_results=True,
    )

    assert result.summary["reliability"]["grade"] == "D"
    assert result.summary["evaluation"]["warmup_months"] > 0
    assert result.summary["evaluation"]["evaluated_months"] > 0
    assert result.summary["performance"]["mdd"] <= 0
    assert "full_period_performance" in result.summary
    assert result.summary["performance"]["turnover"] >= 0
    for filename in [
        "backtest_summary.json",
        "equity_curve.csv",
        "monthly_returns.csv",
        "selected_stocks.csv",
        "excluded_stocks.csv",
        "risk_warnings.csv",
        "sector_exposure.csv",
        "reliability_grade.json",
        "report.html",
    ]:
        assert Path(result_path(filename)).exists()
