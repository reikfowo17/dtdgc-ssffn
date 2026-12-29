# Hàm mất mát theo cơn (bước 1 của kế hoạch cơn ngắn)

28/12/2026. Mục 1 đến 3 viết **trước khi có số**. Mã: `scripts/spectral/seizure_loss_study.py`. Kế hoạch: [rà soát cơn ngắn](../01-tai-lieu-lien-quan/ra-soat-con-ngan-2026-12-28.md).

## 1. Câu hỏi

Nhãn cơn dùng để train lệch về cơn dài: nhóm ca có cơn ngắn chỉ góp 13,1% nhãn cơn trên CHB-MIT và 11,2% trên Helsinki, trong khi điểm S tính mỗi cơn một lần. Nếu cho mỗi cơn nặng như nhau khi train thì mạng có bắt cơn ngắn tốt hơn ở người mới không?

## 2. Các bản

Cùng mạng phổ không nền (9.657 tham số), cùng nhãn, cùng thứ tự batch, 30 epoch, seed 7, 11, 23. CHB-MIT bỏ từng người, Helsinki chia 10 nhóm bé.

| Bản | Trọng số của mỗi giây cơn |
|---|---|
| `second` | Như nhau cho mọi giây. Là cách train hiện tại, chạy lại để làm mốc |
| `seizure` | Chia cho số giây của cơn chứa nó, rồi nhân một hằng số để **tổng trọng số lớp cơn không đổi** |

Vì tổng trọng số giữ nguyên, cân bằng giữa nền và cơn không đổi. Thứ duy nhất khác là cách chia phần đó cho các cơn. "Một cơn" là một đoạn nhãn cơn liền nhau trong cùng một tệp, đúng như lúc chấm.

## 3. Quy tắc

Số chính là S: độ nhạy trung bình theo người ở 0,5, 1 và 2 báo giả/giờ, ngưỡng lấy từ người khác, ±30 giây. Người được chia ba nhóm theo độ dài trung vị của cơn trong phần test.

**Đạt** khi có đủ các điều sau, so `seizure` với `second`:

1. S tăng ít nhất 3 điểm trên **cả** CHB-MIT và Helsinki.
2. S của nhóm cơn ngắn tăng trên cả hai bộ.
3. S của nhóm cơn dài không giảm quá 2 điểm trên bộ nào.

Khoảng tin cậy 95% theo người và AUROC được báo kèm. Nếu không đạt thì không chỉnh trọng số để thử lại trên hai bộ này.

**Giới hạn biết trước:** mỗi ca CHB-MIT chỉ góp một cơn, nên phép thử này không tách được "theo cơn" với "theo ca". Hai bộ này đã được xem nhiều lần, nên kết quả chỉ dùng để chọn hướng.

## 4. Kết quả

Số: `results/spectral/seizure_loss/`. Bản `second` khớp điểm từng giây của mạng phổ đã lưu trước đây (lệch tối đa 0,00002), nên mốc đúng là mạng cũ.

| Bộ | Bản | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---|---:|---:|---:|---:|
| CHB-MIT, 23 người | `second` | **71,8** | **74,8** | 1,02 | **86,8** |
| | `seizure` | 70,6 | 71,0 | 0,95 | 85,1 |
| Helsinki, 46 bé | `second` | **43,2** | **42,8** | 0,83 | **71,3** |
| | `seizure` | 40,9 | 40,5 | 0,98 | 69,8 |

| `seizure` − `second` | CHB-MIT | Helsinki |
|---|---|---|
| Chênh S (95%) | −1,3 (−5,1 đến 2,5) | −2,2 (−4,6 đến 0,1) |
| Chênh S theo seed 7; 11; 23 | −2,4; −3,8; +2,4 | −3,1; −0,5; −3,1 |
| Người tăng / giảm | 6 / 8 | 12 / 14 |
| Chênh AUROC (95%) | −1,8 (−3,5 đến −0,1) | −1,5 (−3,1 đến 0,1) |

Theo độ dài cơn trong phần test:

| Nhóm | CHB-MIT: cơn trung vị | `second` → `seizure` | Helsinki: cơn trung vị | `second` → `seizure` |
|---|---:|---|---:|---|
| Ngắn | 28 giây | 49,2 → 45,7 (−3,5) | 24 giây | 25,2 → 24,7 (−0,5) |
| Vừa | 58 giây | 72,6 → 72,4 (−0,2) | 76 giây | 42,8 → 40,9 (−2,0) |
| Dài | 112 giây | 93,8 → 93,8 (0,0) | 257 giây | 62,8 → 58,4 (−4,4) |

## 5. Kết luận theo quy tắc

**Không đạt.** S không tăng trên bộ nào, nhóm cơn ngắn không tăng trên bộ nào, và nhóm cơn dài trên Helsinki giảm 4,4 điểm.

- Nhãn lệch về cơn dài là có thật, nhưng **cân lại bằng hàm mất mát không giúp bắt cơn ngắn** trong thiết lập này. Không dùng độ lệch nhãn làm lời giải thích cho việc trượt cơn ngắn.
- Trên CHB-MIT, AUROC giảm và khoảng 95% không chứa 0. Một cách giải thích là vài giây của các cơn ngắn nhất chiếm trọng số quá lớn, nên mạng học từ ít mẫu hiệu dụng hơn. Điều này chưa được kiểm tra.
- Ba người có cơn ngắn nhất gần như không đổi hoặc giảm: chb16 −6, chb06 −1, chb14 0. chb12 tăng 18 nhưng chb02 giảm 33.
- Phạm vi: một mạng phổ nhỏ, một cách cân, 24 cơn train trên CHB-MIT và 54 trên Helsinki. Không suy ra rằng mọi cách cân theo cơn đều vô ích.
- Theo mục 3, không thử thêm mức trọng số khác trên hai bộ này. Mạng phổ giữ hàm mất mát cũ.
