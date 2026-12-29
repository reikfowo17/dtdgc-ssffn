# Đánh giá đóng góp trước khi có đủ kết quả ablation

> Bản nhận xét lịch sử. Số seed, trạng thái baseline và tài liệu tham khảo dưới đây phản ánh thời điểm viết. Khi viết bài, xem [đối chiếu 10 nghiên cứu](../01-tai-lieu-lien-quan/doi-chieu-10-nghien-cuu-eeg.md). CG-MambaNet nghiên cứu dự đoán trước cơn, không dùng làm mốc phát hiện cơn.

Ngày 15/12/2026. Khung đánh giá: `supervisor-skills / idea-evaluator`, gồm audit lỗi chí mạng, chấm 5 chiều, thử tiềm năng đổi hướng và kiểm tra khả thi. Số liệu của nhóm lấy từ `results/`. Số liệu của các paper khác chủ yếu lấy từ abstract và đoạn trích kết quả tìm kiếm, chưa đọc toàn văn. Những chỗ chưa kiểm chứng được đánh dấu *(chưa kiểm chứng)*.

## 0. Hiện trạng trong repo

| Thành phần | Trạng thái | Bằng chứng |
|---|---|---|
| Tái lập và audit rò rỉ (Phase 1) | Xong | Theo email tác giả: 91,9 / 63,9 / 36,5 (2/3/5 lớp), paper 99,4 / 98,9 / 97,9; cắt chồng rồi mới chia thì 5 lớp tăng từ 38 lên 76 % |
| Benchmark 5 trục (CHB 24 ca, Helsinki 79 ca) | Xong, 1 seed | `results/03_clean_benchmark_dtdgc/*/summary.json` |
| Cải tiến 1: đa thang thời gian (trong cửa sổ 20/75/200 ms + ngữ cảnh nhân quả 1/3/5 s) | Pilot: CHB 4 ca, Helsinki 6 ca | `results/04_v1_multiscale_pilot/*_pilot` |
| Cải tiến 2: đồ thị động; Cải tiến 3: gated fusion | Chưa có code | — |

So sánh pilot với baseline trên **cùng các ca**:

| | CHB CP | CHB PS | CHB FT300 | Hel. CP | Hel. PS | Hel. FT300 |
|---|---|---|---|---|---|---|
| AUC baseline → V1 | 68,2 → 73,0 | 74,4 → 84,4 | 80,4 → 84,3 | 56,3 → 70,7 | 74,2 → 77,7 | 74,0 → 85,5 |
| Số ca | 4 | 4 | 3 | 6 | 6 | 3 |

## 1. Ấn tượng đầu và định vị

- **Loại paper:** *New Setting / Evaluation*, kèm một cải tiến phương pháp nhỏ. Phần đóng góp mạnh nhất là **audit một kết quả SOTA và đánh giá lại theo kiểu lâm sàng**, không phải kiến trúc mới.
- **Câu chuyện một câu:** "Một mô hình graph EEG báo cáo 98–99 % trên CHB-MIT/Helsinki không tái lập được theo protocol tác giả xác nhận; khi đánh giá trên EEG liên tục theo thời gian, giữa các bệnh nhân và khi có nhiễu, ta thấy rõ điểm yếu thật (FA/h, mất kênh, tổng quát hóa), và một khối ngữ cảnh nhân quả đa thang thời gian sửa được một phần."

## 2. Audit lỗi chí mạng

Không có lỗi CRITICAL. Có hai lỗi MAJOR:

| # | Lỗi | Mức độ | Cách khắc phục |
|---|---|---|---|
| 1 | **F3 – Baseline không phải baseline thật.** Hiện chỉ so V1 với DTDGC-SSFFN do nhóm cài lại. Phản biện sẽ hỏi so với các model đã có kết quả protocol sạch như CG-MambaNet (LOPO CHB AUC 0,815) *(chưa kiểm chứng toàn văn)*, EEG-U-Transformer, LookAroundNet. | MAJOR | Thêm ít nhất 2 baseline ngoài chạy **cùng pipeline**: EEGNet (đã có kế hoạch) và một model ngữ cảnh dài nhẹ (ví dụ CNN + BiGRU 5 s). Không so trực tiếp với con số trong paper khác vì protocol khác nhau. |
| 2 | **F8 – Phạm vi quá rộng so với 17 ngày:** tái lập + benchmark 2 bộ dữ liệu × 5 trục + 3 module. | MAJOR | Bài RAIDS chỉ gồm audit + benchmark + Cải tiến 1 (kèm ablation). Đồ thị động và gated fusion để cho bài journal. |

Thêm ba điểm yếu về phương pháp, không chí mạng nhưng phản biện sẽ chỉ ra:

- **So sánh V1 với baseline đang bị nhiễu bởi độ dài ngữ cảnh.** V1 nhìn 5 s, baseline chỉ 1 s. Mức tăng AUC có thể đến từ việc có nhiều dữ liệu đầu vào hơn, chứ không phải từ kiến trúc. Cần một đối chứng: baseline với cùng 5 s ngữ cảnh (ví dụ trung bình embedding hoặc xác suất 5 s, hoặc GRU đơn giản), cộng với bảng ablation 4 dòng đã ghi trong spec.
- **Thống kê yếu:** 1 seed, pilot chỉ 3–6 ca. Cần chạy đủ 24 và 79 ca, tối thiểu 3 seed cho model chính, kèm kiểm định Wilcoxon theo ca.
- **Chỉ số lâm sàng còn xa các nghiên cứu gần đây.** PS trên CHB ở mức làm trơn 10 s có FA/h = 6,3, CP có 15,4, trong khi CG-MambaNet báo 0,32 FA/h nhờ persistence filter *(chưa kiểm chứng; đó là bài toán dự đoán, không cùng bài toán)*. Một nghiên cứu LOSO 24 ca cũng chỉ hạ được xuống 24,5 FA/h. Như vậy FA/h của nhóm nằm ở giữa, nhưng chưa có ngưỡng hiệu chỉnh trên tập validation. Ngoài ra F1 theo cửa sổ chỉ 4–10 %, nên báo cáo thêm AUPRC và Event-F1 kiểu SzCORE.

## 3. Đối chiếu với các paper cùng hướng (2024–2026)

| Hướng | Paper tiêu biểu | Phần trùng với repo | Phần nhóm có mà họ chưa có |
|---|---|---|---|
| Phê phán rò rỉ dữ liệu trên CHB-MIT | Ali et al. 2024 (*R. Soc. Open Sci.*): chia ngẫu nhiên gây rò rỉ, khuyến nghị đánh giá cross-subject; nghiên cứu "Data leakage in deep learning studies of translational EEG"; tóm tắt AES về chia ngẫu nhiên trong dự báo cơn | Cùng luận điểm: chia theo đoạn làm thổi phồng kết quả | **Audit định lượng một paper cụ thể** (V1–V5: kết quả tăng theo mức trùng lặp, kèm thư xác nhận của tác giả). Ít bài làm điều này với bằng chứng thực nghiệm có kiểm soát. |
| Benchmark lâm sàng trên EEG liên tục | SzCORE (*Epilepsia* 2025) và báo cáo challenge 2025: top Event-F1 43 %, 28 thuật toán | Đánh giá theo sự kiện, EEG liên tục | Kết hợp **chuyển giao với ngân sách nhãn 60/180/300 s** và **4 loại nhiễu** trên cả người lớn và sơ sinh. Nhóm **chưa dùng định nghĩa Event-F1 của SzCORE**, nên cần bổ sung để so sánh được. |
| Đánh giá LOPO trên CHB-MIT | CG-MambaNet 2026 (LOPO, 5 seed, AUC 0,815); Hybrid generative-discriminative (*Sci. Rep.* 2026, LOPO 24 fold); nghiên cứu LOSO đa miền (FA/h 24,5) | LOPO, loại trừ cùng bệnh nhân | Nhóm loại cặp chb01/chb21 (cùng một người), điều nhiều bài bỏ qua. Nhưng nhóm mới có **1 seed**, còn CG-MambaNet có 5. |
| Ngữ cảnh thời gian dài / đa thang thời gian | LookAroundNet 2026 (ngữ cảnh ±32 s, nhận định ngữ cảnh dài là yếu tố then chốt); mô hình CNN hai nhánh đa thang cho trẻ em (FA/h 0,64–1,13) | Ý tưởng Cải tiến 1 **trùng hướng**, không mới | Ngữ cảnh **nhân quả thuần** (không nhìn tương lai), chạy được thời gian thực, độ trễ gần 0. Đây là điểm khác LookAroundNet (bản đối xứng trễ 32 s). Cần nêu rõ và so với một biến thể chỉ nhìn quá khứ. |
| Đồ thị thích ứng / động | Tang et al. ICLR 2022; CAAI-TIT 2025 (adaptive graph); CG-MambaNet (ma trận kề học được); MOSAIC 2025 (đồ thị suy ra theo từng cửa sổ, không phụ thuộc montage, iEEG) | Cải tiến 2 **không mới** nếu chỉ là "thay đồ thị tĩnh bằng đồ thị học được" | **Khoảng trống thật:** không tìm thấy nghiên cứu EEG da đầu nào **bỏ kênh có hệ thống lúc test** để đo độ suy giảm của đồ thị thích ứng. Benchmark của nhóm đã có trục này, và kênh bị mất chính là điểm yếu lớn nhất (PS CHB mất −20,2 điểm BAcc khi bỏ 8 kênh). |
| Gated fusion | GT-STAFG 2025 (cổng fusion không–thời gian) và nhiều bài khác | Cải tiến 3 gần như không mới | Chỉ có giá trị nếu cổng **tự giảm trọng số nhánh hỏng** khi có nhiễu hoặc mất kênh, và được chứng minh bằng trục độ bền. |
| Helsinki (sơ sinh) | Nhiều bài báo AUC 0,95–0,98 với k-fold theo bệnh nhân; mô hình huấn luyện ở nơi khác rồi test trên Helsinki đạt khoảng 0,925 | — | Bảng chia theo thời gian và CP 79 ca của nhóm (AUC 60,9 / 71,3) thấp hơn nhiều. Phải giải thích rõ là do khác protocol (theo thời gian và nhãn đồng thuận ≥ 2/3), nếu không phản biện sẽ cho rằng do cài đặt yếu. |

## 4. Chấm điểm 5 chiều

| Chiều | Điểm | Bằng chứng | Gợi ý nâng điểm |
|---|---|---|---|
| Higher (độ chính xác) | 5 | Pilot V1 tăng AUC +4 đến +14 điểm, nhưng chỉ trên 3–6 ca và 1 seed. CP CHB 78,9 (baseline đủ 24 ca) vẫn dưới CG-MambaNet 81,5 (khác protocol). | Chạy đủ 24/79 ca, 3 seed, kèm đối chứng cùng ngữ cảnh 5 s. |
| Faster (hiệu năng) | 2 | V1 tốn khoảng 5 lần thời gian train (PS 85 s → 420 s, CP 71 s → 337 s cho chb01). | Báo cáo độ trễ suy luận/giây; lưu đệm embedding 1 s khi chạy luồng (code đã có `predict_stream`). |
| Stronger (độ bền, tổng quát hóa) | 6 | Có đủ trục nhiễu và CP; đã xác định mất kênh là điểm yếu số 1. V1 chưa sửa được điểm này. | Đây là chiều có trần cao nhất: Cải tiến 2 + 3 nhắm thẳng vào bỏ kênh / EMG. |
| Cheaper (chi phí nhãn) | 5 | Có FT60/180/300: AUC CHB 85,1 / 89,0 / 89,2 so với PS 87,6. | Biểu diễn thành đường cong "số giây gán nhãn → AUC, FA/h"; nêu rõ 180 s nhãn đã ngang PS. |
| Broader (mở rộng) | 6 | Hai quần thể (người lớn và sơ sinh), hai montage. | Thêm Siena hoặc TUSZ (journal) để có trục chuyển giao giữa các bộ dữ liệu. |

Hai chiều nên nhấn mạnh trong paper: **Stronger** và **Cheaper**, kết hợp với luận điểm "đánh giá có trách nhiệm".

## 5. Thử tiềm năng đổi hướng

| Câu hỏi | Có / Không | Lý do |
|---|---|---|
| Nguyên lý gốc | Một phần | Chỉ ra rằng cửa sổ 1 s độc lập + chia ngẫu nhiên là giả định sai của cả một dòng paper. |
| Vấn đề ai cũng thấy nhưng không ai làm | **Có** | Các con số > 98 % trên CHB-MIT là "vấn đề ai cũng thấy". Nhóm có bằng chứng thực nghiệm có kiểm soát và thư xác nhận của tác giả. |
| Chu kỳ công nghệ | Không | Không dùng công nghệ mới, ví dụ foundation model EEG. |
| Quy tắc Hamming | Không | Giải xong cũng không thay đổi lĩnh vực. |

Tiềm năng đổi hướng: **có thể**, nhưng chỉ từ phần audit, không từ kiến trúc.

## 6. Khả thi

| Rủi ro | Mức | Giảm thiểu |
|---|---|---|
| Tính toán | Thấp–Trung bình | Kaggle 2 tài khoản × T4×2; V1 tốn ~5 lần nên Helsinki 79 ca mất khoảng 1–1,5 ngày. |
| Dữ liệu | Thấp | Dữ liệu công khai; đã có manifest và audit nhãn. |
| Kỹ thuật | Trung bình | Máy local không train được (RAM 8 GB, ổ C: đầy), mọi kiểm thử phải làm trên Kaggle. |
| Thời gian | **Cao** | 17 ngày đến 01/01/2027 cho V1 đủ ca + ablation + 2 baseline ngoài + viết bài. Phải cắt đồ thị động và gated fusion khỏi bài RAIDS. |

## 7. Kiểm tra tính trung thực

1. Mỗi điểm số đều dẫn số liệu cụ thể: đạt.
2. Đánh giá khả thi dựa trên tài nguyên thật (Kaggle, máy local): đạt.
3. Khẳng định về độ mới có trích paper, phần chưa đọc toàn văn đã đánh dấu: đạt.
4. Lỗi nêu cụ thể và có cách sửa: đạt.
5. Kết luận nhất quán với điểm số (không có chiều nào ≥ 8, nên không thể "Strong Accept"): đạt.
6. Phần đổi hướng có nêu câu hỏi nào trả lời "có": đạt.
7. Dự đoán vòng đời là suy luận, nhóm cần tự kiểm tra lại: đã nêu.

## 8. Kết luận

**Accept with Revisions.**

- **Với RAIDS 2027 (LNICST, nhóm "Responsible AI"):** đủ đóng góp nếu định vị là *audit + benchmark có trách nhiệm*, Cải tiến 1 chỉ là phần phụ có ablation. Không nên viết như một paper kiến trúc mới, vì riêng phần đa thang thời gian thì độ mới thấp (trùng LookAroundNet và các CNN đa thang).
- **Với journal Q1:** chưa đủ. Cần thêm: (a) Cải tiến 2 định hướng vào **độ bền khi mất kênh**, vì đây là khoảng trống chưa thấy ai đo có hệ thống trên EEG da đầu; (b) Event-F1 chuẩn SzCORE; (c) ≥ 2 baseline ngoài cùng pipeline; (d) 3–5 seed và kiểm định thống kê; (e) thêm một bộ dữ liệu (Siena/TUSZ).

Ba việc nên làm trước:
1. **Chốt phạm vi RAIDS:** audit (V1–V5) + benchmark 5 trục + V1 kèm ablation 4 dòng **và một đối chứng baseline + 5 s ngữ cảnh**. Không thêm module nào khác.
2. **Hậu xử lý trên `*_probs.npz` đã lưu:** ngưỡng hiệu chỉnh trên phần train/validation, persistence filter, Event-F1 SzCORE, độ nhạy ở 1 và 2 FA/h, Wilcoxon theo ca. Không cần train lại, và sẽ trả lời được câu hỏi về FA/h.
3. **Chạy V1 đủ 24 + 79 ca, kèm EEGNet và một baseline ngữ cảnh dài nhẹ, 3 seed cho CHB** trên Kaggle, song song với việc viết bài.

## Nguồn đã tra

- Ali et al. 2024, *Epileptic seizure detection using CHB-MIT dataset: The overlooked perspectives*: https://royalsocietypublishing.org/doi/10.1098/rsos.230601
- Data leakage in deep learning studies of translational EEG: https://www.researchgate.net/publication/380636750_Data_leakage_in_deep_learning_studies_of_translational_EEG
- AES abstract, randomized splitting inflates forecasting performance: https://aesnet.org/abstractslisting/randomized-data-splitting-leads-to-inflated-performance-for-seizure-forecasting-algorithms
- SzCORE challenge 2025 report: https://arxiv.org/abs/2505.18191 ; SzCORE benchmark (EMBC 2025): https://doi.org/10.1109/embc58623.2025.11254038 ; https://epilepsybenchmarks.com/
- EEG-U-Transformer: https://arxiv.org/pdf/2504.00336
- CG-MambaNet (2026): https://arxiv.org/abs/2606.08226
- LookAroundNet (2026): https://arxiv.org/abs/2601.06016
- Patient-independent hybrid generative-discriminative model (*Sci. Rep.* 2026): https://www.nature.com/articles/s41598-026-55673-9
- Multi-domain LOSO evaluation (MDPI *Bioengineering*): https://www.mdpi.com/2306-5354/13/12/1515
- Pediatric patient-independent monitoring (multi-scale CNN): https://www.e-cep.org/journal/view.php?number=20125555937
- Adaptive graph (CAAI-TIT 2025): https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/cit2.70059
- GT-STAFG (2025): https://www.mdpi.com/2673-2688/6/6/120
- MOSAIC (montage-agnostic graph, iEEG): https://arxiv.org/abs/2611.09496
- FPMBGCN: https://www.sciencedirect.com/science/article/abs/pii/S1746809426004581
- Neonatal: scaled CNN (*npj Digit. Med.*): https://www.nature.com/articles/s41746-024-01416-x ; HIE temporal model: https://pubmed.ncbi.nlm.nih.gov/43156580
- Large Reported CHB-MIT Adaptation Gains Disappear…: https://arxiv.org/abs/2611.26929
