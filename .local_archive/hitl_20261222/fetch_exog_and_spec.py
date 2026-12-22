import hashlib, json, pathlib
from datetime import datetime, timezone
import pandas as pd

base_dir = pathlib.Path("outputs/hitl_runs/us_rate_kr_cpi_20261222_0211")
rob2_dir = pathlib.Path("outputs/hitl_runs/us_rate_kr_cpi_20261222_0211_rob2_soe_fx1st")
exog_dir = pathlib.Path("data/staging_exog")
exog_dir.mkdir(parents=True, exist_ok=True)

def fetch_fred_monthly(series_id: str, out_csv: pathlib.Path) -> None:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    df = pd.read_csv(url)
    dcol = df.columns[0]
    dt = pd.to_datetime(df[dcol], errors="coerce")
    val = pd.to_numeric(df[series_id], errors="coerce")
    s = pd.Series(val.to_numpy(dtype=float), index=dt).dropna().sort_index()
    # 일별 -> 월평균 집계
    m = s.resample("MS").mean().dropna()
    sub = m.loc["2010-01-01":"2026-10-01"]
    out = pd.DataFrame({
        "date": sub.index.strftime("%Y-%m"),
        "value": sub.to_numpy(dtype=float),
        "source": f"FRED:{series_id}",
    })
    out.to_csv(out_csv, index=False)
    print(f"Saved {out_csv} rows={len(out)} {out['date'].min()}~{out['date'].max()}")

fetch_fred_monthly("DCOILWTICO", exog_dir / "oil_wti.csv")
fetch_fred_monthly("VIXCLS", exog_dir / "vix.csv")

g1_path = rob2_dir / "01_data.json"
spec = json.loads((base_dir / "02_spec.json").read_text(encoding="utf-8"))
spec["run_id"] = rob2_dir.name
spec["depends_on_gate1_sha256"] = hashlib.sha256(g1_path.read_bytes()).hexdigest()
spec["model"]["lags"] = 4
spec["model"]["ordering"] = [
    "US_FEDFUNDS",
    "KRW_USD_EXR",
    "KR_IP",
    "KR_CPI",
    "KR_POLICY_RATE",
]
for v in spec["variables"]:
    if v["id"] in ("US_FEDFUNDS", "KR_POLICY_RATE"):
        v["transform"] = "diff"

spec["exogenous"] = [
    {"id": "OIL_WTI", "source": "data/staging_exog/oil_wti.csv", "transform": "log_diff_100"},
    {"id": "VIX", "source": "data/staging_exog/vix.csv", "transform": "diff"},
]
spec["note"] = "Robustness 2: SOE ordering (FX right after US_FEDFUNDS), lags=4, rate diff, exogenous OIL_WTI & VIX"
spec["approved_at_utc"] = datetime.now(timezone.utc).isoformat()
(rob2_dir / "02_spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Wrote:", rob2_dir / "02_spec.json")
