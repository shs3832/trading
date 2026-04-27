from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReliabilityGrade:
    grade: str
    reason: str
    limitations: list[str]


@dataclass(frozen=True)
class BacktestWindow:
    start: str
    end: str
