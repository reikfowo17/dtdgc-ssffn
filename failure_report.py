"""Patient, branch and event diagnostics for the existing EEG pilots."""

import csv
import itertools
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from branch_probe import CASES, DEST, FILES, SEEDS, D, features, history, paths, prepare
from long_joint import OUT
from own_continuous import BUDGETS, calibrate
from src.benchmark.causal_norm import causal_ewma
from src.benchmark.fa_calibration import Case
from src.spectral.bands import EDGES


def write(name, header, rows):
    with (DEST / name).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header.split())
        w.writerows(rows)


def diagnostic_features():
    signals = {}
    descriptions = []
    for i in FILES:
        p, _, r, y = features(i)
        ref = history(p).numpy()
        v = np.log10((10 ** p.numpy()).mean(-1) + 0.01)
        d = (v - ref[..., 0]) / ref[..., 1]
        # Two-sided detector of coherent band changes across channels.
        anomaly = np.abs(d.mean(1)).max(1)
        mask = y.numpy() == 1
        start = np.flatnonzero(mask)[0]
        before = v[start - 180 : start - 10]
        delta = v[mask].mean(0) - np.median(before, 0)
        descriptions.append([i, start, mask.sum(), (delta > 0).mean(), *delta.mean(0)])
        signals[i] = {"y": mask.astype(int), "anomaly": anomaly}
        with np.load(OUT / "continuous" / f"chb{i:02}.npz") as old:
            np.testing.assert_array_equal(old["y"], mask)
            for seed in SEEDS:
                signals[i][f"long_{seed}"] = old[f"tri_{seed}"]
        del p, r, v, d, ref
    write(
        "signals.csv",
        "patient onset seconds fraction_increased "
        + " ".join(f"{a}-{b}" for a, b in itertools.pairwise(EDGES)),
        descriptions,
    )
    heatmap(descriptions[2:])
    return signals


def heatmap(rows):
    # Ten log10 power ratios converted to decibels.
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="306" viewBox="0 0 900 306" font-family="Arial,sans-serif" fill="#1d334b">',
        "<title>Band power during each seizure relative to preceding EEG</title>",
        '<rect width="900" height="306" fill="#fff"/>',
        '<text x="18" y="30" font-size="21" font-weight="bold">Change in EEG power during each seizure</text>',
        '<text x="18" y="55" font-size="15">Mean across 18 channels in dB. Blue indicates a decrease and orange an increase.</text>',
        '<text x="18" y="85" font-size="14">Band (Hz)</text>',
    ]
    for j, (lo, hi) in enumerate(itertools.pairwise(EDGES)):
        svg.append(
            f'<text x="{136 + 78 * j}" y="85" font-size="14" text-anchor="middle">{lo}–{hi}</text>'
        )
    for i, (patient, _, _, _, *bands) in enumerate(rows):
        y = 96 + i * 44
        svg.append(
            f'<text x="18" y="{y + 26}" font-size="16" font-weight="bold">CHB{patient}</text>'
        )
        for j, value in enumerate(bands):
            val = value * 10
            color = "#1278b4" if val < 0 else "#ed8520"
            x = 98 + 78 * j
            svg.append(
                f'<rect x="{x}" y="{y}" width="76" height="42" fill="{color}" fill-opacity="{min(abs(val) / 14, 0.72):.2f}"/>'
            )
            svg.append(
                f'<text x="{x + 38}" y="{y + 26}" font-size="15" text-anchor="middle">{val:+.1f}</text>'
            )
    svg.append(
        '<text x="18" y="292" font-size="14">Reference for each channel and band is its median log power from 180 to 10 seconds before onset.</text></svg>'
    )
    Path("docs/05-mang-pho/seizure-band-changes.svg").write_text(
        "\n".join(svg), encoding="utf-8"
    )


def event_case(i, y, z):
    path = DEST / f"tmp_{i}_probs.npz"
    np.savez(
        path,
        cat=y * 4,
        block_idx=np.zeros(len(y)),
        CP=np.zeros(len(y)),
        CP_logit=causal_ewma(z),
    )
    case = Case(path)
    return case, case.score_stream("CP", 10, 3)


def events(signals):
    keys = list(signals[7])
    rows = []
    anomaly_cases = {
        i: event_case(i, signals[i]["y"], signals[i]["anomaly"]) for i in FILES
    }
    for key in keys + [f"combined_{s}" for s in SEEDS]:
        if key == "y":
            continue
        mode, _, seed = key.rpartition("_")
        if not mode:
            mode, seed = key, "0"
        source = f"long_{seed}" if mode == "combined" else key
        cases = {i: event_case(i, signals[i]["y"], signals[i][source]) for i in FILES}
        if mode == "combined":
            # Either detector may trigger; fit one common threshold to the
            # combined alarm stream on CHB07/08, with the same FA budget.
            cases = {
                i: (c, np.minimum(s, anomaly_cases[i][1]))
                for i, (c, s) in cases.items()
            }
        limits = calibrate([cases[i] for i in FILES[:2]])
        for i in FILES[2:]:
            c, stream = cases[i]
            y = signals[i]["y"].astype(bool)
            z = (
                signals[i][source]
                if mode != "combined"
                else -np.nan_to_num(stream[: len(y)], nan=1.0)
            )
            start, stop = np.flatnonzero(y)[[0, -1]] + [0, 1]
            best = stream[start - 30 : stop + 30].min()
            rank = (z[~y] < np.median(z[y])).mean()
            peak = (z[~y] < z[y].max()).mean()
            for budget, t in zip(BUDGETS, limits, strict=True):
                row = c.evaluate(stream, t, latencies=True)
                # Diagnostic only. Alarm cost if the threshold just reached this event.
                cost = c.evaluate(stream, best)
                rows.append(
                    [
                        mode,
                        seed,
                        i,
                        budget,
                        t,
                        best,
                        rank,
                        peak,
                        row["detected"],
                        row["false_alarms"],
                        row["hours"],
                        row["latencies_s"],
                        cost["false_alarms"] / cost["hours"],
                        cost["alarm_s"] / len(y),
                    ]
                )
    write(
        "events.csv",
        "mode seed patient budget threshold best_tail median_percentile peak_percentile hit fa hours latencies diagnostic_fah diagnostic_warning",
        rows,
    )
    summary = []
    for mode in sorted({r[0] for r in rows}):
        for budget in BUDGETS:
            group = [r for r in rows if r[0] == mode and r[3] == budget]
            summary.append(
                [
                    mode,
                    budget,
                    100 * np.mean([r[8] for r in group]),
                    sum(r[9] for r in group) / sum(r[10] for r in group),
                    *[sum(r[8] for r in group if r[2] == i) for i in FILES[2:]],
                ]
            )
            if budget == 1:
                print(mode, *np.round(summary[-1][2:], 2))
    write(
        "event_summary.csv",
        "mode budget sensitivity actual_fah hits10 hits11 hits13 hits14",
        summary,
    )
    return rows


def folds():
    with (DEST / "folds.csv").open() as f:
        rows = list(csv.DictReader(f))
    values = defaultdict(dict)
    info = {}
    for row in rows:
        k = row["patient"], row["seed"]
        assert k not in values[row["model"]]
        values[row["model"]][k] = float(row["ap"]) * 100
        info[row["patient"]] = row["dataset"]
    with (OUT.parent / "replication.csv").open() as f:
        for row in csv.DictReader(f):
            if row["model"] == "tri":
                assert (
                    abs(
                        values["tri"][row["patient"], row["seed"]]
                        - float(row["ap"]) * 100
                    )
                    < 0.001
                )
    ps = sorted(info)
    assert len(ps) == 24
    means = {
        name: np.array([np.mean([v[p, str(s)] for s in SEEDS]) for p in ps])
        for name, v in values.items()
    }
    summary = []
    for name, x in means.items():
        delta = x - means["tri"]
        limits = np.percentile(
            np.random.default_rng(7).choice(delta, (10000, 24)).mean(1), [2.5, 97.5]
        )
        by_set = [
            x[[info[p] == cohort for p in ps]].mean()
            for cohort in ("chb", "helsinki", "siena")
        ]
        summary.append(
            [name, x.mean(), *by_set, delta.mean(), *limits, (delta > 0).sum()]
        )
        print(name, *np.round(summary[-1][1:], 2))
    write(
        "fold_summary.csv",
        "name ap chb helsinki siena delta_vs_tri lower upper wins",
        summary,
    )
    files = paths() + [D / (n + ".edf") for cohort in CASES.values() for n in cohort]
    details = []
    for k, p in enumerate(ps):
        power, _, rep, y = prepare(next(q for q in files if q.stem == p))
        mask = y.numpy() == 1
        power = np.log10((10 ** power.numpy()).mean(-1) + 0.01)
        rep = rep.numpy()
        # Compare patient-level seizure and nonseizure feature means, descriptively.
        gain = means["tri"][k] - means["drop_rep"][k]
        details.append(
            [
                p,
                info[p],
                mask.sum(),
                mask.mean(),
                power[mask].mean() - power[~mask].mean(),
                rep[mask].mean() - rep[~mask].mean(),
                gain,
                *[a[k] for a in means.values()],
            ]
        )
    write(
        "specialization.csv",
        "patient cohort positive prevalence power_shift repetition_shift rep_gain "
        + " ".join(means),
        details,
    )
    for j in (2, 3, 4, 5):
        print(
            "rep_gain correlation",
            j,
            spearmanr([r[j] for r in details], [r[6] for r in details]).statistic,
        )


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True, parents=True)
    signals = diagnostic_features()
    for i in FILES:
        with np.load(DEST / f"branches_{i}.npz") as d:
            np.testing.assert_array_equal(signals[i]["y"], d["y"])
            for k in d:
                signals[i][k] = d[k]
    folds()
    events(signals)
