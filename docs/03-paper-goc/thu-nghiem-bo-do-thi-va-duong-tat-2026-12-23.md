# Thử nghiệm: bỏ đồ thị và thêm đường tắt 1 giây

23/12/2026 · Viết trước khi có kết quả. Seed 7, 6 ca CHB-MIT: chb01, 03, 05, 08, 10, 24. Chạy trên Kaggle T4.

## Hai bản

| Bản | Thay đổi | So với |
|---|---|---|
| DTDGC bỏ đồ thị (`--graph none`) | Ma trận truyền tin giữa các kênh thành ma trận đơn vị. Số tham số (1.414.821) và trọng số ban đầu không đổi | DTDGC seed 7 |
| Lite có đường tắt (`--context residual`) | Điểm = điểm của khối 5 giây + điểm tính thẳng từ giây hiện tại; dropout 0,5 trước hai lớp phân loại. Thêm 14.338 tham số | DTDGC-Lite seed 7 |

Bản bỏ đồ thị chỉ bỏ việc truyền tin giữa các kênh trong nhánh phổ. Nhánh không gian vẫn trộn kênh, nên phép thử không trả lời "có cần thông tin giữa các kênh không".

Bản đường tắt đổi hai thứ cùng lúc (đường tắt và dropout). Nếu tốt lên, cần tách riêng trước khi nói phần nào có ích.

## Số mốc

T là % giây có cơn vượt ngưỡng chỉ cho 0,1% nền của chính ca đó vượt qua. Trung bình 6 ca.

| Mô hình | PS AUROC | PS T gốc | PS T W-EWMA | CP AUROC | CP T gốc | CP T W-EWMA |
|---|---:|---:|---:|---:|---:|---:|
| DTDGC | 92,4 | 25,2 | 25,8 | 89,0 | 12,3 | 16,8 |
| DTDGC-Lite | 95,3 | 36,9 | 28,9 | 92,1 | 27,6 | 13,3 |
| DeepConvNet | 94,1 | 29,9 | 38,6 | 82,1 | 22,0 | 19,9 |

## Quy tắc

**Lite có đường tắt** chỉ được chạy đủ 24 ca khi đạt cả bốn điều kiện:

1. PS, T sau W-EWMA: trung bình trên 28,9 và tăng ở ít nhất 4/6 ca.
2. PS, T gốc: trung bình không dưới 33,9 (cho phép giảm tối đa 3 điểm).
3. CP, T sau W-EWMA: trung bình không dưới 13,3.
4. AUROC: PS không dưới 94,3 và CP không dưới 91,1 (cho phép giảm tối đa 1 điểm).

Không đạt thì dừng, ghi là kết quả âm.

**DTDGC bỏ đồ thị** là phép thử để hiểu mô hình, không có điều kiện thắng thua. Báo cáo AUROC và T dù kết quả theo hướng nào. Sáu ca và một seed không đủ để kết luận đồ thị vô ích; muốn viết vào bài phải chạy đủ 24 ca.

Sáu ca này đã được dùng để thử nhiều bản, nên kết quả tốt ở đây chỉ là lý do để chạy tiếp, không phải bằng chứng.

## Kết quả: bỏ đồ thị

Xong lúc 01:38 ngày 23/12. Trung bình 6 ca, seed 7.

| | PS AUROC | PS T gốc | PS T W-EWMA | CP AUROC | CP T gốc | CP T W-EWMA |
|---|---:|---:|---:|---:|---:|---:|
| DTDGC | 92,4 | 25,2 | 25,8 | 89,0 | 12,3 | 16,8 |
| DTDGC bỏ đồ thị | 92,6 | 25,5 | 26,2 | 89,1 | 12,4 | 16,5 |

Hai bản gần như trùng nhau. Phân tích và phạm vi kết luận ở [tài liệu mổ xẻ từng khối](../04-lite/mo-xe-tung-khoi-2026-12-23.md).

## Kết quả: Lite có đường tắt

Xong lúc 02:48 ngày 23/12. **Không đạt, dừng ở đây.** Ba trong bốn điều kiện không đạt.

| Điều kiện | Cần | Đạt được | |
|---|---:|---:|---|
| 1. PS, T W-EWMA trung bình | > 28,9 | 21,3 | Không đạt |
| 1. Số ca tăng | ≥ 4/6 | 2/6 | Không đạt |
| 2. PS, T gốc | ≥ 33,9 | 20,9 | Không đạt |
| 3. CP, T W-EWMA | ≥ 13,3 | 30,7 | Đạt |
| 4. AUROC PS | ≥ 94,3 | 94,7 | Đạt |
| 4. AUROC CP | ≥ 91,1 | 89,6 | Không đạt |

Theo ca, T sau W-EWMA (Lite → có đường tắt):

| | chb01 | chb03 | chb05 | chb08 | chb10 | chb24 |
|---|---:|---:|---:|---:|---:|---:|
| PS | 28,6 → 10,0 | 21,4 → 2,3 | 68,2 → 41,5 | 0,0 → 16,3 | 45,4 → 29,9 | 9,7 → 27,6 |
| CP | 0,0 → 22,1 | 41,7 → 34,6 | 0,0 → 44,2 | 0,0 → 13,6 | 14,1 → 42,0 | 24,3 → 27,6 |

Ở CP, T sau W-EWMA tăng ở 5/6 ca. Điều này hợp với giả thuyết đầu 5 giây làm mất điểm khi chuẩn hóa. Nhưng AUROC và T gốc ở CP đều giảm, và điểm của Lite dao động nhiều theo seed, nên không đổi quy tắc để giữ bản này.
