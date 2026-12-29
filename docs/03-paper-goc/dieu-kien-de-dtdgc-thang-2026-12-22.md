# DTDGC cần gì để thắng baseline?

22/12/2026 · Bổ sung cho [đối chiếu kiến trúc](../01-tai-lieu-lien-quan/doi-chieu-kien-truc-va-huong-cai-tien-2026-12-22.md).

## Số liệu của ta

DTDGC trừ từng baseline, độ nhạy theo người, 1 báo giả/giờ, W-EWMA, trung bình 3 seed. Kiểm định Wilcoxon theo người, chưa hiệu chỉnh nhiều phép so.

| Thiết lập | DeepConvNet | EEGNet | TCN | Lite |
|---|---:|---:|---:|---:|
| PS | −8,8 (p=0,050) | −2,3 | +0,9 | +2,0 |
| FT60 | −2,7 | +0,1 | +0,1 | +4,7 |
| FT300 | −1,6 (p=1,0) | +3,2 | −1,1 | **+11,9 (p=0,010)** |

- FT300 là nơi DTDGC cạnh tranh nhất, nhưng không hơn baseline nào có ý nghĩa.
- Cộng điểm DTDGC với DeepConvNet ở FT300: 72,1% và 67,9% số cơn (seed 7, 11), so với khoảng 74% và 72% của riêng DeepConvNet. Chưa thấy DTDGC bổ sung thông tin.

## Bài đọc thêm

| Bài | Cách chia | Điều rút ra |
|---|---|---|
| [Tang et al., 2104.08336](https://arxiv.org/abs/2104.08336) | TUSZ, tách bệnh nhân, 5 seed | Đồ thị không tiền huấn luyện: 0,812–0,824 (12 s), CNN 0,812. Có tự giám sát: 0,861–0,866. Ở 60 s: 0,793–0,804 → 0,850–0,875, CNN 0,796 |
| [MOSAIC, 2611.09496](https://arxiv.org/abs/2611.09496) | iEEG, bỏ riêng từng người, 5 seed | Ma trận kề học được mà không ổn định hóa không hơn đồ thị đều. Bỏ bộ mã hóa thời gian giảm nhiều nhất: κ 51,1 → 31,2 |
| [HyBrain, 2609.37730](https://arxiv.org/abs/2609.37730) | Theo EvoBrain; bài không tả cách chia CHB-MIT | Bỏ khối siêu cạnh trên TUSZ: 0,899 → 0,888 (12 s), 0,908 → 0,866 (60 s) (từ bản tóm lược) |
| [GT-STAFG](https://www.mdpi.com/2673-2688/6/6/120) | CHB-MIT, 24 fold, chb01 và chb21 tách riêng, 5 seed | AUROC 0,921 so với BIOT 0,924. Không có EEGNet hay CNN thường, không có bản bỏ đồ thị |
| [EpiSMART, 2509.13974](https://arxiv.org/abs/2509.13974) | Học trước từ 23 người, thích nghi bằng 1 giờ đầu rồi cập nhật dần | F1 theo cơn 48,4 → 69,7; báo giả 7,07 → 1,65 mỗi ngày. Gần thiết lập FT của ta |
| [TCN theo cụm, ICPR 2026](https://icpr2026orgteam.github.io/WSpapers/pdfs/paper_0012.pdf) | Cửa sổ cân bằng, support và query lấy từ cùng tập giữ lại | F1 0,711 → 0,822 sau tinh chỉnh; không tách theo thời gian |
| [Johny, 2611.26929](https://arxiv.org/abs/2611.26929) | Kiểm toán cách chia, gộp chb01 và chb21 | Mức tăng công bố khoảng 30–36 điểm gần như biến mất khi chạy lại. Rất gần tinh thần phần kiểm toán của ta, cần trích |
| [Ali et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11286169/) | CHB-MIT liên tục, tách người | Chia ngẫu nhiên 91,9% xuống 66,8% khi tách người (độ nhạy đoạn); 75,3% số cơn, 4,79 báo giả/giờ |

Chưa đọc được toàn văn: Gomez 2020 (có mô hình học từ cơn đầu), KAN few-shot 2026, Neural Computing and Applications 2026, DSTGNN 2025.

## Kết quả log biên độ (seed 7, đủ 6 ca)

| | AUROC cũ → log | Độ nhạy tại 0,1% nền, cũ → log |
|---|---:|---:|
| PS | 95,3 → 94,6 | 36,8 → 37,1 |
| CP | 92,1 → 89,0 | 27,5 → 28,0 |

Không đạt điều kiện đã đặt. Dừng hướng này.
