# DTDGC-SSFFN: tài liệu nghiên cứu

**Mục tiêu (chốt 28/12/2026):** đề xuất một **kiến trúc cải tiến dựa trên DTDGC-SSFFN**, gửi tạp chí (chưa chọn tạp chí). Phần đánh giá sạch trên EEG liên tục là cách kiểm chứng kiến trúc, không còn là đóng góp chính.

Docs, code và kết quả chia theo cùng ba nhóm:

| Nhóm | Là gì | Docs | Code | Kết quả |
|---|---|---|---|---|
| **Paper gốc** | DTDGC-SSFFN cài lại, làm nền so sánh | [03-paper-goc](03-paper-goc/) | [src/original](../src/original/) | [results/original](../results/original/) |
| **Lite** | Bản gọn giữ khung paper gốc | [04-lite](04-lite/) | [src/lite](../src/lite/) | [results/lite](../results/lite/) |
| **Mạng phổ** | Chỉ giữ nhánh phổ, có thể thêm khối nền bệnh nhân | [05-mang-pho](05-mang-pho/) | [src/spectral](../src/spectral/), [scripts/spectral](../scripts/spectral/) | [results/spectral](../results/spectral/) |

## Kiến trúc cải tiến đang ở đâu (người mới, 28/12/2026)

- **Lite:** nhẹ hơn bản gốc khoảng 4 lần, nhưng S trên CHB-MIT thấp hơn (60,5 so với 70,7).
- **Mạng phổ không nền:** 9.657 tham số. Ngang EEGNet của benchmark trên CHB-MIT, hơn trên Helsinki và Siena, nhưng hai mạng được train khác cách.
- **Khối nền bệnh nhân:** giúp trên CHB-MIT, có hại cho mạng phổ trên Helsinki, không giúp trên Siena.
- **Chưa có bản nào thắng chắc mọi baseline.** Helsinki và Siena đã xem kết quả, nên xác nhận cuối cần một bộ dữ liệu chưa xem.

S là độ nhạy trung bình ở 0,5, 1 và 2 báo giả/giờ. Xem [tiến độ hiện tại](00-tien-do/tien-do-hien-tai.md) và [mục lục kết quả](../results/README.md).

## 00 · Tiến độ

- [Tiến độ hiện tại](00-tien-do/tien-do-hien-tai.md): kết quả chính, phần còn thiếu và việc tiếp theo.

## 01 · Tài liệu liên quan

- [Rà soát bài phát hiện cơn 2025–2026](01-tai-lieu-lien-quan/ra-soat-bai-phat-hien-con-2026-12-27.md): kiến trúc, cách đánh giá, bảng tháo khối và các bài cần tải tay.
- [Đối chiếu kiến trúc và hướng cải tiến](01-tai-lieu-lien-quan/doi-chieu-kien-truc-va-huong-cai-tien-2026-12-22.md): các bài 2024–2026 và điểm trùng với ta.
- [Ai đã chuẩn hóa điểm số](01-tai-lieu-lien-quan/ra-soat-chuan-hoa-diem-so-2026-12-21.md): nguồn gốc ý tưởng W-EWMA.
- [Đối chiếu 10 nghiên cứu EEG](01-tai-lieu-lien-quan/doi-chieu-10-nghien-cuu-eeg.md): kiến trúc, cách chia, đơn vị chấm.
- [Đánh giá CP và học kênh EEG](01-tai-lieu-lien-quan/danh-gia-cp-va-hoc-kenh-eeg.md): SzCORE, chín nghiên cứu và điều kiện cách ly người đích.

## 02 · Benchmark liên tục

- [Chia tập và kiểm tra kết quả](02-benchmark/chia-du-lieu-va-kiem-tra-output.md): CP, PS, FT, cache và điều kiện ghép ca.
- [Hiệu chỉnh ngưỡng và tính FA/h](02-benchmark/hieu-chinh-nguong-fa.md): cách đếm cảnh báo và giới hạn độc lập.
- [Đối chứng First/Multi](02-benchmark/cp-first-vs-multi.md): giữ cùng số mẫu để đo tác dụng của nhiều cơn nguồn.
- [Helsinki: baseline và cách kiểm định](02-benchmark/helsinki-baseline-va-thong-ke-2026-12-22.md): quy tắc viết trước khi có kết quả.

## 03 · Paper gốc

- [Phân tích từng khối DTDGC-SSFFN](03-paper-goc/phan-tich-kien-truc-dtdgc.md): vì sao thắng khi chia rò rỉ và thua khi chia sạch.
- [DTDGC cần gì để thắng](03-paper-goc/dieu-kien-de-dtdgc-thang-2026-12-22.md): so từng thiết lập và các bài đồ thị liên quan.
- [Bỏ đồ thị và đường tắt 1 giây, 23/12](03-paper-goc/thu-nghiem-bo-do-thi-va-duong-tat-2026-12-23.md): phần đường tắt thuộc Lite.
- [Kết quả tái lập 24 ca CHB-MIT](03-paper-goc/ket-qua-tai-lap-chb24.md) · [Kiểm tra rò rỉ trên 8 ca](../results/original/leakage_probes/chb01_08/summary.md)
- [Câu hỏi gửi tác giả](03-paper-goc/cau-hoi-gui-tac-gia.md) · [Phản hồi và cách áp dụng](03-paper-goc/phan-hoi-tac-gia.md) · [Ma trận nhầm lẫn tác giả gửi](03-paper-goc/ma-tran-nham-lan-tac-gia.png)
- [Kiểm kê nhãn CHB-MIT và Helsinki](03-paper-goc/kiem-ke-nhan-chb-va-helsinki.md)

## 04 · Lite

- [Mổ xẻ từng khối của DTDGC và Lite](04-lite/mo-xe-tung-khoi-2026-12-23.md)
- [Thiết kế cải tiến](04-lite/thiet-ke-cai-tien-kien-truc-2026-12-26.md): giữ, bỏ, đổi từng khối và điều kiện dừng.
- [Chọn nền khó, 22/12](04-lite/thu-nghiem-nen-kho-2026-12-22.md)
- [Phản biện về cách chia và V1](04-lite/phan-bien-protocol-va-v1.md): V1 là tên cũ của MS-DTDGC và Lite.

## 05 · Mạng phổ

- [**Kiến trúc mạng phổ**](05-mang-pho/kien-truc-mang-pho.md): từng bước, tham số, so với paper gốc và Lite.

Các thử nghiệm, quy tắc viết trước khi có số:

- [Thử từng khối của paper gốc và ghép mạng phổ, 27/12](05-mang-pho/thu-nghiem-tung-khoi-2026-12-27.md)
- [Trộn kênh: đồ thị động, attention, 28/12](05-mang-pho/thu-nghiem-tron-kenh-2026-12-28.md)
- [Làm sạch nền bệnh nhân, 28/12](05-mang-pho/thu-nghiem-lam-sach-nen-2026-12-28.md)
- [Khối nền trên Helsinki, 28/12](05-mang-pho/thu-nghiem-helsinki-khoi-nen-2026-12-28.md)
- [Lượng nhãn, 28/12](05-mang-pho/thu-nghiem-luong-nhan-2026-12-28.md)
- [Bộ thứ ba: Siena, 28/12](05-mang-pho/thu-nghiem-siena-2026-12-28.md)
- [Cửa sổ dài và độ nhịp, 28/12](05-mang-pho/thu-nghiem-cua-so-dai-2026-12-28.md)

## 06 · Thử nghiệm chung cho nhiều mạng

- [Foundation model và ngữ cảnh dài, 26/12](06-thu-nghiem-chung/thu-nghiem-foundation-model-2026-12-26.md)
- [Căn chỉnh Euclid theo người, 23/12](06-thu-nghiem-chung/thu-nghiem-can-chinh-euclid-2026-12-23.md)

## 07 · Bản thảo

Bản thảo hiện tại còn viết theo hướng đánh giá lại, chưa đổi theo mục tiêu mới.

- [Nhận xét của GVHD, 26/12](07-ban-thao/nhan-xet-gvhd-2026-12-26.docx)
- [Review toàn bài, 24/12](07-ban-thao/review-toan-bai-2026-12-24.md) · [Góp ý mục 4.1 và 4.2](07-ban-thao/gop-y-method-4-1-4-2-2026-12-23.md)
- Đề xuất: [abstract](07-ban-thao/abstract-de-xuat-2026-12-24.tex) · [tài liệu tham khảo](07-ban-thao/refs-de-xuat-2026-12-23.bib)

## 99 · Lưu trữ

Các bản sau ghi lại quyết định tại thời điểm viết và còn dùng tên cũ. Khi có khác biệt, theo mục 02.

- [Nhật ký đến ngày 18/12/2026](99-luu-tru/nhat-ky-nghien-cuu-den-18-12-2026.md)
- [Nhật ký benchmark 76 cơn và các đợt ablation](99-luu-tru/nhat-ky-benchmark-76-con-va-ablation.md)
- [Đánh giá đóng góp trước ablation](99-luu-tru/danh-gia-dong-gop-truoc-ablation.md)
- [Tiến độ và kết quả CP, 20/12](99-luu-tru/tien-do-cp-2026-12-20.md)
- [Rà soát giọng văn, 23/12](99-luu-tru/ra-soat-giong-van-2026-12-23.md): so giọng văn với các bài cùng loại.
- [Thử nghiệm đầu tiên trên chb01](99-luu-tru/p1-thu-nghiem-nhi-phan-chb01.md)

## Code

| Đường dẫn | Nội dung |
|---|---|
| `src/original/` | **Paper gốc:** `model.py` (lớp `DTDGC`), `spectral_graph.py`, `reproduction/` |
| `src/lite/` | **Lite và các bản trung gian:** `blocks.py`, `spectral_graph.py`, `model.py` |
| `src/spectral/` | **Mạng phổ:** `bands.py` (10 dải tần), `model.py` (lớp `SpectralNet`) |
| `src/baselines.py` | EEGNet, DeepConvNet, TCN |
| `src/models.py` | Gom tên các mạng cho benchmark |
| `src/paths.py` | Tìm thư mục kết quả theo tên lượt chạy |
| `src/benchmark/` | Benchmark liên tục, hiệu chỉnh ngưỡng, W-EWMA |
| `scripts/original/leakage_probes/` | Kiểm tra rò rỉ |
| `scripts/lite/` | So các bản từ DTDGC tới Lite |
| `scripts/spectral/` | Các thử nghiệm ngày 27 và 28/12 |
| `scripts/score_context/` | Foundation model, ngữ cảnh trên điểm số |
| `scripts/benchmark/`, `scripts/cp_sampling/`, `scripts/causal_norm/`, `scripts/paper/` | Dùng chung cho mọi mạng |

Lớp `DTDGCSSFFN` trong `src/lite/model.py` kế thừa `DTDGC` và thêm các tùy chọn của Lite. Để tùy chọn mặc định thì nó cho đúng mạng gốc, nên lệnh chạy benchmark không đổi.
