# AGENTS.md — K-Quant Lab 한국시장 리스크 강화 개발 지시서

이 문서는 Codex가 프로젝트 루트에서 읽고 개발을 진행하기 위한 작업 명세서다.  
목표는 **한국 개별주 월간 퀀트 전략을 연구·백테스트·추천하는 로컬 앱**을 만드는 것이다.

이 프로젝트는 자동매매 봇이 아니다.  
가장 중요한 목표는 **한국시장의 높은 변동성, 저유동성, 테마주, 코스닥 쏠림, 거래정지, 관리종목, 급등락 리스크를 최대한 피하면서 전략을 검증하는 것**이다.

---

## 0. 최상위 원칙

Codex는 이 원칙을 항상 우선한다.

```text
1. 처음부터 실전 주문 기능을 만들지 않는다.
2. 백테스트와 월간 추천 포트폴리오를 먼저 만든다.
3. 한국 개별주는 변동성이 크므로 수익률보다 리스크 필터를 우선한다.
4. 이상한 종목을 잘 피하는 것이 좋은 종목을 찾는 것보다 먼저다.
5. LS증권 API는 초반 데이터/전략 개발용이 아니라 후반 현재가·잔고·모의주문 연결용이다.
6. 실전 주문 기능은 기본값 disabled이며, 마지막 단계에서만 제한적으로 구현한다.
7. 모든 결과물은 투자 조언이 아니라 전략 검증 도구로 표시한다.
```

주문 관련 기본값은 반드시 아래와 같아야 한다.

```env
ORDER_MODE=disabled
ALLOW_LIVE_ORDER=false
MAX_ORDER_AMOUNT_KRW=0
MAX_DAILY_ORDERS=0
```

`ORDER_MODE=disabled`일 때는 어떤 상황에서도 실제 주문 API를 호출하면 안 된다.

---

## 1. 프로젝트 이름

```text
K-Quant Lab
```

한국 주식 개별종목을 대상으로 월 1회 리밸런싱하는 퀀트 전략을 검증하는 앱이다.

---

## 2. 개발 목적

이 프로젝트는 돈을 자동으로 매매하는 봇이 아니라, 다음을 수행하는 **퀀트 전략 검증 도구**다.

```text
1. 한국 주식 데이터를 수집한다.
2. 한국시장 특화 위험 종목을 제외한다.
3. 가치, 퀄리티, 모멘텀, 유동성, 변동성 팩터를 계산한다.
4. 월 1회 추천 포트폴리오를 만든다.
5. 과거 데이터로 백테스트한다.
6. KOSPI200 또는 KODEX 200 같은 벤치마크와 비교한다.
7. 전략의 장점보다 약점과 위험 구간을 먼저 보여준다.
8. 제외 종목과 제외 사유를 리포트로 보여준다.
9. 나중에 LS증권 API로 현재가/잔고 조회를 붙인다.
10. 실전 주문은 기본적으로 금지하고, 모의투자 검증 이후에만 제한적으로 확장한다.
```

---

## 3. 가장 추천하는 전체 개발 순서

Codex는 아래 순서로만 개발한다.

```text
MVP 0: 프로젝트 골격 + 샘플 데이터 기반 테스트
MVP 1: pykrx 기반 가격 데이터 백테스트 CLI
MVP 1.5: 한국시장 리스크 필터 강화
MVP 2: DART 재무팩터 추가
MVP 3: 리포트/React 대시보드
MVP 4: LS증권 읽기 전용 현재가·잔고 조회
MVP 5: LS증권 모의투자 주문
MVP 6: 제한적 실전 주문, 기본 비활성화
```

실전 주문보다 중요한 질문은 다음이다.

```text
전략이 KODEX 200보다 나은가?
수익률이 좋아도 최대낙폭이 너무 크지 않은가?
거래비용과 슬리피지를 반영해도 의미가 있는가?
특정 한두 종목 수익에 의존하지 않는가?
코스닥/바이오/테마주에 과도하게 끌려가지 않는가?
거래정지, 관리종목, 저유동성 종목을 잘 피하는가?
하락장에서는 현금 비중을 늘리거나 신규 매수를 줄이는가?
백테스트 신뢰도는 어느 등급인가?
```

---

## 4. 금지 사항

Codex는 아래 기능을 먼저 만들면 안 된다.

```text
- 실전 자동매수/자동매도
- 장중 단타 매매
- 분봉 기반 매매
- 레버리지/인버스 ETF 매매
- 선물/옵션/파생상품 매매
- 급등주/테마주 추격매수 전략
- 코스닥 급등주 중심 전략
- API Key 또는 Secret을 프론트엔드에 노출하는 코드
- 주문 실패 시 자동 재주문하는 코드
- 중복 주문 방지 없이 주문하는 코드
- 실전 계좌에 기본 연결되는 코드
- 백테스트 수익률만 강조하고 위험을 숨기는 리포트
```

---

## 5. 권장 기술 스택

### 5.1 Backend

```text
Python 3.11+
pandas
numpy
pydantic
pyyaml
pytest
matplotlib 또는 plotly
SQLite
python-dotenv, LS API 단계 이후
```

초기에는 FastAPI를 붙이지 않아도 된다.  
먼저 CLI와 백테스트 엔진을 만든다.

### 5.2 Frontend

대시보드를 만들 때는 다음을 사용한다.

```text
React
TypeScript
Vite 또는 Next.js
```

초기에는 Vite + React + TypeScript를 권장한다.  
Next.js가 꼭 필요하지 않다면 단순한 Vite 앱이 더 좋다.

### 5.3 Data Source

```text
프로토타입 가격 데이터: pykrx
재무 데이터: OpenDART
공식 가격 데이터: KRX Open API, 추후 확장
투자유의 종목 데이터: KRX/KIND, 추후 확장
현재가/잔고/주문: LS증권 OPEN API, 추후 확장
```

초기 MVP에서는 `pykrx`만 사용해도 된다.  
재무 팩터는 MVP 2에서 붙인다.  
관리종목, 거래정지, 투자경고 등은 MVP 1.5 이후 최대한 빠르게 붙인다.

---

## 6. 전체 아키텍처

```text
K-Quant Lab

[Data Layer]
- 가격 데이터 수집
- 거래대금 데이터 수집
- 시가총액 데이터 수집
- 재무 데이터 수집
- 벤치마크 데이터 수집
- 투자유의 종목 데이터 수집

[Strategy Layer]
- 투자 universe 생성
- 제외 필터 적용
- 팩터 계산
- 종목 점수화
- 상위 종목 선정
- 포트폴리오 비중 계산

[Risk Layer]
- 저유동성 제외
- 변동성 과다 종목 제외
- 급등 과열 종목 제외
- 급락 위험 종목 제외
- 코스닥 비중 제한
- 업종 쏠림 제한
- 시장 하락장 필터
- 한 종목 최대 비중 제한

[Backtest Layer]
- 월간 리밸런싱
- 거래비용 반영
- 슬리피지 반영
- 벤치마크 비교
- MDD 계산
- 백테스트 신뢰도 등급 표시

[Report Layer]
- 누적수익률
- 월별 수익률
- 최대낙폭
- 종목 교체 내역
- 제외 종목 사유
- 위험 경고
- 백테스트 한계

[Broker Layer]
- Paper broker
- LS read-only broker
- LS paper trading broker
- LS live broker, 기본 비활성화

[Frontend Layer]
- 전략 설정 화면
- 백테스트 결과 화면
- 추천 종목 화면
- 위험 필터 화면
- 제외 종목 화면
- 가상 포트폴리오 화면
```

---

## 7. 추천 폴더 구조

```text
k-quant-lab/
├─ backend/
│  ├─ quant_lab/
│  │  ├─ __init__.py
│  │  ├─ cli.py
│  │  ├─ config.py
│  │  │
│  │  ├─ data/
│  │  │  ├─ __init__.py
│  │  │  ├─ interfaces.py
│  │  │  ├─ pykrx_provider.py
│  │  │  ├─ dart_provider.py
│  │  │  ├─ krx_kind_provider.py
│  │  │  ├─ benchmark_provider.py
│  │  │  └─ storage.py
│  │  │
│  │  ├─ domain/
│  │  │  ├─ __init__.py
│  │  │  ├─ models.py
│  │  │  └─ types.py
│  │  │
│  │  ├─ strategy/
│  │  │  ├─ __init__.py
│  │  │  ├─ universe.py
│  │  │  ├─ filters.py
│  │  │  ├─ factors.py
│  │  │  ├─ scoring.py
│  │  │  └─ portfolio.py
│  │  │
│  │  ├─ risk/
│  │  │  ├─ __init__.py
│  │  │  ├─ liquidity.py
│  │  │  ├─ volatility.py
│  │  │  ├─ overheat.py
│  │  │  ├─ market_regime.py
│  │  │  ├─ concentration.py
│  │  │  ├─ position_limit.py
│  │  │  └─ trade_guard.py
│  │  │
│  │  ├─ backtest/
│  │  │  ├─ __init__.py
│  │  │  ├─ engine.py
│  │  │  ├─ performance.py
│  │  │  ├─ benchmark.py
│  │  │  └─ reliability.py
│  │  │
│  │  ├─ broker/
│  │  │  ├─ __init__.py
│  │  │  ├─ paper_broker.py
│  │  │  ├─ ls_client.py
│  │  │  └─ order_manager.py
│  │  │
│  │  └─ report/
│  │     ├─ __init__.py
│  │     ├─ summary.py
│  │     ├─ warnings.py
│  │     └─ charts.py
│  │
│  ├─ tests/
│  │  ├─ test_filters.py
│  │  ├─ test_risk_filters.py
│  │  ├─ test_factors.py
│  │  ├─ test_portfolio.py
│  │  ├─ test_backtest_engine.py
│  │  ├─ test_reliability_grade.py
│  │  └─ test_trade_guard.py
│  │
│  ├─ config/
│  │  ├─ strategy.yaml
│  │  └─ risk.yaml
│  │
│  ├─ data/
│  │  ├─ raw/
│  │  ├─ processed/
│  │  └─ results/
│  │
│  ├─ pyproject.toml
│  └─ README.md
│
├─ frontend/
│  ├─ src/
│  │  ├─ pages/
│  │  ├─ components/
│  │  ├─ charts/
│  │  ├─ api/
│  │  └─ types/
│  ├─ package.json
│  └─ README.md
│
├─ AGENTS.md
├─ README.md
└─ .gitignore
```

---

## 8. 전략 설계

### 8.1 전략명

```text
Korea Monthly Defensive Multi-Factor 20
```

### 8.2 전략 개요

월 1회 한국 개별주 중 20종목을 선정해 동일비중으로 보유하는 롱온리 전략이다.  
단, 한국시장 특성을 고려해 **변동성, 과열, 유동성, 코스닥 쏠림, 업종 쏠림, 시장 하락장 필터를 강하게 적용**한다.

```text
대상: 코스피 + 코스닥 보통주
매매 주기: 월 1회
종목 수: 20개
비중: 각 5% 동일비중
벤치마크: KOSPI200 또는 KODEX 200
초기 주문 방식: 주문 없음, 추천만 출력
전략 방향: 수익률 극대화보다 위험종목 제외 우선
```

---

## 9. Universe 생성 규칙

초기 MVP에서는 아래 규칙으로 universe를 만든다.

```text
1. 코스피/코스닥 상장 종목을 가져온다.
2. ETF, ETN, 우선주, 스팩은 제외한다.
3. 가격 데이터가 부족한 종목은 제외한다.
4. 최근 20거래일 평균 거래대금이 낮은 종목은 제외한다.
5. 시가총액 데이터가 있다면 시가총액 하위 20%를 제외한다.
6. 가격이 비정상적으로 멈춰 있는 종목은 거래정지 의심으로 제외한다.
7. 추후 KRX/KIND 데이터로 관리종목, 거래정지, 투자경고 종목을 제외한다.
8. 코스닥 종목은 전체 포트폴리오 비중 제한을 적용한다.
```

---

## 10. 한국시장 특화 제외 필터

한국 개별주에서는 제외 필터가 핵심이다.  
Codex는 수익률을 높이기 전에 아래 필터를 먼저 구현한다.

### 10.1 기본 필터

```text
- 최근 1년 가격 데이터 부족 종목 제외
- 우선주 제외
- 스팩 제외
- ETF/ETN 제외
- 거래정지처럼 가격이 비정상적으로 멈춘 종목 제외
- 액면분할/병합 등 가격 데이터 이상치 의심 종목 경고
```

### 10.2 유동성 필터

```text
프로토타입 기준:
- 최근 20거래일 평균 거래대금 10억 원 미만 제외

가상운용 기준:
- 최근 20거래일 평균 거래대금 30억 원 미만 제외

실전 후보 기준:
- 최근 20거래일 평균 거래대금 50억 원 미만 제외
```

거래대금 기준은 코드에 고정하지 않고 `config/risk.yaml`에서 조정 가능하게 한다.

### 10.3 변동성 필터

```text
- 최근 20거래일 변동성 상위 20% 종목 제외
- 최근 60거래일 변동성 상위 20% 종목 제외
- 최근 3개월 변동성이 과도한 종목 제외 또는 강한 감점
```

MVP 1에서는 데이터가 단순하므로 우선 `max_volatility_60d_percentile`을 구현한다.

### 10.4 급등 과열 필터

```text
- 최근 20거래일 수익률 +30% 이상 종목 제외 또는 강한 감점
- 최근 60거래일 수익률 +80% 이상 종목 제외 또는 강한 감점
- 최근 5거래일 내 상한가 발생 종목 제외
- 최근 20거래일 내 상한가 2회 이상 발생 종목 제외
```

한국시장에서는 단순 모멘텀이 테마주와 급등주를 잡을 수 있다.  
따라서 모멘텀 점수와 과열 패널티를 반드시 함께 사용한다.

### 10.5 급락 위험 필터

```text
- 최근 20거래일 수익률 -30% 이하 종목 제외
- 최근 60거래일 수익률 -50% 이하 종목 제외
- 연속 하락 및 거래대금 급증 종목은 경고 표시
```

급락 종목은 저가 매수처럼 보일 수 있지만, 한국 개별주에서는 악재 반영 중일 수 있으므로 초기 전략에서는 제외한다.

### 10.6 KRX/KIND 투자유의 필터

데이터 연동이 가능해지는 즉시 아래 종목은 제외한다.

```text
- 관리종목
- 투자주의환기종목
- 매매거래정지종목
- 불성실공시법인
- 투자주의종목
- 투자경고종목
- 투자위험종목
- 실질심사법인
- 횡령/배임 관련 공시 종목
- 감사의견 비적정 또는 의심 종목
```

MVP 1에서는 이 필터가 완전하지 않을 수 있으므로 리포트에 한계 문구를 표시한다.

### 10.7 재무 위험 필터

DART 데이터 연결 이후 아래 종목은 제외한다.

```text
- 적자 지속 기업
- 자본잠식 의심 기업
- 부채비율 과도 기업
- 영업현금흐름 악화 기업, 데이터 가능 시
- 감사의견 이슈 기업, 데이터 가능 시
```

---

## 11. 시장/업종/테마 쏠림 제한

한국 개별주는 20종목으로 분산해도 실제로는 한 업종이나 테마에 몰릴 수 있다.  
따라서 아래 제한을 둔다.

### 11.1 코스닥 비중 제한

```text
기본값:
- 코스닥 전체 비중 최대 30%

설정값:
- max_kosdaq_weight: 0.30
```

초기에는 KOSPI 중심으로 시작하고, 코스닥은 제한적으로 포함한다.

### 11.2 업종 쏠림 제한

```text
기본값:
- 동일 업종 최대 25%
- 동일 업종 최대 5종목
```

업종 데이터가 없으면 MVP 1에서는 경고 기능만 구현하고, MVP 2 이후 정확히 적용한다.

### 11.3 테마 쏠림 경고

정확한 테마 분류가 어렵더라도 리포트에는 다음 경고 기능을 추가한다.

```text
- 바이오/제약 쏠림 경고
- 2차전지 쏠림 경고
- 반도체 소부장 쏠림 경고
- 정치/정책 테마 의심 종목 경고, 데이터 가능 시
```

초기에는 업종명 기반으로 단순 경고만 구현해도 된다.

---

## 12. 시장 레짐 필터

한국시장 전체가 약할 때는 좋은 개별주를 고르는 것보다 신규 매수를 줄이는 것이 중요하다.

### 12.1 기본 시장 필터

```text
벤치마크:
- KOSPI200

조건:
- KOSPI200이 200일 이동평균 아래이면 위험 국면으로 판단
- KOSDAQ 지수가 200일 이동평균 아래이면 코스닥 신규 편입 축소
```

### 12.2 위험 국면 대응

위험 국면에서는 아래 규칙을 적용한다.

```text
- 신규 매수 비중 축소
- 최소 현금 비중 확대
- 코스닥 편입 축소
- 추천 리포트에 위험 경고 표시
- 주문 기능이 활성화되어 있더라도 자동 주문 금지 또는 수동 확인 요구
```

예시 설정:

```yaml
market_regime:
  enabled: true
  benchmark: KOSPI200
  moving_average_days: 200
  if_below_ma:
    max_stock_weight: 0.50
    min_cash_weight: 0.50
    reduce_kosdaq_exposure: true
    block_live_orders: true
```

---

## 13. 팩터 설계

처음에는 너무 복잡하게 만들지 않는다.  
아래 4개 축으로 설계한다.

```text
가치 Value
퀄리티 Quality
모멘텀 Momentum
리스크/유동성 Risk & Liquidity
```

### 13.1 MVP 1차 팩터

재무 데이터 없이 가격 데이터만으로 시작한다.

```text
Momentum 6M:
- 최근 6개월 수익률
- 높을수록 가점
- 단, 과열 필터 통과 종목만 사용

Short-term Overheat Penalty:
- 최근 1개월 급등률이 과도하면 감점 또는 제외

Liquidity:
- 최근 20거래일 평균 거래대금
- 너무 낮으면 제외

Volatility:
- 최근 20/60거래일 변동성
- 너무 높으면 제외 또는 감점
```

### 13.2 MVP 2차 팩터

DART 재무 데이터를 붙인 뒤 추가한다.

```text
Value:
- PER 낮을수록 가점
- PBR 낮을수록 가점

Quality:
- ROE 높을수록 가점
- 영업이익률 높을수록 가점
- 부채비율 낮을수록 가점
- 영업이익 흑자 여부
```

---

## 14. 점수화 방식

팩터마다 순위를 계산한 뒤 0~100점으로 정규화한다.

### 14.1 MVP 1 권장 가중치

한국시장에서는 모멘텀 비중을 너무 높이면 급등주/테마주를 잡을 가능성이 크다.  
따라서 MVP 1은 아래처럼 보수적으로 시작한다.

```text
Momentum 6M: 40%
Liquidity 20D: 25%
Inverse Volatility 60D: 25%
Overheat Penalty: 10%
```

### 14.2 MVP 2 권장 가중치

재무팩터가 붙으면 아래처럼 전환한다.

```text
Value: 30%
Quality: 30%
Momentum: 25%
Risk/Liquidity: 15%
```

### 14.3 점수화 규칙

```text
- 값이 없는 팩터는 해당 종목을 제외하거나 강한 감점을 준다.
- 극단값은 winsorize 또는 percentile clip 처리한다.
- 특정 팩터 하나만으로 상위권에 올라오지 않도록 한다.
- 최종 추천 종목에는 각 팩터 점수와 선정 사유를 표시한다.
```

---

## 15. 포트폴리오 구성

```text
선정 종목 수: 20개
기본 비중: 동일비중 5%
한 종목 최대 비중: 5%
최소 현금 비중: 시장 레짐에 따라 0~50%
리밸런싱 주기: 매월 1회
리밸런싱 날짜: 매월 마지막 거래일 또는 첫 거래일, 설정값으로 관리
코스닥 최대 비중: 기본 30%
동일 업종 최대 비중: 기본 25%
```

초기에는 동일비중만 구현한다.  
시가총액가중, 점수가중, 리스크패리티는 나중에 확장한다.

---

## 16. 백테스트 규칙

### 16.1 기본 규칙

```text
- 월 1회 리밸런싱
- 리밸런싱일 기준 사용 가능한 데이터만 사용
- 상위 20종목 동일비중
- 현금 비중은 시장 레짐에 따라 조정 가능
- 거래비용은 설정값으로 반영
- 매도세/수수료/슬리피지는 config에서 변경 가능하게 구현
- 과열/변동성/유동성 필터는 백테스트에도 동일하게 적용
```

### 16.2 거래비용 기본값

정확한 세율과 비용은 바뀔 수 있으므로 코드에 고정하지 않는다.  
`config/strategy.yaml`에서 설정한다.

```yaml
trading_cost:
  buy_fee: 0.00015
  sell_fee: 0.00015
  sell_tax: 0.002
  slippage: 0.001
```

한국 개별주는 호가 공백과 체결 차이가 생길 수 있으므로 초기 슬리피지는 보수적으로 잡는다.

### 16.3 Look-ahead bias 방지

재무 데이터는 발표일 이후에만 사용할 수 있게 설계한다.  
아직 발표일 데이터 처리가 어렵다면 재무 팩터 백테스트 결과에 다음 문구를 표시한다.

```text
주의: 재무 데이터 발표일 반영이 완전하지 않아 과거 성과가 과대평가될 수 있습니다.
```

### 16.4 생존편향 주의

초기 pykrx 기반 데이터는 상장폐지 종목 처리가 완전하지 않을 수 있다.  
리포트에 다음 문구를 표시한다.

```text
주의: 현재 백테스트는 생존편향을 완전히 제거하지 못했을 수 있습니다.
```

### 16.5 백테스트 신뢰도 등급

백테스트 결과에는 반드시 신뢰도 등급을 표시한다.

```text
A등급:
- 상장폐지, 거래정지, 관리종목 이력, 재무제표 발표일, 비용, 슬리피지를 모두 반영

B등급:
- 주요 비용과 일부 공시일, 일부 위험종목 이력을 반영

C등급:
- 생존편향 가능성이 있고 일부 위험종목 이력이 누락될 수 있음

D등급:
- 참고용 백테스트. 실전 판단에 사용하면 안 됨
```

초기 `pykrx` 기반 백테스트는 기본적으로 C 또는 D 등급으로 표시한다.

---

## 17. 성과 지표

백테스트 결과에는 반드시 아래 지표를 포함한다.

```text
- 누적수익률
- CAGR
- 월별 수익률
- 연도별 수익률
- 최대낙폭, MDD
- 변동성
- 샤프 비율, 단순 계산 가능 시
- 승률
- 월간 거래 회전율
- 거래비용 반영 전/후 수익률
- 벤치마크 대비 초과수익
- 최악의 1개월 수익률
- 최악의 3개월 구간 수익률
- 코스닥 편입 비중 추이
- 업종별 비중 추이
- 제외 종목 수와 제외 사유 통계
- 백테스트 신뢰도 등급
```

리포트는 수익률보다 위험 지표를 먼저 보여준다.

---

## 18. 리포트 출력

CLI 실행 후 아래 파일을 생성한다.

```text
backend/data/results/backtest_summary.json
backend/data/results/equity_curve.csv
backend/data/results/monthly_returns.csv
backend/data/results/selected_stocks.csv
backend/data/results/excluded_stocks.csv
backend/data/results/risk_warnings.csv
backend/data/results/sector_exposure.csv
backend/data/results/reliability_grade.json
backend/data/results/report.html
```

`report.html`에는 최소한 다음이 포함되어야 한다.

```text
- 전략명
- 기간
- 사용한 설정값
- 백테스트 신뢰도 등급
- 누적수익률 차트
- 벤치마크 비교 차트
- 최대낙폭 차트
- 월별 수익률 표
- 최악의 손실 구간
- 최종 추천 종목 목록
- 종목별 선정 사유
- 제외 종목 사유 요약
- 코스닥 비중
- 업종 쏠림 경고
- 시장 레짐 경고
- 데이터 한계와 주의사항
```

---

## 19. CLI 명령어 설계

아래 명령어를 목표로 구현한다.

```bash
# 설정 확인
python -m quant_lab.cli show-config

# 샘플 데이터로 테스트
python -m quant_lab.cli run-sample

# 가격 데이터 가져오기
python -m quant_lab.cli fetch-prices --start 2018-01-01 --end 2026-04-27

# 데이터 품질 검사
python -m quant_lab.cli validate-data

# 백테스트 실행
python -m quant_lab.cli run-backtest --config backend/config/strategy.yaml

# 이번 달 추천 포트폴리오 생성
python -m quant_lab.cli recommend --date 2026-04-27

# 리스크 필터 결과 확인
python -m quant_lab.cli risk-check --date 2026-04-27

# 리포트 생성
python -m quant_lab.cli make-report

# 전체 파이프라인 실행
python -m quant_lab.cli run-all --start 2018-01-01 --end 2026-04-27
```

---

## 20. 설정 파일 예시

`backend/config/strategy.yaml` 예시:

```yaml
project:
  name: K-Quant Lab
  strategy_name: Korea Monthly Defensive Multi-Factor 20

market:
  include_markets:
    - KOSPI
    - KOSDAQ
  exclude_preferred_shares: true
  exclude_spac: true
  exclude_etf_etn: true

rebalance:
  frequency: monthly
  day: last_trading_day
  portfolio_size: 20
  weighting: equal

filters:
  min_price_history_days: 252
  min_avg_trading_value_20d: 1000000000
  exclude_bottom_market_cap_percentile: 20
  max_volatility_20d_percentile: 80
  max_volatility_60d_percentile: 80
  exclude_return_20d_above: 0.30
  exclude_return_60d_above: 0.80
  exclude_return_20d_below: -0.30
  exclude_return_60d_below: -0.50
  exclude_recent_limit_up: true
  max_limit_up_count_20d: 1

factors:
  mvp1_weights:
    momentum_6m: 0.40
    liquidity_20d: 0.25
    volatility_60d_inverse: 0.25
    overheat_penalty: 0.10
  full_weights:
    value: 0.30
    quality: 0.30
    momentum: 0.25
    risk_liquidity: 0.15

portfolio:
  max_position_weight: 0.05
  max_kosdaq_weight: 0.30
  max_sector_weight: 0.25
  min_cash_weight_normal: 0.00
  min_cash_weight_risk_off: 0.50

market_regime:
  enabled: true
  benchmark: KOSPI200
  moving_average_days: 200
  if_below_ma:
    max_stock_weight: 0.50
    min_cash_weight: 0.50
    reduce_kosdaq_exposure: true
    block_live_orders: true

trading_cost:
  buy_fee: 0.00015
  sell_fee: 0.00015
  sell_tax: 0.002
  slippage: 0.001

benchmark:
  type: index_or_etf
  symbol: KOSPI200

report:
  show_reliability_grade: true
  show_data_limitations: true
  show_exclusion_reasons: true
  show_risk_warnings_first: true

safety:
  order_mode: disabled
  allow_live_order: false
  max_order_amount_krw: 0
  max_daily_orders: 0
```

`backend/config/risk.yaml` 예시:

```yaml
risk:
  max_position_weight: 0.05
  max_sector_weight: 0.25
  max_kosdaq_weight: 0.30
  min_cash_weight: 0.00
  allow_leverage: false
  allow_short_selling: false
  allow_derivatives: false
  allow_intraday_trading: false

liquidity:
  prototype_min_avg_trading_value_20d: 1000000000
  paper_min_avg_trading_value_20d: 3000000000
  live_candidate_min_avg_trading_value_20d: 5000000000

volatility:
  exclude_top_volatility_percentile_20d: 20
  exclude_top_volatility_percentile_60d: 20

concentration:
  max_same_sector_count: 5
  max_sector_weight: 0.25
  max_kosdaq_weight: 0.30

broker:
  default_mode: disabled
  allowed_modes:
    - disabled
    - paper
    - read_only
  live_mode_requires_manual_override: true
```

---

## 21. LS증권 API 확장 설계

LS증권 API는 MVP 4 이후에만 붙인다.  
처음에는 읽기 전용 기능만 구현한다.

### 21.1 LS API 단계

```text
Phase LS-1: 현재가 조회
Phase LS-2: 잔고 조회
Phase LS-3: 추천 포트폴리오와 실제 잔고 비교
Phase LS-4: 모의투자 주문
Phase LS-5: 체결 확인
Phase LS-6: 제한적 실전 주문, 기본 disabled
```

### 21.2 LS API 보안 규칙

```text
- App Key와 Secret은 .env 파일에만 저장한다.
- .env는 절대 Git에 커밋하지 않는다.
- React 프론트엔드에 App Key/Secret을 전달하지 않는다.
- 실전 키와 모의투자 키를 분리한다.
- 기본 서버 환경은 read_only 또는 disabled다.
- 프론트엔드는 반드시 백엔드를 통해서만 API 결과를 본다.
```

### 21.3 주문 관련 기본값

```env
ORDER_MODE=disabled
ALLOW_LIVE_ORDER=false
MAX_ORDER_AMOUNT_KRW=0
MAX_DAILY_ORDERS=0
```

실전 주문 기능을 구현하더라도 `ALLOW_LIVE_ORDER=true` 없이는 작동하면 안 된다.

---

## 22. 주문 안전장치

주문 기능은 가장 마지막에 구현한다.  
구현 시 아래 테스트가 반드시 있어야 한다.

```text
1. ORDER_MODE=disabled이면 주문 함수가 호출되지 않는다.
2. 같은 종목 같은 방향 주문이 중복으로 나가지 않는다.
3. 하루 주문 횟수 제한을 넘으면 주문하지 않는다.
4. 1회 주문금액 제한을 넘으면 주문하지 않는다.
5. 체결 확인 전 추가 주문하지 않는다.
6. 잔고 조회 실패 시 주문하지 않는다.
7. 현재가 조회 실패 시 주문하지 않는다.
8. 시장 레짐 위험 국면이면 실전 주문을 막는다.
9. API 오류 발생 시 즉시 중단한다.
10. 실전키와 모의키가 섞이면 중단한다.
11. 프론트엔드에서 직접 주문 API를 호출할 수 없다.
12. live mode 전환은 수동 override와 config 확인이 모두 있어야 한다.
```

---

## 23. 프론트엔드 대시보드

프론트엔드는 MVP 3 이후 만든다.  
처음부터 화려하게 만들지 말고 백테스트 결과와 리스크를 잘 보여주는 데 집중한다.

### 23.1 화면 구성

```text
1. Dashboard
   - 누적수익률
   - 벤치마크 대비 성과
   - MDD
   - CAGR
   - 백테스트 신뢰도 등급
   - 주요 경고

2. Screener
   - 이번 달 후보 종목
   - 종목별 팩터 점수
   - 선정 사유

3. Exclusion
   - 제외 종목 목록
   - 제외 사유
   - 제외 사유별 통계

4. Risk
   - 코스닥 비중
   - 업종 비중
   - 변동성 상위 제외 종목
   - 과열 제외 종목
   - 시장 레짐 상태

5. Backtest
   - 기간별 수익률
   - 월별 수익률 표
   - 거래비용 전/후 비교
   - 최악의 손실 구간

6. Portfolio
   - 현재 추천 포트폴리오
   - 목표 비중
   - 가상 보유 현황

7. Settings
   - 팩터 가중치
   - 거래비용
   - 종목 수
   - 리밸런싱 주기
   - 리스크 필터 기준
```

### 23.2 UI 원칙

```text
- 수익률만 강조하지 않는다.
- 위험 지표를 같이 보여준다.
- 제외 사유를 명확히 보여준다.
- 백테스트 신뢰도 등급을 숨기지 않는다.
- 실전 주문 버튼은 만들지 않는다.
- 나중에 주문 버튼을 만들더라도 기본값은 disabled다.
```

---

## 24. 테스트 요구사항

### 24.1 Backend 테스트

```text
- 필터가 저유동성 종목을 제외하는지
- 급등 과열 종목이 제외되는지
- 급락 위험 종목이 제외되는지
- 변동성 상위 종목이 제외되는지
- 코스닥 비중 제한이 적용되는지
- 업종 쏠림 제한이 적용되는지
- 시장 레짐 위험 국면에서 현금 비중이 늘어나는지
- 팩터 점수가 정상 계산되는지
- 동일비중 포트폴리오 합계가 1.0인지
- 월간 리밸런싱이 정상 동작하는지
- 거래비용이 수익률에 반영되는지
- MDD 계산이 맞는지
- 백테스트 신뢰도 등급이 표시되는지
- 주문 disabled 상태에서 주문이 막히는지
```

### 24.2 Frontend 테스트

```text
- 백테스트 결과 JSON을 정상 표시하는지
- 수익률/위험지표 카드가 표시되는지
- 신뢰도 등급이 표시되는지
- 추천 종목 테이블이 표시되는지
- 제외 사유 테이블이 표시되는지
- 코스닥/업종 쏠림 경고가 표시되는지
- Settings 변경 시 값이 저장되는지, 추후 구현
```

---

## 25. MVP별 작업 범위

### MVP 0 — 프로젝트 골격과 샘플 데이터

목표:

```text
실제 외부 API 없이도 프로젝트 구조와 테스트가 돌아가게 만든다.
```

필수 기능:

```text
- 폴더 구조 생성
- config 파일 생성
- 샘플 가격 데이터 생성
- 샘플 종목 universe 생성
- 샘플 백테스트 실행
- pytest 기본 테스트
```

완료 기준:

```text
python -m quant_lab.cli run-sample
pytest
```

둘 다 실행되어야 한다.

---

### MVP 1 — 가격 데이터 기반 백테스트 CLI

목표:

```text
가격 데이터만으로 월간 모멘텀+유동성+저변동성 전략을 백테스트한다.
```

필수 기능:

```text
- pykrx 가격 데이터 수집
- 거래대금 필터
- 6개월 모멘텀 계산
- 20/60일 변동성 계산
- 과열 필터
- 상위 20종목 동일비중
- 월 1회 리밸런싱
- 거래비용 반영
- 벤치마크 비교
- 결과 JSON/CSV 출력
- pytest 작성
```

완료 기준:

```text
python -m quant_lab.cli run-all --start 2018-01-01 --end 2026-04-27
```

위 명령어 실행 후 결과 파일이 생성되어야 한다.

---

### MVP 1.5 — 한국시장 리스크 필터 강화

목표:

```text
한국 개별주 특유의 변동성, 과열, 코스닥 쏠림, 업종 쏠림 위험을 반영한다.
```

필수 기능:

```text
- 최근 20/60일 변동성 상위 종목 제외
- 최근 20/60일 급등 종목 제외
- 최근 20/60일 급락 종목 제외
- 상한가 발생 종목 제외 또는 경고
- 코스닥 비중 제한
- 업종 비중 제한, 데이터 가능 시
- 시장 레짐 필터
- 백테스트 신뢰도 등급 표시
```

완료 기준:

```text
리포트에 Risk Warnings, Exclusion Reasons, Reliability Grade가 표시되어야 한다.
```

---

### MVP 2 — 재무팩터 추가

목표:

```text
DART 데이터를 붙여 가치+퀄리티 팩터를 추가한다.
```

필수 기능:

```text
- DART API 키 환경변수 처리
- 재무 데이터 수집 모듈
- PER/PBR/ROE/부채비율 계산 또는 수집
- 적자기업 제외
- 부채비율 과다기업 제외
- 가치+퀄리티+모멘텀 점수화
- 재무 데이터 발표일 한계 표시
```

완료 기준:

```text
MVP 1 전략과 MVP 2 전략의 결과를 비교할 수 있어야 한다.
```

---

### MVP 3 — 리포트와 대시보드

목표:

```text
백테스트 결과와 추천 종목, 리스크 경고를 React 화면으로 보여준다.
```

필수 기능:

```text
- 결과 JSON 읽기
- 누적수익률 차트
- 월별 수익률 표
- 추천 종목 테이블
- 제외 종목 테이블
- 벤치마크 비교
- 위험 경고 화면
- 신뢰도 등급 표시
```

완료 기준:

```text
로컬에서 프론트엔드 실행 시 백테스트 결과와 리스크 경고를 확인할 수 있어야 한다.
```

---

### MVP 4 — LS증권 읽기 전용 연동

목표:

```text
LS증권 API로 현재가와 잔고를 조회한다.
```

필수 기능:

```text
- .env 기반 키 관리
- 액세스 토큰 발급
- 현재가 조회
- 잔고 조회
- API 오류 로그
- 프론트엔드에는 민감정보 노출 금지
- 주문 기능 없음
```

완료 기준:

```text
주문 없이 현재 보유 종목과 추천 포트폴리오를 비교할 수 있어야 한다.
```

---

### MVP 5 — 모의투자 주문

목표:

```text
LS증권 모의투자 환경에서만 주문을 테스트한다.
```

필수 기능:

```text
- Paper broker
- LS mock broker
- 주문 전 리스크 검사
- 중복 주문 방지
- 주문 로그 저장
- 체결 확인
- 시장 레짐 위험 국면 주문 차단
```

완료 기준:

```text
실전 계좌가 아닌 모의투자 계좌에서만 주문이 실행되어야 한다.
```

---

### MVP 6 — 제한적 실전 주문

목표:

```text
충분한 가상운용과 모의투자 검증 후, 제한적으로만 실전 주문을 허용한다.
```

실전 주문 전제 조건:

```text
- 최소 6개월 이상 가상운용 기록
- 최소 3개월 이상 모의투자 주문 기록
- 주문 오류 0건 또는 오류 원인 수정 완료
- 전략의 최대낙폭을 사용자가 이해함
- ORDER_MODE=live 설정을 수동으로 변경
- ALLOW_LIVE_ORDER=true 설정을 수동으로 변경
- max_order_amount_krw가 명확히 설정됨
```

필수 제한:

```text
- 월 1회 주문만 허용
- 하루 최대 주문 횟수 제한
- 1회 주문금액 제한
- 코스닥 과다 편입 차단
- 시장 레짐 위험 국면 주문 차단
- 주문 전 최종 확인 로그 출력
```

---

## 26. Codex 작업 방식

Codex는 한 번에 모든 것을 만들려고 하지 말고 MVP 단위로 진행한다.

### 첫 번째 작업 지시

```text
이 AGENTS.md를 읽고 MVP 0과 MVP 1만 구현해줘.
실전 주문, LS API, React 대시보드는 만들지 마.
먼저 Python 백테스트 CLI, 설정 파일, 샘플 데이터, 테스트 코드, README를 만들어줘.
한국시장 리스크 필터는 MVP 1에서 가능한 부분만 구현하고, 나머지는 TODO로 명확히 남겨줘.
```

### 두 번째 작업 지시

```text
MVP 1 코드를 리뷰하고, 테스트를 통과하도록 수정해줘.
데이터가 없을 때도 샘플 데이터로 테스트할 수 있게 해줘.
수익률보다 MDD, 거래비용, 제외 종목 사유가 잘 출력되는지 확인해줘.
```

### 세 번째 작업 지시

```text
MVP 1.5로 넘어가서 한국시장 리스크 필터를 강화해줘.
최근 급등, 급락, 고변동성, 저유동성, 코스닥 비중 제한, 시장 레짐 필터를 추가해줘.
각 종목이 왜 제외되었는지 excluded_stocks.csv에 기록해줘.
```

### 네 번째 작업 지시

```text
백테스트 결과를 JSON/CSV/HTML 리포트로 저장하는 기능을 추가해줘.
report.html에는 백테스트 신뢰도 등급과 데이터 한계를 반드시 표시해줘.
```

### 다섯 번째 작업 지시

```text
이제 MVP 2로 넘어가서 DART 재무팩터를 붙일 수 있는 구조만 만들어줘.
실제 API 호출은 인터페이스와 mock부터 작성해줘.
재무 데이터 발표일을 완전히 처리하지 못하면 리포트에 경고를 표시해줘.
```

---

## 27. 코드 작성 규칙

```text
- 함수와 클래스는 작게 유지한다.
- 타입 힌트를 사용한다.
- 설정값은 코드에 하드코딩하지 않는다.
- 재사용 가능한 모듈 구조로 만든다.
- 테스트 가능한 순수 함수를 우선한다.
- 외부 API 호출부와 전략 계산부를 분리한다.
- 실패하면 조용히 넘어가지 말고 명확한 에러를 남긴다.
- 주문 관련 함수는 기본 disabled 상태를 지킨다.
- 리스크 필터는 선정 로직보다 먼저 실행한다.
- 리포트는 수익률보다 위험과 한계를 먼저 보여준다.
```

---

## 28. README에 반드시 포함할 내용

```text
- 이 앱은 투자 조언 또는 수익 보장 프로그램이 아님
- 초기 버전은 실전 주문 기능이 없음
- 한국 개별주 시장은 변동성이 크며 손실 가능성이 큼
- 데이터 소스와 한계
- 백테스트 한계
- 생존편향/미래정보 사용 위험
- pykrx 기반 백테스트는 참고용이라는 점
- 설치 방법
- 실행 방법
- 설정 파일 설명
- 테스트 실행 방법
- 다음 개발 단계
```

---

## 29. 최종 목표

최종적으로 만들고 싶은 앱은 아래와 같다.

```text
한국 주식 월간 방어형 멀티팩터 전략을 검증하고,
KODEX 200 대비 성과를 비교하고,
한국시장 특유의 위험 종목을 강하게 제외하고,
이번 달 추천 포트폴리오를 생성하고,
가상 운용 결과를 기록하고,
나중에 LS증권 API로 현재가/잔고만 조회하는 앱.
```

실전 주문은 최종 목표가 아니다.  
실전 주문은 검증이 충분히 끝난 뒤 붙일 수 있는 선택 기능이다.

---

## 30. 한 줄 요약

```text
K-Quant Lab은 자동매매 봇이 아니라, 한국 개별주 퀀트 전략을 한국시장 리스크까지 고려해 안전하게 검증하는 연구/백테스트/추천 앱이다.
```
