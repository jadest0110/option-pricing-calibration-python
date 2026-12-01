# Binomial Option Pricing and Black–Scholes Calibration in Python

A collaborative undergraduate quantitative finance project on option valuation, delta hedging, and model calibration. The study combines a reproducible binomial-tree benchmark with an empirical AAPL option-pricing exercise. A subsequent portfolio verification identifies how the choice of return convention affects volatility estimation and pricing accuracy.

## 1. Binomial tree: pricing and hedging

- Construct a recombining risk-neutral tree with drift-adjusted factors $u=\exp(r\Delta t+\sigma\sqrt{\Delta t})$ and $d=\exp(r\Delta t-\sigma\sqrt{\Delta t})$ (not the standard CRR parameterization).
- Price European calls and puts using backward induction and American puts by allowing early exercise.
- Check put–call parity, calculate first-step delta hedge ratios, and investigate discretization effects.

For spot 290, strike 305, annual volatility 40%, risk-free rate 8%, maturity 0.5 years, no dividends, and 10 steps:

| European call | European put | American put | Call delta | Put delta |
| ---: | ---: | ---: | ---: | ---: |
| 30.8271 | 33.8679 | 35.8208 | 0.5412 | -0.4588 |

![Binomial price convergence](figures/binomial_convergence.png)

*Figure 1. The original 1–10 step experiment, reproduced by the cleaned Python script.* Prices oscillate as the grid is refined. Put–call parity holds to numerical precision; the American put is more valuable because it permits early exercise. The small grid range illustrates discretization effects, not an asymptotic convergence rate.

## 2. AAPL empirical pricing: sensitivity to inputs

The original study used a June 2025 snapshot of ten strikes (175–220), with options expiring December 19, 2025. It compared dividend-adjusted European Black–Scholes prices with observed market quotes using volatility 13.91%, risk-free rate 4.31%, and dividend yield 0.652%.

**Original result:** model prices fell below market quotes at every sampled strike. The 250 daily log-return observations also show departures from normality (Jarque–Bera = 1479.7275; Shapiro–Wilk = 0.8652), with both tests rejecting normality at conventional levels.

**Portfolio verification (post-coursework):** inspection of the supplied workbook revealed that its volatility calculation used Excel `LOG` (base 10), whereas the report specified natural-log returns. Recomputing $\hat\sigma=\sqrt{252}\,\mathrm{sd}(\ln(S_t/S_{t-1}))$ gives 32.02%, compared with the original 13.91% input. Holding all other workbook inputs fixed substantially reduces the absolute pricing gaps.

![Sensitivity of AAPL pricing gaps to volatility estimation](figures/pricing_gap_sensitivity.png)

*Figure 2. Repricing with the original and corrected volatility inputs, using the same 10 call and 10 put quotes. MAE is mean absolute pricing error across strikes, in USD. The corrected baseline is a separate post-coursework sensitivity check, not an original result.* The uniform underpricing disappears; the original gap cannot be attributed solely to model structure.

## 3. Implied volatility: calibration and model interpretation

The study also inverts the European Black–Scholes formula by bisection, separately for each call and put quote.

![AAPL implied volatility skew](figures/implied_volatility_skew.png)

*Figure 3. Recomputed implied volatilities from the supplied historical workbook, with original and corrected historical-volatility references.* The strike-dependent implied volatilities range from approximately 27.5% to 33.4%. Same-quote repricing residuals are below $10^{-10}$ USD; this verifies the numerical inversion, not forecasting performance. The corrected historical estimate is within the implied-volatility range, so the original claim that all implied volatilities exceed historical volatility no longer holds.

## Limitations

- A single snapshot cannot establish predictive performance or causal explanations for pricing gaps. Historical and risk-neutral distributions need not coincide.
- The European pricing formula may not fully reflect American-style equity option exercise rights. Quote timing, bid–ask spreads, dividend conventions, and put–call consistency require further verification; call/put implied-volatility differences should not be interpreted as direct evidence of asymmetric risk premiums.
- The corrected volatility comparison is a post-coursework input sensitivity check. The original algorithm, workbook baseline and reported results remain unchanged.
- Market data and derived figures are subject to applicable data-sharing terms. The source workbook and raw quote arrays are not redistributed.

## Reproduction

```bash
pip install -r requirements.txt
python binomial_tree.py
python empirical_calibration.py --input data/AAPL.O.xlsx
```

The first script is self-contained and generates the tree, delta and convergence results. The second requires an authorized copy of the workbook (see [data instructions](data/README.md)); it computes the natural-log volatility diagnostic, normality tests, workbook-baseline prices and implied volatilities. Both workflows have been executed successfully. The original workbook was not modified. Figure 2 adds a separate sensitivity calculation using the same `bs_call_put` function with the recomputed natural-log volatility instead of the `BS` worksheet's volatility; the published script retains its original baseline. Dependencies are not version-locked.

## Project context and attribution

Originally developed as collaborative undergraduate coursework. The original report disclosed assistance from ChatGPT, Gemini, and DeepSeek for implementation, implied-volatility calculation, debugging and presentation. The portfolio adaptation uses AI assistance for documentation, testing, the post-coursework volatility check and visualization. It does not claim sole authorship or present the later verification as original coursework.

## References

References cited in the original report: Bakshi, Cao & Chen (2000), *Journal of Econometrics*, 94, 277–318; Bianconi, MacLachlan & Sammon (2015), *North American Journal of Economics and Finance*, 33, 87–100; Sharma & Manchanda (2025), *NMIMS Management Review*, 33(4), 253–262.
