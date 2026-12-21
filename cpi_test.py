from pathlib import Path
import numpy as np
import pandas as pd

# 1. O_cpi_f.csv 로드
path = "data/staging/O_cpi_f.csv"
raw = pd.read_csv(path, encoding="utf-8-sig")

# 2. 날짜 열만 추출 후 전치 (행=날짜, 열=품목코드)
date_cols = [c for c in raw.columns if "/" in c]
panel = raw.set_index("코드(계정항목)")[date_cols].T
panel.index = pd.to_datetime(panel.index, format="%Y/%m")
panel.index.name = "date"
panel = panel.apply(pd.to_numeric, errors="coerce").sort_index()

# 3. MaRCo 표준 경로에 저장
out_dir = Path("data/ecos_cpi")
out_dir.mkdir(parents=True, exist_ok=True)
panel.to_csv(out_dir / "dataset.csv")
raw[["코드(계정항목)", "계정항목", "가중치"]].to_csv(out_dir / "metadata.csv", index=False)

# 4. 2000년 이후 전월비 로그차분(%) 확인
mom = np.log(panel.loc["2000-01":]).diff().dropna() * 100

print("정제 후 shape:", panel.shape)
print("기간:", panel.index.min().strftime("%Y-%m"), "~", panel.index.max().strftime("%Y-%m"))
print("2000년 이후 전월비(%) shape:", mom.shape, "/ 결측치:", int(mom.isna().sum().sum()))
print("\n최근 3개월 (상위 5개 품목):")
print(mom.iloc[-3:, :5].round(3))