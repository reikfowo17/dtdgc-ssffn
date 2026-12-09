# v6 — chb01, binary (Kaggle GPU T4 x2, 2026-12-09)

**Run**
- Notebook: `kaggle/dtdgc_ssffn_v6_chb01_t4x2.ipynb`, Kaggle `mtaunn1812/dtdgc-ssffn-v6-chb01-t4x2`, Version 1. The run took 807 s.
- Software: torch 2.11.0+cu130, 2× Tesla T4.
- Full JSON reports are in the Kaggle output `results_v6/`. Download them with:
  `kaggle kernels output mtaunn1812/dtdgc-ssffn-v6-chb01-t4x2 -p results/12-v6-chb01-t4x2`

**Shared settings for all runs:** v4b settings (paper + lr 1e-4), seed 7, 200 epochs, batch 32.

**Two test sets**
- **Strict:** our chronological test, balanced per category, with 10 draws.
- **Author:** 100 ictal + 400 non-seizure windows from chb01_15/21/26 on a 1 s grid, with 10 random draws. The windows are scored with binary macro metrics, as described in the author's reply.

| Run | Changes from v4b | Strict Acc / Pre / F1 / AUC / Sen | Strict ictal Sen | Author Acc / Pre / F1 / AUC / Sen (mean ± sd) | Author ictal Sen |
|---|---|---|---|---|---|
| R0 v4b | — | 95.10 / 94.69 / 91.90 / 98.26 / 89.66 | 80.60 | 95.64±0.62 / 95.82±1.32 / 92.77±1.02 / 98.63±0.48 / 90.38±1.11 | 81.60 |
| R1 v6a | Episodes < 1 h merged (train on 03 + 04); N(0, 0.1²) noise on the 268 with-replacement ictal draws | 94.46 / 93.39 / 90.88 / 97.80 / 88.84 | 79.47 | 95.04±0.69 / 95.18±1.42 / 91.70±1.16 / 98.73±0.44 / 89.06±1.28 | 79.10 |
| R2 v6 | R1 + CWT 'totalscal=150' (57 in-band scales) + FC scale compression | 95.40 / 94.10 / 92.57 / 98.26 / 91.22 | 84.27 | 95.94±0.32 / 95.70±0.79 / 93.35±0.57 / 98.73±0.52 / 91.42±1.00 | 83.90 |
| Paper Table 1 | — | — | — | 99.65 / 98.90 / 98.94 / 99.90 / 99.15 | — |

## Data per run
- **R0:** 40 unique ictal seconds for training (79 windows with half-shift + 321 duplicates). The strict test has 402 ictal windows (6 seizures).
- **R1/R2:** 67 unique ictal seconds (132 windows with half-shift + 268 noisy copies). The strict test has 375 ictal windows (5 seizures; chb01_04 is now training data).
- **Author pool:** 234 ictal seconds (40 + 93 + 101) and 9 291 non-seizure seconds. Of the non-seizure seconds:
  - 5 370 are post-ictal (57.8%; excluded from our strict test);
  - 1 194 are preictal-II;
  - 2 727 are preictal-III;
  - none are preictal-I or interictal.

  The first draw had 212 post-ictal, 49 pre-II and 139 pre-III windows.

## Ictal recall per seizure (strict test, %)

| Seizure (ictal s) | R0 | R1 | R2 |
|---|---|---|---|
| chb01_04 (27) | 88.9 | train | train |
| chb01_15 (40) | 50.0 | 32.5 | 47.5 |
| chb01_16 (51) | 90.2 | 94.1 | 94.1 |
| chb01_18 (90) | 70.0 | 73.3 | 81.1 |
| chb01_21 (93) | 83.9 | 84.9 | 88.2 |
| chb01_26 (101) | 92.1 | 91.1 | 93.1 |

## Reading
- **Determinism.** R0 reproduces `results/11` (v4b chb01) exactly.
- **The author's test changes little.** It is only 0.5 points easier than ours for v4b (95.64 vs 95.10 Acc).
- **The author's training rule does not help.** R1 (03 + 04 + noise) is 0.6 points lower than v4b on both test sets.
- **R2 is the best of the three, but the result is not established.** Author test: 95.94 Acc, 83.9 ictal Sen. These values stay within v4b's own seed range (Acc 95.10–95.89 and macro Sen 89.66–91.87 for seeds 7/11/13).
- **The gap to Table 1 remains.** On the author's own test, the gap is 3.7 Acc, 5.6 F1 and 7.7 Sen points.
- **The biggest single loss is seizure chb01_15.** Its recall is 32–50% in every configuration. This seizure belongs to the author's test files.
- **Still untested:**
  - paper lr 0.01 with a different training recipe;
  - the official ModernTCN;
  - the exact A_H/A_V matrices;
  - the noise level;
  - seeds 11/13 for R1 and R2.
