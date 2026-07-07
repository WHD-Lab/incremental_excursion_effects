# Product-weight bias/variance diagnostic

This folder documents the standalone PR4 simulation script:

```bash
uv run python simulation_study/simulate_product_weight_variance.py \
  --horizons 5,10,25,50,100 \
  --n 300 \
  --r 1000 \
  --folds 5 \
  --seed 20260702 \
  --out simulation_study/output/product_weight_variance
```

## Scientific purpose

The goal is narrow: show how product-weight estimators for a distal stochastic-policy value become unstable as the long-term outcome horizon grows.

Each requested horizon \(L\) is treated as a study ending at \(L\), with long-term average utility

\[
U_L = L^{-1}\sum_{u=1}^L Y_{u+1}.
\]

This diagnostic is **not** a critique of finite stochastic tilts. It separates two estimands and computes bias against each estimator's own target:

- product-weight estimators target the finite stochastic-policy value:

  \[
  E_q(U_L);
  \]

- the derivative estimator targets the local derivative of \(E(U_L)\) along the signed latent-state direction:

  \[
  \left.\frac{d}{d\epsilon}E_{\epsilon,g}(U_L)\right|_{\epsilon=0}.
  \]

The cross-estimand comparison is variance only. The table is designed to show that product-weight estimation of the finite stochastic-policy value can have orders-of-magnitude larger variance than the derivative estimator with tail regressions when the outcome window extends to the end of a long study.

## Boundary stochastic policy

The finite comparator is a support-respecting stochastic boundary policy based on the latent state \(Z_u\). In the existing finite-state DGP, this is the first state component stored as `states[:, :, 0]`.

\[
q_u(1\mid Z_u=1)=0.95,\qquad
q_u(1\mid Z_u=0)=0.05.
\]

The aligned local derivative direction is

\[
g_u(Z_u)=
\begin{cases}
+1, & Z_u=1,\\
-1, & Z_u=0.
\end{cases}
\]

The default script uses the baseline finite-state DGP from `section72_73_common.py`, where the behavior policy is randomized at \(p_u=0.5\). This keeps the comparison support-respecting while making the multiplicative accumulation of weights visible.

## Product-weight control variates

The product-weight control-variate estimator does **not** naively add history controls to a weighted regression. It uses martingale controls

\[
C_i = \sum_{u=1}^L W_{i,u-1}\phi_u(H_{iu})\{R_{iu}-1\},
\qquad
R_{iu}=\frac{q_u(A_{iu}\mid H_{iu})}{p_u(A_{iu}\mid H_{iu})}.
\]

For predictable history features \(\phi_u(H_u)\),

\[
E\{R_{iu}-1\mid H_{iu}\}=0,
\]

so \(E(C_i)=0\). Cross-fitted regression of \(W_{iL}U_{iL}\) on these controls estimates variance-reducing coefficients while preserving the stochastic-policy target \(E_q(U_L)\).

The default features are intentionally transparent: intercept, latent state, lagged outcome, burden, time, and low-order interactions among these history summaries.

## Inputs

- `--horizons`: comma-separated study horizons. For each \(L\), the script treats the outcome window as running from decision 1 through the end of a study of length \(L\).
- `--n`: individuals per Monte Carlo replicate.
- `--r`: Monte Carlo replicates.
- `--folds`: cross-fitting folds for the product-weight control variates and derivative tail regressions.
- `--seed`: master seed.
- `--q-high`, `--q-low`: stochastic boundary probabilities.
- `--ridge`: small ridge penalty for the control-variate regression.
- `--out`: output folder.

## Outputs

The script writes:

- `product_weight_variance_replicates.csv`: replicate-level estimates and weight diagnostics;
- `product_weight_variance_summary.csv`: bias, Monte Carlo variance, and variance-ratio summaries by horizon and estimator;
- `product_weight_diagnostics_replicates.csv`: replicate-level product-weight diagnostics;
- `product_weight_diagnostics_summary.csv`: horizon-level product-weight diagnostics, including exact second-moment and ESS calculations when available;
- `product_weight_variance_truths.csv`: exact target values for \(E_q(U_L)\) and the signed local derivative;
- `product_weight_variance_summary.tex`: compact manuscript-ready bias/variance table;
- `product_weight_instability_summary.tex`: appendix-facing diagnostic table focused on effective sample size, exact raw product-weight variance, derivative-tail variance, and the log variance ratio;
- `product_weight_variance_caption.tex`: generated caption text;
- `run_manifest.json`: command, seed, settings, script hash, and output hashes.

Key reported diagnostics are:

- empirical bias relative to each estimator's own target;
- Monte Carlo variance of each estimator;
- exact finite-state variance of the raw product-weight estimator;
- variance ratios relative to the derivative estimator with tail regressions;
- product-weight effective sample-size fraction;
- product-weight coefficient of variation and upper-tail summaries;
- for the baseline randomized DGP with symmetric `q-low = 1 - q-high`, the exact product-weight second moment and implied asymptotic ESS fraction.
