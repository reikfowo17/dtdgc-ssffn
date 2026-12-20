# CP First versus Matched Multi analysis

Generated from the verified 360-run output on 20 December 2026.

## Scope and verification

The analysis compares Limited First and Matched Multi source sampling for five architectures, three seeds, 24 CHB-MIT case IDs, 23 independent subjects, and 174 held-out seizures. Each pair uses the same test labels and second-level coordinates. The verified test stream contains 2,491,198 seconds, 10,129 ictal seconds, and 689.185833 background hours.

Thresholds for 1 FA/h and 2 FA/h were selected separately for each held-out case from the other subjects. This is a post-hoc cross-fold calibration of saved predictions. It is not strict nested validation because the original CP training folds can still contain the target subject in another fold when the calibration pool is assembled.

Window metrics average 24 case IDs within each seed. Continuous metrics pool counts across all cases within each seed. We report the mean across seeds 7, 11 and 23. Latency is the mean of three medians among detected seizures only. Sensitivity uses a 30 s collar on both sides, alarm gap below 30 s and 300 s splits for false alarms. Event-F1 uses a separate rule: 30 s before and 60 s after onset and offset respectively, gap below 90 s and 300 s splits. See `src/fa_calibration.py:103-122`. Alarm time includes merged gaps and uses all test seconds as denominator.

## Window metrics (%)

AP and AUROC use saved float32 probabilities. Saturation affects ranking, notably for Original: using logits instead gives AP 16.22% and 17.29%. See both versions in [means.csv](means.csv). Alarm calibration uses float64 tails from logits.

| Model | First AUROC | Multi AUROC | Change | First AP | Multi AP | Change |
|---|---:|---:|---:|---:|---:|---:|
| Original DTDGC | 79.33 | 79.05 | -0.28 | 12.65 | 13.54 | +0.89 |
| V1 + CC | 83.79 | 83.16 | -0.63 | 21.52 | 23.57 | +2.05 |
| EEGNet | 84.22 | 84.65 | +0.43 | 25.83 | 25.15 | -0.68 |
| DeepConvNet | 81.48 | 84.87 | +3.39 | 23.71 | 25.31 | +1.60 |
| TCN | 83.69 | 83.42 | -0.27 | 16.81 | 18.38 | +1.57 |

## Continuous detection at calibrated operating points

| Model | Point | First sensitivity | Multi sensitivity | First FA/h | Multi FA/h | First Event-F1 | Multi Event-F1 | First latency (s) | Multi latency (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original DTDGC | 1FA/h | 21.5 | 28.2 | 1.21 | 1.23 | 11.1 | 14.0 | 22.0 | 17.0 |
| V1 + CC | 1FA/h | 23.8 | 23.9 | 1.09 | 1.52 | 12.8 | 11.0 | 30.5 | 35.0 |
| EEGNet | 1FA/h | 24.5 | 25.1 | 1.29 | 1.23 | 11.8 | 12.1 | 26.3 | 25.8 |
| DeepConvNet | 1FA/h | 25.3 | 26.2 | 1.13 | 1.07 | 12.5 | 13.7 | 18.0 | 19.0 |
| TCN | 1FA/h | 21.5 | 27.0 | 1.38 | 1.18 | 10.2 | 13.5 | 22.7 | 17.3 |
| Original DTDGC | 2FA/h | 33.5 | 32.2 | 2.06 | 1.97 | 11.0 | 11.0 | 20.7 | 16.0 |
| V1 + CC | 2FA/h | 25.1 | 29.1 | 2.05 | 2.60 | 8.7 | 9.1 | 21.3 | 27.0 |
| EEGNet | 2FA/h | 30.8 | 31.0 | 2.17 | 2.34 | 9.7 | 9.9 | 12.3 | 17.3 |
| DeepConvNet | 2FA/h | 29.1 | 29.9 | 2.16 | 2.13 | 9.3 | 10.0 | 14.5 | 11.7 |
| TCN | 2FA/h | 29.3 | 33.0 | 2.14 | 2.20 | 9.1 | 10.5 | 16.3 | 16.2 |

Sensitivity and Event-F1 are percentages. The FA/h column gives the observed rate per background hour.

## Alarm time and short seizures

Alarm time as % of all test seconds. Short hits are the average number of seizures detected out of 60 shorter than 30 s. Zero-hit counts subjects out of 23. Each cell gives First / Multi.

| Model | Target | Alarm % | Short hits | Zero-hit |
|---|---|---:|---:|---:|
| Original DTDGC | 1FA/h | 1.77 / 0.77 | 2.67 / 8.33 | 9.00 / 7.00 |
| V1 + CC | 1FA/h | 1.29 / 1.39 | 3.00 / 6.67 | 8.67 / 7.67 |
| EEGNet | 1FA/h | 2.14 / 1.75 | 0.67 / 1.67 | 7.67 / 6.67 |
| DeepConvNet | 1FA/h | 1.87 / 1.52 | 2.67 / 2.00 | 6.33 / 6.00 |
| TCN | 1FA/h | 2.34 / 1.09 | 1.00 / 4.67 | 9.00 / 7.67 |
| Original DTDGC | 2FA/h | 2.83 / 1.46 | 9.33 / 10.00 | 6.33 / 5.00 |
| V1 + CC | 2FA/h | 2.67 / 2.38 | 1.67 / 8.00 | 8.00 / 4.33 |
| EEGNet | 2FA/h | 3.46 / 3.12 | 3.67 / 5.00 | 5.67 / 5.00 |
| DeepConvNet | 2FA/h | 3.03 / 2.19 | 3.00 / 4.00 | 5.00 / 5.00 |
| TCN | 2FA/h | 4.24 / 3.14 | 4.00 / 7.33 | 6.33 / 5.67 |

## Paired subject analysis

We combine chb01 and chb21 before computing event rates and average their window metrics. We average seeds within each person. Each of the 23 subjects then has equal weight. Intervals are pointwise percentile bootstrap intervals for the mean difference (10,000 draws, RNG seed 0). Two-sided Wilcoxon signed-rank tests use exact sign permutations with midranks and omit zero differences. Holm covers 90 exploratory contrasts: five within-model differences and four V1 + CC interactions for ten endpoints (AUROC, AP and four event metrics at each budget). No adjusted p is below 0.05. Inference is conditional on the fitted folds and chosen thresholds.

![Patient-level changes, 95% intervals](cp_matched_multi_effects.png)

| Metric | Model | Multi minus First | 95% CI | Raw p | Holm p |
|---|---|---:|---:|---:|---:|
| window auc | Original DTDGC | -0.326 pp | [-1.946, +1.283] | 0.8229 | 1.0000 |
| window auc | V1 + CC | -0.679 pp | [-2.498, +0.961] | 0.8932 | 1.0000 |
| window auc | EEGNet | +0.376 pp | [-0.378, +1.187] | 0.5399 | 1.0000 |
| window auc | DeepConvNet | +3.341 pp | [+1.541, +5.277] | 0.0021 | 0.1880 |
| window auc | TCN | -0.311 pp | [-2.159, +1.308] | 0.7090 | 1.0000 |
| window ap | Original DTDGC | +0.808 pp | [-1.218, +2.720] | 0.1511 | 1.0000 |
| window ap | V1 + CC | +1.987 pp | [-0.402, +4.213] | 0.0384 | 1.0000 |
| window ap | EEGNet | -0.872 pp | [-3.287, +0.857] | 0.6221 | 1.0000 |
| window ap | DeepConvNet | +1.492 pp | [-0.156, +3.054] | 0.0698 | 1.0000 |
| window ap | TCN | +1.571 pp | [-0.025, +3.629] | 0.3447 | 1.0000 |
| 1FA/h sens | Original DTDGC | +6.219 pp | [-2.039, +14.753] | 0.1016 | 1.0000 |
| 1FA/h sens | V1 + CC | +0.160 pp | [-8.557, +8.856] | 0.8989 | 1.0000 |
| 1FA/h sens | EEGNet | +0.111 pp | [-3.685, +3.079] | 0.5000 | 1.0000 |
| 1FA/h sens | DeepConvNet | +0.936 pp | [-1.400, +3.188] | 0.4609 | 1.0000 |
| 1FA/h sens | TCN | +6.932 pp | [+2.367, +12.367] | 0.0117 | 0.9844 |
| 1FA/h f1 | Original DTDGC | +1.226 pp | [-5.634, +7.530] | 0.3736 | 1.0000 |
| 1FA/h f1 | V1 + CC | +1.291 pp | [-5.538, +7.944] | 0.6477 | 1.0000 |
| 1FA/h f1 | EEGNet | +0.179 pp | [-3.538, +3.551] | 0.7195 | 1.0000 |
| 1FA/h f1 | DeepConvNet | +1.008 pp | [-3.128, +5.177] | 0.7380 | 1.0000 |
| 1FA/h f1 | TCN | +1.041 pp | [-2.632, +4.699] | 0.5171 | 1.0000 |
| 1FA/h fah | Original DTDGC | +0.075 FA/h | [-0.090, +0.224] | 0.0646 | 1.0000 |
| 1FA/h fah | V1 + CC | -0.006 FA/h | [-0.915, +1.203] | 0.1327 | 1.0000 |
| 1FA/h fah | EEGNet | +0.114 FA/h | [-0.401, +0.858] | 0.8904 | 1.0000 |
| 1FA/h fah | DeepConvNet | -0.160 FA/h | [-0.471, +0.082] | 0.8987 | 1.0000 |
| 1FA/h fah | TCN | -0.249 FA/h | [-1.061, +0.210] | 0.0136 | 1.0000 |
| 1FA/h alarm | Original DTDGC | -0.813 pp | [-2.552, +0.095] | 0.0749 | 1.0000 |
| 1FA/h alarm | V1 + CC | -0.001 pp | [-0.756, +0.890] | 0.2467 | 1.0000 |
| 1FA/h alarm | EEGNet | -0.271 pp | [-1.045, +0.300] | 0.5600 | 1.0000 |
| 1FA/h alarm | DeepConvNet | -0.524 pp | [-1.380, +0.044] | 0.2615 | 1.0000 |
| 1FA/h alarm | TCN | -1.177 pp | [-3.921, +0.282] | 0.0093 | 0.7976 |
| 2FA/h sens | Original DTDGC | -2.594 pp | [-5.662, +0.199] | 0.1602 | 1.0000 |
| 2FA/h sens | V1 + CC | +4.756 pp | [-2.222, +13.118] | 0.7485 | 1.0000 |
| 2FA/h sens | EEGNet | -0.389 pp | [-4.122, +4.341] | 0.5234 | 1.0000 |
| 2FA/h sens | DeepConvNet | +1.311 pp | [-1.924, +5.241] | 0.6465 | 1.0000 |
| 2FA/h sens | TCN | +3.837 pp | [-0.547, +8.226] | 0.1218 | 1.0000 |
| 2FA/h f1 | Original DTDGC | +2.296 pp | [-1.142, +6.251] | 0.4524 | 1.0000 |
| 2FA/h f1 | V1 + CC | +7.851 pp | [+2.861, +12.574] | 0.0036 | 0.3123 |
| 2FA/h f1 | EEGNet | +2.055 pp | [-0.812, +5.074] | 0.2413 | 1.0000 |
| 2FA/h f1 | DeepConvNet | +0.384 pp | [-3.038, +3.803] | 0.9563 | 1.0000 |
| 2FA/h f1 | TCN | +2.788 pp | [-1.809, +7.367] | 0.1982 | 1.0000 |
| 2FA/h fah | Original DTDGC | +0.034 FA/h | [-0.254, +0.355] | 0.5803 | 1.0000 |
| 2FA/h fah | V1 + CC | -0.141 FA/h | [-1.619, +1.837] | 0.0958 | 1.0000 |
| 2FA/h fah | EEGNet | +0.482 FA/h | [-0.634, +2.348] | 0.0794 | 1.0000 |
| 2FA/h fah | DeepConvNet | -0.168 FA/h | [-0.644, +0.213] | 0.5235 | 1.0000 |
| 2FA/h fah | TCN | +0.033 FA/h | [-0.568, +0.907] | 0.1207 | 1.0000 |
| 2FA/h alarm | Original DTDGC | -1.017 pp | [-2.921, +0.070] | 0.0196 | 1.0000 |
| 2FA/h alarm | V1 + CC | -0.619 pp | [-2.570, +1.242] | 0.1601 | 1.0000 |
| 2FA/h alarm | EEGNet | +0.013 pp | [-1.407, +1.876] | 0.0254 | 1.0000 |
| 2FA/h alarm | DeepConvNet | -1.039 pp | [-2.827, +0.099] | 0.6010 | 1.0000 |
| 2FA/h alarm | TCN | -0.906 pp | [-3.853, +1.221] | 0.1424 | 1.0000 |

## Interpretation

- DeepConvNet is the clearest Multi gain in window discrimination: +3.34 AUROC points with a 95% bootstrap interval of [+1.54, +5.28] points. The Holm-adjusted p-value is 0.188, so this is not a family-wise significant result under the 90-comparison correction.
- V1 + CC gains 1.99 AP points by subject, but its AUROC change is -0.68 points. At target 1 FA/h, pooled sensitivity changes by +0.19 points and pooled Event-F1 by -1.77 points. With the fixed 10 s average and threshold 0.5, sensitivity rises from 67.62% to 81.03%, but alarm time rises from 18.25% to 28.86%.
- Original has the largest pooled sensitivity gain at target 1 FA/h (+6.70 points). TCN has the largest subject-average gain (+6.93 points, raw p=0.0117, Holm p=0.9844).
- Matching label counts does not match the amount of unique raw EEG under overlapping 5 s contexts. Session diversity and context coverage can both change.

## Why the averages differ

DeepConvNet improves AUROC in 18 of 23 subjects and in all three seed averages (+3.27, +4.42, +2.49 percentage points). Yet the number of detected seizures at target 1 FA/h changes by +7, 0 and -2. Better ranking of seconds translates into few extra detected seizures.

V1 + CC improves AUROC in 14 of 23 subjects, but large losses on chb05, chb14 and chb15 (-9.47, -10.30 and -10.79 points) outweigh smaller gains. AUROC changes by -3.11, -0.38 and +1.60 points across seeds. AP changes by +3.00, +3.54 and -0.40 points. The subject-level AUROC interaction (V1 + CC change minus DeepConvNet change) is -4.02 points, 95% CI [-6.12, -1.92], Holm p=0.130. These comparisons do not isolate an architectural cause.


## Diagnostic: chb06, V1 + CC, seed 23

At target 1 FA/h, this case accounts for 1,588 of 1,715 Multi false alarms. Its background median logit shifts from -7.17 to +5.54. Applying the same rule to both streams confirms that the excess persists under either rule. These are exploratory checks on one case, not an estimate of the cause of the shift.

| Smoothing / persistence, tail 0.0005 | First hits / 9 | Multi hits / 9 | First FA | Multi FA |
|---|---:|---:|---:|---:|
| 1 s / 10 s | 0 | 3 | 4 | 1,066 |
| 10 s / 1 s | 0 | 8 | 42 | 1,588 |

For the second rule Multi alarms cover 47,789 of 238,508 test seconds (20.04%). At target 1 FA/h across three seeds V1 + CC gains 34 detections and loses 33 on matched seizure-seed pairs. Repeated seeds are not independent seizures.

## Files

- `means.csv`: seed-level summaries averaged over the three seeds.
- `seeds.csv`: one row per model, arm, seed, and operating point.
- `patients.csv`: one row per model, arm, seed, operating point, and independent subject.
- `tests.csv`: paired subject differences, bootstrap intervals, signed-rank p-values, and Holm adjustment.
- `cp_matched_multi_effects.png`: publication-style effect plot.
