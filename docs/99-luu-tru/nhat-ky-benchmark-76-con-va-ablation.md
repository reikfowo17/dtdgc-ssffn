# Nhật ký benchmark 76 cơn và các đợt ablation sau đó

> Phần đầu ghi lại `02_window_benchmark_old`. Từ mục “Ablation run” là đợt khác. Dùng [quy trình hiện tại](../02-benchmark/chia-du-lieu-va-kiem-tra-output.md) để đọc kết quả 174 cơn.

Mục tiêu: đo DTDGC-SSFFN theo protocol sạch ở những khía cạnh mà bài báo không báo cáo, để biết model yếu ở đâu rồi mới chọn hướng cải tiến (đồ thị động, đa thang thời gian, gated fusion). Baseline so sánh là model do nhóm tự huấn luyện, **không phải** con số trong Table 1.

## Phạm vi

- Bài toán **2 lớp (phát hiện cơn)**. Bài toán 3/5 lớp đã cho thấy gần mức ngẫu nhiên khi chia sạch (mục 4b của báo cáo tổng hợp), nên chưa đưa vào benchmark.
- 24 ca CHB-MIT, cửa sổ 1 s, 18 kênh, cấu hình model như bản tái lập (CWT 150 scale + ModernTCN).
- Tối ưu theo lượt quét chb01: lr 1e-3, batch 32, z-score theo tập train, nhiễu 0,1, bước chồng 0,5 s.

## Chia dữ liệu (giống nhau cho mọi model của một bệnh nhân p)

- **Train của p**: 400 cửa sổ mỗi loại từ các file của đợt cơn đầu tiên (giống `author_run`, tức 2000 mẫu, 400 cơn).
- **Test của p**: **toàn bộ** các giây của các file test (tối đa 3 đợt cơn sau đợt train), cửa sổ 1 s không chồng. Mọi cơn trong test đều thuộc đợt chưa dùng để train.

## Bốn model cho mỗi bệnh nhân p

| Ký hiệu | Huấn luyện | Hướng đánh giá |
|---|---|---|
| PS (patient-specific) | Train của p, 100 epoch | Cơn chưa từng gặp, cảnh báo sai, độ bền nhiễu |
| CP (cross-patient) | Train của 23 bệnh nhân còn lại, 15 epoch, không dùng dữ liệu của p | Tổng quát hóa sang bệnh nhân mới |
| FT (fine-tune) | Khởi tạo từ CP, fine-tune trên train của p, lr 1e-4, 30 epoch | Thích ứng bệnh nhân mới |

Cả ba model đều được chấm trên cùng tập test của p.

## Chỉ số

1. **Theo cửa sổ (toàn bộ test liên tục):** AUC, độ nhạy, độ đặc hiệu, balanced accuracy, F1 lớp cơn ở ngưỡng 0,5. Kèm accuracy trên 20 lần rút 500 s (100 cơn + 400 không cơn) để nối với kết quả cũ.
2. **Theo sự kiện:** làm trơn xác suất cơn theo trung bình trượt nhân quả k ∈ {1, 5, 10} giây, ngưỡng 0,5. Mỗi đoạn liên tục vượt ngưỡng là một cảnh báo; hai cảnh báo cách nhau dưới 30 s được gộp. Cơn được phát hiện nếu có cảnh báo chạm vào [onset − 30 s, offset + 30 s]. Báo cáo độ nhạy theo cơn, độ trễ phát hiện (giây), **số cảnh báo sai mỗi giờ (FA/h)** trên thời lượng không cơn. Xác suất từng giây được lưu lại để tính lại với ngưỡng khác mà không cần huấn luyện lại.
3. **Độ bền trước nhiễu** (model PS và FT, trên tập con cố định: mọi cửa sổ cơn + 2000 cửa sổ không cơn), nhiễu thêm vào tín hiệu đã lọc trước bước chuẩn hóa:
   - nhiễu Gaussian băng 0,5–50 Hz, SNR 20 / 10 / 5 / 0 dB;
   - nhiễu cơ (EMG) băng 20–50 Hz, SNR 20 / 10 / 5 / 0 dB;
   - mất kênh: 1 / 2 / 4 / 8 trên 18 kênh bị đặt bằng 0;
   - nhiễu chuyển động (xung tắt dần trên 2 kênh ngẫu nhiên), biên độ 2 / 5 / 10 / 20 lần độ lệch chuẩn kênh.
   Chỉ số: AUC, balanced accuracy, độ nhạy, độ đặc hiệu.

## Thực thi

`src/window_benchmark.py`:

```
python -m src.window_benchmark bundle --cases chb01 ... --data-dir /tmp/data --cache /tmp/cache   # tải EDF, cắt cửa sổ, xóa EDF
python -m src.window_benchmark fold --case chb01 --cache /tmp/cache --out results/benchmark        # PS + CP + FT + nhiễu
python -m src.window_benchmark summary --out results/benchmark
```

Chạy trên Kaggle 2×T4: bước `bundle` chạy tuần tự trên CPU, sau đó 24 fold chia cho 2 GPU. Ước tính khoảng 4–5 giờ.

## Kết quả lượt chạy Kaggle (11/12/2026)

[Job benchmark](https://www.kaggle.com/code/adonis122/dtdgc-ssffn-benchmark) đã hoàn tất. Đã tải [bảng tổng hợp](../../results/archive/window_benchmark_old/results/benchmark/summary.md), đủ 24 báo cáo JSON và 24 tệp xác suất NPZ; mỗi ca có PS, CP và FT. Các chỉ số cửa sổ và tỷ lệ phát hiện/báo giả tổng hợp đã được đối chiếu với báo cáo từng ca. Tập test có 76 cơn trong các file đã chọn.

- **Theo cửa sổ:** AUC / balanced accuracy lần lượt là **92,2 / 85,1%** (PS), **79,4 / 71,5%** (CP) và **92,7 / 84,5%** (FT).
- **Theo cơn, làm trơn 10 giây:** PS phát hiện **70/76** cơn với **1,46 báo giả/giờ**; CP **51/76** với **6,20 báo giả/giờ**; FT **73/76** với **1,60 báo giả/giờ**. Độ trễ trung vị của các cơn phát hiện được lần lượt là 7, 6 và 7 giây. Giá trị 10 giây là một cấu hình đã đo trên test; cần chọn cấu hình trên validation nếu dùng làm điểm vận hành chính.
- **Độ bền:** Khi mất 4/18 kênh, balanced accuracy của PS giảm từ **85,1% xuống 71,8%** trên tập con đánh giá nhiễu.

**Giới hạn của lượt chạy:** CP thực tế loại theo mã ca, không theo định danh người. [PhysioNet](https://physionet.org/content/chbmit/1.0.0/#methods) xác nhận `chb01` và `chb21` là hai lần ghi của cùng một người. Cả hai fold này đều giữ phiên còn lại trong tập huấn luyện CP, và FT kế thừa checkpoint đó. Vì vậy, cần chạy lại CP/FT cho hai fold, loại cả hai mã khỏi tập huấn luyện CP, rồi tổng hợp lại trước khi gọi kết quả là *leave-one-subject-out*.

## Sau benchmark

Đối chiếu điểm yếu với các module dự kiến cải tiến:
- CP thấp hơn nhiều so với PS → đồ thị động thích ứng theo bệnh nhân.
- Phát hiện cơn trễ hoặc FA/h cao → ngữ cảnh đa thang thời gian.
- Nhạy với mất kênh hoặc nhiễu → gated fusion / trọng số kênh thích ứng.

## Ablation run on full CHB-MIT (started 15/12/2026)

All runs use the same protocol as the baseline (`src/clean_benchmark.py`, 24 cases, seed 7) and now save log-odds (`<model>_logit` in `_probs.npz`). `src/fa_calibration.py` reads the logits when they are present, which avoids probabilities saturating at 1.0.

| Tag (Kaggle) | Account | Flags | Question it answers |
|---|---|---|---|
| `baseline-logit` | heon29 | (default) | Baseline with logits, so it can be compared against V1 at a fixed FA/h |
| `v1-full` | heon29 | `--temporal multiscale --context-s 5` | Main result for V1 |
| `stage1` | heon29 (queued) | `--temporal multiscale` | Multi-scale stem alone, 1 s input |
| `mean5` | adonis122 | `--context mean --context-s 5` | Control: 5 s of input with a plain average, i.e. does extra input alone explain V1? |
| `stage2` | adonis122 (queued) | `--context causal --context-s 5` | Causal multi-scale head on the single-scale stem |
| `eegnet` | adonis122 | `--arch eegnet` | External baseline (EEGNet-8,2) |

Results download to `results/05_ablation_chb_s7/<tag>/results/`. Then run `python -m src.fa_calibration --probs <dir> --out <dir>/calibration` for each tag. Compare at 1 and 2 FA/h, with a per-case Wilcoxon test against `baseline-logit`.

### Results on CHB-MIT (16/12/2026, 4 of 6 runs)

Full table: `results/05_ablation_chb_s7/comparison.md`. Each run was compared with `baseline-logit`:
- on the same cases;
- with chb01 and chb21 merged into one subject (23 subjects);
- with FA/h calibrated on other folds' predictions (`src/fa_calibration.py`, on the tail `1-p` computed from logits). See [calibration limits](../02-benchmark/hieu-chinh-nguong-fa.md).

Checks:
- The `baseline-logit` rerun is identical to the original baseline: the largest probability difference is 6e-8.
- No configuration hits the edge of the threshold grid.

| Model, budget | V1 vs baseline Δ sensitivity (95% CI), p | mean5 vs baseline | EEGNet vs baseline |
|---|---|---|---|
| PS, 1 FA/h | -4.0 (-29.0, +12.4), p=0.15 | +1.7 (-10.0, +11.7), p=0.26 | **+12.6 (+4.7, +21.2), p=0.015** |
| PS, 2 FA/h | +16.1 (+1.5, +29.9), p=0.20 | +1.1 (-3.3, +6.2), p=0.69 | **+23.6 (+6.0, +39.9), p=0.035** |
| CP, 1 FA/h | +6.9 (-0.6, +17.5), p=0.16 | +4.0 (-1.7, +11.7), p=0.56 | +5.2 (+0.6, +12.6), p=0.20 |
| FT300, 1 FA/h | -6.7 (-22.2, +4.1), p=0.71 | -8.5 (-20.6, +1.0), p=0.19 | +3.0 (-4.6, +7.6), p=0.57 |

Findings:
1. V1's higher window AUC (PS median 0.95 vs 0.89) does **not** turn into a consistent gain at a fixed FA/h. Gains and losses vary across model and budget, and none is significant.
2. `mean5` is about the same as the baseline at a fixed FA/h.
3. EEGNet beats DTDGC-SSFFN for PS at both budgets. The bootstrap CIs exclude 0 and the nominal Wilcoxon p is below 0.05. After correcting for about 30 comparisons per run, no p-value remains significant.
4. Every result comes from a single seed. A claim of the form "EEGNet is better" needs more seeds before it goes in the paper.

### Extra seeds (queued 16/12/2026)

Kernel `dtdgc-full-chb-seeds` runs baseline and EEGNet with seeds 11 and 23, in the order (dtdgc,11), (eegnet,11), (dtdgc,23), (eegnet,23). Estimated time is about 6 hours: baseline takes about 2 hours and EEGNet about 40 minutes per run.

Launch command:
`scripts/launch_clean_benchmark_kaggle.py --archs dtdgc eegnet --seeds 11 23`

Results land in `results/06_seeds_eegnet_vs_dtdgc/<arch>_s<seed>/`. The analysis goal is to see whether EEGNet's PS gain (seed 7: +12.6 at 1 FA/h, +23.6 at 2 FA/h) holds for every seed.

### Extra seed results (16/12/2026)

The kernel finished in about 4.9 hours. All four runs have 24/24 cases with `failed=[]`, and the 8 tests passed on Kaggle. The test streams (`cat`, `file_idx`, `block_idx`, `sec`) are identical to seed 7. Predictions differ from seed 7, which confirms the seed changed training. No calibration point hit the edge of the threshold grid.

Script: `scripts/compare_seeds.py`. Run on seed 7 alone it reproduces `comparison.md` exactly.

Outputs:
- `results/06_seeds_eegnet_vs_dtdgc/report_3seeds.md` covers seeds 7, 11 and 23.
- `results/06_seeds_eegnet_vs_dtdgc/report_s11_s23.md` covers only the two new seeds, which serve as the confirmatory test.

EEGNet − DTDGC-SSFFN, 23 subjects, in percentage points:

| Point | s7 | s11 | s23 | Pooled over 3 seeds (95% CI), p | New seeds only, p | Baseline spread across seeds |
|---|---|---|---|---|---|---|
| PS, 1 FA/h | +12.6 | +17.8 | +17.8 | +16.1 (+6.8, +23.8), p=0.011 | +17.8, p=0.033 | 0.6 |
| PS, 2 FA/h | +23.6 | +26.4 | +24.7 | +24.9 (+6.4, +44.0), p=0.004 | +25.6, p=0.008 | 2.9 |
| CP, 1 FA/h | +5.2 | +1.7 | +2.3 | +3.1 (−2.2, +9.9), p=0.071 | +2.0, p=0.047 | 5.2 |
| FT300, 1 FA/h | +3.0 | −6.7 | −4.8 | −2.8 (−9.0, +5.0), p=0.71 | — | 11.5 |
| FT300, 2 FA/h | −1.8 | +9.1 | −1.8 | +1.8 (−1.5, +6.9), p=0.59 | — | 13.9 |

At the PS points, mean FA/h is 1.10 for the baseline vs 1.01 for EEGNet, and 2.10 vs 1.98. EEGNet's gain does not come from extra false alarms.

Findings:
1. **The EEGNet PS gain replicates on all three seeds.** The hypothesis "PS at 1 and 2 FA/h" was written down before the new seeds ran. On the two new seeds alone, the p-values are 0.008 and 0.033, and both pass Holm correction for 2 tests at α=0.05. The baseline's own PS spread across seeds (0.6 and 2.9 pp) is far smaller than the gain. Wilcoxon only has 23 subjects, so the CIs are still wide.
2. **Neither CP nor any FT variant shows a stable gain.** The sign changes between seeds.
3. **Fine-tuning results are very sensitive to the seed.** The baseline's spread across seeds reaches 25.9 pp for FT60 at 1 FA/h and 11–14 pp for FT300. Any single-seed comparison of FT variants (including V1 vs baseline at FT300) is not reliable.
4. **Whether fine-tuning beats PS depends on the architecture.** With the baseline, FT300 is far above PS (59.4 vs 41.8 at 1 FA/h). With EEGNet, PS and FT300 are about equal (57.9 vs 56.6). A paper should not state "FT is better than PS" as a general conclusion.
5. V1 has only one seed, so the V1 vs baseline comparison remains open. Given finding 3, V1's PS change (−4.0 / +16.1) must be compared with V1's own seed spread before anything is concluded.
