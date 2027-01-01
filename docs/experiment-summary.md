# EEG experiments at a glance

## SAGE-EEG (Seizure-Adaptive Guided Ensemble)

SAGE-EEG uses each patient's first labeled seizure and preceding background to personalize detection. A second classifier learns from other subjects. The retrospective evaluation covered 174 later seizures across 23 subjects.

| Detector | Comparison | Detected | False alarms per hour | Median delay |
|---|---|---:|---:|---:|
| [SAGE-EEG](05-mang-pho/nested-b4/README.md) | Primary detector | 158/174 | 1.001 | 7 s |
| [SAGE-EEG-LF](05-mang-pho/low-fa/README.md) | Lower false alarm rate | 150/174 | 0.502 | 8 s |
| [SAGE-EEG-NN](05-mang-pho/nested-b4/README.md) | Neural classifier alone | 148/174 | 0.950 | 7 s |

SAGE-EEG-LF produced 344 fewer false alarms than SAGE-EEG and missed eight additional seizures. Both evaluations used the same recordings.

## Baselines and earlier experiments

The [personalization baselines for SAGE-EEG](05-mang-pho/personal-b4/README.md) used the same test intervals. Patient-specific training (PS) had the lowest false alarm rate among these baselines (1.31/h). FT300 detected the most seizures (124/174).

[Leakage checks and clean B4 rerun](05-mang-pho/leakage-audit.md) cover the corrected chronological split, patient grouping and replication of the frozen result.

The [published CSVs](../results/published/) include the [unseen-patient results](../results/published/competitive/validation/summary.csv), [faster B4 pilot](../results/published/competitive/rapid_summary.csv) and [Tri comparison](../results/published/competitive/tri_summary.csv). Experiment scripts write to separate local folders.

**Recommendation.** Keep faster B4 as a research baseline. On [three unseen patients](05-mang-pho/rapid-validation.md) it caught 10/13 seizures at 0.80 FA/h with an 11-second median delay. The [pilot](05-mang-pho/rapid.md) caught 17/18 at 0.56 FA/h and 9 seconds on reused recordings.

In the [B0–B5 background experiments](05-mang-pho/background-ablation.md), B4 averaged 64.02% AP versus 63.39% for B0. The gain varied by cohort, so keep B0 as the baseline.

On [continuous EEG from four new patients](05-mang-pho/background-continuous.md), B1 and B4 detected the same three seizures. At the 1 FA/h target B4 had fewer false alarms, while B1 detected seizures sooner.

In the [B4 latency study](05-mang-pho/b4-latency.md), a five-second fast path sped up 12 of 39 matched detections across seeds and slightly increased false alarms.

[Weighting seizure onsets](05-mang-pho/b4-onset.md) lost detections at the 1 FA/h target. The median time saved on matched detections was zero for all three variants.

## How to read the results

- **Average precision (AP)** measures how well the model ranks seizure windows above normal windows. Higher is better.
- **Sensitivity** is the percentage of seizures detected.
- **FA/h** means false alarms per hour. Lower is better.

## Does DTDGC help?

We tested the same six patients at two training durations.

| Model | AP at 40 updates | AP at 160 updates |
|---|---:|---:|
| Full-size DTDGC with running normalization | 42.27% | 56.48% |
| Joint DTDGC with two spectral branches | 65.07% | 61.20% |
| Same model with DTDGC output removed | 60.80% | 75.38% |
| Background branch alone | 68.86% | 80.47% |
| Tri | 57.20% | **82.05%** |

Keeping DTDGC lowered AP for five of six patients after 160 updates. One of the three training runs accounted for most of the drop.

## Can we simplify Tri?

In a separate 24-patient experiment, the background branch alone scored **63.39% AP** versus **61.98%** for Tri, using 66% fewer parameters. The difference was too small to establish a clear winner.

## What happened on continuous EEG?

On [four new patients](05-mang-pho/fresh-chb-2026-12-30.md), reshuffling helped joint DTDGC. Two-sided change alone reproduced every combined detection at the same cutoff.

### Earlier pilot

At a target of one false alarm per hour, Tri and the background branch caught **2 of 4 seizures** in every run. Actual false alarms per hour averaged 1.41 for Tri and 1.01 for the background branch. Joint DTDGC missed all four seizures in one run. This pilot is too small to establish a winner.

See [why Tri missed two seizures](05-mang-pho/failure-study-2026-12-30.md), [longer training results](05-mang-pho/long-joint-2026-12-30.md), [earlier experiments](05-mang-pho/dtdgc-tri-study-2026-12-30.md) and [baseline comparisons](05-mang-pho/baseline-study-2026-12-30.md).
