# Trạng thái reproduce — kết luận tạm (2026-12-06)

## Cấu hình chốt: v4b
Giữ đúng mọi điều bài báo nêu rõ (CHB-MIT, 18 kênh bipolar, 0.5–50 Hz, cửa sổ 1 s, 5 nhóm 60/40/20 phút,
train trên cơn đầu, 400 cửa sổ/nhóm, Adam, 200 epoch, ~1.4M tham số). Chỉ đổi lr 0.01 → 1e-4
(lr 0.01 làm loss nổ). Chia theo cơn (chronological), báo cáo trên test cân bằng.

## Kết quả
- chb01 (3 seed): 2 lớp ~95.5, 3 lớp ~80.7, 5 lớp ~46.9 (bài báo 99.65 / 99.02 / 97.73).
- Table 1, 9 bệnh nhân: 92.86 / 61.94 / 37.53 (bài báo ~99.6 / ~99.1 / ~98.5).
- Kể cả cố ý rò rỉ dữ liệu (v5, A) chb01 vẫn chỉ 97.35 / 87.24 / 55.84.

## Đã thử
lr (0.01, 1e-3, 1e-4), grad-clip, batch 32/64, 3 kiểu chuẩn hoá, 3 seed, chia ngẫu nhiên, chia có chồng lấn.

## Chưa thử
Lịch lr/warmup/weight decay/early stopping; class weighting/augment ictal; biến thể tiền xử lý (notch, độ dài
cửa sổ); định nghĩa postictal/guard khác; biến thể kiến trúc (CWT, kernel ModernTCN); baseline đơn giản
(EEGNet/TCN, Fig. 7) để biết khoảng cách do mô hình hay do protocol; Table 1 còn 17 bệnh nhân.

## Cập nhật 2026-12-09: v6 theo thư tác giả
- Áp cả 4 điểm trong thư: gộp cơn < 1 h (train 03 + 04), nhiễu Gauss, CWT 150 scale, test 500 s từ 15/21/26.
- chb01, 2 lớp, test kiểu tác giả: v4b 95.64 → v6 95.94 Acc (bài báo 99.65); vẫn trong dao động seed của v4b.
- Cơn chb01_15 chỉ nhận ra 32–50 %; khoảng cách còn lại 3.7 Acc / 5.6 F1 / 7.7 Sen. Chi tiết: `results/12-v6-chb01-t4x2/summary.md`.
