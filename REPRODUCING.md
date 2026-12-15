# Reproducing the paper

Start with the [paper-to-code map](REVIEW_GUIDE.md#paper-to-code-map) to locate a
particular result. This guide covers installation, short public examples, full
experiments, and manuscript compilation.

## Install and validate

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git.
Use a regular clone so the historical replication tests can read their pinned
commits; a source ZIP or shallow clone lacks that history.

```bash
git clone https://github.com/WHD-Lab/incremental_excursion_effects.git
cd incremental_excursion_effects
uv sync --locked
uv run --locked python results/verify.py
uv run --locked python -m simulation_study.manifest --check
uv run --locked python -m pytest
```

For an existing shallow clone, run `git fetch --unshallow` first. Python 3.12 is
selected by [.python-version](.python-version); dependency versions are locked
in [uv.lock](uv.lock). `uv sync --locked` includes the test dependencies.
LaTeX, R, and presentation tools are unnecessary for the Python analyses.

The result verifier checks 154 retained artifacts across eight saved result sets.
The simulation inventory checks five families without running experiments.
Tests use simulations, synthetic fixtures, and saved public aggregates.

## Try a small simulation

These single-line commands work in Bash and PowerShell. Run them from the
repository root and choose a fresh output directory each time.

```bash
uv run --locked python -m aim1_simulation_example.simulate_future_path_motivation --n 40 --t 12 --r 3 --seed 20260630 --directions common,personalized --out scratch/quickstart/future_path
```

Open `scratch/quickstart/future_path/tables/sim_summary.csv` for the summaries
and `scratch/quickstart/future_path/figures/sim_future_path_effects.pdf` for the
figure. The run also writes settings and output hashes to `run_manifest.json`.
This reduced example checks execution; its design and Monte Carlo precision
differ from the full paper run.

The main efficiency experiment can be inspected before running it:

```bash
uv run --locked python -m simulation_study.benchmark_efficiency_ladder --dry-run
```

This prints the six planned cells and settings without generating datasets.
The [simulation guide](simulation_study/README.md) links each experiment's
generator, estimation code, saved output, and full reproduction command.

## Try the application with synthetic data

```bash
uv run --locked python -m application_lowsalt4life.compare_pooled --input application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv --out scratch/quickstart/pooled_synthetic --synthetic-check --invalid-prob-action drop
```

Read `scratch/quickstart/pooled_synthetic/READ_ME.txt` and its completion manifest.
The fixture has only two fixed-arm participants; it cannot support scientific
inference or learn the nested F/calibration controls. The example demonstrates
the public interface and output layout, not the trial's estimates. Tests with
expanded artificial trajectories exercise additional fitting paths.

For the implementation, follow [compare_pooled.py](application_lowsalt4life/compare_pooled.py)
to [efficiency_comparison.py](application_lowsalt4life/efficiency_comparison.py)
and [render_pooled.py](application_lowsalt4life/render_pooled.py).
The [application guide](application_lowsalt4life/README.md) also maps the
activation-policy and backward-fit sensitivity workflows.

## Reproduce the paper results

| Result | Instructions | Saved evidence |
| --- | --- | --- |
| Main simulation and exact efficiency calculations | [Full simulation protocols](simulation_study/DESIGNS_AND_RESULTS.md#reproduce-without-replacing-retained-evidence) | [Efficiency experiment](results/simulations/efficiency_ladder/), [exact design](results/simulations/efficiency_design/) |
| Supplementary motivating example, baseline estimators, and signed directions | [Full simulation protocols](simulation_study/DESIGNS_AND_RESULTS.md#reproduce-without-replacing-retained-evidence) | [Simulation results index](results/README.md#simulations) |
| Main LowSalt4Life estimates and supplemental analyses | [Authorized analyst commands](application_lowsalt4life/RUN_ANALYSES.md) | [Reviewed application aggregates](results/README.md#lowsalt4life-application) |

Full simulation commands use 1,000 replicates per cell and can take substantially
longer than the short example. They write new results under `scratch/` and do not
replace the paper's reviewed evidence. Follow the recorded seeds, fold settings,
and thread limits in the simulation protocols.

**Current-code reruns and generation-time reproduction are distinct.** The
retained simulations were generated with the
[October 27 source snapshot and environment](results/provenance/simulation_20261027/).
Current source includes subsequent maintenance. Use the frozen snapshot and
recorded runtime when reproducing the original generation code; use the current
entry points for maintained implementations. Historical paths and source hashes
inside frozen manifests describe the original execution and remain unchanged.

LowSalt4Life trial estimates require restricted participant data. An authorized
analyst runs the documented commands in a separate local terminal, keeping real
inputs, individual derived quantities, and unreviewed outputs outside the
repository and AI workspace. Only disclosure-reviewed aggregates are shared.
The historical `reproduce_paper` command replays an older pinned analysis; the
current paper's primary entry point is `compare_pooled`.

## Build the manuscript

The compiled [paper](main.pdf) and [supplement](supplement.pdf) are included.
To rebuild them, install a LaTeX distribution with `latexmk`, `newtx`, `bbm`,
and the other packages declared in the sources. From the repository root:

```bash
latexmk -pdf main.tex supplement.tex
latexmk -pdf main.tex supplement.tex
```

The second invocation resolves references between the two documents. The build
uses the retained tables in `results/` and the vector PDFs in `figures/`.
To regenerate Figures 1 and S1 from the saved aggregates, run the following
commands from the repository root before building the documents.

```bash
pdflatex -output-directory=figures figures/figure-1.tex
uv run --locked python figures/render_figure_s1.py
```

Neither step reruns the analyses. Check the logs for missing
references/citations and inspect the resulting PDFs before distributing them.
Bibliography and shared style files are [main.bib](main.bib) and [agsm.bst](agsm.bst).

If MiKTeX reports that `latexmk` cannot find Perl, install its required Perl
runtime or use the underlying commands directly:

```bash
pdflatex main.tex
bibtex main
pdflatex supplement.tex
bibtex supplement
pdflatex main.tex
pdflatex supplement.tex
pdflatex main.tex
pdflatex supplement.tex
```

Repeat the final main/supplement pair if the logs still request a rerun for
cross-document references.

## Troubleshooting

- **Missing historical Git objects:** use a full clone or fetch the missing
  history. The historical replay and its tests intentionally read pinned commits.
- **Output directory already exists:** choose a new name under `scratch/`.
  Retained `results/` folders are never scratch destinations.
- **Synthetic results differ from the paper:** expected; the fixture is an
  interface example and contains no real trial records.
- **A frozen source hash differs from current code:** generation-time hashes
  identify the preserved original source, not later maintenance. Verify the
  retained artifacts with `results/verify.py` before investigating a rerun.
