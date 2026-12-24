# Research Log: US Rate Tightening Spillover to Korean CPI & Macroeconomy (SOE VAR)

- **Application ID**: `us_rate_kr_cpi_20261224_soe`
- **Initial Date**: 2026-12-24
- **Sealing Date**: 2026-12-24T09:30:00Z
- **Workflow Mode**: Mode C (Open Research Design)
- **Final Disposition**: `save_as_application`
- **Target Folder**: `scripts/applications/us_rate_kr_cpi_20261224_soe/`

---

## Stage 1: Problem Formulation & Model Selection

- **Objective**: Analyze the transmission mechanism of US Federal Funds rate tightening shocks to Korean consumer prices (CPI), industrial production, exchange rate (KRW/USD), and domestic policy interest rate.
- **Model Selected**: Small Open Economy Vector Autoregression (SOE VAR).
- **Rationale**:
  - Korea is a prototype small open economy heavily exposed to global financial cycles and commodity prices.
  - A recursive structural VAR with an exogenous global block accounts for unilateral foreign-to-domestic spillover while prohibiting feedback from the small domestic economy to US monetary policy.
- **Alternatives Considered**:
  - Closed-economy VAR (rejected: ignores foreign shocks).
  - Bayesian VAR with Minnesota prior (considered, but standard OLS VAR(4) with 201 observations offers sufficient degrees of freedom and transparency).
- **Knowledge Source**: `parametric` + `knowledge_base`
- **Human Confirmation**: Confirmed.

---

## Stage 2: Specification Design

- **Sample Period**: 2010-01 ~ 2026-10 (Monthly).
- **Effective Transformed Sample**: 2010-02 ~ 2026-10 ($T = 201$ observations).
- **Endogenous Variables ($5 \times 1$)**:
  1. `US_FEDFUNDS` (1st difference, percentage points)
  2. `KRW_USD_EXR` (log difference $\times 100$, monthly % change)
  3. `KR_IP` (log difference $\times 100$, monthly % change)
  4. `KR_CPI` (log difference $\times 100$, monthly % change)
  5. `KR_POLICY_RATE` (1st difference, percentage points)
- **Exogenous Global Controls ($2 \times 1$)**:
  1. `OIL_WTI` (log difference $\times 100$, crude oil spot price)
  2. `VIX` (1st difference, financial market volatility index)
- **Lag Length**: $p = 4$ monthly lags.
- **Identification Scheme**: Cholesky recursive identification.
  - US rate shock placed first ($s_1$).
  - Baseline domestic block: Financial-first ordering (`KRW_USD_EXR` placed immediately after `US_FEDFUNDS`), reflecting instantaneous foreign exchange market clearing.
- **Robustness Specifications Designed**:
  - `rob_macro`: Macro-first ordering (`US_FEDFUNDS` $\to$ `KR_IP` $\to$ `KR_CPI` $\to$ `KRW_USD_EXR` $\to$ `KR_POLICY_RATE`).
  - `rob_no_exog`: Pure endogenous VAR omitting exogenous `OIL_WTI` and `VIX`.
- **Knowledge Source**: `knowledge_base` (open economy conventions)
- **Human Confirmation**: Confirmed (`02_spec.json` sealed with Gate 2 hash).

---

## Stage 3: Data Retrieval & Conditioning

- **Sources**:
  - `US_FEDFUNDS`: FRED-MD (`data/fred_md/dataset.csv`).
  - `KRW_USD_EXR`: Bank of Korea / Staging (`data/staging/krw_usd_exr.csv`).
  - `KR_IP`: Bank of Korea / Staging (`data/staging/kr_ip.csv`).
  - `KR_CPI`: Statistics Korea / Staging (`data/staging/kr_cpi_total.csv`).
  - `KR_POLICY_RATE`: Bank of Korea / Staging (`data/staging/kr_policy_rate.csv`).
  - `OIL_WTI`: FRED / Staging (`data/staging_exog/oil_wti.csv`).
  - `VIX`: FRED / Staging (`data/staging_exog/vix.csv`).
- **Data Conditioning**:
  - Standardized to Month-Start (`MS`) frequency.
  - Strict inner join across all series without statistical interpolation.
- **Transformed Data Output**: Stored in `outputs/transformed_sample.csv` for each sub-model.

---

## Stage 4: Estimation & Structural Shock Identification

- **Estimation Framework**: `statsmodels.tsa.api.VAR` with deterministic constant `c` and exogenous matrix.
- **Horizons**: 24 months IRF horizon.
- **Outputs Produced**:
  - `outputs/irf_fedfunds_shock.csv`
  - `outputs/summary.json`
- **Execution Script**: `replicate.py` in each subrun directory.

---

## Stage 5: Diagnostics & Sensibility Auditing

Each subrun was audited against econometric stability and economic sensibility rules:

1. **Stability & Stationarity Check**:
   - `baseline`: min polynomial root modulus = 1.1471 > 1.0 (max inverse root = 0.8718 < 1.0) $\to$ **PASS**.
   - `rob_macro`: min polynomial root modulus = 1.1471 > 1.0 $\to$ **PASS**.
   - `rob_no_exog`: min polynomial root modulus = 1.1972 > 1.0 $\to$ **PASS**.
2. **Residual Whiteness (Portmanteau Autocorrelation)**:
   - `baseline`: $p$-value = 0.1180 $\ge 0.05$ $\to$ **PASS**.
   - `rob_macro`: $p$-value = 0.1180 $\ge 0.05$ $\to$ **PASS**.
   - `rob_no_exog`: $p$-value = 0.3430 $\ge 0.05$ $\to$ **PASS**.
3. **Economic Sensibility Checks**:
   - **Exchange Rate Direction (`fx_sign_positive`)**:
     - `baseline`: Step 0 = +0.1835%, Cum 12m = +0.1685% $\to$ **PASS** (Currency depreciates as expected).
     - `rob_macro`: Step 0 = +0.1835%, Cum 12m = +0.1685% $\to$ **PASS**.
     - `rob_no_exog`: Step 0 = -0.0422%, Cum 12m = -0.0581% $\to$ **FAIL** (`fx_sign_anomaly`: KRW counter-intuitively appreciates).
   - **Price Puzzle Check (`cpi_contractionary`)**:
     - `baseline`: Cum 12m = +0.0822% $\to$ Flagged as `price_puzzle`.
     - `rob_macro`: Cum 12m = +0.0822% $\to$ Flagged as `price_puzzle`.
     - `rob_no_exog`: Cum 12m = +0.0583% $\to$ Flagged as `price_puzzle`.
4. **Gate 3 Human Review Verdict**:
   - `baseline`: `APPROVED_WITH_CAVEATS` (price puzzle caveat).
   - `rob_macro`: `APPROVED_WITH_CAVEATS` (price puzzle caveat).
   - `rob_no_exog`: `APPROVED_WITH_CAVEATS` (flagged for `fx_sign_anomaly` and `price_puzzle`).

---

## Stage 6: Policy Synthesis & Technical Selection

### Selection of `preferred_technical_model`
- **Chosen Model**: `us_rate_kr_cpi_20261224_soe_base` (`baseline`).
- **Justification**:
  1. Conforms to open-economy asset pricing theory where FX adjusts contemporaneously to external shocks.
  2. Resolves the negative exchange rate anomaly observed in `rob_no_exog`.
  3. Achieves the lowest AIC (-9.2680) and BIC (-7.3514) among all models.
  4. Demonstrates stable polynomial roots and white residuals.
  5. Transparently documents the price puzzle caveat as an exchange-rate pass-through phenomenon.

### Rejection & Warning of Alternative Models
- **`rob_macro` (Warned Alternative)**:
  - While mathematically equivalent to baseline for US rate shock IRFs due to recursive Cholesky structure, placing auction asset prices behind sticky macro aggregates lacks structural open-economy theoretical motivation.
- **`rob_no_exog` (Rejected Alternative)**:
  - Omitting global commodity prices and financial risk sentiment introduces severe omitted variable bias.
  - Generates an empirical sign anomaly (`fx_sign_anomaly`: -0.0422% on impact), falsely indicating KRW appreciation following US monetary tightening.

---

## Stage 7: Disposition & Archiving

- **Disposition Choice**: `save_as_application` under `scripts/applications/us_rate_kr_cpi_20261224_soe/`.
- **Tool Review Sub-Step**:
  - Inline helper functions (`to_ms`, `load_staging_ms`, `load_fred_ms`, `transform_series`) evaluated.
  - Disposition: **Keep ad-hoc**.
  - Rationale: Strict adherence to user mandate prohibiting modifications to `scripts/lib/`. The helpers contain staging-specific date parsing logic tailored to local CSV structures.
- **Sealing & Hash Chain**:
  - `04_final.json` created and sealed at the subrun and application levels.
  - Linked cryptographically to `03_diagnostics.json` (`depends_on_gate3_sha256`) and `research_policy_conclusion.json` (`conclusion_sha256`).
- **Integrity Status**: All cryptographic hashes verified. Zero modifications to `scripts/lib/`.
