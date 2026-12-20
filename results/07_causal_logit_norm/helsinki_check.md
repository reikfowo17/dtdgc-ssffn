# Kiểm chứng chéo trên Helsinki (79/79 hồ sơ sơ sinh, DTDGC baseline seed 7)

> **Lưu ý kỹ thuật:** `results/03_baseline_full/helsinki79_s7/*_probs.npz` chỉ lưu xác suất float32 `CP` (không có `CP_logit` thô). Các phương pháp chuẩn hóa dùng log-odds bị kẹp `log(p / (1 - p))` với `p = clip(CP, 1e-6, 1 - 1e-6)`, trong khi `raw` giữ nguyên `1 - CP` (khớp chính xác `calibration/calibration.md`: 1 FA/h `22.2% / 1.02`, 2 FA/h `24.2% / 1.91`).

## Kết quả tại 1 FA/h và 2 FA/h (446 cơn / 89,1 giờ nền; 46 hồ sơ có cơn)

| Mục tiêu | Phương pháp | Sen gộp (%) | Macro (%) | FA/h thực | Median FA/h | Event-F1 (%) | Zero /46 | Case AUC (%) | Pooled AP (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1FA/h | `raw` | 22.2 | 28.7 | 1.02 | 0.00 | 33.6 | 26 | 60.94 | 18.56 |
| 1FA/h | `causal_z` | 24.9 | 32.2 | 0.96 | 0.00 | 36.7 | 17 | 59.33 | 15.98 |
| 1FA/h | `causal_robust` | 33.9 | 41.6 | 1.01 | 0.00 | 45.9 | 14 | 59.52 | 18.43 |
| 1FA/h | `causal_ewma` | 28.9 | 35.5 | 0.95 | 0.00 | 41.4 | 15 | 59.08 | 15.97 |
| 1FA/h | `causal_ewma_perblock` | 28.9 | 35.5 | 0.95 | 0.00 | 41.4 | 15 | 59.08 | 15.97 |
| 2FA/h | `raw` | 24.2 | 32.1 | 1.91 | 0.00 | 32.2 | 25 | 60.94 | 18.56 |
| 2FA/h | `causal_z` | 32.7 | 42.2 | 1.43 | 0.49 | 43.5 | 12 | 59.33 | 15.98 |
| 2FA/h | `causal_robust` | 39.0 | 45.1 | 1.91 | 0.78 | 48.2 | 11 | 59.52 | 18.43 |
| 2FA/h | `causal_ewma` | 33.0 | 40.2 | 1.39 | 0.00 | 44.7 | 13 | 59.08 | 15.97 |
| 2FA/h | `causal_ewma_perblock` | 33.0 | 40.2 | 1.39 | 0.00 | 44.7 | 13 | 59.08 | 15.97 |
