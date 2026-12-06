# Paper protocol (2/3/5-class) — `src/protocol.py`, `src/paper_run.py`

Source: Ma et al., *Complex & Intelligent Systems* 12:240 (2026), doi:10.1007/s40747-026-02358-5,
sections "Data preprocessing", "Experiment setup", "Classification tasks", Fig. 6, Tables 1, 3, 9.

| Item | Paper states | Implementation | Status |
|---|---|---|---|
| Window | 1 s sliding window | 1 s grid on an absolute per-case timeline (summary File Start/End Time) | stated |
| Filter / channels | 0.5–50 Hz band-pass, 18 bipolar channels | 4th-order Butterworth, zero-phase; `FP2-F8` for the paper's `Fp2-P8` typo | filter order assumed |
| Normalisation | "Z-score normalization" | `--norm train` (train-set channel stats, default), `record` (per file), `window` | scope not stated |
| Categories | interictal, pre-I (60–40 min), pre-II (40–20), pre-III (20–0), ictal | same; preictal may cross EDF boundaries | stated |
| Interictal definition | not defined ("at least two-hour interictal") | not ictal, not within 60 min before onset, not within `--postictal-s` (3600) after offset | assumed |
| Training data | first seizure only; 400 s per category = 2000 s | lead seizure's ictal + preictal; interictal recorded before lead preictal | stated / interictal source assumed |
| Short categories | 50% overlap resampling of the first seizure | half-second shifted windows, then replacement draws (fixed seed) | stated / replacement assumed |
| Test data | other seizure events; never in training | ictal/preictal of seizures 2..N; interictal ≥ `--interictal-guard-s` after train interictal | stated / guard assumed |
| Test class balance | not stated | reported twice: natural distribution and category-balanced (min count per category, 10 draws) | **not stated — main ambiguity** |
| Binary task | no-seizure = interictal + preictal | 1600 vs 400 training windows, unweighted CE | implied |
| Optimiser | Adam, lr 0.01, max 200 epochs | same; final epoch kept; `--grad-clip`, `--lr` as explicit deviations | stated |
| Batch size | not stated | 32 | assumed |
| Model size | 1,428k parameters (Table 9) | width 64, features 56 → ~1.47M | matched approximately |
| Metrics | Acc, Pre, F1, AUC, Sen, p-value | macro over classes (+ seizure-class values for binary) | averaging not stated |

Table 1 binary precision of 98.90% for chb01 is incompatible with a natural test distribution
(ictal ≈ 0.3% of windows): even 99% specificity would give precision < 30%. The paper's test sets
were therefore most likely rebalanced, which is why balanced metrics are reported alongside the
natural ones. Results produced under any assumption above are not a confirmation of Table 1.

## Versions

**Baseline v1** = every row marked *stated* exactly as in the paper, and one choice per unstated row:
batch 32, `--norm train`, no gradient clipping, final epoch (no test-driven selection),
`--postictal-s 3600`, `--interictal-guard-s 3600`, interictal training pool before the lead preictal,
macro-averaged metrics, primary score = category-balanced test (natural distribution also reported).
Run: `kaggle/dtdgc_ssffn_baseline_v1_t4.ipynb` (chb01, tasks 2/3/5, seed 7).

Branches for later versions (change one axis at a time against v1):

| Axis | v1 choice | Alternatives to branch |
|---|---|---|
| Normalisation scope | train-set channel stats | per-record (`--norm record`), per-window (`--norm window`) |
| Optimisation stability | none | `--grad-clip 1.0`; lr schedule (paper lr kept) |
| Batch size | 32 | 16, 64, 128 |
| Epoch reported | final | best training loss (no test data) |
| Interictal definition | ≥ 60 min post-ictal | 30 min, 4 h (CHB-MIT prediction convention) |
| Interictal train/test separation | chronological, 1 h guard | random window split (likely leakage, upper bound) |
| Test balance | balanced per category (+ natural) | ictal-vs-rest 1:1; natural only |
| Binary loss | unweighted (1600 vs 400) | class-weighted CE |
| Patients | chb01 | all CHB-MIT cases in Table 1 |
| Seeds | 7 | 3–5 seeds, mean ± std |

## Results log (chb01, seed 7, balanced test, macro %, Acc / Pre / F1 / AUC / Sen)

| Version | Change vs parent | 2-class | 3-class | 5-class | Final train loss (2/3/5) |
|---|---|---|---|---|---|
| paper Table 1 | — | 99.65 / 98.90 / 98.94 / 99.90 / 99.15 | 99.02 / 98.99 / 98.52 / 99.83 / 98.72 | 97.73 / 97.73 / 97.62 / 99.92 / 97.63 | — |
| v1 | baseline | 91.78 / 89.98 / 86.01 / 83.20 / 83.20 | 60.00 / 20.00 / 25.00 / 50.00 / 33.33 (collapsed) | 43.45 / 48.84 / 44.33 / 64.66 / 43.45 | 0.00 / 5797 / 6172 |
| v2 | v1 + grad-clip 1.0 | 88.15 / 87.62 / 77.42 / 73.16 / 73.10 | 77.77 / 76.92 / 74.44 / 79.29 / 72.76 | 38.07 / 45.87 / 39.26 / 62.30 / 38.07 | 0.00 / 125 / 152 |
| v3a | v2 + norm record | 86.91 / 89.26 / 72.99 / 68.56 / 68.50 | 75.59 / 75.81 / 69.48 / 74.34 / 66.05 | 44.90 / 47.67 / 45.76 / 65.84 / 44.90 | 0.00 / 70 / 118 |
| v3b | v2 + norm window | 82.79 / 73.16 / 70.69 / 69.13 / 69.10 | 60.11 / 54.95 / 55.23 / 70.72 / 56.96 | 36.39 / 39.52 / 35.32 / 60.51 / 36.39 | 0.00 / 5.4 / 74 |
| v3c | v2 + batch 64 | 89.09 / 89.74 / 79.29 / 74.89 / 74.71 | 75.43 / 74.08 / 70.52 / 75.94 / 68.15 | 41.76 / 45.67 / 41.97 / 64.16 / 41.76 | 0.00 / 14 / 110 |
| v4a | v1 + lr 1e-3 (deviation) | 93.59 / 93.52 / 89.07 / 96.74 / 85.92 | 77.93 / 78.50 / 72.76 / 85.60 / 69.39 | 45.73 / 48.53 / 46.73 / 73.76 / 45.73 | 0.00 / 0.00 / 0.00 |
| v4b | v1 + lr 1e-4 (deviation) | 95.10 / 94.69 / 91.90 / 98.26 / 89.66 | 80.09 / 79.76 / 75.99 / 87.19 / 73.43 | 46.82 / 48.74 / 47.09 / 71.86 / 46.82 | 0.00 / 0.00 / 0.00 |
| v4c | v2 + lr 1e-3 | 93.70 / 93.73 / 89.25 / 96.56 / 86.08 | 78.33 / 79.03 / 73.29 / 85.80 / 69.88 | 44.70 / 48.50 / 46.07 / 72.99 / 44.70 | 0.00 / 0.00 / 0.00 |
| v4b seed 11 | v4b, seed 11 | 95.89 / 95.08 / 93.34 / 98.83 / 91.83 | 81.22 / 80.41 / 77.96 / 87.94 / 76.05 | 46.97 / 48.33 / 46.86 / 71.57 / 46.97 | 0.00 / 0.00 / 0.00 |
| v4b seed 13 | v4b, seed 13 | 95.65 / 94.30 / 93.02 / 98.36 / 91.87 | 80.75 / 79.89 / 77.21 / 86.93 / 75.20 | 46.98 / 48.59 / 46.93 / 72.04 / 46.98 | 0.00 / 0.00 / 0.00 |
| v5 (upper bound) | v4b + random window split | 95.95 / 94.31 / 93.61 / 98.50 / 93.01 | 84.81 / 84.85 / 82.05 / 94.58 / 80.03 | 54.62 / 54.92 / 54.68 / 81.79 / 54.62 | 0.00 / 0.00 / 0.00 |
| A (upper bound) | v4b + random 0.5 s-grid split (50%-overlapping windows on both sides) | 97.35 / 95.38 / 95.90 / 99.15 / 96.45 | 87.24 / 86.03 / 84.91 / 95.03 / 84.11 | 55.84 / 55.30 / 55.52 / 82.25 / 55.84 | 0.00 / 0.00 / 0.00 |

Reading: clipping removes the 1e5–1e6 loss spikes and the 3-class single-class collapse, but 3/5-class
training loss stays ≫ 1, i.e. the model does not fit even its 2000 training windows. With Adam the
step size is ≈ lr regardless of gradient norm, so clipping cannot fix an lr that is too large; the next
round changes lr (a documented deviation from the paper's stated 0.01). Normalisation scope and batch
size do not change the picture; per-window z-score is worst, consistent with it erasing the variance
signal that the channel attention (Eq. 1) relies on. Single seed: differences of a few points are noise.

v4 (lr): with lr ≤ 1e-3 training is stable (max loss < 1.5) and fits the training set exactly; binary
reaches 95.1% Acc / 98.3% AUC (v4b). 3/5-class stay at ~80% / ~47% although training loss is 0:
the gap is now generalisation to unseen seizures, not optimisation. Test interictal is confused with
preictal (~47% wrong in 3-class) and preictal I/II/III are near chance among themselves (17–47%).
A 97.7% 5-class score on unseen seizures from 1 s windows is implausible; v5 therefore measures a
random-window split (temporally adjacent windows on both sides) as a leakage upper bound.

v5 / seeds: v4b is stable across seeds 7/11/13 (2-class 95.1–95.9, 3-class 80.1–81.2, 5-class 46.8–47.0),
so the version differences above ~1 point are real. A random window split with exact-second
exclusion (v5) raises 3/5-class to 84.8 / 54.6 but stays far below Table 1 (99.0 / 97.7); its ictal test
set has only 42 windows (442 ictal s in chb01, 400 used for training). Adjacent-window leakage at the
paper's 400-per-category sampling ratio therefore does not by itself explain the reported numbers.
Remaining candidates (untested): near-duplicate leakage via 50%-overlapping windows on both sides,
reporting on training/validation data, or undisclosed architecture/preprocessing differences.

A: even with near-duplicate leakage (test windows sharing half their samples with training windows,
477 ictal test windows) chb01 reaches 97.4 / 87.2 / 55.8, far from Table 1 (99.7 / 99.0 / 97.7).
Window-level leakage at the paper's 400-per-category ratio does not explain the reported numbers, so
Table 1 is reproduced with the stated seizure-wise protocol (v4b configuration) for all 24 cases.

### Table 1 protocol additions (unstated in the paper; one choice each)
- Training seizure: the earliest seizure with >= 600 windows in each preictal sub-category and >= 1
  ictal window (recordings starting shortly before the first seizure cannot give its 60 min preictal:
  chb06, 08, 11, 12, 17, 19); fallback: most non-empty preictal sub-categories, then most windows
  (chb03 has no preictal-I period outside post-ictal exclusions; it trains/tests without it).
- Training interictal: before the training seizure's preictal period, capped at the earliest half of
  all interictal windows so test interictal exists (chb11, chb19).
- chb24 has no clock times and 10 seizure-free EDFs missing from its summary: files are treated as
  isolated (no cross-file preictal) and the RECORDS-only files are added as seizure-free.
- Referential-montage files (chb12_27 "-CS2", chb12_28 plain with "01" for O1) are re-referenced to the
  18 bipolar channels by subtraction.

## Table 1 reproduction (v4b configuration, seizure-wise split, balanced test, macro %, seed 7)

Part 1 (Kaggle T4 x2, `results/10-table1-part1-t4x2/`; chb02 failed to download `chb02_16+.edf`
because '+' was not URL-encoded — fixed, rerun in part 2). Acc / Pre / F1 / AUC / Sen:

| Case | 2-class | 3-class | 5-class | Paper Acc 2/3/5 |
|---|---|---|---|---|
| chb03 | 92.33 / 91.31 / 89.33 / 97.38 / 87.75 | 64.22 / 67.70 / 66.56 / 78.85 / 68.43 | 50.46 / 50.46 / 49.03 / 71.53 / 50.46 | 99.68 / 99.39 / 99.18 |
| chb05 | 97.27 / 97.70 / 95.55 / 98.40 / 93.72 | 67.28 / 64.16 / 63.80 / 77.98 / 63.49 | 36.01 / 34.53 / 34.32 / 66.48 / 36.01 | 99.77 / 98.69 / 98.05 |
| chb06 | 80.96 / 76.15 / 52.04 / 71.38 / 53.70 | 37.56 / 46.52 / 33.15 / 56.99 / 35.37 | 19.56 / 26.73 / 16.13 / 52.51 / 19.56 | 99.63 / 99.22 / 98.36 |
| chb07 | 88.16 / 89.85 / 76.62 / 92.21 / 71.89 | 50.44 / 61.81 / 53.25 / 73.86 / 55.02 | 31.83 / 35.42 / 30.33 / 64.10 / 31.83 | 99.92 / 99.79 / 98.20 |
| chb08 | 96.33 / 95.00 / 94.16 / 98.53 / 93.38 | 82.86 / 88.01 / 75.49 / 90.61 / 73.51 | 44.10 / 47.22 / 41.16 / 71.44 / 44.10 | 99.80 / 99.65 / 99.24 |
| chb09 | 96.92 / 94.26 / 95.32 / 98.36 / 96.49 | 77.75 / 73.12 / 71.46 / 81.27 / 70.95 | 41.27 / 42.75 / 38.65 / 70.70 / 41.27 | 99.33 / 98.57 / 97.85 |
| chb10 | 91.94 / 94.07 / 85.27 / 95.81 / 80.58 | 32.21 / 52.14 / 39.67 / 57.72 / 40.33 | 28.58 / 36.44 / 29.06 / 62.04 / 28.58 | 98.98 / 98.84 / 98.98 |
| **Mean (7)** | 91.99 / 91.19 / 84.04 / 93.15 / 82.50 | 58.90 / 64.78 / 57.62 / 73.90 / 58.16 | 35.98 / 39.08 / 34.10 / 65.54 / 35.98 | 99.59 / 99.16 / 98.55 |

Weakest case chb06: the training seizure gives only 39 distinct ictal seconds (resampled to 400),
and ictal test accuracy is 8% (2-class). Ictal recognition tracks the number of distinct training
ictal seconds (chb06 39 → 8%, chb10 69 → 62%, chb09 127 → 96%, chb08 379 → 89%).
From part 2 on, reports also contain per-class precision/recall (incl. ictal), the training seizure
index and a category × predicted-class confusion matrix.

### Table 1 part 2a (chb01, chb02) — `results/11-table1-part2a-t4x2/`

| Case | 2-class Acc | 3-class Acc | 5-class Acc | Paper Acc 2/3/5 | Ictal precision, balanced (2/3/5) |
|---|---|---|---|---|---|
| chb01 | 95.10 | 80.09 | 46.82 | 99.65 / 99.02 / 97.73 | 94.06 / 90.55 / 89.18 |
| chb02 | 96.76 | 65.07 | 39.09 | 99.59 / 99.22 / 98.14 | 92.60 / 87.53 / 83.20 |

chb01 reproduces the earlier v4b run exactly (determinism check passed).
**Mean over 9 cases** (Acc / Pre / F1 / AUC / Sen): 2-class 92.86 / 92.02 / 86.12 / 94.28 / 84.65;
3-class 61.94 / 66.69 / 60.62 / 76.30 / 61.06; 5-class 37.53 / 40.03 / 35.86 / 66.70 / 37.53.
Ictal precision on the natural distribution is 3–13 % (interictal outnumbers ictal ~250–650×).
