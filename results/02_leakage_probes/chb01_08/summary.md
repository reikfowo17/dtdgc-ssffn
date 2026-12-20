# Phép thử rò rỉ trên chb01–08

Accuracy (%), seed 7, lr 1e-4. DTDGC từ `results/01_paper_reproduction` (Kaggle GPU); EEGNet và 1-NN từ kernel Kaggle CPU (200 epoch); riêng chb02 chạy lại trên RTX 3050 của máy nhóm vì kernel lỗi tải file `chb02_16+.edf`.
Chia theo email: trung bình 20 lần rút test; các cách chia `pool-*`: 1 lần rút.

## Trung bình 8 ca (± độ lệch chuẩn giữa các ca)

| Cách chia | Bài toán | DTDGC | EEGNet | 1-NN dải tần | 1-NN thô | Số ca đủ |
|---|---|---|---|---|---|---|
| email | 2 lớp | 92.9 ± 3.1 | 95.3 ± 2.9 | 95.1 ± 3.0 | 82.6 ± 3.3 | 8 |
| email | 3 lớp | 64.6 ± 11.5 | 67.6 ± 9.9 | 66.8 ± 11.6 | 51.8 ± 9.0 | 8 |
| email | 5 lớp | 38.1 ± 7.1 | 38.5 ± 6.1 | 40.6 ± 7.0 | 23.3 ± 2.5 | 8 |
| pool-train-augment | 2 lớp | 99.3 ± 0.8 | 99.4 ± 1.1 | 99.5 ± 0.7 | 97.9 ± 2.8 | 8 |
| pool-train-augment | 3 lớp | 86.2 ± 5.5 | 88.1 ± 4.8 | 88.5 ± 6.2 | 71.4 ± 8.1 | 8 |
| pool-train-augment | 5 lớp | 60.0 ± 7.7 | 63.0 ± 8.0 | 67.0 ± 10.0 | 42.5 ± 4.9 | 8 |
| pool-all-augment | 2 lớp | 98.2 ± 1.3 | 99.0 ± 1.2 | 99.2 ± 1.3 | 85.8 ± 4.8 | 8 |
| pool-all-augment | 3 lớp | 79.0 ± 3.5 | 82.4 ± 2.4 | 83.2 ± 4.5 | 55.9 ± 8.0 | 8 |
| pool-all-augment | 5 lớp | 50.8 ± 5.2 | 51.1 ± 7.1 | 58.9 ± 6.8 | 28.1 ± 4.4 | 8 |
| pool-all-overlap | 2 lớp | 98.1 ± 1.2 | 99.1 ± 1.1 | 99.7 ± 0.4 | 85.8 ± 4.0 | 8 |
| pool-all-overlap | 3 lớp | 93.2 ± 4.2 | 93.2 ± 4.6 | 97.1 ± 2.7 | 68.2 ± 7.8 | 8 |
| pool-all-overlap | 5 lớp | 75.6 ± 8.6 | 75.3 ± 7.1 | 88.5 ± 6.4 | 36.5 ± 11.2 | 8 |

## Số ca EEGNet ≥ DTDGC và 1-NN dải tần ≥ DTDGC

| Cách chia | Bài toán | EEGNet ≥ DTDGC | 1-NN dải tần ≥ DTDGC |
|---|---|---|---|
| email | 2 lớp | 6/8 | 7/8 |
| email | 3 lớp | 4/8 | 6/8 |
| email | 5 lớp | 4/8 | 6/8 |
| pool-train-augment | 2 lớp | 7/8 | 8/8 |
| pool-train-augment | 3 lớp | 7/8 | 7/8 |
| pool-train-augment | 5 lớp | 5/8 | 7/8 |
| pool-all-augment | 2 lớp | 7/8 | 6/8 |
| pool-all-augment | 3 lớp | 7/8 | 8/8 |
| pool-all-augment | 5 lớp | 4/8 | 8/8 |
| pool-all-overlap | 2 lớp | 8/8 | 8/8 |
| pool-all-overlap | 3 lớp | 5/8 | 8/8 |
| pool-all-overlap | 5 lớp | 5/8 | 7/8 |

## Từng ca, 5 lớp

| Ca | Cách chia | DTDGC | EEGNet | 1-NN dải tần | 1-NN thô |
|---|---|---|---|---|---|
| chb01 | email | 38.3 | 34.8 | 42.9 | 22.0 |
| chb01 | pool-train-augment | 71.8 | 70.6 | 71.2 | 42.4 |
| chb01 | pool-all-augment | 59.6 | 62.0 | 67.0 | 28.2 |
| chb01 | pool-all-overlap | 88.6 | 82.2 | 89.6 | 32.4 |
| chb02 | email | 50.3 | 51.2 | 56.2 | 27.2 |
| chb02 | pool-train-augment | 61.2 | 73.6 | 76.4 | 44.8 |
| chb02 | pool-all-augment | 50.6 | 58.8 | 63.8 | 34.6 |
| chb02 | pool-all-overlap | 69.4 | 75.6 | 92.4 | 29.8 |
| chb03 | email | 40.8 | 36.5 | 41.1 | 20.6 |
| chb03 | pool-train-augment | 65.0 | 61.8 | 73.4 | 50.0 |
| chb03 | pool-all-augment | 58.0 | 53.4 | 68.8 | 26.8 |
| chb03 | pool-all-overlap | 73.6 | 74.0 | 85.8 | 33.6 |
| chb04 | email | 33.5 | 29.8 | 32.3 | 27.4 |
| chb04 | pool-train-augment | 53.6 | 52.6 | 55.0 | 47.6 |
| chb04 | pool-all-augment | 51.6 | 42.0 | 55.2 | 26.4 |
| chb04 | pool-all-overlap | 86.6 | 82.2 | 73.0 | 63.2 |
| chb05 | email | 42.8 | 43.5 | 42.9 | 24.1 |
| chb05 | pool-train-augment | 61.4 | 62.4 | 68.2 | 37.4 |
| chb05 | pool-all-augment | 45.6 | 40.6 | 48.2 | 20.8 |
| chb05 | pool-all-overlap | 67.6 | 63.4 | 91.4 | 27.0 |
| chb06 | email | 24.4 | 34.3 | 32.7 | 22.6 |
| chb06 | pool-train-augment | 45.0 | 51.2 | 47.0 | 35.8 |
| chb06 | pool-all-augment | 43.6 | 48.4 | 53.2 | 34.8 |
| chb06 | pool-all-overlap | 71.6 | 71.6 | 89.2 | 40.6 |
| chb07 | email | 34.3 | 39.2 | 37.9 | 21.9 |
| chb07 | pool-train-augment | 56.6 | 60.2 | 67.6 | 45.2 |
| chb07 | pool-all-augment | 49.6 | 49.0 | 60.6 | 28.4 |
| chb07 | pool-all-overlap | 82.8 | 85.2 | 95.6 | 38.8 |
| chb08 | email | 40.5 | 38.3 | 39.0 | 20.5 |
| chb08 | pool-train-augment | 65.0 | 72.0 | 77.0 | 37.2 |
| chb08 | pool-all-augment | 48.0 | 54.6 | 54.0 | 24.8 |
| chb08 | pool-all-overlap | 64.6 | 68.2 | 90.8 | 26.2 |

## Phép thử loại cửa sổ gần (1-NN dải tần, 5 lớp, đối chứng bỏ ngẫu nhiên cùng lớp)

### pool-all-overlap

| Ca | Không cấm | Δ=1 s | đối chứng | Δ=5 s | đối chứng | Δ=60 s | đối chứng |
|---|---|---|---|---|---|---|---|
| chb01 | 89.6 | 77.8 | 89.6 | 77.2 | 89.1 | 68.2 | 81.1 |
| chb02 | 92.4 | 76.4 | 92.2 | 69.8 | 91.8 | 49.0 | 83.2 |
| chb03 | 85.8 | 75.0 | 85.8 | 70.8 | 84.6 | 51.6 | 77.0 |
| chb04 | 73.0 | 60.2 | 72.9 | 56.8 | 71.9 | 38.0 | 62.6 |
| chb05 | 91.4 | 67.0 | 91.2 | 61.8 | 90.6 | 41.4 | 78.7 |
| chb06 | 89.2 | 70.4 | 89.0 | 65.8 | 88.2 | 48.4 | 77.7 |
| chb07 | 95.6 | 90.0 | 95.5 | 86.8 | 95.4 | 73.4 | 91.5 |
| chb08 | 90.8 | 73.6 | 90.5 | 67.0 | 89.9 | 43.4 | 80.0 |
| **Trung bình** | **88.5** | **73.8** | **88.3** | **69.5** | **87.7** | **51.7** | **79.0** |

### pool-all-augment

| Ca | Không cấm | Δ=1 s | đối chứng | Δ=5 s | đối chứng | Δ=60 s | đối chứng |
|---|---|---|---|---|---|---|---|
| chb01 | 67.0 | 66.2 | 67.0 | 65.4 | 67.0 | 62.6 | 66.7 |
| chb02 | 63.8 | 62.8 | 63.8 | 61.0 | 63.7 | 55.4 | 63.4 |
| chb03 | 68.8 | 68.0 | 68.8 | 66.2 | 68.8 | 62.4 | 68.0 |
| chb04 | 55.2 | 53.6 | 55.2 | 52.0 | 55.2 | 48.4 | 54.8 |
| chb05 | 48.2 | 47.4 | 48.2 | 47.0 | 48.2 | 43.4 | 47.9 |
| chb06 | 53.2 | 52.0 | 53.2 | 51.2 | 53.2 | 49.8 | 53.0 |
| chb07 | 60.6 | 59.8 | 60.6 | 59.4 | 60.6 | 54.6 | 60.0 |
| chb08 | 54.0 | 53.4 | 54.0 | 53.4 | 54.0 | 49.8 | 53.4 |
| **Trung bình** | **58.9** | **57.9** | **58.8** | **57.0** | **58.8** | **53.3** | **58.4** |


