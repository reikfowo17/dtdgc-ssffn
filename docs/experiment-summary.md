# EEG experiments at a glance

**Recommendation.** Prioritize the background branch and Tri. The joint model lost its early advantage with longer training.

In the [B0–B5 background experiments](05-mang-pho/background-ablation.md), B4 averaged 64.02% AP versus 63.39% for B0. The gain varied by cohort, so keep B0 as the baseline.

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
