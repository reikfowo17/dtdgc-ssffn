"""Short causal alarms plus sustained spectral contrast on frozen B4 fits."""

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.special import expit

from competitive_report import (
    CAL,
    DEST,
    FOLLOWUP,
    calibrate,
    load,
    offsets,
    save,
    smooth,
    summarize,
)
from competitive_verify import COMPONENTS
from src.benchmark.causal_norm import causal_z


def trailing(x, k):
    return uniform_filter1d(
        x.astype(float), k, axis=0, origin=(k - 1) // 2, mode="nearest"
    )


def focus(features, anomaly, k=16):
    # Compare persistent relative band power in the strongest three channels
    # and across all channels. Discount broad changes already handled by B4.
    def standardized(start, floor):
        x = trailing(features[:, start : start + 10], k)
        return np.column_stack([causal_z(col, eps=floor) for col in x.T])

    combined = 0.5 * (standardized(90, 0.25) + standardized(80, 0.2))
    strength = combined.max(1) / np.maximum(1, trailing(anomaly, k))
    return minimum_filter1d(strength, 3, origin=1, mode="nearest")


def stream(learned, anomaly, k, m, margin):
    z = np.maximum(causal_z(learned), causal_z(anomaly) - margin)
    return smooth(expit(-z), k, m)


def evaluate(cases, signals, t):
    rows = []
    for f, (i, c, _) in cases.items():
        if i in CAL:
            continue
        s = signals[f]
        r = c.evaluate(s, t)
        rows.append(
            {
                "patient": i,
                "file": f,
                "fa": r["false_alarms"],
                "hours": c.hours,
                "alarm_s": r["alarm_s"],
                "offsets": offsets(c, s, t),
            }
        )
    return rows


def rank(stats):
    return (
        stats["fa_h"] > 0.6,
        -stats["hits"],
        stats["median"] >= 10,
        stats["fa"],
        stats["median"],
        -stats["by10"],
    )


def run():
    cases = load()
    sustained = {}
    for f, (_, _, d) in cases.items():
        x = np.load(DEST / (f + ".features.npy"))[:, :-1]
        sustained[f] = focus(x, d["anomaly"])
    table = []
    cache = []
    for model in (
        "ensemble",
        "augment",
        "pool",
        "hard",
        "hard+pool",
        "hard+augment",
        "pool+augment",
        "hard+full",
        "hard+pool+augment",
    ):
        names = COMPONENTS if model == "ensemble" else model.split("+")
        learned = {
            f: np.mean([d[k] for k in names], axis=0) for f, (_, _, d) in cases.items()
        }
        rules = (
            ((5, 3), (6, 3), (7, 3), (8, 3), (5, 4), (6, 4), (4, 5), (4, 4))
            if "+" in model
            else ((10, 3), (8, 3), (7, 3), (6, 3), (5, 3), (5, 2), (4, 2), (3, 2))
        )
        for margin in (0, 0.5, 1):
            for k, m in rules:
                raw = {
                    f: stream(learned[f], d["anomaly"], k, m, margin)
                    for f, (_, _, d) in cases.items()
                }
                limits = calibrate(
                    [(c, raw[f]) for f, (i, c, d) in cases.items() if i in CAL]
                )
                for t in sorted(set(limits)):
                    for cutoff in (np.inf, 5.0, 5.5):
                        signals = {
                            f: np.where(sustained[f] >= cutoff, 0.0, s)
                            for f, s in raw.items()
                        }
                        rows = evaluate(cases, signals, t)
                        params = {
                            "model": model,
                            "margin": margin,
                            "k": k,
                            "m": m,
                            "threshold": t,
                            "focus": cutoff,
                        }
                        cache.append((params, rows))
                        first = [r for r in rows if r["file"] not in FOLLOWUP.values()]
                        table.append({**params, **summarize(first)})
    order = sorted(range(len(table)), key=lambda j: rank(table[j]))
    save("rapid_screen.csv", [table[j] for j in order])
    params, rows = cache[order[0]]
    print("selected", params, summarize(rows))
    save("rapid_screen_winner.csv", rows)
    save("rapid_all.csv", [{**p, **summarize(r)} for p, r in cache])
    held = []
    for patient in sorted({r["patient"] for r in rows}):

        def key(item, patient=patient):
            return rank(
                summarize(
                    [
                        r
                        for r in item[1]
                        if r["patient"] != patient
                        and r["file"] not in FOLLOWUP.values()
                    ]
                )
            )

        p, rr = min(cache, key=key)
        held.extend({**p, **r} for r in rr if r["patient"] == patient)
    print("reselected", summarize(held))
    save("rapid_held.csv", held)


if __name__ == "__main__":
    run()
