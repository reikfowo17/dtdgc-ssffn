# Cổng tin nền, bước 1: còn chỗ để cải thiện không?

28/12/2026. Mục 1 đến 3 viết **trước khi có số kết hợp**. Trước đó mới chỉ biết AUROC từng bé trên Helsinki (19/46 bé tốt hơn khi có nền). Mã: `scripts/spectral/combine_saved_scores.py`. Bước này chỉ dùng điểm đã lưu, không train.

## 1. Câu hỏi

Mạng phổ có hai bản: không nền (`plain`) và có nền (`flat`). Nền giúp trên CHB-MIT, hại trên Helsinki. Cần biết:

1. Nếu chọn đúng bản cho từng người, S tăng được bao nhiêu?
2. Cách đơn giản là lấy trung bình hai bản đã đạt bao nhiêu? Đây là mức một cổng học được phải vượt.
3. Đã có bài nào làm cổng như vậy chưa?

## 2. Các bản so sánh

| Tên | Cách làm |
|---|---|
| `avg` | Trung bình logit của `plain` và `flat` cùng seed, rồi W-EWMA. **Bản chính** |
| `avgz` | Trung bình sau W-EWMA |
| `maxz` | Lấy điểm lớn hơn sau W-EWMA |
| `plain2`, `flat2` | Trung bình hai seed của **cùng một bản**. Đối chứng: gộp hai mạng bất kỳ cũng có thể tăng điểm |
| `chọn` | Với mỗi người, chọn bản có S cao hơn ở hai seed, rồi chấm ở seed còn lại. Có dùng nhãn nên chỉ là **mức trần**, không phải phương pháp |

Chấm như các thử nghiệm trước: S trung bình theo người ở 0,5, 1 và 2 báo giả/giờ, ngưỡng lấy từ người khác, ±30 giây. CHB-MIT 23 người, Helsinki 46 bé, 3 seed. Siena chỉ để tham khảo.

## 3. Quy tắc quyết định

Mốc là bản tốt nhất ở từng bộ: `flat` trên CHB-MIT, `plain` trên Helsinki.

- **Còn chỗ:** `chọn` hơn mốc ít nhất 3 điểm S trên **cả hai** bộ, và hơn `avg` ít nhất 3 điểm trên ít nhất một bộ.
- **Trùng ý:** nếu một bài đã dùng cổng học được để trộn đặc trưng hiện tại với đặc trưng so với nền bệnh nhân cho phát hiện cơn, thì không coi cổng là đóng góp chính.
- **Đi tiếp** khi còn chỗ và không trùng ý. Còn lại thì dừng cổng này.

### Phương án dự phòng (viết sau khi thấy số Helsinki của cổng tin nền, trước khi tính cặp này)

Cặp thứ hai là `plain` và EEGNet train cùng cách, đại diện nhánh phổ và nhánh sóng thô. Dùng cùng quy tắc còn chỗ: `chọn` phải hơn bản tốt hơn trong cặp ít nhất 3 điểm S trên cả CHB-MIT và Helsinki. Vì được thêm sau, kết quả cặp này chỉ để định hướng.

## 4. Kết quả

S trung bình theo người, 3 seed. Số: `results/spectral/background_gate/`.

| Bản | CHB-MIT | Helsinki |
|---|---:|---:|
| `plain` (không nền) | 71,8 | 43,2 |
| `flat` (có nền) | 77,4 | 35,1 |
| `avg` | 77,0 | 40,8 |
| `avgz` | 77,6 | 40,6 |
| `maxz` | 76,9 | 38,0 |
| `plain2` (đối chứng) | 73,2 | **44,4** |
| `flat2` (đối chứng) | **77,9** | 35,0 |
| `chọn` (mức trần, dùng nhãn) | 77,4 | 44,1 |

| Mức trần so với bản tốt nhất | CHB-MIT | Helsinki | Đạt mốc 3 điểm trên cả hai? |
|---|---|---|---|
| Có nền / không nền | +0,0 (−0,5 đến 0,5) | +1,0 (−1,3 đến 3,2) | **Không** |
| Phổ / sóng thô (dự phòng) | +4,9 (−1,4 đến 11,3) | +2,2 (−1,9 đến 6,4) | **Không** |

- Kể cả khi chọn và chấm trên cùng seed, cặp có nền / không nền chỉ hơn mốc 0,4 điểm trên CHB-MIT và 2,5 trên Helsinki.
- `avg` kém `flat` 0,4 điểm trên CHB-MIT (−1,7 đến 0,9) và kém `plain` 2,4 trên Helsinki (−5,6 đến 0,9).
- Siena, chỉ tham khảo: `plain` 73,9; `flat` 71,7; `avg` 76,9; `avgz` **77,8**; `chọn` 72,9. Nhưng gộp hai seed của cùng bản không nền (`plain2`) cũng đạt 77,2, nên phần tăng này có thể chỉ là lợi ích của việc gộp hai mạng.

**Giới hạn:** mức trần này là chọn một bản cho cả người. Cổng đổi theo từng giây hoặc mạng train lại từ đầu có thể vượt nó. Hai cách trộn theo từng giây đã thử (`avg`, `maxz`) không cho dấu hiệu đó.

## 5. Bài đã có

Tìm bằng web, AnySearch và Europe PMC. Phần lớn chỉ đọc tóm tắt, nên đây chưa phải rà soát đầy đủ.

| Bài | Phần giống | Phần khác |
|---|---|---|
| [Temko 2013](https://doi.org/10.1142/s0129065713500184) | Quyết định theo mức nền thích nghi của từng bé, thử trên 51 bé chưa thấy | Không học cổng |
| [Bogaarts 2016](https://doi.org/10.1007/s11517-016-1479-8) | Chuẩn hóa đặc trưng theo nền trượt, chọn đoạn nào được vào nền | Lọc nền, không học cách trộn |
| [Temko 2017](https://doi.org/10.1109/jtehm.2017.2737992) | Ghép bộ phân loại chung và bộ thích nghi theo bé, không cần nhãn | Ghép hai bộ phân loại |
| [APCEN, ICASSP 2026](https://arxiv.org/abs/2510.18206) | Mạng nhỏ học mức chuẩn hóa năng lượng theo từng thời điểm | Âm thanh, không phải EEG |
| [Dual-stream transformer](https://www.sciencedirect.com/science/article/pii/S2590005625000621) | Trộn sóng thô và phổ bằng gated attention, chia theo bệnh nhân, CHB-MIT và Siena | Trùng ý của phương án dự phòng |

- **Cổng tin nền:** chưa thấy bài trùng hoàn toàn trong phát hiện cơn, nhưng từng ý đều đã có.
- **Phương án dự phòng:** đã có bài rất gần, nên không thể là đóng góp chính.

## 6. Kết luận

**Dừng cổng tin nền và phương án dự phòng.** Cả hai không đạt quy tắc còn chỗ, nên không train.

## 7. Điểm S đang mất ở đâu (xem thêm, sau khi có số)

Phần này để tìm hướng mới, không nằm trong quy tắc. S trung bình của tám mạng, chia người theo độ dài cơn trung vị:

| Nhóm người | CHB-MIT: độ dài cơn | CHB-MIT: S | Helsinki: độ dài cơn | Helsinki: S |
|---|---:|---:|---:|---:|
| Cơn ngắn | 28 giây | **42,2** (8 người) | 24 giây | **14,7** (16 bé) |
| Cơn vừa | 58 giây | 75,7 (7 người) | 76 giây | 34,2 (15 bé) |
| Cơn dài | 112 giây | 97,4 (8 người) | 257 giây | 50,8 (15 bé) |

- Độ dài cơn đi cùng S trên cả hai bộ: hệ số Spearman 0,80 và 0,64.
- Bốn người CHB-MIT mà mọi mạng đều dưới 30: chb06, chb13, chb14, chb16. Cơn trung vị của họ dài 15, 57, 20 và 8 giây.
- Trên Helsinki, AUROC theo giây của `plain` gần như bằng nhau giữa ba nhóm (71,9; 71,1; 70,8), nhưng S của nó là 25,2; 42,8; 62,8. Ở đây khác biệt nằm nhiều ở khâu gộp điểm theo thời gian.
- Trên CHB-MIT, nhóm cơn ngắn có AUROC của `flat` thấp hơn (84,6 so với 96,4), nên khâu trích đặc trưng cũng yếu với cơn ngắn.
- Phần làm mượt hay được chọn dài 20 giây, dài hơn cơn trung vị của chb06 và chb16.

Đây là tương quan giữa người với người, chưa chứng minh độ dài cơn là nguyên nhân. Cơn dài cũng tự nhiên có nhiều cơ hội được phát hiện hơn.
