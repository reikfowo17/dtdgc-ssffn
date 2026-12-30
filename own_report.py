"""Summarize held-out predictions, with paired comparisons after seed averaging."""

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from baseline_report import metrics, trailing

ROOT = Path("results/own")
BASE = Path("results/baselines")


def report():
    rows = []

    def add(key, seed, patient, z, y, params):
        auc, ap, bce = metrics(z, y)
        rows.append((key, seed, patient, auc, ap, bce, params))

    for path in sorted(ROOT.glob("*.npz")):
        mode, seed, lr, n = path.stem.split("_")
        key = mode if (lr, n) == ("0.002", "80") else f"{mode}-{lr}-{n}"
        with np.load(path) as data:
            params = int(data["params"])
            for patient in [k[2:] for k in data if k.startswith("y_")]:
                z = data[patient]
                y = data["y_" + patient]
                add(key, seed, patient, z.mean(1), y, params)
                if key in ("tri", "dual", "change", "tri-0.001-80"):
                    for k in (4, 8, 16):
                        add(
                            f"{key}@{k}",
                            seed,
                            patient,
                            trailing(z.mean(1), k),
                            y,
                            params,
                        )
                if mode == "joint":
                    add(
                        "joint-without-raw-output",
                        seed,
                        patient,
                        z[:, :2].mean(1),
                        y,
                        params,
                    )
                    add("joint-raw-output", seed, patient, z[:, 2], y, params)
                if mode == "dual":
                    for norm in ("window", "running"):
                        base = BASE / f"dtdgc_{norm}_{seed}_0.002_80.npz"
                        if not base.exists():
                            continue
                        with np.load(base) as b:
                            assert np.array_equal(y, b["y_" + patient])
                            raw = b[patient]
                            size = int(b["params"])
                            add(norm, seed, patient, raw, y, size)
                            add(
                                norm + "+dual",
                                seed,
                                patient,
                                (z.sum(1) + raw) / 3,
                                y,
                                size + params,
                            )
                            for k in (4, 8, 16):
                                add(
                                    f"{norm}@{k}",
                                    seed,
                                    patient,
                                    trailing(raw, k),
                                    y,
                                    size,
                                )
    for p in sorted((BASE / "stride1_b4").glob("dtdgc_ctx*.npz")):
        with np.load(p) as data:
            for patient in [k[2:] for k in data if k.startswith("y_")]:
                add(
                    p.stem.split("_")[1],
                    "7",
                    patient,
                    data[patient],
                    data["y_" + patient],
                    int(data["params"]),
                )
    with (ROOT / "patients.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "seed", "patient", "auc", "ap", "bce", "params"])
        w.writerows(rows)
    scores = defaultdict(dict)
    for name, seed, patient, auc, ap, _, _ in rows:
        assert (patient, seed) not in scores[name]
        scores[name][patient, seed] = np.array([auc, ap]) * 100
    with (ROOT / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "seeds", "auc", "ap", "params"])
        for name, v in sorted(scores.items()):
            assert len(v) % 6 == 0
            avg = np.mean(list(v.values()), 0)
            w.writerow(
                [name, len(v) // 6, *avg, next(r[-1] for r in rows if r[0] == name)]
            )
            print(name, len(v) // 6, *avg.round(2))
    with (ROOT / "paired.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "reference", "metric", "change_pp", "lo", "hi", "wins"])
        for name, values in scores.items():
            for ref in ("tri", "dual", "window", "running", "joint-without-raw-output"):
                if (
                    ref not in scores
                    or name == ref
                    or len(values) != 18
                    or values.keys() != scores[ref].keys()
                ):
                    continue
                changes = (
                    np.array([values[k] - scores[ref][k] for k in sorted(values)])
                    .reshape(6, 3, 2)
                    .mean(1)
                )
                boot = changes[
                    np.random.default_rng(7).integers(6, size=(10000, 6))
                ].mean(1)
                for i, metric in enumerate(("auc", "ap")):
                    w.writerow(
                        [
                            name,
                            ref,
                            metric,
                            changes[:, i].mean(),
                            *np.percentile(boot[:, i], [2.5, 97.5]),
                            (changes[:, i] > 0).sum(),
                        ]
                    )


def continuous():
    source = ROOT / "continuous/events.csv"
    if not source.exists():
        return
    with source.open() as f:
        rows = list(csv.DictReader(f))
    with (source.parent / "slower_events.csv").open() as f:
        rows.extend(csv.DictReader(f))
    groups = defaultdict(list)
    for r in rows:
        groups[r["mode"], r["budget"]].append(r)
    with (source.parent / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mode", "budget", "sensitivity_pct", "actual_fah"])
        for key, group in sorted(groups.items()):
            assert len(group) == 12
            sens = (
                np.mean([int(r["detected"]) / int(r["seizures"]) for r in group]) * 100
            )
            fa = sum(int(r["false_alarms"]) for r in group) / sum(
                float(r["hours"]) for r in group
            )
            w.writerow([*key, sens, fa])
            print(*key, round(sens, 2), round(fa, 2))


def summarize_patients(path, reference):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    groups = defaultdict(dict)
    for row in rows:
        key = row["patient"], row["seed"]
        assert key not in groups[row["model"]]
        groups[row["model"]][key] = (
            np.array([float(row["auc"]), float(row["ap"])]) * 100
        )
    controls = groups[reference]
    with path.with_name(path.stem + "_summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "patients", "auc", "ap", "ap_delta", "lo", "hi", "wins"])
        for name, values in sorted(groups.items()):
            assert values.keys() == controls.keys()
            patients = sorted({k[0] for k in values})
            assert len(values) == 3 * len(patients)
            delta = (
                np.array([values[k][1] - controls[k][1] for k in sorted(values)])
                .reshape(-1, 3)
                .mean(1)
            )
            ci = np.percentile(
                np.random.default_rng(7).choice(delta, (10000, len(delta))).mean(1),
                [2.5, 97.5],
            )
            row = [
                name,
                len(patients),
                *np.mean(list(values.values()), 0),
                delta.mean(),
                *ci,
                (delta > 0).sum(),
            ]
            w.writerow(row)
            print(name, *np.round(row[1:], 2))


def raw_events():
    dest = ROOT / "continuous"
    with (dest / "raw_summary.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["model", "span", "budget", "sensitivity_pct", "actual_fah"])
        for mode in ("window", "running", "dual", "running+dual", "window+dual"):
            with (dest / f"{mode}_events.csv").open() as source:
                rows = list(csv.DictReader(source))
            for span in (1, 4, 8, 16):
                for b in (0.5, 1, 2):
                    group = [
                        r
                        for r in rows
                        if int(r["span"]) == span and float(r["budget"]) == b
                    ]
                    assert len(group) == 4
                    sens = np.mean([int(r["detected"]) for r in group]) * 100
                    fa = sum(int(r["false_alarms"]) for r in group) / sum(
                        float(r["hours"]) for r in group
                    )
                    writer.writerow([mode, span, b, sens, fa])


if __name__ == "__main__":
    report()
    continuous()
    summarize_patients(ROOT / "replication.csv", "tri")
    summarize_patients(ROOT / "full" / "patients.csv", "dual")
    raw_events()
