# SAGE-EEG-LF for fewer false alarms

SAGE-EEG-LF is the low false alarm variant of the [Seizure-Adaptive Guided Ensemble (SAGE-EEG)](../nested-b4/README.md). It caught **150 of 174 seizures (86.2%) at 0.502 FA/h**. It issued 346 false alarms in 689.19 non-seizure hours across 474 recordings. Compared with SAGE-EEG, it produced 344 fewer false alarms (49.9%) and missed eight additional seizures. The median delay among hits increased from 7 to 8 seconds.

| Operating point | Hits | Sensitivity | False alarms | FA/h | No-margin FA/h | Median delay |
|---|---:|---:|---:|---:|---:|---:|
| SAGE-EEG | 158 | 90.8% | 690 | 1.001 | 1.006 | 7 s |
| SAGE-EEG-LF | 150 | 86.2% | 346 | 0.502 | 0.505 | 8 s |
| Threshold change only | 150 | 86.2% | 339 | 0.492 | 0.495 | 8 s |
| Conservative | 144 | 82.8% | 219 | 0.318 | 0.322 | 9 s |
| Relaxed | 151 | 86.8% | 484 | 0.702 | 0.707 | 8 s |

The [summary CSV](summary.csv) identifies SAGE-EEG-LF as `primary`. The threshold-only comparison detected exactly the same seizures as SAGE-EEG-LF with seven fewer false alarms. This suggests that most of the gain came from a stricter threshold. The relaxed point missed the strict 0.70 target. These comparisons were fixed before the new outer scoring. The primary result remains the one chosen in the design.

## Subject variation and uncertainty

The primary setting reduced false alarms for 18 of 23 subjects. Eighteen subjects came in below 0.70 FA/h, and 16 met both that target and at least 80% sensitivity. CHB20 still had 101 false alarms in 18.49 hours (5.46/h). CHB13 and CHB16 had 15 misses between them. On 532.58 hours in seizure-free test intervals, the primary rate was 0.541/h.

Resampling subjects 20,000 times with CHB01 and CHB21 grouped produced descriptive 95% percentile intervals of 72.8-96.1% for sensitivity and 0.238-0.943 for FA/h. The paired change in FA/h relative to SAGE-EEG was -0.499, with an interval of -0.769 to -0.216. Predictions were fixed during resampling. These intervals do not cover training or model-selection uncertainty.

## What changed

The patient-specific prefix, 50 causal features, classifier predictions, outer subject groups, recording boundaries and event metrics stayed fixed. This requires a labeled first seizure from each target case. Each outer group had its own thresholds. The standard rate uses a 30-second seizure margin for false alarms. The no-margin rate removes that allowance. Detection requires an active second within the seizure. Delay uses the index of the first active one-second bin after or at onset.

The alarm developer worked with synthetic inputs. The [nine rules](../../../low_fa_rules.py) include trailing smoothing, model agreement, persistence, bounded evidence and corrections based on earlier activity. For each outer group, the calibration set uses only predictions from models that excluded both the outer group and the group being calibrated. The grid evaluates score ranks with ties kept together. It limits merged alarm time to 5% of non-seizure time and applies the budget to the stricter no-margin FA count. Among eligible thresholds, selection favors more hits, then fewer strict false alarms and shorter total alarm time. The original four-second joint rule has a 1.5-hit preference over other rules.

The primary calibration budget was 0.50 strict FA/h to allow for variation across groups. The original joint rule won four groups and the six-second neural-weighted rule won one. The threshold-only control uses the original rule at the same budget. Conservative and relaxed comparisons use 0.35 and 0.65 respectively. A budget constrains inner calibration only.

## Leakage and verification

- Refitting all five outer and ten double-exclusion classifiers with excluded labels blocked reproduced the frozen predictions exactly. The [refit digests](refits.json) bind the score files to those checks.
- All five calibration decisions reproduced with an allowlist restricting reads to the appropriate labels and double-exclusion scores. All decisions were locked before alarm generation. All alarms were saved and hashed before evaluation.
- The [audit](audit.json) checked 2,491,198 test seconds, 1,896 alarm streams and 4,266 truncation comparisons across all nine rules. Separate reconstruction from annotations and stored classifier scores reproduced the primary calls, event rows, and aggregate rates.
- No direct or indirect contamination pathway was found in these checks. The target was proposed after reviewing earlier outer results on these same patients. This is a retrospective secondary analysis. Independent confirmation still requires an untouched cohort.

## Results and rerun

[Per-case summary](summary.csv), [per-recording detections](events.csv), [subject comparisons](subjects.csv), [inner calibration](inner.csv), [design](design.json), [locked thresholds](locked.json) and [alarm hashes](sealed.json).

Run from the repository root with the completed SAGE-EEG caches and the same environment. Use a fresh output directory. The first command regenerates the proof for the existing cached scores.

~~~powershell
.\.venv\Scripts\python.exe verify_low_fa_inputs.py
.\.venv\Scripts\python.exe low_fa.py --out runs/low-fa-replay
.\.venv\Scripts\python.exe audit_low_fa.py --out runs/low-fa-replay
~~~
