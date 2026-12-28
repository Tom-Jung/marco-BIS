# MaRCo@BIS `verify-wp1395` 브랜치 진행 현황 및 검증 종합 보고서 (5-Page Report)

- **프로젝트 / 저장소**: MaRCo@BIS (`marco-bis`) — BIS Macroeconometric Research Companion
- **대상 브랜치 / 기준 커밋**: `verify-wp1395` (`HEAD = 7bb8b51`, `origin/verify-wp1395` 동기화 완료)
- **작성 기준일**: 2026-12-26
- **작성 원칙**: [GEMINI.md](../../GEMINI.md) 및 [CLAUDE.md](../../CLAUDE.md) 운영 규범 준수 (`scripts/lib/` 무수정, 이상치 투명 보고, 7단계 워크플로우 기반)

---

<!-- ==================== PAGE 1 / 5 ==================== -->
## Page 1 / 5. Executive Summary 및 운영 거버넌스 현황

### 1.1 핵심 요약 (Executive Summary)

`verify-wp1395` 브랜치는 MaRCo@BIS 계량거시 연구 프레임워크의 **기술적 무결성(pytest)**, **고전 논문 재현성(Mode A)**, 그리고 **한국 거시·물가 실증 연구의 7단계 Human-in-the-Loop(HITL) 워크플로우 적용성(Mode C)**을 종합 검증하기 위해 운영되었습니다. 기준일(2026-12-26) 현재 핵심 성과는 다음 4가지로 요약됩니다.

1. **프레임워크 회귀 검증 완료 (Step 1)**: 전체 테스트 스위트 **1,292건 통과(74건 스킵, 0건 실패)**를 확인하여 `scripts/lib/` 핵심 계량모듈과 규약(conventions)의 안정성을 입증했습니다.
2. **Mode A 고전 논문 파일럿 검증 (Step 2)**: **Kilian (2009)**(5/5 PASS)과 **Uhlig (2005)**(8/8 PASS)를 원논문 타깃 허용오차 내에서 완전 재현했습니다. **Romer & Romer (2004)**는 외부 충격 CSV 미확보로 Gate 1에서 정상 차단(`HOLD_PENDING_RR_SHOCK_CSV`)되어 데이터 게이트의 안전장치가 실증되었습니다.
3. **대표 Mode C 실증 연구 Stage 1–7 완전 봉인**: **미국 금리 인상의 한국 CPI·거시경제 파급효과(SOE VAR)** 분석이 탐색(`outputs/hitl_runs/`)을 거쳐 정식 애플리케이션(`scripts/applications/us_rate_kr_cpi_20261224_soe/`)으로 승격·봉인되었습니다. 외생 글로벌 통제(`OIL_WTI`, `VIX`) 도입으로 환율 부호 이상(`fx_sign_anomaly`)을 해소했으며, 전 과정이 SHA-256 해시 체인으로 검증 가능합니다.
4. **연계 한국 물가 실증 파이프라인 구축**: **WTI 국제유가→한국 CPI VAR**은 Gate 1–4 봉인을 완료했고, **ECOS CPI 39개 품목 베이지안 DFM**은 Gate 2 승인 및 추정·Gate 3 사전 진단까지 완료되어 최종 진단 승인(Gate 3→4)을 대기 중입니다.

### 1.2 MaRCo@BIS 운영 거버넌스 체계

커밋 `7bb8b51`을 통해 저장소 루트에 [GEMINI.md](../../GEMINI.md)를 배치하여 에이전트 진입 시 [CLAUDE.md](../../CLAUDE.md)의 핵심 규범이 강제되도록 일원화했습니다.

- **세션·모드 선분류**: 작업 성격에 따라 **Developer / User 세션**을 구분하고, User 세션은 **Mode A(사전 등록 논문 재현) / Mode B(신규 논문) / Mode C(개방형 연구)**로 분기합니다.
- **7단계 HITL 워크플로우**: ① 문제 정의·모형 선정 → ② 사양 설계 → ③ 데이터 수집·정제 → ④ 추정·식별 → ⑤ 진단·경제적 타당성 감사 → ⑥ 정책 종합·모형 선택 → ⑦ Disposition & 아카이빙. 모든 핵심 분기에서 대안을 제시하고 인간 검토자의 승인(`APPROVED` / `APPROVED_WITH_CAVEATS`)을 기록합니다.
- **비타협 원칙**: 이상치(price puzzle, 환율 부호 역전, 계절성 혼입 등)의 묵인 금지, User 세션 중 `scripts/lib/` 수정 금지, Gate 1→2→3→4 간 SHA-256 해시 연계를 통한 감사 추적성 확보.

### 1.3 전체 워크스트림 진행 현황 대시보드

| 워크스트림 | 유형/모드 | 진행 단계 | 상태 | 핵심 정량 결과 | 주요 산출물 경로 |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **1. 프레임워크 테스트** | Dev / Step 1 | 완료 | **PASS** | 1,292 passed, 0 failed | `outputs/verify_wp1395/step1_pytest.log` |
| **2. Kilian (2009) 재현** | Mode A / Step 2 | Gate 1–4 | **완료** | 5/5 PASS (`max\|λ\|=0.9886`) | `outputs/hitl_runs/kilian_hitl_20261222_0131/` |
| **3. Uhlig (2005) 재현** | Mode A / Step 2 | Gate 1–4 | **완료** | 8/8 PASS (1,000 rotations) | `outputs/hitl_runs/uhlig_2005_hitl_20261222_0154/` |
| **4. Romer & Romer (2004)** | Mode A / Step 2 | Gate 1 차단 | **보류** | `romer_romer_shocks.csv` 누락 | `outputs/hitl_runs/romer_romer_2004_hitl_20261222_0154/` |
| **5. 미 금리→한 CPI SOE VAR** | Mode C | Stage 1–7 | **봉인 완료** | FX `+0.1835%`, CPI 12m `+0.0822%` | `scripts/applications/us_rate_kr_cpi_20261224_soe/` |
| **6. WTI 유가→한 CPI VAR** | Mode C | Gate 1–4 | **봉인(미승격)** | CPI 12m `+0.2059%`(BASE) | `outputs/hitl_runs/oil_wti_kr_cpi_20261222/` |
| **7. ECOS CPI 베이지안 DFM** | Mode C | Gate 2 완료 | **Gate 3 대기** | `max\|λ\|=0.3041`, Geweke PASS | `outputs/ecos_cpi_dfm/`, `outputs/session_20261221.md` |

---

<div style="page-break-after: always;"></div>

<!-- ==================== PAGE 2 / 5 ==================== -->
## Page 2 / 5. 프레임워크 검증 및 Mode A 논문 재현 결과 (Step 1 & Step 2)

### 2.1 Git 커밋 타임라인 (`e4b36e0` → `7bb8b51`)

현재 브랜치 `verify-wp1395`는 `main`(`1283f5d`) 이후 4개의 검증·실증 커밋이 누적되어 있습니다.

| 순서 | 커밋 해시 | 일자 (UTC) | 주요 변경 내역 |
| :---: | :---: | :---: | :--- |
| 1 | `e4b36e0`, `8a51b9a` | 2026-11-12 | MaRCo@BIS 초기 저장소 구축 (`scripts/lib/`, `skills/`, 30개 재현 예제, 1,000+ 테스트) |
| 2 | `1283f5d` (`main`) | 2026-12-21 | ECOS CPI 전처리(`cpi_test.py`), DFM 실행(`run_cpi_dfm.py`), 39개 품목 패널·초기 출력 추가 |
| 3 | `f5ee54d` | 2026-12-22 | KR CPI HITL 스크립트 아카이브, `data/fred_md/transform_codes.csv` 보완, 외생 `oil_wti.csv`·`vix.csv` 추가 |
| 4 | `cb44a85` | 2026-12-22 | `us_rate_kr_cpi_20261222_0211` VAR/SOE 실행·강건성·봉인 스크립트 6종 아카이브 |
| 5 | `7f8ce19` | 2026-12-22 | `oil_wti_kr_cpi_20261222` Gate 1–4 봉인 및 `run_gate3_diagnostics.py` 아카이브 |
| 6 | `7bb8b51` (`HEAD`) | 2026-12-24 | `GEMINI.md` 신설 및 `scripts/applications/us_rate_kr_cpi_20261224_soe/` 22개 파일(2,281줄) 완결 봉인 |

### 2.2 Step 1 — 전체 테스트 스위트 검증 (`pytest`)

- **실행 로그**: `outputs/step1_pytest.log` (92.49s) 및 `outputs/verify_wp1395/step1_pytest.log` (87.45s) — 두 차례 모두 동일 결과 재현.
- **검증 결과**: **1,292 passed, 74 skipped, 0 failed** (1,562 warnings).
- **스킵 사유**: 로컬 CSV 미배포(FRED-QD/외부 원천 의존 테스트 등) 및 slow/optional 마커 항목.
- **주요 경고 분석 (비치명적, 향후 개발 세션에서 정리 가능)**:
  - `scripts/lib/state_space.py:341`: `FutureWarning` (`random_state` 대신 `rng` 사용 권고 — `test_mfvar.py` 등에서 1,500건 이상 집중 발생).
  - `statsmodels/stats/diagnostic.py:997`: `acorr_lm` 반환 타입 변경 예고 `FutureWarning` (16건).
  - `pandas/core/resample.py:2359`: NumPy timedelta generic unit `DeprecationWarning` (4건).
  - *판정*: 수리적 규약(`test_conventions.py`), 식별(`test_identification.py`), 문서 일관성(`test_doc_consistency.py`) 등 핵심 회귀 가드가 100% 통과하여 연구 실행 기반으로서 무결성이 확보되었습니다.

### 2.3 Step 2 — Mode A 논문 재현 파일럿 및 HITL 검증

초기 일괄 파일럿(`outputs/verify_wp1395/step2_pilot.log`)에서는 `kilian_2009`만 성공하고 `uhlig_2005`·`romer_romer_2004`가 `data/fred_md/dataset.csv` 미존재로 `FileNotFoundError`가 발생했습니다. 이후 FRED-MD 데이터셋(`data/fred_md/dataset.csv`, 705KB)을 확보하여 3개 논문에 대해 HITL 게이트 기반 재검증을 수행했습니다.

| 대상 논문 (Mode A) | 모형·표본 | 타깃 검증 결과 | 주요 진단 지표 | 최종 판정 (Gate 4) |
| :--- | :--- | :---: | :--- | :---: |
| **Kilian (2009)**<br>`kilian_2009_oil_svar` | 3변수 VAR(24), Cholesky<br>1973-02 ~ 2007-12 ($T=419$, $T_{\text{eff}}=395$) | **5/5 PASS** | • Oil-specific → real oil price:<br>  impact `+5.9401%` (원논문 `5.94%`, 오차 `+0.0001`)<br>  peak `+8.5467%` at $h=2$ (원논문 `8.55%`, 오차 `-0.0033`)<br>• `max\|eigenvalue\| = 0.9886` | `ACCEPT_AS_REPLICATED`<br>(승인 완료) |
| **Uhlig (2005)**<br>`uhlig_2005_sign_restrictions` | 6변수 VAR(12), Sign Restrictions ($h=0..5$)<br>1965-01 ~ 2003-12 ($T=468$, $T_{\text{eff}}=456$) | **8/8 PASS** | • 수용 회전수: `1,000 / 28,118` (수용률 `3.56%`)<br>• `max\|eigenvalue\| = 0.9999`<br>• 통화긴축 → `indpro` 중앙값 최대 반응 `+0.1576` ($h=3$)<br>• 90% 신뢰대역이 24개월 전부 0 포함 (원논문 핵심 결론 일치) | `ACCEPT_AS_REPLICATED`<br>(승인 완료) |
| **Romer & Romer (2004)**<br>`romer_romer_2004_narrative_mp` | 4변수 Proxy-SVAR<br>(FRED-MD + RR 내러티브 충격) | **Gate 1 차단** | • FRED-MD 확보 완료<br>• 필수 외부 충격 파일 `data/staging/romer_romer_shocks.csv`<br>  (컬럼 `date`, `rr_shock`) 미확보 | `HOLD_PENDING_RR_SHOCK_CSV`<br>(정상 차단 승인) |

> **Step 2 검증 시사점**: FRED-MD가 확보된 Kilian(2009)·Uhlig(2005)은 소수점 셋째 자리 수준까지 원논문 타깃을 정밀 재현했습니다. 동시에 Romer & Romer(2004)에서 필수 외부 충격 데이터 부재 시 임의 대체나 추정 강행 없이 Gate 1에서 멈추고 사유를 봉인(`APPROVED_AS_BLOCKED`)함으로써 MaRCo@BIS의 데이터 거버넌스 작동이 확인되었습니다. *(참고: 초기 탐색 중 생성된 `kilian_hitl_20261222_0134`, `uhlig_external_llm_20261222_0125/0126`은 `01_data.json` 단계의 중단 기록으로 향후 정리 대상입니다.)*

---

<div style="page-break-after: always;"></div>

<!-- ==================== PAGE 3 / 5 ==================== -->
## Page 3 / 5. 핵심 실증 분석 I — 미국 금리 인상의 한국 CPI 파급효과 (SOE VAR)

### 3.1 연구 배경 및 모형 진화 경과

본 연구는 **미국 연방기금금리(US Fed Funds Rate) 긴축 충격이 소규모 개방경제(SOE)인 한국의 환율, 실물생산, 소비자물가(CPI), 기준금리에 미치는 파급경로**를 분석한 Mode C 대표 프로젝트입니다.

- **1차 탐색 (`outputs/hitl_runs/us_rate_kr_cpi_20261222_0211*`, 2026-12-22)**: 초기 `BASE(6, level)` 및 `ROB(4, diff)` 모형은 기술적 안정성(`min root 1.0200 → 1.1972`)과 잔차 백색잡음(`p=0.1680 → 0.3430`)을 개선했으나, 미 금리 인상 시 원화가 오히려 강세를 보이는 **`fx_sign_anomaly`**(충격 시점 `-0.0422%`, 12개월 누적 `-0.0581%`)가 지속되었습니다. 이를 해결하기 위해 글로벌 외생통제(`OIL_WTI`, `VIX`)와 금융선행 순서(`SOE_FX1st`)를 도입한 `ROB2`를 고안하여 환율 부호 이상을 해소했습니다.
- **정식 애플리케이션 승격 (`scripts/applications/us_rate_kr_cpi_20261224_soe/`, 2026-12-24)**: 1차 탐색 결과를 바탕으로 MaRCo@BIS 표준 7단계 워크플로우에 따라 3개 비교 사양(`baseline`, `rob_macro`, `rob_no_exog`)을 재구성하고, 재현 스크립트(`replicate.py`), 연구 로그(`research_log.md`), SHA-256 해시 체인 봉인(`04_final.json`)까지 완결했습니다.

### 3.2 데이터 및 식별 사양

- **표본 기간**: 원시 `2010-01 ~ 2026-10` → 차분 변환 후 유효 표본 **`2010-02 ~ 2026-10` ($T = 201$개월)**, 보간 없는 엄격한 내부 결합(`inner_join_no_interpolation`).
- **내생 변수 (5개, VAR(4), Cholesky 재귀 식별)**:
  1. `US_FEDFUNDS` (FRED-MD, 1차 차분, %p)
  2. `KRW_USD_EXR` (BOK/Staging, 로그차분×100, %)
  3. `KR_IP` (BOK/Staging, 로그차분×100, %)
  4. `KR_CPI` (통계청/Staging, 로그차분×100, %)
  5. `KR_POLICY_RATE` (BOK/Staging, 1차 차분, %p)
- **외생 글로벌 통제 (2개)**: `OIL_WTI` (로그차분×100), `VIX` (1차 차분).

### 3.3 모형별 진단 및 충격반응함수(IRF) 비교

| 지표 / 항목 | **Baseline (`baseline`)**<br>*(채택: Preferred)* | **Robustness 1 (`rob_macro`)**<br>*(경고 대안)* | **Robustness 2 (`rob_no_exog`)**<br>*(기각 대안)* |
| :--- | :---: | :---: | :---: |
| **변수 순서 (Cholesky)** | `US_FF → EXR → IP → CPI → BOK` | `US_FF → IP → CPI → EXR → BOK` | `US_FF → EXR → IP → CPI → BOK` |
| **외생 통제변수** | `OIL_WTI`, `VIX` | `OIL_WTI`, `VIX` | *없음* |
| **시차 ($p$) / 표본 ($T$)** | 4 / 201 | 4 / 201 | 4 / 201 |
| **AIC / BIC** | **-9.2680 / -7.3514** | **-9.2680 / -7.3514** | -8.9079 / -7.1580 |
| **최소 다항식 근 절댓값** | `1.1471` (> 1.0, 안정) | `1.1471` (> 1.0, 안정) | `1.1972` (> 1.0, 안정) |
| **최대 역근(동반행렬 고유값)** | `0.8718` (< 1.0) | `0.8718` (< 1.0) | `0.8353` (< 1.0) |
| **잔차 백색잡음 ($p$-value)** | `0.1180` ($\ge 0.05$, 통과) | `0.1180` ($\ge 0.05$, 통과) | `0.3430` ($\ge 0.05$, 통과) |
| **FX IRF (Step 0 / Step 1)** | **`+0.1835%`** / `-0.1046%` | `+0.1835%` / `-0.1046%` | **`-0.0422%`** / `-0.1030%` |
| **FX 누적 IRF (12m / 24m)** | **`+0.1685%` / `+0.2198%`** | `+0.1685%` / `+0.2198%` | **`-0.0581%` / `-0.0414%`** |
| **CPI 누적 IRF (12m / 24m)** | `+0.0822%` / `+0.0884%` | `+0.0822%` / `+0.0884%` | `+0.0583%` / `+0.0545%` |
| **경고 코드 (Warning)** | `["price_puzzle"]` | `["price_puzzle"]` | `["fx_sign_anomaly", "price_puzzle"]` |
| **최종 판정 (Disposition)** | `APPROVED_WITH_CAVEATS` | `APPROVED_WITH_CAVEATS` | `APPROVED_WITH_CAVEATS` (기각) |

### 3.4 경제적 해석, 정책 시사점 및 Stage 7 무결성 봉인

1. **환율 경로의 즉각적 작동 및 글로벌 통제의 필수성**: `baseline`에서 미 금리 긴축 충격은 즉각적이고 지속적인 원/달러 환율 상승(원화 약세: 충격 시점 `+0.1835%`, 12개월 누적 `+0.1685%`, 24개월 누적 `+0.2198%`)을 유발합니다. 반면 `OIL_WTI`와 `VIX`를 제외한 `rob_no_exog`에서는 누락변수 편의(omitted variable bias)로 환율 반응이 음(`-0.0422%`)으로 역전되고 AIC도 악화(`-8.9079`)되어, 한국 거시 VAR에서 글로벌 유가·금융리스크 통제가 필수적임을 실증했습니다.
2. **금융선행 식별의 이론적 정합성**: Cholesky 구조상 1번 변수(`US_FEDFUNDS`) 충격에 대한 IRF는 `baseline`과 `rob_macro`가 수리적으로 동일하지만, 자산시장 가격(환율)이 실물·물가보다 먼저 반응한다는 SOE 이론(Cushman & Zha 1997; Kim & Roubini 2000)에 부합하는 `baseline`을 대표 모형으로 선정했습니다.
3. **`price_puzzle` 투명 보고**: 3개 모형 모두에서 미 금리 인상 후 한국 CPI가 소폭 상승(`+0.0822%`, 12m 누적)하는 현상이 관찰되었습니다. 이는 원화 약세에 따른 수입 중간재·에너지 비용 전가(exchange rate pass-through)와 국내 기준금리의 시차 대응 가능성을 반영하며, 이를 은폐하지 않고 `APPROVED_WITH_CAVEATS`로 공식 문서화했습니다.
4. **Stage 7 아카이빙 및 해시 체인**: `baseline`→`rob_macro`→`rob_no_exog`의 `02_spec`→`03_diagnostics`→`04_final` 및 최상위 `04_final.json`(해시 `4a95fc22...`)과 `research_policy_conclusion.json`(`4ec4194d...`)이 SHA-256으로 상호 봉인되었고, 보조 함수는 `scripts/lib/` 무수정 원칙에 따라 ad-hoc 유지로 종결했습니다.

---

<div style="page-break-after: always;"></div>

<!-- ==================== PAGE 4 / 5 ==================== -->
## Page 4 / 5. 핵심 실증 분석 II & III — WTI 유가 VAR 및 ECOS CPI 베이지안 DFM

### 4.1 실증 분석 II: WTI 국제유가·환율의 한국 CPI 파급효과 (`oil_wti_kr_cpi_20261222`)

국제유가(WTI) 충격과 원/달러 환율이 한국 소비자물가에 미치는 영향을 3변수 월별 VAR로 분석하여 `outputs/hitl_runs/oil_wti_kr_cpi_20261222/`에 Gate 1–4를 봉인(`04_final.json`: `APPROVED`)했습니다.

- **데이터 감사 (Gate 1 PASS)**: `OIL_WTI`(FRED `DCOILWTICO`, 202개월), `KR_CPI`(ECOS, 203개월), `KRW_USD_EXR`(ECOS, 203개월) 모두 결측·중복·오류 0건. 공통 표본은 **`2010-01 ~ 2026-10` (202개월)**.
- **사양별 진단 및 직교화 IRF (1-s.d. 유가 충격 기준)**:

| 사양 | 시차 / 유효 표본 | 변수 구성 (실제 추정 기준) | AIC / BIC | 최대 역근 (<1.0) | 백색잡음 $p$ | 유가 → CPI IRF<br>(h=0 / h=1 / 12m 누적 / 24m 누적) | 유가 → FX IRF<br>(h=0 / 12m 누적) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **BASE** | VAR(6) / 195 | `[OIL(level), CPI, EXR]` | `2.2693 / 3.2260` | `0.9359` (안정) | `0.0760` | `+0.0492` / `+0.1167` / **`+0.2059%`** / `+0.2126%` | `-0.2068%` / `-0.1376%` |
| **ROB** | VAR(4) / 197 | `[OIL(diff), CPI, EXR]` | `2.1904 / 2.8404` | `0.7742` (안정) | `0.1356` | `+0.0446` / `+0.1134` / **`+0.1809%`** / `+0.1807%` | `-0.1888%` / `-0.1795%` |
| **ROB2** | VAR(4) / 197 | 내생 `[EXR, CPI]` + 외생 `OIL(diff)` | `-1.3334 / -1.0001` | `0.7742` (안정) | `0.0575` | *(2×2 내생 IRF — OIL은 외생 처리)* | *(2×2 내생 IRF)* |

- **핵심 결과**: 유가 상승 충격은 **충격 당월(`+0.045~0.049%`)과 익월(`+0.113~0.117%`)에 가장 강하게 한국 CPI로 전가**되며, 12개월 누적 반응은 `+0.181~0.206%`로 안정적으로 수렴합니다. 시차를 4로 줄이고 유가를 1차 차분한 `ROB`가 안정성(`0.7742`)과 백색잡음(`p=0.1356`) 면에서 `BASE`보다 우수합니다.
- **감사 특이사항 (명세-코드 불일치 발견)**: `02_spec.json`에서는 `ROB2`를 `[OIL_WTI, KRW_USD_EXR, KR_CPI]` 3변수 VAR + 외생 `VIX`로 정의했으나, 실제 실행 스크립트(`scripts/hitl_archive/oil_wti_kr_cpi_20261222/run_gate3_diagnostics.py`)는 `VIX`를 로드하지 않고 `OIL_WTI`를 외생변수로 분리해 2변수 VAR(`25×2×2`)로 추정했습니다. 본 분석을 `scripts/applications/`로 정식 승격하기 전 **사양서와 코드의 정합화 재실행**이 필요합니다.

### 4.2 실증 분석 III: ECOS CPI 39개 품목 공통 물가요인 — 베이지안 DFM (`outputs/ecos_cpi_dfm/`)

한국 ECOS CPI 39개 세부 품목 원계열(`data/ecos_cpi/dataset.csv`, 2000-01 이후 결측 0, 전월비 로그차분 %)로부터 기저 공통 물가요인을 추출하기 위해 `scripts/lib/dfm.py`(Bańbura & Modugno 2014 기반 Gibbs 샘플러)를 적용했습니다(`outputs/session_20261221.md`).

- **Gate 1–2 이력**: 초기 `02_spec.json`(`lags: 4`, `smoke_draws: 100`)과 `run_cpi_dfm.py`(Factor VAR(1) 고정, `n_iter=500`) 간 불일치 및 `assert_gates()` 호출 누락을 사전 점검으로 적발했습니다. 이후 `fit_dfm_bayesian`의 `thin` 네이티브 지원을 확인하고 **Option A ($r=2, p=1$, `standardize=True`, `n_iter=2000`, `burn_in=1000`, `thin=2`, 유효 500 draws)**를 Gate 2 승인 후 정식 추정했습니다.
- **Gate 3 사전 진단 결과 (현재 승인 대기 중)**:

| 진단 항목 | 산출 결과 | 판정 기준 | 평가 |
| :--- | :--- | :---: | :---: |
| **안정성 (Stability)** | Factor AR(1) 고유값 `[-0.1947, 0.3041]`, **최대 절댓값 `0.3041`** | $\|\lambda\| < 1.0$ | **PASS** (정상성 확보) |
| **MCMC 수렴성 (Geweke)** | 유효 표본 500 draws — **Factor 1 `z=0.360`**, **Factor 2 `z=1.806`** | $\|z\| < 1.96$ | **PASS** (수렴 양호) |
| **Factor 2 경제성 (기저 물가)** | 기타교육(`-9.13`), 고등교육(`-7.81`), 음식서비스(`-3.96`), 기타서비스(`-3.34`), 외래환자서비스(`-1.11`), 주택임차료(`-0.99`) | 동일 부호 일관성 | **PASS** (기저 서비스·임금 압력 식별) |
| **Factor 1 계절성 혼입 점검** | 숙박서비스(`+10.09`), 단체여행(`+7.03`), 운송서비스(`+4.75`), 전기·가스·연료(`-5.62`) | 잔여 계절성 여부 | **주의 (계절성 혼입 확인)** |

- **현재 상태 및 미결 쟁점**:
  1. 원계열 전월비(NSA MoM %) 사용으로 인해 Factor 1에 여름 휴가철(숙박·여행·운송) 및 동절기 연료비 계절 요동이 집중 흡수되고, 반대로 Factor 2에 기저 서비스 인플레이션이 분리되는 실증적 패턴이 나타났습니다.
  2. `session_20261221.md`는 Gate 3 의사결정 선택지(**① 현안 승인 후 Factor 1을 '단기 계절·에너지 요동'으로 명기**, **② X-13/STL 계절조정 후 재추정**, **③ Factor 2 부호 반전 후 승인**)를 제시한 시점에서 종료되었습니다.
  3. **버전 동기화 주의**: 현재 브랜치에 커밋된 `run_cpi_dfm.py`와 `outputs/ecos_cpi_dfm/loadings.csv`(`1283f5d`)는 초기 스모크 사양(`n_iter=500, burn_in=100, thin=1`, `assert_gates()` 미포함) 기준이며, `session_20261221.md`에서 수행된 Option A(`n_iter=2000`) 수정본과 `outputs/gates/` 파일은 현재 워킹 트리에 반영·커밋되지 않은 상태입니다.

---

<div style="page-break-after: always;"></div>

<!-- ==================== PAGE 5 / 5 ==================== -->
## Page 5 / 5. 종합 감사 소견, 잔여 과제 및 다음 단계 실행 로드맵

### 5.1 거버넌스 및 품질 종합 감사 체크리스트

| 감사 영역 | 현황 | 상세 소견 |
| :--- | :---: | :--- |
| **`scripts/lib/` 무수정 원칙** | **준수** | `verify-wp1395` 전 커밋에서 `scripts/lib/` 변경 0건, 1,292개 회귀 테스트 무결성 유지 |
| **Mode A 재현 및 데이터 차단** | **양호** | Kilian(5/5)·Uhlig(8/8) 완전 재현, Romer-Romer는 미확보 데이터에 대해 Gate 1에서 안전 차단 |
| **이상치 투명성 및 해시 봉인** | **우수** | `us_rate_kr_cpi_20261224_soe`에서 `fx_sign_anomaly` 해소·`price_puzzle` 경고 문서화 및 SHA-256 봉인 완료 |
| **명세–코드 정합성 (`oil_wti`)** | **보완 필요** | `oil_wti_kr_cpi_20261222`의 `ROB2` 명세(`VIX` 외생)와 스크립트(`OIL_WTI` 외생, 2변수 VAR) 불일치 해소 필요 |
| **미완료 Run 마감 (`ecos_cpi_dfm`)** | **보완 필요** | Gate 3 계절성 처리 및 Gate 4 미완료; 커밋된 `run_cpi_dfm.py`(`n_iter=500`)·`loadings.csv`와 `session_20261221.md`(Option A, `n_iter=2000`) 간 버전 동기화 및 `scripts/applications/` 이관 필요 |
| **워킹 디렉터리 위생 (`outputs/`)** | **정리 권고** | 초기 중단된 HITL 폴더(`kilian_hitl_20261222_0134`, `uhlig_external_llm_20261222_0125/0126`) 정리 필요 |

### 5.2 우선순위별 다음 단계 실행 로드맵

| 우선순위 | 단계 / 과제명 | 세션·모드 | 구체적 실행 내용 | 완료 기준 (Definition of Done) |
| :---: | :--- | :---: | :--- | :--- |
| **P0-1** | **SOE 애플리케이션 재현성 최종 스모크 검증** | Dev / 검증 | `python3 scripts/applications/us_rate_kr_cpi_20261224_soe/replicate.py` 실행 및 SHA-256 해시 체인 일치 검증 | 3개 서브모형 오류 없이 재현, 해시 불일치 0건 |
| **P0-2** | **Romer & Romer (2004) 최종 처리** | User / Mode A | `data/staging/romer_romer_shocks.csv` 확보 후 재현 완결, 또는 외부 데이터 수급 제약 사유를 `verify-wp1395` 최종 검증표에 공식 종결 기록 | Mode A 3종 검증 상태 100% 종결 |
| **P0-3** | **임시 산출물 정리 및 `main` 통합 준비** | Dev | `outputs/hitl_runs/` 내 중단 잔여 폴더 정리, `verify-wp1395` → `main` PR용 변경 요약 작성 | 브랜치 리뷰·머지 준비 완료 |
| **P1-1** | **ECOS CPI 베이지안 DFM Gate 3→Stage 7 완결** | User / Mode C | Factor 1 계절성 처리 방안 확정(현안 승인 / STL·X-13 계절조정 재추정 / Factor 2 부호 반전) 및 `scripts/applications/ecos_cpi_dfm_*/` 이관 | Gate 3–4 승인 및 `research_log.md`·`04_final.json` 봉인 |
| **P1-2** | **WTI 유가→한국 CPI VAR 정합화 및 승격** | User / Mode C | `ROB2` 명세–코드 불일치(`VIX` 외생 vs `OIL_WTI` 외생) 수정 재추정 후 `scripts/applications/oil_wti_kr_cpi_*/` 정식 패키징 | Gate 1–4 재봉인 및 재현 스크립트 검증 |
| **P2** | **한국 CPI 파급효과 방법론 고도화 (후속 연구)** | User / Mode C | `us_rate_kr_cpi_20261224_soe`의 잔여 한계(`price_puzzle`, 신뢰구간·재귀식별 한계) 보완을 위해 기존 `scripts/lib/` 기반 **Sign-Restricted SVAR 또는 BVAR** 확장 분석 수행 | 부호제약/베이지안 신뢰구간이 포함된 비교 보고서 산출 |

### 5.3 즉시 착수 가능한 다음 실행 선택지

현재 시점에서 바로 착수할 수 있는 3가지 실행 트랙입니다.

1. **트랙 A (권장 — `verify-wp1395` 검증 마무리)**: P0-1(`us_rate_kr_cpi_20261224_soe/replicate.py` 재현 검증) + P0-2(Romer-Romer 처리 결정) + P0-3(임시 폴더 정리)을 수행하여 브랜치 검증을 깔끔하게 마감.
2. **트랙 B (미완료 실증 마감 — ECOS CPI DFM)**: Gate 3 계절성 처리 선택지를 확정하고 DFM 분석을 Stage 7(`save_as_application`)까지 완결.
3. **트랙 C (실증 심화 — Sign-Restricted SVAR / 유가 VAR 승격)**: `oil_wti_kr_cpi_20261222`의 `ROB2` 불일치를 정비해 애플리케이션화하거나, 미국 금리→한국 CPI 분석에 부호제약 SVAR/BVAR을 적용.
