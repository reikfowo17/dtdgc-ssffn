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
