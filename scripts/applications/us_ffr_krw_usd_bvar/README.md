# US Federal Funds Rate and Korean Won/USD Exchange Rate (SOE BVAR)

- **Application ID**: `us_ffr_krw_usd_bvar`
- **Entry Mode**: Mode C (Research Design)
- **Model Class**: 7-variable monthly Small Open Economy Bayesian VAR (`lib.fit_minnesota_bvar` with foreign `exogenous_block`)
- **Sample Period**: `2010-01` ~ `2026-10` ($T = 202$, effective $T_{\text{eff}} = 196$)
- **Final Specification Version**: `v2` (`lags = 6`, `lambda_1 = 0.3`)

## Research Question

How does an unexpected tightening in the **US Federal Funds Rate** (`FEDFUNDS`) transmit to the **Korean Won / US Dollar exchange rate** (`KRW/USD`, higher = KRW depreciation) and the broader Korean macroeconomy, and how large is its contribution relative to other global and domestic shocks?

## Specification Summary

| Component | Setting | Source |
| :--- | :--- | :--- |
| **Foreign exogenous block** | `oil_wti`, `vix`, `us_ffr` (Korean lags excluded via `lambda_bex = 0.001`) | `[dictionary]` CEE (1999) / Kilian (2009), `[parametric]` SOE literature (Cushman & Zha 1997; Kim & Roubini 2000; Rey 2015) |
| **Korean domestic block** | `kr_ip`, `kr_cpi`, `kr_rate`, `krw_usd` | `[dictionary]` Sims (1980) / CEE (1999), `[parametric]` |
| **Transforms** | `log_x_100` for indices/FX (`oil_wti`, `vix`, `kr_ip`, `kr_cpi`, `krw_usd`); `level` (%) for rates (`us_ffr`, `kr_rate`) | `[dictionary]` Sims-Stock-Watson (1990) structural levels doctrine |
| **Lags & Prior** | `p = 6`, asymmetric Minnesota prior (`lambda_1 = 0.3`, `lambda_2 = 0.5`, `lambda_3 = 1.0`, `lambda_4 = 100`, `mu = 1.0`, `delta = 1.0`, `lambda_bex = 0.001`) | `[config.yaml]` defaults; `lambda_1` relaxed `0.1 → 0.3` in Stage 4 (`v1 → v2`) to resolve domestic residual autocorrelation |
| **Identification** | Recursive Cholesky ordering `oil_wti → vix → us_ffr → kr_ip → kr_cpi → kr_rate → krw_usd` | `[parametric]` foreign block first; `vix` before `us_ffr` purges risk-off emergency Fed cuts; `krw_usd` last |
| **Inference** | 10,000 posterior parameter draws (`seed = 42`), horizon 48 months, 68% & 90% credible bands | `[config.yaml]` |
| **Pre-specified robustness** | (1) `v1` tight prior (`lambda_1 = 0.1`), (2) Alternative foreign ordering `oil_wti → us_ffr → vix`, (3) Direct FWL Local Projections (`lib.lp_irf`) | `[parametric]` |

## Data Sources

- **US / Global block**: Pre-collected `data/fred_md/dataset.csv` (`OILPRICEx`, `VIXCLSx`, `FEDFUNDS`), loaded via `lib.load_dataset("fred_md", ...)`.
- **Korean domestic block**: User-staged Bank of Korea ECOS CSVs under `data/staging/` (`kr_ip.csv` SA, `kr_cpi_total.csv` NSA, `kr_policy_rate.csv`, `krw_usd_exr.csv` monthly average).
- Complete overlap on `2010-01` ~ `2026-10` with zero missing observations.

## Key Empirical Findings

1. **Direct US FFR → KRW/USD impact (modest & uncertain beyond impact)**: A `+100bp (+1 pp)` US Federal Funds Rate tightening shock (scaled from 1-SD = `+0.106 pp`) raises `krw_usd` by **`+0.90%` on impact** (KRW depreciation, matching UIP direction), moderating to `+0.63%` at 6 months (`68% CI [-2.14%, +3.29%]`) and `+0.17%` at 12 months. Both 68% and 90% credible intervals include zero for all horizons `h >= 1`.
2. **Bank of Korea policy offset & domestic macro contraction**: Following a `+100bp` US tightening shock, the BOK raises `kr_rate` significantly (`+0.36 pp` on impact, peaking at **`+0.94 pp`** at month 11, `90% CI [+0.50, +1.37]`). Because an independent BOK tightening shock appreciates the Won (`-0.31%` at 1m to `-0.45%` at 12m per 1-SD shock, 68% significant), BOK co-movement cushions the KRW impact of US hikes. Meanwhile, `kr_ip` contracts significantly (`-4.70%` trough at month 5, 90% significant) and `kr_cpi` eases mildly (`-0.40%` at 24m, no price puzzle).
3. **Global risk sentiment (`VIX`) dominates short-run FX variance**: A 1-SD `vix` shock depreciates the Won sharply (`+0.66%` on impact, `+0.71%` at month 1, 68% significant). In the KRW/USD FEVD, `vix` accounts for **`13.8%`** at 1 month vs **`0.3%`** for pure `us_ffr` shocks (`83.6%` own FX shock); at 48 months, `kr_rate` (`13.1%`) and `kr_ip` (`6.5%`) dominate pure `us_ffr` (`0.7%`).

## Caveats & Methodological Disclosures

- **Revision disclosure**: `0` sensibility-driven (IRF-sign-driven) revisions; `1` diagnostics-driven statistical revision (`v1 → v2`: `lambda_1` relaxed from `0.1` to `0.3` before inspecting IRFs to eliminate domestic Ljung-Box autocorrelation). Both `v1` and `v2` yield identical substantive FX conclusions. Reported credible bands are conditional on that revision step.
- **Fixed plug-in `Sigma_u`**: Because `exogenous_block` routes through the asymmetric per-equation Ridge BVAR path, `Sigma_u` is held fixed during parameter draws, resulting in zero-width credible intervals at `h = 0`. Statistical significance should be judged on `h >= 1`.
- **Unit-root boundary & long-horizon uncertainty**: `max |eig| = 1.00012` (dominant loading on `kr_cpi`, expected for log-levels + SoC/DIO priors; verified non-explosive out to `h = 120`). Because bands widen substantially beyond 24 months, substantive interpretation focuses on short-to-medium horizons (`0–18` months).
- **COVID-19 outliers, NSA CPI, and LP divergence**: Jarque-Bera/ARCH soft warnings reflect March–May 2020 COVID-19 extremes (`us_ffr z = -9.00`); `kr_cpi` exhibits lag-12 NSA seasonality; non-parametric FWL Local Projections agree on impact (`+0.38%`) but diverge negatively at medium/long horizons due to high episode leverage in the 16-year sample.

## How to Run

```bash
# Diagnostics only (Stage 4)
python3 scripts/applications/us_ffr_krw_usd_bvar/replicate.py --stage4-only

# Full pipeline + interactive HTML report (outputs/report.html)
python3 scripts/applications/us_ffr_krw_usd_bvar/replicate.py
```

Generated artifacts are written to `scripts/applications/us_ffr_krw_usd_bvar/outputs/` (gitignored):
- `report.html` — interactive Plotly HTML report with Korean policy-brief narrative
- `numerical_results.json`, `diagnostics.json`, `research_log.json` — machine-readable outputs
- `session_research_log.json`, `research_log.md`, `run_state.json` — session audit trail
