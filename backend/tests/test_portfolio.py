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
