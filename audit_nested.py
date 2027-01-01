"""Recheck the exclusion rosters, selected policies and reported event metrics."""
import csv
import hashlib
import itertools
import json
from collections import defaultdict

import numpy as np

from nested_b4 import BASE, CACHE, OUT, code_hashes, signals, evidence
from src.benchmark.fa_calibration import subject


def load(name):
    return json.loads((OUT / name).read_text())


def evaluate_alarm(active, intervals):
    # Independent event accounting on a single file. Use half-open intervals.
    raw = np.flatnonzero(np.diff(np.r_[False,active,False].astype(int))).reshape(-1,2)
    merged = []
    for a,b in raw:
        if merged and a - merged[-1][1] < 30:
            merged[-1][1] = b
        else:
            merged.append([a,b])
    offsets = []
    for a,b in intervals:
        ids = np.flatnonzero(active[a:b])
        offsets.append(int(ids[0]) if ids.size else None)
    fa = strict = 0
    for a,b in merged:
        for i in range(a,b,300):
            end = min(i+300,b)
            fa += not any(i < stop+30 and end > start-30 for start,stop in intervals)
            strict += not any(i < stop and end > start for start,stop in intervals)
    return offsets, fa, strict


def audit():
    design = load("design.json")
    assert code_hashes() == design["hashes"]
    groups = design["groups"]
    inputs = load("inputs.json")
    assert inputs["groups"] == groups
    assert inputs["feature_sha256"] == design["hashes"]["b4_candidates.py"]
    assert len(set(map(subject,groups))) == 23 and groups["chb01"] == groups["chb21"]
    source = inputs["source"]
    assert source == json.loads((BASE/"protocol.json").read_text())["folds"]
    assert json.loads((BASE/"audit.json").read_text())["matches"] == 0
    for size in (1,2):
        for omit in itertools.combinations(range(5),size):
            folder = "omit-"+"-".join(map(str,omit))
            roster = load(folder+"/roster.json")
            fit = set(roster["training"])
            held = set(roster["predicted"])
            assert fit | held == set(groups)
            assert not set(map(subject,fit)) & set(map(subject,held))
            assert held == {c for c,g in groups.items() if g in omit}
    plans = load("locked.json")
    with (OUT/"inner.csv").open() as f:
        calibration = list(csv.DictReader(f))
    assert len(calibration)==90
    totals = defaultdict(list)
    false = defaultdict(int)
    strict = defaultdict(int)
    seconds = background = files = 0
    for case, records in source.items():
        outer = groups[case]
        candidates = [row for row in calibration if int(row["outer"]) == outer]
        assert all(int(row["fa"]) <= float(row["hours"]) for row in candidates)
        chosen = max(candidates,key=lambda r: (int(r["hits"])+1.5*(r["model"]=="joint"),
                                               -int(r["rule"].split("_")[1]),-int(r["alarm_s"])))
        plan = plans[str(outer)]
        assert all(str(plan["nested"][k]) == chosen[k] for k in ("model","rule","threshold"))
        for name in records["files"]:
            with np.load(BASE/(name+".npz")) as ref:
                y = ref["cat"] == 4
            files += 1
            seconds += len(y)
            background += int((~y).sum())
            intervals = np.flatnonzero(np.diff(np.r_[False,y,False].astype(int))).reshape(-1,2)
            pred = np.load(OUT/f"omit-{outer}"/(name+".npy"))
            assert pred.shape == (len(y),2)
            assert np.load(CACHE/(name+".npy"),mmap_mode="r").shape == (len(y),50)
            with np.load(OUT/"alarms"/(name+".npz")) as z:
                assert set(z.files) == set(plan)
                for method, rule in plan.items():
                    alarm = z[method]
                    scores = evidence(pred)[rule["model"]]
                    expected = signals(scores)[rule["rule"]] >= rule["threshold"]
                    np.testing.assert_array_equal(alarm, expected)
                    offsets, fa, strict_fa = evaluate_alarm(alarm,intervals)
                    totals[method].extend(offsets)
                    false[method] += fa
                    strict[method] += strict_fa
    assert (files,seconds)==(474,2491198)
    with (OUT/"summary.csv").open() as f:
        table = {r["model"]:r for r in csv.DictReader(f) if r["case"]=="all"}
    assert set(table) == set(totals)
    for method, offsets in totals.items():
        r = table[method]
        hits = [d for d in offsets if d is not None]
        assert len(offsets)==174 and len(hits)==int(r["hits"]) and false[method]==int(r["fa"])
        assert np.isclose(float(r["median"]), np.median(hits))
        assert np.isclose(float(r["fa_h"]), false[method]*3600/background)
        assert np.isclose(float(r["strict_fa_h"]), strict[method]*3600/background)
    result = dict(files=files,seconds=seconds,models_checked=sorted(table),
                  group_rosters=15,alarms_checked=files*len(table),seizures=174,
                  unique_subjects=23,source_sha256=hashlib.sha256((OUT/"inputs.json").read_bytes()).hexdigest())
    print(result)
    (OUT/"audit.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    audit()
