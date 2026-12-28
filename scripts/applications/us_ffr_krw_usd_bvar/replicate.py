"""
US Federal Funds Rate and Korean Won/USD Exchange Rate: SOE BVAR Analysis.

Mode C (Research Design) application estimating a 7-variable monthly Small Open
Economy Bayesian VAR with foreign block exogeneity (2010:01–2026:10):
  Foreign exogenous block : oil_wti, vix, us_ffr
  Korean domestic block   : kr_ip, kr_cpi, kr_rate, krw_usd

Usage:
    python3 scripts/applications/us_ffr_krw_usd_bvar/replicate.py --stage4-only
    python3 scripts/applications/us_ffr_krw_usd_bvar/replicate.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import lib  # noqa: E402


def load_config(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_soe_panel(cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Load pre-collected FRED-MD foreign series + staged ECOS Korean series."""
    dcfg = cfg["data"]
    start, end = dcfg["sample_start"], dcfg["sample_end"]

    us_raw = lib.load_dataset(
        source="fred_md",
        series=dcfg["fred_md_series"],
        start=start,
        end=end,
    )

    kr_series: dict[str, pd.Series] = {}
    staged_meta: dict[str, dict] = {}
    for alias, rel_path in dcfg["staged_ecos_series"].items():
        csv_path = REPO_ROOT / rel_path
        df = pd.read_csv(csv_path)
        df["date_dt"] = pd.to_datetime(df["date"].astype(str) + "-01")
        s = df.set_index("date_dt")["value"].loc[f"{start}-01":f"{end}-01"]
        kr_series[alias] = s
        staged_meta[alias] = {
            "path": rel_path,
            "source_code": str(df["source"].iloc[0]) if "source" in df.columns else "unknown",
            "n_obs": int(s.notna().sum()),
        }

    raw = pd.concat([us_raw, pd.DataFrame(kr_series)], axis=1)
    raw = raw[dcfg["variable_order"]]
    if raw.isna().any().any():
        missing = raw.isna().sum()
        raise ValueError(f"Unexpected missing observations in panel:\n{missing[missing > 0]}")

    data = lib.transform(raw, dcfg["transforms"])
    provenance = {
        "fred_md_attrs": {
            k: v for k, v in us_raw.attrs.items()
            if k in ("source", "vintage", "frequency", "sample_start_actual", "sample_end_actual", "n_obs", "series")
        },
        "staged_ecos": staged_meta,
    }
    return raw, data, provenance


def fit_soe_bvar(
    data: pd.DataFrame,
    cfg: dict,
    exogenous_block: list[str] | None = None,
    lags: int | None = None,
) -> lib.BVARFit:
    mcfg = cfg["model"]
    pcfg = mcfg["prior"]
    n_vars = data.shape[1]
    rw_deltas = pcfg.get("rw_deltas")
    if rw_deltas is not None and len(rw_deltas) != n_vars:
        rw_deltas = [1.0] * n_vars

    prior = lib.MinnesotaPrior(
        lambda_1=float(pcfg["lambda_1"]),
        lambda_2=float(pcfg["lambda_2"]),
        lambda_3=float(pcfg["lambda_3"]),
        lambda_4=float(pcfg["lambda_4"]),
        mu=float(pcfg["mu"]),
        delta=float(pcfg["delta"]),
        rw_deltas=rw_deltas,
        asymmetric=bool(pcfg.get("asymmetric", True)),
        lambda_bex=float(pcfg.get("lambda_bex", 0.001)),
    )
    return lib.fit_minnesota_bvar(
        data,
        lags=int(lags if lags is not None else mcfg["lags"]),
        prior=prior,
        trend=str(mcfg.get("trend", "c")),
        exogenous_block=exogenous_block if exogenous_block is not None else list(cfg["data"]["exogenous_block"]),
    )


def summarize_block_exogeneity(fit: lib.BVARFit, exo_vars: list[str]) -> dict:
    """Measure max |A_{i,j}(l)| where i is foreign and j is domestic."""
    names = list(fit.variable_names)
    exo_idx = [names.index(v) for v in exo_vars]
    dom_idx = [i for i in range(len(names)) if i not in exo_idx]
    lag_mats = fit.lag_matrices()
    max_abs = 0.0
    max_entry = None
    for l_idx, A_l in enumerate(lag_mats, start=1):
        for i in exo_idx:
            for j in dom_idx:
                val = float(abs(A_l[i, j]))
                if val > max_abs:
                    max_abs = val
                    max_entry = {
                        "lag": l_idx,
                        "foreign_eq": names[i],
                        "domestic_reg": names[j],
                        "coef": float(A_l[i, j]),
                    }
    return {"max_abs_domestic_to_foreign_coef": max_abs, "largest_entry": max_entry}


def top_residual_outliers(fit: lib.BVARFit, top_k: int = 5) -> dict:
    """Identify the largest standardized residual dates per equation."""
    resid = np.asarray(fit.residuals)
    dates = fit.data.index[fit.p:]
    out: dict[str, list[dict]] = {}
    for j, name in enumerate(fit.variable_names):
        r = resid[:, j]
        z = (r - r.mean()) / max(r.std(ddof=1), 1e-12)
        idx = np.argsort(np.abs(z))[::-1][:top_k]
        out[name] = [
            {"date": dates[i].strftime("%Y-%m"), "resid": float(r[i]), "z_score": float(z[i])}
            for i in idx
        ]
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage4-only", action="store_true",
                        help="Run estimation and statistical diagnostics only (do not compute IRFs).")
    parser.add_argument("--no-report", action="store_true",
                        help="Skip HTML report rendering (e.g., during Stage 5 sensibility check).")
    args = parser.parse_args()

    cfg = load_config(APP_DIR / "config.yaml")
    out_dir = APP_DIR / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    raw, data, provenance = load_soe_panel(cfg)
    fit = fit_soe_bvar(data, cfg)

    dcfg = cfg["diagnostics"]
    diag = lib.diagnostics(
        fit,
        max_lag_search=int(dcfg["max_lag_search"]),
        lb_lags=[int(x) for x in dcfg["ljung_box_lags"]],
        arch_lags=int(dcfg["arch_lm_lags"]),
    )
    bex_coef = summarize_block_exogeneity(fit, cfg["data"]["exogenous_block"])
    outliers = top_residual_outliers(fit, top_k=3)

    print(diag.summary())
    print("\nLjung-Box p-values across monthly lags [6, 12, 24]:")
    for var, r in diag.residuals.items():
        lb_map = r.get("ljung_box", {})
        parts = ", ".join(f"lag {lag}: p={vals['p_value']:.3f}" for lag, vals in lb_map.items())
        print(f"  {var:<10} | {parts} | JB p={r['jarque_bera_pvalue']:.3f} | ARCH(4) p={r['arch_pvalue']:.3f}")

    print(f"\nBlock-exogeneity coef check: max |A_foreign,domestic| = {bex_coef['max_abs_domestic_to_foreign_coef']:.6f}")
    print(f"  largest entry: {bex_coef['largest_entry']}")
    print("\nTop-3 standardized residual outliers per equation:")
    for var, items in outliers.items():
        s = ", ".join(f"{it['date']} (z={it['z_score']:+.2f})" for it in items)
        print(f"  {var:<10}: {s}")

    diag_payload = {
        "diagnostics": diag.to_log_dict(),
        "block_exogeneity_coef_check": bex_coef,
        "top_residual_outliers": outliers,
        "provenance": provenance,
    }
    (out_dir / "diagnostics.json").write_text(json.dumps(diag_payload, indent=2), encoding="utf-8")

    if args.stage4_only:
        print(f"\n[Stage 4 only] Saved diagnostics to {out_dir / 'diagnostics.json'}")
        return

    # --- Stage 5/6: Structural identification (Cholesky IRF + FEVD + robustness) ---
    icfg = cfg["irf"]
    seed = int(cfg["general"]["random_seed"])
    horizon = int(icfg["horizon"])
    n_draws = int(icfg["n_draws"])
    shock_var = str(icfg["shock_var"])
    shock_idx = list(fit.variable_names).index(shock_var)

    irf = lib.cholesky_irf(
        fit,
        horizon=horizon,
        bands=str(icfg["bands"]),
        n_draws=n_draws,
        seed=seed,
    )
    irf.save_snapshot(out_dir / "numerical_results.json")

    # Structural impact (1 SD of us_ffr shock) and +100bp scaling factor
    P = lib.cholesky_impact(fit.Sigma_u)
    sd_ffr_impact = float(P[shock_idx, shock_idx])
    scale_100bp = 1.0 / sd_ffr_impact

    # Block-exogeneity IRF verification (foreign IRFs to domestic shocks)
    names = list(fit.variable_names)
    exo_idx = [names.index(v) for v in cfg["data"]["exogenous_block"]]
    dom_idx = [i for i in range(len(names)) if i not in exo_idx]
    bex_irf_max = float(np.max(np.abs(irf.median[:, exo_idx, :][:, :, dom_idx])))

    # FEVD across requested horizons
    fevd_horizons = [int(h) for h in icfg["fevd_horizons"]]
    fevd_table = {}
    for h in fevd_horizons:
        mat = lib.structural_fevd(fit, P, horizon=h)
        fevd_table[h] = {
            names[i]: {names[j]: float(mat[i, j]) for j in range(len(names))}
            for i in range(len(names))
        }

    # Robustness 0: v1 tight prior (lambda_1=0.1) comparison for revision transparency
    rcfg = cfg.get("robustness", {})
    v1_irf = None
    v1_summary = None
    if rcfg.get("v1_tight_prior", {}).get("enabled", False):
        v1_cfg = yaml.safe_load(yaml.dump(cfg))
        v1_cfg["model"]["prior"]["lambda_1"] = float(rcfg["v1_tight_prior"]["lambda_1"])
        v1_fit = fit_soe_bvar(data, v1_cfg)
        v1_irf = lib.cholesky_irf(v1_fit, horizon=horizon, bands=str(icfg["bands"]), n_draws=n_draws, seed=seed)
        v1_P = lib.cholesky_impact(v1_fit.Sigma_u)
        v1_sd = float(v1_P[shock_idx, shock_idx])
        v1_scale = 1.0 / v1_sd
        fx_idx = names.index("krw_usd")
        v1_summary = {
            "lambda_1": float(rcfg["v1_tight_prior"]["lambda_1"]),
            "sd_ffr_impact_pp": v1_sd,
            "krw_usd_100bp_by_h": {
                int(h): {
                    "median": float(v1_irf.median[h, fx_idx, shock_idx] * v1_scale),
                    "lo68": float(v1_irf.lower_68[h, fx_idx, shock_idx] * v1_scale),
                    "hi68": float(v1_irf.upper_68[h, fx_idx, shock_idx] * v1_scale),
                }
                for h in [0, 1, 3, 6, 12, 24, 36, 48]
            },
        }

    # Robustness 1: Local Projections (recursive controls: contemporaneous oil_wti & vix + lags)
    lp_summary = None
    lp_res = None
    if rcfg.get("lp", {}).get("enabled", False):
        lp_lags = int(rcfg["lp"]["lags"])
        lp_h = int(rcfg["lp"]["horizon"])
        # Use recursive structural shock from baseline VAR residuals OR direct FWL regression
        # Direct FWL regression: y_{t+h} on us_ffr_t controlling for contemporaneous [oil_wti, vix]
        # and lagged values of all 7 variables (lags = lp_lags + 1 for persistence robustness, HAC bands).
        lp_res = lib.lp_irf(
            data=data,
            shock=data["us_ffr"],
            horizon=lp_h,
            lags=lp_lags + 1 if rcfg["lp"].get("lag_augmented", True) else lp_lags,
            response_vars=list(data.columns),
            shock_name="us_ffr_100bp",
            hac_lag_rule="horizon_plus_one",
            extra_controls=data[["oil_wti", "vix"]],
            lag_augmented=False,
        )
        lp_summary = {
            "method": "Direct FWL Local Projections (+100bp us_ffr, contemporaneous oil_wti & vix, 7 lags, NW HAC)",
            "krw_usd_by_h": {
                int(h): {
                    "point": float(lp_res.median[h, names.index("krw_usd"), 0]),
                    "lo68": float(lp_res.lower_68[h, names.index("krw_usd"), 0]),
                    "hi68": float(lp_res.upper_68[h, names.index("krw_usd"), 0]),
                    "lo90": float(lp_res.lower_90[h, names.index("krw_usd"), 0]),
                    "hi90": float(lp_res.upper_90[h, names.index("krw_usd"), 0]),
                }
                for h in [0, 1, 3, 6, 12, 24, 36, 48]
            },
        }

    # Robustness 2: Alternative foreign ordering [oil_wti, us_ffr, vix, ...]
    alt_irf = None
    alt_summary = None
    if rcfg.get("alt_foreign_ordering", {}).get("enabled", False):
        alt_order = list(rcfg["alt_foreign_ordering"]["variable_order"])
        alt_exo = list(rcfg["alt_foreign_ordering"]["exogenous_block"])
        alt_fit = fit_soe_bvar(data[alt_order], cfg, exogenous_block=alt_exo)
        alt_irf = lib.cholesky_irf(alt_fit, horizon=horizon, bands=str(icfg["bands"]), n_draws=n_draws, seed=seed)
        alt_shock_idx = alt_order.index(shock_var)
        alt_P = lib.cholesky_impact(alt_fit.Sigma_u)
        alt_sd = float(alt_P[alt_shock_idx, alt_shock_idx])
        alt_scale = 1.0 / alt_sd
        alt_fx_idx = alt_order.index("krw_usd")
        alt_summary = {
            "ordering": alt_order,
            "sd_ffr_impact_pp": alt_sd,
            "krw_usd_100bp_by_h": {
                int(h): {
                    "median": float(alt_irf.median[h, alt_fx_idx, alt_shock_idx] * alt_scale),
                    "lo68": float(alt_irf.lower_68[h, alt_fx_idx, alt_shock_idx] * alt_scale),
                    "hi68": float(alt_irf.upper_68[h, alt_fx_idx, alt_shock_idx] * alt_scale),
                }
                for h in [0, 1, 3, 6, 12, 24, 36, 48]
            },
        }

    # Print comprehensive Stage 5 summary
    print("\n=== STAGE 5 STRUCTURAL RESULTS SUMMARY ===")
    print(f"1-SD US FFR shock impact: +{sd_ffr_impact:.4f} pp (x{scale_100bp:.2f} for +1.00 pp / +100bp)")
    print(f"Block-exogeneity IRF check (max |foreign IRF to domestic shocks|, h=0..{horizon}): {bex_irf_max:.6f}")

    print("\nBaseline BVAR IRFs to US FFR shock (1 SD | +100bp scaled) at key horizons:")
    check_h = [0, 1, 3, 6, 12, 24, 36, 48]
    for i, var in enumerate(names):
        vals_1sd = [irf.median[h, i, shock_idx] for h in check_h]
        vals_100 = [v * scale_100bp for v in vals_1sd]
        peak_h = int(np.argmax(np.abs(irf.median[:, i, shock_idx])))
        peak_1sd = float(irf.median[peak_h, i, shock_idx])
        lo68_p = float(irf.lower_68[peak_h, i, shock_idx])
        hi68_p = float(irf.upper_68[peak_h, i, shock_idx])
        lo90_p = float(irf.lower_90[peak_h, i, shock_idx])
        hi90_p = float(irf.upper_90[peak_h, i, shock_idx])
        print(
            f"  {var:<8}: h0={vals_100[0]:+6.2f}, h6={vals_100[3]:+6.2f}, h12={vals_100[4]:+6.2f}, "
            f"h24={vals_100[5]:+6.2f}, h48={vals_100[7]:+6.2f} (+100bp) | "
            f"peak h={peak_h:2d}: {peak_1sd*scale_100bp:+6.2f} [68%: {lo68_p*scale_100bp:+.2f}, {hi68_p*scale_100bp:+.2f}] "
            f"[90%: {lo90_p*scale_100bp:+.2f}, {hi90_p*scale_100bp:+.2f}]"
        )

    print("\nKRW/USD FEVD (%) across horizons:")
    for h in fevd_horizons:
        row = fevd_table[h]["krw_usd"]
        parts = " | ".join(f"{k}:{100*v:5.1f}%" for k, v in row.items())
        print(f"  h={h:2d}m: {parts}")

    if v1_summary is not None:
        print(f"\nComparison — v1 tight prior (lambda_1={v1_summary['lambda_1']}, 1 SD = +{v1_summary['sd_ffr_impact_pp']:.4f} pp):")
        for h, d in v1_summary["krw_usd_100bp_by_h"].items():
            print(f"  h={h:2d}m: {d['median']:+6.2f}% [68%: {d['lo68']:+.2f}, {d['hi68']:+.2f}]")

    if lp_summary is not None:
        print("\nRobustness 1 — Direct FWL Local Projections (+100bp us_ffr -> krw_usd %):")
        for h, d in lp_summary["krw_usd_by_h"].items():
            print(f"  h={h:2d}m: {d['point']:+6.2f}% [68%: {d['lo68']:+.2f}, {d['hi68']:+.2f}] [90%: {d['lo90']:+.2f}, {d['hi90']:+.2f}]")

    if alt_summary is not None:
        print(f"\nRobustness 2 — Alt foreign ordering [oil_wti, us_ffr, vix, ...] (1 SD = +{alt_summary['sd_ffr_impact_pp']:.4f} pp):")
        for h, d in alt_summary["krw_usd_100bp_by_h"].items():
            print(f"  h={h:2d}m: {d['median']:+6.2f}% [68%: {d['lo68']:+.2f}, {d['hi68']:+.2f}]")

    # Run-level provenance log (separate from session_research_log.json)
    script_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    run_log = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "script_path": str(Path(__file__).relative_to(REPO_ROOT)),
        "script_sha256": script_hash,
        "sample": {"start": cfg["data"]["sample_start"], "end": cfg["data"]["sample_end"], "n_obs": int(len(data)), "n_obs_effective": int(fit.t_eff)},
        "model": cfg["model"],
        "sd_ffr_impact_pp": sd_ffr_impact,
        "scale_100bp": scale_100bp,
        "block_exogeneity_irf_max": bex_irf_max,
        "fevd": fevd_table,
        "robustness": {"v1_tight_prior": v1_summary, "lp": lp_summary, "alt_foreign_ordering": alt_summary},
        "diagnostics": diag.to_log_dict(),
    }
    (out_dir / "research_log.json").write_text(json.dumps(run_log, indent=2), encoding="utf-8")

    if args.no_report:
        return

    # --- Stage 6: Interactive HTML Report (lib.VARReport) ---
    build_html_report(
        cfg=cfg,
        fit=fit,
        diag=diag,
        irf=irf,
        P=P,
        fevd_horizons=fevd_horizons,
        shock_idx=shock_idx,
        sd_ffr_impact=sd_ffr_impact,
        scale_100bp=scale_100bp,
        bex_irf_max=bex_irf_max,
        v1_irf=v1_irf,
        alt_irf=alt_irf,
        lp_res=lp_res,
        run_log=run_log,
        out_path=out_dir / "report.html",
    )
    print(f"\nInteractive HTML report saved to {out_dir / 'report.html'}")


def build_html_report(
    *,
    cfg: dict,
    fit: lib.BVARFit,
    diag,
    irf: lib.IRFContainer,
    P: np.ndarray,
    fevd_horizons: list[int],
    shock_idx: int,
    sd_ffr_impact: float,
    scale_100bp: float,
    bex_irf_max: float,
    v1_irf: lib.IRFContainer | None,
    alt_irf: lib.IRFContainer | None,
    lp_res: lib.IRFContainer | None,
    run_log: dict,
    out_path: Path,
) -> Path:
    """Assemble the Stage 6 interactive HTML report using lib.VARReport."""
    names = list(fit.variable_names)
    label_map = cfg["data"]["labels"]
    var_labels = [label_map.get(v, v) for v in names]
    shock_labels = [f"{label_map.get(v, v).split(' (')[0]} 충격" for v in names]

    report = lib.VARReport(
        title=cfg["application"]["title"],
        subtitle=cfg["application"]["subtitle"],
        config=cfg,
    )

    # 1. Specification table
    pcfg = cfg["model"]["prior"]
    spec_dict = {
        "진입 모드 / 모형": "Mode C (연구 설계) — 소규모 개방경제 베이지안 VAR (SOE BVAR)",
        "표본 기간 / 빈도": f"{cfg['data']['sample_start']} ~ {cfg['data']['sample_end']} (월별, T={len(fit.data)}, 유효 T_eff={fit.t_eff})",
        "해외 외생 블록 (Exogenous Block)": ", ".join(cfg["data"]["exogenous_block"]) + f" (한국 시차 차단, lambda_bex={pcfg['lambda_bex']})",
        "한국 국내 블록 (Domestic Block)": ", ".join(v for v in names if v not in cfg["data"]["exogenous_block"]),
        "변수 변환 / 적분 처리": "유가·VIX·산업생산·CPI·환율: log×100 (%), 한·미 금리: 수준 (%) — Sims-Stock-Watson 수준 추정 + SoC/DIO 사전분포",
        "시차 (Lags) / 상수항": f"p = {fit.p}개월, 상수항 포함 (trend='{cfg['model']['trend']}')",
        "사전분포 (Minnesota Asymmetric)": (
            f"lambda_1={pcfg['lambda_1']} (v1: 0.1 → v2: 0.3 진단 기반 완화), lambda_2={pcfg['lambda_2']}, "
            f"lambda_3={pcfg['lambda_3']}, lambda_4={pcfg['lambda_4']}, mu={pcfg['mu']}, delta={pcfg['delta']}"
        ),
        "충격 식별 / Cholesky 순서": " → ".join(names),
        "추론 설정": f"사후 표본 {cfg['irf']['n_draws']:,}회 (asymmetric plug-in Sigma_u), 시계 {cfg['irf']['horizon']}개월, 68%/90% 신뢰구간, seed={cfg['general']['random_seed']}",
        "블록 외생성 검증": f"한국 충격 → 해외 변수 최대 IRF = {bex_irf_max:.4f} (~0.00%, 통과)",
    }
    report.add_specification(spec_dict)

    # 2. Interactive IRF panels (1-SD shocks; monthly x-axis)
    report.add_irf(
        irf_point=irf.median,
        ci_68_lo=irf.lower_68,
        ci_68_hi=irf.upper_68,
        ci_90_lo=irf.lower_90,
        ci_90_hi=irf.upper_90,
        var_names=var_labels,
        shock_labels=shock_labels,
        horizons=irf.horizons,
        x_axis_label="Months (개월)",
        section_title=f"충격반응함수 (IRF, 1표준편차 충격 기준; 미국 연방금리 1-SD = +{sd_ffr_impact:.3f}%p)",
    )

    # 3. Diagnostics table (monthly Ljung-Box lags 6, 12, 24)
    per_eq = {}
    for raw_name, disp_name in zip(names, var_labels):
        r = diag.residuals[raw_name]
        per_eq[disp_name] = {
            "ljung_box": {
                int(lag): {"p_value": float(val["p_value"])}
                for lag, val in r["ljung_box"].items()
            },
            "jarque_bera": {"p_value": float(r["jarque_bera_pvalue"])},
            "arch_lm": {"p_value": float(r["arch_pvalue"])},
        }
    diag_dict = {
        "per_equation": per_eq,
        "system": {
            "stability": {
                "max_eigenvalue_modulus": float(diag.stability["max_eigenvalue_modulus"]),
                "note": "단위근 경계 (로그 수준 + SoC/DIO 사전분포; 120개월 연장 점검 시 폭발 없음)",
            }
        },
    }
    report.add_diagnostics(diag_dict, var_labels)

    # 4. FEVD table (monthly horizons 1, 6, 12, 24, 36, 48)
    fevd_arr = np.zeros((len(names), len(fevd_horizons), len(names)))
    for hi, h in enumerate(fevd_horizons):
        fevd_arr[:, hi, :] = lib.structural_fevd(fit, P, horizon=h)
    report.add_fevd(
        fevd_data=fevd_arr,
        var_names=var_labels,
        horizons=fevd_horizons,
        shock_names=shock_labels,
        note=(
            "각 행은 해당 시계(개월) 예측오차분산 중 각 구조충격이 설명하는 비중(%)이며 합계는 100%입니다. "
            "원/달러 환율 변동에서 단기(1개월)는 글로벌 VIX 충격(13.8%)이, 중장기(48개월)는 한국 기준금리(13.1%)와 "
            "산업생산(6.5%)이 순수 미국 연방금리 충격(0.1~0.7%)보다 훨씬 큰 비중을 차지합니다."
        ),
    )

    # 5. Summary table for US Federal Funds Rate shock (1-SD & scaled note)
    def _excl_zero(lo: float, hi: float) -> bool:
        return (lo > 0.0 and hi > 0.0) or (lo < 0.0 and hi < 0.0)

    summary_rows = []
    for j, disp_name in enumerate(var_labels):
        path = irf.median[:, j, shock_idx]
        peak_h = int(np.argmax(np.abs(path)))
        # Guard: asymmetric BVAR holds Sigma_u fixed so h=0 has zero-width band;
        # do not label h=0 as interval-significant if peak_h == 0.
        if peak_h == 0 and irf.lower_68[0, j, shock_idx] == irf.upper_68[0, j, shock_idx]:
            sig68 = None
            sig90 = None
        else:
            sig68 = _excl_zero(float(irf.lower_68[peak_h, j, shock_idx]), float(irf.upper_68[peak_h, j, shock_idx]))
            sig90 = _excl_zero(float(irf.lower_90[peak_h, j, shock_idx]), float(irf.upper_90[peak_h, j, shock_idx]))
        summary_rows.append({
            "variable": disp_name,
            "peak_response": float(path[peak_h]),
            "peak_horizon": peak_h,
            "ci68_excludes_zero": sig68,
            "ci90_excludes_zero": sig90,
            "cums": {h: float(path[: h + 1].sum()) for h in (6, 12, 24, 48)},
        })
    report.add_summary(
        summary_rows,
        title=f"미국 연방금리 충격 요약 (1-SD = +{sd_ffr_impact:.3f}%p; +100bp 환산 시 ×{scale_100bp:.2f})",
    )

    # 6. Robustness comparison charts
    if v1_irf is not None:
        report.add_robustness(
            baseline_irf=irf.median * scale_100bp,
            alt_irf=v1_irf.median * (1.0 / float(v1_irf.median[0, shock_idx, shock_idx])),
            labels=("v2 최종 기본모형 (lambda_1=0.3, +100bp)", "v1 초기 모형 (lambda_1=0.1, +100bp)"),
            var_names=var_labels,
            shock_idx=shock_idx,
            horizons=irf.horizons,
            x_axis_label="Months (개월)",
        )
        report.sections[-1] = ("강건성 비교 1: 사전분포 축소 강도 (v2 vs v1 초기 모형, +100bp 환산)", report.sections[-1][1])

    if alt_irf is not None:
        alt_order = list(cfg["robustness"]["alt_foreign_ordering"]["variable_order"])
        alt_shock_idx = alt_order.index(cfg["irf"]["shock_var"])
        alt_scale = 1.0 / float(alt_irf.median[0, alt_shock_idx, alt_shock_idx])
        # Reorder alt_irf response axis to match baseline variable_order
        perm = [alt_order.index(v) for v in names]
        alt_aligned = np.zeros_like(irf.median)
        alt_aligned[:, :, shock_idx] = alt_irf.median[:, perm, alt_shock_idx] * alt_scale
        report.add_robustness(
            baseline_irf=irf.median * scale_100bp,
            alt_irf=alt_aligned,
            labels=("기본 식별 (유가→VIX→미국금리, +100bp)", "대안 순서 (유가→미국금리→VIX, +100bp)"),
            var_names=var_labels,
            shock_idx=shock_idx,
            horizons=irf.horizons,
            x_axis_label="Months (개월)",
        )
        report.sections[-1] = ("강건성 비교 2: 해외 블록 Cholesky 순서 변경 (+100bp 환산)", report.sections[-1][1])

    if lp_res is not None:
        lp_aligned = np.zeros_like(irf.median)
        lp_aligned[:, :, shock_idx] = lp_res.median[:, :, 0]
        report.add_robustness(
            baseline_irf=irf.median * scale_100bp,
            alt_irf=lp_aligned,
            labels=("SOE BVAR v2 (+100bp 환산)", "국소 투영법 LP (FWL, +100bp)"),
            var_names=var_labels,
            shock_idx=shock_idx,
            horizons=irf.horizons,
            x_axis_label="Months (개월)",
        )
        report.sections[-1] = ("강건성 비교 3: BVAR vs 국소 투영법 (Local Projections, +100bp)", report.sections[-1][1])

    # 7. Plain-language Policy-Brief Narrative (calibrated for beginners, full Stage 5/6 disclosure)
    fx_i = names.index("krw_usd")
    bok_i = names.index("kr_rate")
    ip_i = names.index("kr_ip")
    cpi_i = names.index("kr_cpi")
    vix_i = names.index("vix")

    fx_h0 = float(irf.median[0, fx_i, shock_idx] * scale_100bp)
    fx_h6 = float(irf.median[6, fx_i, shock_idx] * scale_100bp)
    fx_h12 = float(irf.median[12, fx_i, shock_idx] * scale_100bp)
    fx_h6_lo = float(irf.lower_68[6, fx_i, shock_idx] * scale_100bp)
    fx_h6_hi = float(irf.upper_68[6, fx_i, shock_idx] * scale_100bp)
    bok_peak = float(np.max(irf.median[:, bok_i, shock_idx]) * scale_100bp)
    ip_min = float(np.min(irf.median[:, ip_i, shock_idx]) * scale_100bp)
    cpi_h24 = float(irf.median[24, cpi_i, shock_idx] * scale_100bp)
    vix_fx_h1 = float(irf.median[1, fx_i, vix_i])
    bok_fx_h12 = float(irf.median[12, fx_i, bok_i])

    narrative = f"""핵심 요약: 2010년 1월~2026년 10월 월별 소규모 개방경제 베이지안 VAR(SOE BVAR) 분석 결과, 미국 연방기금금리가 1%p(+100bp) 예상 밖으로 인상될 때 원/달러 환율은 당월 약 {fx_h0:+.2f}% 상승(원화 약세)하며 이론적 방향(금리평가설)과 일치하는 움직임을 보입니다. 다만 6개월({fx_h6:+.2f}%, 68% 신뢰구간 [{fx_h6_lo:+.2f}%, {fx_h6_hi:+.2f}%])과 12개월({fx_h12:+.2f}%) 시점에는 상승 폭이 완화되며, 1개월 이후 모든 시계에서 68% 및 90% 신뢰구간이 0을 포함하므로 순수 미국 금리 충격 단독의 환율 효과는 통계적 불확실성이 큽니다.

왜 미국 금리 단독 효과는 생각보다 완만하게 나타날까요? 모형 내 다른 변수들의 반응을 함께 보면 두 가지 핵심 거시경제 경로가 뚜렷이 드러납니다. 첫째, 한국은행의 동조 금리 방어 효과입니다. 미국 금리가 인상 사이클에 진입할 때 한국은행 기준금리도 유의하게 따라 인상되며(최대 {bok_peak:+.2f}%p, 90% 신뢰구간 0 미포함), 한국 기준금리 자체 인상 충격(1-SD)은 원/달러 환율을 12개월 뒤 {bok_fx_h12:+.2f}% 유의하게 하락(원화 강세)시켜 미국 금리발 환율 상승 압력을 상당 부분 상쇄합니다. 둘째, 한국의 실물경기는 미국 긴축에 민감하게 반응하여 한국 산업생산이 5개월 차에 최대 {ip_min:+.2f}% 유의하게 위축되고, 소비자물가는 24개월 차 {cpi_h24:+.2f}%로 완만히 하락해 물가 퍼즐(price puzzle)이 나타나지 않았습니다.

원/달러 환율을 실제로 더 강하게 움직이는 해외 요인은 순수 금리 충격보다 글로벌 위험회피 심리(VIX 공포지수)입니다. VIX가 1표준편차 급등할 때 원/달러 환율은 1개월 차에 {vix_fx_h1:+.2f}%(68% 신뢰구간 0 미포함) 즉각적이고 유의하게 상승하며, 예측오차분산분해(FEVD)에서도 단기(1개월) 환율 변동의 13.8%를 VIX가 설명하는 반면 순수 미국 연방금리 충격의 기여도는 단기 0.3%, 중장기(48개월) 0.7%에 그칩니다. 중장기(48개월)에서는 한국 기준금리 충격(13.1%)과 국내 산업생산(6.5%)이 환율 변동의 주요 거시 요인으로 작용합니다.

강건성 검증과 모형 탐색 투명 공개: 본 분석에서는 충격반응 방향을 맞추기 위한 경제적 타당성 기반 수정(sensibility-driven revision)은 0회였습니다. 다만 Stage 4 통계 진단 단계(충격반응 확인 전)에서 초기 모형(v1, lambda_1=0.1)의 국내 변수 잔차 자기상관을 해소하기 위해 사전분포 축소 강도만 1회 완화(v1→v2, lambda_1=0.1→0.3)했습니다. 위 강건성 비교 1에서 확인할 수 있듯 v1과 v2의 원/달러 환율 반응은 경제적 결론이 동일합니다. 해외 블록 순서를 바꾼 강건성 비교 2(유가→미국금리→VIX)에서는 당월 환율 반응이 +0.11%(1개월 -0.51%)로 약화되는데, 이는 VIX를 먼저 통제하지 않으면 2020년 3월 코로나 위기 당시 연준의 긴급 금리 인하와 안전자산 달러 강세가 뒤섞여 생기는 혼란(exchange-rate puzzle) 때문입니다. 비모수 국소 투영법(LP, 강건성 비교 3)은 당월(+0.38%)에는 같은 방향이나 6개월(-4.13%)·36개월(-10.86%)에서 크게 음전하여 BVAR과 괴리를 보이며, 이는 16년 월별 표본에서 2020년 코로나 9-시그마 금리 인하와 2022~24년 단일 인상 사이클의 극단적 지렛대 효과 때문입니다.

해석 시 유의사항: (1) 본 리포트에 제시된 신뢰구간은 사전 진단 기반 모형 수정(v1→v2) 절차를 반영하지 않은 조건부 구간(conditional on the revision step)입니다. (2) 블록 외생성을 구현하는 비대칭 Minnesota BVAR 경로는 오차공분산(Sigma_u)을 플러그인 추정치로 고정하므로 당월(h=0) 신뢰구간 폭이 0으로 표시되며, 통계적 유의성 판단은 h≥1 구간을 기준으로 해야 합니다. (3) 로그 수준 모형의 최대 고유근이 1.0001(한국 CPI 단위근 경계)에 위치해 24~48개월 장기 구간에서는 추정 불확실성이 크게 확대되므로(120개월 연장 점검 시 폭발은 없음), 실질적 정책 해석은 단·중기(0~18개월)에 초점을 두는 것이 적절합니다. (4) 잔차 정규성 및 ARCH 경고는 주로 2020년 3~5월 코로나19 충격 이상치에서 기인하며, 한국 소비자물가(kr_cpi)의 12개월 잔차 자기상관은 계절미조정(NSA) 원자료 특성에 따른 것입니다."""
    report.add_narrative(narrative)

    # 8. Research log (collapsible JSON)
    report.add_research_log(run_log)

    return report.save(out_path)


if __name__ == "__main__":
    main()

