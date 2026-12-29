# Rà soát tài liệu về cơn ngắn và kế hoạch kiến trúc

28/12/2026. Viết sau khi [kiểm tra bước 1](../05-mang-pho/thu-nghiem-cong-tin-nen-buoc-1-2026-12-28.md) cho thấy điểm S mất chủ yếu ở người có cơn ngắn. Bổ sung cho [rà soát 27/12](ra-soat-bai-phat-hien-con-2026-12-27.md). Chưa huấn luyện gì cho phần này.

## 1. Kết luận

1. **Cơn ngắn khó là hiện tượng chung.** Cuộc thi SzCORE thấy cơn bị đa số thuật toán bỏ lỡ có độ dài trung vị 48 giây, còn cơn dễ là 118 giây.
2. **Trong các bài đã đọc, chưa bài nào đo độ nhạy theo độ dài cơn trên người mới rồi sửa kiến trúc theo đó.** Đây là kết luận từ các bài đã đọc, chưa phải bằng chứng là không có.
3. **Dữ liệu huấn luyện của ta cũng lệch về cơn dài.** Một phần ba số ca có cơn ngắn nhất chỉ góp 13,1% nhãn cơn trên CHB-MIT và 11,2% trên Helsinki.
4. **Các mảnh ghép đều đã có ở nơi khác,** nên điểm mới phải nằm ở cách ghép và bằng chứng, không ở từng mảnh.

## 2. Nhãn huấn luyện của ta lệch thế nào

Mỗi ca nguồn góp tối đa 128 giây cơn, lấy từ phần trước khi hết cơn đầu. Chia các ca thành ba nhóm theo số giây cơn trong phần này:

| Nhóm | CHB-MIT, 24 ca | Phần nhãn cơn | Helsinki, 46 bé | Phần nhãn cơn |
|---|---|---:|---|---:|
| Ngắn | 9–40 giây | **13,1%** | 11–42 giây | **11,2%** |
| Vừa | 44–64 giây | 30,2% | 43–164 giây | 33,7% |
| Dài | 78–171 giây | 56,8% | 179–1.655 giây | 55,1% |

- Tổng nhãn cơn là 1.439 giây trên CHB-MIT và 3.484 giây trên Helsinki.
- Hàm mất mát tính theo giây, nên một ca CHB-MIT góp 128 giây nặng gấp khoảng 14 lần ca góp 9 giây.
- Siena lệch ít hơn: nhóm ngắn chiếm 23,5% (5 trên 14 người).
- Điểm S lại tính mỗi cơn một lần, dài hay ngắn như nhau. **Cách train và cách chấm đang lệch nhau.**
- Đây mới là số đếm. Chưa chứng minh sự lệch này gây ra điểm thấp ở cơn ngắn.

## 3. Các bài đã đọc

**T**: đọc toàn văn phần cần. **M**: một phần lấy qua bản trích tự động, phải đối chiếu bảng gốc trước khi trích vào bài báo.

### Bài báo động theo cơn

| Bài | Cách làm | Kết quả liên quan | Đọc |
|---|---|---|---|
| [DANCE](https://arxiv.org/html/2605.10688v1), 2026 | Đoán thẳng một tập cơn (điểm đầu, điểm cuối), ghép với nhãn bằng thuật toán Hungarian. Cửa sổ 256 giây, khoảng 31 triệu tham số | TUSZ: F1 62,1 so với 58,0. Bỏ phần nhãn theo thời điểm thì F1 trung bình 10 bộ giảm từ 0,398 còn 0,326. Không phân tích cơn ngắn | T |
| [EventNet](https://arxiv.org/html/2209.11007v2), TBME 2024 | Đoán tâm và độ dài cơn, phần độ dài dùng sai số tương đối nên cơn dài không lấn át | Kết quả chỉ có trên hình. Tác giả nói chưa biết phân bố độ dài ảnh hưởng thế nào | T |
| [U-NeXt](https://arxiv.org/html/2610.32811), 2026 | Phân đoạn từng kênh, cửa sổ 256 giây, BCE + Dice, 21,7 triệu tham số | Helsinki: bắt 72,4% cơn, 0,225 báo giả/giờ, train trên 202 bé khác. Lợi ở cơn ngắn chỉ báo trên tập phát triển | T |
| [SeizureTransformer](https://arxiv.org/html/2504.00336v3), 2025 | U-Net + Transformer, 60 giây, bỏ báo động dưới 2 giây | TUSZ: F1 theo cơn 0,671 | M |

### Bài lấy mẫu, ngữ cảnh và hậu xử lý

| Bài | Điều liên quan | Đọc |
|---|---|---|
| [LookAroundNet](https://arxiv.org/html/2601.06016), 2026 | **Đã lấy mẫu cân bằng theo người và theo loại đoạn** với chủ ý cân các cơn dài ngắn, nhưng không tháo thử phần này. Đoạn 16 giây làm cơn dưới 8 giây không có nhãn, khoảng 15% cơn TUSZ. Thêm ngữ cảnh: F1 trên TUSZ 64,4 lên 72,1; trên Siena gần như không đổi | T |
| [SzCORE](https://arxiv.org/html/2505.18191), 2026 | 28 thuật toán, 65 người. Cơn khó ngắn hơn hẳn (48 so với 118 giây). 15 trên 65 người có F1 bằng 0 ở cả năm thuật toán đầu bảng | T |
| [Khalkhali và cộng sự](https://arxiv.org/pdf/2202.07796), 2021 | Tăng độ dài tối thiểu của báo động thì báo giả giảm mạnh và độ nhạy cũng giảm | T |
| [CaMBRAIN](https://arxiv.org/html/2605.28792), 2026 | Mamba chạy liên tục, giữ trạng thái qua cả bản ghi. CHB-MIT AUROC 0,921, nhưng chia ngẫu nhiên theo file nên không phải người mới | M |
| [CTXSEG](https://arxiv.org/html/2508.20336v1), 2025 | Cắt đoạn dài ngắn theo thay đổi phổ. Trên Siena F1 theo cơn 0,37 so với 0,33 | M |
| [HyBrain](https://arxiv.org/html/2609.37730v1), 2026 | Bỏ khối siêu cạnh: AUROC giảm 1,1 điểm ở 12 giây và 4,2 điểm ở 60 giây. Trên CHB-MIT F1 thấp hơn EvoBrain và EEGPT | T |
| [SODor](https://arxiv.org/html/2412.15598), 2025 | Phân cụm chuỗi điểm để tìm lúc bắt đầu cơn. Không nói rõ có chia theo người không | T |
| [Darankoum và cộng sự](https://arxiv.org/html/2410.03385v2), 2025 | Trên chuột, F1 giảm từ 0,868 (đoạn chọn sẵn) còn 0,565 (chạy liên tục) | T |

### Bài thử trên người mới

| Bài | Điều liên quan | Đọc |
|---|---|---|
| [Chung và cộng sự](https://www.e-cep.org/journal/view.php?number=20125555937), 2026 | CHB-MIT: 80,1% ở 1,13 báo giả/giờ, nhưng **bỏ chb06, chb14, chb16 vì cơn dưới 30 giây** và **chỉnh ngưỡng riêng cho từng người** (phụ lục). Tác giả thừa nhận việc bỏ cơn ngắn có thể làm kết quả đẹp hơn. chb13 58,3%, chb12 63,0% | T |
| [EPI-SPA Net](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2026.1962680/full), 2026 | CHB-MIT đủ người: 97 trên 185 cơn, 6,51 báo giả/giờ. chb16 không bắt được cơn nào. chb06, chb10, chb13, chb14 chiếm 79% báo giả. Các thay đổi trong mạng phát hiện đều không có ý nghĩa thống kê | M |
| [El-Dajani và cộng sự](https://www.mdpi.com/2078-2489/16/1/20), 2025 | Khung 23 giây, độ nhạy 68% ở 9,9 báo giả/giờ | M |

### Ý tưởng từ ngành khác

| Bài | Điều liên quan | Đọc |
|---|---|---|
| [Blob loss](https://ar5iv.labs.arxiv.org/html/2205.08209), ảnh y tế | Tính hàm mất mát riêng cho từng vật thể rồi lấy trung bình, để vật nhỏ và lớn ngang nhau. F1 tổn thương MS 0,758 lên 0,810. Mỗi cấu hình một lần chạy | T |
| [RaDur](https://ar5iv.labs.arxiv.org/html/2204.02143), âm thanh | Hàm mất mát có trọng số theo độ dài. F1 theo sự kiện chỉ tăng 1,4 điểm ở một bộ và 0 ở bộ kia. Công thức in trong bài lại tăng trọng số cho sự kiện dài | T |
| [CDur](https://ar5iv.labs.arxiv.org/html/2101.07687), âm thanh | Cách gộp điểm theo thời gian ảnh hưởng lớn. Gộp bằng max kém nhất ở một trong ba bộ và luôn thua cách tự trọng số | T |

**Không đọc được:** ALARM-Net và bài báo động theo cơn trên iEEG (medRxiv chặn), BF-EML (trang AAAI chặn), bài đối kháng trên IEEE Access 2026. Hai bài Springer 2026 (hai nhánh có attention kênh; SE-TCN-MGRU) mới thấy qua đoạn trích tìm kiếm. Không trích các bài này khi chưa đọc.

## 4. Đối chiếu với ta

| Điều các bài làm | Ta đã có gì | Suy ra |
|---|---|---|
| Đoán cả cơn thay vì từng giây | Chưa thử | Bản đầy đủ như DANCE quá lớn cho 24 ca và nhìn cả tương lai. Chỉ nên lấy ý "mỗi cơn tính một lần" |
| Cân cơn dài và cơn ngắn khi train | Chưa có, đang lệch rõ (mục 2) | **Chỗ sửa rẻ và trực tiếp nhất** |
| Ngữ cảnh dài | Đã thử 10–31 giây, không lợi ổn định | Không lặp lại dưới cùng cách train |
| Làm mượt dài để giảm báo giả | Bản 20 giây hay được chọn | Dễ xóa cơn 8–15 giây, cần thêm đường ngắn |
| Báo động nếu một kênh dương, hoặc lấy hai kênh cao nhất | Đã thử gộp kênh dùng chung, không lợi | Không lặp lại |
| Đồ thị, siêu cạnh | Đã thử, không lợi | Không lặp lại |

## 5. Kế hoạch

**Cập nhật 28/12, tối:** [bước 1](../05-mang-pho/thu-nghiem-mat-mat-theo-con-2026-12-28.md) đã chạy và **không đạt** (S giảm 1,3 trên CHB-MIT và 2,2 trên Helsinki). Hàm mất mát theo cơn bị bỏ khỏi khung. [Bước 2](../05-mang-pho/thu-nghiem-hai-nhip-2026-12-28.md) kiểm tra trên điểm đã lưu và cũng **không đạt**, nên không train. Theo kế hoạch, hướng cơn ngắn dừng ở đây.

Khung đề xuất gồm ba phần, giữ ý chính của paper gốc là nhánh phổ nhiều dải tần theo kênh:

1. Bộ mã hóa phổ theo kênh (đã có, 9.657 tham số).
2. **Hàm mất mát theo cơn:** mỗi cơn nặng như nhau, dù dài hay ngắn.
3. **Đầu ra hai nhịp:** một đường ngắn vài giây cho cơn ngắn và một đường dài khoảng 20 giây cho cơn dài, chỉ dùng quá khứ.

| Bước | Việc | Được đi tiếp khi |
|---|---|---|
| 1 | Train mạng phổ với hàm mất mát theo cơn, so với bản hiện tại. Cùng nhãn, cùng 3 seed, trên CHB-MIT và Helsinki | S tăng ít nhất 3 điểm trên **cả hai** bộ, nhóm cơn ngắn tăng, nhóm cơn dài không giảm quá 2 |
| 2 | Thêm đầu ra hai nhịp, so với một nhịp | Cùng quy tắc |
| 3 | Lắp bản cuối, so với DTDGC, EEGNet, DeepConvNet, TCN **cùng cách train** | Khoảng tin cậy 95% theo người nằm trên 0 với từng baseline |
| 4 | Chạy một lần trên bộ chưa xem, ứng viên là TUSZ | Quy tắc chốt trước khi mở dữ liệu |

**Vì sao bước 1 đi trước:** hàm mất mát đổi thì điểm số đổi, nên chỉnh phần gộp thời gian trước sẽ phải làm lại.

**Rủi ro:**

- Hiện mỗi ca CHB-MIT chỉ góp một cơn, nên cân theo cơn gần như trùng với cân theo ca. Nếu bước 1 đạt, phải tách hai yếu tố này bằng thêm nhãn trước khi gọi là "theo cơn".
- Ca chỉ có 9 giây cơn sẽ nặng lên khoảng 14 lần tính theo giây, dễ học thuộc.
- Bằng chứng từ ngành khác không đồng nhất: blob loss có lợi, RaDur gần như không.
- Baseline cũng phải được thử với hàm mất mát mới. Nếu EEGNet tăng ngang thì đóng góp là cách train, không phải kiến trúc.
- CHB-MIT và Helsinki đã xem nhiều lần, nên kết quả ở bước 1 và 2 chỉ dùng để chọn, không dùng để kết luận.

**Nếu bước 1 và 2 đều không đạt:** dừng hướng cơn ngắn và không gọi mạng phổ là kiến trúc mới.

## 6. Điểm mới có thể nhận

- **Có thể nhận nếu số liệu ủng hộ:** một mạng nhỏ, chỉ dùng quá khứ, có hàm mất mát theo cơn và hai nhịp thời gian, đo riêng độ nhạy theo độ dài cơn trên người mới ở hai lứa tuổi.
- **Không được nhận:** là bài đầu tiên cân cơn dài ngắn (LookAroundNet đã lấy mẫu cân bằng), đầu tiên tính theo cơn (EventNet, DANCE), hay đầu tiên thấy cơn ngắn khó (SzCORE).
