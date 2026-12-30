# Why Tri missed two seizures

Tri ranked the typical seizure second around the 33rd percentile of non-seizure scores for CHB13 and the 5th for CHB14 across seeds. Lowering the threshold enough to catch either event would have produced roughly 19–33 false alarms per hour on its recording.

Power rose in over 90% of channel and frequency-band pairs for CHB10 and CHB11, but only 31% for CHB13 and 35% for CHB14. This motivated testing changes in both directions.

![Band power changes during each seizure relative to the preceding background](seizure-band-changes.svg)

## Continuous EEG

We calibrated on CHB07 and CHB08 at one false alarm per hour. Three seeds reused the same four seizures in five hours of EEG. Scoring allows a 30-second margin around each seizure.

| Detector | Seizures caught per run | Actual false alarms/hour |
|---|---|---:|
| Long Tri | 2, 2, 2 | 1.41 |
| Two-sided change from recent EEG | 2 (deterministic) | 0.40 |
| Combined | 2, 2, 3 | 0.47 |

The combination caught CHB10 every time and CHB14 **12 seconds into a 14-second seizure**. It retained CHB11 only once and always missed CHB13. We designed this test after inspecting these cases. Test on fresh recordings before choosing a detector.

## Which branches help?

Across 24 patients in four folds, removing background at inference cut average precision (AP) from 61.98% to 47.68%. Retraining without repetition scored 62.74%. Repetition helped Helsinki on average but hurt CHB-MIT and Siena. The overall difference was inconclusive. Training on recent background or absolute changes scored 54.77% and 52.31%.

## Why Joint DTDGC varied

Seed 11's raw branch fell from 78.41% to 32.07% AP between updates 110 and 120 during a burst of seizure examples. Its spectral branch stayed near 68%. On six patients' sampled excerpts, mean joint AP across three seeds was 61.20% with the original order, 74.84% with evenly spaced positives and 76.72% with random reshuffling within 40-update blocks. Order matters, but these runs do not establish why or show an improvement on continuous EEG.

With the [long-run artifacts](long-joint-2026-12-30.md) available, run `python branch_probe.py`, `python stability_probe.py` and `python failure_report.py` from the repo root. Tables are in `results/own/long/diagnostics/`.
