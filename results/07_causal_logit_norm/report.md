# Chuẩn hóa CP Logit trực tuyến nhân quả (Strictly Causal Online Score Normalization)

Đánh giá **không dùng nhãn, không nhìn tương lai (zero look-ahead)** trên đủ **15 lượt** (5 kiến trúc × 3 seed 7, 11, 23) × **5 phương pháp** = **75 lượt hiệu chỉnh** (24 mã ca, 23 người độc lập, 174 cơn test, 689,19 giờ nền).

**Phương pháp nhân quả có độ nhạy trung bình cao nhất tại 1 FA/h:** `causal_ewma_perblock` (TB 5 mô hình: **47.9%** so với `raw` **23.3%**).

## 1. Trung bình 3 seed trên tất cả 5 kiến trúc (mục tiêu 1 FA/h)

| Kiến trúc | Phương pháp | Sen gộp (%) | Macro (%) | FA/h thực | Median FA/h | Event-F1 (%) | Short /60 | Zero /23 | Case AUC (%) | Pooled AP (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original DTDGC | `raw` | 21.5 | 43.2 | 1.21 | 0.09 | 11.1 | 2.7 | 9.0 | 79.40 | 3.04 |
| Original DTDGC | `causal_z` | 46.0 | 66.9 | 0.92 | 0.48 | 22.3 | 15.3 | 3.0 | 79.34 | 7.62 |
| Original DTDGC | `causal_robust` | 43.9 | 66.7 | 1.03 | 0.55 | 20.8 | 14.0 | 3.7 | 79.74 | 4.91 |
| Original DTDGC | `causal_ewma` | 46.6 | 67.9 | 0.91 | 0.49 | 22.1 | 15.0 | 2.7 | 78.67 | 5.73 |
| Original DTDGC | `causal_ewma_perblock` | 48.1 | 68.9 | 0.94 | 0.60 | 22.2 | 14.7 | 3.0 | 78.62 | 5.70 |
| V1 + Channel Conv | `raw` | 23.8 | 43.6 | 1.09 | 0.02 | 12.8 | 3.0 | 8.7 | 83.79 | 3.73 |
| V1 + Channel Conv | `causal_z` | 43.1 | 63.1 | 0.91 | 0.80 | 20.7 | 15.3 | 4.3 | 84.42 | 7.88 |
| V1 + Channel Conv | `causal_robust` | 34.1 | 54.6 | 0.98 | 0.62 | 16.9 | 12.0 | 5.3 | 83.98 | 4.44 |
| V1 + Channel Conv | `causal_ewma` | 41.0 | 61.5 | 0.93 | 0.73 | 19.4 | 15.7 | 4.7 | 83.84 | 5.09 |
| V1 + Channel Conv | `causal_ewma_perblock` | 41.8 | 61.6 | 0.87 | 0.77 | 20.7 | 14.0 | 4.0 | 83.88 | 5.54 |
| EEGNet | `raw` | 24.5 | 50.2 | 1.29 | 0.04 | 11.8 | 0.7 | 7.7 | 84.22 | 3.66 |
| EEGNet | `causal_z` | 45.6 | 70.3 | 1.05 | 0.62 | 19.8 | 9.7 | 3.3 | 85.15 | 14.42 |
| EEGNet | `causal_robust` | 38.1 | 66.8 | 1.09 | 0.31 | 18.0 | 6.0 | 4.0 | 85.64 | 7.62 |
| EEGNet | `causal_ewma` | 49.4 | 73.9 | 1.06 | 0.49 | 21.3 | 12.7 | 2.3 | 84.91 | 10.11 |
| EEGNet | `causal_ewma_perblock` | 46.7 | 72.5 | 1.01 | 0.44 | 20.5 | 10.7 | 2.7 | 85.06 | 9.42 |
| DeepConvNet | `raw` | 25.3 | 51.8 | 1.13 | 0.07 | 12.5 | 2.7 | 6.3 | 81.48 | 6.28 |
| DeepConvNet | `causal_z` | 50.8 | 73.8 | 1.04 | 0.51 | 22.7 | 10.7 | 2.3 | 82.70 | 10.89 |
| DeepConvNet | `causal_robust` | 42.0 | 66.6 | 1.06 | 0.49 | 19.7 | 5.0 | 2.7 | 82.88 | 7.57 |
| DeepConvNet | `causal_ewma` | 51.1 | 73.4 | 0.99 | 0.59 | 23.2 | 10.3 | 2.7 | 82.03 | 8.13 |
| DeepConvNet | `causal_ewma_perblock` | 52.7 | 74.0 | 0.99 | 0.70 | 23.4 | 12.0 | 2.3 | 82.17 | 8.05 |
| TCN | `raw` | 21.5 | 42.0 | 1.38 | 0.06 | 10.2 | 1.0 | 9.0 | 83.70 | 3.56 |
| TCN | `causal_z` | 49.6 | 73.6 | 0.98 | 0.61 | 22.4 | 9.0 | 3.3 | 84.33 | 10.96 |
| TCN | `causal_robust` | 46.7 | 72.2 | 1.03 | 0.61 | 21.5 | 7.7 | 3.7 | 84.79 | 6.96 |
| TCN | `causal_ewma` | 47.3 | 73.1 | 0.98 | 0.63 | 21.1 | 8.3 | 3.3 | 83.88 | 7.90 |
| TCN | `causal_ewma_perblock` | 50.0 | 74.2 | 0.99 | 0.65 | 21.9 | 10.0 | 2.7 | 84.13 | 7.89 |

## 2. Trung bình 3 seed tại mục tiêu 2 FA/h

| Kiến trúc | Phương pháp | Sen gộp (%) | Macro (%) | FA/h thực | Median FA/h | Event-F1 (%) | Short /60 | Zero /23 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Original DTDGC | `raw` | 33.5 | 58.8 | 2.06 | 0.47 | 11.0 | 9.3 | 6.3 |
| Original DTDGC | `causal_z` | 58.0 | 76.4 | 1.84 | 1.59 | 17.1 | 19.7 | 1.3 |
| Original DTDGC | `causal_robust` | 55.0 | 74.9 | 1.83 | 1.30 | 17.3 | 17.0 | 2.0 |
| Original DTDGC | `causal_ewma` | 61.1 | 78.5 | 1.81 | 1.43 | 17.7 | 21.7 | 1.0 |
| Original DTDGC | `causal_ewma_perblock` | 60.7 | 78.6 | 1.81 | 1.56 | 17.5 | 21.7 | 1.0 |
| V1 + Channel Conv | `raw` | 25.1 | 49.0 | 2.05 | 0.18 | 8.7 | 1.7 | 8.0 |
| V1 + Channel Conv | `causal_z` | 52.1 | 69.2 | 2.02 | 1.83 | 14.3 | 20.3 | 2.0 |
| V1 + Channel Conv | `causal_robust` | 44.6 | 62.7 | 1.95 | 1.54 | 13.5 | 18.3 | 4.0 |
| V1 + Channel Conv | `causal_ewma` | 50.4 | 67.3 | 1.90 | 1.64 | 13.9 | 19.0 | 3.0 |
| V1 + Channel Conv | `causal_ewma_perblock` | 51.9 | 68.2 | 1.83 | 1.66 | 15.0 | 21.0 | 2.3 |
| EEGNet | `raw` | 30.8 | 59.5 | 2.17 | 0.29 | 9.7 | 3.7 | 5.7 |
| EEGNet | `causal_z` | 58.2 | 79.2 | 1.90 | 1.26 | 16.5 | 20.0 | 1.3 |
| EEGNet | `causal_robust` | 49.8 | 74.2 | 2.08 | 1.19 | 14.4 | 13.7 | 2.0 |
| EEGNet | `causal_ewma` | 59.0 | 78.9 | 1.98 | 1.16 | 16.3 | 20.0 | 1.3 |
| EEGNet | `causal_ewma_perblock` | 55.9 | 77.7 | 1.90 | 1.15 | 15.9 | 19.0 | 1.7 |
| DeepConvNet | `raw` | 29.1 | 56.9 | 2.16 | 0.26 | 9.3 | 3.0 | 5.0 |
| DeepConvNet | `causal_z` | 62.3 | 79.6 | 1.89 | 1.35 | 18.2 | 20.3 | 1.3 |
| DeepConvNet | `causal_robust` | 53.6 | 74.8 | 1.92 | 1.17 | 16.6 | 12.7 | 2.0 |
| DeepConvNet | `causal_ewma` | 61.3 | 78.9 | 1.86 | 1.47 | 17.7 | 19.0 | 1.3 |
| DeepConvNet | `causal_ewma_perblock` | 62.6 | 79.4 | 1.94 | 1.49 | 17.6 | 20.0 | 1.3 |
| TCN | `raw` | 29.3 | 55.0 | 2.14 | 0.39 | 9.1 | 4.0 | 6.3 |
| TCN | `causal_z` | 51.9 | 76.4 | 1.84 | 1.17 | 15.1 | 13.3 | 2.3 |
| TCN | `causal_robust` | 51.1 | 76.0 | 1.98 | 1.35 | 14.7 | 13.0 | 2.7 |
| TCN | `causal_ewma` | 53.4 | 77.0 | 1.84 | 1.24 | 15.4 | 14.7 | 1.7 |
| TCN | `causal_ewma_perblock` | 53.1 | 76.4 | 1.83 | 1.26 | 15.2 | 14.0 | 2.3 |

## 3. Kiểm định ghép cặp theo 23 người (`causal_ewma_perblock` trừ `raw`)

Trung bình 3 seed trong từng người, gộp `chb01`+`chb21`. CI 95% bootstrap 10.000 lần; `p` là Wilcoxon signed-rank hai phía chính xác (chưa hiệu chỉnh đa kiểm định).

| Kiến trúc | Mục tiêu | Δ Sen (CI 95%, đpt) | W/L | p | Δ Event-F1 (CI 95%, đpt) | p | Δ FA/h thực |
|---|---|---:|---:|---:|---:|---:|---:|
| Original DTDGC | 1FA/h | +25.65 [+15.08, +37.37] | 16/0 | 0.0000 | +4.31 [-5.64, +14.46] | 0.4319 | -0.09 |
| Original DTDGC | 2FA/h | +19.76 [+10.05, +31.34] | 13/0 | 0.0002 | -3.00 [-12.00, +6.26] | 0.5446 | +0.26 |
| V1 + Channel Conv | 1FA/h | +17.92 [+1.16, +32.94] | 17/4 | 0.0154 | -4.18 [-13.12, +4.40] | 0.5009 | +0.06 |
| V1 + Channel Conv | 2FA/h | +19.25 [+3.16, +33.84] | 16/2 | 0.0152 | -6.46 [-16.31, +3.16] | 0.2861 | +0.29 |
| EEGNet | 1FA/h | +22.33 [+11.04, +35.06] | 12/0 | 0.0005 | +0.26 [-13.46, +13.90] | 0.8917 | +0.04 |
| EEGNet | 2FA/h | +18.20 [+9.19, +28.42] | 11/0 | 0.0010 | -3.65 [-14.30, +7.41] | 0.5009 | +0.22 |
| DeepConvNet | 1FA/h | +22.17 [+11.64, +34.57] | 12/0 | 0.0005 | +1.42 [-12.16, +15.88] | 0.6827 | +0.20 |
| DeepConvNet | 2FA/h | +22.57 [+11.38, +35.81] | 12/0 | 0.0005 | -2.25 [-14.16, +9.96] | 0.7024 | +0.36 |
| TCN | 1FA/h | +32.28 [+18.65, +47.00] | 16/0 | 0.0000 | +5.81 [-4.65, +17.05] | 0.4524 | -0.28 |
| TCN | 2FA/h | +21.49 [+10.24, +34.50] | 14/1 | 0.0001 | +0.50 [-8.78, +10.56] | 0.6221 | -0.20 |

## 4. Chẩn đoán nhóm 6 ca khó (zero-hit) và 3 ca báo giả nặng — `causal_ewma_perblock` vs `raw` (1 FA/h, TB 3 seed)

| Nhóm | Ca | Cơn | DTDGC raw (hits / FA/h) | DTDGC norm | V1+CC raw (hits / FA/h) | V1+CC norm |
|---|---|---:|---:|---:|---:|---:|
| Hard | `chb06` | 9 | 0.0 / 0.12 | 0.0 / 0.29 | 0.0 / 0.09 | 0.3 / 0.34 |
| Hard | `chb12` | 39 | 0.0 / 0.20 | 1.3 / 0.42 | 0.0 / 0.13 | 4.3 / 0.45 |
| Hard | `chb14` | 7 | 0.0 / 0.03 | 0.0 / 0.17 | 0.3 / 0.11 | 0.0 / 0.13 |
| Hard | `chb15` | 19 | 0.0 / 0.10 | 11.7 / 0.99 | 0.0 / 0.05 | 3.7 / 0.91 |
| Hard | `chb16` | 9 | 0.0 / 0.00 | 0.7 / 1.46 | 0.0 / 0.18 | 0.0 / 2.11 |
| Hard | `chb20` | 7 | 0.0 / 0.05 | 3.7 / 0.27 | 0.3 / 0.58 | 4.0 / 0.40 |
| FA-heavy | `chb04` | 3 | 2.3 / 1.61 | 3.0 / 1.98 | 2.3 / 1.46 | 3.0 / 1.32 |
| FA-heavy | `chb05` | 4 | 4.0 / 15.58 | 4.0 / 0.75 | 4.0 / 12.46 | 0.3 / 0.02 |
| FA-heavy | `chb09` | 3 | 3.0 / 0.11 | 3.0 / 0.64 | 3.0 / 0.28 | 0.7 / 0.35 |

## 5. Lưu ý diễn giải
- Mọi phép chuẩn hóa đều chỉ dùng `t' < t` không nhãn (đã kiểm chứng bit-for-bit trong `tests/test_causal_norm.py`).
- Hiệu chỉnh ngưỡng `(k, m, θ)` vẫn là post-hoc cross-fold theo đúng thiết kế của `src/fa_calibration.py` để đối sánh 1-1 công bằng với cột `raw`.
- Chi tiết từng seed và từng ca lưu ở `per_seed.csv`, `summary.csv`, `tests.csv`, `hard_cases_diagnostic.csv`.
