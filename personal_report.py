"""Paired subject bootstrap for the full rapid B4 experiment."""
import csv
from pathlib import Path

import numpy as np

from src.benchmark.fa_calibration import subject


def paired(path):
    with path.open() as f:
        rows = [r for r in csv.DictReader(f) if r["case"] != "all" and r["seed"] == "mean"]
    people = sorted({subject(r["case"]) for r in rows})
    values = {}
    for row in rows:
        arm = values.setdefault(row["arm"], np.zeros((len(people), 4)))
        arm[people.index(subject(row["case"]))] += [float(row[k]) for k in ("hits","n","fa","hours")]
    assert len(people) == 23 and len(rows) == 120
    samples = np.random.default_rng(7).integers(len(people), size=(10000, len(people)))
    for arm, ref in [("PS","CP"), ("FT60","CP"), ("FT180","CP"), ("FT300","CP"), ("FT300","PS")]:
        a, b = values[arm], values[ref]
        np.testing.assert_array_equal(a[:,[1,3]], b[:,[1,3]])
        for metric, i, scale in [("sensitivity_pp",0,100), ("fa_per_hour",2,1)]:
            d, denom = a[:,i]-b[:,i], a[:,i+1]
            series = scale*d[samples].sum(1)/denom[samples].sum(1)
            lo, hi = np.percentile(series,[2.5,97.5])
            yield dict(arm=arm, reference=ref, metric=metric, difference=scale*d.sum()/denom.sum(),
                       lower=lo, upper=hi, higher=sum(d>0), same=sum(d==0), lower_count=sum(d<0))


if __name__ == "__main__":
    out = Path("runs/b4-personal")
    rows = list(paired(out/"summary.csv"))
    with (out/"paired.csv").open("w",newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
