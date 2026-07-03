# LowSalt4Life application analysis template

This directory contains the reproducible analysis scaffold for the
LowSalt4Life 2 application section in `main_biometrika.tex`. It is designed to
be run by an analyst with access to the private merged decision-point dataset
`engage_distal.csv`. The repository intentionally does not contain real
LowSalt4Life data.

## Data contract

The analysis expects one row per eligible decision point, where a decision point
is a detected grocery-store or restaurant context. Distal outcomes are copied to
each row for ease of use. The required input file is:

```text
application_lowsalt4life/data/private/engage_distal.csv
```

The path above is ignored by git. The core required columns are:

| Role | Column(s) |
| --- | --- |
| Participant identifier | `pid` |
| Treatment arm | `treatment` |
| Time/order | `days_in_study`, `date_created`, `rand_id` |
| Treatment sent | `sent_value` |
| Known randomization probability | `prob_sent` |
| Proximal engagement outcome | `app_open_value` |
| Current message context/moderator | `message_type` |
| Distal endpoint levels | `last_sbp`, `last_sodium`, `last_natokratio` |
| Baseline controls for distal endpoints | `baseline_sbp`, `baseline_sodium`, `baseline_natokratio` |

Rows are assumed eligible; therefore `prob_sent` should be strictly between 0
and 1. The expected treatment-arm values are `App + JITAI` and
`App + Optimized JITAI`. The expected `message_type` values are
`userArrivedAtGroceryStore` and `userArrivedAtRestaurant`.

## Scientific utilities

The primary utility for a starting decision time \(t\) is the participant's
future average app opening:

```text
mean(app_open_value from t through that participant's final observed decision point)
```

The distal utilities are endpoint levels:

- `last_sbp`, using `baseline_sbp` as a precision control;
- `last_sodium`, using `baseline_sodium` as a precision control;
- `last_natokratio`, using `baseline_natokratio` as a precision control.

The distal analyses do not use change scores as the primary target. The
baseline variables are subtracted as control variates in the score estimator.
Because treatment is randomized with known probabilities, subtracting a
baseline-only prediction preserves the derivative target while reducing
unnecessary variation.

## Directions and moderators

The generated code estimates:

1. A dosage tilt, \(g_u(H_u)=1\), which locally increases the future log-odds of
   sending a notification at all eligible future decision points.
2. A learned-policy direction. For each participant, the script computes the
   average `prob_sent` in that participant's final 30 observed study days. If
   that average exceeds 0.8, earlier decision points receive \(g=1\); if it is
   below 0.8, earlier decision points receive \(g=-1\); if it equals 0.8 or is
   unavailable, earlier decision points receive \(g=0\). Final-month decision
   points receive \(g=0\) because they define the reference sign.
3. Message-type reallocation directions, included as appendix diagnostics:
   locally increase grocery-store notification odds while decreasing restaurant
   notification odds, and the reverse.

Estimates are reported separately by treatment arm and by starting-time phase:

- first 2 months: `days_in_study < 60`;
- months 3--4: `60 <= days_in_study < 120`;
- months 5--6: `days_in_study >= 120`.

The code also reports message-type moderation by conditioning on the current
starting decision-point value of `message_type`.

## Running the private analysis

After placing the real private CSV at the ignored path above, run:

```bash
python application_lowsalt4life/analyze_engage_distal.py \
  --input application_lowsalt4life/data/private/engage_distal.csv \
  --out application_lowsalt4life/output \
  --n-bootstrap 1000 \
  --seed 20260702
```

The script writes CSV and LaTeX tables into `application_lowsalt4life/output/`.
Those aggregate files are the intended artifacts to bring back into the paper.
By default, rows with `prob_sent` not strictly between 0 and 1 are dropped and
the number dropped is recorded in `lowsalt4life_run_manifest.json`, because a
log-odds tilt requires local positivity. To stop instead, add
`--invalid-prob-action error`.

## Output tables

The manuscript currently includes placeholder versions of:

- `lowsalt4life_table_primary.tex`: primary long-run app-opening utility by
  treatment arm, phase, and direction;
- `lowsalt4life_table_distal.tex`: distal endpoint utilities by treatment arm,
  phase, and direction;
- `lowsalt4life_table_message_type.tex`: message-type moderation of the primary
  long-run app-opening utility;
- `lowsalt4life_table_reallocation.tex`: appendix diagnostic for tilts that
  reallocate notification odds between grocery-store and restaurant decision
  points.

The placeholders are deliberately marked `TBD`. They should be overwritten by
the script output after the private data run.

## Implementation notes for future Codex/Claude sessions

- Do not commit `engage_distal.csv` or any participant-level derivative
  contributions.
- It is acceptable to commit aggregate tables and figures after review.
- The current script uses direct score estimators with participant-level
  bootstrap standard errors. It does not yet implement the full recursive
  tail-regression augmentation from the main simulation section.
- If adding augmentation later, keep the same output table schema so the
  manuscript `\input{...}` calls do not need to change.
