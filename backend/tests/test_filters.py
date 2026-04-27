import pandas as pd

from quant_lab.config import load_config
from quant_lab.data.sample_data import make_sample_prices, make_sample_universe
from quant_lab.strategy.filters import apply_risk_filters


def test_risk_filters_exclude_known_sample_risks():
    config = load_config()
    prices = make_sample_prices()
    universe = make_sample_universe()

    _, excluded = apply_risk_filters(prices, universe, config, "2024-04-19")

    by_ticker = excluded.set_index("ticker")["reasons"].to_dict()
    assert "preferred_share" in by_ticker["000009"]
    assert "spac" in by_ticker["000010"]
    assert "etf_etn" in by_ticker["000011"]
    assert "stale_price_suspension_suspected" in by_ticker["000012"]
    assert "low_liquidity" in by_ticker["000013"]


def test_filter_returns_eligible_dataframe():
    config = load_config()
    prices = make_sample_prices()
    universe = make_sample_universe()

    eligible, excluded = apply_risk_filters(prices, universe, config, pd.Timestamp("2024-04-19"))

    assert not eligible.empty
    assert "score" not in eligible.columns
    assert set(excluded.columns) == {"date", "ticker", "name", "market", "reasons"}
