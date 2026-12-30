# DTDGC and Tri experiments, 30 December 2026

**Follow-up.** The [160-update experiment](long-joint-2026-12-30.md) supersedes the initial recommendation below.

**Recommendation.** Advance the ungated, jointly trained DTDGC and two spectral branches to a longer matched run. Retain the two branches alone and the spectral outputs of the joint model as controls. The initial effect is uncertain. Keep Tri at 0.002 as a reference and include 0.001 in calibration because it reduced continuous false alarms.

## Question and scope

Does DTDGC contribute useful information beyond Tri's background and waveform-repetition branches? We tested input normalization, temporal context, spectral feature integration, learning rate, training duration, an onset-weighted objective, shared background estimates and branch removal. Existing comparison models from the [baseline study](baseline-study-2026-12-30.md) were reused as context. All new training focused on DTDGC and Tri variants.

The local default DTDGC uses width 32, 16 features, the legacy wavelet bank and legacy temporal block. It has 165,662 parameters. The benchmark architecture uses width 64, 56 features, scales150 and ModernTCN with 1,414,821 parameters. We verified the parameter counts. The earlier small CPU sweep used the default constructor. Results below label the two sizes separately.

All excerpt experiments use the existing seizure-enriched recordings from 8 CHB-MIT, 8 Helsinki and 8 Siena patients. In the initial split, we train on the first six patients per cohort and evaluate CHB07/08, eeg13/14 and PN09/10. Each patient contributes equally after averaging seeds 7, 11 and 23 unless stated. AP means average precision in percent. Paired intervals resample patients 10,000 times after seed averaging. They omit model selection and training uncertainty. The project has examined these patients before.

## Full-size DTDGC and joint training

We trained the full model and controls on identical batches for a short CPU screen. AdamW at 0.002, 40 updates of four windows, every eighth evaluation second. Only 160 sampled training examples per fit. This checks behavior early in training. The training duration, data coverage and sampling differ from the previous continuous benchmark.

The two-branch model takes power and its deviation from the patient background in one branch, and power with repetition features in the other. In the joint network, their two 32-dimensional hidden states control 112 multipliers on the fused DTDGC representation before classification. Each multiplier starts at one and is bounded between zero and two by adding one to a tanh output. We average the three logits during training and apply class-weighted BCE to both the average and individual logits. The joint model has 1,441,991 parameters. An additional control freezes the initially zero gate weights and biases, preserving the initial network and random draws.

| Model or readout | AUROC | AP |
|---|---:|---:|
| Full DTDGC, window normalization | 55.58 | 35.19 |
| Full DTDGC, running normalization | 51.97 | 42.27 |
| Tri | 70.54 | 57.20 |
| Two spectral branches trained alone | 72.19 | 56.53 |
| Separate DTDGC and spectral models, equal branch weights | 65.48 | 48.46 |
| Joint model, all outputs | 75.82 | 59.39 |
| Joint model, gated DTDGC output only | 74.80 | 57.44 |
| Joint model, spectral outputs only | 74.62 | 60.30 |
| Ungated joint model, all outputs | **80.93** | **65.07** |
| Ungated joint model, DTDGC output only | 73.78 | 60.13 |
| Ungated joint model, spectral outputs only | 75.48 | 60.80 |

The joint model gained 2.86 AP points over the separately trained two-branch control, with a descriptive interval from −3.72 to +9.00 and gains on four of six patients. Its two spectral outputs averaged 0.91 points higher than the combined output. Their forward pass can omit DTDGC entirely. The gated raw output still depends on the spectral hidden states. These readout comparisons by themselves cannot identify a benefit from the gate.

We added the ungated control after inspecting the first results. It performed best. Joint training with a fixed identity gate gained 8.54 AP points over the separately trained two-branch control (−0.97 to +17.30, four of six patients). Keeping DTDGC at inference added 4.27 points over the same joint model's spectral outputs (−5.83 to +13.65). Enabling the learned gate reduced AP by 5.68 points (−12.62 to +1.04). All three intervals include zero.

| AP by seed | 7 | 11 | 23 |
|---|---:|---:|---:|
| Two branches trained alone | 61.59 | 25.89 | 82.12 |
| Ungated joint, spectral outputs only | 67.33 | 33.07 | 82.01 |
| Ungated joint, all outputs | 66.97 | 65.72 | 62.53 |
| Gated joint, all outputs | 67.74 | 43.57 | 66.87 |

Most of the gain from keeping DTDGC comes from seed 11. It reduced AP for seed 23. The shorter run may be measuring early optimization stability. The next comparison should hold out patients for tuning, use equal training budgets and evaluate continuous recordings at matched false alarm rates.

## Compact DTDGC and temporal history

The next table uses 80 updates of 16 windows and scores every second on the same six patients. Columns show AP after a trailing mean of the trained model's logits. History restarts per excerpt, using all available seconds at the start.

| Model | 1 s | 4 s | 8 s | 16 s |
|---|---:|---:|---:|---:|
| Compact DTDGC, per-second normalization | 41.39 | 48.85 | 53.02 | 55.69 |
| Compact DTDGC, running normalization | 69.70 | 80.63 | 84.93 | 86.58 |
| Original Tri | 81.36 | 84.49 | 85.18 | 84.84 |
| Tri, LR 0.001 | 82.92 | 87.17 | 88.00 | 87.50 |
| Two spectral branches | 80.43 | 85.00 | 86.39 | 86.87 |
| Background branch alone | 82.86 | 87.66 | 88.71 | 88.53 |

Running normalization uses channel means and variances through the current second, resetting on each recording. It gained 28.31 AP points over per-second normalization (6.95 to 51.07, five of six patients). Adding the running-normalized model's logit to the two spectral logits with equal weights increased unsmoothed AP from 80.43 to 82.90 (+2.47 points, 0.89 to 4.15, six of six). The window-normalized version reduced AP to 78.85. This is a different model and training budget from the full-size experiment.

A separate seed-7 run trained through the temporal average, scoring the final label with the preceding and current raw windows. The first second repeats for missing context. At 24 updates of four targets, compact DTDGC achieved 31.78, 44.80, 51.18 and 55.95 AP for 1, 4, 8 and 16 seconds respectively. Longer history increases computation per target. This experiment uses per-second normalization.

## Tri recipe and architecture

The initial six-patient AP sweep crossed learning rate and training duration with fixed random sampling and class-weighted loss.

| AdamW learning rate | 80 updates | 240 updates |
|---|---:|---:|
| 0.001 | 82.92 | 82.53 |
| 0.002 | 81.36 | 79.80 |
| 0.003 | 79.87 | 78.75 |

The next check repeats selected variants over all 24 patients. Each fold holds out positions (1,5), (2,6), (3,7) or (4,8) in every cohort simultaneously. Each fit trains on 18 patients. The original six are included and the evaluation uses different folds. All configurations use 80 updates of 16 windows.

| Model | Params | CHB AP | Helsinki AP | Siena AP | Mean AP | Paired change vs Tri (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| Tri | 29,547 | 67.33 | 60.03 | 58.57 | 61.98 | — |
| Tri, LR 0.001 | 29,547 | 67.68 | 59.03 | 57.76 | 61.49 | −0.48 (−1.73, 0.85) |
| Tri, shared background | 29,547 | 67.67 | 60.03 | 58.91 | 62.21 | +0.23 (−0.21, 0.69) |
| Tri, onset-weighted | 29,547 | 67.25 | 59.80 | 58.31 | 61.78 | −0.19 (−0.63, 0.31) |
| Two branches, omit standalone power | 19,890 | 73.54 | 60.34 | 55.63 | 63.17 | +1.19 (−1.47, 4.17) |
| Background branch alone | 10,017 | 73.83 | 58.61 | 57.74 | 63.39 | +1.42 (−2.17, 6.16) |

Shared background averages each channel's log background with the across-channel median per band. Onset weighting doubles the relative weight of the first ten positive seconds per event, renormalizing to preserve total positive weight. The two smaller models keep power as an input. The single background branch saves 66% of Tri's parameters and avoids repetition feature extraction at inference. Its mean gain comes primarily from CHB-MIT. None of the intervals excludes zero.

## Continuous recording check

The models trained on excerpts use complete CHB07/08 files for threshold calibration and complete CHB10/11/13/14 files for evaluation. The test set covers five hours, four events and 4.968 non-seizure hours. These files were used in previous pilots. We retained the finer threshold rule from the previous baseline study, causal W-EWMA, ten-second probability smoothing, three-second persistence and the repository's 30-second event collar. Each threshold maximizes calibration sensitivity under its FA/h budget and a 5% calibration alarm-time limit. Ties favor the less restrictive threshold.

Cells show sensitivity in percent / actual false alarms per non-seizure hour. Target rates only constrain calibration. There are four unique seizures across all three seeds.

| Model | 0.5 target | 1 target | 2 target |
|---|---:|---:|---:|
| Tri, 80 updates | 41.7 / 0.74 | 50 / 0.94 | 50 / 1.95 |
| Tri, 240 updates | 50 / 0.94 | 50 / 1.68 | 50 / 2.82 |
| Tri, LR 0.001 | 50 / 0.27 | 50 / 0.27 | 50 / 1.27 |
| Tri, shared background | 41.7 / 0.54 | 50 / 0.67 | 50 / 1.68 |
| Tri, onset-weighted | 41.7 / 0.47 | 50 / 0.67 | 50 / 1.41 |
| Background only | 50 / 0.40 | 50 / 1.48 | 50 / 2.48 |
| Repetition branch only | 16.7 / 1.68 | 16.7 / 1.68 | 25 / 1.95 |
| Two branches | 50 / 0.94 | 50 / 1.54 | 50 / 3.42 |

At the 1 FA/h target, both Tri learning rates detected CHB10 and CHB11 and missed CHB13 and CHB14 in every seed. Reducing the learning rate cut total false alarms across seed runs from 14 to 4. This finding is useful for a follow-up on a larger cohort. The small number of events, previously examined recordings and variability across seeds limit generalization.

### Compact DTDGC contribution on continuous files

This separate check uses only seed 7. The full-size joint model has only excerpt results. The fusion rows use independently trained models, averaging the compact DTDGC logit with each of the two spectral branch logits at equal weight before calibration.

| Model | 0.5 target | 1 target | 2 target |
|---|---:|---:|---:|
| Compact DTDGC, window | 0 / 0.00 | 0 / 0.00 | 0 / 0.20 |
| Compact DTDGC, running | 50 / 0.81 | 50 / 1.41 | 50 / 1.41 |
| Running with extra 16-second logit averaging | 0 / 0.20 | 25 / 0.20 | 50 / 0.81 |
| Two spectral branches | 50 / 0.20 | 50 / 0.40 | 50 / 2.21 |
| Two branches plus window-normalized DTDGC | 50 / 0.20 | 50 / 0.20 | 50 / 0.60 |
| Two branches plus running-normalized DTDGC | 50 / 0.20 | 50 / 0.60 | 50 / 1.21 |

Running normalization recovered two detections for compact DTDGC alone. Neither fusion increased sensitivity over the two spectral branches. Extra smoothing increased excerpt AP but cost one detection at the 1 FA/h target. Thresholds were calibrated separately and achieved rates differ, so these data do not support a sensitivity gain at a fixed actual FA/h.

## Reproduce

Use the environment and cached excerpts from the [baseline study](baseline-study-2026-12-30.md). Run from the repository root. All new predictions, checkpoints and tables are local under the ignored results folder. Scripts reuse previously completed fits.

```powershell
python baseline_study.py dtdgc --variants running window --seeds 7 11 23
python context_pilot.py
python own_study.py dual shared onset change repeat tri
python own_folds.py
python full_dtdgc.py
python own_continuous.py
python own_continuous.py --slower
python own_raw_events.py
python own_report.py
```

- `results/own/summary.csv` and `paired.csv` contain the compact DTDGC, Tri and smoothing comparisons.
- `results/own/full/patients.csv` and `patients_summary.csv` cover the benchmark architecture and joint readouts.
- `results/own/replication.csv` and `replication_summary.csv` contain the four-fold results.
- `results/own/continuous/` contains per-event measurements, calibration thresholds, latencies, saved scores and summaries. A negative latency is permitted by the event collar.

The full nested benchmark remains outstanding. The checkout contains 12 CHB-MIT and eight Helsinki recordings, and lacks the documented full nested training script. These experiments do not establish a new benchmark S.
