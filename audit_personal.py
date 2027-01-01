"""Independent checks against EDF data and stored paired alarms. No fitting."""
import csv
import hashlib
import json
import mmap
import re
import sys
import time
from pathlib import Path

import numpy as np


def edf_windows(path, lo=0, hi=None):
    # Hash whole digital EDF data records at whole-second boundaries, without filtering.
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        hdr = int(m[184:192])
        n = int(m[252:256])
        secs = int(m[236:244])
        assert float(m[244:252]) == 1
        sizes = [int(m[256+216*n+8*i:264+216*n+8*i])*2 for i in range(n)]
        stride = sum(sizes)
        assert len(m) == hdr + secs*stride
        for i in range(lo, secs if hi is None else hi):
            j = hdr + i*stride
            raw = m[j:j+stride]
            yield hashlib.blake2b(raw, digest_size=16).digest(), raw.count(0) == stride


def intervals(case):
    path, = Path("data").rglob(case + "-summary.txt")
    annotations = {}
    for block in path.read_text().split("File Name: ")[1:]:
        name = block.split()[0]
        times = list(map(int, re.findall(r"(?:Start|End) Time:\s*(\d+) seconds", block)))
        n = int(re.search(r"Number of Seizures in File:\s*(\d+)", block)[1])
        assert len(times) == 2*n
        annotations[name] = list(zip(times[::2], times[1::2]))
    return annotations


def verify(out, wait=False):
    p = json.loads((out / "protocol.json").read_text())
    folds = p["folds"]
    paths = {x.name: x for x in Path("data").rglob("chb*.edf")}
    train = {}
    total = 0
    overlap = []
    silent = 0
    for c, fold in folds.items():
        annotations = intervals(c)
        assert fold["cut"] == annotations[fold["train"]][0][1]
        assert fold["files"][0] == fold["train"]
        if fold["earlier_background"]:
            assert annotations[fold["earlier_background"]] == []
        if not p["matched"]:
            excluded = {"chb01","chb21"} if c in ("chb01","chb21") else {c}
            assert set(fold["sources"]) == set(folds) - excluded
        for i, key in enumerate(edf_windows(paths[fold["train"]], hi=fold["cut"])):
            train[key] = (fold["train"], i)
        if fold["earlier_background"]:
            name = fold["earlier_background"]
            with paths[name].open("rb") as f:
                size = int(f.read(256)[236:244])
            for i,key in enumerate(edf_windows(paths[name], size+fold["cut"]-300)):
                train[key] = (name,i+size+fold["cut"]-300)
    for c, fold in folds.items():
        annotations = intervals(c)
        for j, name in enumerate(fold["files"]):
            start = 0 if j else fold["cut"]
            n = 0
            for i,key in enumerate(edf_windows(paths[name], start)):
                silent += int(key[1])
                if key in train:
                    overlap.append((name,start+i,train[key],key[1]))
                n += 1
            total += n
            if wait:
                while not (out / (name+".json")).exists():
                    time.sleep(10)
            with np.load(out / (name+".npz")) as z:
                assert len(z.files) == 22 and all(z[k].shape == (n,) for k in z.files)
                events = [int(i) for i in np.flatnonzero(np.diff(np.r_[0,z["cat"]>0,0]))]
                expected = [t-start for pair in annotations.get(name, []) if pair[0] >= start for t in pair]
                assert events == expected, (name, events, expected)
                rows = json.loads((out / (name+".json")).read_text())
                assert len(rows) == 20
                for row in rows:
                    assert row["start"] == start and row["seconds"] == n
                    mask = z[row["arm"]+"_"+row["seed"]]
                    offsets = []
                    for a,b in zip(events[::2],events[1::2]):
                        hits = np.flatnonzero(mask[a:b])
                        offsets.append(int(hits[0]) if hits.size else None)
                    assert offsets == row["offsets"]
        print(c, total, "seconds checked", flush=True)
    with (out / "summary.csv").open() as f:
        groups = [r for r in csv.DictReader(f) if r["case"]=="all"]
    assert len(groups) == 20 and len({(r["hours"],r["n"]) for r in groups}) == 1
    data = dict(checked_seconds=total, distinct_prefix_seconds=len(train),
                silent_test_seconds=silent, matches=len(overlap), nonzero_matches=sum(not r[-1] for r in overlap), examples=overlap[:10], paired_groups=len(groups))
    (out / "audit.json").write_text(json.dumps(data,indent=2))
    print(data)


if __name__ == "__main__":
    verify(Path(sys.argv[1]), "--wait" in sys.argv)
