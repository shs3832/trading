from quant_lab.config import load_config
from quant_lab.data.sample_data import make_sample_prices, make_sample_universe
from quant_lab.strategy.factors import score_candidates
from quant_lab.strategy.filters import apply_risk_filters


def test_score_candidates_has_bounded_scores():
    config = load_config()
    prices = make_sample_prices()
    universe = make_sample_universe()
    eligible, _ = apply_risk_filters(prices, universe, config, "2024-04-19")

    scored = score_candidates(eligible, config["factors"]["mvp1_weights"])

    assert not scored.empty
    assert scored["score"].between(0, 100).all()
    assert scored.iloc[0]["score"] >= scored.iloc[-1]["score"]
    assert "selection_reason" in scored.columns
