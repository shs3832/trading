# K-Quant Lab

K-Quant Lab은 한국 개별주 월간 방어형 멀티팩터 전략을 연구, 백테스트, 추천하기 위한 로컬 CLI 앱입니다. 자동매매 봇이 아니며, 투자 조언 또는 수익 보장 프로그램도 아닙니다.

현재 구현 범위는 `AGENTS.md` 기준 MVP 0과 MVP 1입니다.

- 샘플 데이터 생성 및 샘플 백테스트
- pykrx 가격 데이터 수집 구조
- 월간 리밸런싱 백테스트
- 6개월 모멘텀, 20일 거래대금, 60일 저변동성 점수화
- 저유동성, 고변동성, 급등 과열, 급락 위험, 우선주, 스팩, ETF/ETN, 거래정지 의심 필터
- 거래비용, 슬리피지, 매도세 반영
- KODEX 200 벤치마크 비교
- KOSDAQ 최대 비중과 동일 업종 쏠림 제한 적용
- MDD, 회전율, 거래비용 영향, 신뢰도 등급 출력
- JSON/CSV/HTML 결과 저장

아직 구현하지 않은 범위:

- 실전 주문, 모의 주문, LS증권 API
- DART 재무팩터
- React 대시보드
- KRX/KIND 관리종목, 거래정지, 투자경고 이력 연동
- 상장폐지 이력 기반 생존편향 제거

## 주의

한국 개별주 시장은 변동성이 크며 손실 가능성이 큽니다. pykrx 기반 MVP 1 백테스트는 생존편향, 위험종목 이력 누락, 재무 데이터 발표일 미반영 가능성이 있으므로 참고용으로만 봐야 합니다. 결과 리포트는 수익률보다 MDD, 거래비용, 회전율, 제외 종목 사유, 백테스트 신뢰도 등급을 먼저 확인하는 흐름으로 설계했습니다.

주문 관련 기본값은 항상 비활성화입니다.

```env
ORDER_MODE=disabled
ALLOW_LIVE_ORDER=false
MAX_ORDER_AMOUNT_KRW=0
MAX_DAILY_ORDERS=0
```

## 설치

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e "backend[dev]"
```

pykrx 실제 수집까지 확인하려면 다음처럼 설치합니다.

```bash
pip install -e "backend[dev,pykrx]"
```

## 실행

샘플 데이터로 MVP 0 검증:

```bash
python -m quant_lab.cli run-sample
pytest backend/tests
```

소규모 자동 점검:

```bash
python -m quant_lab.cli smoke-test
```

이 명령은 기본 KOSPI/KOSDAQ 대표 종목 40개로 `2022-01-03 ~ 2024-12-30` 가격 수집, universe 보정, 데이터 검증, 백테스트, 리스크 요약 출력을 한 번에 실행합니다. 전체 KRX 종목 목록 조회에서 `KRX_ID/KRX_PW` 경고가 떠도 직접 지정한 종목 가격이 수집되면 점검은 계속됩니다.

백테스트 요약의 핵심 성과는 첫 포트폴리오 편입 이후 구간만 사용합니다. 최소 가격 이력 조건 때문에 종목을 담지 못한 초기 구간은 `warmup_months`로 표시하고, 전체 기간 참고 성과는 `full_period_performance`에 따로 저장합니다.

설정 확인:

```bash
python -m quant_lab.cli show-config
```

pykrx 가격 데이터 수집:

```bash
python -m quant_lab.cli fetch-prices --start 2018-01-01 --end 2026-04-27
```

백테스트 실행:

```bash
python -m quant_lab.cli --config backend/config/strategy.yaml run-backtest
```

전체 파이프라인:

```bash
python -m quant_lab.cli run-all --start 2018-01-01 --end 2026-04-27
```

이번 달 추천 포트폴리오:

```bash
python -m quant_lab.cli recommend --date 2026-04-27
```

리스크 필터 결과:

```bash
python -m quant_lab.cli risk-check --date 2026-04-27
```

## 결과 파일

백테스트 후 `backend/data/results/` 아래에 결과가 저장됩니다.

- `backtest_summary.json`
- `equity_curve.csv`
- `monthly_returns.csv`
- `selected_stocks.csv`
- `excluded_stocks.csv`
- `risk_warnings.csv`
- `sector_exposure.csv`
- `reliability_grade.json`
- `report.html`

`risk_warnings.csv`는 사람이 읽는 경고뿐 아니라 후속 분석이 가능하도록 아래 컬럼으로 저장됩니다.

- `category`: 평가 구간, 포트폴리오, 시장 레짐, 신뢰도, 제외 사유 등 경고 분류
- `severity`: `info` 또는 `warning`
- `metric`: 관련 지표 이름
- `value`: 관련 지표 값
- `message`: 리포트에 표시할 설명

`excluded_stocks.csv`는 코드형 `reasons`와 함께 `reason_descriptions`를 저장합니다. 예를 들어 `low_liquidity`는 최근 20거래일 평균 거래대금이 기준보다 낮다는 설명으로 함께 표시됩니다.

`selected_stocks.csv`는 월별 최종 편입 내역을 보존하며 `rebalance_date`, `selected_rank`, `ticker`, `name`, `market`, `sector`, `weight`, `score`, `selection_reason`을 우선 컬럼으로 둡니다.

## 백테스트 신뢰도 확인

다음 명령으로 MVP 0/1 신뢰도 검증 테스트를 실행합니다.

```bash
pytest backend/tests
```

현재 테스트는 아래 항목을 확인합니다.

- 월별 결과가 월 1회 단위로 생성되는지
- 리밸런싱일이 월별로 중복되지 않는지
- 거래비용이 0 이상이고, 비용 차감 후 수익률이 `전 수익률 - 거래비용`인지
- 벤치마크 수익률과 벤치마크 누적 지수가 결과에 포함되는지
- 저유동성, 고변동성, 급등 과열 필터가 제외 사유로 실제 기록되는지
- 최종 선정 종목과 제외 종목이 CSV로 저장되는지
- `reliability_grade.json`에 백테스트 신뢰도 등급이 저장되는지

결과 해석은 아래 순서로 합니다.

1. `backtest_summary.json`의 `evaluation`에서 warm-up 제외 개월 수와 평가 시작일을 확인합니다.
2. `performance.mdd`, `performance.turnover`, `performance.cost_impact`를 먼저 봅니다.
3. `performance.excess_return`은 `benchmark_cumulative_return`과 함께 봅니다.
4. `excluded_stocks.csv`에서 제외 사유가 의도대로 쌓이는지 확인합니다.
5. `selected_stocks.csv`에서 특정 업종이나 시장에 과도하게 몰리지 않는지 확인합니다.
6. `reliability_grade.json`이 C 또는 D라면 실전 판단용이 아니라 연구/점검용으로만 봅니다.

## 설정

주요 설정은 `backend/config/strategy.yaml`과 `backend/config/risk.yaml`에 있습니다. MVP 1에서는 실제 실행 우선순위를 `strategy.yaml`에 둡니다. `risk.yaml`은 리스크 기준과 후속 확장 TODO를 문서화하는 보조 설정입니다.

## 다음 단계

1. pykrx 실제 수집 결과 품질 확인
2. 2018-01-01부터 2026-04-27까지 월간 리밸런싱 백테스트 실행
3. KODEX 200 대비 성과, MDD, 회전율, 거래비용 영향 확인
4. 결과가 말이 되면 MVP 1.5에서 KRX/KIND 위험종목 이력과 시장 리스크 필터 강화
5. 그 다음 MVP 2에서 DART 재무팩터 추가
