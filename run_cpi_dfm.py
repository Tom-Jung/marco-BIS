import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scripts.lib.dfm import DFMSpec, fit_dfm_bayesian

def assert_gates(gate_names=("01_data.json", "02_spec.json"), gate_dir="outputs/gates"):
    base = Path(gate_dir)
    for name in gate_names:
        p = base / name
        if not p.exists():
            raise RuntimeError(f"게이트 파일 누락: {p}")
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("status") not in {"approved", "override"}:
            raise RuntimeError(f"{name} 미승인 (status={data.get('status')}). 먼저 검토 후 승인하세요.")

# 0. 계량경제학 게이트 점검
assert_gates(gate_names=("01_data.json", "02_spec.json"), gate_dir="outputs/gates")

# 1. 전처리된 ECOS CPI 로드 (2000-01 이후: 39개 전 품목 결측 0)
panel = pd.read_csv("data/ecos_cpi/dataset.csv", index_col="date", parse_dates=True)
meta = pd.read_csv("data/ecos_cpi/metadata.csv").set_index("코드(계정항목)")

# 2. 정상성 변환: 전월비 로그차분(%)
mom = np.log(panel.loc["2000-01":]).diff().dropna() * 100

# 3. 베이지안 DFM 설정 및 추정 (Option A: r=2, p=1, standardize=True, n_iter=2000, burn_in=1000, thin=2)
spec = DFMSpec(n_factors=2, standardize=True)
res = fit_dfm_bayesian(
    data=mom,
    spec=spec,
    n_iter=2000,
    burn_in=1000,
    thin=2,
    seed=42,
    verbose=True,
)

# 4. 결과 저장 폴더
out_dir = Path("outputs/ecos_cpi_dfm")
out_dir.mkdir(parents=True, exist_ok=True)

# 5. 공통요인(Factor) 추출 및 저장
factors = pd.DataFrame(
    res.factor_path_posterior_mean,
    index=mom.index,
    columns=[f"Factor_{i+1}" for i in range(spec.n_factors)],
)
factors.to_csv(out_dir / "factors.csv")

# 6. 품목별 적재량(Loadings) + 품목명·가중치 결합
loadings = pd.DataFrame(
    res.loadings_posterior_mean,
    index=res.variable_names,
    columns=[f"Factor_{i+1}" for i in range(spec.n_factors)],
)
loadings = meta.join(loadings, how="right")
loadings.to_csv(out_dir / "loadings.csv", encoding="utf-8-sig")

# 7. 공통성분(Common component) 저장 (제공 시)
if res.common_component_posterior_mean is not None:
    common = pd.DataFrame(
        res.common_component_posterior_mean,
        index=mom.index,
        columns=res.variable_names,
    )
    common.to_csv(out_dir / "common_component.csv")

# 8. 터미널 요약 출력
print("\n=== Factor AR 계수 (posterior mean) ===")
print(np.round(res.factor_AR_posterior_mean, 4))

print("\n=== 최근 6개월 공통요인 ===")
print(factors.tail(6).round(3))

print("\n=== Factor_1 적재량 상위 10개 품목 (절댓값 기준) ===")
top10_f1 = loadings.reindex(loadings["Factor_1"].abs().sort_values(ascending=False).index).head(10)
print(top10_f1[["계정항목", "가중치", "Factor_1", "Factor_2"]].round(3))

print("\n=== Factor_2 적재량 상위 10개 품목 (절댓값 기준) ===")
top10_f2 = loadings.reindex(loadings["Factor_2"].abs().sort_values(ascending=False).index).head(10)
print(top10_f2[["계정항목", "가중치", "Factor_1", "Factor_2"]].round(3))

# --- Gate 3 사전 진단 계산 ---
print("\n" + "="*50)
print("=== [Gate 3 사전 진단 지표] ===")
print("="*50)

# (1) 안정성 검정 (Spectral Radius of Factor VAR(1))
phi_mean = res.factor_AR_posterior_mean
eigvals = np.linalg.eigvals(phi_mean)
max_eig = float(np.max(np.abs(eigvals)))
print(f"1. 안정성: Factor AR(1) 고유값 = {np.round(eigvals, 4)}, 최대 고유값 절댓값 = {max_eig:.4f}")
print(f"   -> 안정성 판정: {'PASS (Stationary, |lambda| < 1)' if max_eig < 1.0 else 'FAIL (Non-stationary)'}")

# (2) MCMC 수렴성 (Geweke z-score on time-averaged factors)
if res.factor_path_draws is not None:
    draws_f = res.factor_path_draws.mean(axis=1) # (n_draws, r)
    n_draws = draws_f.shape[0]
    n_first = int(0.1 * n_draws)
    n_last = int(0.5 * n_draws)
    first_part = draws_f[:n_first]
    last_part = draws_f[-n_last:]
    mean_diff = first_part.mean(axis=0) - last_part.mean(axis=0)
    var_diff = first_part.var(axis=0, ddof=1) / n_first + last_part.var(axis=0, ddof=1) / n_last
    geweke_z = mean_diff / np.sqrt(np.maximum(var_diff, 1e-10))
    print(f"2. 수렴성: 저장된 유효 드로우 수 = {res.metadata.get('n_draws_stored')}")
    for i, z in enumerate(geweke_z):
        print(f"   Factor_{i+1} Geweke z = {z:.3f} (|z| < 1.96: {'PASS' if abs(z) < 1.96 else 'WARNING'})")

# (3) 요인 적재량의 계절성 혼입 점검
# 계절 민감 품목 vs 기저/서비스 품목 적재량 비교
loadings_clean = loadings.copy()
loadings_clean["계정항목_clean"] = loadings_clean["계정항목"].str.strip()
seasonal_candidates = ["식료품", "의류", "신발", "단체여행", "전기, 가스 및 기타연료"]
core_candidates = ["음식 서비스", "주택임차료", "기타교육", "외래환자 서비스", "미용용품 및 미용 서비스"]

print("\n3. 계절 민감 품목 적재량:")
s_sub = loadings_clean[loadings_clean["계정항목_clean"].isin(seasonal_candidates)]
print(s_sub[["계정항목_clean", "가중치", "Factor_1", "Factor_2"]].to_string())

print("\n4. 기저 서비스 품목 적재량:")
c_sub = loadings_clean[loadings_clean["계정항목_clean"].isin(core_candidates)]
print(c_sub[["계정항목_clean", "가중치", "Factor_1", "Factor_2"]].to_string())

# 9. 그래프 저장
ax = factors.plot(figsize=(11, 4.5), title="Korea CPI Common Factors (Bayesian DFM, MoM %)")
ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
ax.set_ylabel("Standardized Factor")
plt.tight_layout()
plt.savefig(out_dir / "factors.png", dpi=150)
print(f"\n저장 완료: {out_dir}")