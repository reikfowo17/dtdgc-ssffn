"""Check for exact repeated digital EDF records between people.

Include both labeled prefixes and all later intervals, since other subjects'
later intervals can now enter meta training. Count silent samples separately.
"""
from pathlib import Path
import json
import numpy as np

from audit_personal import edf_windows

ROOT = Path("runs/nested-b4")


def audit():
    spec = json.loads((ROOT / "inputs.json").read_text())
    paths = {p.name:p for p in Path("data").rglob("chb*.edf")}
    data = []
    silent = total = 0
    for case, info in spec["source"].items():
        rows = []
        for name in [info["earlier_background"], *info["files"]]:
            if name is None:
                continue
            start = 0
            if name == info["earlier_background"]:
                with paths[name].open("rb") as f:
                    start = int(f.read(256)[236:244]) - (300 - info["cut"])
            for key, blank in edf_windows(paths[name], start):
                total += 1
                if blank:
                    silent += 1
                else:
                    rows.append(key)
        ids = np.unique(np.array(rows, dtype="V16"))
        group = spec["groups"][case]
        data.append((case,group,ids))
        print(case,total,flush=True)
    ids = np.concatenate([d[2] for d in data])
    groups = np.concatenate([np.full(len(d[2]), d[1], dtype=np.uint8) for d in data])
    order = np.argsort(ids)
    ids, groups = ids[order], groups[order]
    shared = np.unique(ids[:-1][(ids[:-1]==ids[1:]) & (groups[:-1]!=groups[1:])])
    result = dict(total_seconds=total, silent_seconds=silent, cross_group_nonzero_matches=len(shared))
    assert total == 2491198 + 65151
    print(result)
    (ROOT / "raw-audit.json").write_text(json.dumps(result,indent=2))


if __name__ == "__main__":
    audit()
