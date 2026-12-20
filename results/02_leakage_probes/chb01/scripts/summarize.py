import json
import os
import sys

import numpy as np

p = sys.argv[1]
arch = sys.argv[2]
tasks = [int(t) for t in sys.argv[3].split(",")]
suffixes = sys.argv[4].split(",")
for split in ("email", "pool-train-augment", "pool-all-overlap"):
    row = []
    for t in tasks:
        v = []
        for suf in suffixes:
            suf = "" if suf == "-" else suf
            f = os.path.join(p, f"{arch}_{split}_{t}class{suf}.json")
            if os.path.exists(f):
                v.append(json.load(open(f))["test_500s"]["metrics"]["accuracy"]["mean"] * 100)
        row.append(f"{np.mean(v):.1f} ± {np.std(v):.1f} ({' / '.join(f'{x:.1f}' for x in v)})" if v else "-")
    print(split, " | ".join(row))
