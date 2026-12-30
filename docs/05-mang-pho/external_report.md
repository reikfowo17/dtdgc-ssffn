# Helsinki and Siena pilot

All values are percentages. Each patient contributes equally after averaging over seeds. AP means average precision. Fold membership is fixed by pairing row 1 with 5, 2 with 6, 3 with 7, and 4 with 8 in each patient table. Each fit used the six other patients in that dataset. No CHB-MIT weights were used.

## Helsinki

|Model|Seeds|AUROC|AP|
|---|---:|---:|---:|
|SpectralNet|3|69.13|60.30|
|Tri|3|78.32|68.16|
|Tri with balanced sampling|3|74.12|65.77|
|Tri-v2|3|77.29|68.66|
|Tri (batch 16)|1|75.58|65.14|
|Tri-v2 (batch 16)|1|74.73|64.50|
|TCN (batch 16)|1|61.30|50.16|

### Tri-v2 minus each comparator

Batch-16 comparisons use Tri-v2 at batch 16 and seed 7 for both models. Wins count patients. Changes and descriptive 95% bootstrap intervals are in percentage points, resampling eight paired patients 10,000 times. These intervals omit training uncertainty.

|Comparator|AUROC change|AP change|Wins AUROC / AP|
|---|---:|---:|---:|
|SpectralNet|+8.16 (+1.70, +15.53)|+8.36 (+2.90, +13.95)|6 / 6|
|Tri|-1.03 (-5.60, +3.50)|+0.50 (-3.25, +4.23)|3 / 5|
|Tri with balanced sampling|+3.17 (+1.93, +4.51)|+2.89 (+1.17, +4.90)|8 / 8|
|Tri (batch 16)|-0.85 (-6.37, +5.55)|-0.64 (-4.95, +4.38)|3 / 3|
|TCN (batch 16)|+13.43 (-1.46, +23.92)|+14.33 (+6.09, +21.44)|7 / 7|

### Patient results

|Patient|Seconds|Positive seconds|Tri AUROC|Tri-v2 AUROC|Tri AP|Tri-v2 AP|
|---|---:|---:|---:|---:|---:|---:|
|eeg1|421|131|88.20|88.95|65.66|69.67|
|eeg4|1482|925|76.86|76.72|84.70|85.10|
|eeg5|427|295|84.07|74.37|93.39|86.44|
|eeg7|315|28|66.03|73.73|12.70|22.30|
|eeg9|1272|708|84.30|91.79|89.98|94.85|
|eeg11|621|21|32.29|29.52|2.42|2.36|
|eeg13|592|292|99.55|99.52|99.51|99.55|
|eeg14|579|314|95.27|83.72|96.96|89.03|

## Siena

|Model|Seeds|AUROC|AP|
|---|---:|---:|---:|
|SpectralNet|3|88.76|66.65|
|Tri|3|90.88|68.06|
|Tri with balanced sampling|3|90.08|65.45|
|Tri-v2|3|90.02|65.60|
|Tri (batch 16)|1|91.13|67.73|
|Tri-v2 (batch 16)|1|90.31|67.72|
|TCN (batch 16)|1|55.59|14.60|

### Tri-v2 minus each comparator

Batch-16 comparisons use Tri-v2 at batch 16 and seed 7 for both models. Wins count patients. Changes and descriptive 95% bootstrap intervals are in percentage points, resampling eight paired patients 10,000 times. These intervals omit training uncertainty.

|Comparator|AUROC change|AP change|Wins AUROC / AP|
|---|---:|---:|---:|
|SpectralNet|+1.26 (-0.73, +3.33)|-1.05 (-5.45, +2.74)|5 / 5|
|Tri|-0.86 (-2.54, +0.47)|-2.45 (-6.03, +0.37)|3 / 2|
|Tri with balanced sampling|-0.06 (-0.27, +0.12)|+0.15 (-0.38, +0.62)|5 / 6|
|Tri (batch 16)|-0.82 (-1.39, -0.03)|-0.01 (-2.51, +3.46)|1 / 2|
|TCN (batch 16)|+34.72 (+25.68, +41.67)|+53.12 (+29.67, +72.94)|8 / 7|

### Patient results

|Patient|Seconds|Positive seconds|Tri AUROC|Tri-v2 AUROC|Tri AP|Tri-v2 AP|
|---|---:|---:|---:|---:|---:|---:|
|PN00|670|70|93.12|92.76|88.14|88.11|
|PN01|654|54|94.92|96.50|89.15|91.07|
|PN03|711|111|96.29|95.15|92.60|91.87|
|PN05|635|35|75.60|76.71|10.39|11.84|
|PN06|664|64|89.90|84.09|56.56|44.14|
|PN07|662|62|85.22|85.16|30.58|30.33|
|PN09|680|80|94.85|92.62|83.78|76.03|
|PN10|669|69|97.15|97.18|93.25|91.43|

## Protocol and limitations

- [Helsinki](https://zenodo.org/records/2547147) uses the first eight infants with a positive second by majority vote of three valid expert labels. [Siena](https://physionet.org/content/siena-scalp-eeg/1.0.0/) uses the first eight patient folders and their first listed seizure. PN01.edf maps to PN01-1.edf and PNO6-1.edf maps to PN06-1.edf. Start clocks were checked against EDF headers.
- One excerpt per patient includes up to 300 seconds before and after the first event. Helsinki includes any additional positive labels in the excerpt. Background state restarts for each excerpt. One-second windows are scored within patients. Seizure prevalence varies widely and directly affects AP. The sample excludes seizure-free patients and does not estimate continuous sensitivity at fixed false alarms per hour.
- All models use 18 bipolar derivations. Siena is downsampled from 512 to 256 Hz. Spectral inputs use 128 Hz. Each halving uses a causal 41-tap FIR. TCN standardizes each 256 Hz channel within the second. The spectral models use the CHB pilot recipe, without benchmark score calibration.
- AdamW, learning rate 0.002, 80 updates per fit. SpectralNet uses power only. Original Tri and SpectralNet use class-weighted losses. Balanced Tri samples patient/class pairs uniformly. Tri-v2 adds 4- and 8-second repetition features to balanced Tri's 16-second features. These models use 128 windows per update and seeds 7, 11, 19. TCN uses 16 windows per update and seed 7 for CPU feasibility, so its comparison is preliminary.
- Reproduce with external_data.py, fetch_siena.py, external_features.py, then external_eval.py for each dataset (helsinki or siena) three times, first without another argument, then with tcn, then with small. Run external_report.py last.
