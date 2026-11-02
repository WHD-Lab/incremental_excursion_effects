# Motivating future-path simulation

The script simulate_future_path_motivation.py generates the paper-facing table and
figure for Section 7.1. The finite-state data-generating mechanism has
treatment-dependent state carryover and the utility averages every outcome from
the starting time through the end of follow-up. The immediate proximal excursion
effect is reported only as a comparator.

The script requires Python 3 with NumPy and ReportLab. In Codex, use the scientific
Python executable reported by the workspace-dependencies helper when the system
Python does not provide those packages.

## Authoritative paper run

The retained run is now in
[`results/simulations/future_path/`](../results/simulations/future_path/), alongside
the other current paper results. Its generation manifest and source snapshot
retain the October 27 provenance. Earlier `paper_run/` copies were removed;
historical prototype outputs remain available in Git history at `7a67f507`.

From the repository root, run:

    python3 aim1_simulation_example/simulate_future_path_motivation.py \
      --n 300 --t 100 --r 1000 --seed 20260630 \
      --directions common,personalized \
      --out scratch/future_path

The script writes the generated TeX and CSV tables, generated table and figure
captions, time-series CSV, PDF figure, and run_manifest.json under
the supplied scratch directory. The manifest records
the seed, sample size, number of replicates, horizon, utility, directions,
generation command, Git commit, and output hashes.

For a deterministic smoke run:

    python3 aim1_simulation_example/simulate_future_path_motivation.py \
      --n 40 --t 12 --r 3 --seed 20260630 \
      --directions common,personalized --out /private/tmp/future_path_smoke

Valid direction names are common and personalized; unknown names fail before the
simulation begins. The older simulate_cee_vs_incremental.py is retained only as a
historical one-step/Thompson-sampling prototype and does not generate the
paper-facing Section 7.1 artifacts.
