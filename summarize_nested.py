"""Aggregate evaluation and paired-by-subject descriptive uncertainty."""
import csv
import json
from pathlib import Path
import numpy as np

OUT = Path("runs/nested-b4")


def tables():
    with (OUT/"summary.csv").open() as f:
        table = list(csv.DictReader(f))
    groups = json.loads((OUT/"design.json").read_text())["groups"]
    cases = sorted(set(groups) - {"chb21"})
    sample = np.random.default_rng(7).integers(len(cases),size=(20000,len(cases)))
    result = []
    stats = []
    for arm in ("nested","joint","tree","mlp"):
        t = {r["case"]:r for r in table if r["model"]==arm and r["case"]!="all"}

        def values(c):
            return np.array([float(t[c][k]) for k in ("hits","n","fa","hours")])

        a = np.stack([values(c)+(values("chb21") if c=="chb01" else 0) for c in cases])
        b = a[sample].sum(1)
        ci = np.percentile(b[:,[0,2]]/b[:,[1,3]],(2.5,97.5),axis=0)
        hits,n,fa,hours = a.sum(0)
        stats.append(dict(model=arm, hits=int(hits), seizures=int(n), fa=int(fa), hours=hours,
                          sensitivity=hits/n, sensitivity_low=ci[0,0], sensitivity_high=ci[1,0],
                          fa_h=fa/hours, fa_low=ci[0,1], fa_high=ci[1,1],
                          subjects_with_both=int(sum((a[:,2]<=a[:,3]) & (a[:,0]>=.8*a[:,1])))))
        for g in sorted(set(groups.values())):
            hits,n,fa,h = np.sum([values(c) for c in t if groups[c]==g], axis=0)
            result.append(dict(model=arm,fold=g,hits=int(hits),seizures=int(n),
                               sensitivity=hits/n,fa=int(fa),hours=h,fa_h=fa/h))
    for name, rows in [("folds",result),("subjects",stats)]:
        with (OUT/(name+".csv")).open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    tables()
