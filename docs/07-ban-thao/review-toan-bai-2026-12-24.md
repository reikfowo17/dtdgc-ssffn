# Review toàn bài, 24/12/2026

Bản được đọc: Overleaf sáng 24/12, 21 trang, tên mới. Mã SHA-1 (12 ký tự đầu): 01 `4d70b296e68f`, 02 `c9f1f1300aa3`, 03 `c124b95bf967`, 04 `15f5397bb4a2`, 05 `86392b4d22bd`, 06 `6eff6a7e3067`, 07 `46a1620bcf0b`, main `183a7295667b`, refs `fa7b6e6d1464`. Chỉ nhận xét, chưa sửa gì.

Tiêu chí: quy trình duyệt trước khi nộp của supervisor-skills. CRITICAL là phải xong mới nộp được, MAJOR là phản biện dễ nêu, MINOR là chỉnh cho gọn.

## CRITICAL

1. **Số tạm trong Table 5 và mục 5.1.** Hàng DTDGC-CC và MS-DTDGC còn tô đỏ. Ở cột PS, MS-DTDGC đang là 93.3 nhưng số in đậm lại là 93.1 của DTDGC-Lite. Khi có đủ seed phải kiểm tra lại in đậm và câu chữ.

## MAJOR

2. **Introduction, đóng góp 2** (nhóm viết): "On Helsinki, causal median/MAD normalization improves sensitivity from 22.2% to 33.9%". Mục 5.4 gọi đúng kết quả này là exploratory, và hai mạng còn lại không cho kết quả tương tự. Câu thay thế: *On Helsinki, the benefit varies between networks.*
3. **Introduction, đóng góp 1** (nhóm viết): "We independently reproduce DTDGC-SSFFN". Mục 3 cho thấy không đạt được số đã công bố. Câu thay thế: *We reimplement DTDGC-SSFFN and test it on all 24 CHB-MIT cases.*
4. **Chuẩn hóa thiếu đối chứng.** Mục 4.3 nói điểm mới là chỉnh cả mức nền và độ rộng, nhưng không có bản chỉ chỉnh mức nền để so. Chạy được từ điểm đã lưu, không cần GPU.
5. **Chưa chứng minh trực tiếp "score scale".** Abstract và 6.1 kết luận chênh lệch thang điểm giữa bệnh nhân là nguyên nhân, nhưng bằng chứng là gián tiếp. Hình phân bố điểm nền theo bệnh nhân sẽ bù được.
6. **Ít dữ liệu huấn luyện ở CP chưa nằm trong Limitations.** Mỗi ca nguồn góp tối đa 128 cửa sổ có cơn, chỉ từ cơn đầu. Mục 5.2 chỉ thử đổi nguồn cửa sổ với cùng số lượng. Cần một câu ở 6.3 nói chưa thử tăng số nhãn.
7. **"Lightweight" mới chỉ đo bằng số tham số.** EEGNet (1,650) và DeepConvNet (275,577) còn nhỏ hơn DTDGC-Lite (372,745). Nên thêm số phép tính hoặc thời gian suy luận vào Table 4.
8. **Thiếu NeuroAtlas** (arXiv 2605.14698, 5/2026). Tóm tắt của họ đã nói chỉ số học máy thông thường không đủ để đánh giá giá trị lâm sàng và có đánh giá theo sự kiện. Phát hiện "AUROC không kéo theo phát hiện cơn" cần trích bài này.
9. **Luật chấm sự kiện khác SzCORE mà không giải thích.** Bài trích SzCORE ở Related Work, nhưng 4.1 dùng 30 s sau cơn và gộp báo động cách dưới 30 s. SzCORE dùng 60 s và 90 s. Cần một câu nêu khác biệt và nói số của mình không so trực tiếp được.
10. **Table 8, Helsinki PS.** DTDGC: điểm gốc đạt 30.1% ở 2.01 FA/h, sau chuẩn hóa 16.9% ở 1.11 FA/h. Hai số không cùng mức báo giả, 5.4 cần nói rõ.
11. **Mục 6.2:** "no consistent advantage of the graph networks over the standard networks". Bài chỉ thử một họ mạng đồ thị. Nên ghi *DTDGC-SSFFN and its variants*.
12. **Thiếu link code ẩn danh và khai báo dùng AI.** Kiểm tra yêu cầu của hội nghị trước khi nộp.

## MINOR

- 4.1: "The five settings, or axes" còn sót chữ "axes".
- 4.3: 30 s đầu đặt z_t = 0, tức xác suất 0.5, và luật báo động là "reach the threshold". Với ngưỡng 0.5 thì đoạn này sẽ báo động. Cần một câu nói rõ cách xử lý.
- 3.1: tốc độ học 10^-4 được chọn sau khi mức 0.01 không ổn định. Nên nói rõ không chọn theo độ chính xác trên tập kiểm tra, nếu đúng như vậy.
- 3.1 và 4.2 dẫn nội dung e-mail của tác giả gốc. Nên hỏi họ có đồng ý không, và lưu ý họ có thể nhận ra nhóm mình khi bài đang ẩn danh.
- 3.2: nêu lý do chỉ thử 8 ca đầu và một seed.
- Introduction và Related Work: "Building on this work / these studies" lặp 3 lần, "promising" 3 lần.
- Introduction: dẫn "Sections 4, 5, and 5.3", trong khi 5.3 đã nằm trong 5.
- Từ khóa "Data leakage" nên đổi thành "Reproducibility" cho hợp giọng mục 3.
- Xóa hai hình không dùng trong `figs/` và 4 mục không được trích trong `refs.bib`.

## Đã kiểm tra và ổn

- 24 tài liệu được trích đều có trong `refs.bib`, không có tham chiếu hỏng. 14 DOI và 1 mã arXiv đã tra khớp tên bài.
- Các phép tính đã thử đều khớp: 23.3% và 47.9%, 73.65%, 81%, 7.5 điểm, 22 điểm, chênh 3.8 điểm.
- Mục 3 đến 7: không có gạch ngang dài, không có từ sáo, câu trung bình 17 đến 24 từ.
- Độ dài: phần nội dung kết thúc ở trang 19, giới hạn 22 trang chưa tính tài liệu tham khảo.
