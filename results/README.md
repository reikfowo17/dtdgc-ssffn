# Thư mục kết quả

Các thư mục được đánh số theo thứ tự thực hiện. Số dùng trong bài nằm ở **03, 05 và 06**.

| Thư mục | Nội dung | Thước đo | Ngày chạy |
|---|---|---|---|
| `01_reproduction/` | Tái lập Table 1 của paper (2/3/5 lớp) | Accuracy theo cửa sổ | 06–11/12 |
| `02_window_benchmark_old/` | Benchmark cũ (`src.window_benchmark`), 24 ca, 76 cơn. **Không trộn số với 03–06** | AUC, sens, FA/h | 11/12 |
| `03_clean_benchmark_dtdgc/` | Benchmark sạch (`src.clean_benchmark`), DTDGC-SSFFN gốc, seed 7 | Sens @ 1 và 2 FA/h | 15/12 |
| `04_v1_multiscale_pilot/` | Pilot V1 multiscale trên vài ca CHB và Helsinki | Sens @ FA/h | 14–15/12 |
| `05_ablation_chb_s7/` | Ablation trên CHB 24 ca, seed 7: DTDGC logit, mean5, V1, EEGNet | Sens @ FA/h | 15–16/12 |
| `06_seeds_eegnet_vs_dtdgc/` | **Đợt mới nhất.** EEGNet và DTDGC thêm seed 11, 23 | Sens @ FA/h | 16/12 |
| `kaggle_kernels/` | Code đã đóng gói để đẩy lên Kaggle (`run.py`, `kernel-metadata.json`), không phải kết quả | | |

## 01_reproduction

| Thư mục con | Nội dung |
|---|---|
| `a_table1_initial_24cases/` | Lần tái lập đầu tiên, 24 ca, chia chặt theo cơn |
| `b_chb01_leakage_checks/` | chb01: chia sạch và các cách chia có rò rỉ (random, overlap 80/20, 400 s) |
| `c_author_protocol_chb01/` | chb01 theo protocol tác giả xác nhận qua email, lr 0.01 và 1e-4 |
| `d_author_protocol_24cases/` | 24 ca theo protocol tác giả. `lr0.01/`, `lr1e-4/`: JSON từng ca (số trong báo cáo). `kaggle_raw_*`: toàn bộ output Kaggle kèm log và code. `local_lr0.01/`: vài ca chạy thử ở máy |
| `e_split_leakage_chb01-08/` | Thử các cách chia (pool-all-overlap, pool-train-augment, pool-all-augment), chb01–08 |
| `f_hparam_sweep_chb01/` | Quét siêu tham số trên chb01, tổng hợp ở `summary.md` |

## 03 đến 06: so sánh 3 seed

Seed 7 của phép so sánh EEGNet với DTDGC nằm ở `05_ablation_chb_s7/` (`dtdgc_logit`, `eegnet`), còn seed 11 và 23 nằm ở `06_seeds_eegnet_vs_dtdgc/`. Báo cáo tổng hợp 3 seed: `06_seeds_eegnet_vs_dtdgc/report_3seeds.md`.

Mỗi thư mục run có `chbXX.json` (kết quả từng ca), `chbXX_probs.npz` (xác suất theo giây) và `calibration/calibration.json` (độ nhạy ở các ngưỡng FA/h).

Chạy lại các bảng so sánh:

```
python scripts/compare_ablation.py --root results/05_ablation_chb_s7 --ref dtdgc_logit --runs v1_full dtdgc_mean5 eegnet --out results/05_ablation_chb_s7/comparison.md
python scripts/compare_seeds.py --pair 7 results/05_ablation_chb_s7/dtdgc_logit results/05_ablation_chb_s7/eegnet --pair 11 results/06_seeds_eegnet_vs_dtdgc/dtdgc_s11 results/06_seeds_eegnet_vs_dtdgc/eegnet_s11 --pair 23 results/06_seeds_eegnet_vs_dtdgc/dtdgc_s23 results/06_seeds_eegnet_vs_dtdgc/eegnet_s23 --out results/06_seeds_eegnet_vs_dtdgc/report_3seeds.md
```
