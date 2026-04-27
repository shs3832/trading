from __future__ import annotations

from quant_lab.domain.models import ReliabilityGrade


def reliability_grade(source: str) -> ReliabilityGrade:
    if source == "pykrx":
        return ReliabilityGrade(
            grade="C",
            reason="pykrx 가격 기반 백테스트이며 일부 위험종목 이력과 생존편향 처리가 불완전할 수 있습니다.",
            limitations=[
                "상장폐지 종목 이력이 완전하지 않을 수 있음",
                "KRX/KIND 관리종목, 거래정지, 투자경고 이력 미연동",
                "DART 재무 데이터 발표일 미반영",
            ],
        )
    return ReliabilityGrade(
        grade="D",
        reason="샘플 데이터 기반 참고용 백테스트입니다. 실전 판단에 사용하면 안 됩니다.",
        limitations=[
            "인위적으로 생성한 샘플 가격 데이터 사용",
            "생존편향, 거래정지, 관리종목 이력 미반영",
            "실제 체결 가능성, 호가 공백, 세부 세금 정책 미검증",
        ],
    )
