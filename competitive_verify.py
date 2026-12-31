"""Replay the selected alarm at fixed threshold and isolate its components."""

import numpy as np
from scipy.special import expit

from competitive_report import CAL, DEST, SEEDS, alarm, load, offsets, save, summarize
from src.benchmark.causal_norm import causal_z
from src.benchmark.fa_calibration import merge, overlaps, runs, split_long

THRESHOLD = 0.04
COMPONENTS = ("full", "pool", "augment", "hard")


def replay(data, seed=None):
    seeds = SEEDS if seed is None else [seed]
    models = {k: np.mean([data[f"{k}_{s}"] for s in seeds], axis=0) for k in COMPONENTS}
    learned = causal_z(np.mean(list(models.values()), axis=0))
    anomaly = causal_z(data["anomaly"])
    return {
        "ensemble": np.maximum(learned, anomaly),
        "augment_only_with_anomaly": np.maximum(causal_z(models["augment"]), anomaly),
        "learned_only": learned,
        "anomaly_only": anomaly,
    }


def run():
    rows = []
    for file, (i, case, _) in load().items():
        if i in CAL:
            continue
        with (
            np.load(DEST / (file + ".npz")) as d,
            np.load(DEST / (file + ".temporal.npz")) as aux,
        ):
            data = {**d, "anomaly": aux["anomaly"]}
        for seed in (None, *SEEDS):
            for name, z in replay(data, seed).items():
                if seed and name != "ensemble":
                    continue
                s = alarm(z, "original")
                # Check against the repository's original padded implementation.
                case.tail["CP"] = expit(-z)
                ref = case.score_stream("CP", 10, 3)
                np.testing.assert_array_equal(
                    s <= THRESHOLD, ref[: len(z)] <= THRESHOLD
                )
                result = case.evaluate(ref, THRESHOLD)
                starts, ends = split_long(*merge(*runs(ref <= THRESHOLD), 30), 300)
                strict = int(
                    (~overlaps(starts, ends, case.sz_start, case.sz_end)).sum()
                )
                rows.append(
                    {
                        "model": name,
                        "seed": seed or "mean",
                        "file": file,
                        "patient": i,
                        "hours": case.hours,
                        "fa": result["false_alarms"],
                        "strict_fa": strict,
                        "alarm_s": result["alarm_s"],
                        "offsets": offsets(case, ref, THRESHOLD),
                    }
                )
    save("verification_events.csv", rows)
    table = []
    for model, seed in sorted({(r["model"], str(r["seed"])) for r in rows}):
        group = [r for r in rows if r["model"] == model and str(r["seed"]) == seed]
        stats = summarize(group)
        strict_rate = sum(r["strict_fa"] for r in group) / stats["hours"]
        table.append(
            {"model": model, "seed": seed, **stats, "no_collar_fa_h": strict_rate}
        )
        print(*table[-1].values())
    save("verification.csv", table)


if __name__ == "__main__":
    run()
