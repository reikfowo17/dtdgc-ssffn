# Rà soát bản thảo RAIDS 2027, lần 2: giọng văn và độ chắc của kết luận

23/12/2026 · Bản được đọc: Overleaf lúc 01:00. Chưa sửa gì trên Overleaf hay trong `paper/`.

**Kết luận: chưa nộp được.** Introduction mới viết tốt và đúng giọng nhất trong bài. Tám tệp còn lại chưa đổi so với 21/12, nên 4 lỗi nghiêm trọng và 13 lỗi lớn trong bản nhận xét trước (21/12, đã xóa) vẫn còn. Vấn đề giọng văn chính: câu nhồi quá nhiều số và động từ mạnh hơn bằng chứng.

## 1. Việc phải sửa trước (theo thứ tự)

| # | Mức | Chỗ | Vấn đề | Cách sửa |
|---|---|---|---|---|
| 1 | CRITICAL | Tóm tắt, Kết luận | Viết W-EWMA đạt 33,9% trên Helsinki. Số đó là của Causal-MAD; W-EWMA đạt 28,9%. Introduction mới đã viết đúng, nên bài đang tự mâu thuẫn | Dùng bản viết lại ở mục 4 |
| 2 | CRITICAL | `refs.bib` | 5 tài liệu sai tên bài hoặc tác giả; 3 tài liệu Introduction trích nhưng không có, PDF hiện dấu "?" | Dùng [refs-de-xuat-2026-12-23.bib](../07-ban-thao/refs-de-xuat-2026-12-23.bib), đã lấy theo Crossref và arXiv |
| 3 | CRITICAL | 2.1–2.3, 4.1, 4.2 | Còn là dòng giữ chỗ | Viết 4.1 và 4.2 trước, vì Mục 5 dùng các thuật ngữ chưa được định nghĩa |
| 4 | MAJOR | Tiêu đề, 4.1, 7: "Leakage-Free" | Mục 6.3 tự nhận: mô hình nguồn ở lượt khác có thể đã thấy đoạn đầu của bệnh nhân đích khi chọn ngưỡng. Phản biện sẽ dùng chính câu này để bác tiêu đề | Đổi thành "chronologically separated" hoặc "patient-separated" |
| 5 | MAJOR | 5.2, 5.3, 5.4 | Khoảng tin cậy bootstrap trên 23 người bị hẹp | Dùng khoảng t (mục 3) |
| 6 | MAJOR | 5.4, 6.1 | Chưa nói W-EWMA (Block) được chọn sau khi xem kết quả test; FA/h trung vị theo ca tăng từ 0,02–0,09 lên 0,44–0,77 chỉ nằm ở 6.1 | Đưa cả hai vào 5.4 |
| 7 | MAJOR | 4.3 | Trình bày chuẩn hóa như ý mới. Introduction thì ghi công Temko 2013 | Trích Temko ở 4.3 và nói rõ phần ta thêm: chia cho độ phân tán, cắt 3σ, đặt lại theo khối ghi |
| 8 | MAJOR | 5.1: "clinical robustness", "clinical corruptions" | Các nhiễu là nhiễu tổng hợp | "Synthetic corruptions" |
| 9 | MAJOR | Acknowledgements | [Trang gọi bài](https://raids.eai-conferences.org/2027/call-for-papers/) yêu cầu khai báo dùng LLM nếu vượt quá sửa câu chữ | Thêm câu khai báo, vẫn ẩn danh |

## 2. So giọng văn với các bài cùng loại

Đã đọc: [Brookshire 2024](https://www.frontiersin.org/journals/neuroscience/articles/10.3389/fnins.2024.1373515/full), [SzCORE](https://arxiv.org/abs/2402.13005), [Johny 2026](https://arxiv.org/abs/2611.26929), [Tang 2022](https://arxiv.org/abs/2104.08336), [HyBrain](https://arxiv.org/abs/2609.37730), [EpiSMART](https://arxiv.org/abs/2509.13974), [GT-STAFG](https://www.mdpi.com/2673-2688/6/6/120), [MOSAIC](https://arxiv.org/abs/2611.09496), và ba bài kiểm chứng ngoài EEG: [Musgrave 2020](https://arxiv.org/abs/2003.08505), [Kapoor 2022](https://arxiv.org/abs/2207.07048), [Ferrari Dacrema 2019](https://arxiv.org/abs/1907.06902).

Giới hạn: chỉ MOSAIC và Musgrave được đọc trọn. Các bài khác đọc nguyên văn tóm tắt, mở đầu và phần lớn phương pháp; phần kết quả và hạn chế chủ yếu qua bản tóm lược. Ali 2024 không mở được. Số đếm của các bài là ước lượng.

| Điểm so | Các bài tham khảo | Bài ta | Nên làm |
|---|---|---|---|
| Số trong tóm tắt | 0 (Brookshire, SzCORE, HyBrain, MOSAIC) đến 6 (Tang, GT-STAFG); Johny khoảng 25 | **36** trong 7 câu | Khoảng 10 |
| Số mỗi câu ở phần kết quả | Tang: 1–4 | Trung bình **5,4**; 20/32 câu có từ 5 số trở lên | Tối đa 3; phần còn lại để bảng lo |
| Câu dài nhất | Trung bình 25–37 từ | Trung bình 26–38, nhưng có câu **86 từ** (6.2) và 67 từ (3) | Tách câu trên 40 từ |
| Danh sách đóng góp | 3–4 ý, mỗi ý 25–80 từ (Tang, HyBrain, EpiSMART, GT-STAFG) | 2 ý, khoảng **125 và 195 từ** | 3 ý, mỗi ý 40–60 từ |
| Nói về bài bị kiểm chứng | Johny giới hạn vào "cấu hình đã thử"; Musgrave và Ferrari tả thủ tục, không đoán ý định | 3.1 khá tốt; câu cuối 3.1 và 3.2 hơi mạnh | Thêm phạm vi: "in our implementation", "on these eight cases" |
| Kết quả không có ý nghĩa thống kê | Johny viết "unresolved"; MOSAIC nói thẳng thành phần không giúp ích | "trends higher", "matches EEGNet" | "No difference was detected" kèm khoảng tin cậy |
| Mở đoạn kết quả | Tang mở bằng phát hiện; MOSAIC mở bằng "Table 1 summarizes" | Hầu hết mở bằng "Table X reports" | Câu đầu nêu phát hiện, bảng để trong ngoặc |

## 3. Kiểm định tính lại

Khoảng t trên 23 người, trung bình 3 seed, Wilcoxon, Holm trong nhóm 5 thiết lập. Tính lại từ kết quả gốc.

**AUROC, DTDGC-Lite trừ mô hình khác (điểm %):**

| So với | PS | CP | FT60 | FT180 | FT300 |
|---|---|---|---|---|---|
| DTDGC | +4,8 [2,7; 6,8] ✔ | +4,3 [2,6; 6,1] ✔ | +3,0 [1,3; 4,7] ✔ | +2,6 [0,9; 4,3] ✔ | +3,0 [1,6; 4,5] ✔ |
| EEGNet | +1,7 [0,4; 2,9] ✔ | −0,3 [−3,1; 2,5] | +3,1 [−0,1; 6,4] * | +3,3 [−1,6; 8,2] | +3,4 [−1,6; 8,3] |
| DeepConvNet | −0,1 [−1,7; 1,5] | +2,4 [−1,2; 6,1] | +1,7 [−0,2; 3,6] | +0,7 [−0,9; 2,3] | +0,9 [−0,7; 2,6] |
| TCN | +5,0 [3,3; 6,8] ✔ | +0,3 [−2,0; 2,5] | +1,0 [−0,4; 2,4] | +0,9 [−0,4; 2,2] | +1,1 [−0,0; 2,2] |

✔ khoảng t không chứa 0 và Holm p < 0,05. * Holm p = 0,017 nhưng khoảng t chứa 0, nên viết dè dặt.

- **Giữ được:** DTDGC-Lite hơn DTDGC về AUROC trên cả 5 thiết lập (Holm p ≤ 0,002).
- **Phải nói thêm:** không phát hiện khác biệt giữa DTDGC-Lite và DeepConvNet ở thiết lập nào. Bài hiện không nhắc điều này.

**Cột ΔCP của Bảng 5, thay bootstrap bằng khoảng t:** DTDGC-CC −0,2 [−3,0; 2,6]; Ctx5 +1,5 [−1,3; 4,3]; MS-DTDGC +3,1 [0,5; 5,7]; Lite +4,3 [2,6; 6,1]; EEGNet +4,6 [1,5; 7,8]; DeepConvNet +1,9 [−1,8; 5,6]; TCN +4,1 [1,5; 6,6]. Không kết luận nào đổi.

**Helsinki, CP, độ nhạy theo người so với Raw (46 hồ sơ có cơn, chưa hiệu chỉnh nhiều phép so sánh):**

| Phương pháp | 1 FA/h | 2 FA/h |
|---|---|---|
| W-EWMA (Block) | +6,8 [−5,6; 19,1], p = 0,104 | +8,1 [−4,1; 20,2], p = 0,068 |
| Causal-MAD | +12,8 [0,9; 24,7], p = 0,024 | +13,0 [1,4; 24,6], p = 0,016 |

Causal-MAD chỉ được thấy là tốt nhất sau khi xem kết quả Helsinki, và mức tăng 1 FA/h giảm còn +8,0 (p = 0,10) khi dùng lưới ngưỡng mịn. Vì vậy chỉ nên viết là kết quả thăm dò.

**Bảng 8 (CHB-MIT, CP, độ nhạy theo người, W-EWMA (Block) trừ Raw):**

| Mô hình | Gộp, 1 FA/h | Chênh lệch, 1 FA/h | Tăng/giảm | Chênh lệch, 2 FA/h |
|---|---|---|---:|---|
| DTDGC | 21,5 → 48,1 | +25,6 [13,4; 37,9] | 16/0 | +19,8 [8,2; 31,3] |
| DTDGC-Lite | 23,8 → 41,8 | +17,9 [0,4; 35,4] | 17/4 | +19,2 [2,5; 36,0] |
| EEGNet | 24,5 → 46,7 | +22,3 [9,3; 35,4] | 12/0 | +18,2 [7,8; 28,6] |
| DeepConvNet | 25,3 → 52,7 | +22,2 [9,6; 34,8] | 12/0 | +22,6 [9,3; 35,9] |
| TCN | 21,5 → 50,0 | +32,3 [16,8; 47,7] | 16/0 | +21,5 [8,4; 34,6] |

Cả 5 mức tăng còn ý nghĩa sau Holm (p lớn nhất 0,017). Đây là kết quả chắc nhất của bài. Riêng DTDGC-Lite có cận dưới chỉ 0,4 điểm.

## 4. Đoạn viết lại đề xuất

### Tóm tắt

> Graph-based EEG seizure detectors report accuracies of 97.9–99.4% on segmented patient-specific data, but it is unclear how such results transfer to continuous recordings and unseen patients. We examine this question for DTDGC-SSFFN, a recent dual-topology graph network. With an independent implementation on all 24 CHB-MIT cases, we did not reach the published accuracy under chronological or recording-disjoint splits; five-class accuracy was 36.5%, compared with the reported 97.9%. Controlled probes on eight cases show that overlapping segment-level splits raise five-class accuracy for every classifier tested, including a nearest-neighbour baseline. We then compare DTDGC-SSFFN, a lighter variant (DTDGC-Lite), and three standard networks on continuous recordings in patient-specific, cross-patient, and fine-tuning settings. DTDGC-Lite uses 74% fewer parameters and improves window-level AUROC over DTDGC-SSFFN in all five settings, but this gain does not consistently carry over to event-level sensitivity. At a target of one false alarm per hour, the five networks detect only 21.5–25.3% of seizures in unseen patients. Causal, label-free normalization of the output scores raises the mean from 23.3% to 47.9%, although it also spreads false alarms to patients who previously had few. On 79 neonatal recordings from Helsinki, the same method gives a smaller and statistically unresolved gain. These results suggest that differences in score scale between patients, and not only window-level ranking, limit continuous cross-patient detection.

### Đóng góp (Introduction)

> 1. **Independent re-evaluation.** We reimplement DTDGC-SSFFN, test it on all 24 CHB-MIT cases under chronological and recording-disjoint splits, and measure how overlapping windows and temporal proximity affect segmented accuracy, using class-matched random removal as a control (Section 3).
> 2. **Continuous benchmark.** We compare five networks over three seeds in five patient-specific, cross-patient, and fine-tuning settings, and report event-level sensitivity at calibrated false-alarm targets. A matched control tests whether drawing the same number of labels from several source seizures helps unseen patients (Sections 4 and 5).
> 3. **Lightweight variant and score normalization.** We introduce DTDGC-Lite, which improves window-level AUROC over DTDGC-SSFFN with 74% fewer parameters, and we measure how far causal, label-free score normalization, building on earlier background-adaptation work, reduces missed seizures in unseen patients (Sections 4 and 5).

### Mục 5.2, đoạn sau Bảng 5

> DTDGC-Lite improves window-level AUROC over DTDGC-SSFFN in all five settings, by 2.6 to 4.8 points (Holm-adjusted p ≤ 0.002). Its advantage over the other networks is less general. It exceeds EEGNet and TCN in the patient-specific setting, whereas no difference from DeepConvNet was detected in any setting. For unseen patients, DTDGC-Lite and EEGNet are not distinguishable (−0.3 points, 95% CI −3.1 to 2.5), although EEGNet has only 1,650 parameters.

### Mục 5.4, đoạn chính

> Normalization raises cross-patient sensitivity for all five networks. With W-EWMA (Block), mean pooled sensitivity at the 1 FA/h target increases from 23.3% to 47.9%, while the observed false-alarm rate falls from 1.22 to 0.96 per hour (Table 8). The relative gain ranges from 1.8 to 2.3 times across networks and is smallest for DTDGC-Lite. The gain has a cost: the median false-alarm rate per case rises from 0.02–0.09 to 0.44–0.77 per hour, because alarms are no longer concentrated in a few patients. We selected W-EWMA (Block) after comparing four normalizers on these test recordings, so its margin over the others should be read as exploratory; all four improved mean sensitivity (41.0–47.9%).

### Mục 5.4, đoạn Helsinki

> The direction of the effect is the same on Helsinki, but the evidence is weaker. W-EWMA (Block) raises pooled sensitivity from 22.2% to 28.9%, and the paired per-record gain is not resolved (6.8 points, 95% CI −5.6 to 19.1). The median/MAD variant reaches 33.9%. Because it was identified as the best variant on the same recordings, and only one network and one seed were tested, we treat this result as exploratory.

### Kết luận

> We re-evaluated DTDGC-SSFFN on continuous EEG from CHB-MIT and Helsinki. Our implementation did not reach the published segmented accuracy under chronological or recording-disjoint splits, and overlapping segment-level splits raised five-class accuracy for every classifier tested. DTDGC-Lite improved window-level AUROC over DTDGC-SSFFN with 74% fewer parameters, but higher AUROC did not consistently yield more detected seizures at a fixed false-alarm target. For unseen CHB-MIT patients, causal score normalization had a larger effect on sensitivity than the choice among the five networks. Its benefit on neonatal recordings remains unresolved. Nested patient-level calibration and evaluation of several networks on Helsinki are the next steps needed to test these findings.

Câu "larger effect than the choice among the five networks" dựa trên: chuẩn hóa thêm 24,6 điểm vào trung bình, còn năm mạng chỉ cách nhau 3,8 điểm trước chuẩn hóa và 10,9 điểm sau chuẩn hóa. Câu cuối cần cập nhật khi Helsinki có thêm EEGNet, DeepConvNet và Lite.

## 5. Thay từ và cụm từ

| Đang viết | Chỗ | Đổi thành | Vì sao |
|---|---|---|---|
| "stall at" | Tóm tắt | "detect only" | Từ báo chí |
| "doubles ... across all five architectures" | Tóm tắt, 5.4, 7, Hình 3 | "raises the mean from 23.3% to 47.9%" | Lite chỉ 1,76 lần, EEGNet 1,91 lần |
| "strictly causal" (7 lần) | Cả bài | Định nghĩa một lần ở 4.3, sau đó "causal" | Lặp để nhấn mạnh |
| "confirm that" | 3.2, 7 | "are consistent with", hoặc "show that, on these eight cases" | Một seed, 8 ca |
| "jumps", "heavily" | 3.2, 5.4, 6.1 | "increases", bỏ trạng từ | Để số tự nói |
| "trends higher" | 5.2 | "no difference was detected" kèm khoảng | p = 0,13 và 0,18 |
| "matches EEGNet" | 5.2 | "was not distinguishable from EEGNet" | Không khác biệt chưa phải là tương đương |
| "directly mitigates" | 6.1 | "reduces the effect of" | Chưa thử tách riêng nguyên nhân |
| "the dominant inter-patient score-drift bottleneck" | 7 | "differences in score scale between patients" | Chưa chứng minh là nguyên nhân lớn nhất |
| "generalizing consistently" | 7 | bỏ | Helsinki không có ý nghĩa thống kê với W-EWMA |
| "reflecting higher morphological variability" | 5.1 | "which may reflect" | Giả thuyết chưa được thử |
| "These findings establish a grounded benchmark" | 7 | bỏ | Tự khen |
| "Our experiments show an important caveat" | 6.2 | "Window-level AUROC did not predict event-level sensitivity." | Nói thẳng phát hiện |

## 6. Riêng Introduction mới

Điểm tốt: dẫn dắt từ bài toán đến khoảng trống rõ ràng, ghi công nghiên cứu trước về nền thích nghi, và gán đúng 33,9% cho MAD. Nên lấy giọng này làm chuẩn cho các mục sau.

Cần sửa:

1. **Đoạn 1 không có trích dẫn nào.** Ba câu về gánh nặng đọc EEG, khác biệt giữa bệnh nhân và nhiễu cần ít nhất một nguồn.
2. **Hai trích dẫn chưa kiểm được nội dung.** Tôi không mở được O'Shea 2018 và Daly 2024 (trang yêu cầu đăng nhập). Người viết cần xác nhận hai bài này thật sự dùng bước nền thích nghi.
3. **Thiếu các bài gần nhất.** Johny 2026 kiểm chứng kết quả CHB-MIT của bài khác; [EPI-SPA Net](https://doi.org/10.3389/frai.2026.1962680) cũng dùng CHB-MIT liên tục và tách theo bệnh nhân. Phản biện có thể hỏi ngay ta khác gì.
4. **Chưa nối với chủ đề hội nghị.** Trang gọi bài đặt mọi chủ đề trong bối cảnh AI đáng tin cậy. Thêm vào cuối đoạn 2: "Evaluation that reflects deployment conditions is therefore a prerequisite for trustworthy seizure detection."
5. **Số mục viết tay:** "Section~2" và "Section~6" nên là `\ref{sec_related}` và `\ref{sec_discussion}`.
6. **Tên mô hình không thống nhất:** "our reference implementation" và "the reference graph architecture" đều chỉ DTDGC-SSFFN. Dùng một tên.
7. **"a particularly promising result"** đi trước "motivating an independent assessment" dễ bị đọc là mỉa. Viết trung tính: "a high value for a task that requires separating several pre-ictal stages".

## 7. Hai điểm ở Mục 3 dễ bị bắt lỗi

- **`eeg21`, F1 = 99,99%:** gần như chắc chắn là hai cột F1 và AUC bị đổi chỗ khi in. Dùng nó làm bằng chứng sẽ làm yếu cả phần kiểm chứng. Nên bỏ câu này.
- **"Overlapping segment ... pooled across all recordings":** trong mã, mỗi lớp chỉ lấy một đoạn liền khoảng 250 giây, thường từ một bản ghi. Cần mô tả đúng như vậy.

## 8. Độ dài

Quy định là 12–22 trang, không tính tài liệu tham khảo. PDF hiện 15 trang, tính cả tài liệu tham khảo và khi các mục 2, 4.1, 4.2 còn trống. Đủ chỗ để viết đủ các mục đó mà không phải cắt kết quả.
