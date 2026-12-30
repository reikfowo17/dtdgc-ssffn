"""Paired patient-level summaries for the B0-B5 study."""

import csv

import numpy as np

from background_study import CONFIG, DEST, SEEDS


def report():
    with (DEST / "folds.csv").open() as f:
        rows = list(csv.DictReader(f))
    cohorts = ("chb", "helsinki", "siena")
    patients = sorted({(r["cohort"], r["patient"]) for r in rows})
    assert len(patients) == 24 and len(rows) == len(CONFIG) * 24 * len(SEEDS)
    values = {
        (r["model"], r["cohort"], r["patient"], int(r["seed"])): float(r["ap"]) * 100
        for r in rows
    }
    rng = np.random.default_rng(2026)
    groups = [np.flatnonzero([c == g for c, _ in patients]) for g in cohorts]
    assert all(len(g) == 8 for g in groups)
    draws = np.concatenate([rng.choice(g, (10000, len(g))) for g in groups], axis=1)
    with (
        (DEST / "summary.csv").open("w", newline="") as f,
        (DEST / "patients.csv").open("w", newline="") as detail,
    ):
        w = csv.writer(f)
        d = csv.writer(detail)
        w.writerow(
            [
                "model",
                "params",
                "ap",
                *cohorts,
                *[f"seed{s}" for s in SEEDS],
                "diff",
                "low",
                "high",
                "wins",
            ]
        )
        d.writerow(["model", "cohort", "patient", "ap", "diff"])
        for name in CONFIG:
            data = np.array(
                [[values[name, c, p, s] for s in SEEDS] for c, p in patients]
            )
            by_patient = data.mean(1)
            if name == "B0":
                ref = by_patient
            diff = by_patient - ref
            low, high = np.percentile(diff[draws].mean(1), [2.5, 97.5])
            params = next(r["params"] for r in rows if r["model"] == name)
            vals = [
                by_patient.mean(),
                *[by_patient[g].mean() for g in groups],
                *data.mean(0),
                diff.mean(),
                low,
                high,
            ]
            row = [name, params, *[round(v, 3) for v in vals], int((diff > 0).sum())]
            w.writerow(row)
            print(*row)
            for (c, p), ap, delta in zip(patients, by_patient, diff, strict=True):
                d.writerow([name, c, p, ap, delta])


if __name__ == "__main__":
    report()
