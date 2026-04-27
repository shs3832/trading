from __future__ import annotations

from typing import Protocol

import pandas as pd


class PriceProvider(Protocol):
    def fetch_prices(self, start: str, end: str, tickers: list[str] | None = None) -> pd.DataFrame:
        """Return columns: date, ticker, close, volume, trading_value."""
