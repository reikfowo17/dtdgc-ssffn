# Câu hỏi gửi tác giả DTDGC-SSFFN về Bảng 1

To: yjwang@upc.edu.cn\
Subject: Reproduction questions about DTDGC-SSFFN on CHB-MIT (Table 1)

Dear Professor Wang,

I am working on an independent implementation of DTDGC-SSFFN and would like to reproduce the binary classification results for `chb01` in Table 1 of your paper (DOI: 10.1007/s40747-026-02358-5). Could you share the training and evaluation code or, if the code is unavailable, the configuration and split information for this experiment?

I would particularly appreciate clarification on three points:

1. **Test split and metrics.** Could you share the `chb01` binary train/test window manifest (EDF filename, start time, and label)? If unavailable, which EDFs or intervals were used, what was the test window stride, and how many ictal and non-ictal windows were tested? Were precision, F1, and sensitivity computed for the ictal class over all test windows, or averaged across classes, recordings, or runs? The harmonic mean of the reported precision (98.90%) and sensitivity (99.15%) is 99.02%, whereas Table 1 lists 98.94%, so I may be using a different averaging convention. A confusion matrix and the decision threshold would also be helpful, if available.
2. **Training samples.** The first annotated seizure in `chb01_03.edf` runs from 2996 to 3036 s. Using 1 s windows with 50% overlap gives 79 distinct windows within that seizure. How was the 400-s-per-category sampling rule applied to this case, and did the binary experiment use that same rule? Were binary non-ictal samples drawn directly or formed by merging the interictal and preictal groups used in the five-class task?
3. **Implementation.** Could you share the channel order and horizontal/vertical adjacency matrices from Fig. 4, the CWT scales and within-band coefficient reduction, and the ModernTCN block configuration? The text lists `Fp2-P8`; was this reconstructed from the available bipolar channels, or was the EDF channel `FP2-F8` used instead?

In my current implementation, evaluating all 39 EDF files after the first-seizure recording yields 402 ictal windows out of 135,188 one-second windows (0.30%). Selecting different background windows changes the measured precision considerably even with the same model scores, so I would like to match your test protocol before interpreting the difference.

Thank you for your time and for any details you can share.

Best regards,\
[Your name]
