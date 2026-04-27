import pandas as pd

from quant_lab.config import load_config
from quant_lab.data.sample_data import make_sample_prices, make_sample_universe
from quant_lab.strategy.factors import score_candidates
from quant_lab.strategy.filters import apply_risk_filters
from quant_lab.strategy.portfolio import build_equal_weight_portfolio


def test_portfolio_respects_position_and_kosdaq_limits():
    config = load_config()
    prices = make_sample_prices()
    universe = make_sample_universe()
    eligible, _ = apply_risk_filters(prices, universe, config, "2024-04-19")
    scored = score_candidates(eligible, config["factors"]["mvp1_weights"])

    portfolio = build_equal_weight_portfolio(scored, config)

    assert not portfolio.empty
    assert portfolio["weight"].max() <= config["portfolio"]["max_position_weight"]
    assert portfolio.loc[portfolio["market"] == "KOSDAQ", "weight"].sum() <= config["portfolio"]["max_kosdaq_weight"]
    assert portfolio["weight"].sum() <= 1.0


def test_portfolio_respects_sector_count_and_weight_limits():
    config = load_config()
    scored = pd.DataFrame(
        [
            {
                "ticker": f"{index:06d}",
                "name": f"stock-{index}",
                "market": "KOSPI",
                "sector": "반도체" if index < 10 else "금융",
                "score": 100 - index,
                "avg_trading_value_20d": 10_000_000_000,
            }
            for index in range(20)
        ]
    )

    portfolio = build_equal_weight_portfolio(scored, config)

    sector_counts = portfolio["sector"].value_counts()
    sector_weights = portfolio.groupby("sector")["weight"].sum()
    assert sector_counts.max() <= config["risk_config"]["concentration"]["max_same_sector_count"]
    assert sector_weights.max() <= config["portfolio"]["max_sector_weight"]
