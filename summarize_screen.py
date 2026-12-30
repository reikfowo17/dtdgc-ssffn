"""Build a patient-paired summary of the two stages."""

from pathlib import Path
import numpy as np
from holdout import read_table, winners, PATIENTS, MODES

dev = read_table("results/screen.csv", range(1, 9), MODES)
test = read_table("results/holdout.csv", PATIENTS, winners(dev))
lines = [
    "# CHB-MIT exploratory screen",
    "",
    "Each score is a percentage averaged over three seeds and then over patients. Changes are paired percentage points versus baseline. Wins count patients after averaging over seeds. The intervals resample patients with replacement 10,000 times. These descriptive intervals omit selection and training uncertainty and are especially unstable with four patients.",
    "",
]
for title, data in [
    ("Development, four folds", dev),
    ("Separate check, trained on all eight development patients", test),
]:
    lines.extend(
        [
            "## " + title,
            "",
            "|Model|AUROC|AP|AUROC change (95% interval)|AP change (95% interval)|Wins AUROC / AP|",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for mode, values in data.items():
        auc, ap = values.mean((0, 1)) * 100
        delta = (values - data["baseline"]).mean(0) * 100
        idx = np.random.default_rng(77).integers(len(delta), size=(10000, len(delta)))
        lo, hi = np.percentile(delta[idx].mean(1), [2.5, 97.5], axis=0)
        changes = [
            f"{v:+.2f} ({a:+.2f}, {b:+.2f})" for v, a, b in zip(delta.mean(0), lo, hi)
        ]
        wins = (delta > 0).sum(0)
        lines.append(
            f"|{mode}|{auc:.2f}|{ap:.2f}|{changes[0]}|{changes[1]}|{wins[0]} / {wins[1]}|"
        )
    lines.append("")
lines.extend(
    [
        "## Separate check by patient",
        "",
        "|Patient|Model|AUROC|AP|",
        "|---|---|---:|---:|",
    ]
)
for j, p in enumerate(PATIENTS):
    for name, a in test.items():
        auc, ap = a[:, j].mean(0) * 100
        lines.append(f"|chb{p}|{name}|{auc:.2f}|{ap:.2f}|")
lines.extend(
    [
        "",
        """## Protocol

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
""",
    ]
)
Path("docs/05-mang-pho/screen_report.md").write_text("\n".join(lines), encoding="utf-8")
