# Có nên kết hợp `tri` với chuẩn hóa điểm số không?

29/12/2026. Mục 1 và 2 viết **trước khi có số**. Mã: `scripts/spectral/normalizer_report.py`.

## 1. Câu hỏi

GVHD gợi ý phát triển SARON: chuẩn hóa điểm số theo nền của người bệnh, nhưng cập nhật nền chậm lại khi điểm cao để cơn không làm hỏng nền. Trên năm mạng của benchmark, ý này đã trượt: SARON −3,3 điểm so với W-EWMA, và mức trần khi biết trước chỗ có cơn chỉ +0,5 ([thử A](../06-thu-nghiem-chung/thu-nghiem-foundation-model-2026-12-26.md)). Phép thử đó chỉ có CHB-MIT và chưa có `tri`. `tri` lại đã có một nhánh so với nền ngay trong mạng, nên chuẩn hóa thêm ở đầu ra có thể thừa.

## 2. Cách đo và quy tắc

Dùng điểm đã lưu của `tri` (công thức của DTDGC, 3 seed), CHB-MIT 23 người và Helsinki 46 bé, S như các trang khác. Không train lại.

| Bản | Là gì |
|---|---|
| `raw` | Điểm gốc của mạng |
| `ewma` | W-EWMA, là cách đang dùng cho mọi con số S |
| `saron` | W-EWMA có cổng của GVHD, k1 = 3, k2 = 6, β = 0,1, đóng quá 300 giây thì mở lại |
| `oracle` | W-EWMA loại cơn khỏi nền nhờ biết nhãn. Chỉ là mức trần |

- **Giữ chuẩn hóa ở đầu ra** nếu `ewma` − `raw` có khoảng tin cậy trên 0 ở ít nhất một bộ và không giảm rõ ở bộ kia.
- **Theo đuổi SARON** nếu `oracle` − `ewma` từ 3 điểm trở lên ở ít nhất một bộ. Nếu mức trần không đạt thì chỉnh k1, k2, β cũng không cứu được.
- Hai bộ này đã dùng nhiều lần, nên kết quả đạt vẫn phải kiểm lại trong nested validation.

## 3. Kết quả

S (%), trung bình 3 seed; trong ngoặc là khoảng tin cậy 95% theo người. Số: `results/spectral/normalizer/`.

| Bản | CHB-MIT | So với `ewma` | Helsinki | So với `ewma` |
|---|---:|---|---:|---|
| `raw` | 63,8 | −13,9 (−22,9 đến −4,8) | 41,9 | −3,1 (−13,1 đến 6,8) |
| `ewma` | 77,6 | | 45,0 | |
| `saron` | 72,9 | **−4,8 (−7,6 đến −2,0)** | 46,7 | **+1,7 (0,1 đến 3,3)** |
| `oracle` | 80,5 | +2,8 (0,8 đến 4,9) | 49,8 | **+4,7 (1,6 đến 7,9)** |

- **Giữ chuẩn hóa ở đầu ra: đạt.** Trên CHB-MIT nó thêm 13,9 điểm cho `tri`. Trên Helsinki tăng 3,1, chưa chắc.
- **Theo đuổi SARON: đạt**, nhờ mức trần +4,7 trên Helsinki. Kết luận "bỏ cổng" ngày 27/12 chỉ dựa trên CHB-MIT, nên không áp dụng cho Helsinki.
- **Nhưng bộ số k1, k2, β hiện tại chưa dùng được chung:** có lợi nhỏ trên Helsinki, hại rõ trên CHB-MIT.

## 4. Vì sao hai bộ khác nhau (xem sau khi có số, chỉ để gợi ý)

Tỉ lệ thời gian có cơn: trung vị 0,34% mỗi người trên CHB-MIT, 10,2% trên Helsinki. Chia mỗi bộ làm hai nửa theo tỉ lệ này:

| Phép so | CHB-MIT, ít cơn | CHB-MIT, nhiều cơn | Helsinki, ít cơn | Helsinki, nhiều cơn |
|---|---:|---:|---:|---:|
| `ewma` − `raw` | +8,2 | +20,1 | +7,2 | −0,9 |
| `saron` − `ewma` | −1,9 | −7,9 | +1,3 | +2,1 |
| `oracle` − `ewma` | +1,4 | +4,4 | +0,2 | **+9,3** |

Trên Helsinki, phần tăng của mức trần tập trung ở các bé có nhiều cơn (tương quan Spearman 0,50), hợp với giả thuyết của GVHD: cơn lẫn vào nền làm chuẩn hóa kém đi. Với chb01/chb21, tỉ lệ lấy theo chb01.

## 5. Việc tiếp theo

- Chọn k1, k2, β bằng nested validation, trên điểm mà các lượt nested đang lưu. Không cần train lại. Quy tắc phải viết trước.
- Bảng chính của bài nên có cả bốn ô: DTDGC và `tri`, có và không chuẩn hóa, để tách phần tăng của kiến trúc khỏi phần tăng của chuẩn hóa.
- Không viết là ý tưởng mới: nền thích nghi theo người bệnh đã có từ [Temko 2013](https://doi.org/10.1142/s0129065713500184).
