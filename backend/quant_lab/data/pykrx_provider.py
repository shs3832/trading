from __future__ import annotations

import pandas as pd


class PykrxPriceProvider:
    def fetch_prices(self, start: str, end: str, tickers: list[str] | None = None) -> pd.DataFrame:
        try:
            from pykrx import stock
        except ModuleNotFoundError as exc:
            raise RuntimeError("pykrx is not installed. Install with: pip install -e backend[pykrx]") from exc

        start_raw = start.replace("-", "")
        end_raw = end.replace("-", "")
        if tickers is None:
            tickers = sorted(set(stock.get_market_ticker_list(end_raw, market="KOSPI") + stock.get_market_ticker_list(end_raw, market="KOSDAQ")))

        frames: list[pd.DataFrame] = []
        for ticker in tickers:
            raw = stock.get_market_ohlcv_by_date(start_raw, end_raw, ticker)
            if raw.empty:
                continue
            frame = raw.reset_index().rename(
                columns={
                    "날짜": "date",
                    "종가": "close",
                    "거래량": "volume",
                    "거래대금": "trading_value",
                }
            )
            frame["date"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
            frame["ticker"] = ticker
            if "trading_value" not in frame.columns:
                frame["trading_value"] = frame["close"] * frame["volume"]
            frames.append(frame[["date", "ticker", "close", "volume", "trading_value"]])

        if not frames:
            raise RuntimeError("pykrx returned no price data")
        return pd.concat(frames, ignore_index=True)


def fetch_market_universe(end: str) -> pd.DataFrame:
    try:
        from pykrx import stock
    except ModuleNotFoundError as exc:
        raise RuntimeError("pykrx is not installed. Install with: pip install -e backend[pykrx]") from exc

    end_raw = end.replace("-", "")
    rows: list[dict[str, str]] = []
    for market in ["KOSPI", "KOSDAQ"]:
        for ticker in stock.get_market_ticker_list(end_raw, market=market):
            name = stock.get_market_ticker_name(ticker)
            rows.append(
                {
                    "ticker": ticker,
                    "name": name,
                    "market": market,
                    "sector": "UNKNOWN",
                    "security_type": _guess_security_type(name),
                }
            )
    return pd.DataFrame(rows)


def fetch_kodex200_benchmark(start: str, end: str) -> pd.DataFrame:
    provider = PykrxPriceProvider()
    benchmark = provider.fetch_prices(start, end, tickers=["069500"])
    return benchmark.rename(columns={"ticker": "symbol"}).assign(symbol="KODEX200")[["date", "symbol", "close"]]


def _guess_security_type(name: str) -> str:
    upper = name.upper()
    if upper.endswith("우") or "우B" in upper or "우선주" in upper:
        return "preferred"
    if "스팩" in name or "SPAC" in upper:
        return "spac"
    if "ETF" in upper or "ETN" in upper or "KODEX" in upper or "TIGER" in upper or "ACE " in upper:
        return "etf"
    return "common"
