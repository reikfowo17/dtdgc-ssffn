"""Compare causal B4 alarm rules on frozen per-second predictions."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from b4_followup import FOLLOWUP
from background_continuous import CAL, NEW, OUT, SEEDS, files
from background_events import save
from fresh_report import streams
from own_continuous import BUDGETS, calibrate

# (smoothing window, consecutive seconds, threshold multiplier)
BASE = ((10, 3, 1.0),)
RULES = {
    "original": BASE,
    "less_confirm": ((10, 1, 1.0),),
    "medium": ((7, 3, 1.0),),
    "short": ((5, 3, 1.0),),
    "short2": ((5, 2, 1.0),),
    "fast": ((3, 2, 1.0),),
    "instant": ((1, 1, 1.0),),
    "dual5": BASE + ((5, 2, 0.5),),
    "dual3": BASE + ((3, 2, 0.25),),
}


def alarm(case, rule):
    return np.fmin.reduce(
        [case.score_stream("CP", k, m) / scale for k, m, scale in rule]
    )


def offsets(case, s, t):
    result = []
    for a, b in zip(case.sz_start, case.sz_end, strict=True):
        idx = np.flatnonzero(s[a:b] <= t)
        result.append(int(idx[0]) if len(idx) else None)
    return result


def evaluate(records, rules):
    for seed in records:
        for name in rules:
            pairs = [(i, c, alarm(c, RULES[name])) for i, c in records[seed]]
            limits = calibrate([(c, s) for i, c, s in pairs if i in CAL])
            for budget, t in zip(BUDGETS, limits, strict=True):
                for i, c, s in pairs:
                    if i in CAL:
                        continue
                    result = c.evaluate(s, t)
                    yield {
                        "seed": seed,
                        "rule": name,
                        "budget": budget,
                        "threshold": t,
                        "patient": i,
                        "file": c.case,
                        "hours": c.hours,
                        "fa": result["false_alarms"],
                        "hits": result["detected"],
                        "offsets": offsets(c, s, t),
                    }


def summary(rows, original):
    delays = [v for r in rows for v in r["offsets"]]
    base = [v for r in original for v in r["offsets"]]
    paired = [
        (a, b)
        for a, b in zip(base, delays, strict=True)
        if a is not None and b is not None
    ]
    found = [v for v in delays if v is not None]
    free = [r for r in rows if not r["offsets"]]

    def rate(group):
        return (
            sum(r["fa"] for r in group) / sum(r["hours"] for r in group)
            if group
            else None
        )

    return {
        "n": len(delays),
        "detected": len(found),
        "median": np.median(found) if found else None,
        "by10": sum(v <= 10 for v in found),
        "fa_h": rate(rows),
        "free_fa_h": rate(free),
        "paired": len(paired),
        "saved": np.median([a - b for a, b in paired]) if paired else None,
        "faster": sum(a > b for a, b in paired),
        "slower": sum(a < b for a, b in paired),
        "lost": len([a for a in base if a is not None]) - len(paired),
        "gained": len(found) - len(paired),
    }


def run(followup=False, ensemble=False):
    names = [(i, p.stem) for i, _, p in files() if not followup or i in CAL]
    if followup:
        names.extend(FOLLOWUP.items())
    records = {s: [] for s in (("mean",) if ensemble else SEEDS)}
    with TemporaryDirectory(dir=OUT) as tmp:
        for i, name in names:
            with np.load(OUT / (name + ".npz")) as d:
                for seed, cases in records.items():
                    z = (
                        np.mean([d[f"B4_{s}"] for s in SEEDS], axis=0)
                        if ensemble
                        else d[f"B4_{seed}"]
                    )
                    case, _ = streams(
                        Path(tmp) / (name + "_probs.npz"), {"y": d["y"], "b4": z}
                    )
                    cases.append((i, case))
    rules = list(RULES)
    events = list(evaluate(records, rules))
    groups = {"followup": None} if followup else {"all": None, "phase2": NEW}
    prefix = "latency_followup" if followup else "latency"
    if ensemble:
        prefix += "_ensemble"
    save(prefix + "_events.csv", events)
    table = []
    for group, patients in groups.items():
        for budget in BUDGETS:
            subset = [
                r
                for r in events
                if r["budget"] == budget
                and (patients is None or r["patient"] in patients)
            ]
            original = [r for r in subset if r["rule"] == "original"]
            for rule in rules:
                rows = [r for r in subset if r["rule"] == rule]
                assert [(r["seed"], r["file"]) for r in rows] == [
                    (r["seed"], r["file"]) for r in original
                ]
                table.append(
                    {
                        "group": group,
                        "budget": budget,
                        "rule": rule,
                        **summary(rows, original),
                    }
                )
    save(prefix + "_summary.csv", table)
    print(*table[0])
    for row in table:
        if row["budget"] == 1:
            print(*(round(v, 2) if isinstance(v, float) else v for v in row.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--followup", action="store_true")
    parser.add_argument("--ensemble", action="store_true")
    args = parser.parse_args()
    run(args.followup, args.ensemble)
