from __future__ import annotations

import pandas as pd


REASON_DESCRIPTIONS = {
    "preferred_share": "우선주는 보통주와 수급/가격 특성이 달라 제외했습니다.",
    "spac": "스팩은 일반 사업회사와 성격이 달라 제외했습니다.",
    "etf_etn": "ETF/ETN은 개별주 전략 대상이 아니므로 제외했습니다.",
    "missing_price_history": "가격 데이터가 없어 평가할 수 없습니다.",
    "insufficient_price_history": "최소 가격 이력 조건을 충족하지 못했습니다.",
    "low_liquidity": "최근 20거래일 평균 거래대금이 기준보다 낮습니다.",
    "high_volatility_20d": "최근 20거래일 변동성이 universe 상위 구간입니다.",
    "high_volatility_60d": "최근 60거래일 변동성이 universe 상위 구간입니다.",
    "overheated_20d": "최근 20거래일 수익률이 과열 기준을 넘었습니다.",
    "overheated_60d": "최근 60거래일 수익률이 과열 기준을 넘었습니다.",
    "crash_risk_20d": "최근 20거래일 수익률이 급락 위험 기준 아래입니다.",
    "crash_risk_60d": "최근 60거래일 수익률이 급락 위험 기준 아래입니다.",
    "recent_limit_up": "최근 5거래일 안에 상한가 의심 움직임이 있었습니다.",
    "too_many_limit_up_days": "최근 20거래일 상한가 의심 횟수가 기준을 넘었습니다.",
    "stale_price_suspension_suspected": "가격이 장기간 변하지 않아 거래정지 가능성이 의심됩니다.",
}


def enrich_exclusion_reasons(excluded: pd.DataFrame) -> pd.DataFrame:
    if excluded.empty:
        enriched = excluded.copy()
        enriched["reason_descriptions"] = pd.Series(dtype=str)
        return enriched

    enriched = excluded.copy()
    enriched["reason_descriptions"] = enriched["reasons"].apply(describe_reason_codes)
    return enriched


def describe_reason_codes(reasons: str) -> str:
    codes = [code.strip() for code in str(reasons).split(";") if code.strip()]
    descriptions = [REASON_DESCRIPTIONS.get(code, f"정의되지 않은 제외 사유입니다: {code}") for code in codes]
    return " | ".join(descriptions)


def reason_counts(excluded: pd.DataFrame) -> dict[str, int]:
    if excluded.empty or "reasons" not in excluded.columns:
        return {}
    counts = excluded["reasons"].str.get_dummies(sep="; ").sum().sort_values(ascending=False)
    return {str(key): int(value) for key, value in counts.items() if int(value) > 0}


def latest_sector_exposure(sector: pd.DataFrame) -> dict[str, float]:
    if sector.empty:
        return {}
    latest_date = sector["date"].max()
    latest = sector[sector["date"] == latest_date]
    return {str(row["sector"]): float(row["weight"]) for _, row in latest.iterrows()}


def build_risk_summary(monthly: pd.DataFrame, excluded: pd.DataFrame, sector: pd.DataFrame, evaluation: dict, config: dict) -> dict:
    latest = monthly.tail(1)
    latest_selected_count = int(latest["selected_count"].iloc[0]) if not latest.empty else 0
    latest_kosdaq_weight = float(latest["kosdaq_weight"].iloc[0]) if not latest.empty else 0.0
    sector_weights = latest_sector_exposure(sector)
    max_sector_weight = max(sector_weights.values()) if sector_weights else 0.0
    max_sector_name = max(sector_weights, key=sector_weights.get) if sector_weights else None

    return {
        "evaluation_start": evaluation.get("start"),
        "evaluation_end": evaluation.get("end"),
        "warmup_months": int(evaluation.get("warmup_months", 0)),
        "latest_selected_count": latest_selected_count,
        "latest_kosdaq_weight": latest_kosdaq_weight,
        "max_allowed_kosdaq_weight": float(config["portfolio"]["max_kosdaq_weight"]),
        "latest_max_sector": max_sector_name,
        "latest_max_sector_weight": float(max_sector_weight),
        "max_allowed_sector_weight": float(config["portfolio"]["max_sector_weight"]),
        "risk_off_months": int(monthly["risk_off"].sum()) if not monthly.empty else 0,
        "total_exclusions": int(len(excluded)),
        "exclusion_reason_counts": reason_counts(excluded),
    }


def build_structured_risk_warnings(summary: dict) -> pd.DataFrame:
    risk = summary["risk_summary"]
    reliability = summary["reliability"]
    rows = [
        {
            "category": "evaluation",
            "severity": "info",
            "metric": "warmup_months",
            "value": risk["warmup_months"],
            "message": f"초기 {risk['warmup_months']}개월은 가격 이력 확보용 warm-up으로 핵심 성과에서 제외했습니다.",
        },
        {
            "category": "portfolio",
            "severity": "warning" if risk["latest_kosdaq_weight"] > risk["max_allowed_kosdaq_weight"] else "info",
            "metric": "latest_kosdaq_weight",
            "value": risk["latest_kosdaq_weight"],
            "message": f"최종 포트폴리오 코스닥 비중은 {risk['latest_kosdaq_weight']:.2%}입니다.",
        },
        {
            "category": "portfolio",
            "severity": "warning" if risk["latest_max_sector_weight"] > risk["max_allowed_sector_weight"] else "info",
            "metric": "latest_max_sector_weight",
            "value": risk["latest_max_sector_weight"],
            "message": f"최종 포트폴리오 최대 업종 비중은 {risk['latest_max_sector'] or 'N/A'} {risk['latest_max_sector_weight']:.2%}입니다.",
        },
        {
            "category": "market_regime",
            "severity": "warning" if risk["risk_off_months"] else "info",
            "metric": "risk_off_months",
            "value": risk["risk_off_months"],
            "message": f"시장 레짐 위험 국면이 {risk['risk_off_months']}개월 감지되었습니다.",
        },
        {
            "category": "reliability",
            "severity": "warning",
            "metric": "reliability_grade",
            "value": reliability["grade"],
            "message": f"백테스트 신뢰도는 {reliability['grade']}등급입니다. {reliability['reason']}",
        },
    ]

    for reason, count in list(risk["exclusion_reason_counts"].items())[:5]:
        rows.append(
            {
                "category": "exclusion",
                "severity": "info",
                "metric": reason,
                "value": count,
                "message": f"{reason}: {count}건 - {REASON_DESCRIPTIONS.get(reason, '설명 미정의')}",
            }
        )

    return pd.DataFrame(rows, columns=["category", "severity", "metric", "value", "message"])
