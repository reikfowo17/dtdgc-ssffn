"""Block outer data during calibration replay, and validate alarms and metrics."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

import low_fa as lf
from audit_nested import evaluate_alarm
from audit_personal import intervals
from src.benchmark.fa_calibration import subject

OUT = lf.OUT


def load(name):
    return json.loads((OUT/name).read_text())


def verify_fold(outer, groups, source):
    # Whitelist only the calibration files and their exact double-exclusion
    # caches. This guards at the np.load boundary, including indirect reads.
    allowed = set()
    for c,inner in groups.items():
        if inner == outer:
            continue
        folder = "omit-"+"-".join(map(str,sorted((outer,inner))))
        for f in source[c]["files"]:
            allowed.add(lf.base.OUT/folder/(f+".npy"))
            allowed.add(lf.base.BASE/(f+".npz"))
    visited = set()
    read = np.load

    def guarded(path,*args,**kwargs):
        if Path(path) not in allowed:
            raise PermissionError(f"Forbidden data path {path}")
        visited.add(Path(path))
        return read(path,*args,**kwargs)

    with patch.object(np,"load",guarded):
        decisions, candidates = lf.calibrate(outer,groups,source)
    assert visited == allowed
    assert decisions == load("locked.json")[str(outer)]
    assert all(r["strict_fa"] < r["hours"] * r["budget"] for r in candidates)
    return dict(fold=outer,allowed_files=len(visited)//2,decisions_reproduced=True)


def verify():
    groups,source = lf.inputs()
    design, seal, plans = load("design.json"),load("sealed.json"),load("locked.json")
    assert design["groups"]==groups and design["budgets"]==lf.BUDGETS
    for path, h in design["hashes"].items():
        assert lf.digest(Path(path)) == h
    lf.check_proof(groups,source)
    isolation = [verify_fold(g,groups,source) for g in sorted(set(groups.values()))]
    assert seal["policy"]==lf.digest(OUT/"locked.json")
    with (OUT/"events.csv").open() as f:
        events = {(r["file"],r["model"]):r for r in csv.DictReader(f)}
    assert len(events) == 474*len(lf.BUDGETS)
    h = hashlib.sha256()
    lengths, labels = 0,0
    for outer in sorted(set(groups.values())):
        for c in sorted(k for k,g in groups.items() if g==outer):
            truth = intervals(c)
            for j,f in enumerate(source[c]["files"]):
                start = 0 if j else source[c]["cut"]
                iv = [(a-start,b-start) for a,b in truth.get(f,[]) if a>=start]
                labels += len(iv)
                path = OUT/"alarms"/(f+".npz")
                h.update(f.encode())
                h.update(path.read_bytes())
                p = np.load(lf.base.OUT/f"omit-{outer}"/(f+".npy"))
                lengths += len(p)
                signal = lf.signals(p)
                # A deterministic truncation cut for every file, all rules.
                end = len(p)//2
                for rule,score in lf.signals(p[:end]).items():
                    np.testing.assert_array_equal(score,signal[rule][:end])
                with np.load(path) as z:
                    assert set(z.files)==set(lf.BUDGETS)
                    for name in z.files:
                        cfg = plans[str(outer)][name]
                        alarm = z[name]
                        np.testing.assert_array_equal(alarm,signal[cfg["rule"]]>=cfg["threshold"])
                        offsets,fa,strict = evaluate_alarm(alarm,iv)
                        r = events[f,name]
                        assert (str(offsets),fa,strict)==(r["offsets"],int(r["fa"]),int(r["strict_fa"]))
                        assert abs(float(r["hours"])*3600-(len(p)-sum(b-a for a,b in iv)))<1e-6
    assert seal["alarms"]==h.hexdigest()
    assert (lengths,labels)==(2491198,174)
    report = dict(isolation=isolation, checked_seconds=lengths, checked_events=labels,
                  streams=len(events), truncation_checks=474*len(signal),
                  refit_rosters=15, seals_match=True)
    lf.base.atomic(OUT/"audit.json",report)
    print(report)


def compare():
    def read_rows(path,model):
        with path.open() as f:
            rows = [r for r in csv.DictReader(f) if r["case"]!="all" and r["model"]==model]
        by_person = {}
        for r in rows:
            person = subject(r["case"])
            by_person.setdefault(person,np.zeros(4))
            by_person[person] += [float(r[k]) for k in ("hits","n","fa","hours")]
        assert len(rows)==24 and len(by_person)==23
        return np.stack([by_person[c] for c in sorted(by_person)])

    baseline = read_rows(lf.base.OUT/"summary.csv","nested")
    draws = np.random.default_rng(7).integers(23,size=(20000,23))
    result = []
    for method in lf.BUDGETS:
        a = read_rows(OUT/"summary.csv",method)
        np.testing.assert_array_equal(a[:,[1,3]],baseline[:,[1,3]])
        samples = a[draws].sum(1)
        previous = baseline[draws].sum(1)
        ci = np.percentile(samples[:,[0,2]]/samples[:,[1,3]],(2.5,97.5),axis=0)
        delta = np.percentile((samples-previous)[:,2]/samples[:,3],(2.5,97.5))
        result.append(dict(model=method,sens_lo=ci[0,0],sens_hi=ci[1,0],
                           rate_lo=ci[0,1],rate_hi=ci[1,1],
                           change_lo=delta[0],change_hi=delta[1],
                           fewer_fa=int(sum(a[:,2]<baseline[:,2])),
                           under_cap=int(sum(a[:,2]<.7*a[:,3])),
                           both=int(sum((a[:,0]>=.8*a[:,1]) & (a[:,2]<.7*a[:,3])))))
    lf.base.write_csv(OUT/"subjects.csv",result)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    OUT = parser.parse_args().out
    verify()
    compare()

