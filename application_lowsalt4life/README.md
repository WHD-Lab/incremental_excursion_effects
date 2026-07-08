# LowSalt4Life application analysis scaffold

This directory contains the reproducible analysis scaffold for the
LowSalt4Life 2 application section in `main_biometrika.tex`. It is designed to
be run by an analyst with access to the private merged decision-point dataset
`engage_distal.csv`. The repository intentionally does not contain real
LowSalt4Life data.

The small CSV in `data/synthetic/engage_distal_synthetic.csv` is artificial and
exists only as a test fixture and executable documentation of the data contract.
It spans all reported study phases, both expected message contexts, two
participants in each paper-facing intervention arm, and one invalid-probability
row used to exercise the positivity handling path.

## Data contract

The analysis module is `application_lowsalt4life.analysis`. Its main interface
is `prepare_analysis_frame(...)` or `prepare_data(...)` followed by
`make_all_estimates(...)`; tests use that seam directly. The
`analyze_engage_distal.py` script is the CLI and artifact-writing adapter.

The analysis expects one row per eligible decision point, where a decision point
is a detected grocery-store or restaurant context. Distal outcomes are copied to
each row for ease of use. By default the script looks for
`application_lowsalt4life/data/private/engage_distal.csv`, but the preferred
workflow is to point `--input` at the private file wherever it lives. The
in-repo private path is ignored by git.

The core required columns are:

| Role | Column(s) |
| --- | --- |
| Participant identifier | `pid` |
| Treatment arm | `treatment` |
| Time/order | `days_in_study`, `date_created`, `rand_id` |
| Treatment sent | `sent_value` |
| Known randomization probability | `prob_sent` |
| Proximal engagement outcome | `app_open_value` |
| Current message context/moderator | `message_type` |
| Distal endpoint level | `last_sbp` |
| Baseline control for distal endpoint | `baseline_sbp` |

Rows are assumed eligible; therefore `prob_sent` should be strictly between 0
and 1. The expected treatment-arm values are `App + JITAI` and
`App + Optimized JITAI`. The main paper-facing table uses `App + JITAI`; the
optimized arm is written as an exploratory diagnostic because its online
learning algorithm pooled information across users. The expected `message_type` values are
`userArrivedAtGroceryStore` and `userArrivedAtRestaurant`.

## Scientific utilities

The primary utility for a starting decision time \(t\) is the participant's
future average app opening:

```text
mean(app_open_value from t through that participant's final observed decision point)
```

The distal paper-facing utility is final systolic blood pressure, transformed
to a 10-mmHg improvement scale:

```text
-0.1 * baseline-adjusted last_sbp
```

Thus positive distal estimates correspond to lower final SBP. The baseline SBP
adjustment is used as a precision control rather than as a change score.
Because treatment is randomized with known probabilities, subtracting a
baseline-only prediction preserves the derivative target while reducing
unnecessary variation.

## Directions and moderators

The generated code estimates four adapted directions:

1. A dosage tilt, \(g_u(H_u)=1\), which locally increases the future log-odds of
   sending a notification at all eligible future decision points.
2. A smoothed current-policy direction,
   `clip((prob_sent - reference) / width, -1, 1)`, which locally amplifies the
   logged randomization policy relative to a reference probability.
3. A message-context reallocation, \(g_u=1\) at grocery-store opportunities and
   \(g_u=-1\) at restaurant opportunities.
4. A prior-engagement reallocation, \(g_u=1\) if the previous eligible decision
   point had `app_open_value = 1`, \(g_u=-1\) if it had `app_open_value = 0`,
   and \(g_u=0\) when no prior engagement value is available.

All four directions use information available before treatment assignment at
the current decision point. Estimates are reported by starting-time phase:

- first 2 months: `days_in_study < 60`;
- months 3--4: `60 <= days_in_study < 120`;
- months 5--6: `days_in_study >= 120`.

The appendix table reports message-type moderation by conditioning on the
current starting decision-point value of `message_type`.

## Running the private analysis

Run the script from the repository root and point `--input` at the private CSV:

```bash
uv run python application_lowsalt4life/analyze_engage_distal.py \
  --input /absolute/path/to/engage_distal.csv \
  --out application_lowsalt4life/output \
  --seed 20260702 \
  --policy-reference-probability 0.8 \
  --policy-smoothing-width 0.05
```

The script writes CSV and LaTeX tables into `application_lowsalt4life/output/`.
Those aggregate files are the intended artifacts to bring back into the paper.
By default, rows with `prob_sent` not strictly between 0 and 1 are dropped and
the number dropped is recorded in `lowsalt4life_run_manifest.json`, because a
log-odds tilt requires local positivity. To stop instead, add
`--invalid-prob-action error`.

For a private-data-free smoke run, use the synthetic fixture:

```bash
uv run python application_lowsalt4life/analyze_engage_distal.py \
  --input application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv \
  --out application_lowsalt4life/output/synthetic_check \
  --seed 20260706
```

## Output tables

The manuscript uses:

- `lowsalt4life_table_main.tex`: primary-arm estimates by phase for long-run
  app opening, using the participant-cross-fitted tail-regression augmented
  estimator;
- `lowsalt4life_table_direct_score_sensitivity.tex`: compact direct-score
  sensitivity estimates for the same primary-arm long-run app-opening marginal
  effects;
- `lowsalt4life_table_sbp_direct.tex`: secondary direct-score estimates for
  the 10-mmHg SBP-improvement utility;
- `lowsalt4life_table_standardization.tex`: primary-arm direction-scale
  quantities by phase, including net dosage, positive and negative dosage,
  total movement, and local-KL norm;
- `lowsalt4life_table_standardized_estimates.tex`: primary-arm standardized
  ratio estimates for the tail-augmented app-opening analysis with
  participant-level delta-method confidence intervals;
- `lowsalt4life_table_message_type.tex`: primary-arm message-type summaries
  for the tail-augmented app-opening utility;
- `lowsalt4life_table_optimized_exploratory.tex`: optimized-arm exploratory
  estimates by phase;
- `lowsalt4life_table_optimized_standardization.tex`: optimized-arm
  direction-scale quantities by phase;
- `lowsalt4life_table_optimized_standardized_estimates.tex`: optimized-arm
  descriptive standardized ratio summaries;
- `lowsalt4life_table_optimized_message_type.tex`: optimized-arm exploratory
  message-type summaries.

The script also writes CSV versions of these tables and
`lowsalt4life_run_manifest.json`. The manifest records the input filename but
intentionally omits the private absolute input path.

## Implementation notes for future Codex/Claude sessions

- Do not commit `engage_distal.csv` or any participant-level derivative
  contributions.
- It is acceptable to commit aggregate tables and figures after review.
- The primary fixed-arm app-opening analysis uses participant-cross-fitted
  working tail regressions as a variance-reduction augmentation. Direct-score
  estimates are retained as compact sensitivity tables and muted figure
  overlays.
- The SBP endpoint remains direct-score only because it is a secondary distal
  endpoint display rather than the primary application utility.
- The optimized-arm tables are exploratory. The optimized probabilities were
  generated by a pooled online learner, so formal inference for that arm would
  require adaptive-sampling theory beyond the independent-trajectory analysis
  used in the manuscript.
