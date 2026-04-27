from __future__ import annotations

import pandas as pd


DEFAULT_SMOKE_TICKERS = [
    "005930",
    "000660",
    "373220",
    "207940",
    "005380",
    "000270",
    "068270",
    "005490",
    "035420",
    "051910",
    "006400",
    "035720",
    "028260",
    "105560",
    "055550",
    "012330",
    "066570",
    "096770",
    "003550",
    "034730",
    "086790",
    "032830",
    "015760",
    "033780",
    "009150",
    "010130",
    "017670",
    "018260",
    "011200",
    "316140",
]


_CURATED_UNIVERSE = {
    "005930": ("삼성전자", "KOSPI", "반도체"),
    "000660": ("SK하이닉스", "KOSPI", "반도체"),
    "373220": ("LG에너지솔루션", "KOSPI", "2차전지"),
    "207940": ("삼성바이오로직스", "KOSPI", "바이오"),
    "005380": ("현대차", "KOSPI", "자동차"),
    "000270": ("기아", "KOSPI", "자동차"),
    "068270": ("셀트리온", "KOSPI", "바이오"),
    "005490": ("POSCO홀딩스", "KOSPI", "철강"),
    "035420": ("NAVER", "KOSPI", "인터넷"),
    "051910": ("LG화학", "KOSPI", "화학"),
    "006400": ("삼성SDI", "KOSPI", "2차전지"),
    "035720": ("카카오", "KOSPI", "인터넷"),
    "028260": ("삼성물산", "KOSPI", "지주"),
    "105560": ("KB금융", "KOSPI", "금융"),
    "055550": ("신한지주", "KOSPI", "금융"),
    "012330": ("현대모비스", "KOSPI", "자동차"),
    "066570": ("LG전자", "KOSPI", "전자"),
    "096770": ("SK이노베이션", "KOSPI", "에너지"),
    "003550": ("LG", "KOSPI", "지주"),
    "034730": ("SK", "KOSPI", "지주"),
    "086790": ("하나금융지주", "KOSPI", "금융"),
    "032830": ("삼성생명", "KOSPI", "보험"),
    "015760": ("한국전력", "KOSPI", "유틸리티"),
    "033780": ("KT&G", "KOSPI", "필수소비재"),
    "009150": ("삼성전기", "KOSPI", "전자부품"),
    "010130": ("고려아연", "KOSPI", "비철금속"),
    "017670": ("SK텔레콤", "KOSPI", "통신"),
    "018260": ("삼성에스디에스", "KOSPI", "IT서비스"),
    "011200": ("HMM", "KOSPI", "운송"),
    "316140": ("우리금융지주", "KOSPI", "금융"),
}


def curated_universe_for(tickers: list[str]) -> pd.DataFrame:
    rows = []
    for ticker in tickers:
        name, market, sector = _CURATED_UNIVERSE.get(ticker, (ticker, "UNKNOWN", "UNKNOWN"))
        rows.append(
            {
                "ticker": ticker,
                "name": name,
                "market": market,
                "sector": sector,
                "security_type": "common",
            }
        )
    return pd.DataFrame(rows)
