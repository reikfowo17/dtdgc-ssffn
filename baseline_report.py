"""Recompute paired pilot metrics from saved one-second logits."""

import csv
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

ROOT = Path("results/baselines")


def metrics(z, y):
    assert np.isfinite(z).all() and 0 < y.sum() < len(y)
    n = y.sum()
    auc = (rankdata(z)[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n))
    order = np.argsort(-z)
    hits = y[order].cumsum()
    ends = np.r_[np.flatnonzero(np.diff(z[order])), len(z) - 1]
    ap = np.sum(np.diff(np.r_[0, hits[ends]]) * hits[ends] / (ends + 1)) / n
    return auc, ap, np.mean(np.logaddexp(0, z) - z * y)


def trailing(z, k):
    c = np.r_[0, np.cumsum(z, dtype=float)]
    j = np.arange(1, len(c))
    return (c[j] - c[np.maximum(0, j - k)]) / np.minimum(j, k)


def report(root):
    rows = []
    for p in sorted(root.glob("*.npz")):
        model, mode, seed, lr, steps = p.stem.split("_")
        with np.load(p) as d:
            patients = [k[2:] for k in d if k.startswith("y_")]
            assert len(patients) == 6
            for pat in patients:
                raw = d[pat]
                y = d["y_" + pat]
                trials = {}
                if model == "tri":
                    trials["tri"] = raw.mean(1)
                    trials["power"] = raw[:, 0]
                    if mode == "window":
                        trials["bg_branch"] = raw[:, 1]
                        trials["rep_branch"] = raw[:, 2]
                        trials["both_branches"] = raw[:, 1:].mean(1)
                        trials["power+bg"] = raw[:, [0, 1]].mean(1)
                        trials["power+rep"] = raw[:, [0, 2]].mean(1)
                else:
                    trials[model] = raw
                    if root == ROOT and mode in ("window", "running", "balanced"):
                        for k in (4, 8, 16):
                            trials[f"{model}@{k}"] = trailing(raw, k)
                        ref = root / f"tri_window_{seed}_0.002_80.npz"
                        if ref.exists():
                            with np.load(ref) as t:
                                assert np.array_equal(t["y_" + pat], y)
                                for key, cols in [
                                    ("bg", [1]),
                                    ("rep", [2]),
                                    ("both", [1, 2]),
                                ]:
                                    trials[f"{model}+{key}"] = (
                                        raw + t[pat][:, cols].sum(1)
                                    ) / (1 + len(cols))
                for key, z in trials.items():
                    rows.append(
                        [
                            key,
                            mode,
                            lr,
                            steps,
                            seed,
                            pat,
                            *metrics(z, y),
                            d["loss"][:10].mean(),
                            d["loss"][-10:].mean(),
                            int(d["params"]),
                            float(d["infer_s"]),
                        ]
                    )
    with (root / "patients.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "model",
                "mode",
                "lr",
                "steps",
                "seed",
                "patient",
                "auc",
                "ap",
                "bce",
                "first10",
                "last10",
                "base_params",
                "base_infer_s",
            ]
        )
        w.writerows(rows)
    with (root / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "model",
                "mode",
                "lr",
                "steps",
                "seeds",
                "auc",
                "ap",
                "bce",
                "first10",
                "last10",
            ]
        )
        for k in sorted({tuple(r[:4]) for r in rows}):
            group = [r for r in rows if tuple(r[:4]) == k]
            avg = np.mean([r[6:11] for r in group], 0)
            w.writerow([*k, len(group) // 6, *avg])
            print(*k, len(group) // 6, *np.round(avg[:2] * 100, 2))
    if root == ROOT:
        paired(rows)


def paired(rows):
    with (ROOT / "paired.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["model", "mode", "metric", "delta_pp", "lower", "upper", "wins"]
        )
        for model, mode in [
            ("eegnet", "running"),
            ("tcn", "running"),
            ("spectral", "balanced"),
            ("tri", "balanced"),
        ]:

            def values(name, model=model):
                return {
                    (r[5], r[4]): np.array(r[6:8])
                    for r in rows
                    if r[:4] == [model, name, "0.002", "80"]
                }

            before, after = values("window"), values(mode)
            if before.keys() != after.keys() or len(before) != 18:
                continue
            delta = (
                np.array([after[k] - before[k] for k in sorted(before)])
                .reshape(6, 3, 2)
                .mean(1)
                * 100
            )
            boot = delta[np.random.default_rng(7).integers(6, size=(10000, 6))].mean(1)
            for i, metric in enumerate(("auc", "ap")):
                writer.writerow(
                    [
                        model,
                        mode,
                        metric,
                        delta[:, i].mean(),
                        *np.percentile(boot[:, i], [2.5, 97.5]),
                        (delta[:, i] > 0).sum(),
                    ]
                )


if __name__ == "__main__":
    for root in [ROOT, *sorted(ROOT.glob("stride*"))]:
        print(root)
        report(root)
