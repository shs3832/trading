from __future__ import annotations

import pandas as pd


def score_candidates(candidates: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    if candidates.empty:
        return candidates.assign(score=pd.Series(dtype=float))

    scored = candidates.copy()
    scored["momentum_6m_score"] = _percentile(scored["momentum_6m"], higher_is_better=True)
    scored["liquidity_20d_score"] = _percentile(scored["avg_trading_value_20d"], higher_is_better=True)
    scored["volatility_60d_inverse_score"] = _percentile(scored["volatility_60d"], higher_is_better=False)
    scored["overheat_penalty_score"] = _overheat_score(scored["return_20d"])
    scored["score"] = (
        scored["momentum_6m_score"] * weights.get("momentum_6m", 0.0)
        + scored["liquidity_20d_score"] * weights.get("liquidity_20d", 0.0)
        + scored["volatility_60d_inverse_score"] * weights.get("volatility_60d_inverse", 0.0)
        + scored["overheat_penalty_score"] * weights.get("overheat_penalty", 0.0)
    )
    scored["selection_reason"] = scored.apply(_selection_reason, axis=1)
    return scored.sort_values(["score", "avg_trading_value_20d"], ascending=[False, False]).reset_index(drop=True)


def _percentile(series: pd.Series, higher_is_better: bool) -> pd.Series:
    pct = series.rank(pct=True, method="average")
    if not higher_is_better:
        pct = 1 - pct + (1 / max(len(series), 1))
    return (pct.fillna(0) * 100).clip(0, 100)


def _overheat_score(return_20d: pd.Series) -> pd.Series:
    score = 100 - (return_20d.clip(lower=0) / 0.30 * 100)
    return score.clip(0, 100).fillna(0)


def _selection_reason(row: pd.Series) -> str:
    parts = [
        f"6M momentum {row['momentum_6m_score']:.1f}",
        f"liquidity {row['liquidity_20d_score']:.1f}",
        f"low volatility {row['volatility_60d_inverse_score']:.1f}",
    ]
    return "; ".join(parts)
