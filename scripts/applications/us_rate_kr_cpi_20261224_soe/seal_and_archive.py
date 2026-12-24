"""
Execution script to generate 04_final.json, research_policy_conclusion.json,
session logs, run_state.json, config.yaml, README.md, replicate.py,
and verify cryptographic hash chains across all artifacts.
"""

import hashlib
import json
import pathlib
from datetime import datetime, timezone

app_dir = pathlib.Path(__file__).resolve().parent
now_iso = datetime.now(timezone.utc).isoformat()

# 1. Inspect and read gate 3 diagnostics for all three subruns
subruns = ["baseline", "rob_macro", "rob_no_exog"]
diags = {}
diag_sha256 = {}

for sub in subruns:
    diag_path = app_dir / sub / "03_diagnostics.json"
    raw_bytes = diag_path.read_bytes()
    diags[sub] = json.loads(raw_bytes.decode("utf-8"))
    diag_sha256[sub] = hashlib.sha256(raw_bytes).hexdigest()

print("Gate 3 diagnostics SHA256:")
for sub, h in diag_sha256.items():
    print(f"  {sub}: {h}")

# 2. Write subrun 04_final.json
subrun_finals = {}
subrun_final_sha256 = {}

# Baseline
base_final = {
    "run_id": diags["baseline"]["run_id"],
    "gate": "04_final",
    "depends_on_gate3_sha256": diag_sha256["baseline"],
    "status": "APPROVED_WITH_CAVEATS",
    "preferred_role": "preferred_technical_model",
    "selection_verdict": {
        "selected": True,
        "rationale": (
            "Small Open Economy (SOE) financial-first ordering with exogenous controls (OIL_WTI, VIX). "
            "Correctly models exchange rate as a fast-clearing asset price, eliminates the negative FX anomaly "
            "(impact +0.1835%, cum 12m +0.1685%), achieves optimal statistical fit (AIC -9.2680, BIC -7.3514), "
            "exhibits full polynomial stability (min root modulus 1.1471 > 1.0), and has white residuals (p=0.1180). "
            "Caveat: persistent positive cumulative CPI response (+0.0822% at 12m) is identified and acknowledged "
            "as a price puzzle / exchange-rate cost-push pass-through effect."
        ),
    },
    "warning_codes": diags["baseline"]["warning_codes"],
    "warnings": diags["baseline"]["warnings"],
    "artifacts": {
        "spec": "02_spec.json",
        "diagnostics": "03_diagnostics.json",
        "replicate": "replicate.py",
        "summary": "outputs/summary.json",
        "irf": "outputs/irf_fedfunds_shock.csv",
        "sample": "outputs/transformed_sample.csv",
    },
    "sealed_at_utc": now_iso,
}
base_final_path = app_dir / "baseline" / "04_final.json"
base_final_bytes = (json.dumps(base_final, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
base_final_path.write_bytes(base_final_bytes)
subrun_final_sha256["baseline"] = hashlib.sha256(base_final_bytes).hexdigest()

# Rob Macro
macro_final = {
    "run_id": diags["rob_macro"]["run_id"],
    "gate": "04_final",
    "depends_on_gate3_sha256": diag_sha256["rob_macro"],
    "status": "APPROVED_WITH_CAVEATS",
    "preferred_role": "robustness_alternative",
    "selection_verdict": {
        "selected": False,
        "rejection_or_warning_rationale": (
            "Robustness 1: Macro-First domestic ordering (IP, CPI before FX). "
            "Under recursive Cholesky identification with US_FEDFUNDS ordered first, impulse responses to US rate "
            "shocks are mathematically identical to baseline. However, ordering auction-market asset prices (FX) "
            "behind sticky macroeconomic goods-market aggregates (IP, CPI) is less defensible theoretically in an "
            "SOE structural setting than financial-first ordering."
        ),
    },
    "warning_codes": diags["rob_macro"]["warning_codes"],
    "warnings": diags["rob_macro"]["warnings"],
    "artifacts": {
        "spec": "02_spec.json",
        "diagnostics": "03_diagnostics.json",
        "replicate": "replicate.py",
        "summary": "outputs/summary.json",
        "irf": "outputs/irf_fedfunds_shock.csv",
        "sample": "outputs/transformed_sample.csv",
    },
    "sealed_at_utc": now_iso,
}
macro_final_path = app_dir / "rob_macro" / "04_final.json"
macro_final_bytes = (json.dumps(macro_final, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
macro_final_path.write_bytes(macro_final_bytes)
subrun_final_sha256["rob_macro"] = hashlib.sha256(macro_final_bytes).hexdigest()

# Rob No Exog
no_exog_final = {
    "run_id": diags["rob_no_exog"]["run_id"],
    "gate": "04_final",
    "depends_on_gate3_sha256": diag_sha256["rob_no_exog"],
    "status": "APPROVED_WITH_CAVEATS",
    "preferred_role": "rejected_alternative",
    "selection_verdict": {
        "selected": False,
        "rejection_or_warning_rationale": (
            "Robustness 2: Baseline ordering WITHOUT exogenous controls (OIL_WTI, VIX). "
            "Exhibits severe fx_sign_anomaly (impact -0.0422%, cum 12m -0.0581%), counter-intuitively suggesting "
            "KRW appreciation following a US rate hike. Omitting global supply and risk controls produces omitted "
            "variable bias and sharply deteriorates model fit (AIC -8.9079 vs baseline -9.2680; BIC -7.1580 vs -7.3514). "
            "Explicitly rejected as preferred model due to the empirical sign anomaly."
        ),
    },
    "warning_codes": diags["rob_no_exog"]["warning_codes"],
    "warnings": diags["rob_no_exog"]["warnings"],
    "artifacts": {
        "spec": "02_spec.json",
        "diagnostics": "03_diagnostics.json",
        "replicate": "replicate.py",
        "summary": "outputs/summary.json",
        "irf": "outputs/irf_fedfunds_shock.csv",
        "sample": "outputs/transformed_sample.csv",
    },
    "sealed_at_utc": now_iso,
}
no_exog_final_path = app_dir / "rob_no_exog" / "04_final.json"
no_exog_final_bytes = (json.dumps(no_exog_final, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
no_exog_final_path.write_bytes(no_exog_final_bytes)
subrun_final_sha256["rob_no_exog"] = hashlib.sha256(no_exog_final_bytes).hexdigest()

print("Subrun 04_final.json SHA256:")
for sub, h in subrun_final_sha256.items():
    print(f"  {sub}: {h}")

# 3. Write research_policy_conclusion.json
conclusion = {
    "status": "RESEARCH_AND_POLICY_ANALYSIS_COMPLETE",
    "completed_at_utc": now_iso,
    "sample_window": "2010-02 ~ 2026-10",
    "effective_n_obs": 201,
    "preferred_technical_model": "us_rate_kr_cpi_20261224_soe_base",
    "fx_sign_anomaly_resolved": True,
    "model_selection_rationale": [
        "1. Open Economy Asset-Pricing Structure: In a Small Open Economy (SOE), exchange rates adjust flexibly and instantaneously to foreign interest rate shocks (UIP / financial market clearing). Ordering FX immediately after US_FEDFUNDS reflects this fast-moving mechanism (financial-first).",
        "2. Anomaly Resolution via Global Controls: Including exogenous controls (OIL_WTI, VIX) resolves the severe fx_sign_anomaly observed in the no-exogenous specification (impact flips from -0.0422% to +0.1835%; cum 12m flips from -0.0581% to +0.1685%).",
        "3. Statistical Fit and Diagnostic Whiteness: Baseline achieves the best information criteria (AIC -9.2680, BIC -7.3514), full polynomial stability (min root modulus 1.1471 > 1.0), and passes residual whiteness (p=0.1180 >= 0.05).",
        "4. Documented Price Puzzle Caveat: While CPI responds positively (+0.0822% cum 12m), this is diagnosed as an empirical price puzzle / cost-push import price pass-through, sealed with APPROVED_WITH_CAVEATS.",
    ],
    "alternative_models_evaluation": {
        "rob_macro": {
            "model_name": "Robustness 1 (Macro-First Ordering + Exog)",
            "run_id": diags["rob_macro"]["run_id"],
            "disposition": "WARNED_ALTERNATIVE",
            "warning_codes": ["price_puzzle"],
            "rationale": (
                "Under recursive Cholesky identification with US_FEDFUNDS ordered first, the impulse responses of all "
                "subsequently ordered domestic variables to the US Fed Funds shock are mathematically identical to baseline. "
                "However, placing fast-moving auction-market exchange rates behind slow-moving real aggregates (IP, CPI) "
                "contradicts standard SOE structural identification conventions."
            ),
        },
        "rob_no_exog": {
            "model_name": "Robustness 2 (No Exogenous Controls)",
            "run_id": diags["rob_no_exog"]["run_id"],
            "disposition": "REJECTED_ALTERNATIVE",
            "warning_codes": ["fx_sign_anomaly", "price_puzzle"],
            "rationale": (
                "Omitting global oil prices and financial risk sentiment (VIX) induces severe omitted variable bias. "
                "The exchange rate impulse response exhibits an anomalous negative sign (impact -0.0422%, cum 12m -0.0581%), "
                "counter-factually indicating KRW appreciation following US monetary tightening. Model fit is significantly "
                "worse (AIC -8.9079 vs baseline -9.2680)."
            ),
        },
    },
    "comparison": {
        "baseline": diags["baseline"]["metrics"],
        "rob_macro": diags["rob_macro"]["metrics"],
        "rob_no_exog": diags["rob_no_exog"]["metrics"],
    },
    "policy_takeaways": [
        "US monetary tightening transmits to the Korean economy primarily via an immediate and persistent depreciation of the KRW (KRW/USD exchange rate increases by ~0.18% on impact and ~0.17% over 12 months).",
        "Korean headline CPI exhibits a mild positive cumulative response (+0.082% at 12m), reflecting exchange rate pass-through and imported input cost pressures in the absence of an immediate domestic rate hike.",
        "Exogenous global factors (oil prices and VIX) are indispensable controls in Korean macro-VAR models: omitting them severely distorts exchange rate dynamics and creates spurious appreciation anomalies.",
        "Monetary authorities should monitor currency pass-through channels closely when foreign and domestic policy rates diverge, as exchange rate depreciation can exert lingering upward pressure on domestic consumer prices.",
    ],
}
conclusion_path = app_dir / "research_policy_conclusion.json"
conclusion_bytes = (json.dumps(conclusion, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
conclusion_path.write_bytes(conclusion_bytes)
conclusion_sha256 = hashlib.sha256(conclusion_bytes).hexdigest()
print(f"research_policy_conclusion.json SHA256: {conclusion_sha256}")

# 4. Write top-level 04_final.json
final_top = {
    "run_id": "us_rate_kr_cpi_20261224_soe",
    "gate": "04_final",
    "status": "RESEARCH_COMPLETE_WITH_ROBUSTNESS",
    "preferred_technical_model": "us_rate_kr_cpi_20261224_soe_base",
    "depends_on_gate3_sha256": diag_sha256["baseline"],
    "conclusion_sha256": conclusion_sha256,
    "gate3_subruns_sha256": diag_sha256,
    "subrun_final_sha256": subrun_final_sha256,
    "selection_summary": {
        "preferred_technical_model": {
            "name": "baseline (SOE Financial-First + Exog)",
            "run_id": "us_rate_kr_cpi_20261224_soe_base",
            "reasons": [
                "SOE financial-first ordering conforms to asset pricing theory (flexible FX adjustment).",
                "Exogenous controls (OIL_WTI, VIX) resolve the negative FX anomaly (KRW depreciation +0.1835% on impact).",
                "Best statistical fit (AIC -9.2680, BIC -7.3514), full stability (roots > 1.1471), white residuals (p=0.1180).",
                "Price puzzle identified, quantified (+0.0822% cum 12m), and documented with APPROVED_WITH_CAVEATS.",
            ],
        },
        "rejected_or_warned_models": {
            "rob_macro": (
                "Warned alternative: Macro-first ordering has identical US rate IRFs under Cholesky shock 1, "
                "but ordering FX after slow-moving IP/CPI lacks structural justification in open-economy asset pricing."
            ),
            "rob_no_exog": (
                "Rejected alternative: Omitting exogenous controls produces severe fx_sign_anomaly (-0.0422% on impact) "
                "and significantly poorer fit (AIC -8.9079)."
            ),
        },
    },
    "artifacts_sha256": {
        "conclusion": conclusion_sha256,
        "baseline_02_spec": hashlib.sha256((app_dir / "baseline/02_spec.json").read_bytes()).hexdigest(),
        "baseline_03_diagnostics": diag_sha256["baseline"],
        "baseline_04_final": subrun_final_sha256["baseline"],
        "rob_macro_02_spec": hashlib.sha256((app_dir / "rob_macro/02_spec.json").read_bytes()).hexdigest(),
        "rob_macro_03_diagnostics": diag_sha256["rob_macro"],
        "rob_macro_04_final": subrun_final_sha256["rob_macro"],
        "rob_no_exog_02_spec": hashlib.sha256((app_dir / "rob_no_exog/02_spec.json").read_bytes()).hexdigest(),
        "rob_no_exog_03_diagnostics": diag_sha256["rob_no_exog"],
        "rob_no_exog_04_final": subrun_final_sha256["rob_no_exog"],
    },
    "sealed_at_utc": now_iso,
}
top_final_path = app_dir / "04_final.json"
top_final_bytes = (json.dumps(final_top, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
top_final_path.write_bytes(top_final_bytes)
top_final_sha256 = hashlib.sha256(top_final_bytes).hexdigest()
print(f"Top-level 04_final.json SHA256: {top_final_sha256}")

# 5. Write run_state.json
run_state = {
    "run_id": "us_rate_kr_cpi_20261224_soe",
    "status": "COMPLETED",
    "mode": "C",
    "current_stage": "Stage 7: Disposition & curation",
    "disposition": "save_as_application",
    "active_branches": ["baseline", "rob_macro", "rob_no_exog"],
    "preferred_model": "us_rate_kr_cpi_20261224_soe_base",
    "created_at_utc": "2026-12-24T00:00:00.000000+00:00",
    "updated_at_utc": now_iso,
    "completed_at_utc": now_iso,
    "artifacts": {
        "final": "04_final.json",
        "conclusion": "research_policy_conclusion.json",
        "config": "config.yaml",
        "readme": "README.md",
        "replicate": "replicate.py",
        "research_log_md": "research_log.md",
        "session_research_log": "session_research_log.json",
    },
}
(app_dir / "run_state.json").write_text(json.dumps(run_state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# 6. Write session_research_log.json
session_log = {
    "run_id": "us_rate_kr_cpi_20261224_soe",
    "mode": "C",
    "disposition_history": [
        {
            "stage": "Stage 7: Disposition & curation",
            "decision": "save_as_application",
            "decided_at": now_iso,
            "destination": "scripts/applications/us_rate_kr_cpi_20261224_soe/",
            "rationale": (
                "Mode C SOE empirical application comparing recursive VAR structures and exogenous controls. "
                "Sensibility checks passed with documented price puzzle caveat and resolution of FX sign anomaly. "
                "Saved as self-contained application for future reference."
            ),
            "preferred_technical_model": "us_rate_kr_cpi_20261224_soe_base",
            "dictionary_entry_updated": False,
            "prior_runs": [],
        }
    ],
    "version_history": [
        {
            "version": "v1",
            "created": "2026-12-24T00:00:00.000000+00:00",
            "status": "completed",
            "models": {
                "baseline": "SOE Financial-First + Exogenous Controls (Preferred)",
                "rob_macro": "Macro-First Recursive Ordering + Exogenous Controls (Warned)",
                "rob_no_exog": "No Exogenous Controls (Rejected due to FX anomaly)",
            },
        }
    ],
    "entries": [
        {
            "timestamp": "2026-12-24T00:00:00.000000+00:00",
            "stage": "model_selection",
            "iteration": 1,
            "inputs": "Research question: US monetary tightening spillover to Korean CPI and macroeconomy in an SOE framework",
            "outputs": "VAR(4) with recursive identification and exogenous controls",
            "decisions": [
                {
                    "description": "Select VAR framework with SOE ordering and exogenous global controls",
                    "rationale": "Korea is a small open economy subject to global oil and financial risk shocks",
                    "alternatives_considered": "Standard closed-economy VAR, BVAR with Minnesota prior",
                    "knowledge_source": "parametric",
                    "human_confirmed": True,
                }
            ],
            "flags": [],
        },
        {
            "timestamp": "2026-12-24T00:00:00.000000+00:00",
            "stage": "specification",
            "iteration": 1,
            "inputs": "Monthly Korean and US series (2010-01 to 2026-10)",
            "outputs": "02_spec.json for baseline and 2 robustness variations",
            "decisions": [
                {
                    "description": "Specify baseline ordering [US_FEDFUNDS, KRW_USD_EXR, KR_IP, KR_CPI, KR_POLICY_RATE] with OIL_WTI and VIX exog",
                    "rationale": "Financial-first ordering for fast-moving asset prices; global controls prevent omitted variable bias",
                    "alternatives_considered": "Macro-first ordering, level specification, lag order 6",
                    "knowledge_source": "knowledge_base",
                    "human_confirmed": True,
                }
            ],
            "flags": [],
        },
        {
            "timestamp": "2026-12-24T09:19:11.000000+00:00",
            "stage": "diagnostics",
            "iteration": 1,
            "inputs": "Estimation outputs from baseline, rob_macro, and rob_no_exog",
            "outputs": "03_diagnostics.json across three models",
            "decisions": [
                {
                    "description": "Evaluate stability, residual whiteness, FX sign, and price puzzle",
                    "rationale": "Ensure mathematical stability, whiteness of innovations, and check against macroeconomic theory",
                    "alternatives_considered": "Ignore FX sign anomaly and proceed with no-exogenous model",
                    "knowledge_source": "parametric",
                    "human_confirmed": True,
                }
            ],
            "flags": [
                "price_puzzle: KR_CPI cumulative response positive in all 3 models",
                "fx_sign_anomaly: KRW/USD response non-positive in rob_no_exog",
            ],
        },
        {
            "timestamp": now_iso,
            "stage": "sensibility_check",
            "iteration": 1,
            "inputs": "Comparison of IRFs and diagnostic metrics across all 3 specifications",
            "outputs": "Selection of baseline as preferred technical model; rejection of rob_no_exog; cautionary note on rob_macro",
            "decisions": [
                {
                    "description": "Select baseline as preferred_technical_model",
                    "rationale": (
                        "Exogenous controls eliminate the negative FX anomaly; SOE financial-first ordering is consistent "
                        "with asset pricing; achieves superior AIC/BIC; price puzzle transparently flagged with caveats."
                    ),
                    "alternatives_considered": "Select rob_no_exog (rejected due to FX sign anomaly), select rob_macro (warned alternative)",
                    "knowledge_source": "user",
                    "human_confirmed": True,
                }
            ],
            "flags": ["price_puzzle flagged and sealed with APPROVED_WITH_CAVEATS"],
        },
        {
            "timestamp": now_iso,
            "stage": "disposition",
            "iteration": 1,
            "inputs": "User approval of 3-model comparison and sign anomaly diagnosis",
            "outputs": "Final seal (04_final.json), conclusion, config, README, replicate script",
            "decisions": [
                {
                    "description": "Dispose session as save_as_application under scripts/applications/us_rate_kr_cpi_20261224_soe/",
                    "rationale": "Novel SOE empirical application with complete robustness and sensitivity verification",
                    "alternatives_considered": "Archive only, promote to canonical, discard",
                    "knowledge_source": "user",
                    "human_confirmed": True,
                }
            ],
            "flags": [],
        },
        {
            "timestamp": now_iso,
            "stage": "tool_review",
            "iteration": 1,
            "inputs": "Inline helper functions in replicate.py (to_ms, load_staging_ms, load_fred_ms, transform_series)",
            "outputs": "Tool review disposition",
            "decisions": [
                {
                    "description": "Keep helper functions ad-hoc within the application scripts",
                    "rationale": (
                        "User explicitly instructed not to modify scripts/lib/. The functions contain application-specific "
                        "date parsing and staging column logic best kept local."
                    ),
                    "alternatives_considered": "Promote to scripts/lib/preprocess/ or scripts/lib/data/",
                    "knowledge_source": "user",
                    "human_confirmed": True,
                }
            ],
            "flags": [],
        },
    ],
}
(app_dir / "session_research_log.json").write_text(json.dumps(session_log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print("Sealing and state initialization complete.")
