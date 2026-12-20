import json
import sys
from pathlib import Path

import numpy as np
import torch

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
MATCH = len(sys.argv) > 3 and sys.argv[3] == "class"
sys.path.insert(0, str(REPO))

from src.author_protocol import FS, TASK_MAPS, add_noise, pooled_split
from src.author_run import SPLITS, clips_for, plan_case
from src.paper_run import Normalizer

BANDS = ((0.5, 4), (4, 8), (8, 12), (12, 30), (30, 50))
case_dir = REPO / "data" / "chb01"
text = (case_dir / "chb01-summary.txt").read_text(encoding="utf-8")
seed = 7
spans, eps, labels, train_files, test_files, support, pools, train_sources = plan_case(text, "chb01", None, seed, case_dir)
names = [s.filename for s in spans]


def features(x):
    power = np.abs(np.fft.rfft(x, axis=-1)) ** 2
    freqs = np.fft.rfftfreq(x.shape[-1], 1 / FS)
    bp = np.stack([power[..., (freqs >= lo) & (freqs < hi)].sum(-1) for lo, hi in BANDS], -1)
    return np.log(bp + 1e-8).reshape(len(x), -1).astype(np.float32)


results = {}
for split in ("pool-all-overlap", "pool-all-augment"):
    scope, mode = SPLITS[split]
    files = sorted({f for fs in train_sources.values() for f in fs}, key=names.index)
    files = sorted(set(files) | set(test_files) | set(support), key=names.index)
    rows, test_rows, _ = pooled_split(spans, labels, files, seed, mode)
    x = clips_for(case_dir, [(f, s) for f, s, _, _ in rows])
    x = add_noise(x, np.array([n for *_, n in rows]), np.random.default_rng(seed + 1), 0.1)
    t = add_noise(clips_for(case_dir, [(f, s) for f, s, _, _ in test_rows]), np.array([n for *_, n in test_rows]),
                  np.random.default_rng(seed + 2), 0.1)
    norm = Normalizer("train")
    norm.fit(x)
    fa, fb = features(norm(x).astype(np.float32)), features(norm(t).astype(np.float32))
    mu, sd = fa.mean(0), fa.std(0) + 1e-6
    dist = torch.cdist(torch.from_numpy((fb - mu) / sd), torch.from_numpy((fa - mu) / sd)).numpy()
    train_c = np.array([c for _, _, c, _ in rows])
    true_c = np.array([c for _, _, c, _ in test_rows])
    file_idx = {f: i for i, f in enumerate(names)}
    tr_f = np.array([file_idx[f] for f, *_ in rows])
    tr_s = np.array([s for _, s, _, _ in rows]) / FS
    te_f = np.array([file_idx[f] for f, *_ in test_rows])
    te_s = np.array([s for _, s, _, _ in test_rows]) / FS
    same_file = te_f[:, None] == tr_f[None, :]
    gap = np.abs(te_s[:, None] - tr_s[None, :])
    out = {}
    rng = np.random.default_rng(0)
    for delta in ((1, 5, 30, 60, 300) if MATCH else (-1, 0, 1, 5, 30, 60, 300)):
        mask = same_file & (gap <= delta) if delta >= 0 else np.zeros_like(same_file)
        removed = float(mask.sum(1).mean())
        d = np.where(mask, np.inf, dist)
        pred = train_c[d.argmin(1)]
        ok = np.isfinite(d.min(1))
        ctrl = []
        for r in range(5):
            rmask = np.zeros_like(mask)
            for i in range(len(rmask)):
                k = int(mask[i].sum())
                if k:
                    same = np.flatnonzero(train_c == true_c[i]) if MATCH else np.arange(len(rows))
                    rmask[i, rng.choice(same, min(k, len(same)), replace=False)] = True
            ctrl.append(train_c[np.where(rmask, np.inf, dist).argmin(1)])
        row = {"removed_per_test_window": removed, "test_windows_with_neighbours": int(ok.sum())}
        for task in (2, 3, 5):
            m = np.array(TASK_MAPS[task])
            row[f"{task}class"] = float((m[pred] == m[true_c]).mean())
            row[f"{task}class_random_removal"] = float(np.mean([(m[p] == m[true_c]).mean() for p in ctrl]))
        out[str(delta)] = row
        print(split, delta, json.dumps(row), flush=True)
    results[split] = out
    (OUT / ("knn_gap_classmatched.json" if MATCH else "knn_gap.json")).write_text(json.dumps(results, indent=1), encoding="utf-8")
