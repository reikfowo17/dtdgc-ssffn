# Phase 2 · Continuous EEG

**B4 had fewer false alarms at the 1 FA/h target. B1 detected seizures sooner.** Both caught CHB19, CHB22 and CHB23 in all three runs and missed CHB20. B0 missed CHB23 once. Only CHB22 and CHB23 had a full 600 seconds before onset among the new cases.

## Four new patients

We took the first seizure file and first explicitly seizure-free file per patient. Together they cover 8.80 hours, including 3.71 hours in seizure-free files. Rates below use thresholds calibrated on CHB07/08 at one false alarm per hour.

| Model | During seizure | FA/h overall | FA/h on seizure-free files | Median delay |
|---|---:|---:|---:|---:|
| B0 original | 66.7% | 1.30 | 1.44 | 4 s |
| B1 multi-scale | 75.0% | 1.07 | 1.44 | 10 s |
| B4 multi-scale with separate directions | 75.0% | 0.88 | 0.90 | 21 s |

The 30-second scoring margin gave the same sensitivities here. Delay is the first active score within the seizure, measured from onset for detected events only. Three seeds reused four events. The patient bootstrap interval for B4 sensitivity was 25–100%, so the ranking remains tentative.

## Eight previously studied patients

Across nine hours, B0, B1 and B4 detected 50.0%, 58.3% and 58.3% during seizures at the same target. Actual FA/h was 1.50, 1.69 and 1.05. With a 30-second margin, sensitivity rose to 62.5%, 70.8% and 70.8%.

The preferred model depends on calibration. At the stricter 0.5 target on new patients, B1 and B4 still caught 75%, but B1 had 0.42 FA/h versus B4’s 0.65. Compare at matched achieved rates on more seizure-free hours before choosing.

## Reproduce

Use the [Phase 1](background-ablation.md) caches. Train on the original 18 patients with 80 updates and seeds 7, 11 and 23. Reset history per file. Run `python fetch_background.py`, `python background_continuous.py`, then `python background_events.py`. The tables in `results/own/background/continuous/` include targets of 0.5, 1 and 2 FA/h and 95% intervals from 10,000 patient resamples. Rates use non-seizure hours.
