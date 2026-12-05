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
