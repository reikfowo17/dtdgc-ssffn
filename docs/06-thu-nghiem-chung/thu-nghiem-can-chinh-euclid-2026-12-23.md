# Thử nghiệm: căn chỉnh Euclid theo người

23/12/2026 · Phần quy tắc được viết trước khi có kết quả trên bản ghi liên tục.

## Ý tưởng

Mỗi người có biên độ và tương quan giữa các kênh khác nhau. Căn chỉnh Euclid nhân tín hiệu với ma trận làm trắng `R^(-1/2)`, trong đó R là hiệp phương sai trung bình của đoạn nền của chính người đó. Cách này không đổi kiến trúc và áp được cho mọi mô hình. Nguồn: [Junqueira và cộng sự 2024](https://arxiv.org/html/2401.10746v4), ở bài toán tưởng tượng vận động.

## Phép thử 1: cửa sổ rời (đã xong)

EEGNet và DeepConvNet, seed 7 và 11, 23 người. Ngưỡng chung cho mọi người. "Chuẩn hóa đầu ra" là trừ trung bình và chia độ lệch chuẩn điểm nền của từng người, tính trên một nửa số cửa sổ nền; phần chấm dùng nửa còn lại.

| T@1% | EEGNet s7 | EEGNet s11 | DeepConvNet s7 | DeepConvNet s11 |
|---|---:|---:|---:|---:|
| Gốc | 34,2 | 36,6 | 30,9 | 28,7 |
| + chuẩn hóa đầu ra | 54,0 | 55,9 | 47,2 | 43,2 |
| Chia biên độ từng kênh ở đầu vào | 55,9 | 57,1 | 56,5 | 48,0 |
| Căn chỉnh Euclid | 59,8 | 62,3 | 62,3 | 57,4 |
| **Căn chỉnh Euclid + chuẩn hóa đầu ra** | **67,4** | **68,7** | **65,9** | **65,3** |

Phần lớn lợi ích của việc chia biên độ trùng với chuẩn hóa đầu ra. Căn chỉnh Euclid thêm được 13–22 điểm sau khi đã chuẩn hóa đầu ra.

**Lạc quan ở hai chỗ:** R tính từ cửa sổ nền đã biết nhãn, và gồm cả cửa sổ nền được đem chấm.

## Phép thử 2: bản ghi liên tục

- Người test: R chỉ tính từ 300 giây đầu của phần test, không dùng nhãn, giữ nguyên cho cả bản ghi.
- Người train: R tính từ cửa sổ nền của họ.
- 6 ca đại diện (chb01–06), 22 giờ, EEGNet và DeepConvNet, seed 7 và 11, CP.
- Đo AUROC và T (0,1% nền) theo từng ca, trước và sau W-EWMA.

**Quy tắc.** Chỉ đề xuất chạy benchmark đủ 24 ca khi, ở **cả hai** mô hình, trung bình 2 seed sau W-EWMA:
1. T tăng, và tăng ở ít nhất 4/6 ca;
2. AUROC không giảm quá 1 điểm.

Không đạt thì dừng, ghi là kết quả âm.

### Kết quả: không đạt, dừng

Trung bình seed 7 và 11, sau W-EWMA (gốc → căn chỉnh). Không ca nào có cơn trong 300 giây đầu.

| Ca | EEGNet, T | EEGNet, AUROC | DeepConvNet, T | DeepConvNet, AUROC |
|---|---:|---:|---:|---:|
| chb01 | 36,0 → 29,7 | 98,0 → 98,5 | 33,9 → 58,4 | 95,3 → 98,3 |
| chb02 | 0,0 → 0,0 | 94,6 → 96,8 | 1,2 → 0,0 | 89,6 → 97,9 |
| chb03 | 32,3 → 0,8 | 98,9 → 98,8 | 39,2 → 3,0 | 97,9 → 90,4 |
| chb04 | 5,9 → 0,0 | 97,8 → 98,0 | 9,9 → 25,6 | 98,0 → 99,2 |
| chb05 | 68,2 → 85,0 | 94,6 → 98,4 | 38,6 → 74,6 | 90,1 → 97,7 |
| chb06 | 0,0 → 0,0 | 52,0 → 40,8 | 0,0 → 0,0 | 79,2 → 38,3 |
| **Trung bình** | **23,7 → 19,2** | **89,3 → 88,5** | **20,5 → 26,9** | **91,7 → 87,0** |

- EEGNet: T giảm, chỉ 1/6 ca tăng.
- DeepConvNet: T trung bình tăng nhưng chỉ 3/6 ca tăng, và AUROC giảm 4,7 điểm.

Lợi ích ở phép thử 1 không chuyển sang bản ghi liên tục khi R chỉ tính từ 5 phút đầu. Chưa tách được nguyên nhân: 5 phút có thể không đại diện cho cả bản ghi, hoặc phần lợi ban đầu đến từ việc dùng nền đã biết nhãn. AUROC tăng ở 4/6 ca trong cả hai mô hình, nhưng đổi quy tắc sang AUROC sau khi thấy số là chọn lọc kết quả.

