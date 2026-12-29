# Nhật ký DTDGC-SSFFN đến 18/12/2026

> Lưu trữ. Các quyết định, trạng thái GPU, đường dẫn và danh sách việc chờ dưới đây thuộc các phiên trước. [Định hướng CP ngày 19/12](tien-do-cp-2026-12-20.md) thay thế mục 7. Xem [Tiến độ hiện tại](../00-tien-do/tien-do-hien-tai.md) để tìm tài liệu đang dùng.

> **Last updated:** 2026-12-17 (Rev 3 — RAIDS 2027 Scope Locked, 3-Seed EEGNet vs DTDGC, Architectural Dissection & `--readout channel_conv` Ready)  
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
- **Task:** Binary seizure detection (ictal vs. background) on **continuous EEG** (1s non-overlapping windows, 0.5–50 Hz 4th-order Butterworth causal `sosfilt`, 18 unified bipolar channels).
- **Strict leakage prevention (locked for RAIDS 2027 — do NOT re-split into LOSO-CV before submission):**
  - **Cross-Patient Generalization (`CP`, Leave-One-Patient-Out):** Train on all other patients (explicitly excluding the `chb01`/`chb21` same-subject pair!), max `source_cap=128` windows/class/patient from their first-seizure training slice, `lr=1e-3`, `cp_epochs=15`.
  - **Patient-Specific Holdout (`PS`, chronological unseen seizures):** Train boundary ends immediately after the **1st seizure** (`protocol()`). All subsequent seizures and continuous background form the test set (272.9 / 983.7 hours = 28% pre-first-seizure CHB data excluded, noted as a conservative choice in Limitations). Training uses 400 background + 400 ictal 1s windows (if 1st seizure < 400s, remaining ictal samples are augmented in-train only via replacement + Gaussian jitter `0.1 * std`), `lr=1e-3`, `ps_epochs=100`.
  - **Patient-Adaptive Transfer Learning (`FT60`, `FT180`, `FT300`):** Copy `CP` weights + `CP` normalizer; fine-tune (`ft_lr=1e-4`, `ft_epochs=30`) on **total 60s / 180s / 300s** drawn strictly from the pre-cut training region (`calibration()` prioritizes 50/50 ictal/background using earliest background seconds + real ictal seconds; skips budget if pre-cut labeled data < budget). Evaluated on the exact same continuous test set.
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

## 4. Refactored Codebase, Calibration, 24-Case Ablations, 3-Seed Benchmark & Dissection (Dec 15–17)

### 4.1 Standardized Results Layout (`results/01`–`07`, `results/README.md`)
- `01_reproduction/` — Table 1 reproduction (2/3/5-class), leakage splits (`a`–`f`).
- `02_window_benchmark_old/` — legacy window benchmark (do NOT mix with `03`–`06`).
- `03_clean_benchmark_dtdgc/` — clean 5-axis DTDGC baseline (CHB 24 + Helsinki 79, seed 7).
- `04_v1_multiscale_pilot/` — V1 multi-scale pilot (CHB 4 cases, Helsinki 6 cases).
- `05_ablation_chb_s7/` — full 24-case CHB-MIT seed-7 ablation (`dtdgc_logit`, `dtdgc_mean5`, `v1_full`, `eegnet`, `comparison.md`).
- `06_seeds_eegnet_vs_dtdgc/` — 3-seed (`7, 11, 23`) CHB-MIT comparison (`dtdgc_s11/23`, `eegnet_s11/23`, `report_3seeds.md`).
- `07_leakage_probes_chb01/` — `chb01` probes: 1-NN, neighbor exclusion, random-label memorization, EEGNet vs DTDGC under paper/email splits.

### 4.2 Causal FA/h Calibration (`src/fa_calibration.py`, `docs/fa-calibration-plan.md`)
- **Fixes applied:**
  1. Split long continuous alarms (> 300s) into 300s chunks (`max_alarm_s=300`) so multi-hour alarms cannot count as a single false alarm or inflate detection.
  2. Expanded threshold search grid up to `0.9999999` and switched continuous-stream outputs (`clean_benchmark.py`) to save raw **logits** (fixing float32 `1.0` probability saturation observed on 3.0% of CHB PS and 4.6% of Helsinki PS background seconds).
  3. Post-hoc parameter selection on predictions from other folds (`smoothing k ∈ {1,5,10,20}`, `persistence m ∈ {1,3,5,10}`, `threshold θ`), optimizing pooled sensitivity at targets **1 FA/h**, **2 FA/h**, and **SzCORE-style Event-F1**. See [limitations](../02-benchmark/hieu-chinh-nguong-fa.md).
- **Baseline CHB-MIT Calibrated Results (`03_clean_benchmark_dtdgc/chb24_s7/calibration/calibration.md`):**
  - `CP`: default `77.0% / 17.84 FAh` → `@1 FA/h: 19.0% / 1.20` | `@2 FA/h: 31.6% / 2.02` | Event-F1 `13.9% pooled / 24.1% subj-mean`.
  - `PS`: default `80.5% / 6.90 FAh` → `@1 FA/h: 42.0% / 0.98` | `@2 FA/h: 53.4% / 2.17` | Event-F1 `26.2% / 35.4%`.
  - `FT60 / FT180 / FT300` (`@1 FA/h`): `31.6% / 1.60` · `51.5% / 1.18` · `55.2% / 1.13` (`@2 FA/h`: `46.6% / 60.5% / 65.5%`).
  - Helsinki (`@1 FA/h`): `CP 22.2% / 1.02`, `PS 30.1% / 1.44`, `FT300 24.2% / 1.14`.

### 4.3 Two-Stage Multi-Scale (`V1`), Full 24-Case CHB-MIT Ablation & Helsinki V1 Pilot
- **Implementation (`src/models.py`):**
  1. `MultiScaleMAGSCN` (`k=5, 19, 51` = 20 / 75 / 200 ms depthwise branches + 1×1 BN GELU residual).
  2. `CausalMultiScaleContext` (`mean + max` 1s pooling → strictly causal dilated Conv1d `1s, 3s, 5s` with replicate left-padding; verified causality in `tests/test_v1_multiscale.py` & `tests/test_ablation_models.py`).
  3. `MeanContext` (`dtdgc_mean5` control: identical 5s window & pooling without multi-scale stem or dilated conv head).
- **Helsinki 6-Case V1 Pilot (`results/04_v1_multiscale_pilot/helsinki_pilot/results/`, `failed: []`):**
  - `CP (n=6)`: AUC `56.34 → 70.68 (+14.33)`, BAcc `52.79 → 60.73 (+7.93)`, F1 `13.62 → 22.44`.
  - `PS (n=6)`: AUC `74.19 → 77.65 (+3.46)`, BAcc `65.57 → 73.85 (+8.28)`, F1 `33.69 → 54.37 (+20.69)`, ev10 `82.0%/6.71 → 95.5%/2.99 FAh`.
  - `FT60 / FT180(n=4) / FT300(n=3)`: AUC `66.65→72.17 (+5.53)` / `68.35→78.24 (+9.89)` / `74.00→85.45 (+11.45)`.
- **Full 24-Case CHB-MIT Ablation (`results/05_ablation_chb_s7/`, seed 7):**
  - **Window-level Cross-Patient (`n=24`) decomposition:**
    - `dtdgc_logit` (Baseline 1s): AUC `78.91%`, BAcc `69.24%`, Spe `70.51%`, F1 `4.08%`, calibrated `@1 FA/h: 19.0%`.
    - `dtdgc_mean5` (5s + mean+max pool): AUC `80.35% (+1.44)`, BAcc `71.85% (+2.61)`, Spe `90.24% (+19.73)`, F1 `10.54%`, `@1 FA/h: 23.0% (+4.0)`, wins `18/24` AUC vs baseline.
    - `v1_full` (5s + multi-scale stem + causal 1/3/5s): AUC `81.86% (+2.95)`, BAcc `74.39% (+5.15)`, Spe `87.37% (+16.86)`, F1 `11.75%`, `@1 FA/h: 25.9% (+6.9)`, wins `18/24` vs baseline and `15/24` vs `mean5`.
    - `eegnet` (1,650 params, 1s): AUC `84.33% (+5.42)`, BAcc `73.20%`, Spe `91.16%`, F1 `11.78%`, `@1 FA/h: 24.1% (+5.2)`.
  - **Insight:** Roughly half the CP window gain comes from 5s context + removing `Flatten(7168)` (`mean5`), and half from multi-scale temporal modeling (`v1_full`). However, at matched **1–2 FA/h** across common subjects (`results/05_ablation_chb_s7/comparison.md`), `v1_full` shows **no statistically significant win** over `dtdgc_logit` (`p = 0.146–0.899`; e.g., CP `@1 FA/h +6.9` `p=0.155`, PS `@2 FA/h +16.1` `p=0.197`, PS `@1 FA/h -4.0`, FT180/300 `@1 FA/h -8.4 / -6.7`).

### 4.4 3-Seed Benchmark: EEGNet vs DTDGC (`results/06_seeds_eegnet_vs_dtdgc/report_3seeds.md`)
- Seeds `7, 11, 23` on CHB-MIT (23 unique subjects after merging `chb01/chb21`), post-hoc calibration targeting 1 & 2 FA/h, 10,000-draw subject bootstrap + paired Wilcoxon (`zsplit`):
  - **PS (`n=23`):** **EEGNet (1,650 params) significantly beats DTDGC (1.41M params)**:
    - `@1 FA/h`: `41.8% → 57.9%` (**`+16.1` pts**, 95% CI `[+6.8, +23.8]`, `W/L = 11/2`, **`p = 0.011`**).
    - `@2 FA/h`: `54.4% → 79.3%` (**`+24.9` pts**, 95% CI `[+6.4, +44.0]`, `W/L = 10/0`, **`p = 0.004`**).
  - **CP (`n=23`) / FT60 (`n=23`) / FT180 (`n=22`) / FT300 (`n=21`):** Event sensitivity at 1–2 FA/h has no significant difference (`p = 0.071–0.934`; CI crosses 0), while EEGNet has lower seed spread (`2.9–3.4` vs `5.2–12.6` in CP) and higher CP window AUC (`83.8–84.5%` vs `78.6–80.4%`).

### 4.5 Architectural Dissection & Leakage Probes (`docs/phan-tich-kien-truc-dtdgc.md`, `results/07_leakage_probes_chb01/`)
- **Parameter & bottleneck audit (PyTorch hooks, `width=64, features=56`, 1,414,821 total params vs paper's 1,428k):**
  - `project` (`Linear(320, 3584)`) holds **1,150,464 params (`81.3%` of model)** while destroying the 18-channel axis via `.mean(dim=1)` and squeezing outputs into a `rank ≤ 320` subspace whose `64` column axis lacks true temporal order yet shares `q/k/v` + `ModernTCN(k=51)` with the `MAGSCN` spatial branch.
- **Controlled `chb01` leakage probes (`07_leakage_probes_chb01/`):**
  - **1-NN band-power (0 learned params):** Hits **`89.6%`** on 5-class `pool-all-overlap` (matching DTDGC `88.6%`). Prohibiting `±1s` same-file train neighbors (~3 clips) drops accuracy **`-11.8` pts (`89.6% → 77.8%`)**, whereas removing the exact same count of random same-class clips preserves **`89.6%`**.
  - **Paper baseline contradiction:** 5-class EEGNet is reported as `73.11%` (Fig. 7 text) vs `88.22%` (Table 9, 90.2k params) with no training details. Under the same runner on `chb01`, standard EEGNet-8,2 (`1,650–2,037` params) matches or outperforms DTDGC across splits (`90.2%` at `lr=0.01` vs DTDGC `88.6%`).
  - **Random-label memorization (Zhang et al. 2017):** On 2,000 shuffled-label 5-class `chb01` windows, DTDGC memorizes **`93.5%`** (train loss `0.22`), whereas EEGNet reaches **`35.2%`** (`lr=1e-4`) / **`45.7%`** (`lr=0.01`).

### 4.6 `--readout channel_conv` Ablation (Implemented & Staged, 2026-12-17)
- **Motivation:** Directly test Proposal #3 (`docs/phan-tich-kien-truc-dtdgc.md#L461`) without leaking the Journal V2/V3 designs.
- **Code (`--readout channel_conv`, default `--readout project` preserved):**
  - `src/spectral_graph.py`, `src/models.py`, `src/paper_run.py`, `src/window_benchmark.py`, `src/clean_benchmark.py`, `scripts/launch_clean_benchmark_kaggle.py`, `tests/test_ablation_models.py`.
  - Replaces `.mean(dim=1)` + `Linear(320, 3584)` (`1,150,464` params) with channel-mixing `Conv1d(5 * 18, 56, 1)` (`5,096` params), cutting total model size by **81%** (`1,414,821 → ~269k`).
- **Status (2026-12-17):** Syntax verified (`py_compile` pass); staged at `results/kaggle_kernels/dtdgc-full-chb-noproj-s7/run.py`, blocked on push because both `adonis122` and `heon29` reached Kaggle's `30.00 hours` weekly GPU quota. Awaiting compute route (Colab GPU / 3rd Kaggle account / local RTX 3050 / quota reset).
- **Local 4-case pilot (2026-12-18, RTX 3050, seed 7, `results/05_ablation_chb_s7/dtdgc_channel_conv_local/`):** cases chb01, chb11, chb12, chb21 (picked because DTDGC lost most to EEGNet in PS). Window AUC mean: PS `80.4 → 90.7` (EEGNet `92.4`), CP `77.4 → 78.9` (EEGNet `84.5`), FT300 `86.7 → 91.8` (EEGNet `88.0`). Hardware control: original `project` rerun locally on chb11 gives PS `86.7` vs Kaggle `86.5`. Calibrated FA/h comparisons use only 3 subjects and are unstable. The 24-case run still waits for Kaggle GPU.
- **Leakage-chb01-08 (2026-12-18, `results/07_leakage_probes_chb01-08/summary.md`):** 1-NN band power on `pool-all-overlap` 5-class: `88.5%`, `73.8%` with `±1 s` neighbours banned, `88.3%` with the class-matched random-removal control; every case drops. DTDGC / EEGNet / 1-NN 5-class mean: email `38.1 / 38.5 / 40.6`, pool-all-overlap `75.6 / 75.3 / 88.5`.

### 4.7 Paper Baselines DeepConvNet and TCN (2026-12-18)
- **Code:** `src/models.py` (`DeepConvNet`, `TCN`, `BASELINES`), `src/paper_run.py`, `src/clean_benchmark.py --arch deepconvnet|tcn`, `scripts/launch_clean_benchmark_kaggle.py`, `tests/test_ablation_models.py`.
- **DeepConvNet:** Schirrmeister et al. 2017 Deep4 layout (temporal conv 10 + spatial conv over 18 channels, then 25/50/100/200 filters, kernel 10, max-pool 3, dropout 0.5, ELU, BatchNorm), with `padding = kernel // 2 - 1` so four pooling stages fit a 256-sample window. `275,577` params (paper Table 9: `217.28k`, config not given).
- **TCN:** Bai et al. 2018 generic TCN on the 18 channels: 4 residual blocks, 64 hidden channels, kernel 5, dilations 1/2/4/8, causal left padding, ReLU, dropout 0.2, no weight norm, global mean over time before the linear head (the 1 s window is short, so the last step alone would see only ~0.5 s). `150,978` params (paper: `152k`).
- **Paper's EEGNet has `90.2k` params; ours is EEGNet-8,2 with `1,650`.** The paper gives no configuration, so the report must state both.
- **Runs:** queued locally, seed 7, same cache and protocol as `dtdgc_logit`/`eegnet` → `results/05_ablation_chb_s7/{deepconvnet,tcn}/`.

---

## 5. 2025–2026 External Benchmark & Literature Alignment

- **SzCORE Framework (*Epilepsia* 2025):** `https://doi.org/10.1111/epi.18113` · `https://arxiv.org/abs/2402.13005` · `https://github.com/esl-epfl/szcore`
- **SzCORE Challenge Report (May 2025, 28 models on 4,360h continuous EEG):** `https://arxiv.org/abs/2505.18191` — v2 (revised May 2026) Table 1: top model SeizureTransformer **Event-F1 = 32%**, sensitivity 37%, precision 29%, 1.34 FP/day (v1 abstract said F1 43%, precision 45%); median F1 over 28 entries about 6%; nearly all teams self-reported much higher scores.
- **CBraMod (ICLR 2025) Table 8, CHB-MIT on the BIOT protocol (train chb01–19, test chb22–23, 10 s, 16 ch):** balanced acc / AUC-PR / AUROC: CBraMod 0.740 / 0.369 / 0.889, EEGNet 0.566 / 0.191 / 0.805.
- **Johny & Sankoorikal (Nov 2026, arXiv 2611.26929):** audit of that BIOT CHB-MIT protocol (≥14 papers): 2 test patients, positives only when a window holds a seizure start/end index, many duplicated test positives; a reported +29.5–36.2 AUROC adaptation gain shrinks to −1.1 to +5.7 under matched probes.
- **Shah et al. (*IEEE SPMB* 2020/2021 — OVLP vs TAES):** `https://doi.org/10.1109/SPMB50085.2020.9353631`
- **Stevenson et al. (*Scientific Data* 2019 — Helsinki dataset):** `https://doi.org/10.1038/sdata.2019.39` · `https://doi.org/10.5281/zenodo.1280683`
- **Tang et al. (*ICLR 2022* — Static vs Dynamic EEG GNN):** `https://arxiv.org/abs/2104.08336`
- **CG-MambaNet (Jun 2026, CHB-MIT strict LOPO):** `https://arxiv.org/abs/2606.08226` — seizure *prediction* (30-min preictal, interictal ≥4 h from seizures, 10 s windows, 16 ch, 22 cases, 5 seeds): LOPO ROC-AUC 0.815; 112 FA/h at window level, 0.32 FA/h after 60 s smoothing + 30 s persistence, counting any alarm inside the 30-min preictal window as a hit. Validation split is random by window within training patients; no EEGNet comparison. Not comparable to our detection benchmark.
- **Hybrid Ensemble (Dana & Ahmed, Sep 2026, CHB-MIT strict LOPO):** `https://arxiv.org/abs/2609.35876` — 74.2% sensitivity @ 1.24 FA/h.
- **Honest Neonatal Evaluation (2026, Helsinki):** `https://doi.org/10.1088/1873-4030/aea852`
- **2026 Dynamic Graph / Prior-Gated Fusion on CHB-MIT:** Lu et al. (*Biomedical Engineering Letters* 2026, `https://doi.org/10.1007/s13534-026-00638-0`); Zhang et al. (Oct 2026, `https://doi.org/10.7507/1001-5515.202604046`).

---

## 6. Presentation, Reports & Documentation Artifacts

- **Advisor Progress Report (Phase 1):** [reproduction report](../03-paper-goc/ket-qua-tai-lap-chb24.md).
- **Benchmark & V1 Slide Deck (`slides/`):**
  - `slides/dtdgc-theme.sty` — Typst-inspired `297mm × 167.0625mm` Beamer theme, New Computer Modern (`NewCM10`, fallback `texgyretermes`), UIT Deep Navy (`#1B365D`) + Clinical Teal (`#1E6F6B`) + Alert Terracotta (`#B83B2A`).
  - `slides/slides.tex` & `slides/slides.pdf` — 12 pages (`xeLaTeX` on Overleaf; upload `dtdgc-theme.sty` + `figs/` alongside `main.tex`).
- **Research Audits & Plans (`docs/`):**
  - [Architectural dissection](../03-paper-goc/phan-tich-kien-truc-dtdgc.md), 1-NN, neighbor-exclusion and random-label probes.
  - [Contribution audit](danh-gia-dong-gop-truoc-ablation.md).
  - [Reviewer Q&A](../04-lite/phan-bien-protocol-va-v1.md), pre-seizure data and post-ictal FA checks.
  - [Post-hoc calibration](../02-benchmark/hieu-chinh-nguong-fa.md), long alarms and logit storage.

---

## 7. Publication Roadmap & Locked Decisions

### Track A — First Paper Target: **EAI RAIDS 2027** (Deadline **2027-01-01**, Springer LNICST, Hybrid Da Nang)
- **URL:** `https://raids.eai-conferences.org/2027/call-for-papers/` · **Track:** *Responsible & Trustworthy AI / AI in Healthcare*.
- **Locked Positioning Decision (2026-12-17):** Frame as a **Responsible EEG Auditing, Architectural Dissection & Continuous Benchmarking paper**, NOT as a novel-architecture paper. Specifically:
  - Audited leakage + 1-NN / neighbor-exclusion / random-label memorization + paper baseline contradictions.
   - 5-axis continuous-EEG benchmark on CHB-MIT (24/24) + Helsinki (79/79) with post-hoc calibration targeting 1–2 FA/h.
  - 3-seed proof that compact **EEGNet (1,650 params)** significantly outperforms **DTDGC-SSFFN (1.41M params)** on PS (`p=0.011 / 0.004`).
  - Small, honestly evaluated architectural ablations (`dtdgc_mean5`, `v1_full`, `--readout channel_conv`) — **hold back Adaptive Dynamic Graph (V2) and Noise-Aware Adaptive Gated Fusion (V3) for Track B**.
- **Locked Split Decision:** Keep the current chronological first-seizure holdout unchanged for RAIDS (matches Ma et al.'s causal claim and unifies CP/PS/FT onto one test set); report all tables on common-subject subsets (`n=23/22/21` CHB, `n=26` Helsinki), include label-budget table, and disclose the 28% pre-first-seizure data & CP same-train-region in Limitations.
- **Standard 7-Section Structure (aligned with Ali 2024, Brookshire 2024, SzCORE, Desta 2026):**
  1. Introduction → 2. Related Work → 3. Audit & Architectural Dissection → 4. 5-Axis Continuous-EEG Benchmark & LOPO FA/h Calibration → 5. Experimental Results (RQ1–RQ4) → 6. Discussion, Limitations & 5-Point Responsible EEG Checklist → 7. Conclusion.
- **Remaining Short Pre-Submission Runs (Dec 17–19, pending GPU availability):**
  1. Run `--readout channel_conv` on 24-case CHB-MIT (seed 7).
  2. Extend leakage probes (`1-NN` + `±1s` exclusion + `EEGNet` vs `DTDGC`) from `chb01` to `chb01–08` to eliminate the `n=1` limitation.
  3. Run `PS` with `lr=1e-4` + chronological early stopping on CHB to isolate LR vs parameter count.

### Track B — Journal Q1 / Top Conference Extension (Held Back Post-RAIDS)
- Focus heavily on **Cross-Patient Generalization (`CP`)** + **Robustness**:
  - Compact backbone without `project` (`channel_conv` + InstanceNorm per channel/sample).
  - **Adaptive Dynamic Graph Learning** (hybrid prior + data-driven adjacency with channel reliability mask + Channel Dropout training to close the `-20.2` pts 8-channel dropout gap).
  - **Multi-scale Temporal Modeling** + **Noise-Aware Adaptive Gated Feature Fusion** (dynamically down-weighting corrupted branches under EMG/motion artifacts).
  - Full multi-seizure LOPO CP + LOSO-CV variants, 3–5 seeds, external baselines (EEGNet, ATCNet, BIOT/CBraMod), and an additional cohort (Siena or TUSZ).

---

## 8. Operational Notes & Workspace Conventions

- **Kaggle accounts:** `heon29` and `adonis122` (both T4×2 batch GPU accounts; **both reached their 30.00h weekly GPU quota on 2026-12-17**). Tokens live in `%USERPROFILE%\.kaggle\`; never print raw tokens.
- **Kaggle download:** Always use `KaggleApi().kernels_output(slug, path=str(out_dir), file_pattern=r"results/.*", page_size=200, quiet=True)` (or `file_pattern=r"results/.*\.json"` if `.npz` times out) to avoid `.pyc` downloads.
- **Stuck `QUEUED` / `CANCEL_ACKNOWLEDGED` workaround:** Stage a fresh slug (`-r2` / `-r3`) with updated `id` and `title` in `kernel-metadata.json` and push with `--accelerator NvidiaTeslaT4 --timeout 43200`.
- **Disk hygiene:** Keep `C:` clean; store all datasets, caches, and results on `D:\NCKH\dtdgc-ssffn` (`.gitignore` should exclude `*.edf` and LaTeX build junk). Local Windows machine has low pagefile (`WinError 1455` when importing `torch` + `scipy` via pytest), so verify syntax locally via `py_compile` and run GPU/pytest checks on Kaggle/Colab/RTX 3050.
