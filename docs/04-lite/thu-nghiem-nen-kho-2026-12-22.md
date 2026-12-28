# Thử nghiệm chọn nền khó (seed 7, 6 ca)

Viết ngày 22/12/2026, trước khi có kết quả.

**Câu hỏi:** học thêm những đoạn EEG bình thường mà mô hình chấm nhầm là cơn có giúp phát hiện cơn tốt hơn không?

## Ba bản được so

| Bản | Dữ liệu train |
|---|---|
| Gốc | Như benchmark hiện tại |
| Thêm nền ngẫu nhiên | Gốc + nền chọn ngẫu nhiên |
| Thêm nền khó | Gốc + nền có điểm cao nhất theo mô hình gốc |

Hai bản sau thêm cùng số giây. Bản ngẫu nhiên cho biết lợi ích đến từ việc chọn đoạn khó hay chỉ từ việc có nhiều nền hơn.

## Quy tắc

- Mô hình: DTDGC-Lite và DeepConvNet. Ca: chb01, chb03, chb05, chb08, chb10, chb24.
- Nguồn nền: tối đa 3 giờ gần nhất trước cơn đầu tiên của mỗi bệnh nhân, gồm cả các file trước đó. Không lấy gì từ phần test.
- Bỏ 60 giây sát trước cơn, vì mốc bắt đầu cơn có thể lệch.
- Các giây được chọn trong cùng file cách nhau ít nhất 5 giây và không trùng giây nền mà bản gốc đã dùng.
- Số giây thêm: tối đa 128 cho mỗi bệnh nhân nguồn (CP), tối đa 400 (PS).
- Train lại từ đầu, cùng seed, số epoch và cách chuẩn hóa đầu vào của bản gốc.
- chb03 và chb24 chỉ có khoảng 300–420 giây nền trước cơn đầu và bản gốc đã dùng hết hoặc gần hết, nên PS của hai ca này không trả lời được câu hỏi.

## Cách đọc kết quả

- Chỉ số chính: % giây có cơn vượt ngưỡng 0,1% nền của chính người đó. Chỉ số phụ: AUROC.
- Đi tiếp lên 24 ca nếu bản nền khó hơn cả bản gốc lẫn bản ngẫu nhiên ở trung bình các ca, và hơn ở ít nhất 4/6 ca CP hoặc 3/4 ca PS.
- 6 ca và 1 seed chỉ đủ để chọn hướng, không đủ để kết luận trong bài.
- Bản có thêm nền dùng nhiều EEG không cơn hơn benchmark gốc. Nếu đưa vào bài phải nêu rõ và chạy cho mọi baseline.

Mã: `src/benchmark/hard_background.py`, cờ `--pool` của `src/benchmark/clean_benchmark.py`, test `tests/test_hard_background.py`.

## Kết quả DeepConvNet (đủ 6 ca, 23/12/2026 03:27)

AUROC / T gốc. Chép từ màn hình Colab. File gốc đã mất (xem mục cuối) nên không kiểm lại được.

| Ca | PS gốc | PS ngẫu nhiên | PS khó | CP gốc | CP ngẫu nhiên | CP khó |
|---|---:|---:|---:|---:|---:|---:|
| chb01 | 94,7 / 0,0 | 95,9 / 0,0 | 96,5 / 0,0 | 96,5 / 42,0 | 96,0 / 40,8 | 98,4 / **55,5** |
| chb03 | 98,3 / 3,7 | | | 89,1 / 1,7 | 91,6 / 14,0 | 93,0 / **32,6** |
| chb05 | 98,8 / 90,5 | 98,4 / 91,6 | 98,3 / **91,9** | 86,5 / 19,9 | 79,4 / 2,5 | 88,3 / 9,3 |
| chb08 | 89,7 / 15,1 | 87,3 / 12,6 | 86,0 / **15,9** | 59,6 / 6,0 | 60,5 / 2,5 | 55,0 / 3,9 |
| chb10 | 97,6 / 61,9 | 97,3 / 66,7 | 96,2 / **84,0** | 93,3 / 61,2 | 95,0 / 66,7 | 91,4 / 58,7 |
| chb24 | 84,0 / 1,6 | 83,8 / 1,6 | 85,5 / 11,5 | 68,2 / 0,4 | 64,2 / 0,4 | 57,3 / **1,6** |

Đậm: bản khó có T cao hơn cả hai bản kia, trong các ca được tính.

| | T gốc | T ngẫu nhiên | T khó | Số ca hơn cả hai | Quy tắc |
|---|---:|---:|---:|---:|---|
| PS (01, 05, 08, 10) | 41,9 | 42,7 | 48,0 | 3/4 | Đạt |
| CP (6 ca) | 21,9 | 21,2 | 26,9 | 3/6 | Không đạt |

Theo câu chữ của quy tắc, DeepConvNet đạt nhờ PS. Mức đạt này mong manh: ở chb05 và chb08, bản khó chỉ hơn bản đứng nhì 0,3 và 0,8 điểm; trung bình tăng chủ yếu do chb10; và AUROC PS giảm ở 3/4 ca. DTDGC-Lite còn chờ chb10 và chb24.

## Kết quả DTDGC-Lite (đủ 6 ca, 23/12/2026)

AUROC / T gốc, chép từ màn hình Colab. chb10 và chb24 đến từ lượt chạy lại sau sự cố ở mục cuối.

| Ca | PS gốc | PS ngẫu nhiên | PS khó | CP gốc | CP ngẫu nhiên | CP khó |
|---|---:|---:|---:|---:|---:|---:|
| chb01 | 97,7 / 28,4 | 99,3 / 65,2 | 97,2 / 48,8 | 96,6 / 26,4 | 95,6 / 32,6 | 97,0 / 41,0 |
| chb03 | 98,3 / 23,4 | | | 98,3 / 6,6 | 98,4 / 42,6 | 98,1 / 40,3 |
| chb05 | 99,8 / 92,1 | 99,2 / 82,4 | 95,8 / 53,0 | 82,4 / 0,0 | 75,2 / 0,0 | 92,0 / 2,9 |
| chb08 | 92,2 / 4,7 | 90,4 / 6,8 | 88,9 / 6,7 | 79,3 / 2,5 | 74,0 / 1,1 | 78,6 / 3,7 |
| chb10 | 99,7 / 60,9 | 99,9 / 78,6 | 97,1 / 81,1 | 99,2 / 71,4 | 99,3 / 63,6 | 97,9 / 46,8 |
| chb24 | 85,4 / 9,3 | 86,1 / 21,4 | 85,4 / 15,4 | 86,3 / 13,4 | 84,1 / 27,4 | 81,2 / 5,8 |

| | T gốc | T ngẫu nhiên | T khó | Số ca hơn cả hai | Quy tắc |
|---|---:|---:|---:|---:|---|
| PS (01, 05, 08, 10) | 46,5 | 58,2 | 47,4 | 1/4 | Không đạt |
| CP (6 ca) | 20,0 | 27,9 | 23,4 | 3/6 | Không đạt |

## Kết luận: dừng nền khó

Lite không đạt ở cả PS lẫn CP, và bản khó thua bản ngẫu nhiên ở trung bình cả hai. DeepConvNet chỉ đạt ở PS, với hai ca hơn dưới 1 điểm. Quy tắc viết trước không nói phải làm gì khi hai mô hình cho kết quả trái nhau; dừng là lựa chọn sau khi thấy số, vì không có lợi ích nhất quán để đưa vào bài.

Quan sát thêm, không nằm trong quy tắc: nền ngẫu nhiên nâng T trung bình của Lite (PS 46,5 → 58,2; CP 20,0 → 27,9) nhưng không giúp DeepConvNet (PS 41,9 → 42,7; CP 21,9 → 21,2). Với 6 ca và 1 seed, đây chỉ là giả thuyết.

## Sự cố ngày 23/12/2026

Phiên Colab bị ngắt vì không hoạt động, trong khoảng 03:27–05:28. Các lượt chạy nằm ở luồng nền nên Colab coi phiên là rảnh. File kết quả chỉ nằm trong máy ảo, không có bản sao, nên đã mất: nền khó (10 ca), Helsinki (ít nhất 9 lượt). Các con số ở trên là phần còn lại.

Chạy lại lúc 05:33 bằng `results/archive/raw_runs/colab/resume_s7/dtdgc_resume_s7.ipynb`, cùng bản mã đã dùng: Lite nền khó chb10 và chb24, rồi Helsinki 79 bản ghi cho EEGNet, DeepConvNet, Lite. Ô giám sát chạy liên tục và in điểm từng ca.
