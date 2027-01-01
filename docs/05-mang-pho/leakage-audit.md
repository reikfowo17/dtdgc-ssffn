# Leakage checks and clean B4 rerun

The frozen faster B4 detector reproduced **10/13 detections, 16 false alarms over 20.09 non-seizure hours and an 11-second median delay**. Both detectors matched the [published event rows](../../results/published/competitive/validation/events.csv) and [summary](../../results/published/competitive/validation/summary.csv). Each detector also matched its original local alarm flags across all 72,827 seconds.

## Scope of the evidence

The clean run rebuilt 12 networks from 18 training EDFs and annotations. The first six CHB recordings were used in full. The external training samples retain the original Helsinki and Siena seizure excerpts. All 132 state tensors matched the pinned checkpoint at zero tolerance before scoring. Calibration, threshold choices and the model configuration stayed fixed. The run bypassed feature and prediction caches.

The training, calibration, development and validation patient groups were disjoint. Validation used all seconds in ten EDFs from CHB09, CHB12 and CHB24. Changing the synthetic seizure annotations left both alarm streams unchanged. Changing future samples left the earlier alarms unchanged.

This verifies reproducibility on the same three validation patients. Choosing files by seizure counts limits generalization to unselected recordings. The 17/18 pilot result remains exploratory because settings were chosen after reviewing pooled results. The rapid search now excludes repeat recordings before loading scores and refuses validation patients. Reusing these validation results to choose new settings would require a fresh test cohort.

## Legacy experiments

- The window benchmark compared case names, allowing CHB01 and CHB21 to cross folds. All 24 target IDs now exclude the matching subject. The two IDs represent the [same participant](https://physionet.org/content/chbmit/1.0.0/).
- The chronological paper split allowed earlier events, tested background before training finished and filled short background pools with future data. Test windows now start after the training event ends. Only earlier background is eligible for training. Short pools use the existing training sampler. The last seizure cannot be selected for training.
- Comparing the summaries under commit 38324e2 and the corrected code, 13 of 22 eligible cases had at least one early test window before the change. The count fell from 268,884 to zero. The [per-case comparison](leakage-chronology.csv) uses summary timelines, seed 7, the default category sampler and overlap exclusion. Times are seconds from the case origin. Train end is exclusive. CHB24 lacked interictal windows for this split. These checks cover split construction only. Legacy accuracy scores have not been recomputed.
- The old forward-backward EEG filter propagated a future impulse into all 9,216 earlier sample values in the regression fixture. The causal filter changed zero earlier values. Rebuild old window bundles before fitting. Chronological paper runs reject full-record normalization.
- Baseline and ablation results on annotation-centered clips remain development estimates. Only complete validation recordings contribute to the frozen continuous result.

## Reproduce locally

With the local training and validation files, external annotations, pinned detector checkpoint and project environment, run the following from the repository root. Choose a new output directory each time.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe rapid_validation.py --clean runs/clean-b4-02
~~~

The output includes the patient and recording manifest, rebuilt detector, per-second arrays, events and summary. A tensor mismatch aborts the run before scoring. The regression tests are in [test_leakage.py](../../tests/test_leakage.py).
