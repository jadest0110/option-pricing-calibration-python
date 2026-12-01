"""Black–Scholes benchmarking and implied-volatility calibration.

The original market-data workbook is not distributed. Supply an authorized copy.
"""
import argparse
from pathlib import Path
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

def N(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def bs_call_put(S0, K, T, r, q, sigma):
    if S0 <= 0 or K <= 0 or T <= 0 or sigma <= 0:
        raise ValueError("Spot, strike, maturity, and volatility must be positive.")

    d1 = (math.log(S0 / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)

    call = S0 * math.exp(-q * T) * N(d1) - K * math.exp(-r * T) * N(d2)
    put  = K * math.exp(-r * T) * N(-d2) - S0 * math.exp(-q * T) * N(-d1)
    return call, put

def implied_vol_bisect(price_mkt, opt_type, S0, K, T, r, q,
                       vol_low=1e-6, vol_high=3.0, tol=1e-10, max_iter=250):
    if opt_type not in ("call", "put"):
        raise ValueError("opt_type must be call or put")
    if not math.isfinite(price_mkt) or price_mkt < 0:
        return np.nan

    def f(sig):
        c, p = bs_call_put(S0, K, T, r, q, sig)
        return (c if opt_type == "call" else p) - price_mkt

    f_low = f(vol_low)
    f_high = f(vol_high)

    if f_low * f_high > 0:
        vol_high2 = 5.0
        f_high2 = f(vol_high2)
        if f_low * f_high2 > 0:
            return np.nan
        vol_high, f_high = vol_high2, f_high2

    lo, hi = vol_low, vol_high
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        f_mid = f(mid)

        if abs(f_mid) < tol:
            return mid

        if f_low * f_mid <= 0:
            hi = mid
            f_high = f_mid
        else:
            lo = mid
            f_low = f_mid

    return 0.5 * (lo + hi)


def main(input_file):
    input_file = Path(input_file)
    if not input_file.is_file():
        raise SystemExit(f"Missing authorized input workbook: {input_file}. See data/README.md.")
    output_dir = Path(__file__).resolve().parent / "results" / "empirical"
    output_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_excel(input_file, sheet_name="AAPL.O")

    print("Excel columns (raw):", df.columns.tolist())

    df.columns = (
        df.columns
          .astype(str)
          .str.replace("\u3000", " ", regex=False)
          .str.replace("\n", " ", regex=False)
          .str.strip()
    )

    print("Excel columns (clean):", df.columns.tolist())

    price_col = "收盘价(元)"

    if price_col not in df.columns:
        # Find an alternative close-price column
        cand = [c for c in df.columns if ("收盘" in c) or ("close" in c.lower())]
        if len(cand) == 0:
            raise KeyError(
                f"Cannot find price column '{price_col}'. "
                f"Available columns are: {df.columns.tolist()}"
            )
        else:
            print(f"Warning: '{price_col}' not found, using '{cand[0]}' instead.")
            price_col = cand[0]

    price = pd.to_numeric(df[price_col], errors="coerce")

    price = price.where(price > 0)

    log_return = np.log(price / price.shift(1)).dropna()

    print("Sample size:", len(log_return))
    print(log_return.describe())
    print(f"Annualized historical volatility = {log_return.std(ddof=1)*np.sqrt(252):.6f}")

    if len(log_return) < 3:
        raise ValueError(
            "Fewer than three valid returns. "
            "Check whether the price column contains valid positive numeric values."
        )

    # =========================
    # 2. Histogram + Normal PDF
    # =========================
    plt.figure(figsize=(6,4))
    plt.hist(log_return, bins=30, density=True, color="skyblue", edgecolor="black")

    mu, sigma = log_return.mean(), log_return.std(ddof=1)  # Sample standard deviation
    x = np.linspace(log_return.min(), log_return.max(), 200)
    plt.plot(x, stats.norm.pdf(x, mu, sigma), 'r-', lw=2)

    plt.title("Histogram of Daily Log Returns (AAPL)")
    plt.xlabel("Log return")
    plt.ylabel("Density")
    plt.tight_layout()
    plt.savefig(output_dir / "return_histogram.png", dpi=170)
    plt.close()

    # =========================
    # 3. Q-Q plot
    # =========================
    plt.figure(figsize=(5,5))
    stats.probplot(log_return, dist="norm", plot=plt)
    plt.title("Q-Q Plot of Log Returns (AAPL)")
    plt.tight_layout()
    plt.savefig(output_dir / "return_qq.png", dpi=170)
    plt.close()

    # =========================
    # 4. Jarque-Bera test
    # =========================
    jb_stat, jb_pvalue = stats.jarque_bera(log_return)

    print("\nJarque-Bera Test:")
    print(f"JB statistic = {jb_stat:.4f}")
    print(f"p-value      = {jb_pvalue:.6f}")

    # =========================
    # 5. Shapiro-Wilk test
    # =========================
    shapiro_sample = log_return
    if len(shapiro_sample) > 5000:
        shapiro_sample = shapiro_sample.sample(5000, random_state=0)

    shapiro_stat, shapiro_pvalue = stats.shapiro(shapiro_sample)

    print("\nShapiro-Wilk Test:")
    print(f"Statistic = {shapiro_stat:.4f}")
    print(f"p-value   = {shapiro_pvalue:.6f}")

    df = pd.read_excel(input_file, sheet_name="BS")

    def norm_col(c):
        return str(c).strip().replace(" ", "").lower()

    col_map = {norm_col(c): c for c in df.columns}

    def pick(*cands):
        for k in cands:
            if k in col_map:
                return col_map[k]
        raise KeyError(f"Cannot find any of columns: {cands}. Your columns are: {list(df.columns)}")

    col_S0 = pick("s0")
    col_K  = pick("k")
    col_T  = pick("t")
    col_r  = pick("r")
    col_q  = pick("d")
    col_s2 = pick("σ^2", "sigma^2", "sig^2", "sig2", "variance", "vol2")
    col_call_mkt = pick("call")
    col_put_mkt  = pick("put")

    S0 = df[col_S0].astype(float).to_numpy()
    K  = df[col_K].astype(float).to_numpy()
    T  = df[col_T].astype(float).to_numpy()
    r  = df[col_r].astype(float).to_numpy()
    q  = df[col_q].astype(float).to_numpy()
    sigma2 = df[col_s2].astype(float).to_numpy()

    call_mkt = df[col_call_mkt].astype(float).to_numpy()
    put_mkt  = df[col_put_mkt].astype(float).to_numpy()

    sigma_hist = np.sqrt(sigma2)

    # Keep workbook inputs for both baseline and calibration; no hard-coded quotes.
    if len(K) == 0 or not np.all(np.isfinite(np.column_stack([S0,K,T,r,q,sigma2,call_mkt,put_mkt]))):
        raise ValueError("The BS worksheet must contain finite numeric values.")
    if np.any(S0 <= 0) or np.any(K <= 0) or np.any(T <= 0) or np.any(sigma2 <= 0):
        raise ValueError("Spot, strike, maturity and variance must be positive.")
    n = len(K)

    bs_call_hist = np.zeros(n)
    bs_put_hist  = np.zeros(n)

    iv_call = np.zeros(n)
    iv_put  = np.zeros(n)

    bs_call_iv = np.zeros(n)
    bs_put_iv  = np.zeros(n)

    for i in range(n):
        # BS using historical sigma
        c_hist, p_hist = bs_call_put(S0[i], K[i], T[i], r[i], q[i], sigma_hist[i])
        bs_call_hist[i] = c_hist
        bs_put_hist[i]  = p_hist

        # IV from market
        iv_call[i] = implied_vol_bisect(call_mkt[i], "call", S0[i], K[i], T[i], r[i], q[i])
        iv_put[i]  = implied_vol_bisect(put_mkt[i],  "put",  S0[i], K[i], T[i], r[i], q[i])

        # Reprice using IV
        if not np.isnan(iv_call[i]):
            c_iv, _ = bs_call_put(S0[i], K[i], T[i], r[i], q[i], iv_call[i])
            bs_call_iv[i] = c_iv
        else:
            bs_call_iv[i] = np.nan

        if not np.isnan(iv_put[i]):
            _, p_iv = bs_call_put(S0[i], K[i], T[i], r[i], q[i], iv_put[i])
            bs_put_iv[i] = p_iv
        else:
            bs_put_iv[i] = np.nan

    out = pd.DataFrame({
        "S0": S0,
        "K": K,
        "T": T,
        "r": r,
        "q(div_yield)": q,
        "sigma2_hist": sigma2,
        "sigma_hist": sigma_hist,

        "Call_Mkt": call_mkt,
        "Call_BS_hist": bs_call_hist,
        "IV_Call": iv_call,
        "Call_BS_IV": bs_call_iv,
        "Gap_Call(Mkt-BS_hist)": call_mkt - bs_call_hist,

        "Put_Mkt": put_mkt,
        "Put_BS_hist": bs_put_hist,
        "IV_Put": iv_put,
        "Put_BS_IV": bs_put_iv,
        "Gap_Put(Mkt-BS_hist)": put_mkt - bs_put_hist
    })

    out.to_csv(output_dir / "iv_vs_bs.csv", index=False)
    print(out.round(6).to_string(index=False))
    print("Maximum absolute call repricing residual:", np.nanmax(np.abs(bs_call_iv-call_mkt)))
    print("Maximum absolute put repricing residual:", np.nanmax(np.abs(bs_put_iv-put_mkt)))

    plt.figure(figsize=(7, 4))
    plt.plot(K, call_mkt-bs_call_hist, marker="o", label="Call gap")
    plt.plot(K, put_mkt-bs_put_hist, marker="s", label="Put gap")
    plt.xlabel("Strike K")
    plt.ylabel("Market price minus Black–Scholes price")
    plt.title("Pricing gaps versus strike")
    plt.legend(); plt.grid(True); plt.tight_layout()
    plt.savefig(output_dir / "pricing_gaps.png", dpi=170)
    plt.close()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharex=True)

    axes[0].plot(K, call_mkt, marker="o", label="Market Call")
    axes[0].plot(K, bs_call_hist, marker="s", label="BS Call (hist σ)")
    axes[0].plot(K, bs_call_iv, marker="^", label="BS Call (IV)")
    axes[0].set_title("Call: Market vs BS(hist) vs BS(IV)")
    axes[0].set_xlabel("Strike K")
    axes[0].set_ylabel("Option Price")
    axes[0].grid(True)
    axes[0].legend()

    axes[1].plot(K, put_mkt, marker="o", label="Market Put")
    axes[1].plot(K, bs_put_hist, marker="s", label="BS Put (hist σ)")
    axes[1].plot(K, bs_put_iv, marker="^", label="BS Put (IV)")
    axes[1].set_title("Put: Market vs BS(hist) vs BS(IV)")
    axes[1].set_xlabel("Strike K")
    axes[1].grid(True)
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(output_dir / "market_repricing.png", dpi=170)
    plt.close()

    S0_ref = float(S0[0])

    plt.figure(figsize=(7, 4))
    plt.plot(K, iv_call, marker="o", label="Implied Vol (Call)")
    plt.plot(K, iv_put, marker="s", label="Implied Vol (Put)")

    plt.axvline(S0_ref, linestyle="--", linewidth=1)

    plt.xlabel("Strike K")
    plt.ylabel("Implied Volatility (σ)")
    plt.title("Implied Volatility Curve (IV vs Strike)")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "implied_volatility.png", dpi=170)
    plt.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(__file__).resolve().parent / "data" / "AAPL.O.xlsx")
    args = parser.parse_args()
    main(args.input)
