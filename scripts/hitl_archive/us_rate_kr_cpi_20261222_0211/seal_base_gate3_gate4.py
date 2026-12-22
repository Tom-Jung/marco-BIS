import hashlib, json, pathlib
from datetime import datetime, timezone

base_dir = pathlib.Path("outputs/hitl_runs/us_rate_kr_cpi_20261222_0211")
diag_path = base_dir / "03_diagnostics.json"
diag = json.loads(diag_path.read_text(encoding="utf-8"))

diag["warning_codes"] = ["fx_sign_anomaly", "rate_persistence_high"]
diag["warnings"] = [
    "fx_sign_anomaly: resp_KRW_USD_EXR is negative at step 0 (-0.055), step 1 (-0.120), and cum12 (-0.117)",
    "rate_persistence_high: US_FEDFUNDS and KR_POLICY_RATE in level show delayed 12m peak and tail/init > 1.0 (min_root_modulus=1.020)",
]
diag["decision"] = "APPROVED_WITH_CAVEATS"
diag["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
diag_path.write_text(json.dumps(diag, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

final = {
    "run_id": diag["run_id"],
    "gate": "04_final",
    "depends_on_gate3_sha256": hashlib.sha256(diag_path.read_bytes()).hexdigest(),
    "status": "BASELINE_SEALED_WITH_CAVEATS",
    "artifacts": {
        "spec": "02_spec.json",
        "diagnostics": "03_diagnostics.json",
        "summary": "est_var/summary.json",
        "irf": "est_var/irf_fedfunds_shock.csv",
        "sample": "est_var/transformed_sample.csv",
    },
    "sealed_at_utc": datetime.now(timezone.utc).isoformat(),
}
(base_dir / "04_final.json").write_text(json.dumps(final, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Sealed baseline:", base_dir / "03_diagnostics.json", base_dir / "04_final.json")
