"""
Top-level replication and verification runner for:
us_rate_kr_cpi_20261224_soe (Small Open Economy VAR Application)

Runs baseline and robustness models, verifies cryptographic hash chains,
and prints the final empirical comparison.
"""

import hashlib
import json
import pathlib
import sys

APP_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Import subrun runners
from scripts.applications.us_rate_kr_cpi_20261224_soe.baseline.replicate import run as run_baseline
from scripts.applications.us_rate_kr_cpi_20261224_soe.rob_macro.replicate import run as run_rob_macro
from scripts.applications.us_rate_kr_cpi_20261224_soe.rob_no_exog.replicate import run as run_rob_no_exog


def verify_hash_chain() -> bool:
    print("\n--- Verifying Cryptographic Hash Chains ---")
    all_ok = True

    # 1. Gate 2 -> Gate 3 checks
    for sub in ["baseline", "rob_macro", "rob_no_exog"]:
        spec_p = APP_DIR / sub / "02_spec.json"
        diag_p = APP_DIR / sub / "03_diagnostics.json"
        final_p = APP_DIR / sub / "04_final.json"

        spec_hash = hashlib.sha256(spec_p.read_bytes()).hexdigest()
        diag = json.loads(diag_p.read_text(encoding="utf-8"))
        diag_hash = hashlib.sha256(diag_p.read_bytes()).hexdigest()

        gate2_match = diag.get("depends_on_gate2_sha256") == spec_hash
        print(f"[{sub}] Gate 2 spec -> Gate 3 diagnostics hash match: {gate2_match}")
        if not gate2_match:
            all_ok = False

        if final_p.exists():
            final = json.loads(final_p.read_text(encoding="utf-8"))
            gate3_match = final.get("depends_on_gate3_sha256") == diag_hash
            print(f"[{sub}] Gate 3 diagnostics -> Gate 4 final hash match: {gate3_match}")
            if not gate3_match:
                all_ok = False

    # 2. Gate 4 Top-level check
    top_final_p = APP_DIR / "04_final.json"
    conc_p = APP_DIR / "research_policy_conclusion.json"

    if top_final_p.exists() and conc_p.exists():
        top_final = json.loads(top_final_p.read_text(encoding="utf-8"))
        conc_hash = hashlib.sha256(conc_p.read_bytes()).hexdigest()
        conc_match = top_final.get("conclusion_sha256") == conc_hash
        print(f"[top] Conclusion document SHA256 match: {conc_match}")
        if not conc_match:
            all_ok = False

        base_diag_hash = hashlib.sha256((APP_DIR / "baseline/03_diagnostics.json").read_bytes()).hexdigest()
        base_match = top_final.get("depends_on_gate3_sha256") == base_diag_hash
        print(f"[top] Preferred model (baseline) Gate 3 hash match: {base_match}")
        if not base_match:
            all_ok = False

    return all_ok


def show_summary_and_verify():
    print("=" * 80)
    print("US RATE TIGHTENING SPILLOVER TO KOREAN CPI (SOE VAR)")
    print("Application: us_rate_kr_cpi_20261224_soe | Gate: 04_final Sealed")
    print("=" * 80)

    fmt = "{:<16} | {:<10} | {:<10} | {:<12} | {:<12} | {:<12}"
    print(fmt.format("Model", "AIC", "Min Root", "White p-val", "FX Step 0", "CPI Cum 12m"))
    print("-" * 84)

    for sub, label in [
        ("baseline", "Baseline (Pref)"),
        ("rob_macro", "Rob 1 (Macro)"),
        ("rob_no_exog", "Rob 2 (No Exog)"),
    ]:
        sum_p = APP_DIR / sub / "outputs" / "summary.json"
        if sum_p.exists():
            s = json.loads(sum_p.read_text(encoding="utf-8"))
            print(fmt.format(
                label,
                f"{s['aic']:.4f}",
                f"{s['min_root_modulus']:.4f}",
                f"{s['whiteness_pvalue']:.4f}",
                f"{s['fx_irf_step0']:+.4f}%",
                f"{s['cpi_cum_irf_12m']:+.4f}%"
            ))

    ok = verify_hash_chain()
    print("\nOverall Verification Status:", "SUCCESS (All Hash Chains Verified)" if ok else "FAILED")
    return ok


def replicate_all():
    print("=" * 70)
    print("Re-estimating: Baseline (SOE Financial-First + Exog)")
    print("=" * 70)
    b_sum, b_diag = run_baseline()

    print("\n" + "=" * 70)
    print("Re-estimating: Robustness 1 (Macro-First Ordering + Exog)")
    print("=" * 70)
    m_sum, m_diag = run_rob_macro()

    print("\n" + "=" * 70)
    print("Re-estimating: Robustness 2 (No Exogenous Controls)")
    print("=" * 70)
    n_sum, n_diag = run_rob_no_exog()

    ok = show_summary_and_verify()
    return ok


if __name__ == "__main__":
    if "--reestimate" in sys.argv:
        success = replicate_all()
    else:
        success = show_summary_and_verify()
    sys.exit(0 if success else 1)

