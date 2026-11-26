# Motivating future-path simulation

[Back to all simulations](../simulation_study/README.md) ·
[Installation and quickstart](../REPRODUCING.md)

[simulate_future_path_motivation.py](simulate_future_path_motivation.py) generates
the table and figure in the supplement's **Motivating Example: Design and Results**
(`app:sim-motivation`). The finite-state mechanism has treatment-dependent state
carryover; utility averages every outcome from the starting time through the end
of follow-up. The immediate proximal excursion effect is a separate comparator.

## Saved paper results

The retained run is in [results/simulations/future_path/](../results/simulations/future_path/):
[summary table](../results/simulations/future_path/tables/sim_summary.csv),
[figure](../results/simulations/future_path/figures/sim_future_path_effects.pdf), and
[settings](../results/simulations/future_path/run_manifest.json). Generation-time
source and environment records accompany the October 27 simulation bundle.

## Run the example

From the repository root, after `uv sync --locked`, run the recorded protocol:

```bash
uv run --locked python -m aim1_simulation_example.simulate_future_path_motivation --n 300 --t 100 --r 1000 --seed 20260630 --directions common,personalized --out scratch/future_path
```

For a small execution check:

```bash
uv run --locked python -m aim1_simulation_example.simulate_future_path_motivation --n 40 --t 12 --r 3 --seed 20260630 --directions common,personalized --out scratch/future_path_smoke
```

Both commands work in Bash and PowerShell. Choose a fresh output directory for
each run. The script writes TeX/CSV tables, captions, a time-series CSV, a PDF
figure, and `run_manifest.json` under the supplied directory. The manifest records
settings, direction definitions, the command, source identity, and output hashes.
The small example checks execution rather than reproducing the full paper design.

Valid direction names are `common` and `personalized`; unknown names fail before
the simulation begins. Supply each direction once, positive `--n` and `--t`, and
at least two replicates (`--r 2`) to define Monte Carlo SDs. The output directory
must be new or empty. Runs with nonfinite summaries stop before publishing outputs;
very small samples can leave a proximal comparison group empty.
See the [codebook](../simulation_study/CODEBOOK.md#supplement-motivating-example)
for the target and interpretation of the Monte Carlo SD bands.

## Historical material

[simulate_cee_vs_incremental.py](simulate_cee_vs_incremental.py) is an earlier
one-step/Thompson-sampling prototype and does not generate the paper's retained
artifacts. Earlier outputs remain in Git history at `7a67f507`. The R scripts in
this folder support earlier figures and are unnecessary for this Python workflow.
