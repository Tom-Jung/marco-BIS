# US Monetary Policy Tightening Spillovers to Korean CPI and Macroeconomy (SOE VAR)

**Application ID**: `us_rate_kr_cpi_20261224_soe`  
**Status**: `RESEARCH_COMPLETE_WITH_ROBUSTNESS`  
**Gate**: `04_final` Sealed  
**Preferred Technical Model**: `us_rate_kr_cpi_20261224_soe_base` (Baseline SOE Financial-First + Exogenous Controls)  
**Sample Period**: 2010-01 ~ 2026-10 (Effective estimation sample: 2010-02 ~ 2026-10, $T=201$)

---

## 1. Executive Summary

This empirical study investigates the international transmission of US monetary policy tightening to the Korean macroeconomy and consumer price inflation using a Small Open Economy (SOE) Vector Autoregression (VAR) framework. 

To ensure econometric and economic robustness, three specifications were estimated and evaluated:
1. **Baseline (`baseline`)**: SOE financial-first recursive ordering with exogenous global risk (`VIX`) and commodity price (`OIL_WTI`) controls.
2. **Robustness 1 (`rob_macro`)**: Macro-first recursive ordering with exogenous global controls.
3. **Robustness 2 (`rob_no_exog`)**: Pure endogenous VAR omitting exogenous global controls.

### Key Empirical Findings
- **Exchange Rate Channel**: A 100 bps tightening shock in the US Federal Funds rate induces an immediate and persistent depreciation of the Korean Won against the US Dollar (+0.1835% on impact, +0.1685% over 12 months in the baseline model).
- **Inflation Transmission & Price Puzzle**: Korean headline CPI displays a mild positive cumulative response (+0.0822% at 12 months). In a small open economy with heavy import dependency on energy and raw materials, this reflects exchange rate pass-through and foreign supply cost-push channels, rather than domestic monetary expansion.
- **Indispensability of Exogenous Controls**: Controlling for global oil prices (`OIL_WTI`) and risk sentiment (`VIX`) is statistically and theoretically essential. Omitting these controls causes severe omitted variable bias, flipping the exchange rate response to negative (-0.0422% on impact; `fx_sign_anomaly`).

---

## 2. Model Comparison Table

| Metric / Attribute | Baseline (`baseline`) | Robustness 1 (`rob_macro`) | Robustness 2 (`rob_no_exog`) | Evaluation / Remarks |
| :--- | :---: | :---: | :---: | :--- |
| **Model Role** | **Preferred Technical Model** | **Warned Alternative** | **Rejected Alternative** | Selected via Stage 5 & 6 evaluation |
| **Ordering** | `US_FF` $\to$ `EXR` $\to$ `IP` $\to$ `CPI` $\to$ `BOK_RATE` | `US_FF` $\to$ `IP` $\to$ `CPI` $\to$ `EXR` $\to$ `BOK_RATE` | `US_FF` $\to$ `EXR` $\to$ `IP` $\to$ `CPI` $\to$ `BOK_RATE` | Baseline orders fast-moving FX first |
| **Exogenous Controls** | `OIL_WTI`, `VIX` | `OIL_WTI`, `VIX` | *None* | Global controls prevent confounding |
| **Lags ($p$)** | 4 | 4 | 4 | Selected by BIC / lag diagnostics |
| **Observations ($T$)** | 201 | 201 | 201 | 2010-02 ~ 2026-10 |
| **AIC** | **-9.2680** | **-9.2680** | -8.9079 | Baseline & Rob 1 show superior fit |
| **BIC** | **-7.3514** | **-7.3514** | -7.1580 | Exogenous controls strongly preferred |
| **Min Root Modulus** | 1.1471 (> 1.0) | 1.1471 (> 1.0) | 1.1972 (> 1.0) | All models stationary & stable |
| **Whiteness $p$-value** | 0.1180 ($\ge$ 0.05) | 0.1180 ($\ge$ 0.05) | 0.3430 ($\ge$ 0.05) | Residual autocorrelation rejected |
| **FX IRF Impact (Step 0)** | **+0.1835%** | **+0.1835%** | **-0.0422%** | Rob 2 has `fx_sign_anomaly` |
| **FX Cum. 12m IRF** | **+0.1685%** | **+0.1685%** | **-0.0581%** | Baseline matches economic theory |
| **CPI Cum. 12m IRF** | +0.0822% | +0.0822% | +0.0583% | All models exhibit `price_puzzle` |
| **Warning Codes** | `["price_puzzle"]` | `["price_puzzle"]` | `["fx_sign_anomaly", "price_puzzle"]` | Rob 2 rejected due to sign anomaly |
| **Disposition Decision** | `APPROVED_WITH_CAVEATS` | `APPROVED_WITH_CAVEATS` | `APPROVED_WITH_CAVEATS` | Baseline chosen as reference |

---

## 3. Rationale for Model Selection and Rejection

### 3.1 Selection of Baseline as Preferred Model
1. **Economic Theory & SOE Identification**: Exchange rates are auction prices that adjust instantaneously to interest rate differentials and capital movements (uncovered interest parity). Placing `KRW_USD_EXR` immediately after `US_FEDFUNDS` aligns with established small open economy macroeconomics (e.g., Cushman & Zha 1997; Kim & Roubini 2000).
2. **Resolution of Exchange Rate Sign Anomaly**: Controlling for exogenous global oil price fluctuations and financial market uncertainty (`VIX`) eliminates the spurious currency appreciation observed in bivariate systems, producing an immediate KRW depreciation of +0.1835% on impact.
3. **Statistical Superiority**: Achieves the lowest AIC (-9.2680) and BIC (-7.3514) among all tested configurations.
4. **Stable & Well-Behaved Residuals**: All polynomial characteristic roots lie outside the unit circle ($|root| \ge 1.1471$), and residuals pass Portmanteau whiteness testing ($p = 0.1180$).

### 3.2 Evaluation of Alternative Models
- **Robustness 1 (`rob_macro`)**: Because `US_FEDFUNDS` is placed first in the Cholesky ordering, the impulse responses of all domestic variables to the US policy shock are mathematically identical to the baseline. However, placing the exchange rate behind slow-moving real aggregates (`KR_IP`, `KR_CPI`) is less theoretically consistent with asset-market clearing. It is retained as a supporting robustness check.
- **Robustness 2 (`rob_no_exog`)**: Omitting exogenous controls creates severe omitted variable bias. The exchange rate response turns negative (-0.0422% on impact and -0.0581% at 12m), incorrectly indicating KRW appreciation following US monetary tightening (`fx_sign_anomaly`). This specification is rejected as a reliable technical representation.

### 3.3 Diagnostic Caveats: Price Puzzle
Across all three specifications, Korean headline CPI displays a mild positive cumulative response to a US interest rate hike (+0.0822% over 12m). In the context of the Korean economy, this is attributable to:
- Currency depreciation increasing the domestic price of imported intermediate goods and crude oil.
- Potential delayed monetary policy reaction by the Bank of Korea.
This limitation is formally documented in `03_diagnostics.json` and sealed under `APPROVED_WITH_CAVEATS`.

---

## 4. Cryptographic Provenance and Hash Chain

The entire research workflow is cryptographically verifiable via SHA-256 hashes:

| Gate / Artifact | Relative Path | SHA-256 Hash |
| :--- | :--- | :--- |
| **Gate 2 Spec (Baseline)** | `baseline/02_spec.json` | `33d191bf71517ea672939f015bb0c4a076ff7226500975b29f3f38e265f6483e` |
| **Gate 3 Diag (Baseline)** | `baseline/03_diagnostics.json` | `04c8a418971328daf3043c88f92e10ad35cd84057c043babe2bb9792d9203969` |
| **Gate 4 Final (Baseline)** | `baseline/04_final.json` | `3e2f211aa23a01f6917607ed58a83d1115d8c63d1e6df2eba39c290fd391c49c` |
| **Gate 3 Diag (Rob Macro)**| `rob_macro/03_diagnostics.json` | `32dfd43d427f34938211fce15c2910a219192ca2343646247fad8bed696d8c5c` |
| **Gate 4 Final (Rob Macro)**| `rob_macro/04_final.json` | `6b9d3090ad2913ebff070bea452fa62f941fda86d151dfed641320e83b13b6f4` |
| **Gate 3 Diag (Rob No Exog)**| `rob_no_exog/03_diagnostics.json`| `eb99fca5413b24abccee356a50a6d6cab7ea4af1710f46f1b9b51f979feb1d17` |
| **Gate 4 Final (Rob No Exog)**| `rob_no_exog/04_final.json`| `9627b586d82e5f40cc69928f3574d2911c59cdc9aebcfb514e2ff7553a5da6cd` |
| **Conclusion Document** | `research_policy_conclusion.json`| `4ec4194dca0d30c46f40bb2224977e7ab7f5668dcd9769af7fc52cb20041c5de` |
| **Top-Level Gate 4 Seal** | `04_final.json` | `4a95fc22f7a45b867fe37fa2d67ec05b60002350df40bebbc5c306877d955c3a` |

- `03_diagnostics.json` verifies `depends_on_gate2_sha256`.
- `04_final.json` verifies `depends_on_gate3_sha256` and `conclusion_sha256`.

---

## 5. How to Replicate

To re-run the entire application and verify the hash chain integrity:

```bash
# From workspace root
python3 scripts/applications/us_rate_kr_cpi_20261224_soe/replicate.py
```

To re-run any individual sub-model:
```bash
# Run baseline estimation
python3 scripts/applications/us_rate_kr_cpi_20261224_soe/baseline/replicate.py

# Run robustness models
python3 scripts/applications/us_rate_kr_cpi_20261224_soe/rob_macro/replicate.py
python3 scripts/applications/us_rate_kr_cpi_20261224_soe/rob_no_exog/replicate.py
```
