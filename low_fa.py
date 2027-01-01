"""Lower alarm operating points for the fixed patient-specific nested B4 run."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np

import nested_b4 as base
from low_fa_rules import signals
from src.benchmark.fa_calibration import (
    Case, COLLAR_S, MAX_ALARM_S, MERGE_S, PAD, merge, overlaps, runs, split_long, subject,
)
from verify_low_fa_inputs import PROOF

OUT = Path("runs/low-fa")
BUDGETS = {"primary": .50, "threshold_only": .50, "conservative": .35, "relaxed": .65}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    meta = json.loads((base.OUT / "inputs.json").read_text())
    groups, source = meta["groups"], meta["source"]
    spec = json.loads((base.OUT / "design.json").read_text())
    if (groups != base.assignments() or source != base.manifest()
            or spec["hashes"] != base.code_hashes() or spec["groups"] != groups):
        raise ValueError("Frozen sources changed")
    return groups, source


def check_source(outer, case, name, groups):
    if (not name.startswith(case + "_") and not
            (case == "chb17" and name.startswith(("chb17a_", "chb17b_", "chb17c_")))):
        raise ValueError(f"Mislabeled file {name}")
    if subject(case) in {subject(c) for c in groups if groups[c] == outer}:
        raise ValueError(f"Outer subject {case} cannot enter calibration")


def check_proof(groups, source):
    # Bind calibration to the exact saved predictions independently refitted
    # with all excluded groups' labels blocked.
    proof = json.loads(PROOF.read_text())
    required = {k for size in (1,2) for k in itertools.combinations(range(base.FOLDS),size)}
    if len(proof) != len(required) or {tuple(r["excluded"]) for r in proof} != required:
        raise ValueError("Incomplete refits")
    for row in proof:
        omitted = row["excluded"]
        held = sorted(c for c, g in groups.items() if g in omitted)
        folder = base.OUT / ("omit-" + "-".join(map(str,omitted)))
        h = hashlib.sha256()
        for name in base.files_for(source, held):
            h.update(name.encode())
            h.update(np.load(folder/(name+".npy")).tobytes())
        if h.hexdigest() != row["sha256"]:
            raise ValueError(f"Prediction mismatch in {folder}")


def target_for(ys):
    return (*runs(base.packed(ys)), sum(int((~y).sum()) for y in ys)/3600)


def thresholds(arrays, target):
    a, b, hours = target
    values = np.concatenate([np.pad(x.astype(float),(0,PAD),constant_values=-np.inf)
                             for x in arrays])
    # At most 5% of non-seizure time in merged alarms. A denser set of raw
    # crossings cannot satisfy the cap. Keep all tied scores together.
    limit = max(1,int(hours*3600*.05))
    top = np.partition(values,-limit)[-limit:]
    ids = np.flatnonzero(values >= top.min())
    v = values[ids]
    # Search ranks, because merging alarms makes the FA rate nonmonotone.
    # The no-crossing fallback never relaxes the budget.
    grid = [dict(threshold=float(np.nextafter(values.max(),np.inf)), hits=0,
                 fa=0, strict_fa=0, hours=hours, seizures=len(a), alarm_s=0)]
    order = np.sort(top)[::-1]
    ranks = np.unique(np.rint(np.linspace(0,1,257)**2*(limit-1)).astype(int))
    for t in np.unique(order[ranks]):
        active = ids[v >= t]
        if len(active) > limit:
            continue
        gaps = np.flatnonzero(np.diff(active)>1)
        start = active[np.r_[0,gaps+1]]
        end = active[np.r_[gaps,len(active)-1]]+1
        left, right = split_long(*merge(start,end,MERGE_S),MAX_ALARM_S)
        seconds = int((right-left).sum())
        if seconds > .05*3600*hours:
            continue
        grid.append(dict(threshold=float(t),hits=int(overlaps(a,b,start,end).sum()),
                         fa=int((~overlaps(left,right,a-COLLAR_S,b+COLLAR_S)).sum()),
                         strict_fa=int((~overlaps(left,right,a,b)).sum()),
                         hours=hours,seizures=len(a),alarm_s=seconds))
    return grid


def choose(grids, budget):
    eligible = [dict(rule=k,**r) for k,rows in grids.items() for r in rows
                if r["strict_fa"] < budget*r["hours"]]
    # Prefer the original rule within one hit of the best detection count.
    # The constraint on false alarms is fixed even if sensitivity falls short.
    return max(eligible,key=lambda r: (r["hits"]+1.5*(r["rule"]=="absolute_4"),
                                       -r["strict_fa"],-r["alarm_s"]))


def calibrate(outer, groups, source):
    cases = base.training_cases(groups,(outer,))
    streams, ys = {}, []
    for c, name, d in base.predictions_for(outer, cases, groups, source):
        check_source(outer,c,name,groups)
        y = base.labels(name)
        if len(y) != len(d):
            raise ValueError(name)
        ys.append(y)
        for key, score in signals(d).items():
            streams.setdefault(key,[]).append(score)
    target = target_for(ys)
    grids = {key:thresholds(values,target) for key,values in streams.items()}
    selected, candidates = {}, []
    for method,budget in BUDGETS.items():
        family = {"absolute_4":grids["absolute_4"]} if method=="threshold_only" else grids
        selected[method] = choose(family,budget)
        for k in family:
            candidates.append(dict(outer=outer,method=method,budget=budget,
                                   **choose({k:grids[k]},budget)))
    return selected,candidates


def issue(out,groups,source):
    # Freeze all decisions before opening even the single-omission logits
    # for alarm generation. The earlier proof scan checks bytes only.
    plans = json.loads((out/"locked.json").read_text())
    dest = out/"alarms"
    dest.mkdir()
    h = hashlib.sha256()
    for outer in sorted(set(groups.values())):
        held = sorted(c for c in groups if groups[c]==outer)
        for c, name, d in base.predictions_for(outer,held,groups,source):
            scores = signals(d)
            alarms = {m:scores[p["rule"]] >= p["threshold"]
                      for m,p in plans[str(outer)].items()}
            path = dest/(name+".npz")
            np.savez_compressed(path, **alarms)
            h.update(name.encode())
            h.update(path.read_bytes())
    base.atomic(out/"sealed.json",dict(policy=digest(out/"locked.json"),alarms=h.hexdigest()))


def evaluate(out,groups,source):
    rows, table = [], []
    for c, group in groups.items():
        for name in source[c]["files"]:
            ref = Case(base.BASE / (name + ".npz"))
            with np.load(out/"alarms"/(name+".npz")) as z:
                for method in BUDGETS:
                    rows.append(dict(case=c,fold=group,file=name,model=method,
                                     **base.measure(ref,z[method])))
    for c in [*source,"all"]:
        for method in BUDGETS:
            subset = [r for r in rows if r["model"] == method and c in ("all",r["case"])]
            stats = base.summary(subset)
            table.append(dict(case=c,model=method,**stats))
            if c=="all":
                if len(subset)!=474 or stats["n"]!=174 or abs(stats["hours"]-689.1858333333333)>1e-6:
                    raise ValueError("Incomplete run")
                print(method,stats,flush=True)
    base.write_csv(out/"events.csv",rows)
    base.write_csv(out/"summary.csv",table)


def run(out):
    groups,source = inputs()
    out.mkdir(parents=True,exist_ok=False)
    base.atomic(out/"design.json",dict(groups=groups,primary="primary",budgets=BUDGETS,
        constraint="strict FA/h below budget, merged alarm time <=5% of non-seizure hours",
        target=">=80% sensitivity and <0.70 FA/h pooled",source=str(base.OUT),
        hashes={str(p):digest(p) for p in (PROOF,Path("low_fa.py"),Path("low_fa_rules.py"),
                Path("verify_low_fa_inputs.py"), base.OUT/"design.json",base.OUT/"inputs.json")}))
    check_proof(groups,source)
    plans, grid = {}, []
    for g in sorted(set(groups.values())):
        plans[g], candidates = calibrate(g,groups,source)
        grid.extend(candidates)
        print("calibrated",g,flush=True)
    base.write_csv(out/"inner.csv",grid)
    base.atomic(out/"locked.json",plans)
    issue(out,groups,source)
    evaluate(out,groups,source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=OUT)
    run(parser.parse_args().out)

