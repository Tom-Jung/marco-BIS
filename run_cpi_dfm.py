from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scripts.lib.dfm import DFMSpec, fit_dfm_bayesian

# 1. 전처리된 ECOS CPI 로드 (2000-01 이후: 39개 전 품목 결측 0)
panel = pd.read_csv("data/ecos_cpi/dataset.csv", index_col="date", parse_dates=True)
meta = pd.read_csv("data/ecos_cpi/metadata.csv").set_index("코드(계정항목)")

# 2. 정상성 변환: 전월비 로그차분(%)
mom = np.log(panel.loc["2000-01":]).diff().dropna() * 100

# 3. 베이지안 DFM 설정 및 추정 (표준화 내장)
spec = DFMSpec(n_factors=2, standardize=True)
res = fit_dfm_bayesian(
    data=mom,
    spec=spec,
    n_iter=500,
    burn_in=100,
    thin=1,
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
top10 = loadings.reindex(loadings["Factor_1"].abs().sort_values(ascending=False).index).head(10)
print(top10[["계정항목", "가중치", "Factor_1", "Factor_2"]].round(3))

# 9. 그래프 저장
ax = factors.plot(figsize=(11, 4.5), title="Korea CPI Common Factors (Bayesian DFM, MoM %)")
ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
ax.set_ylabel("Standardized Factor")
plt.tight_layout()
plt.savefig(out_dir / "factors.png", dpi=150)
print(f"\n저장 완료: {out_dir}")