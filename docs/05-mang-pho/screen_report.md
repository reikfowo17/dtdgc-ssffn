# CHB-MIT exploratory screen

Each score is a percentage averaged over three seeds and then over patients. Changes are paired percentage points versus baseline. Wins count patients after averaging over seeds. The intervals resample patients with replacement 10,000 times. These descriptive intervals omit selection and training uncertainty and are especially unstable with four patients.

## Development, four folds

|Model|AUROC|AP|AUROC change (95% interval)|AP change (95% interval)|Wins AUROC / AP|
|---|---:|---:|---:|---:|---:|
|baseline|85.43|72.20|+0.00 (+0.00, +0.00)|+0.00 (+0.00, +0.00)|0 / 0|
|global|85.46|72.42|+0.03 (-0.09, +0.14)|+0.22 (-0.03, +0.57)|5 / 4|
|regularized|85.20|72.16|-0.23 (-0.68, +0.17)|-0.04 (-1.10, +1.32)|4 / 3|
|patient|86.20|73.22|+0.77 (-0.54, +2.34)|+1.02 (-0.02, +2.20)|4 / 4|
|balanced|86.22|73.31|+0.79 (+0.04, +1.90)|+1.11 (-0.80, +3.55)|4 / 3|
|robust|84.90|71.31|-0.53 (-1.09, -0.06)|-0.89 (-1.93, -0.06)|3 / 2|
|top3|85.41|71.88|-0.03 (-0.35, +0.32)|-0.32 (-0.90, +0.25)|4 / 2|
|fast|84.41|69.18|-1.02 (-2.11, -0.34)|-3.02 (-5.58, -0.99)|0 / 1|
|blend|84.50|69.49|-0.93 (-2.26, +0.01)|-2.71 (-5.18, -0.60)|1 / 1|
|rep4|85.57|72.46|+0.14 (-0.04, +0.33)|+0.26 (-0.09, +0.74)|4 / 6|
|rep8|85.29|72.15|-0.14 (-0.53, +0.10)|-0.05 (-0.51, +0.26)|5 / 5|
|multi|85.45|72.41|+0.02 (-0.40, +0.33)|+0.21 (-0.35, +0.83)|5 / 6|
|dual|84.99|72.17|-0.44 (-0.96, +0.07)|-0.03 (-0.68, +0.69)|3 / 3|
|multi+balanced|86.75|73.93|+1.32 (+0.29, +2.48)|+1.73 (-0.38, +4.05)|5 / 5|
|adaptive|83.79|72.26|-1.64 (-3.75, -0.00)|+0.06 (-2.19, +3.22)|3 / 2|

## Separate check, trained on all eight development patients

|Model|AUROC|AP|AUROC change (95% interval)|AP change (95% interval)|Wins AUROC / AP|
|---|---:|---:|---:|---:|---:|
|baseline|66.83|31.55|+0.00 (+0.00, +0.00)|+0.00 (+0.00, +0.00)|0 / 0|
|multi+balanced|71.81|35.58|+4.98 (+0.03, +14.31)|+4.03 (-0.80, +9.77)|3 / 3|

## Separate check by patient

|Patient|Model|AUROC|AP|
|---|---|---:|---:|
|chb10|baseline|98.70|76.34|
|chb10|multi+balanced|99.42|89.36|
|chb11|baseline|97.64|41.79|
|chb11|multi+balanced|97.44|40.18|
|chb13|baseline|52.94|6.69|
|chb13|multi+balanced|71.87|11.37|
|chb14|baseline|18.04|1.40|
|chb14|multi+balanced|18.50|1.41|

## Protocol

The [Kaggle copy of CHB-MIT](https://www.kaggle.com/datasets/amudhans07/chbmit-eeg-full-physionet-archive) supplied one excerpt per patient from the first seizure recording, extending up to 300 seconds before and after the first seizure. Other seizures within the excerpt are labeled too. Filtering used a causal 41-tap FIR before downsampling to 128 Hz. Background and repetition history restart at the excerpt boundary.

CHB01–08 were split into patient pairs (1,5), (2,6), (3,7), (4,8). Each fold trained on the other six patients. We selected the highest development mean AUROC and AP among alternatives and evaluated these and the baseline on CHB10, 11, 13, 14. These four were excluded from this screen but the project has previously studied CHB-MIT. Each fit used AdamW, learning rate 0.002, 80 batches of 128, seeds 7, 11, 19. Metrics rank one-second windows within each patient. The excerpts are seizure-enriched, and AP depends on prevalence. This experiment cannot estimate continuous false alarms per hour or benchmark S.

## Variants

- baseline averages three logits. global learns constant softmax weights. adaptive uses embeddings. regularized adds a squared penalty for deviations from equal weights.
- patient samples patients uniformly. balanced samples patient/class pairs uniformly. robust adds half the excess of the worst sampled patient loss over the batch mean.
- top3 adds the three strongest channel responses averaged for each hidden feature.
- fast uses a 30-second exponential background. blend averages it with the original log background.
- rep4 and rep8 append 4- or 8-second repetition features to 16 seconds. multi uses all three. multi+balanced adds patient/class balancing.
- dual drops the standalone power branch. Both remaining branches still receive power.

## Reproduce

Run these scripts in order with the project dependencies, Kaggle extra and authenticated CLI. The two CSVs contain the patient and seed scores.

```powershell
python fetch_pilot.py
python short_features.py
python screen.py
python fetch_extra.py
python extra_features.py
python holdout.py
python summarize_screen.py
```
