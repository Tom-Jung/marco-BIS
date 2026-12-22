import json, pathlib, numpy as np, pandas as pd

run_dir = pathlib.Path("outputs/hitl_runs/us_rate_kr_cpi_20261222_0211")
spec = json.loads((run_dir / "02_spec.json").read_text(encoding="utf-8"))

def parse_ym_series(path_str: str, is_fred_fedfunds: bool = False) -> tuple[pd.Series, dict]:
    p = pathlib.Path(path_str)
    if not p.exists():
        raise FileNotFoundError(f"Missing: {path_str}")

    if is_fred_fedfunds:
        df = pd.read_csv(p, dtype=str)
        dcol = next((c for c in df.columns if c.lower() in ("sasdate", "date")), None)
        if not dcol or "FEDFUNDS" not in df.columns:
            raise ValueError(f"FRED columns mismatch: {list(df.columns[:10])}")
        raw_dates = df[dcol].astype(str).str.strip()
        dt = pd.to_datetime(raw_dates, format="mixed", errors="coerce")
        val = pd.to_numeric(df["FEDFUNDS"].astype(str).str.replace(",", "").str.strip(), errors="coerce")
    else:
        df = pd.read_csv(p, dtype=str)
        raw_dates = df["date"].astype(str).str.strip().str.slice(0, 7)
        dt = pd.to_datetime(raw_dates + "-01", format="%Y-%m-%d", errors="coerce")
        val = pd.to_numeric(df["value"].astype(str).str.replace(",", "").str.strip(), errors="coerce")

    bad_dt = int(dt.isna().sum())
    frame = pd.DataFrame({"dt": dt, "val": val}).dropna(subset=["dt"])
    dup_dt = int(frame["dt"].duplicated().sum())
    is_sorted = bool(frame["dt"].is_monotonic_increasing)

    frame["ym"] = frame["dt"].dt.to_period("M")
    frame = frame.sort_values("ym").drop_duplicates("ym", keep="last")
    s = pd.Series(frame["val"].to_numpy(dtype=float), index=frame["ym"]).dropna()

    expected = pd.period_range(s.index.min(), s.index.max(), freq="M")
    missing_ym = [str(x) for x in expected.difference(s.index)]

    meta = {
        "rows": int(len(s)),
        "min": str(s.index.min()),
        "max": str(s.index.max()),
        "bad_dt": bad_dt,
        "dup_dt": dup_dt,
        "sorted": is_sorted,
        "na_val": int(s.isna().sum()),
        "missing_cnt": len(missing_ym),
        "sample_head": raw_dates.dropna().head(2).tolist(),
        "sample_tail": raw_dates.dropna().tail(2).tolist(),
    }
    return s, meta

series_map = {}
for v in spec["variables"]:
    vid, src = v["id"], v["source"]
    is_fred = (vid == "US_FEDFUNDS" and src.endswith("dataset.csv"))
    s, meta = parse_ym_series(src, is_fred_fedfunds=is_fred)
    series_map[vid] = s
    print(f"{vid:15s} | {meta}")

panel = pd.DataFrame(series_map).sort_index()
spec_start = pd.Period(spec["sample"]["start"], freq="M")
spec_end = pd.Period(spec["sample"]["end"], freq="M")

inner_all = panel.dropna()
inner_spec = panel.loc[spec_start:spec_end].dropna()

print("\n[OVERLAP SUMMARY]")
print(f"spec window     : {spec_start} ~ {spec_end}")
print(f"full inner join : {inner_all.index.min()} ~ {inner_all.index.max()} (n={len(inner_all)})")
print(f"spec inner join : {inner_spec.index.min()} ~ {inner_spec.index.max()} (n={len(inner_spec)})")

# 차분(log_diff_100) 적용 후 실제 유효 표본 확인
check_df = pd.DataFrame(index=inner_spec.index)
for v in spec["variables"]:
    vid, tr = v["id"], v["transform"]
    col = inner_spec[vid].astype(float)
    if tr == "log_diff_100":
        if (col <= 0).any():
            raise ValueError(f"{vid} has non-positive values for log_diff_100")
        check_df[vid] = 100.0 * np.log(col).diff()
    elif tr == "diff":
        check_df[vid] = col.diff()
    else:
        check_df[vid] = col

valid_df = check_df.dropna()
lags = int(spec["model"]["lags"])
print(f"after transform : {valid_df.index.min()} ~ {valid_df.index.max()} (n={len(valid_df)})")
print(f"VAR({lags}) dof  : effective_obs={len(valid_df) - lags}")
