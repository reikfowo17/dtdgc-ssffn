# Adaptive background experiments

**Keep B0 as the baseline.** B4 had the highest mean average precision (AP), but improved only 10 of 24 patients. Its gain was 0.62 percentage points, with a descriptive 95% paired bootstrap interval from −2.75 to +4.32 points.

| Model | Added to B0 | AP (%) | CHB-MIT | Helsinki | Siena |
|---|---|---:|---:|---:|---:|
| B0 | Original background | 63.39 | 73.83 | 58.61 | 57.74 |
| B1 | Multiple histories | 63.67 | 68.39 | 61.80 | 60.82 |
| B2 | Separate increases and decreases | 61.81 | 71.65 | 55.70 | 58.06 |
| B3 | Clipped updates | 63.35 | 72.93 | 59.42 | 57.72 |
| B4 | Multiple histories and separate directions | **64.02** | 69.02 | 59.66 | 63.37 |
| B5 | All three | 63.16 | 68.92 | 59.78 | 60.78 |

B4 gained 21.64 points on Siena PN06 and 32.01 on PN07. It lost 4.81 points on average across CHB-MIT. Keep B4 as a challenger for continuous evaluation with seizure-free hours. No excerpt provided more than 300 seconds before the first seizure, so none tested a full 600-second history at that onset.

## Design

- B0 uses power and signed changes from the original running background. B1 adds trailing means over 30, 180 and 600 seconds using available history. B2 splits changes into positive and negative magnitudes with separate weights in one shared encoder. B3 limits incoming background values to within ±1 log10 unit of the prior estimate. Classifier inputs remain unclipped.
- Four patient-disjoint folds, eight patients per cohort. Each fit used AdamW at 0.002, 80 updates and batches of 16. The same sampled seconds were used across variants. B4 has 12,537 parameters versus 10,017 for B0.
- Average AP over seeds 7, 11 and 23 per patient, then over patients. The interval resamples patients within cohorts 10,000 times and excludes model-selection uncertainty. These are development excerpts. AP does not measure false alarms per hour.

With the existing development caches, run `python background_study.py` then `python background_report.py`. Predictions and tables are in `results/own/background/`.
