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
python -m quant_lab.cli run-backtest --config backend/config/strategy.yaml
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

## 설정

주요 설정은 `backend/config/strategy.yaml`과 `backend/config/risk.yaml`에 있습니다. MVP 1에서는 실제 실행 우선순위를 `strategy.yaml`에 둡니다. `risk.yaml`은 리스크 기준과 후속 확장 TODO를 문서화하는 보조 설정입니다.

## 다음 단계

1. pykrx 실제 수집 결과 품질 확인
2. 2018-01-01부터 2026-04-27까지 월간 리밸런싱 백테스트 실행
3. KODEX 200 대비 성과, MDD, 회전율, 거래비용 영향 확인
4. 결과가 말이 되면 MVP 1.5에서 KRX/KIND 위험종목 이력과 시장 리스크 필터 강화
5. 그 다음 MVP 2에서 DART 재무팩터 추가
