# Personalization baselines for SAGE-EEG on continuous CHB-MIT recordings

This study compares five training strategies for the rapid B4 detector. The patient-specific networks provide first-stage features for the [Seizure-Adaptive Guided Ensemble (SAGE-EEG)](../nested-b4/README.md).

**Patient-specific training produced the fewest false alarms.** It reduced the false alarm rate from 1.84 to 1.31 per hour compared with cross-patient training, with fewer false alarms for 20 of 23 people. FT300 caught two more seizures in total than patient-specific training, with 158 additional false alarms. The sensitivity difference between these two settings was uncertain.

## All 24 cases, 23 people

The five settings used identical test intervals covering 174 seizures, 689.19 non-seizure hours and 2,491,198 seconds overall. The table reports the three-seed ensemble. The range shows detections from each seed run separately.

| Setting | Detected | Sensitivity | False alarms | FA/h | Median delay | Individual seed range |
|---|---:|---:|---:|---:|---:|---:|
| Cross-patient (CP) | 117 | 67.24% | 1,268 | 1.84 | 12 s | 112-117 |
| Patient-specific (PS) | 122 | 70.11% | 904 | 1.31 | 11 s | 118-127 |
| FT60 | 118 | 67.82% | 1,222 | 1.77 | 12 s | 114-116 |
| FT180 | 122 | 70.11% | 1,152 | 1.67 | 11 s | 118-122 |
| FT300 | 124 | 71.26% | 1,062 | 1.54 | 12 s | 119-125 |

[Case and seed results](b4-personal-summary.csv) include the stricter false alarm rate without the 30-second margin. [Paired comparisons](paired.csv) use 10,000 paired bootstrap draws over 23 subjects with CHB01 and CHB21 grouped. The 95% percentile interval for PS minus CP is -0.77 to -0.26 FA/h. For FT300 minus PS, sensitivity differs by 1.15 percentage points with an interval from -9.85 to 8.39. These exploratory intervals describe variability across the observed subjects, without refitting or adjustment for multiple comparisons.

## How the models were fitted

- Each case contributes its first seizure and preceding background in the same EDF. CHB02 and CHB20 required 88 and 177 additional preceding background seconds respectively from the previous seizure-free recording. Scoring begins at the exclusive end of the first seizure. The signal processing and alarm state reset there and at each EDF boundary.
- CP trains on other subjects' prefixes. Both sessions of the same person are excluded for CHB01 and CHB21. PS trains from scratch on only the target case's prefix. Each uses the rapid B4 hard-negative and channel-pooling networks, 240 training steps per model and seeds 7, 11 and 23.
- Fine-tuning starts separately from CP for each label budget. Training uses 60, 180 or 300 distinct labeled one-second windows from the target prefix, balanced where possible, for 30 epochs with AdamW at 0.0001. This counts labeled windows. Computing their causal features can use earlier unlabeled history. PS can use the entire prefix.
- All arms use the same fixed rapid rules, including the anomaly and sustained-contrast paths. The ensemble averages model logits before alarm generation. No thresholds were selected in this run. Detection requires an active second inside the seizure. Delay is the index of that first active one-second bin relative to onset, among hits only. FA/h uses merged alarms, a 30-second scoring margin and non-seizure time.

## Three-patient paired replay

This separate comparison keeps the original frozen CP checkpoint and the original recording subset for CHB09, CHB12 and CHB24. Removing each first seizure and all earlier time leaves 10 seizures and 9.87 non-seizure hours. CP detected 7/10 at 1.11 FA/h. PS detected 7/10 at 0.91 FA/h. Each fine-tuned model detected 8/10 at 1.01 FA/h, gaining one CHB12 detection. This differs from the frozen 10/13 result because the test intervals changed. [Matched results](b4-matched-summary.csv) and [matched protocol](b4-matched-protocol.json).

## Leakage checks and limitations

The [full protocol](b4-personal-protocol.json) specifies source cases, exact cutoffs and files. The [full audit](b4-personal-audit.json) and [matched audit](b4-matched-audit.json) found zero exact matches between whole one-second digital EDF records in training prefixes and test intervals. The checks cover aligned records and do not rule out every kind of similarity. Tests independently verify future perturbations, CP independence during fine-tuning and equivalence of accelerated inference. Full-cohort validation included 2,257 all-zero test seconds. All 476 input EDFs matched official SHA-256 values before processing. CHB17b_69 has 256 trailing NUL bytes beyond the declared records, which were dropped from the working copy. CHB07 uses the summary and individual annotation for CHB07_19, resolving a discrepancy with the aggregate seizure index.

The full cohort includes patients and recordings previously used to develop the rapid rules. This is a retrospective comparison with subject-disjoint CP fitting. An independent estimate of the selected method requires new subjects. The matched replay shares data with the full cohort and should not be pooled with it.

## Reproduction

From the repository root with the CHB summaries, official RECORDS and RECORDS-WITH-SEIZURES under data/personal, the original detector checkpoint and original validation subset available, run these commands. Use fresh output directories for future experiments. Existing directories resume saved work.

~~~powershell
.\.venv\Scripts\python.exe fetch_personal.py
.\.venv\Scripts\python.exe personal_b4.py runs/b4-personal
.\.venv\Scripts\python.exe personal_b4.py runs/b4-matched --matched
.\.venv\Scripts\python.exe audit_personal.py runs/b4-personal
.\.venv\Scripts\python.exe audit_personal.py runs/b4-matched
.\.venv\Scripts\python.exe personal_report.py
~~~
