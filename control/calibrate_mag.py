# calibrate_mag.py
# QMC5883L raw데이터로 Hard-iron + Soft-iron 보정 및 시각화

import numpy as np
import matplotlib
matplotlib.use("Agg")  
import matplotlib.pyplot as plt

RAW_CSV = "mag_raw.csv"

# 1. 데이터 로드 ----------------------------------------------------------------
print(f"[INFO] Loading data from {RAW_CSV} ...")
data = np.loadtxt(RAW_CSV, delimiter=",", skiprows=1)
t = data[:, 0]
mx_raw = data[:, 1]
my_raw = data[:, 2]

print(f"[INFO] {len(mx_raw)} samples loaded.")


# 2. Hard-iron 오프셋 계산 ------------------------------------------------------
Bx = 0.5 * (mx_raw.max() + mx_raw.min())
By = 0.5 * (my_raw.max() + my_raw.min())

print("\n[Hard-iron 보정]")
print(f"mx_min={mx_raw.min():.2f}, mx_max={mx_raw.max():.2f}, Bx={Bx:.2f}")
print(f"my_min={my_raw.min():.2f}, my_max={my_raw.max():.2f}, By={By:.2f}")

mx_h = mx_raw - Bx
my_h = my_raw - By


# 3. Soft-iron 보정 행렬 계산 -----------------------------
#   원리: 타원 분포의 공분산 Σ를 구하고,
#         Σ^(-1/2)를 곱하면 평균 0, 단위 원에 가까운 분포로 변환된다.
X_h = np.vstack((mx_h, my_h)).T  # shape: (N, 2)

# 공분산 행렬 (2x2). rowvar=False -> 열 방향이 변수(x,y)
cov = np.cov(X_h, rowvar=False)
print("\n[Soft-iron 보정]")
print("Covariance matrix Σ:")
print(cov)

# 고유값 분해: Σ = E Λ E^T
eigvals, eigvecs = np.linalg.eigh(cov)

print("\nEigenvalues (λ):", eigvals)
print("Eigenvectors (E):")
print(eigvecs)

# Λ^(-1/2)
Lambda_inv_sqrt = np.diag(1.0 / np.sqrt(eigvals))

# 보정행렬 W = E Λ^{-1/2} E^T
W = eigvecs @ Lambda_inv_sqrt @ eigvecs.T

print("\nWhitening / Soft-iron 보정 행렬 W = Σ^{-1/2}:")
print(W)

# 보정 적용
X_corr = (W @ X_h.T).T  # shape: (N, 2)
mx_corr = X_corr[:, 0]
my_corr = X_corr[:, 1]


# 4. 시각화 --------------------------------------------------------------------
def scatter_plot(x, y, title, fname):
    plt.figure(figsize=(5, 5))
    plt.scatter(x, y, s=5)
    plt.axhline(0, color="black", linewidth=0.5)
    plt.axvline(0, color="black", linewidth=0.5)
    plt.gca().set_aspect("equal", "box")
    plt.grid(True, linewidth=0.3)
    plt.title(title)
    plt.xlabel("X")
    plt.ylabel("Y")
    plt.tight_layout()
    plt.savefig(fname, dpi=150)
    plt.close()
    print(f"[INFO] Saved {fname}")

# (1) Raw 데이터
scatter_plot(mx_raw, my_raw,
             "Raw magnetometer data (mx_raw, my_raw)",
             "mag_raw_xy.png")

# (2) Hard-iron 보정만 적용
scatter_plot(mx_h, my_h,
             "Hard-iron corrected (centered) data",
             "mag_hard_corrected_xy.png")

# (3) Hard + Soft 보정 적용
scatter_plot(mx_corr, my_corr,
             "Hard + Soft corrected (whitened) data",
             "mag_hard_soft_corrected_xy.png")

print("\n[INFO] Calibration & visualization done.")
print(" - Hard-iron offsets: Bx, By")
print(" - Soft-iron matrix (W)")
print("그림 파일: mag_raw_xy.png, mag_hard_corrected_xy.png, mag_hard_soft_corrected_xy.png")
