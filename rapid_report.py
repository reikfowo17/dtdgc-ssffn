"""Retrospective development results only. Use rapid_validation for held-out evaluation."""

import numpy as np

from competitive_report import (
    CAL,
    DEST,
    FOLLOWUP,
    SEEDS,
    intervals,
    load,
    offsets,
    save,
    summarize,
)
from rapid_detector import replay
from src.benchmark.fa_calibration import (
    MAX_ALARM_S,
    MERGE_S,
    merge,
    overlaps,
    runs,
    split_long,
)


def run():
    print("Development recordings reused for selection. These results are exploratory.")
    rows = []
    for f, (i, c, _) in load().items():
        if i in CAL:
            continue
        with (
            np.load(DEST / (f + ".npz")) as d,
            np.load(DEST / (f + ".temporal.npz")) as aux,
        ):
            data = {**d, "anomaly": aux["anomaly"]}
        x = np.load(DEST / (f + ".features.npy"))[:, :-1]
        for seeds in (SEEDS, *[(s,) for s in SEEDS]):
            active = replay(data, x, seeds)
            r = c.evaluate(~active, 0)
            a, b = split_long(*merge(*runs(active), MERGE_S), MAX_ALARM_S)
            false = int((~overlaps(a, b, c.sz_start, c.sz_end)).sum())
            rows.append(
                {
                    "protocol": "development",
                    "seed": "mean" if len(seeds) > 1 else seeds[0],
                    "file": f,
                    "patient": i,
                    "hours": c.hours,
                    "fa": r["false_alarms"],
                    "strict_fa": false,
                    "alarm_s": r["alarm_s"],
                    "offsets": offsets(c, ~active, 0),
                }
            )
    save("rapid_events.csv", rows)
    table = []
    for seed in ("mean", *SEEDS):
        group = [r for r in rows if r["seed"] == seed]
        for name, subset in (
            ("all", group),
            ("first", [r for r in group if r["file"] not in FOLLOWUP.values()]),
            ("repeat", [r for r in group if r["file"] in FOLLOWUP.values()]),
        ):
            stats = summarize(subset)
            strict = sum(r["strict_fa"] for r in subset) / stats["hours"]
            under10 = sum(
                v is not None and v < 10 for r in subset for v in r["offsets"]
            )
            table.append(
                {
                    "protocol": "development",
                    "seed": seed,
                    "group": name,
                    **stats,
                    "under10": under10,
                    "strict_fa_h": strict,
                }
            )
            print(*table[-1].values())
        if seed == "mean":
            print("patient intervals", intervals(group))
    save("rapid_summary.csv", table)


if __name__ == "__main__":
    run()
