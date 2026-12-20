# CHB-MIT: 13 lượt đánh giá trên bệnh nhân mới

19/12/2026 · [Mục lục kết quả](../README.md) · [Phân tích lỗi](phan-tich-loi.md) · [Đối chiếu kiến trúc với Ma et al.](kien-truc.md)

**V1 Full seed 7 phát hiện thêm 12 cơn so với Original ở mục tiêu 1 FA/h, nhưng trễ trung vị tăng 16 giây.** Ở mục tiêu 2 FA/h, V1 phát hiện ít hơn một cơn. Chưa có kết quả đủ 24 ca của V1 + Channel Conv trong bản dữ liệu này.

## Phạm vi và nguồn dữ liệu

Mỗi lượt dùng cùng 2.491.198 giây EEG, gồm 10.129 giây ictal và 689,186 giờ nền. Đã ghép theo `cat`, `file_idx`, `block_idx`, `sec` giữa 13 lượt. Có 24 mã ca, 23 người, 174 cơn. Gộp `chb01` và `chb21` khi chia theo người và tính thống kê theo người.

Trong [protocol CP](../../src/clean_benchmark.py#L163), mỗi ca nguồn chỉ cung cấp đoạn từ đầu EDF chứa cơn đầu tiên đến hết cơn đó. Mỗi lớp lấy tối đa 128 mốc một giây mỗi mã ca, không hoàn lại. Giới hạn này áp dụng cho mốc nhãn, không phải số giây tín hiệu riêng biệt của cửa sổ 5 giây. Test liên tục sau cơn đầu của đích. Chưa kiểm kê được số mốc thực trong từng cache.

| Nguồn | Lượt đầy đủ | Vị trí |
|---|---:|---|
| Seed 7 trong repo | 4 | [04](../04_chb_benchmark/): `dtdgc_s7`, `dtdgc_mean5_s7`, `v1_full_s7`, `eegnet_s7`. JSON/NPZ và `calibration/` ngay trong thư mục từng lượt. |
| Seed 11, 23 trong repo | 4 | [04](../04_chb_benchmark/): `dtdgc_s11`, `dtdgc_s23`, `eegnet_s11`, `eegnet_s23`. JSON/NPZ ngay thư mục lượt. |
| Channel Conv 1 giây | 1 | `D:\NCKH\dtdgc_channel_conv_s7.zip` |
| DeepConvNet | 2 | `D:\NCKH\deepconvnet_s11.zip`, `D:\NCKH\deepconvnet_s23.zip` |
| TCN | 2 | `D:\NCKH\tcn_s11.zip`, `D:\NCKH\tcn_s23.zip` |

Từng ZIP có thư mục trùng tên lượt, 24 cặp JSON/NPZ và `coverage.json`. ZIP không kèm `calibration.json`. Đã tính lại CP từ logits bằng [Case và calibrate](../../src/fa_calibration.py#L183) trên cả 24 ca mỗi ZIP. Các bảng dưới lưu kết quả tổng hợp. Không tính riêng đợt 03, các pilot hoặc bản DeepConvNet seed 7 local mới có 11 ca.

**17 lượt còn lại trong kế hoạch:** [Colab](../colab_runs/dtdgc_colab_queue.ipynb) có Channel Conv và V1 Full seed 11, 23; DeepConvNet và TCN seed 7; EEGNet Mean5 và Causal5 mỗi loại ba seed. [Kaggle](../99_archive_and_pilots/kaggle_kernels/) có V1 + Channel Conv cả ba seed và DTDGC Mean5 seed 11, 23. Đây là cấu hình runner, chưa xác minh tiến độ từ xa.

## Kết quả CP theo từng lượt

AUROC và F1 cửa sổ lấy từ `models.CP.window`. AP là `average_precision_score(cat == 4, CP_logit)`. Cả ba chỉ số lấy trung bình trên 24 mã ca, đơn vị %. Hai cột cuối ghi **số cơn phát hiện trên 174 / FA/h thực đo**. Các mục tiêu 1 và 2 dùng để chọn tham số trên các fold khác.

| Mô hình | Seed | AUROC | AP | F1 cửa sổ | Mục tiêu 1 | Mục tiêu 2 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 7 | 78,91 | 15,52 | 4,08 | 33 / 1,200 | 55 / 2,020 |
| Original | 11 | 80,44 | 17,52 | 7,18 | 37 / 1,171 | 71 / 1,954 |
| Original | 23 | 78,63 | 15,61 | 4,70 | 42 / 1,249 | 49 / 2,216 |
| Mean5 | 7 | 80,35 | 22,94 | 10,54 | 40 / 1,236 | 59 / 3,625 |
| Channel Conv | 7 | 79,72 | 14,64 | 5,88 | 28 / 0,961 | 37 / 2,429 |
| V1 Full | 7 | 81,86 | 19,92 | 11,75 | 45 / 1,152 | 54 / 2,182 |
| EEGNet | 7 | 84,33 | 26,53 | 11,78 | 42 / 1,275 | 56 / 2,111 |
| EEGNet | 11 | 83,82 | 24,46 | 10,63 | 40 / 1,275 | 51 / 2,150 |
| EEGNet | 23 | 84,51 | 26,54 | 13,55 | 46 / 1,332 | 54 / 2,253 |
| DeepConvNet | 11 | 81,27 | 22,39 | 14,11 | 47 / 1,059 | 49 / 2,216 |
| DeepConvNet | 23 | 81,53 | 24,31 | 15,71 | 44 / 1,130 | 52 / 2,034 |
| TCN | 11 | 83,94 | 16,57 | 8,04 | 42 / 1,213 | 54 / 2,349 |
| TCN | 23 | 83,35 | 18,82 | 9,06 | 34 / 1,457 | 51 / 1,933 |

## Ai được phát hiện ở mục tiêu 1 FA/h?

Độ nhạy gộp tính trên 174 cơn. Macro là trung bình độ nhạy của 23 người sau khi gộp các mã ca trùng. Trễ trung vị chỉ tính trên cơn phát hiện. Event-F1 gộp dùng [luật riêng gần SzCORE](../../src/fa_calibration.py#L103), với dung sai trước 30 giây, sau 60 giây và gộp cách nhau dưới 90 giây. Độ nhạy chính dùng ±30 giây và gộp dưới 30 giây.

| Mô hình | Seed | Gộp % | Macro % | Event-F1 % | Trễ (s) | Người không bắt được cơn nào /23 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 7 | 19,0 | 41,6 | 10,35 | 21 | 10 |
| Original | 11 | 21,3 | 44,1 | 10,54 | 28 | 8 |
| Original | 23 | 24,1 | 44,0 | 12,42 | 17 | 9 |
| Mean5 | 7 | 23,0 | 45,3 | 12,52 | 26,5 | 9 |
| Channel Conv | 7 | 16,1 | 36,1 | 9,15 | 31,5 | 11 |
| V1 Full | 7 | 25,9 | 51,9 | 13,28 | 37 | 6 |
| EEGNet | 7 | 24,1 | 49,5 | 11,81 | 26 | 8 |
| EEGNet | 11 | 23,0 | 48,1 | 11,74 | 23 | 8 |
| EEGNet | 23 | 26,4 | 53,0 | 11,89 | 30 | 7 |
| DeepConvNet | 11 | 27,0 | 55,7 | 13,76 | 22 | 6 |
| DeepConvNet | 23 | 25,3 | 51,7 | 12,60 | 14 | 6 |
| TCN | 11 | 24,1 | 46,8 | 11,64 | 30,5 | 8 |
| TCN | 23 | 19,5 | 38,4 | 8,97 | 21 | 9 |

**Độ bất định:** [V1 so với Original seed 7](../04_chb_benchmark/reports/ablation_s7.md) tăng 6,9 điểm phần trăm ở mục tiêu 1, CI 95% từ −0,6 đến +17,5, p = 0,155. [EEGNet so với Original qua ba seed](../04_chb_benchmark/reports/eegnet_vs_dtdgc_3seeds.md) tăng 3,1 điểm, CI từ −2,2 đến +9,9, p = 0,071. So sánh thăm dò DeepConvNet với Original trên hai seed 11 và 23 cho +3,45 điểm, CI từ −4,42 đến +11,89, bootstrap ghép 10.000 lần theo 23 người, seed 42. Không coi các seed là bệnh nhân mới. Mức FA/h thực khác nhau giữa các lượt.

## So sánh trên cùng 165 cơn đủ FT300

Seed 7, 22 mã ca, 21 người. Loại `chb02`, `chb20` khỏi **tất cả** các cột dưới. Mỗi ô là số cơn phát hiện / FA/h thực ở mục tiêu 1. Lọc `per_case` theo danh sách của FT300 rồi cộng số cơn, báo giả và giờ nền. Không chọn lại ngưỡng. PS học riêng từng bệnh nhân; FT tinh chỉnh mô hình CP bằng 60, 180 hoặc 300 mốc có nhãn của bệnh nhân đích.

| Mô hình | CP | PS | FT60 | FT180 | FT300 |
|---|---:|---:|---:|---:|---:|
| Original | 32 / 1,262 | 65 / 0,733 | 52 / 1,686 | 85 / 1,191 | 91 / 1,128 |
| Mean5 | 40 / 1,308 | 74 / 0,742 | 55 / 1,124 | 81 / 0,987 | 77 / 1,015 |
| V1 Full | 44 / 1,219 | 58 / 0,690 | 55 / 1,350 | 72 / 1,365 | 80 / 0,999 |
| EEGNet | 42 / 1,348 | 87 / 0,844 | 63 / 1,287 | 92 / 1,213 | 96 / 1,096 |

**Giới hạn hiệu chỉnh:** khi chấm A, lưới chọn ngưỡng loại kết quả của A. Tuy nhiên mô hình tạo dự đoán cho B có thể đã học từ đoạn đầu của A. Đây là hiệu chỉnh hậu nghiệm giữa các fold. Để xác nhận CP độc lập hoàn toàn, phải tách người nguồn thành train và validation trong từng fold, đóng băng cả mô hình lẫn luật báo động trước khi chấm đích. Xem [kế hoạch hiệu chỉnh](../../docs/fa-calibration-plan.md#L13).
