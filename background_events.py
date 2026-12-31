"""Calibrate only on CHB07/08 and score the two test groups separately."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from background_continuous import CAL, MODELS, NEW, OUT, REPLAY, SEEDS, files
from fresh_report import streams, strict_hits
from own_continuous import BUDGETS, calibrate


def evaluate(records):
    for model in MODELS:
        for seed in SEEDS:
            key = f"{model}_{seed}"
            limits = calibrate(
                [(c, s[key]) for (i, _), (c, s) in records.items() if i in CAL]
            )
            for budget, t in zip(BUDGETS, limits, strict=True):
                for (i, kind), (case, scores) in records.items():
                    if i in CAL:
                        continue
                    s = scores[key]
                    result = case.evaluate(s, t, latencies=True)
                    offsets = strict_hits(case, s, t)
                    yield {
                        "model": model,
                        "seed": seed,
                        "budget": budget,
                        "threshold": t,
                        "patient": i,
                        "kind": kind,
                        "file": case.case,
                        "seconds": case.bounds[0][1],
                        "onsets": case.sz_start.tolist(),
                        "seizures": result["seizures"],
                        "hits": result["detected"],
                        "during": len(offsets),
                        "offsets": offsets,
                        "latencies": result["latencies_s"],
                        "fa": result["false_alarms"],
                        "hours": result["hours"],
                    }


def summarize(rows, patients):
    # Paired resampling of patients keeps their files and seeds together.
    counts = np.array(
        [
            [
                sum(r[k] for r in rows if r["patient"] == i)
                for k in ("seizures", "hits", "during", "fa", "hours")
            ]
            for i in patients
        ]
    )
    n, h, d, f, hours = counts.sum(0)
    sampled = (
        np.random.default_rng(2026)
        .choice(counts, len(patients) * 10000, axis=0)
        .reshape(10000, len(patients), 5)
        .sum(1)
    )
    strict = 100 * sampled[:, 2] / sampled[:, 0]
    lo, hi = np.percentile(strict, [2.5, 97.5])
    free = [r for r in rows if r["kind"] == "free"]
    offsets = [t for r in rows for t in r["offsets"]]
    return {
        "events": int(n / len(SEEDS)),
        "hours": sum(r["seconds"] for r in rows) / 3600 / len(SEEDS),
        "sensitivity": 100 * h / n,
        "during": 100 * d / n,
        "low": lo,
        "high": hi,
        "fa_h": f / hours,
        "free_fa_h": sum(r["fa"] for r in free) / sum(r["hours"] for r in free)
        if free
        else None,
        "median_offset": np.median(offsets) if offsets else None,
    }


def save(name, rows):
    with (OUT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def main():
    records = {}
    with TemporaryDirectory(dir=OUT) as tmp:
        for i, kind, path in files():
            with np.load(OUT / (path.stem + ".npz")) as data:
                records[i, kind] = streams(Path(tmp) / (path.stem + "_probs.npz"), data)
    events = list(evaluate(records))
    save("events.csv", events)
    summary = []
    for group, patients in (("new", NEW), ("replay", REPLAY), ("all", REPLAY + NEW)):
        for budget in BUDGETS:
            for model in MODELS:
                rows = [
                    r
                    for r in events
                    if r["model"] == model
                    and r["patient"] in patients
                    and r["budget"] == budget
                ]
                summary.append(
                    {
                        "group": group,
                        "budget": budget,
                        "model": model,
                        **summarize(rows, patients),
                    }
                )
    save("summary.csv", summary)
    for r in summary:
        print(*(round(v, 2) if isinstance(v, float) else v for v in r.values()))


if __name__ == "__main__":
    main()
