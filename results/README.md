# Kết quả DTDGC-SSFFN

**20/12/2026 · CHB-MIT:** đã gom chuẩn **19/30 lượt** cấu hình × seed đủ 24 ca (đã gộp 5 lượt từ `tmp/` và hiệu chỉnh FA/h) vào `04_chb_benchmark/` với cấu trúc đồng nhất `<mô_hình>_s<seed>/`.

| Cần xem | Tài liệu |
|---|---|
| **Bảng tổng hợp mọi lượt đủ 24 ca (19/30 lượt)** | [04_chb_benchmark/reports/summary_all_runs.md](04_chb_benchmark/reports/summary_all_runs.md) |
| Ablation seed 7 (DTDGC, Mean5, V1 Full, EEGNet) | [04_chb_benchmark/reports/ablation_s7.md](04_chb_benchmark/reports/ablation_s7.md) |
| So sánh EEGNet và DTDGC qua 3 seed | [04_chb_benchmark/reports/eegnet_vs_dtdgc_3seeds.md](04_chb_benchmark/reports/eegnet_vs_dtdgc_3seeds.md) |
| Phân tích tổng hợp CP 13 lượt cũ (trước khi gộp 5 lượt từ `tmp/`) | [05_chb_cp_analysis/README.md](05_chb_cp_analysis/README.md) · [Phân tích lỗi](05_chb_cp_analysis/phan-tich-loi.md) · [Đối chiếu kiến trúc](05_chb_cp_analysis/kien-truc.md) |
| Đối chứng CP First vs Matched Multi (360 run) | [06_chb_cp_matched_multi/cp_matched_multi_report.md](06_chb_cp_matched_multi/cp_matched_multi_report.md) |
| **Ảnh bảng kiểu LaTeX (`.tex` + `.png` 300 DPI)** | [tables/](tables/) (8 bảng, sinh bằng [scripts/render_latex_tables.py](../scripts/render_latex_tables.py)) |
| Quy tắc đánh giá | [Chia tập](../docs/02-benchmark/chia-du-lieu-va-kiem-tra-output.md) · [Hiệu chỉnh ngưỡng](../docs/fa-calibration-plan.md) |

## Cấu trúc thư mục chuẩn

Khi trích số, ghi cả FA/h thực tế và phạm vi bệnh nhân. Mức 1 và 2 FA/h là mục tiêu chọn ngưỡng. Các bản pilot và benchmark cũ được tách riêng trong `99_archive_and_pilots/` để tránh trộn số liệu.

| Thư mục | Nội dung | Thước đo chính |
|---|---|---|
| `01_paper_reproduction/` | Tái lập Table 1 của paper (2/3/5 lớp, protocol tác giả và sweep siêu tham số) | Accuracy theo cửa sổ |
| `02_leakage_probes/` | [Kiểm tra ảnh hưởng của cửa sổ chồng và lân cận thời gian](02_leakage_probes/chb01_08/summary.md) (`chb01/`, `chb01_08/`) | Accuracy, 1-NN |
| `03_baseline_full/` | Benchmark sạch 5 trục gốc (`src.clean_benchmark`) của DTDGC-SSFFN seed 7 (`chb24_s7/`, `helsinki79_s7/`) | Sens @ 1 và 2 FA/h |
| `04_chb_benchmark/` | **Toàn bộ các lượt đủ 24 ca CHB-MIT** theo định dạng phẳng `<mô_hình>_s<seed>/` (`chbXX.json`, `chbXX_probs.npz`, `calibration/`) và thư mục `reports/` | AUROC, Sens @ 1 và 2 FA/h |
| `05_chb_cp_analysis/` | Báo cáo phân tích CP, lỗi bỏ sót, độ trễ, nhiễu và đối chiếu kiến trúc với Ma et al. (tổng hợp 19/12, 13 lượt) | AP, AUROC, Sens, FA/h, Event-F1 |
| `06_chb_cp_matched_multi/` | Báo cáo, CSV, hình và `scores/` của thí nghiệm CP First vs Matched Multi (5 mô hình × 3 seed × 24 ca) | AUROC, AP, Sens, Event-F1, kiểm định theo người |
| `07_causal_logit_norm/` | [Chuẩn hóa CP logit trực tuyến nhân quả](07_causal_logit_norm/report.md) (5 kiến trúc × 3 seed × 5 phương pháp + kiểm chứng chéo [Helsinki](07_causal_logit_norm/helsinki_check.md)) | Sens @ 1/2 FA/h, Macro, Event-F1, kiểm định theo người |
| `99_archive_and_pilots/` | Lưu trữ dữ liệu cũ, pilot cục bộ/một phần và staging kernel (không trộn với bảng chính) | — |

## 01_paper_reproduction

| Thư mục con | Nội dung |
|---|---|
| `a_table1_initial_24cases/` | Lần tái lập đầu tiên, 24 ca, chia chặt theo cơn |
| `b_chb01_leakage_checks/` | `chb01`: chia sạch và các cách chia có rò rỉ (random, overlap 80/20, 400 s) |
| `c_author_protocol_chb01/` | `chb01` theo protocol tác giả xác nhận qua email, lr 0.01 và 1e-4 |
| `d_author_protocol_24cases/` | 24 ca theo protocol tác giả (`lr0.01/`, `lr1e-4/`, `kaggle_raw_*`, `local_lr0.01/`) |
| `e_split_leakage_chb01-08/` | Thử các cách chia (`pool-all-overlap`, `pool-train-augment`, `pool-all-augment`), `chb01–08` |
| `f_hparam_sweep_chb01/` | Quét siêu tham số trên `chb01`, tổng hợp ở `summary.md` |

## 04_chb_benchmark (19/30 lượt đủ 24 ca)

Mỗi thư mục `<mô_hình>_s<seed>/` chứa trực tiếp `chb01.json`..`chb24.json`, `chb01_probs.npz`..`chb24_probs.npz` và thư mục `calibration/`:

- **DTDGC (Original):** `dtdgc_s7`, `dtdgc_s11`, `dtdgc_s23`
- **DTDGC + Channel Conv:** `dtdgc_channel_conv_s7`, `dtdgc_channel_conv_s11`
- **DTDGC Mean5:** `dtdgc_mean5_s7`
- **V1 Full:** `v1_full_s7`
- **V1 + Channel Conv:** `v1_channel_conv_s7`, `v1_channel_conv_s11`, `v1_channel_conv_s23` *(đã gộp từ `tmp/` ngày 20/12)*
- **EEGNet:** `eegnet_s7`, `eegnet_s11`, `eegnet_s23`
- **DeepConvNet:** `deepconvnet_s7` *(đã gộp từ `tmp/` ngày 20/12)*, `deepconvnet_s11`, `deepconvnet_s23`
- **TCN:** `tcn_s7` *(đã gộp từ `tmp/` ngày 20/12)*, `tcn_s11`, `tcn_s23`

## 99_archive_and_pilots

- `window_benchmark_old/`: benchmark cũ (`src.window_benchmark`, 76 cơn). **Không trộn số với `03`–`06`.**
- `v1_multiscale_pilot/`: pilot V1 multiscale trên vài ca CHB và Helsinki.
- `cp_pilot_s7/`: pilot First/Multi 6 ca cục bộ, seed 7.
- `ablation_s7_local_pilots/`: các lượt cục bộ/một phần (`deepconvnet_partial_11cases`, `dtdgc_channel_conv_local`, `v1_channel_conv_local`, `pilot_3cases`, `threshold_oracle`, `kaggle_seeds_run.log`).
- `kaggle_kernels/`: code đóng gói để đẩy lên Kaggle (`run.py`, `kernel-metadata.json`), không phải kết quả.

## Chạy lại các bảng tổng hợp

```pwsh
python scripts/summarize_runs.py --out results/04_chb_benchmark/reports/summary_all_runs.md
python scripts/compare_ablation.py --root results/04_chb_benchmark --ref dtdgc_s7 --runs v1_full_s7 dtdgc_mean5_s7 eegnet_s7 v1_channel_conv_s7 --out results/04_chb_benchmark/reports/ablation_s7.md
python scripts/compare_seeds.py --pair 7 results/04_chb_benchmark/dtdgc_s7 results/04_chb_benchmark/eegnet_s7 --pair 11 results/04_chb_benchmark/dtdgc_s11 results/04_chb_benchmark/eegnet_s11 --pair 23 results/04_chb_benchmark/dtdgc_s23 results/04_chb_benchmark/eegnet_s23 --out results/04_chb_benchmark/reports/eegnet_vs_dtdgc_3seeds.md
```
