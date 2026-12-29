# Đầu ra hai nhịp: còn chỗ để tăng S không?

28/12/2026. Mục 1 đến 3 viết **trước khi có số**. Đây là phần kiểm tra không cần train của bước 2 trong [kế hoạch cơn ngắn](../01-tai-lieu-lien-quan/ra-soat-con-ngan-2026-12-28.md). Mã: `scripts/spectral/two_rate_headroom.py`.

## 1. Câu hỏi

Mạng phổ chấm điểm từng giây. Sau đó điểm được làm mượt bằng **một** độ dài (1, 5, 10 hoặc 20 giây), chọn từ những người khác. Nhịp dài dễ bỏ lỡ cơn ngắn, nhịp ngắn dễ báo giả. Dùng cả hai nhịp cùng lúc có bắt thêm được cơn mà không thêm báo giả không?

## 2. Các bản so sánh

Điểm đã lưu của mạng phổ không nền (`plain`), 3 seed. Nhịp ngắn 5 giây, nhịp dài 20 giây.

| Tên | Cách làm | Dùng nhãn của người đang chấm? |
|---|---|---|
| `one` | Cách hiện tại: một nhịp, chọn từ người khác. **Mốc** | Không |
| `two` | Báo động khi nhịp ngắn **hoặc** nhịp dài vượt ngưỡng riêng. Cặp ngưỡng chọn từ người khác sao cho tổng báo giả không vượt mức cho phép | Không |
| `pick` | Với mỗi người, chọn nhịp có S cao hơn ở hai seed, rồi chấm ở seed còn lại | Có, chỉ là mức trần |
| `union` | Mỗi nhịp được dùng **trọn** mức báo giả, rồi gộp báo động. Báo giả nhiều hơn `one` | Không, nhưng vượt mức báo giả |
| `matched` | Một nhịp, được phép báo giả bằng đúng mức `union` đạt trên người khác. Mốc công bằng cho `union` | Không |
| `own` | Một nhịp, ngưỡng chọn trên **chính người đó**. Chỉ để xem mất bao nhiêu điểm ở khâu chuyển ngưỡng, không nằm trong quy tắc | Có |

Chấm như các thử nghiệm trước: S trung bình theo người ở 0,5, 1 và 2 báo giả/giờ, ±30 giây. CHB-MIT 23 người, Helsinki 46 bé.

## 3. Quy tắc quyết định

**Còn chỗ**, tức là đáng train đầu ra hai nhịp, khi ít nhất một điều sau đạt trên **cả hai** bộ:

- `two` hơn `one` ít nhất 3 điểm S;
- `pick` hơn `one` ít nhất 3 điểm S;
- `union` hơn `matched` ít nhất 3 điểm S.

Nếu không điều nào đạt thì **dừng hướng cơn ngắn**, đúng như kế hoạch, và không thử thêm cặp độ dài khác trên hai bộ này.

## 4. Kết quả

S trung bình theo người, 3 seed. Số: `results/spectral/two_rate/`. Bản `one` ra đúng số đã có của mạng phổ (71,8 và 43,2).

| Bản | CHB-MIT: S | Báo giả/giờ ở mức 1 | Helsinki: S | Báo giả/giờ ở mức 1 |
|---|---:|---:|---:|---:|
| `one` (hiện tại) | 71,8 | 1,02 | 43,2 | 0,83 |
| Chỉ nhịp ngắn 5 giây | 67,9 | 0,89 | 39,2 | 0,92 |
| Chỉ nhịp dài 20 giây | 72,6 | 1,00 | 43,5 | 0,85 |
| `two` | 73,0 | 1,02 | 43,7 | 0,94 |
| `pick` (mức trần) | 72,9 | | 43,2 | |
| `matched` | 72,8 | 1,04 | 43,7 | 1,05 |
| `union` | **73,8** | 1,13 | **44,8** | 1,12 |

| Điều kiện, cần ít nhất +3 trên cả hai bộ | CHB-MIT (khoảng 95%) | Helsinki (khoảng 95%) | Đạt? |
|---|---|---|---|
| `two` − `one` | +1,2 (0,2 đến 2,2) | +0,6 (−0,3 đến 1,4) | Không |
| `pick` − `one` | +1,1 (−0,6 đến 2,7) | +0,1 (−1,4 đến 1,5) | Không |
| `union` − `matched` | +0,9 (−0,6 đến 2,4) | +1,1 (−0,1 đến 2,4) | Không |

- Nhóm cơn ngắn chỉ tăng nhẹ với `two`: +1,3 trên CHB-MIT và +1,7 trên Helsinki.
- Chỉ dùng nhịp ngắn thì nhóm cơn ngắn còn **giảm** (−2,5 và −3,9). Làm mượt 20 giây không phải lý do chính khiến cơn ngắn bị bỏ lỡ.

## 5. Ngưỡng riêng từng người có phải chỗ còn mất điểm không?

Ngoài quy tắc. Đối chứng `--shift` được thêm **sau khi thấy** số của `own`: xoay điểm theo thời gian trong từng bản ghi, để điểm không còn liên quan tới cơn.

| `own` − `one` | CHB-MIT | Helsinki |
|---|---:|---:|
| Điểm thật | +5,4 (71,8 → 77,3) | +19,1 (43,2 → 62,3) |
| Điểm đã xoay | +5,2 (9,1 → 14,3) | +20,1 (10,8 → 30,9) |

Mức tăng trên điểm vô nghĩa cũng lớn như trên điểm thật. Vì vậy `own` **không chứng minh** rằng chỉnh ngưỡng theo người sẽ lấy lại được điểm: phần lớn có thể chỉ do chọn ngưỡng trên chính dữ liệu đang chấm. Không được dùng con số 62,3 như mức trần thật.

**Giới hạn:** đối chứng bắt đầu từ mức S thấp hơn nhiều, nên hai mức tăng không trừ thẳng cho nhau được.

## 6. Kết luận

**Không đạt cả ba điều kiện. Dừng đầu ra hai nhịp và hướng cơn ngắn**, không train.

Phạm vi: chỉ thử trên điểm của một mạng, với một cặp độ dài 5 và 20 giây. Đầu ra hai nhịp được train từ đầu có thể khác, nhưng kiểm tra này không cho lý do để thử.
