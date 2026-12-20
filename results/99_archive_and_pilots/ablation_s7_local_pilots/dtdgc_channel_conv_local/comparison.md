# channel_conv (bỏ lớp `project`), 4 ca CHB, seed 7, chạy trên RTX 3050

Cấu hình giống `dtdgc_logit` (lr 1e-3, PS 100 / CP 15 / FT 30 epoch, cohort 24 ca), chỉ đổi `--readout channel_conv` (1.414.821 → 269.453 tham số).
Bốn ca được chọn vì DTDGC gốc thua EEGNet nhiều ở PS; không đại diện cho 24 ca.

## AUC theo cửa sổ (%)

| Ca | Model | DTDGC gốc | channel_conv | EEGNet |
|---|---|---|---|---|
| chb01 | PS | 88.3 | 87.1 | 97.4 |
| chb01 | CP | 96.2 | 91.0 | 98.4 |
| chb01 | FT60 | 98.0 | 98.3 | 97.2 |
| chb01 | FT180 | 99.0 | 98.7 | 99.1 |
| chb01 | FT300 | 99.3 | 99.0 | 98.9 |
| chb11 | PS | 86.5 | 98.8 | 97.9 |
| chb11 | CP | 96.1 | 95.7 | 98.9 |
| chb11 | FT60 | 96.7 | 97.3 | 96.1 |
| chb11 | FT180 | 98.2 | 97.9 | 98.2 |
| chb11 | FT300 | 97.9 | 98.0 | 95.8 |
| chb12 | PS | 71.9 | 87.3 | 86.9 |
| chb12 | CP | 49.8 | 57.5 | 61.5 |
| chb12 | FT60 | 57.2 | 75.7 | 67.5 |
| chb12 | FT180 | 61.7 | 79.3 | 68.7 |
| chb12 | FT300 | 69.2 | 83.0 | 69.5 |
| chb21 | PS | 75.0 | 89.7 | 87.4 |
| chb21 | CP | 67.6 | 71.5 | 79.1 |
| chb21 | FT60 | 80.6 | 84.2 | 83.8 |
| chb21 | FT180 | 80.3 | 87.2 | 86.2 |
| chb21 | FT300 | 80.7 | 87.2 | 87.8 |
| **TB** | PS | **80.4** | **90.7** | **92.4** |
| **TB** | CP | **77.4** | **78.9** | **84.5** |
| **TB** | FT60 | **83.1** | **88.9** | **86.2** |
| **TB** | FT180 | **84.8** | **90.8** | **88.0** |
| **TB** | FT300 | **86.7** | **91.8** | **88.0** |
DTDGC gốc PS robustness AUC: clean=80.5 gaussian:0=70.1 dropout:8=75.9 motion:20=71.6
channel_conv PS robustness AUC: clean=90.7 gaussian:0=86.9 dropout:8=81.9 motion:20=77.4
EEGNet PS robustness AUC: clean=92.8 gaussian:0=87.7 dropout:8=86.7 motion:20=84.5

## Đối chứng phần cứng (chb11, DTDGC gốc chạy lại trên máy này)

| Model | project, máy nhóm | project, Kaggle | channel_conv, máy nhóm |
|---|---|---|---|
| PS | 86.7 | 86.5 | 98.8 |
| CP | 95.7 | 96.1 | 95.7 |
| FT300 | 97.9 | 97.9 | 98.0 |

## Độ nhạy đã hiệu chỉnh

Xem `comparison_4cases/dtdgc_ref.md` và `eegnet_ref.md`. Hiệu chỉnh bỏ-một-bệnh-nhân chỉ có 3 bệnh nhân (chb01 và chb21 là một người), nên ngưỡng không ổn định: DTDGC gốc PS ở mốc 1 FA/h thực tế ra 7,9 FA/h. Wilcoxon với n = 3 không thể đạt p < 0,25.
