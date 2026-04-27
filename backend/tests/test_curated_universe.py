from quant_lab.data.curated_universe import DEFAULT_SMOKE_TICKERS, curated_universe_for


def test_curated_universe_contains_required_columns_and_preserves_codes():
    universe = curated_universe_for(DEFAULT_SMOKE_TICKERS[:3])

    assert list(universe.columns) == ["ticker", "name", "market", "sector", "security_type"]
    assert universe.iloc[0]["ticker"] == "005930"
    assert universe.iloc[0]["name"] == "삼성전자"
    assert set(universe["security_type"]) == {"common"}


def test_default_smoke_universe_includes_kosdaq_names():
    universe = curated_universe_for(DEFAULT_SMOKE_TICKERS)

    assert (universe["market"] == "KOSDAQ").any()
    assert "에코프로비엠" in set(universe["name"])
