import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR

RUN_ID = "oil_wti_kr_cpi_20261222"
RUN_DIR = Path(f"outputs/hitl_runs/{RUN_ID}")
EST_DIR = RUN_DIR / "est_var"
EST_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_series(path: Path, name: str, resample_ms: bool = False) -> pd.Series:
    df = pd.read_csv(path)
    date_col = "date" if "date" in df.columns else df.columns[0]
    val_col = "value" if "value" in df.columns else df.columns[1]
    s = pd.Series(
        pd.to_numeric(df[val_col], errors="coerce").to_numpy(),
        index=pd.to_datetime(df[date_col]),
        name=name,
    ).sort_index()
    s = s[~s.index.duplicated(keep="last")]
    s.index = s.index.to_period("M").to_timestamp(how="start")
    if resample_ms:
        s = s.resample("MS").mean()
    return s.dropna()


def apply_transform(s: pd.Series, transform: str) -> pd.Series:
    t = (transform or "level").lower()
    if t == "level":
        return s
    if t in ("log", "ln"):
        return np.log(s.clip(lower=1e-9))
    if t in ("diff", "d1"):
        return s.diff()
    if t in ("log_diff", "dlog"):
        return np.log(s.clip(lower=1e-9)).diff()
    if t in ("log_diff_100", "dlog_100", "pct_log"):
        return 100.0 * np.log(s.clip(lower=1e-9)).diff()
    raise ValueError(f"Unsupported transform: {transform}")


def fit_var_spec(df_endog: pd.DataFrame, lags: int, exog: pd.DataFrame | None = None, horizon: int = 24):
    model = VAR(df_endog, exog=exog)
    res = model.fit(lags)
    roots_modulus = np.abs(res.roots) if len(res.roots) else np.array([])
    inv_roots = (1.0 / roots_modulus) if len(roots_modulus) else np.array([])
    max_root = float(inv_roots.max()) if len(inv_roots) else None
    is_stable = bool(max_root is not None and max_root < 1.0)
    whiteness = res.test_whiteness(nlags=min(12, max(1, len(df_endog) // 10)))
    irf = res.irf(horizon)
    return {
        "lags": lags,
        "nobs_used": int(res.nobs),
        "aic": float(res.aic),
        "bic": float(res.bic),
        "max_companion_root": max_root,
        "is_stable": is_stable,
        "whiteness_pvalue": float(whiteness.pvalue),
        "irf_orth_mean": irf.orth_irfs.tolist(),
    }


def main():
    data_path = RUN_DIR / "01_data.json"
    spec_path = RUN_DIR / "02_spec.json"
    spec_meta = json.loads(spec_path.read_text(encoding="utf-8"))

    raw = {
        "OIL_WTI": load_series(Path("data/staging_exog/oil_wti.csv"), "OIL_WTI", resample_ms=True),
        "KR_CPI": load_series(Path("data/staging/kr_cpi_total.csv"), "KR_CPI"),
        "KRW_USD_EXR": load_series(Path("data/staging/krw_usd_exr.csv"), "KRW_USD_EXR"),
    }
    panel = pd.concat(raw.values(), axis=1, join="inner").dropna()
    sample = spec_meta.get("sample", {})
    if sample.get("start") and sample.get("end"):
        panel = panel.loc[sample["start"] : sample["end"]]

    specs_cfg = spec_meta.get("specifications", {})
    horizon = int(spec_meta.get("model", {}).get("irf_horizon", 24))

    specs_out = {}
    irf_dump = {}

    for key, cfg in specs_cfg.items():
        var_defs = cfg.get("variables", spec_meta.get("variables", []))
        lags = int(cfg.get("lags", spec_meta.get("model", {}).get("lags", 6)))
        model_cfg = cfg.get("model", spec_meta.get("model", {}))
        ordering = model_cfg.get("ordering", [v["id"] for v in var_defs])

        transformed = {}
        for v in var_defs:
            vid = v["id"]
            transformed[vid] = apply_transform(panel[vid], v.get("transform", "level"))
        df_all = pd.DataFrame(transformed).dropna()

        # ROB2처럼 외생변수가 지정된 경우 분리 (없으면 ordering 기준 VAR)
        exog_ids = [v["id"] for v in var_defs if v.get("role") == "exog"]
        if key.upper().startswith("ROB2") and "OIL_WTI" in df_all.columns and not exog_ids:
            endog_cols = [c for c in ordering if c != "OIL_WTI" and c in df_all.columns]
            exog_df = df_all[["OIL_WTI"]]
            res_spec = fit_var_spec(df_all[endog_cols], lags=lags, exog=exog_df, horizon=horizon)
        else:
            cols = [c for c in ordering if c in df_all.columns] or list(df_all.columns)
            res_spec = fit_var_spec(df_all[cols], lags=lags, horizon=horizon)

        irf_dump[key] = res_spec.pop("irf_orth_mean")
        specs_out[key] = res_spec

    (EST_DIR / "irf_orth.json").write_text(json.dumps(irf_dump, indent=2), encoding="utf-8")

    diagnostics = {
        "run_id": RUN_ID,
        "gate": "gate_3_diagnostics",
        "sample": {
            "start": panel.index.min().strftime("%Y-%m-%d"),
            "end": panel.index.max().strftime("%Y-%m-%d"),
            "nobs": int(len(panel)),
        },
        "input_hashes": {
            "01_data.json": sha256_file(data_path),
            "02_spec.json": sha256_file(spec_path),
        },
        "specs": specs_out,
    }

    diag_path = RUN_DIR / "03_diagnostics.json"
    diag_path.write_text(json.dumps(diagnostics, indent=2, ensure_ascii=False), encoding="utf-8")
    for k, v in specs_out.items():
        print(
            f"{k}: lags={v['lags']} nobs={v['nobs_used']} "
            f"max_root={v['max_companion_root']:.4f} stable={v['is_stable']} "
            f"whiteness_p={v['whiteness_pvalue']:.4f}"
        )


if __name__ == "__main__":
    main()
