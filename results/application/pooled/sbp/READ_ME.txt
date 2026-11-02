LowSalt4Life pooled comparison

This reproduces the reviewed pooled complete-utility comparison with its established fitting specification and adds prior-engagement curves using those same held-out fits.
Primary methods are direct score, pooled augmentation, augmentation plus C, and augmentation plus C and post-start F. All share Q fits, participants, starts and outer folds.
Q regresses complete start-specific utility on pooled start/future-visit features; F learning uses inner-held-out Q contrasts. No backward recursion or stratum-specific fitting is used.
Engagement is the future average of observed outcomes at recorded opportunities, not all app events or a calendar-time average. No prefix divided by a future count is discarded. SBP uses fixed (baseline_sbp-last_sbp)/10; no global fitted endpoint residualization.
Source within-participant rows define ordered visits, including same-day visits. Previous engagement results and their observation status are ASSUMED finalized before the next randomized visit, not verified from calendar dates.
Read efficiency_calibration.csv and efficiency_future_score.csv for training-fold diagnostics. Calibration, restricted-F, and legacy-tail rows remain in the original analysis CSVs; legacy-tail is diagnostic only and is never used for primary tables or curves.
Participant ratio Wald SEs require independent trajectories, sequential randomization and stable fitted limits. Estimated SE ratios do not establish true efficiency gains or interval coverage. No pre-start/all-time phase-ratio efficiency is claimed.
Each prior-engagement curve uses the same held-out per-start contributions as its corresponding marginal estimator, with a separate start-stratum denominator and all retained participants in its ratio SE.
Only aggregate CSVs are exported. Private participant totals, fold assignments, fitted models and input fingerprints are excluded. Review small cells locally before sharing the review archive.
