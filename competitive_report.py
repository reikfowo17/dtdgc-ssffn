"""Calibrate on CHB07/08, screen on first files and audit on repeat files."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.ndimage import maximum_filter1d
from scipy.special import expit

from b4_followup import FOLLOWUP
from b4_latency import offsets
from b4_onset import recordings
from background_continuous import CAL, NEW, REPLAY, SEEDS
from fetch_validation import PATIENTS
from competitive_train import DEST
from fresh_report import streams
from src.benchmark.causal_norm import causal_ewma, causal_z
from src.benchmark.fa_calibration import subject

BUDGETS = (0.5, 0.75, 1.0)
RULES = {
    "original": (10, 3),
    "dual": (10, 3),
    "short": (5, 3),
    "steady": (10, 6),
    "slow": (15, 3),
    "sustained": (20, 5),
}


def smooth(x, k, m):
    sums = np.cumsum(np.r_[0.0, x])
    end = np.arange(1, len(x) + 1)
    avg = (sums[end] - sums[np.maximum(0, end - k)]) / np.minimum(end, k)
    out = maximum_filter1d(avg, size=m, origin=(m - 1) // 2, mode="nearest")
    out[: m - 1] = np.nan
    return out


def alarm(z, rule):
    x = expit(-z)
    out = smooth(x, *RULES[rule])
    if rule == "dual":
        out = np.fmin(out, 2 * smooth(x, 5, 2))
    return out


def calibrate(pairs):
    # Same grid, collar, patient averaging and alarm cap as own_continuous.
    choices = []
    duration = sum(len(s) for _, s in pairs)
    for t in np.arange(0, 0.401, 0.005):
        rows = [c.evaluate(s, t) for c, s in pairs]
        if sum(r["alarm_s"] for r in rows) > 0.05 * duration:
            break
        rate = sum(r["false_alarms"] for r in rows) / sum(c.hours for c, _ in pairs)
        sens = np.mean([r["detected"] / r["seizures"] for r in rows])
        choices.append((sens, t, rate))
    return [max(q for q in choices if q[2] <= budget)[1] for budget in BUDGETS]


def development_recordings(records, include_repeats):
    reserved = {subject(f"chb{i:02}") for i in PATIENTS}
    for i, kind, path in records:
        case = f"chb{i:02}"
        if (i not in CAL + REPLAY + NEW or subject(case) in reserved
                or path.stem[:5] != case):
            raise ValueError(f"Invalid development recording {path}")
        if include_repeats or path.stem not in FOLLOWUP.values():
            yield i, kind, path


def load(*, include_repeats=True):
    cases = {}
    with TemporaryDirectory(dir=DEST) as tmp:
        for i, _, path in development_recordings(recordings(), include_repeats):
            with np.load(DEST / (path.stem + ".npz")) as d:
                case, _ = streams(
                    Path(tmp) / (path.stem + "_probs.npz"),
                    {"y": d["y"], "base": d["B4_7"]},
                )
                logits = {
                    k.removesuffix("_7"): np.mean(
                        [d[k[:-1] + str(s)] for s in SEEDS], axis=0
                    )
                    for k in d.files
                    if k.endswith("_7")
                }
            with np.load(DEST / (path.stem + ".temporal.npz")) as d:
                for name in ("spatial", "tcn", "tcn_chb"):
                    logits[name] = np.mean([d[f"{name}_{s}"] for s in SEEDS], axis=0)
                for name in ("anomaly", "focal"):
                    logits[name] = d[name]
            # Compare narrow-band changes to broadband power shifts. The
            # cached label is the final column and excluded from all inputs.
            x = np.load(DEST / (path.stem + ".features.npy"))[:, :-1]
            logits["contrast"] = x[:, 81:89].max(1)
            logits["suppression"] = -x[:, :10].mean(1)
            logits["rhythm"] = x[:, 1:9].max(1) - 0.5 * x[:, 9]
            cases[path.stem] = (i, case, logits)
    return cases


def variants(cases):
    names = next(iter(cases.values()))[-1]
    groups = {name: [name] for name in names}
    groups.update(
        background=["B0", "B1", "B4"],
        mixed=["B4", "full"],
        diverse=["B0", "B4", "full", "pool", "augment"],
        extended=["full", "pool", "augment", "hard"],
        onset=["B4", "early1", "early2"],
    )
    # Combine differently scaled models only after normalizing each signal.
    fusion = {
        "temporal": ["spatial", "tcn", "tcn_chb"],
        "hybrid": ["B4", "tcn"],
        "hybrid_full": ["extended", "tcn_chb"],
        "global": ["B4", "anomaly"],
        "local": ["B4", "focal"],
        "evidence": ["B4", "tcn", "anomaly"],
        "consensus": ["B4", "tcn", "spatial", "extended"],
        "contrast_mix": ["B4", "contrast"],
        "rhythm_mix": ["B4", "rhythm"],
    }
    for norm, fn in (("ewma", causal_ewma), ("rolling", causal_z)):
        scores = {}
        for name, keys in groups.items():
            scores[name] = {
                f: fn(np.mean([d[k] for k in keys], axis=0))
                for f, (_, _, d) in cases.items()
            }
            yield name, norm, scores[name]
        # A second path can trigger on a strong change even if the classifier
        # has negative evidence. Require extra evidence for the auxiliary path.
        for primary in ("B4", "pool", "hard", "augment", "extended"):
            for auxiliary in ("anomaly", "suppression"):
                for margin in (0.0, 1.0):
                    yield (
                        f"{primary}+{auxiliary}{int(margin)}",
                        norm,
                        {
                            f: np.maximum(
                                scores[primary][f], scores[auxiliary][f] - margin
                            )
                            for f in cases
                        },
                    )
        for name, keys in fusion.items():
            yield (
                name,
                norm,
                {f: np.mean([scores[k][f] for k in keys], axis=0) for f in cases},
            )


def evaluate(cases, z, rule, t, follow):
    events = []
    for f, (i, c, _) in cases.items():
        if i in CAL or (f in FOLLOWUP.values()) != follow:
            continue
        s = alarm(z[f], rule)
        r = c.evaluate(s, t)
        events.append(
            {
                "file": f,
                "patient": i,
                "hours": c.hours,
                "fa": r["false_alarms"],
                "alarm_s": r["alarm_s"],
                "offsets": offsets(c, s, t),
            }
        )
    return events


def summarize(rows):
    delays = [v for r in rows for v in r["offsets"]]
    hits = [v for v in delays if v is not None]
    hours = sum(r["hours"] for r in rows)
    fa = sum(r["fa"] for r in rows)
    return {
        "n": len(delays),
        "hits": len(hits),
        "sensitivity": len(hits) / len(delays),
        "fa": fa,
        "hours": hours,
        "fa_h": fa / hours,
        "median": np.median(hits) if hits else None,
        "by10": sum(v <= 10 for v in hits),
        "alarm_s": sum(r["alarm_s"] for r in rows),
    }


def save(name, rows):
    with (DEST / name).open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def rank(r):
    return (r["fa_h"] > 0.75, -r["hits"], r["fa_h"], -r["by10"], r["median"] or 0)


def cross_validate(candidates):
    """Select using other patients' first files only. Hold out all files per patient."""
    patients = sorted({row["patient"] for row in candidates[0][1]})
    selected = []
    for patient in patients:

        def key(item, patient=patient):
            return rank(summarize([r for r in item[1] if r["patient"] != patient]))

        params, rows = min(candidates, key=key)
        selected.extend({**params, **r} for r in rows if r["patient"] == patient)
    return selected


def intervals(rows):
    """Resample patients with all of their files kept together."""
    patients = sorted({r["patient"] for r in rows})
    counts = []
    for patient in patients:
        r = summarize([row for row in rows if row["patient"] == patient])
        counts.append([r["hits"], r["n"], r["fa"], r["hours"]])
    idx = np.random.default_rng(7).integers(len(counts), size=(10000, len(counts)))
    hits, n, fa, hours = np.asarray(counts)[idx].sum(1).T
    return np.percentile(hits / n, [2.5, 97.5]), np.percentile(fa / hours, [2.5, 97.5])


def run():
    cases = load()
    scores = {}
    screen = []
    candidates = []
    for name, norm, z in variants(cases):
        scores[name, norm] = z
        for rule in RULES:
            limits = calibrate(
                [(c, alarm(z[f], rule)) for f, (i, c, _) in cases.items() if i in CAL]
            )
            for budget, t in zip(BUDGETS, limits, strict=True):
                rows = evaluate(cases, z, rule, t, False)
                params = {
                    "model": name,
                    "norm": norm,
                    "rule": rule,
                    "budget": budget,
                    "threshold": t,
                }
                screen.append({**params, **summarize(rows)})
                candidates.append((params, rows))
    screen.sort(key=rank)
    save("screen.csv", screen)
    held = cross_validate(candidates)
    print("first files, patient held out", summarize(held), flush=True)
    for r in list(held):
        if (
            r["file"] in FOLLOWUP.values()
            or not r["offsets"]
            or r["patient"] not in FOLLOWUP
        ):
            continue
        file = FOLLOWUP[r["patient"]]
        params = {k: r[k] for k in ("model", "norm", "rule", "budget", "threshold")}
        (repeat,) = evaluate(
            {file: cases[file]},
            scores[r["model"], r["norm"]],
            r["rule"],
            r["threshold"],
            True,
        )
        held.append({**params, **repeat})
    save("held_out.csv", held)
    print("patient held out", summarize(held), flush=True)
    # Freeze one winner and a fixed original B4 comparison before scoring repeats.
    chosen = [screen[0]] + [
        r
        for r in screen
        if (r["model"], r["norm"], r["rule"]) == ("B4", "ewma", "original")
    ]
    results = []
    events = []
    for r in chosen:
        params = {k: r[k] for k in ("model", "norm", "rule", "budget", "threshold")}
        first, repeat = [
            evaluate(
                cases, scores[r["model"], r["norm"]], r["rule"], r["threshold"], flag
            )
            for flag in (False, True)
        ]
        events.extend({**params, **event} for event in first + repeat)
        for group, rows in (
            ("screen", first),
            ("repeat", repeat),
            ("all", first + repeat),
        ):
            result = dict(**params, group=group, **summarize(rows))
            results.append(result)
            print(*result.values())
            if group == "all":
                print("95% intervals", intervals(rows))
    save("summary.csv", results)
    save("events.csv", events)


if __name__ == "__main__":
    run()
