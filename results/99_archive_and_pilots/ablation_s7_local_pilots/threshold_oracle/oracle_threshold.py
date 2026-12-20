import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/NCKH/dtdgc-ssffn")
from src.fa_calibration import Case, STATS, choose

R = Path("D:/NCKH/dtdgc-ssffn/results/05_ablation_chb_s7")
RUNS = {"DTDGC gốc": "dtdgc_logit", "V1": "v1_full", "EEGNet": "eegnet"}
MODEL = sys.argv[1] if len(sys.argv) > 1 else "PS"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else None
idx = {s: i for i, s in enumerate(STATS)}
result = {}
for name, run in RUNS.items():
    cal = json.loads((R / run / "calibration" / "calibration.json").read_text())[MODEL]
    lopo = {b: cal[f"{b}FA/h"]["summary"] for b in ("1", "2")}
    pooled_oracle = {b: cal["oracle_all_cases"][f"{b}FA/h"] for b in ("1", "2")}
    per = {b: {"detected": 0, "seizures": 0, "fa": 0, "hours": 0.0} for b in ("1", "2")}
    for f in sorted((R / run / "results").glob("chb*_probs.npz")):
        c = Case(f)
        if MODEL not in c.tail:
            continue
        g = c.grid(MODEL)
        for b in ("1", "2"):
            i, j, t = choose(g, float(b))
            row = g[i, j, t]
            per[b]["detected"] += row[idx["detected"]]
            per[b]["seizures"] += row[idx["seizures"]]
            per[b]["fa"] += row[idx["false_alarms"]]
            per[b]["hours"] += row[idx["hours"]]
    result[name] = {b: {"lopo_sens": lopo[b]["sensitivity"], "lopo_fah": lopo[b]["fa_per_hour"],
                        "shared_oracle_sens": pooled_oracle[b]["sensitivity"],
                        "shared_oracle_fah": pooled_oracle[b]["fa_per_hour"],
                        "per_patient_oracle_sens": per[b]["detected"] / per[b]["seizures"],
                        "per_patient_oracle_fah": per[b]["fa"] / per[b]["hours"]} for b in ("1", "2")}
    print(name, json.dumps(result[name]), flush=True)
if OUT:
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
