# Baseline experiments, 30 December 2026

## Decisions

- Compare EEGNet and TCN with causal running normalization against the original per-window normalization. Keep both conditions. In the initial six-patient screen the improvement was more consistent for EEGNet.
- For SpectralNet, balance patient/class pairs when pooling datasets. Use random sampling as the reference within each cohort. A larger replication below explains why the initial improvement should not be applied everywhere.
- Test eight seconds of TCN history again. Separate learned pooling, smoothing after prediction, and the history used for input normalization.
- Keep the original Tri recipe. Applying the SpectralNet sampling change to Tri reduced average precision (AP).
- Retain a standalone spectral control when evaluating fusion. The background branch already performs nearly as well as most combined models.

## Mixed-cohort screen

Train on CHB01–06, Helsinki eeg1/4/5/7/9/11 and Siena PN00/01/03/05/06/07. Score CHB07/08, eeg13/14 and PN09/10. One seizure-enriched excerpt per patient. Scores below are percentages, averaged within patient over seeds and then across patients. Every second is scored unless specified. AP uses grouped ties. The models share AdamW at 0.002 and 80 updates of 16 examples. Seeds are 7, 11 and 23 unless marked. This is a new pooled experiment and differs from the earlier within-cohort screens.

| Model | Change | AUROC before → after | AP before → after | Paired AP gain in points (95% interval) | Patients gaining AP |
|---|---|---:|---:|---:|---:|
| EEGNet | Running normalization | 54.39 → 70.71 | 31.15 → 56.20 | +25.05 (8.16, 42.88) | 5/6 |
| TCN | Running normalization | 66.79 → 74.40 | 43.44 → 61.55 | +18.11 (−4.68, 37.80) | 4/6 |
| SpectralNet | Balanced sampling | 83.59 → 92.49 | 59.65 → 86.89 | +27.24 (11.64, 46.45) | 5/6 |
| Tri | Balanced sampling | 89.10 → 81.44 | 81.36 → 72.23 | −9.13 (−15.23, −3.03) | 1/6 |

Intervals resample six paired patients 10,000 times after averaging seeds. They omit training and model selection uncertainty. Running statistics use each channel from the excerpt start through the current second. Scoring occurs at the end of that second. Each recording resets all state. Patient-uniform sampling alone yielded 56.53 AP for SpectralNet and 80.34 for Tri.

## Replication across 24 patients

Four folds per dataset, holding out positions (1,5), (2,6), (3,7), (4,8) in the ordered eight-patient lists. In pooled training each fold holds out the same positions in all three datasets. The 80-update budget stays fixed, so pooled fits see fewer draws per training patient. Each patient is scored out of fold once per seed. The original six screen patients are included here.

| SpectralNet AP | Within cohort, random | Within cohort, balanced | Pooled, random | Pooled, balanced |
|---|---:|---:|---:|---:|
| CHB-MIT | 67.24 | 69.91 | 49.15 | 69.85 |
| Helsinki | 61.63 | 58.19 | 51.34 | 56.47 |
| Siena | 65.46 | 64.29 | 42.96 | 57.44 |
| Mean | **64.77** | 64.13 | 47.82 | **61.25** |

Balancing gained 13.44 points on pooled data (18/24 patients improved), versus −0.64 within cohort (13/24 improved). Pooled balanced training still trailed within-cohort random training on average. Sampling patients and classes uniformly also changes the expected contribution of each dataset. This design cannot isolate which of these changes explains the gain.

## Short CPU sweeps

Seed 7, eight windows per update, evaluation at seconds 0, 8, 16, … of each excerpt. These are pilot **updates**, not epochs. All rows below use the same six evaluation patients. The development grid was inspected directly. Its maxima are exploratory.

| Model | AP at 0.002, 40 updates | Patient-uniform | Patient/class-uniform | Running norm | Highest AP in 3 × 3 grid | LR / updates |
|---|---:|---:|---:|---:|---:|---|
| EEGNet | 30.24 | 37.55 | 33.83 | 48.49 | 34.91 | 0.01 / 30 |
| TCN | 39.24 | 42.19 | 28.75 | 64.29 | 42.37 | 0.001 / 60 |
| DTDGC | 38.50 | 41.96 | 34.07 | 41.30 | 39.38 | 0.003 / 60 |
| DeepConvNet | 34.71 | 31.95 | 31.13 | 42.63 | 37.13 | 0.01 / 60 |

The grid uses window normalization and random sampling. It crosses 0.001, 0.003 and 0.01 with 15, 30 and 60 updates. Random and patient-uniform training use the positive weight implied by their respective sampling distributions. Patient/class sampling gives equal expected class mass and unit positive weight.

| Normalization or added input, 40 updates | EEGNet AP | TCN AP |
|---|---:|---:|
| Training-set channel statistics | 23.63 | 24.31 |
| Trailing 60-second median of per-second medians and MADs | 35.55 | 40.56 |
| Window normalization plus linear log-amplitude head | 22.29 | 19.55 |
| Trailing 4 / 8 / 16-second normalization | 28.04 / 30.02 / 28.81 | 28.06 / 31.77 / 35.00 |

## Temporal context and branch transfer

For the end-to-end test, train against the final label using the mean logits of all seconds in the trailing interval. Repeat the first second to fill missing context at the start. The number of target examples stays fixed. Longer intervals process more raw data. One seed, 24 updates of four targets, all seconds evaluated.

| AP | 1 s | 4 s | 8 s | 16 s |
|---|---:|---:|---:|---:|
| EEGNet | 27.41 | 28.76 | 35.22 | 26.95 |
| TCN | 31.59 | 46.58 | 49.75 | 49.27 |

A separate postprocessing test averaged existing logits over trailing windows with a shorter history at the start. On the three-seed 80-update models, 16-second smoothing raised AP from 56.20 to 73.68 for running-normalized EEGNet and from 61.55 to 72.68 for running-normalized TCN. Balanced SpectralNet reached 90.43 AP with eight seconds of smoothing. Detection delay still needs separate evaluation.

The next table averages logits with Tri's power-plus-background branch, power-plus-repetition branch, or both. It uses the default sampling and input recipe and matched seeds. DTDGC and DeepConvNet have only seed 7. No branches were jointly retrained with the raw models.

| AP | Base | + Background | + Repetition | + Both |
|---|---:|---:|---:|---:|
| EEGNet | 31.15 | 79.07 | 47.60 | 78.44 |
| TCN | 43.44 | 80.33 | 50.39 | 79.35 |
| DTDGC | 39.96 | 80.21 | 48.33 | 79.07 |
| DeepConvNet | 34.44 | 79.44 | 48.14 | 79.40 |
| SpectralNet | 59.65 | 82.51 | 56.36 | 80.00 |

The background branch scored 78.93 AP alone, repetition 47.60 and both together 78.14 across three seeds. This limits the evidence for complementary information from raw models.

## Continuous CHB-MIT pilot

Only one seizure-containing file per patient was available. CHB10/11/13/14 contribute four seizures in five hours with 4.968 non-seizure hours. They were excluded from training and threshold fitting. Their excerpts have been studied before. The repository's event scorer uses a 30-second collar, so reported latency may be negative. We used causal W-EWMA, ten-second probability smoothing and three-second persistence.

A linear model on channel log standard deviations and first and second differences used four inner folds on CHB01–08. It selected 0.003 and 60 full-batch epochs from nine configurations. Its mean validation sensitivity across budgets was 75%. After refitting on all eight, it produced no test alarms. The original coarse threshold grid also missed all four seizures for both SpectralNet variants across all seeds. The latter used CHB07/08 for calibration.

After reviewing those failures, we tried a finer grid of tail probabilities from 0 to 0.4 in steps of 0.005. Among thresholds meeting the validation FA/h budget and at most 5% time in alarm, maximize sensitivity, breaking ties toward the less restrictive threshold. This changed multiple choices at once. The following check is exploratory.

| Model | 0.5 target | 1 target | 2 target |
|---|---:|---:|---:|
| SpectralNet, random | 0% / 0.00 | 0% / 0.00 | 8.3% / 0.13 |
| SpectralNet, balanced | 8.3% / 0.13 | 25% / 0.27 | 50% / 0.40 |
| EEGNet, window | 0% / 1.21 | 0% / 1.61 | 0% / 2.42 |
| EEGNet, running | 0% / 0.00 | 0% / 0.00 | 0% / 0.20 |
| TCN, window | 0% / 0.00 | 0% / 0.00 | 0% / 0.00 |
| TCN, running | 0% / 0.00 | 0% / 0.00 | 25% / 0.20 |

Cells give sensitivity and actual false alarms per non-seizure hour. The spectral rows average three seeds on the same four events. At the highest target, balanced SpectralNet detected CHB10 and CHB11 in every seed, with median latency 12 seconds. CHB13 and CHB14 were missed.

EEGNet and TCN used seed 7 with the same calibration files and rule. Running normalization reduced EEGNet false alarms but EEGNet missed every event. TCN with running normalization detected CHB11 ten seconds after onset at the highest target. Its window-normalized counterpart generated no alarms. The large excerpt gains did not carry over consistently to event detection.

For the next continuous run, prioritize more patients for threshold calibration, include seizure-free files and freeze the calibration rule before evaluation. Compare the original model against running-normalized TCN and both SpectralNet sampling conditions at matched training budgets. Include eight-second pooling as a separate factor and measure its latency.

The full seven-group nested benchmark requires the complete CHB-MIT and Helsinki cohorts. This checkout contains only 12 CHB and eight Helsinki recordings and lacks the previously documented nested training script. These pilot measurements cannot establish full-cohort S or a ranking for the paper.

## Reproduction

Run from the repository root using the project environment with edfio and the excerpt caches described in [CHB screening](screen_report.md) and [external screening](external_report.md). The scripts use CPU and reuse saved checkpoints. To rerun after changing the training code, use a fresh results directory. The full-resolution and subsampled runs have separate files.

```powershell
python baseline_study.py deepconvnet dtdgc
python baseline_study.py eegnet tcn --variants running window --seeds 7 11 23
python baseline_study.py spectral tri --variants window patient balanced --seeds 7 11 23
python baseline_study.py eegnet tcn --variants window amp patient balanced running channel mad span4 span8 span16 --steps 40 --stride 8 --batch 8
python baseline_study.py dtdgc deepconvnet --variants window patient balanced running --steps 40 --stride 8 --batch 8
python baseline_study.py eegnet tcn dtdgc deepconvnet --lr .001 .003 .01 --steps 15 30 60 --stride 8 --batch 8
python context_pilot.py
python baseline_report.py
python spectral_replication.py
python spectral_replication.py --pooled
python continuous_pilot.py
python spectral_continuous.py
python raw_continuous.py
python threshold_pilot.py spectral eegnet tcn
```

Local files under the ignored results directory include the following.

- `baselines/summary.csv`, `patients.csv` and `paired.csv` give aggregate, patient and paired scores. The first and last loss columns are means over ten training steps. BCE is unweighted evaluation loss. The per-patient file repeats the base model's parameter count and whole evaluation time for each derived score. Concurrent workloads make these timings unsuitable for speed comparisons.
- `baselines/stride8_b8/` contains the short sweeps. `baselines/stride1_b4/` contains the end-to-end context experiment.
- `replication/spectral.csv` and `replication/pooled.csv` contain all 144 patient-seed-condition rows per protocol.
- `continuous/validation.csv` and `test.csv` cover the linear pilot. `spectral.csv` records the original calibration. The files ending in `thresholds.csv` contain the finer-grid follow-up.
