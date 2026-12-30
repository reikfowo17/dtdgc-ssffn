"""Validate paired observations and summarize the two independent evaluations."""

from pathlib import Path
import csv
import numpy as np

lines = [
    "# Helsinki and Siena pilot",
    "",
    "All values are percentages. Each patient contributes equally after averaging over seeds. AP means average precision. Fold membership is fixed by pairing row 1 with 5, 2 with 6, 3 with 7, and 4 with 8 in each patient table. Each fit used the six other patients in that dataset. No CHB-MIT weights were used.",
    "",
]
names = {
    "spectral": "SpectralNet",
    "baseline": "Tri",
    "balanced": "Tri with balanced sampling",
    "multi+balanced": "Tri-v2",
    "baseline16": "Tri (batch 16)",
    "multi+balanced16": "Tri-v2 (batch 16)",
    "TCN": "TCN (batch 16)",
}
for cohort in ("helsinki", "siena"):
    rows = []
    for suffix in ("tri", "tcn", "small"):
        with open(f"results/{cohort}_{suffix}.csv", newline="") as f:
            for row in csv.DictReader(f):
                if suffix == "small": row["mode"] += "16"
                rows.append(row)
    ids = list(dict.fromkeys(r["patient"] for r in rows[:8]))
    ids = sorted(ids, key=lambda s: int(s[2:] if s.startswith("PN") else s[3:]))
    assert len(ids) == 8
    meta = {}
    vals = {}
    for r in rows:
        p = r["patient"]
        counts = (int(r["seconds"]), int(r["positive"]))
        assert meta.setdefault(p, counts) == counts and 0 < counts[1] < counts[0]
        key = (r["mode"], p, int(r["seed"]))
        assert key not in vals
        vals[key] = [float(r["auc"]), float(r["ap"])]
    assert len(vals) == 120
    lines.extend(
        ["## " + cohort.title(), "", "|Model|Seeds|AUROC|AP|", "|---|---:|---:|---:|"]
    )
    tables = {}
    for m, name in names.items():
        seeds = [7] if m == "TCN" or m.endswith("16") else [7, 11, 19]
        x = np.array([[vals[m, p, s] for p in ids] for s in seeds]) * 100
        assert np.isfinite(x).all() and x.min() >= 0 and x.max() <= 100
        tables[m] = x
        a, b = x.mean((0, 1))
        lines.append(f"|{name}|{len(seeds)}|{a:.2f}|{b:.2f}|")
    lines.extend(
        [
            "",
            "### Tri-v2 minus each comparator",
            "",
            "Batch-16 comparisons use Tri-v2 at batch 16 and seed 7 for both models. Wins count patients. Changes and descriptive 95% bootstrap intervals are in percentage points, resampling eight paired patients 10,000 times. These intervals omit training uncertainty.",
            "",
            "|Comparator|AUROC change|AP change|Wins AUROC / AP|",
            "|---|---:|---:|---:|",
        ]
    )
    for m, x in tables.items():
        if m.startswith("multi+balanced"):
            continue
        d = (tables["multi+balanced16" if len(x)==1 else "multi+balanced"] - x).mean(0)
        lo, hi = np.percentile(
            d[np.random.default_rng(71).integers(8, size=(10000, 8))].mean(1),
            [2.5, 97.5],
            axis=0,
        )
        cell = [f"{v:+.2f} ({l:+.2f}, {h:+.2f})" for v, l, h in zip(d.mean(0), lo, hi)]
        a, b = (d > 0).sum(0)
        lines.append(f"|{names[m]}|{cell[0]}|{cell[1]}|{a} / {b}|")
    lines.extend(
        [
            "",
            "### Patient results",
            "",
            "|Patient|Seconds|Positive seconds|Tri AUROC|Tri-v2 AUROC|Tri AP|Tri-v2 AP|",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for j, p in enumerate(ids):
        a, b = tables["baseline"][:, j].mean(0)
        c, d = tables["multi+balanced"][:, j].mean(0)
        lines.append(f"|{p}|{meta[p][0]}|{meta[p][1]}|{a:.2f}|{c:.2f}|{b:.2f}|{d:.2f}|")
    lines.append("")
lines.append("""## Protocol and limitations

- [Helsinki](https://zenodo.org/records/2547147) uses the first eight infants with a positive second by majority vote of three valid expert labels. [Siena](https://physionet.org/content/siena-scalp-eeg/1.0.0/) uses the first eight patient folders and their first listed seizure. PN01.edf maps to PN01-1.edf and PNO6-1.edf maps to PN06-1.edf. Start clocks were checked against EDF headers.
- One excerpt per patient includes up to 300 seconds before and after the first event. Helsinki includes any additional positive labels in the excerpt. Background state restarts for each excerpt. One-second windows are scored within patients. Seizure prevalence varies widely and directly affects AP. The sample excludes seizure-free patients and does not estimate continuous sensitivity at fixed false alarms per hour.
- All models use 18 bipolar derivations. Siena is downsampled from 512 to 256 Hz. Spectral inputs use 128 Hz. Each halving uses a causal 41-tap FIR. TCN standardizes each 256 Hz channel within the second. The spectral models use the CHB pilot recipe, without benchmark score calibration.
- AdamW, learning rate 0.002, 80 updates per fit. SpectralNet uses power only. Original Tri and SpectralNet use class-weighted losses. Balanced Tri samples patient/class pairs uniformly. Tri-v2 adds 4- and 8-second repetition features to balanced Tri's 16-second features. These models use 128 windows per update and seeds 7, 11, 19. TCN uses 16 windows per update and seed 7 for CPU feasibility, so its comparison is preliminary.
- Reproduce with external_data.py, fetch_siena.py, external_features.py, then external_eval.py for each dataset (helsinki or siena) three times, first without another argument, then with tcn, then with small. Run external_report.py last.
""")
Path("docs/05-mang-pho/external_report.md").write_text("\n".join(lines), encoding="utf-8")
