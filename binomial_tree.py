"""Reproduce the original non-dividend-paying binomial tree experiments."""
from pathlib import Path

import math
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Binomial tree valuation and hedging sensitivity
# initial parameters
S0    = 290
r     = 0.08
sigma = 0.40
T     = 0.5
N     = 10
K     = 305
dt    = T / N

# jumping-up/down factor
u = math.exp(r * dt + sigma * math.sqrt(dt))
d = math.exp(r * dt - sigma * math.sqrt(dt))

# risk-neutral probabilities
p = (math.exp(r * dt) - d) / (u - d)

# discount factor
beta = math.exp(-r * dt)

print(f"Δt  = {dt:.4f}")
print(f"u   = {u:.6f}")
print(f"d   = {d:.6f}")
print(f"p   = {p:.6f}")
print(f"β   = {beta:.6f}")

# binomial tree
prices = []

for i in range(N + 1):          # i = 0,1,...,N
    level_prices = []
    for j in range(i + 1):      # j = 0,1,...,i
        S_ij = S0 * (u ** j) * (d ** (i - j))
        level_prices.append(S_ij)
    prices.append(level_prices)

data = {}

for j in range(N + 1):
    col = []
    for i in range(N + 1):
        if j <= i:
            S_ij = prices[i][j]
            col.append(S_ij)
        else:
            col.append(float('nan'))
    data[f"Node {j}"] = col

df_tree = pd.DataFrame(data)
df_tree.index.name = "Step"

df_tree = df_tree.round(4)

output_dir = Path(__file__).resolve().parent / "results" / "binomial"
output_dir.mkdir(parents=True, exist_ok=True)
output_file = output_dir / "binomial_results.xlsx"
with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    df_tree.to_excel(writer, sheet_name="StockTree")

# European call option
call_values = [max(S - K, 0) for S in prices[N]]

for i in range(N - 1, -1, -1):      # i = N-1,...,0
    new_level = []
    for j in range(i + 1):          # j = 0,...,i
        value = beta * (p * call_values[j + 1] + (1 - p) * call_values[j])
        new_level.append(value)
    call_values = new_level

call_price_0 = call_values[0]
print(f"C0 ≈ {call_price_0:.4f}")

# European put option
put_values = [max(K - S, 0) for S in prices[N]]

for i in range(N - 1, -1, -1):
    new_level = []
    for j in range(i + 1):
        value = beta * (p * put_values[j + 1] + (1 - p) * put_values[j])
        new_level.append(value)
    put_values = new_level

P0 = put_values[0]
print(f"P0 ≈ {P0:.4f}")

# Validate the put-call parity relation
lhs = call_price_0 + K * math.exp(-r * T)
rhs = P0 + S0
diff = lhs - rhs

print("\nPut-Call Parity：")
print(f"LHS = C0 + K e^(-rT) = {lhs:.4f}")
print(f"RHS = P0 + S0       = {rhs:.4f}")
print(f"LHS - RHS      = {diff:.8f}")

# American put option
amer_put = [max(K - S, 0) for S in prices[N]]

for i in range(N - 1, -1, -1):
    new_level = []
    for j in range(i + 1):
        cont_value = beta * (p * amer_put[j + 1] + (1 - p) * amer_put[j])
        exercise_value = K - prices[i][j]
        node_value = max(exercise_value, cont_value)
        new_level.append(node_value)
    amer_put = new_level

P0_A = amer_put[0]
print(f"P0^A ≈ {P0_A:.4f}")

# Convergence Study
N_list       = list(range(1, 11))  # N = 1,...,10
call_pricesN = []
put_pricesN  = []

for N_steps in N_list:
    dt_N   = T / N_steps
    u_N    = math.exp(r * dt_N + sigma * math.sqrt(dt_N))
    d_N    = math.exp(r * dt_N - sigma * math.sqrt(dt_N))
    p_N    = (math.exp(r * dt_N) - d_N) / (u_N - d_N)
    beta_N = math.exp(-r * dt_N)

    prices_T = [S0 * (u_N ** j) * (d_N ** (N_steps - j))
                for j in range(N_steps + 1)]

    call_vals = [max(S - K, 0) for S in prices_T]
    put_vals  = [max(K - S, 0) for S in prices_T]

    for i in range(N_steps - 1, -1, -1):
        new_call = []
        new_put  = []
        for j in range(i + 1):
            c_ij = beta_N * (p_N * call_vals[j + 1]
                             + (1 - p_N) * call_vals[j])
            p_ij = beta_N * (p_N * put_vals[j + 1]
                             + (1 - p_N) * put_vals[j])
            new_call.append(c_ij)
            new_put.append(p_ij)
        call_vals = new_call
        put_vals  = new_put

    C0_N = call_vals[0]
    P0_N = put_vals[0]
    call_pricesN.append(C0_N)
    put_pricesN.append(P0_N)

    print(f"N = {N_steps:2d}  Call = {C0_N:.4f}   Put = {P0_N:.4f}")

df_conv = pd.DataFrame({
    "N": N_list,
    "CallPrice": call_pricesN,
    "PutPrice": put_pricesN
})
print("\nPrices vs N:")
print(df_conv)

with pd.ExcelWriter(output_file, mode="a", engine="openpyxl") as writer:
    df_conv.to_excel(writer, sheet_name="Prices_vs_N", index=False)

plt.figure(figsize=(6, 4))
plt.plot(N_list, call_pricesN, marker="o", label="Call price")
plt.plot(N_list, put_pricesN,  marker="s", label="Put price")
plt.xlabel("Number of steps N")
plt.ylabel("Option value")
plt.title("Convergence of Binomial Option Prices")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(output_dir / "binomial_convergence.png", dpi=170)
plt.close()

# Delta hedging ratios (N = 10)
S0_tilde_list = [S0 + 10 * i for i in range(-10, 11)]  # Stock price grid: S0 minus/plus 100

call_deltas = []
put_deltas  = []

for S0_tilde in S0_tilde_list:
    prices_T = [S0_tilde * (u ** j) * (d ** (N - j)) for j in range(N + 1)]

    call_vals = [max(S - K, 0.0) for S in prices_T]
    put_vals  = [max(K - S, 0.0) for S in prices_T]

    for i in range(N - 1, 0, -1):   # i = N-1, ..., 1
        new_call = []
        new_put  = []
        for j in range(i + 1):
            c_ij = beta * (p * call_vals[j + 1] + (1 - p) * call_vals[j])
            p_ij = beta * (p * put_vals[j + 1]  + (1 - p) * put_vals[j])
            new_call.append(c_ij)
            new_put.append(p_ij)
        call_vals = new_call
        put_vals  = new_put

    f_d_call, f_u_call = call_vals[0], call_vals[1]
    f_d_put,  f_u_put  = put_vals[0],  put_vals[1]

    S_d_1 = S0_tilde * d
    S_u_1 = S0_tilde * u

    delta_call = (f_u_call - f_d_call) / (S_u_1 - S_d_1)
    delta_put  = (f_u_put  - f_d_put)  / (S_u_1 - S_d_1)

    call_deltas.append(delta_call)
    put_deltas.append(delta_put)

df_delta = pd.DataFrame({
    "S0_tilde": S0_tilde_list,
    "Call_Delta": call_deltas,
    "Put_Delta": put_deltas
})

with pd.ExcelWriter(output_file, mode="a", engine="openpyxl") as writer:
    df_delta.to_excel(writer, sheet_name="delta hedging ratio", index=False)
print("\nDelta hedging ratios (N=10):")
print(df_delta)

K_line = K

# (a) Call delta
plt.figure(figsize=(6, 4))
plt.plot(S0_tilde_list, call_deltas, marker="o", markersize=4)
plt.axvline(K_line, color="gray", linestyle="--", linewidth=1)  # Mark the strike
plt.text(K_line + 2, 0.02, f"K={K_line}", color="gray")

plt.ylim(0, 1.05)
plt.xlabel("Stock price")
plt.ylabel("Delta of call")
plt.title("Call Delta vs Stock Price (N=10)")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plt.savefig(output_dir / "call_delta.png", dpi=170)
plt.close()

# (b) Put delta
plt.figure(figsize=(6, 4))
plt.plot(S0_tilde_list, put_deltas, marker="o", markersize=4)
plt.axvline(K_line, color="gray", linestyle="--", linewidth=1)  # Mark the strike
plt.text(K_line + 2, -0.95, f"K={K_line}", color="gray")

plt.ylim(-1.05, 0)
plt.xlabel("Stock price")
plt.ylabel("Delta of put")
plt.title("Put Delta vs Stock Price (N=10)")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plt.savefig(output_dir / "put_delta.png", dpi=170)
plt.close()

# Internal consistency checks
assert abs(diff) < 1e-9
assert P0_A >= P0
assert np.allclose(np.array(call_deltas) - np.array(put_deltas), 1.0)
