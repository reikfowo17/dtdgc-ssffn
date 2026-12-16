# Workspace Spec Memory — DTDGC-SSFFN Research Project

> **Last updated:** 2026-12-15 (Rev 2 — Architectural Audit, FA/h Strategy & RAIDS 2027 Execution Plan)  
> **Workspace root:** `d:\NCKH\dtdgc-ssffn` (branch `main`)  
> **Reference paper:** Rui Ma et al., *"DTDGC-SSFFN"*, *Complex & Intelligent Systems*, 12:240 (2026), `doi:10.1007/s40747-026-02358-5`.  
> **Advisor:** Dương Việt Hằng (UIT).

---

## 1. Research Motivation & Advisor Direction

1. **Phase 1 Audit Finding:** The original paper reports >98–99% accuracy on CHB-MIT (2/3/5-class) and Helsinki, but leaves key details unspecified (batch size, normalization, test-set sampling) and has no public code. Under leakage-free chronological seizure-wise evaluation (even after incorporating author Rui Ma's email reply), clean reproduction drops sharply:
   - **CHB-MIT 24/24 (5-phase balanced test, `lr=1e-4`):** 2-class `90.55%`, 3-class `59.12%`, 5-class `35.69%` (author-protocol re-run: `91.92% / 63.94% / 36.50%`; paper's `lr=0.01` diverges on 67/72 runs).
   - **Forensic leakage test (`chb01`):** Applying 50% overlap *before* an 80/20 split reproduces paper-like numbers (`98.00% / 97.60% / 90.20%`, AUC `98.74–99.77%`), whereas clean class-balanced training stays at `95.56% / 79.88% / 46.82%`.
   - **Helsinki label audit (Zenodo v3):** `eeg21` has only **1 seizure (39–43s)** across all 3 annotators (impossible to split into train/test seizures), yet the paper reports >99% (plus `F1 > max(Pre, Sen)`).
2. **Advisor Decision:** Do not treat the paper's >99% numbers as a reliable target. Instead:
   - Establish a **clean, continuous-EEG, 5-axis clinical benchmark** on **all 24 CHB-MIT patients** and **all 79 Helsinki neonatal recordings** for the DTDGC-SSFFN baseline.
   - Improve the baseline architecture along **3 pillars** directly targeting the measured bottlenecks:
     1. **Multi-Scale Temporal Modeling** (replacing single 1s / 20 ms windowing)
     2. **Adaptive Dynamic Graph Learning** (replacing static dual-topology graphs)
     3. **Adaptive Gated Feature Fusion** (replacing fixed add-fusion)

---

## 2. Verified Baseline Architecture Facts (Code Ground Truth)

- **Graph in original paper (`src/montage.py`, `src/spectral_graph.py`):**
  - **STATIC dual-topology graph** (NOT dynamic!). "D" in DTDGC = **Dual-Topology** (`HORIZONTAL_ROWS` lateral neighbors + `VERTICAL_CHAINS` longitudinal bipolar chains over 18 channels).
  - Propagation matrices $I + D^{-1/2} A D^{-1/2}$ are fixed `register_buffer` tensors (`self.horizontal`, `self.vertical`) — identical across all patients, time steps, and corrupted/dropped channels.
- **Spatial-temporal stem (`MAGSCN` in `src/models.py`):** Single depthwise Conv1d with `kernel=5` ($\approx 20\,\text{ms}$ at 256 Hz) operating on independent 1s windows (`(B, 18, 256)`).
- **Spectral branch (`DTDGCN` in `src/spectral_graph.py`):** Morlet CWT over 5 EEG bands $\to$ 5 parallel `DualTopologyGraph` blocks.
- **Fusion (`SSFFN` in `src/models.py`):** Bidirectional cross-attention with fixed addition (`attention = forward + reverse`, residual add) + temporal Conv1d / ModernTCN + FFN.

---

## 3. Phase 2 — Full 5-Axis Clinical Benchmark (100% Complete, 0 Failed Cases)

### 3.1 Exact Protocol Rules (`src/clean_benchmark.py`)
- **Task:** Binary seizure detection (ictal vs. background) on **continuous EEG** (1s non-overlapping windows, 0.5–50 Hz 4th-order Butterworth bandpass, 18 unified bipolar channels).
- **Strict leakage prevention:**
  - **Cross-Patient Generalization (`CP`, Leave-One-Patient-Out):** Train on all other patients (explicitly excluding the `chb01`/`chb21` same-subject pair!), max `source_cap=128` windows/class/patient, `lr=1e-3`, `cp_epochs=15`.
  - **Patient-Specific Holdout (`PS`, chronological unseen seizures):** Train boundary ends immediately after the **1st seizure** (`protocol()`). All subsequent seizures and continuous background form the test set. Training uses 400 background + 400 ictal 1s windows (if 1st seizure < 400s, remaining ictal samples are augmented in-train only via replacement + Gaussian jitter `0.1 * std`), `lr=1e-3`, `ps_epochs=100`.
  - **Patient-Adaptive Transfer Learning (`FT60`, `FT180`, `FT300`):** Copy `CP` weights + `CP` normalizer; fine-tune (`ft_lr=1e-4`, `ft_epochs=30`) on **total 60s / 180s / 300s** drawn strictly from the pre-cut training region (`calibration()` prioritizes 50/50 ictal/background; skips budget if pre-cut labeled data < budget). Evaluated on the exact same continuous test set.
  - **Continuous-EEG Event Evaluation:** Moving-average smoothing at **1s, 5s, 10s** (`COLLAR_S=30`, `MERGE_S=30`, Any-Overlap); reports **Event Sensitivity (%)**, **False Alarms/hour (FA/h)**, and median latency.
  - **Clinical Noise Robustness:** 17 test conditions (clean + 4 perturbation families $\times$ 4 severities):
    - Gaussian Noise: SNR `20, 10, 5, 0 dB`
    - EMG Artifact (high-freq): SNR `20, 10, 5, 0 dB`
    - Channel Dropout: `1, 2, 4, 8` dropped channels
    - Motion Artifact: `2, 5, 10, 20 × SD`

### 3.2 Verified Baseline Results

- **Summary JSON paths:**
  - CHB-MIT (24/24, 174 test seizures, 689.2h background): `results/03_clean_benchmark_dtdgc/chb24_s7/summary.json`
  - Helsinki (79/79, 46 ictal / 33 non-seizure / 39 with $\ge 2$ consensus seizures, 446 test seizures, 89.1h background): `results/03_clean_benchmark_dtdgc/helsinki79_s7/summary.json`
  - All per-case `.json` and `*_probs.npz` files are saved for paired statistical testing and post-hoc threshold/SzCORE Event-F1 recomputation without retraining.

| Dataset & Protocol | Cases | ROC-AUC (%) | Balanced Acc (%) | Sensitivity (%) | Specificity (%) | F1-Score (%) | 10s Event (Sen / FA/h) | Worst Robustness Drop (BAcc) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **CHB-MIT — Cross-Patient** | 24 | 78.90 | 69.24 | 67.96 | 70.51 | 4.08 | 77.0% / 15.44 | Motion×20: `-4.43` |
| **CHB-MIT — Patient-Specific** | 24 | 87.62 | 79.86 | 72.09 | 87.63 | 10.33 | 80.5% / 6.29 | **Dropout 8ch: `-20.23`** |
| **CHB-MIT — Transfer 60s** | 24 | 85.12 | 75.76 | 81.86 | 69.67 | 5.31 | 97.1% / 12.82 | Motion×20: `-7.62` |
| **CHB-MIT — Transfer 180s** | 23 | 88.95 | 79.84 | 81.28 | 78.40 | 7.54 | 91.0% / 7.54 | Dropout 8ch: `-10.18` |
| **CHB-MIT — Transfer 300s** | 22 | **89.16** | **80.08** | 79.44 | 80.73 | 8.82 | 87.9% / 8.24 | **Dropout 8ch: `-10.45`**, EMG 0dB: `-9.23` |
| **Helsinki — Cross-Patient** | 79 (46) | 60.94 | 57.16 | 29.24 | 82.69 | 13.09 | 50.2% / 9.68 | EMG 0dB: `-5.03` |
| **Helsinki — Patient-Specific** | 39 | **71.28** | **63.35** | 50.30 | 76.40 | 36.93 | 79.7% / 5.97 | **Dropout 8ch: `-8.05`** |
| **Helsinki — Transfer 60s** | 38 | 67.28 | 60.94 | 58.21 | 63.67 | 33.08 | 94.0% / 11.42 | EMG 0dB: `-7.39` |
| **Helsinki — Transfer 180s** | 32 | 69.56 | 61.04 | 55.71 | 66.38 | 30.03 | 82.2% / 10.67 | EMG 0dB: `-6.85` |
| **Helsinki — Transfer 300s** | 26 | 71.08 | 62.22 | 57.18 | 67.26 | 28.77 | 72.7% / 8.99 | **EMG 0dB: `-8.34`**, Gauss 0dB: `-6.89` |

---

## 4. Improvement 1 — Two-Stage Causal Multi-Scale Temporal Modeling (Implemented & Pilot-Verified)

- **Implementation (`src/models.py`, `temporal="multiscale", context_s=5`):**
  1. **Stage 1 (`MultiScaleMAGSCN`, `src/models.py#L59-L84`):** Replaces single 20 ms conv with 3 parallel depthwise branches — **20 ms (`k=5`, spikes)**, **75 ms (`k=19`, theta/alpha)**, **200 ms (`k=51`, delta)** — fused via `1×1 Conv + BN + GELU + residual`, plus `ModernTCNBlock` inside `SSFFN`.
  2. **Stage 2 (`CausalMultiScaleContext`, `src/models.py#L87-L127`):** Pools each 1s fused embedding (`mean + max`), then runs 3 **strictly causal dilated Conv1d** branches over 5 consecutive seconds — **1s (`k=1`)**, **3s (`k=3, d=1`)**, **5s (`k=3, d=2`)** with left-only replicate padding + `LayerNorm + GELU + Dropout + residual`. Real-time streaming compatible (each 1s window encoded once; zero future leakage verified by automated causality test).
- **CHB-MIT 4-Case Pilot Results (`results/04_v1_multiscale_pilot/chb/results/summary.json`) vs. Baseline:**
  - **Cross-Patient (4 cases):** ROC-AUC `68.22 → 73.04 (+4.82)`, BAcc `63.56 → 66.24 (+2.68)`, F1 `1.75 → 8.78 (5×)`, FA/h `18.96 → 15.35`.
  - **Patient-Specific (4 cases):** ROC-AUC `74.40 → 84.41 (+10.01)`, BAcc `64.95 → 70.44 (+5.48)`, F1 `2.81 → 9.69 (3.4×)`, 10s Event `62.3% / 4.49 FA/h → 80.3% / 4.29 FA/h`, EMG 0 dB `51.72 → 65.85`.
  - **Transfer 60s / 180s / 300s:** ROC-AUC `+8.67 / +6.73 / +3.96`; BAcc `+8.70 / +7.23 / +4.33`.
  - **Confirmed remaining gap:** Channel Dropout 8ch did **not** improve (proving need for Improvement 2 & 3).
- **Architectural Audit Findings (2026-12-15):**
  1. **Fairness verified:** Both Baseline (`--temporal moderntcn --context-s 1`) and Improvement 1 (`--temporal multiscale --context-s 5`) use `ModernTCNBlock` (`width=64, features=56`).
  2. **Ablation needed to rule out redundancy:** `MultiScaleMAGSCN` (`k=5, 19, 51` on 256 samples) overlaps conceptually with `ModernTCNBlock` (`large=51, small=5` on pooled `width=64`), AND Improvement 1 also replaces `Linear(7168, 2)` flatten with `mean+max` pooling (`224 → 112`). Must run 4-row ablation (`Baseline`, `+Stage 1`, `+Stage 2`, `+Stage 1+2`) to isolate each contribution cleanly.
  3. **FA/h regression in Transfer Learning pilot:** Under Balanced-Accuracy thresholding, 10s FA/h increased in Transfer Learning (`60s: 13.12→17.94`, `180s: 5.12→12.47`, `300s: 4.39→8.26`) despite +4–9 pts ROC-AUC gain. Root cause: operating threshold calibrated for Balanced Accuracy instead of FA/h control + no persistence filter.

---

## 5. 2025–2026 External Benchmark & Literature Alignment

- **SzCORE Framework (*Epilepsia* 2025):** `https://doi.org/10.1111/epi.18113` · `https://arxiv.org/abs/2402.13005` · `https://github.com/esl-epfl/szcore`
- **SzCORE Challenge Report (May 2025, 28 models on 4,360h continuous EEG):** `https://arxiv.org/abs/2505.18191` — Top-1 model achieved **Event-F1 = 43%**, Sensitivity = 37%, 1.34 FP/day, confirming the massive generalization gap vs. legacy >98% papers.
- **Shah et al. (*IEEE SPMB* 2020/2021 — OVLP vs TAES):** `https://doi.org/10.1109/SPMB50085.2020.9353631`
- **Stevenson et al. (*Scientific Data* 2019 — Helsinki dataset):** `https://doi.org/10.1038/sdata.2019.39` · `https://doi.org/10.5281/zenodo.1280683`
- **Tang et al. (*ICLR 2022* — Static vs Dynamic EEG GNN):** `https://arxiv.org/abs/2104.08336`
- **CG-MambaNet (Jun 2026, CHB-MIT strict LOPO):** `https://arxiv.org/abs/2606.08226` — 81.52% LOPO ROC-AUC on CHB-MIT, down to 0.32 FA/h with persistence filter.
- **Hybrid Ensemble (Dana & Ahmed, Sep 2026, CHB-MIT strict LOPO):** `https://arxiv.org/abs/2609.35876` — 74.2% sensitivity @ 1.24 FA/h.
- **Honest Neonatal Evaluation (2026, Helsinki):** `https://doi.org/10.1088/1873-4030/aea852`
- **2026 Dynamic Graph / Prior-Gated Fusion on CHB-MIT:** Lu et al. (*Biomedical Engineering Letters* 2026, `https://doi.org/10.1007/s13534-026-00638-0`); Zhang et al. (Oct 2026, `https://doi.org/10.7507/1001-5515.202604046`).

---

## 6. Presentation & Report Artifacts

- **Advisor Progress Report (Phase 1):** `docs/bao-cao-chi-tiet-dtdgc-ssffn.tex` / `.pdf`
- **Benchmark & Improvement 1 Slide Deck (`slides/`):**
  - `slides/dtdgc-theme.sty` — Typst-inspired `297mm × 167.0625mm` Beamer theme, New Computer Modern (`NewCM10`, fallback `texgyretermes`), UIT Deep Navy (`#1B365D`) + Clinical Teal (`#1E6F6B`) + Alert Terracotta (`#B83B2A`).
  - `slides/slides.tex` & `slides/slides.pdf` — 12 pages, research-standard English metrics/protocols + Vietnamese prose, 0 errors, 0 Overfull warnings. (Note: user may optionally drop the right pilot column on Slide 11 using the 2-column Stage 1 / Stage 2 layout drafted in chat.)
  - `slides/generate_figs.py` & `slides/figs/fig{1,2,3}_*.png` — reads `results/03_clean_benchmark_dtdgc/{chb24_s7,helsinki79_s7}/summary.json`.
  - **Overleaf checklist:** Upload `slides.tex` (as `main.tex`), `dtdgc-theme.sty`, and `figs/`, and set **Menu → Compiler → XeLaTeX**.

---

## 7. Publication Roadmap & Next Steps

### Track A — First Paper Target: **RAIDS 2027** (3rd EAI Int. Conf. on Responsible AI & Data Science)
- **URL:** `https://raids.eai-conferences.org/2027/call-for-papers/`
- **Venue / Rank:** Springer **LNICST** (indexed in **Scopus, DBLP, Ei Compendex**; **CORE Unranked**, SJR Q4 book series/proceedings); Da Nang, Vietnam (Hybrid), Mar 10–12, 2027.
- **Submission deadline:** **2027-01-01** (17 days from 2026-12-15).
- **Fit & Advisor Verdict (`idea-evaluator` + `research-gap-finder`):** **Accept with Revisions** (strong thematic fit for *Responsible & Trustworthy AI*, *Robust & Safe AI*, *AI in Healthcare*). All 5 axes are valuable: 3 mandatory (Cross-Patient, Chronological Holdout, Continuous-EEG Event/FA/h) + 2 differentiating (Transfer 60–300s, 4 Clinical Noise Perturbations).
- **Non-destructive additions & 17-day Execution Plan (0% retraining of completed Baseline!):**
  1. **Days 1–2 (Dec 15–16) — Causal False-Alarm Control (post-hoc on saved `*_probs.npz`, 0 min retrain):**
     - Implement **Causal Persistence Filter** (require probability > threshold for $k$ consecutive seconds + event merging, parameters calibrated strictly on train/val — zero test leakage).
     - Compute **SzCORE Event-F1**, **Event Sensitivity @ fixed 1 FA/h & 2 FA/h**, and **Wilcoxon signed-rank paired tests** directly from saved `*_probs.npz`.
     - Add lightweight external baseline `--arch eegnet` (~40 lines PyTorch) and split ablation flags (`stage1_only`, `stage2_only`).
  2. **Days 3–6 (Dec 17–20 — Kaggle `heon29`):**
     - Run **Full Improvement 1** on **all 24/24 CHB-MIT** (~2–3h) and **all 79/79 Helsinki** (~1–1.5 days).
     - Run **EEGNet baseline** on **24/24 CHB-MIT** (~30 min) and **79/79 Helsinki** (~2h).
     - Run **4-row Ablation** on **24/24 CHB-MIT** (`Baseline` vs `+Stage 1` vs `+Stage 2` vs `+Stage 1+2`).
  3. **Days 7–9 (Dec 21–23):** Aggregate tables, paired tests, and Springer LNCS/LNICST figures.
  4. **Days 10–17 (Dec 24 – Jan 1):** Draft 12–15 page Springer LNICST manuscript, advisor review, final polish, submit.

### Track B — Q1 Journal Extension (Post-RAIDS or Direct Q1 if Advisor Prefers)
- Implement **Improvement 2 (Adaptive Dynamic Graph Learning)** and **Improvement 3 (Adaptive Gated Feature Fusion)** + persistence-filter threshold calibration to close the remaining **Channel Dropout (-20 pts)**, **Helsinki Cross-Patient (60.9% AUC)**, and **FA/h (target ≤ 1–2 FA/h)** gaps, with full 3-module ablation across CHB-MIT (24/24) + Helsinki (79/79).

---

## 8. Operational Notes & Workspace Conventions

- **Kaggle account:** `heon29` (2 concurrent T4×2 batch GPU slots). Never print raw access tokens.
- **Kaggle download:** Always use `KaggleApi().kernels_output(slug, path=str(out_dir), file_pattern=r"results/.*", page_size=200, quiet=True)` to avoid `.pyc` downloads and timeouts.
- **Stuck `QUEUED` / `CANCEL_ACKNOWLEDGED` workaround:** Stage a fresh slug (`-r2` / `-r3`) with updated `id` and `title` in `kernel-metadata.json` and push with `--accelerator NvidiaTeslaT4 --timeout 43200`.
- **Disk hygiene:** Keep `C:` clean; store all datasets, caches, and results on `D:\NCKH\dtdgc-ssffn`.
