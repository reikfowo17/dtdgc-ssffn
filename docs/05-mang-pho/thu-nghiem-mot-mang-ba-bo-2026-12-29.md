# Một `tri` cho cả ba bộ dữ liệu

29/12/2026. Mục 1 đến 4 viết khoảng 22:05, **trước khi có số**. Mã: `scripts/spectral/pooled_study.py`, chấm bằng `scripts/spectral/pooled_report.py`.

## 1. Câu hỏi

Mục tiêu là phát hiện cơn ở người chưa gặp. Tới nay `tri` được train riêng cho từng bộ, và mỗi nhánh mới chỉ có ích rõ trên một bộ ([phân tích](../01-tai-lieu-lien-quan/tinh-moi-va-muc-tieu-cua-tri-2026-12-29.md)). Vậy:

1. Một bộ trọng số duy nhất có giữ được S như khi train riêng không?
2. Trong mạng chung đó, nhánh nào cũng có ích không?

## 2. Cách làm

- **Dữ liệu:** CHB-MIT (23 người), Helsinki (79 bé, S tính trên 46 bé có cơn), Siena (14 người). Đoạn train lấy như mọi thử nghiệm trước: tối đa 128 giây nền và 128 giây cơn mỗi ca nguồn, từ phần trước hết cơn đầu.
- **Chia:** mỗi bộ chia 10 nhóm người. Lượt k bỏ nhóm k của **cả ba bộ** rồi test trên chính các nhóm đó.
- **Train gộp:** nối đoạn train của ba bộ, trộn ngẫu nhiên, không cân lại theo bộ. Mạng không được biết người đó thuộc bộ nào.
- **Train riêng:** cùng mã, cùng cách chia, chỉ dùng đoạn train của một bộ.
- **Công thức train:** `ours`, giống ablation trước (30 epoch, batch 64, AdamW + OneCycle, trọng số lớp cơn, lật trái phải). Không chỉnh gì. Seed 7, 11, 23.

| Bản | Train gộp | Train riêng |
|---|---|---|
| `tri` | Có | Có |
| `no_change`: bỏ nhánh thay đổi so với nền | Có | |
| `no_rep`: bỏ nhánh lặp lại | Có | |
| `tri_plain`: ba nhánh đều chỉ nhìn phổ | Có | |
| `eegnet`: cùng công thức train | Có | Có |

- **Chấm:** S như các trang khác (W-EWMA, trung bình theo người ở 0,5, 1 và 2 báo giả/giờ), ngưỡng lấy từ người khác **trong cùng bộ**. Số tổng là trung bình của ba S theo bộ, mỗi bộ nặng như nhau.
- **Chấm phụ:** một ngưỡng chung, lấy từ mọi người khác của cả ba bộ. Đây là tình huống khó hơn: cả mạng lẫn ngưỡng đều không biết người bệnh thuộc nhóm nào.

## 3. Quy tắc

Khoảng tin cậy 95% theo người, trung bình 3 seed trước; ba bộ là ba tầng, bậc tự do Welch–Satterthwaite.

**A. Một bộ trọng số là đủ** khi `tri` gộp − `tri` riêng có:

- cận dưới của khoảng 95% trên số tổng lớn hơn −5, **và**
- không bộ nào có chênh lệch trung bình dưới −5.

Biên 5 điểm nhỏ hơn phần mỗi nhánh đang mang lại trên bộ của nó (+7,0 và +10,5).

**B. Nhánh có ích trong mạng chung** khi `tri` − `no_change` và `tri` − `no_rep`, cùng train gộp, có số tổng dương ở cả 3 seed và khoảng tin cậy nằm trên 0 sau khi hiệu chỉnh Holm cho hai phép so. Đọc riêng từng nhánh.

| Kết quả | Được viết |
|---|---|
| A đạt, B đạt cả hai nhánh | `tri` là một mạng phát hiện cơn chung cho ba nhóm bệnh nhân này, và cần cả hai nhánh mới |
| A đạt, B đạt một nhánh | Một mạng chung là đủ; chỉ nhánh đạt được gọi là cần thiết |
| A đạt, B không đạt nhánh nào | Một mạng chung là đủ, nhưng chưa chứng minh được lợi ích của các nhánh mới |
| A không đạt, và cận trên của số tổng dưới 0 hoặc có bộ giảm quá 5 | Mạng phải train lại cho từng nhóm bệnh nhân; bài phải ghi rõ |
| A không đạt vì khoảng quá rộng | Chưa kết luận |

**Phép so phụ, chỉ báo số, không đổi kết luận:** `tri` − `tri_plain` và `tri` − `eegnet` khi train gộp; `eegnet` gộp − riêng; mọi phép so với ngưỡng chung.

Kết quả nào cũng ghi lại. Không đổi công thức, trọng số giữa các bộ hay biên 5 điểm sau khi thấy số.

## 4. Giới hạn biết trước

- Ba bộ này đều đã được nhìn khi thiết kế `tri`. Phép thử trả lời "một mạng dùng chung được không", **không** thay được một bộ hoàn toàn mới.
- Siena chỉ có 14 người nên kéo khoảng tin cậy rộng ra. Có thể kết quả là "chưa kết luận".
- Đoạn train của Helsinki nhiều hơn CHB-MIT khoảng ba lần, nên mạng gộp có thể nghiêng về sơ sinh. Đây là lựa chọn đơn giản nhất, giữ nguyên dù kết quả ra sao.
- Lứa tuổi, thiết bị và độ dài bản ghi vẫn đi cùng nhau, nên không tách được nguyên nhân nào làm hai bộ khác nhau.
