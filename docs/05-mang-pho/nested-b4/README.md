# SAGE-EEG for patient-specific seizure detection

**SAGE-EEG (Seizure-Adaptive Guided Ensemble)** combines evidence from a patient's first labeled seizure with a classifier trained on other subjects. B4 identifies the adaptive spectral background configuration used in the first stage.

**SAGE-EEG caught 158 of 174 seizures (90.8%) with 690 false alarms over 689.19 non-seizure hours.** The observed rate of 1.0012 FA/h slightly exceeds a strict cap of 1. The prespecified neural-only variant SAGE-EEG-NN caught 148 of 174 (85.1%) at 0.9504 FA/h. Its false alarm rate remained below 1 without the 30-second scoring margin.

| Detector | Hits | Sensitivity | FA/h | No-margin FA/h | Median delay |
|---|---:|---:|---:|---:|---:|
| Patient-specific baseline (PS) | 122 | 70.1% | 1.312 | 1.317 | 11 s |
| SAGE-EEG (primary) | 158 | 90.8% | 1.001 | 1.006 | 7 s |
| Joint classifier | 158 | 90.8% | 1.001 | 1.006 | 7 s |
| SAGE-EEG-NN | 148 | 85.1% | 0.950 | 0.958 | 7 s |
| Boosted trees alone | 157 | 90.2% | 1.149 | 1.155 | 8 s |

All second-stage classifiers use the same patient-specific features. The primary selector chose the joint classifier in all five groups, so the two identical rows represent one set of alarms. The clinical comparison is descriptive. The new models also use labeled later recordings of **other subjects**, which the [previous PS model](../personal-b4/README.md) did not use.

The [summary CSV](summary.csv) identifies SAGE-EEG as `nested` and SAGE-EEG-NN as `mlp`. The [SAGE-EEG-LF study](../low-fa/README.md) evaluates a lower false alarm rate using the same classifier predictions.

## Interpretation

Only 13 of 23 subjects met both 80% sensitivity and at most 1 FA/h with the primary detector. CHB13 and CHB16 accounted for 13 of the 16 misses. CHB20 recorded 159 false alarms in 18.49 non-seizure hours (8.60/h). The five groups ranged from 58.1% to 100% sensitivity and from 0.44 to 1.92 FA/h. In test intervals without seizures the primary detector produced 1.097 FA/h.

Resampling the 23 subjects 20,000 times, grouping both CHB01 and CHB21, gave descriptive 95% percentile intervals of 78.9%-99.2% sensitivity and 0.48-1.63 FA/h. These intervals describe variation across these subjects with predictions fixed. They omit model fitting and historical selection uncertainty.

## Protocol and controls

- Use the same 474 intervals and 2,491,198 test seconds as the previous comparison. Fit the patient's hard-negative and channel-pooling B4 networks with seeds 7, 11 and 23 on background and the first seizure only. Begin scoring at its exclusive end. Reset signal processing, statistics and alarm state at the cutoff and each subsequent EDF boundary.
- Rebuild all 144 patient-specific networks from the original training prefixes. Require exact state equality including batch-normalization buffers. Discard prior cross-patient and fine-tuned predictions. Those model fits could carry target information into a different fold. The feature function receives unannotated test EEG, six PS logit streams and the labeled prefix. It never receives later event labels or identifiers.
- Compute [50 causal features](columns.json) including PS evidence, similarity to first-seizure phases, spectral changes, waveform concentration, interchannel synchrony and artifact indicators. Append a trailing 16-second mean for each. Each bin uses signal available through the end of its second.
- The [design](design.json) splits 23 subjects into five groups using seed 7. CHB01 and CHB21 always stay together. In each outer iteration, train the second classifier on the other groups. Inner calibration scores are produced by excluding **both** the outer group and the group being scored. No patient appears on both sides of any classifier fit. This is a personalized task with labeled first-seizure adaptation, not zero-shot detection.
- Train LightGBM and three multilayer networks using only fitting subjects. Retain all positive seconds, sample roughly one in twelve background seconds, and weight events by inverse square root duration with clipping. Estimate scaling and class weights from the fitting rows only. The joint classifier averages the tree and neural logits. Neural logits are averaged over three seeds.
- Evaluate 18 inner choices across three classifier families, absolute or past-normalized evidence, and 4-, 10- or 18-second trailing smoothing. Require two consecutive threshold crossings. Choose thresholds on the pooled inner predictions by grid search with refinement, limiting inner false alarms to 1/h and merged alarm time to 5% of non-seizure seconds. Rank by hit count with a 1.5-hit preference for the ensemble, breaking ties by shorter smoothing and lower alarm time. Freeze every policy before scoring outer alarms. All five primary policies selected four-second absolute smoothing with different thresholds.
- A detection requires an active second during the event. Delay is the index of the first active one-second bin relative to onset, for detected events only. Seven hits were already active before onset. Discarding all seven leaves 151/174 (86.8%). The original false alarm protocol merges gaps shorter than 30 seconds and splits alarms after 300 seconds. The no-margin column removes the 30-second event collar.

## Leakage review

[Audit checks](audit.json) verified all 15 fitting rosters, 1,896 alarm streams and the aggregate metrics. The [isolation test](isolation.json) blocked each held-out group's label access in turn and reproduced all five calibration decisions. Refitting outer fold 0 with the same guard reproduced its scores exactly. A second agent independently checked the locked rules, event labels and alarm counts. The [digital EEG comparison](raw-audit.json) found zero nonzero exact whole-second matches between groups in 2,556,349 training and test seconds. The comparison excluded 2,257 all-zero seconds, which remained in the evaluation. It does not test shifted or transformed copies.

These are retrospective estimates. The cohort includes patients used in earlier detector development, and aggregate baseline results were known when this experiment was designed. The architecture and feature choices may therefore carry historical selection bias. A fresh cohort is needed for independent confirmation. No operating point was adjusted after seeing these new outer results.

## Evidence and reproduction

[Per-case summary](summary.csv), [events](events.csv), [outer folds](folds.csv), [subject intervals](subjects.csv), [input manifest](inputs.json), [inner grid results](inner.csv) and [locked decisions](locked.json).

Use the original data and completed [personalization baseline run](../personal-b4/README.md), the project environment and LightGBM 4.6.0. For an independent rebuild, start with an unused runs/nested-b4 directory. The scripts reuse cached features and group outputs if present. The full study was run on CPU. The generated scores and binary alarms remain in the local run directory.

~~~powershell
.\.venv\Scripts\python.exe nested_b4.py
.\.venv\Scripts\python.exe audit_nested.py
.\.venv\Scripts\python.exe check_isolation.py
.\.venv\Scripts\python.exe audit_nested_raw.py
.\.venv\Scripts\python.exe summarize_nested.py
~~~
