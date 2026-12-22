# Nhận xét bản thảo RAIDS 2027

21/12/2026 · Bản được đọc: Overleaf "RAIDS 2027 - DTDGC-SSFFN EEG Seizure Detection", trùng từng byte với `paper/` trong repo.

**Kết luận: chưa nộp được, cần sửa lớn. Điểm 5/10.** Phần kết quả vững và hầu hết số liệu khớp repo. Có 4 lỗi phải sửa trước khi nộp, trong đó 2 lỗi nằm ngay ở tóm tắt và tài liệu tham khảo.

Hạn nộp trên [trang CFP](https://raids.eai-conferences.org/2027/call-for-papers/) là 01/01/2027.

## 1. Lỗi nghiêm trọng (CRITICAL)

### C1. Tóm tắt và kết luận gán nhầm kết quả Helsinki

- **Câu trong bài (tóm tắt):** "Block-Reset Winsorized EWMA normalization [...] replicates on 79 neonatal Helsinki records (22.2% to 33.9% at 1 FA/h)". Kết luận viết tương tự, thêm "24.2% to 39.0%".
- **Sự thật (Bảng 9 của chính bài):** 33,9% và 39,0% là của **Causal-MAD**. W-EWMA (Block) chỉ đạt **28,9%** và **33,0%**.
- **Kiểm định tính thêm** (ghép cặp trên 46 hồ sơ có cơn, macro sensitivity, bootstrap 10.000 lần, Wilcoxon, chưa hiệu chỉnh nhiều phép so sánh):

| So với Raw | Mục tiêu | Δ (điểm %) | CI 95% | p | Tăng/giảm |
|---|---|---:|---|---:|---:|
| W-EWMA (Block) | 1 FA/h | +6,8 | −5,1 đến +18,5 | 0,104 | 20/6 |
| W-EWMA (Block) | 2 FA/h | +8,1 | −4,0 đến +19,9 | 0,068 | 21/7 |
| Causal-MAD | 1 FA/h | +12,8 | +1,6 đến +24,3 | 0,024 | 20/5 |
| Causal-MAD | 2 FA/h | +13,0 | +1,8 đến +24,1 | 0,016 | 22/6 |

Phương pháp được chọn trên CHB-MIT **không đạt ý nghĩa thống kê** khi chuyển sang Helsinki. Không dùng "generalizing consistently".

**Câu thay thế cho tóm tắt:**

> Finally, strictly causal, label-free Block-Reset Winsorized EWMA normalization (O(1) memory, zero look-ahead) raises mean pooled cross-patient sensitivity at a 1 FA/h target from 23.3% to 47.9% across five CHB-MIT architectures. On 79 neonatal Helsinki records the same normalizer gives a smaller, non-significant gain (22.2% to 28.9%), while a causal median/MAD variant reaches 33.9%.

Sửa cùng lỗi ở `07_conclusion.tex` và ở mục C4 trong checklist của `01_intro.tex`, để người viết phần mở đầu không chép lại.

### C2. Năm tài liệu tham khảo có thông tin không khớp DOI

Đối chiếu qua Crossref. DOI là thật nhưng tên bài hoặc tác giả ghi sai. Phản biện có thể coi đây là trích dẫn bịa. Trong đó `ye2025cprsca` và `yan2026graph` đang được trích ở mục 2.2.

| Khóa | Đang ghi | Đúng theo Crossref |
|---|---|---|
| `lian2026seizure` | Lian, Zheng; Wen, Hong. "ATSM-RAG: adaptive temporal state-space modeling for cross-patient seizure detection" | Lian, Jian; Wen, Rufeng. "Adaptive Temporal-Scale Mamba with Rhythm-Aware Gating for the Classification of Ictal, Interictal, and Normal EEG Segments", vol. 37, 2750039 |
| `tiwary2026seizure` | Tiwary, S. and others. "Channel-attention empirical mode decomposition..." | Tiwary, Hrishikesh; Bhavsar, Arnav; H., Muralikrishna. "Patient-independent EEG seizure detection using channel attention and dual-branch time–frequency features", vol. 38, 791 |
| `yan2026graph` | Yan, H. and others. "Graph-Transformer evaluation under overlapping random splits..." | Yan, Guanghui; Guo, Jincheng; Chang, Wenwen; Wang, Yajun; Ma, Yu. "Cross-Frequency Coupling-Enhanced Graph-Transformer Network for Epileptic EEG Classification" |
| `ye2025cprsca` | Ye, X. and others. "CPRSCA-ResNet: multi-scale channel-partitioned attention..." | Ye, Suhong; Chen, Guibin; Li, Gang; Shen, Xueqian. "CPRSCA-ResNet: a novel ResNet-based model with Channel-Partitioned Resolution Spatial-Channel Attention for EEG-based seizure detection", vol. 19, 1693079 |
| `ren2025cnnautoformer` | Ren, Y. and others, 2025 | Ren, Shuhao; Li, Haotian; Lu, Weisen; Liu, Guoyang; Zhong, Xiangwen; Li, Chuanyu; Cui, Haozhou; Li, Yi; Zhou, Weidong. "CNN-Autoformer: Automated EEG-based seizure detection and localization using hybrid deep learning", vol. 112, 108896, 2026 |

Lỗi nhỏ hơn:
- `gomez2020automatic`: tác giả đầu là **Catalina** Gómez, không phải Carlos; Le Van Quyen đứng trước Valderrama.
- `dan2025szcore`: thiếu tác giả **Benini** (đứng giữa Bernini và Beniczky).
- `stevenson2019helsinki`: nên trích thêm bài mô tả dữ liệu, *Scientific Data* 6, 2019, DOI 10.1038/sdata.2019.39.

`01_intro.tex` và `02_related.tex` đang ghi chú "all verified DOIs/URLs". Cần đọc lại từng bài trước khi mô tả nội dung của chúng, vì tên bài sai có thể kéo theo mô tả sai.

### C3. Còn 6 chỗ trống

Mục 1, 2.1, 2.2, 2.3, 4.1 và 4.2 chỉ có dòng placeholder. Ưu tiên 4.1 và 4.2: Mục 5 dùng các thuật ngữ CP, PS, FT60, collar, DTDGC-CC, DTDGC-Ctx5, MS-DTDGC mà chưa nơi nào định nghĩa. Người đọc hiện không hiểu được Bảng 3, 5 và 6.

### C4. DTDGC-Lite được giới thiệu là đóng góp, nhưng thất bại của nó chưa được báo cáo đủ

Tiêu đề và tóm tắt đặt "Lightweight Redesign" làm điểm nhấn. Số liệu trong repo cho thấy:

- Sau chuẩn hóa, DTDGC-Lite có độ nhạy CP **thấp nhất** trong 5 kiến trúc (41,8%), kém cả DTDGC gốc (48,1%). Mục 6.2 có nói, tóm tắt và kết luận thì không.
- Mục 6.1 chỉ kể ca thành công của DTDGC trên `chb05` (giữ 4,0/4 cơn). Cùng ca đó, **DTDGC-Lite rơi từ 4,0/4 xuống 0,3/4**; `chb09` rơi từ 3,0/3 xuống 0,7/3. Đã tính lại từ file xác suất: chb05 của Lite lần lượt là 0/4, 0/4, 1/4 ở seed 7, 11, 23.
- Ở CP, EEGNet có AUROC tương đương (84,2 so với 83,8) với **1.650 tham số**, ít hơn DTDGC-Lite khoảng 226 lần. Bài không có cột tham số cho baseline, nên phản biện sẽ hỏi ngay.

**Cách sửa:**
1. Thêm một câu vào 6.1 về `chb05` và `chb09` của DTDGC-Lite.
2. Thêm cột "Params" vào Bảng 5: DTDGC 1.414.821; DTDGC-CC 269.453; MS-DTDGC 1.518.113; DTDGC-Lite 372.745; EEGNet 1.650; DeepConvNet 275.577; TCN 150.978.
3. Thêm vào tóm tắt: DTDGC-Lite cải thiện AUROC nhưng không cải thiện độ nhạy ở mức báo động cố định.
4. Cân nhắc bỏ "Lightweight Redesign" khỏi tiêu đề. Bài mạnh nhất ở vai trò đánh giá lại cộng chuẩn hóa điểm số.

## 2. Lỗi lớn (MAJOR)

| # | Chỗ | Vấn đề | Cách sửa |
|---|---|---|---|
| M1 | Tóm tắt, 7: "doubles [...] across all five CHB-MIT architectures" | Chỉ trung bình là gấp đôi. Từng mô hình: DTDGC 2,24×; Lite **1,76×**; EEGNet **1,91×**; DeepConvNet 2,08×; TCN 2,33× | "more than doubles the five-architecture mean (1.8× to 2.3× per architecture)" |
| M2 | 5.1: "Every Helsinki axis scores 16–18 percentage points lower" | FT180 chênh 88,95 − 69,56 = **19,4** | "16–19 percentage points" |
| M3 | 6.1: "108 of 174 [...] undetected across every model" | Nhóm 13 lượt này **không có DTDGC-Lite**, và bài không định nghĩa "13-run pool". Tính lại: 15 lượt của 5 kiến trúc bỏ sót chung **103/174**; cả 19 lượt là **101/174** | Dùng 103/174 trên 15 lượt, khớp với Bảng 8 |
| M4 | 6.1: "among 90 seizures in six zero-hit patients [...] 22 crossed [...] zero survived smoothing" | Số này chỉ của MS-DTDGC seed 7, nhưng câu văn đọc như đúng cho mọi mô hình | Ghi rõ "for MS-DTDGC (seed 7)" |
| M5 | 6.2 (i): lớp Conv1d nhạy với lỗi kênh hơn, nên Lite kém | Dẫn chứng lấy từ DTDGC-CC seed 7, không phải Lite. Trung bình 3 seed ở CP khi mất 8 kênh: Lite **−5,4**, DTDGC **−5,6** điểm AUROC. Khi có motion: −5,5 so với −5,0. Lite chỉ kém rõ ở nhiễu Gaussian (−4,3 so với 0,0) | Bỏ lập luận mất kênh và motion, hoặc thay bằng số 3 seed của Lite. Viết "may contribute" |
| M6 | 5.1, 6.3: mất 8 kênh làm PS giảm 20,23 điểm | Đó là balanced accuracy ở ngưỡng 0,5. Cùng seed, AUROC chỉ giảm **5,6** (trung bình 3 seed 3,1). Phần lớn là lệch ngưỡng, không phải mất khả năng phân biệt | Báo cáo cả hai. Điểm này còn củng cố luận điểm lệch thang điểm của bài |
| M7 | 3.2: các phép thử rò rỉ | Cách chia rò rỉ nhất cho DTDGC 75,6% (5 lớp), còn kém 97,87% của Ma et al. khoảng 22 điểm. Bài chưa nói ra | Thêm: "Even the most permissive split leaves a 22-point gap to the published 5-class figure, so overlap alone does not explain it" |
| M8 | 4.3, 5.4 | W-EWMA (Block) được chọn vì tốt nhất trên chính tập test. Các giá trị τ=900, W=1800, c=3, ε=0,5 không có giải thích hay phân tích độ nhạy | Nói rõ là chọn hậu nghiệm và cả 4 biến thể đều tăng (41,0–47,9%). Thêm một bảng nhỏ đổi τ và c |
| M9 | Bảng 7, cột AP | AP dùng xác suất float32 bị bão hòa. Với logit, AP của DTDGC là 16,22 / 17,29, không phải 12,65 / 13,54 | Dùng logit cho mọi mô hình, hoặc ghi chú rõ |
| M10 | 5.4 | Chuẩn hóa làm FA/h trung vị theo ca **tăng** từ 0,02–0,09 lên 0,44–0,77, và Event-F1 theo người không đổi có ý nghĩa. Hiện chỉ nói ở 6.1 | Đưa một câu vào 5.4, ngay sau con số 47,9% |
| M11 | Bảng 5 và 6 | In đậm sai: PS 93,3 của MS-DTDGC cao hơn 93,1; DeepConvNet cũng 93,1. CP ở 1 FA/h: MS-DTDGC 25,9 cao hơn 25,3. Các cột FT không in đậm. Phần 2 FA/h thiếu DTDGC-Ctx5 và MS-DTDGC | Ghi quy tắc "đậm = tốt nhất trong các mô hình đủ 3 seed" và áp dụng đều; thêm 2 hàng thiếu |
| M12 | 5.2: "trails DeepConvNet (65.5%) and EEGNet (57.9%)" | Bỏ sót TCN (48,9%) và DTDGC-CC (54,6%), cũng cao hơn 42,1% | Liệt kê đủ |
| M13 | Acknowledgements | CFP yêu cầu khai báo việc dùng LLM nếu vượt quá sửa câu chữ. Hiện chỉ ghi "Omitted" | Thêm câu khai báo, vẫn giữ ẩn danh |

## 3. Lỗi nhỏ (MINOR)

- **6.1:** "multiply fivefold (2.0 to 12.3/60)" thực ra là hơn 6 lần.
- **5.2:** "seed-7/11 ablations for DTDGC-CC, DTDGC-Ctx5, and MS-DTDGC". Chỉ DTDGC-CC có seed 11; hai bản kia chỉ có seed 7.
- **Tóm tắt:** "accuracies above 98–99%" không đúng với 5 lớp (97,87%). Viết "97.9–99.4%".
- **Bảng 3 và Bảng 6:** cùng DTDGC seed 7, FT180 ở 1 FA/h là 51,5% trong lượt cũ và 52,1% trong lượt dùng để tính Bảng 6 (chênh đúng một cơn). Nên dùng một nguồn.
- **Bảng 1:** SD là độ lệch chuẩn tổng thể (chia n). Ghi rõ, hoặc đổi sang chia n−1 (ví dụ 16,56 thành 16,92).
- **5.4:** bỏ câu "Raw Logit reproduces Table 7 [...] 0.0000 pp". Đây là kiểm tra nội bộ, không phải kết quả.
- **5.4, Helsinki:** có thể thêm đối chứng đã chạy: Raw dùng log-odds bị kẹp vẫn cho đúng 22,2% / 1,02 và 24,2% / 1,91. Phép kẹp không tạo ra mức tăng.
- **3.1, đoạn cuối:** dài hơn 10 dòng và chứa 4 ý. Tách thành hai đoạn (CHB-MIT và Helsinki).
- **Hình 3b:** nhãn "+14.8" chạm chú giải. **Hình 1b:** nhãn "60 s" sát mép phải.
- **LaTeX:** biên dịch không lỗi. Hai cảnh báo tràn dòng đều nằm ở placeholder.

## 4. Phần đã kiểm chứng là đúng

| Nội dung | Cách kiểm |
|---|---|
| Bảng 1, hai hàng recording-disjoint: accuracy của cả 3 bài toán; 67/72 lượt có loss > 1 | Tính lại từ 144 file JSON |
| Mục 3.1, recall theo lớp: 72% ictal, 22–26% tiền cơn, 36% nền | Tính lại từ 24 file JSON 5 lớp (một lớp tiền cơn chỉ có ở 22 ca) |
| Bảng 2 và số của Hình 1 | Khớp `results/02_leakage_probes/chb01_08/summary.md` |
| Bảng 3 đến 7 | Khớp bảng nguồn trong `results/` |
| Bảng 8: W-EWMA (Block) của DTDGC (48,1%) và DTDGC-Lite (41,8%) | Tính lại từ logit, 6 lượt |
| Bảng 9: Raw, W-EWMA (Block), Causal-MAD | Tính lại từ xác suất |
| Bộ chuẩn hóa chỉ dùng quá khứ; công thức (1) đến (3) đúng với code | Đọc `src/causal_norm.py` |
| 689,2 giờ nền, 10.129 giây ictal, 0,41%, giảm 73,65% tham số | Tính tay |

Chưa kiểm lại từ nhãn gốc: 198 cơn CHB-MIT và số cơn theo từng chuyên gia của `eeg21`, `eeg46`, `eeg51`.

## 5. Thứ tự sửa

1. C1 và M1, M2: sửa câu chữ ở tóm tắt, 5.1, kết luận và checklist mở đầu.
2. C2: sửa `refs.bib`.
3. C3: các thành viên điền 4.1 và 4.2 trước, rồi 1 và 2, dựa trên checklist đã sửa.
4. C4, M3 đến M7, M10: sửa Mục 5 và 6.
5. M8, M9, M11: cập nhật bảng.
6. M13 và các lỗi nhỏ.

**Độ dài:** bản hiện tại 13 trang, tính cả tài liệu tham khảo. Mức cho bài đầy đủ đã ghi nhận ngày 15/12 là 12–22 trang, không tính tài liệu tham khảo. Còn đủ chỗ cho các phần thiếu.

**Quét văn phong:** đã quét toàn bộ 8 file `.tex` bằng `scripts/audit_paper_draft.py`: không có gạch ngang dài, không có từ trong danh sách cấm, mọi `\cite` và `\ref` đều trỏ đúng. Script không kiểm được nội dung tài liệu tham khảo, nên không phát hiện C2.
