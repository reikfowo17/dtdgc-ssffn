"""Paired analysis at fixed training budgets. Use CHB07/08 only for calibration."""

import csv
from collections import defaultdict

import numpy as np
from scipy.special import log_expit

from baseline_report import metrics
from full_dtdgc import OUT as OLD
from long_joint import OUT, SEEDS, STEPS
from own_continuous import BUDGETS, FILES, calibrate
from src.benchmark.causal_norm import causal_ewma
from src.benchmark.fa_calibration import Case

NAMES = (
    "joint",
    "spectral",
    "raw",
    "dual",
    "tri",
    "change",
    "running",
    "late",
    "probability",
)


def prediction(data, key):
    """Post-hoc check of probability pooling with the same 2:1 spectral/raw weight."""
    name, seed = key.split("_")
    if name != "probability":
        return data[key]
    a = data["spectral_" + seed].astype(float)
    b = data["raw_" + seed].astype(float)
    pos = np.logaddexp(np.log(2) + log_expit(a), log_expit(b))
    neg = np.logaddexp(np.log(2) + log_expit(-a), log_expit(-b))
    return pos - neg


def excerpts():
    rows = []
    scores = defaultdict(dict)
    for step in (40, 80, STEPS):
        paths = sorted((OUT / f"step{step}").glob("*.npz"))
        assert len(paths) == 6
        for path in paths:
            with np.load(path) as d:
                y = d["y"]
                for seed in SEEDS:
                    if step == 40:
                        with np.load(OLD / f"ungated_{seed}.npz") as old:
                            np.testing.assert_array_equal(y, old["y_" + path.stem])
                            np.testing.assert_allclose(
                                d[f"joint_{seed}"],
                                old[path.stem].mean(1),
                                rtol=5e-5,
                                atol=5e-5,
                            )
                    for name in NAMES:
                        z = prediction(d, f"{name}_{seed}")
                        auc, ap, bce = metrics(z, y)
                        rows.append(
                            [
                                step,
                                name,
                                path.stem,
                                seed,
                                auc,
                                ap,
                                bce,
                                z.std(),
                                z[y == 1].mean() - z[y == 0].mean(),
                            ]
                        )
                        scores[step, name][path.stem, seed] = np.array([auc, ap]) * 100
    with (OUT / "patients.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "updates",
                "model",
                "patient",
                "seed",
                "auc",
                "ap",
                "bce",
                "logit_sd",
                "positive_minus_negative",
            ]
        )
        w.writerows(rows)
    with (OUT / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "updates",
                "model",
                "auc",
                "ap",
                "seed7_ap",
                "seed11_ap",
                "seed23_ap",
                "joint_minus_model_ap",
                "lower",
                "upper",
                "wins",
            ]
        )
        for (step, name), values in scores.items():
            paired = scores[step, "joint"]
            assert len(values) == 18 and paired.keys() == values.keys()
            delta = (
                np.array([paired[k][1] - values[k][1] for k in sorted(values)])
                .reshape(6, 3)
                .mean(1)
            )
            boot = np.random.default_rng(7).choice(delta, (10000, 6)).mean(1)
            per_seed = [
                np.mean([a[1] for (_, s), a in values.items() if s == seed])
                for seed in SEEDS
            ]
            row = [
                *np.mean(list(values.values()), 0),
                *per_seed,
                delta.mean(),
                *np.percentile(boot, [2.5, 97.5]),
                sum(delta > 0),
            ]
            w.writerow([step, name, *row])
            print(step, name, *np.round(row, 2))


def event_stream(i, key):
    folder = OUT / "continuous"
    with np.load(folder / f"chb{i:02}.npz") as d:
        y = d["y"]
        z = prediction(d, key)
    dest = folder / f"{key}_chb{i:02}_probs.npz"
    np.savez(
        dest,
        cat=4 * y,
        block_idx=np.zeros(len(y)),
        CP=np.zeros(len(y)),
        CP_logit=causal_ewma(z),
    )
    case = Case(dest)
    return case, case.score_stream("CP", 10, 3)


def events():
    folder = OUT / "continuous"
    summary = defaultdict(list)
    with (folder / "events.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "model",
                "seed",
                "patient",
                "budget",
                "tail",
                "seizures",
                "detected",
                "false_alarms",
                "hours",
                "alarm_s",
                "latencies_s",
            ]
        )
        for name in NAMES:
            for seed in SEEDS:
                key = f"{name}_{seed}"
                thresholds = calibrate([event_stream(i, key) for i in FILES[:2]])
                for i in FILES[2:]:
                    case, stream = event_stream(i, key)
                    for budget, t in zip(BUDGETS, thresholds, strict=True):
                        r = case.evaluate(stream, t, latencies=True)
                        w.writerow(
                            [
                                name,
                                seed,
                                i,
                                budget,
                                t,
                                *[
                                    r[k]
                                    for k in (
                                        "seizures",
                                        "detected",
                                        "false_alarms",
                                        "hours",
                                        "alarm_s",
                                        "latencies_s",
                                    )
                                ],
                            ]
                        )
                        summary[name, budget].append(r)
    with (folder / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "model",
                "budget",
                "sensitivity_pct",
                "actual_fah",
                "alarms",
                "median_latency_s",
            ]
        )
        for (name, b), rows in summary.items():
            assert len(rows) == 12
            sensitivity = np.mean([r["detected"] / r["seizures"] for r in rows]) * 100
            alarms = sum(r["false_alarms"] for r in rows)
            rate = alarms / sum(r["hours"] for r in rows)
            times = [t for r in rows for t in r["latencies_s"]]
            w.writerow(
                [name, b, sensitivity, rate, alarms, np.median(times) if times else ""]
            )
            print(name, b, round(sensitivity, 2), round(rate, 2), alarms)


if __name__ == "__main__":
    excerpts()
    events()
