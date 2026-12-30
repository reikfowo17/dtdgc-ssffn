# Does keeping DTDGC help after longer training?

The early advantage disappeared by 80 updates. **Keep Tri and the single background branch as controls** when deciding whether DTDGC earns its extra computation.

## Same six patients, longer training

Scores are average precision (AP) in percent. Higher is better. Each fit used the same random windows, AdamW at 0.002 and batches of four. We reproduced the earlier 40-update runs, then continued each fit to 160 updates. These are short CPU runs even at 160 updates.

| Model or output | 40 updates | 80 updates | 160 updates |
|---|---:|---:|---:|
| Joint DTDGC, background and repetition | 65.07 | 70.47 | 61.20 |
| Same trained model, spectral outputs only | 60.80 | 72.96 | 75.38 |
| Two spectral branches trained alone | 56.53 | 75.60 | 76.55 |
| Tri | 57.20 | 73.94 | **82.05** |
| Background branch alone | 68.86 | 79.28 | 80.47 |
| Full DTDGC alone, running normalization | 42.27 | 58.46 | 56.48 |

At 160 updates, keeping DTDGC reduced AP in five of six patients. The paired average change was −14.19 points (descriptive 95% interval −24.59 to −3.74). This result depended heavily on the random seed.

| AP at 160 updates | Seed 7 | Seed 11 | Seed 23 |
|---|---:|---:|---:|
| Joint model | 73.03 | 37.32 | 73.23 |
| Its spectral outputs alone | 72.66 | 81.73 | 71.76 |

For seed 11, the raw EEG branch ranked seizure seconds below background on average in five patients. Its median within-patient score standard deviation was 11.22 versus 1.47 for the spectral mean. Those extreme scores dominated the joint output. A post-hoc check averaged probabilities at the same two-to-one spectral-to-raw weighting. This recovered some AP (69.32% across seeds).

## Continuous CHB-MIT recordings

We scored all 36,000 seconds from six complete files with the 160-update models. We calibrated each model and seed on CHB07/08 and evaluated CHB10/11/13/14. The evaluation files contain four seizures across five hours. The [previous calibration rule](dtdgc-tri-study-2026-12-30.md) stayed fixed. Each cell gives sensitivity in percent and actual false alarms per non-seizure hour. Target rates apply during calibration.

| Model | 0.5 target | 1 target | 2 target |
|---|---:|---:|---:|
| Joint DTDGC | 25 / 0.27 | 33.3 / 1.48 | 33.3 / 2.75 |
| Its spectral outputs alone | 50 / 1.41 | 50 / 1.54 | 50 / 2.42 |
| Two branches trained alone | 41.7 / 0.74 | 41.7 / 1.21 | 41.7 / 2.42 |
| Tri | 50 / 0.74 | 50 / 1.41 | 50 / 2.15 |
| Background alone | 41.7 / 0.20 | 50 / 1.01 | 50 / 1.61 |
| Full DTDGC alone | 8.3 / 0.00 | 33.3 / 0.54 | 41.7 / 2.08 |

At the 1 FA/h target, the joint model caught CHB10 and CHB11 for seeds 7 and 23 and missed everything for seed 11. Tri, the background branch and the joint model's spectral outputs caught CHB10 and CHB11 in all three runs. None recovered CHB13 or CHB14 at that target. These previously studied recordings are a pilot, and achieved false alarm rates differ.

## How to reproduce

Use the [earlier study's](dtdgc-tri-study-2026-12-30.md) data, caches and 40-update outputs. Train on 18 patients and evaluate every eighth second on the same six development patients. Average each patient's scores over three seeds, then across patients. The interval resamples six paired patients 10,000 times and omits training and selection uncertainty.

```powershell
python long_joint.py
python long_scores.py
python long_scores.py --files 7 8 10 11 13 14
python long_report.py
```

Outputs are under `results/own/long/`. The main joint model uses full DTDGC with a fixed identity gate. In the saved tables, `spectral` and `raw` are readouts of this model, `dual` and `running` are separately trained controls, `change` is the background branch and `late` averages the independently trained outputs. The wavelet calculation is shared across checkpoints during inference and checked against the original implementation on every recording.
