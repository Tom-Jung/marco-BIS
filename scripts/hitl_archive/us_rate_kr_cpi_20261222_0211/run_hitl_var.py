import hashlib
import json
import pathlib
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR

run_dir = pathlib.Path("outputs/hitl_runs/us_rate_kr_cpi_20261222_0211")
spec_path = run_dir / "02_spec.json"
spec = json.loads(spec_path.read_text(encoding="utf-8"))

def to_month_start_index(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    p = idx.to_period("M")
    return pd.DatetimeIndex(p.to_timestamp(how="start"), freq="MS")

def load_staging_ms(path_str: str) -> pd.Series:
    df = pd.read_csv(path_str, dtype=str)
    ym = df["date"].astype(str).str.strip().str.slice(0, 7)
    dt = pd.to_datetime(ym + "-01", format="%Y-%m-%d", errors="coerce")
    val = pd.to_numeric(df["value"].astype(str).str.replace(",", "").str.strip(), errors="coerce")
    s = pd.Series(val.to_numpy(dtype=float), index=dt).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.index = to_month_start_index(pd.DatetimeIndex(s.index))
    return s

def load_fred_ms(path_str: str) -> pd.Series:
    df = pd.read_csv(path_str, dtype=str)
    dcol = next(c for c in df.columns if c.lower() in ("sasdate", "date"))
    dt = pd.to_datetime(df[dcol].astype(str).str.strip(), format="mixed", errors="coerce")
    val = pd.to_numeric(df["FEDFUNDS"].astype(str).str.replace(",", "").str.strip(), errors="coerce")
    s = pd.Series(val.to_numpy(dtype=float), index=dt).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.index = to_month_start_index(pd.DatetimeIndex(s.index))
    return s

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
if len(sub_df) == 0:
    raise RuntimeError("Empty overlap in VAR estimation")

trans_df = pd.DataFrame(index=sub_df.index)
for v in spec["variables"]:
    vid, tr = v["id"], v["transform"]
    col = sub_df[vid].astype(float)
    if tr == "level":
        trans_df[vid] = col
    elif tr == "log_diff_100":
        if (col <= 0).any():
            raise ValueError(f"{vid} has non-positive values")
        trans_df[vid] = 100.0 * np.log(col).diff()
    elif tr == "diff":
        trans_df[vid] = col.diff()
    else:
        raise ValueError(f"Unsupported transform: {tr}")

order = spec["model"]["ordering"]
est_df = trans_df[order].dropna()
lags = int(spec["model"]["lags"])
res = VAR(est_df).fit(lags)

horizon = int(spec["model"]["irf_horizon"])
shock_idx = order.index("US_FEDFUNDS")
irf_df = pd.DataFrame(
    res.irf(horizon).orth_irfs[:, :, shock_idx],
    columns=[f"resp_{c}" for c in order],
)
irf_df.insert(0, "step", np.arange(horizon + 1))

out_dir = run_dir / "est_var"
out_dir.mkdir(parents=True, exist_ok=True)
est_df.to_csv(out_dir / "transformed_sample.csv", index_label="period")
irf_df.to_csv(out_dir / "irf_fedfunds_shock.csv", index=False)

roots = res.roots
whiteness = res.test_whiteness(nlags=min(12, max(1, (len(est_df) - lags) // 4)))
summary = {
    "run_id": spec["run_id"],
    "lags": lags,
    "ordering": order,
    "sample_used": f"{est_df.index[0].strftime('%Y-%m')} ~ {est_df.index[-1].strftime('%Y-%m')}",
    "n_obs_used": int(len(est_df)),
    "aic": float(res.aic),
    "bic": float(res.bic),
    "min_root_modulus": float(np.min(np.abs(roots))) if len(roots) else None,
    "whiteness_pvalue": float(whiteness.pvalue),
    "cpi_cum_irf_12m": float(irf_df.loc[:12, "resp_KR_CPI"].sum()),
    "cpi_cum_irf_24m": float(irf_df.loc[:24, "resp_KR_CPI"].sum()),
}
(out_dir / "summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)

stable = (summary.get("min_root_modulus") or 0) > 1.0
no_autocorr = (summary.get("whiteness_pvalue") or 0) >= 0.05
decision = "APPROVED" if (stable and no_autocorr) else "REVISE_RECOMMENDED"
diag = {
    "run_id": summary["run_id"],
    "gate": "03_diagnostics",
    "depends_on_gate2_sha256": hashlib.sha256(spec_path.read_bytes()).hexdigest(),
    "reviewed_by": "human_hitl",
    "metrics": summary,
    "checks": {
        "stability_roots_gt_1": stable,
        "residual_whiteness_p_ge_0_05": no_autocorr,
    },
    "decision": decision,
    "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
    "note": "Check economic sign of exchange rate and CPI IRF before Gate 4",
}
(run_dir / "03_diagnostics.json").write_text(
    json.dumps(diag, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps({"summary": summary, "gate3_decision": decision}, ensure_ascii=False, indent=2))
