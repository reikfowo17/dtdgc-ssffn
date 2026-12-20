import json
import sys
from pathlib import Path

import numpy as np
import torch

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
MODE = sys.argv[3] if len(sys.argv) > 3 else "raw"
sys.path.insert(0, str(REPO))

from src.author_protocol import CATEGORIES, FS, TASK_MAPS, add_noise, draw_test, draw_training, pooled_split, test_pools
from src.author_run import SPLITS, clips_for, plan_case
from src.paper_run import Normalizer

case_dir = REPO / "data" / "chb01"
text = (case_dir / "chb01-summary.txt").read_text(encoding="utf-8")
seed = 7
spans, eps, labels, train_files, test_files, support, pools, train_sources = plan_case(text, "chb01", None, seed, case_dir)
names = [s.filename for s in spans]


BANDS = ((0.5, 4), (4, 8), (8, 12), (12, 30), (30, 50))


def features(x):
    if MODE == "raw":
        return x.reshape(len(x), -1)
    power = np.abs(np.fft.rfft(x, axis=-1)) ** 2
    freqs = np.fft.rfftfreq(x.shape[-1], 1 / FS)
    bp = np.stack([power[..., (freqs >= lo) & (freqs < hi)].sum(-1) for lo, hi in BANDS], -1)
    return np.log(bp + 1e-8).reshape(len(x), -1).astype(np.float32)


def nearest(train_x, train_c, test_x):
    f_train, f_test = features(train_x), features(test_x)
    mu, sd = f_train.mean(0), f_train.std(0) + 1e-6
    a = torch.from_numpy((f_train - mu) / sd)
    b = torch.from_numpy((f_test - mu) / sd)
    out = []
    for i in range(0, len(b), 256):
        out.append(torch.cdist(b[i:i + 256], a).argmin(1))
    return train_c[torch.cat(out).numpy()]


results = {}
for split in ("email", "pool-train-augment", "pool-all-augment", "pool-all-overlap"):
    if SPLITS[split] is None:
        rows, _ = draw_training(pools, seed)
    else:
        scope, mode = SPLITS[split]
        files = sorted({f for fs in train_sources.values() for f in fs}, key=names.index)
        if scope == "all":
            files = sorted(set(files) | set(test_files) | set(support), key=names.index)
        rows, test_rows, _ = pooled_split(spans, labels, files, seed, mode)
    x = clips_for(case_dir, [(f, s) for f, s, _, _ in rows])
    x = add_noise(x, np.array([n for *_, n in rows]), np.random.default_rng(seed + 1), 0.1)
    train_c = np.array([c for _, _, c, _ in rows])
    norm = Normalizer("train")
    norm.fit(x)
    x = norm(x).astype(np.float32)
    if SPLITS[split] is not None:
        t = add_noise(clips_for(case_dir, [(f, s) for f, s, _, _ in test_rows]), np.array([n for *_, n in test_rows]),
                      np.random.default_rng(seed + 2), 0.1)
        pred_c = nearest(x, train_c, norm(t).astype(np.float32))
        true_c = np.array([c for _, _, c, _ in test_rows])
        draws = {task: [(pred_c, true_c)] for task in (2, 3, 5)}
    else:
        draws = {}
        for task in (2, 3, 5):
            tp, _ = test_pools(spans, labels, test_files, support, task)
            flat = [w for c in range(5) for w in tp[c]]
            flat_c = np.concatenate([np.full(len(tp[c]), c) for c in range(5)])
            idx = [draw_test(tp, task, seed + 1000 + r) for r in range(20)]
            union = np.unique(np.concatenate(idx))
            t = norm(clips_for(case_dir, [(flat[k][0], flat[k][1] * FS) for k in union])).astype(np.float32)
            pred_u = dict(zip(union.tolist(), nearest(x, train_c, t).tolist()))
            draws[task] = [(np.array([pred_u[k] for k in d]), flat_c[d]) for d in idx]
    out = {}
    for task in (2, 3, 5):
        m = np.array(TASK_MAPS[task])
        acc = [float((m[p] == m[c]).mean()) for p, c in draws[task]]
        out[f"{task}class"] = {"mean": float(np.mean(acc)), "std": float(np.std(acc)), "draws": len(acc)}
    p, c = draws[5][0]
    out["per_category_recall_5class"] = {CATEGORIES[k]: float((p[c == k] == k).mean()) for k in range(5) if (c == k).any()}
    results[split] = out
    print(split, json.dumps(out), flush=True)
    (OUT / f"knn_{MODE}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
