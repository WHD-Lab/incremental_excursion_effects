# Aim 1 Simulation Example

This folder contains a reproducible Python example for:

- moderated CEE (state-specific),
- personalized-policy incremental effects under individualized Thompson sampling,
- policy value gain vs a `0.5` reference policy,
- figure and table generation.

## Files

- `simulate_cee_vs_incremental.py`: runs simulation end-to-end
- `make_figure1b_ggplot.R`: builds Figure 1b overlay (ggplot2) from CSVs written by Python
- `figures/sim_policy_probs_by_type.pdf`: TS probabilities over time in state 1 by latent type
- `figures/sim_person_specific_cee_state1_ggplot.pdf`: person-level vs run-level state-1 CEE (ggplot2 faceted densities, shared $x$, free $y$)
- `figures/sim_person_specific_cee_state1_ggplot_overlay_norm.pdf`: optional peak-normalized overlay for shape comparison only
- `figures/sim_value_gain_boxplot.pdf`: value gain distribution across replicates
- `tables/cee_state1_person_level.csv`: person-specific state-1 CEE (MRT) for ggplot
- `tables/cee_state1_mc_aggregate.csv`: one pooled state-1 CEE per Monte Carlo run
- `tables/sim_summary.csv`: summary means and Monte Carlo SDs
- `tables/sim_summary.tex`: LaTeX table for manuscript/grant integration

## Run

From project root:

```bash
python "aim1_simulation_example/simulate_cee_vs_incremental.py" --out "aim1_simulation_example" --r 200
Rscript "aim1_simulation_example/make_figure1b_ggplot.R" "aim1_simulation_example"
```

For a faster smoke test:

```bash
python "aim1_simulation_example/simulate_cee_vs_incremental.py" --out "aim1_simulation_example" --r 40
```

## Defaults

- `n = 300`
- `T = 100`
- `R = 200` replicates
- latent type `U_i in {-1,+1}` with equal probability
- state `S_it ~ Bernoulli(1/2)`
- baseline rewards `b0 = 0.35`, `b1 = 0.50`
- treatment lifts: `delta0 = 0.05` (state 0), `delta1 * U_i` with `delta1 = 0.20` (state 1)

## Notes

- Thompson probabilities use the exact finite-sum formula for `P(theta_1 > theta_0)` under Beta posteriors with integer shape parameters.
- Probabilities are clipped to `[0.1, 0.9]` to preserve exploration and avoid degeneracy.
