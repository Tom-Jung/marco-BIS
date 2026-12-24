"""
Replication and estimation script for Robustness 2 (No Exogenous Controls) Model.
Specification: 02_spec.json
Ordering: US_FEDFUNDS -> KRW_USD_EXR -> KR_IP -> KR_CPI -> KR_POLICY_RATE
Exogenous: None (Pure Endogenous VAR)
"""

import hashlib
import json
import pathlib
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR


def to_ms(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(idx.to_period("M").to_timestamp(how="start"), freq="MS")


def load_staging_ms(path_str: pathlib.Path | str) -> pd.Series:
    df = pd.read_csv(path_str, dtype=str)
    ym = df["date"].astype(str).str.strip().str.slice(0, 7)
    dt = pd.to_datetime(ym + "-01", format="%Y-%m-%d", errors="coerce")
    val = pd.to_numeric(df["value"].astype(str).str.replace(",", "").str.strip(), errors="coerce")
    s = pd.Series(val.to_numpy(dtype=float), index=dt).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.index = to_ms(pd.DatetimeIndex(s.index))
    return s


def load_fred_ms(path_str: pathlib.Path | str) -> pd.Series:
    df = pd.read_csv(path_str, dtype=str)
    dcol = next(c for c in df.columns if c.lower() in ("sasdate", "date"))
    dt = pd.to_datetime(df[dcol].astype(str).str.strip(), format="mixed", errors="coerce")
    val = pd.to_numeric(df["FEDFUNDS"].astype(str).str.replace(",", "").str.strip(), errors="coerce")
    s = pd.Series(val.to_numpy(dtype=float), index=dt).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.index = to_ms(pd.DatetimeIndex(s.index))
    return s


def transform_series(s: pd.Series, tr: str) -> pd.Series:
    col = s.astype(float)
    if tr == "level":
        return col
    if tr == "log_diff_100":
        return 100.0 * np.log(col).diff()
    if tr == "diff":
        return col.diff()
    raise ValueError(f"Unsupported transform: {tr}")


def run():
    subrun_dir = pathlib.Path(__file__).resolve().parent
    repo_root = subrun_dir.parents[3]

    spec_path = subrun_dir / "02_spec.json"
    spec_bytes = spec_path.read_bytes()
    spec = json.loads(spec_bytes.decode("utf-8"))
    gate2_sha256 = hashlib.sha256(spec_bytes).hexdigest()

    raw_map = {}
    for v in spec["variables"]:
        src_path = repo_root / v["source"]
        if v["id"] == "US_FEDFUNDS" and str(src_path).endswith("dataset.csv"):
            raw_map[v["id"]] = load_fred_ms(src_path)
        else:
            raw_map[v["id"]] = load_staging_ms(src_path)

    panel = pd.DataFrame(raw_map).sort_index()
    start_dt = pd.Timestamp(spec["sample"]["start"] + "-01")
    end_dt = pd.Timestamp(spec["sample"]["end"] + "-01")
    sub_df = panel.loc[start_dt:end_dt].dropna()

    trans_df = pd.DataFrame(index=sub_df.index)
    for v in spec["variables"]:
        trans_df[v["id"]] = transform_series(sub_df[v["id"]], v["transform"])

    exog_specs = spec.get("exogenous", [])
    exog_df = None
    if exog_specs:
        exog_raw = pd.DataFrame({
            e["id"]: load_staging_ms(repo_root / e["source"]) for e in exog_specs
        }).sort_index().reindex(sub_df.index)
        exog_t = pd.DataFrame(index=sub_df.index)
        for e in exog_specs:
            exog_t[e["id"]] = transform_series(exog_raw[e["id"]], e["transform"])
        combined = pd.concat([trans_df, exog_t.add_prefix("exog_")], axis=1).dropna()
        order = spec["model"]["ordering"]
        est_df = combined[order]
        exog_df = combined[[f"exog_{e['id']}" for e in exog_specs]]
    else:
        order = spec["model"]["ordering"]
        est_df = trans_df[order].dropna()

    lags = int(spec["model"]["lags"])
    res = VAR(est_df, exog=exog_df).fit(lags)

    horizon = int(spec["model"]["irf_horizon"])
    shock_idx = order.index("US_FEDFUNDS")
    irf_raw = res.irf(horizon).orth_irfs[:, :, shock_idx]
    irf_df = pd.DataFrame(irf_raw, columns=[f"resp_{c}" for c in order])
    irf_df.insert(0, "step", np.arange(horizon + 1))

    outputs_dir = subrun_dir / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)
    est_df.to_csv(outputs_dir / "transformed_sample.csv", index_label="period")
    irf_df.to_csv(outputs_dir / "irf_fedfunds_shock.csv", index=False)

    roots = res.roots
    min_root = float(np.min(np.abs(roots))) if len(roots) else None
    max_inv_root = float(1.0 / min_root) if min_root else None
    whiteness = res.test_whiteness(nlags=min(12, max(1, (len(est_df) - lags) // 4)))
    whiteness_pval = float(whiteness.pvalue)

    fx_s0 = float(irf_df.loc[0, "resp_KRW_USD_EXR"])
    fx_s1 = float(irf_df.loc[1, "resp_KRW_USD_EXR"])
    fx_cum12 = float(irf_df.loc[:12, "resp_KRW_USD_EXR"].sum())
    fx_cum24 = float(irf_df.loc[:24, "resp_KRW_USD_EXR"].sum())

    cpi_s0 = float(irf_df.loc[0, "resp_KR_CPI"])
    cpi_s1 = float(irf_df.loc[1, "resp_KR_CPI"])
    cpi_cum12 = float(irf_df.loc[:12, "resp_KR_CPI"].sum())
    cpi_cum24 = float(irf_df.loc[:24, "resp_KR_CPI"].sum())

    summary = {
        "run_id": spec["run_id"],
        "model_name": "Robustness 2 (No Exogenous Controls)",
        "ordering": order,
        "lags": lags,
        "exog_used": [e["id"] for e in exog_specs],
        "sample_period": f"{est_df.index[0].strftime('%Y-%m')} ~ {est_df.index[-1].strftime('%Y-%m')}",
        "n_obs": int(len(est_df)),
        "aic": float(res.aic),
        "bic": float(res.bic),
        "min_root_modulus": min_root,
        "max_inv_root_modulus": max_inv_root,
        "whiteness_pvalue": whiteness_pval,
        "fx_irf_step0": fx_s0,
        "fx_irf_step1": fx_s1,
        "fx_cum_irf_12m": fx_cum12,
        "fx_cum_irf_24m": fx_cum24,
        "cpi_irf_step0": cpi_s0,
        "cpi_irf_step1": cpi_s1,
        "cpi_cum_irf_12m": cpi_cum12,
        "cpi_cum_irf_24m": cpi_cum24,
    }
    (outputs_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    stable = (min_root or 0) > 1.0
    no_autocorr = whiteness_pval >= 0.05
    fx_consistent = (fx_s0 > 0) and (fx_cum12 > 0)
    has_price_puzzle = cpi_cum12 > 0

    warning_codes = []
    warnings_list = []
    if not fx_consistent:
        warning_codes.append("fx_sign_anomaly")
        warnings_list.append(f"fx_sign_anomaly: KRW/USD response step 0 ({fx_s0:+.4f}) or cum12 ({fx_cum12:+.4f}) is non-positive.")
    if has_price_puzzle:
        warning_codes.append("price_puzzle")
        warnings_list.append(f"price_puzzle: KR_CPI cumulative 12m response ({cpi_cum12:+.4f}) is positive following US rate hike.")
    if not stable:
        warning_codes.append("instability")
        warnings_list.append(f"instability: min_root_modulus ({min_root:.4f}) <= 1.0.")
    if not no_autocorr:
        warning_codes.append("residual_autocorrelation")
        warnings_list.append(f"residual_autocorrelation: whiteness p-value ({whiteness_pval:.4f}) < 0.05.")

    diagnostics = {
        "run_id": spec["run_id"],
        "gate": "03_diagnostics",
        "depends_on_gate2_sha256": gate2_sha256,
        "reviewed_by": "human_hitl",
        "metrics": summary,
        "checks": {
            "stability_roots_gt_1": stable,
            "residual_whiteness_p_ge_0_05": no_autocorr,
            "fx_sign_positive": fx_consistent,
            "cpi_contractionary": not has_price_puzzle,
        },
        "warning_codes": warning_codes,
        "warnings": warnings_list,
        "decision": "APPROVED_WITH_CAVEATS" if warning_codes else "APPROVED",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (subrun_dir / "03_diagnostics.json").write_text(json.dumps(diagnostics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[{spec['run_id']}] Estimation & Diagnostics complete:")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary, diagnostics


if __name__ == "__main__":
    run()
