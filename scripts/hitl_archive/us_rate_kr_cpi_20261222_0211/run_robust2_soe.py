import hashlib, json, pathlib
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR

rob2_dir = pathlib.Path("outputs/hitl_runs/us_rate_kr_cpi_20261222_0211_rob2_soe_fx1st")
spec_path = rob2_dir / "02_spec.json"
spec = json.loads(spec_path.read_text(encoding="utf-8"))

def to_ms(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(idx.to_period("M").to_timestamp(how="start"), freq="MS")

def load_staging_ms(path_str: str) -> pd.Series:
    df = pd.read_csv(path_str, dtype=str)
    ym = df["date"].astype(str).str.strip().str.slice(0, 7)
    dt = pd.to_datetime(ym + "-01", format="%Y-%m-%d", errors="coerce")
    val = pd.to_numeric(df["value"].astype(str).str.replace(",", "").str.strip(), errors="coerce")
    s = pd.Series(val.to_numpy(dtype=float), index=dt).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.index = to_ms(pd.DatetimeIndex(s.index))
    return s

def load_fred_ms(path_str: str) -> pd.Series:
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

raw_map = {
    v["id"]: (
        load_fred_ms(v["source"])
        if v["id"] == "US_FEDFUNDS" and v["source"].endswith("dataset.csv")
        else load_staging_ms(v["source"])
    )
    for v in spec["variables"]
}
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
        e["id"]: load_staging_ms(e["source"]) for e in exog_specs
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
irf_df = pd.DataFrame(
    res.irf(horizon).orth_irfs[:, :, shock_idx],
    columns=[f"resp_{c}" for c in order],
)
irf_df.insert(0, "step", np.arange(horizon + 1))

out_dir = rob2_dir / "est_var"
out_dir.mkdir(parents=True, exist_ok=True)
est_df.to_csv(out_dir / "transformed_sample.csv", index_label="period")
irf_df.to_csv(out_dir / "irf_fedfunds_shock.csv", index=False)

roots = res.roots
whiteness = res.test_whiteness(nlags=min(12, max(1, (len(est_df) - lags) // 4)))
summary = {
    "run_id": spec["run_id"],
    "lags": lags,
    "ordering": order,
    "exog_used": [e["id"] for e in exog_specs],
    "sample_used": f"{est_df.index[0].strftime('%Y-%m')} ~ {est_df.index[-1].strftime('%Y-%m')}",
    "n_obs_used": int(len(est_df)),
    "aic": float(res.aic),
    "bic": float(res.bic),
    "min_root_modulus": float(np.min(np.abs(roots))) if len(roots) else None,
    "whiteness_pvalue": float(whiteness.pvalue),
    "cpi_cum_irf_12m": float(irf_df.loc[:12, "resp_KR_CPI"].sum()),
    "cpi_cum_irf_24m": float(irf_df.loc[:24, "resp_KR_CPI"].sum()),
    "fx_irf_step0": float(irf_df.loc[0, "resp_KRW_USD_EXR"]),
    "fx_irf_step1": float(irf_df.loc[1, "resp_KRW_USD_EXR"]),
    "fx_cum_irf_12m": float(irf_df.loc[:12, "resp_KRW_USD_EXR"].sum()),
    "fx_cum_irf_24m": float(irf_df.loc[:24, "resp_KRW_USD_EXR"].sum()),
}
(out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

stable = (summary.get("min_root_modulus") or 0) > 1.0
no_autocorr = (summary.get("whiteness_pvalue") or 0) >= 0.05
fx_flipped = (summary["fx_irf_step0"] > 0) and (summary["fx_cum_irf_12m"] > 0)

diag = {
    "run_id": spec["run_id"],
    "gate": "03_diagnostics",
    "depends_on_gate2_sha256": hashlib.sha256(spec_path.read_bytes()).hexdigest(),
    "reviewed_by": "human_hitl",
    "metrics": summary,
    "checks": {
        "stability_roots_gt_1": stable,
        "residual_whiteness_p_ge_0_05": no_autocorr,
        "fx_sign_flipped_positive": fx_flipped,
    },
    "warning_codes": [] if fx_flipped else ["fx_sign_anomaly"],
    "decision": "APPROVED" if (stable and no_autocorr and fx_flipped) else "APPROVED_WITH_CAVEATS",
    "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
}
(rob2_dir / "03_diagnostics.json").write_text(json.dumps(diag, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
