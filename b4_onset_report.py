"""Use identical B4 alarm protocols and patient splits for each loss."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from b4_latency import evaluate, summary
from b4_onset import DEST, OPTIONS, SEEDS, recordings
from background_events import save
from fresh_report import streams
from own_continuous import BUDGETS

RULES = ("original", "dual5")


def score(option):
    records = {seed: [] for seed in SEEDS}
    with TemporaryDirectory(dir=DEST) as tmp:
        for i, _, path in recordings():
            with np.load(DEST / (path.stem + ".npz")) as data:
                for seed, items in records.items():
                    c, _ = streams(
                        Path(tmp) / (path.stem + "_probs.npz"),
                        {"y": data["y"], "b4": data[f"{option}_{seed}"]},
                    )
                    items.append((i, c))
    return [{"loss": option, **r} for r in evaluate(records, RULES)]


def tables(events):
    for budget in BUDGETS:
        for rule in RULES:
            subset = [r for r in events if r["budget"] == budget and r["rule"] == rule]
            base = [r for r in subset if r["loss"] == "base"]
            for option in OPTIONS:
                rows = [r for r in subset if r["loss"] == option]
                assert [(r["seed"], r["file"]) for r in rows] == [
                    (r["seed"], r["file"]) for r in base
                ]
                yield {
                    "budget": budget,
                    "rule": rule,
                    "loss": option,
                    **summary(rows, base),
                }


if __name__ == "__main__":
    events = []
    for option in OPTIONS:
        events.extend(score(option))
        print(option, flush=True)
    table = list(tables(events))
    save("onset/events.csv", events)
    save("onset/summary.csv", table)
    print(*table[0])
    for r in table:
        if r["budget"] == 1:
            print(*(round(v, 3) if isinstance(v, float) else v for v in r.values()))
