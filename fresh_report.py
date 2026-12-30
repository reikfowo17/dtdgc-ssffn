"""Compare fixed continuous detectors on CHB15-18 with CHB07/08 calibration."""

import csv
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from fresh_scores import CAL, ROOT, SEEDS, TEST
from own_continuous import BUDGETS, calibrate
from src.benchmark.causal_norm import causal_ewma
from src.benchmark.fa_calibration import Case

MODES = ("tri", "change", "ungated", "shuffle", "spectral", "background")


def streams(path, data):
    y = data["y"]
    assert y.ndim == 1 and np.isin(y, [0, 1]).all()
    out = {}
    for name, z in data.items():
        if name == "y":
            continue
        assert z.shape == y.shape
        np.savez(
            path,
            cat=4 * y,
            block_idx=np.zeros(len(y)),
            CP=np.zeros(len(y)),
            CP_logit=causal_ewma(z),
        )
        case = Case(path)
        out[name] = case.score_stream("CP", 10, 3)
    return case, out


def combine(scores, mode, seed):
    if mode == "anomaly":
        return scores["anomaly"]
    base = scores[f"{mode.removesuffix('+two')}_{seed}"]
    if mode.endswith("+two"):
        return np.minimum(base, scores["anomaly"])
    return base


def strict_hits(case, stream, threshold):
    # Require an actual threshold crossing or active score in the labeled
    # interval. Never fill gaps between alarms or use the scoring collar.
    offsets = []
    for a, b in zip(case.sz_start, case.sz_end, strict=True):
        idx = np.flatnonzero(stream[a:b] <= threshold)
        if len(idx):
            offsets.append(int(idx[0]))
    return offsets


def rows(records):
    for mode in ("anomaly", *MODES, *(m + "+two" for m in MODES)):
        for seed in (0,) if mode == "anomaly" else SEEDS:
            cases = {i: (c, combine(s, mode, seed)) for i, (c, s) in records.items()}
            thresholds = calibrate([cases[i] for i in CAL])
            for budget, t in zip(BUDGETS, thresholds, strict=True):
                for i in TEST:
                    c, s = cases[i]
                    r = c.evaluate(s, t, latencies=True)
                    offsets = strict_hits(c, s, t)
                    assert len(offsets) <= r["detected"]
                    yield {
                        "mode": mode,
                        "seed": seed,
                        "budget": budget,
                        "threshold": t,
                        "patient": i,
                        "seizures": r["seizures"],
                        "hit": r["detected"],
                        "during": len(offsets),
                        "offsets": offsets,
                        "latencies": r["latencies_s"],
                        "fa": r["false_alarms"],
                        "hours": r["hours"],
                        "alarm_s": r["alarm_s"],
                    }


def attribution(records, events):
    """Hold the combined detector's threshold fixed when removing a source."""
    for row in events:
        if row["mode"] != "shuffle+two":
            continue
        i, seed, t = row["patient"], row["seed"], row["threshold"]
        case, scores = records[i]
        for mode in ("anomaly", "shuffle", "shuffle+two"):
            s = combine(scores, mode, seed)
            r = case.evaluate(s, t, latencies=True)
            yield {
                "mode": mode,
                "patient": i,
                "seed": seed,
                "budget": row["budget"],
                "threshold": t,
                "fa": r["false_alarms"],
                "hours": case.hours,
                "latencies": r["latencies_s"],
                "offsets": strict_hits(case, s, t),
            }


def summarize(events):
    groups = defaultdict(list)
    for row in events:
        groups[row["mode"], row["budget"]].append(row)
    for (mode, budget), group in groups.items():

        def total(key, group=group):
            return sum(r[key] for r in group)

        yield {
            "mode": mode,
            "budget": budget,
            "sensitivity": 100 * total("hit") / total("seizures"),
            "during": 100 * total("during") / total("seizures"),
            "fa_h": total("fa") / total("hours"),
            "alarm_seconds_per_run": total("alarm_s") / len({r["seed"] for r in group}),
        }


def save(name, items):
    with (ROOT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=items[0].keys())
        w.writeheader()
        w.writerows(items)


if __name__ == "__main__":
    records = {}
    with TemporaryDirectory(dir=ROOT) as tmp:
        for i in CAL + TEST:
            with np.load(ROOT / f"chb{i:02}.npz") as data:
                records[i] = streams(Path(tmp) / f"chb{i:02}_probs.npz", data)
    events = list(rows(records))
    results = list(summarize(events))
    save("events.csv", events)
    save("attribution.csv", list(attribution(records, events)))
    save("summary.csv", results)
    for r in results:
        if r["budget"] == 1:
            print(
                r["mode"], *[round(r[k], 2) for k in ("sensitivity", "during", "fa_h")]
            )
