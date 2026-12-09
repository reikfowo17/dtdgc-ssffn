"""Train/evaluate DTDGC-SSFFN on one CHB-MIT case with the paper's 2/3/5-class protocol.

    python -m src.paper_run --case-dir /tmp/chbmit/chb01 --task 2 --output out.json
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import rankdata
from torch.utils.data import DataLoader, TensorDataset

from .cli import environment, resolve_device, seed_everything
from .data import FS, read_edf
from .model import DTDGCSSFFN
from .protocol import (CATEGORIES, TASK_MAPS, author_test_pools, exclude_training, label_case,
                       overlap_split, parse_timeline, replacement_mask, sample_training, split_case)

CATEGORY_NAMES = {-1: "postictal_excluded", **dict(enumerate(CATEGORIES))}


def log(message):
    print(message, file=sys.stderr, flush=True)


def edf_seconds(case_dir, filenames):
    import mne

    out = {}
    for name in filenames:
        raw = mne.io.read_raw_edf(case_dir / name, preload=False, verbose="ERROR")
        out[name] = raw.n_times // FS
    return out


class Normalizer:
    def __init__(self, mode):
        self.mode, self.mean, self.std = mode, None, None

    def record(self, signal):
        """Per-file statistics (label-free) for --norm record."""
        if self.mode != "record":
            return None
        return signal.mean(axis=1, keepdims=True), signal.std(axis=1, keepdims=True).clip(min=1e-12)

    def fit(self, clips):
        if self.mode == "train":
            self.mean = clips.mean(axis=(0, 2))[:, None]
            self.std = clips.std(axis=(0, 2))[:, None].clip(min=1e-12)

    def __call__(self, clips, stats=None):
        if self.mode == "window":
            mean = clips.mean(axis=2, keepdims=True)
            std = clips.std(axis=2, keepdims=True).clip(min=1e-12)
        elif self.mode == "record":
            mean, std = stats
        else:
            mean, std = self.mean, self.std
        return ((clips - mean) / std).astype(np.float32)


def load_training(case_dir, labels, starts, normalizer, noisy=None, noise_sigma=0.0, seed=0):
    """Training clips. With noise_sigma > 0, clips flagged in `noisy` ({category: bool per row}, the
    with-replacement draws) get N(0, noise_sigma^2) white noise added AFTER z-scoring (v6; the paper
    does not give the noise level, sigma is an assumption in z-score units)."""
    by_file = {}
    for c, rows in starts.items():
        flags = noisy[c] if noisy is not None else np.zeros(len(rows), dtype=bool)
        for (i, start), flag in zip(rows, flags, strict=True):
            by_file.setdefault(int(i), []).append((c, int(start), bool(flag)))
    clips, cats, marks = [], [], []
    for i, rows in sorted(by_file.items()):
        signal = read_edf(case_dir / labels.files[i].filename)
        stats = normalizer.record(signal)
        batch = np.stack([signal[:, s:s + FS] for _, s, _ in rows])
        if stats is not None:
            batch = normalizer(batch, stats)
        clips.append(batch)
        cats.extend(c for c, _, _ in rows)
        marks.extend(flag for _, _, flag in rows)
        del signal
    clips, cats, marks = np.concatenate(clips), np.array(cats, dtype=np.int64), np.array(marks, dtype=bool)
    if normalizer.mode != "record":
        normalizer.fit(clips)
        clips = normalizer(clips)
    clips = clips.astype(np.float32)
    if noise_sigma > 0 and marks.any():
        rng = np.random.default_rng(seed + 1_000_003)
        clips[marks] += rng.normal(0.0, noise_sigma, clips[marks].shape).astype(np.float32)
    return clips, cats


def train(clips, targets, args, device, num_classes):
    seed_everything(args.seed)
    model = DTDGCSSFFN(args.width, args.features, num_classes, getattr(args, "cwt", "three")).to(device)
    loader = DataLoader(TensorDataset(torch.from_numpy(clips), torch.from_numpy(targets)),
                        batch_size=args.batch_size, shuffle=True,
                        generator=torch.Generator().manual_seed(args.seed))
    optim = torch.optim.Adam(model.parameters(), lr=args.lr)
    history = []
    started = time.perf_counter()
    for epoch in range(args.epochs):
        model.train()
        total = torch.zeros((), dtype=torch.float64, device=device)
        for x, y in loader:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            optim.zero_grad(set_to_none=True)
            loss = torch.nn.functional.cross_entropy(model(x), y)
            loss.backward()
            if args.grad_clip:
                torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
            optim.step()
            total += loss.detach() * len(y)
        history.append(total.item() / len(targets))
        if args.log_every and ((epoch + 1) % args.log_every == 0 or epoch + 1 == args.epochs):
            log(f"epoch {epoch + 1}/{args.epochs} loss={history[-1]:.4f} "
                f"elapsed={time.perf_counter() - started:.0f}s")
    return model, history, time.perf_counter() - started


@torch.inference_mode()
def predict(case_dir, labels, test, model, normalizer, args, device):
    """Softmax scores, categories and (file index, start sample) keys of every test window."""
    model.eval()
    by_file = {}
    for c, rows in test.items():
        for i, s in rows:
            by_file.setdefault(int(i), []).append((int(s), c))
    probs, cats, keys = [], [], []
    for i, rows in sorted(by_file.items()):
        signal = read_edf(case_dir / labels.files[i].filename)
        stats = normalizer.record(signal)
        offsets = np.array([s for s, _ in rows])  # start samples
        for j in range(0, len(rows), args.eval_batch_size):
            part = offsets[j:j + args.eval_batch_size]
            clips = np.stack([signal[:, s:s + FS] for s in part])
            x = torch.from_numpy(normalizer(clips, stats)).to(device)
            probs.append(model(x).softmax(-1).cpu().numpy())
        cats.extend(c for _, c in rows)
        keys.extend((i, s) for s, _ in rows)
        log(f"evaluated {labels.files[i].filename}: {len(rows)} test windows")
        del signal
    return np.concatenate(probs), np.array(cats), np.array(keys, dtype=np.int64)


def ictal_recall_by_seizure(labels, probs, cats, keys, task_map):
    """Recall of ictal test windows per seizure (keyed 'file@absolute onset')."""
    out = {}
    for k in sorted({int(labels.event[labels.files[i].filename][s // FS]) for (i, s), c in zip(keys, cats)
                     if c == 4}):
        rows = [j for j, ((i, s), c) in enumerate(zip(keys, cats))
                if c == 4 and labels.event[labels.files[i].filename][s // FS] == k]
        name = labels.files[int(keys[rows[0]][0])].filename
        hit = probs[rows].argmax(1) == task_map[4]
        out[f"{name}@{labels.seizures[k][0]}"] = {"windows": len(rows), "recall": float(hit.mean())}
    return out


def author_test(labels, pools, starts, probs_by_key, args, task_map):
    """Repeated draws of the author's 500 s test: ictal_s ictal + (total_s - ictal_s) non-seizure
    windows from the given files, 1 s grid, binary macro metrics (author: per-label F1 averaged)."""
    covered = {(int(i), int(s) // FS) for rows in starts.values() for i, s in rows}
    covered |= {(int(i), int(s) // FS + 1) for rows in starts.values() for i, s in rows if int(s) % FS}
    for rows in pools.values():
        if any((i, s // FS) in covered for i, s in rows):
            raise ValueError("Author test overlaps the training clips")
    ictal = pools[4]
    other = [w for c, rows in pools.items() if c != 4 for w in rows]
    cat_of = {w: c for c, rows in pools.items() for w in rows}
    n_ictal = min(args.author_test_ictal_s, len(ictal))
    n_other = args.author_test_total_s - args.author_test_ictal_s
    rng = np.random.default_rng(args.seed)
    runs, composition = [], []
    for _ in range(args.author_test_repeats):
        pick = [ictal[j] for j in rng.choice(len(ictal), n_ictal, replace=False)]
        pick += [other[j] for j in rng.choice(len(other), n_other, replace=False)]
        cats = np.array([cat_of[w] for w in pick])
        probs = np.stack([probs_by_key[w] for w in pick])
        runs.append(metrics(probs, task_map[np.where(cats < 0, 0, cats)], args.task))
        composition.append({CATEGORY_NAMES.get(int(c), str(c)): int((cats == c).sum()) for c in np.unique(cats)})
    keys = [k for k, v in runs[0].items() if isinstance(v, float)]
    return {"files": args.author_test_files, "ictal_windows": n_ictal, "non_seizure_windows": n_other,
            "pool_ictal": len(ictal),
            "pool_non_seizure_by_category": {CATEGORY_NAMES.get(c, str(c)): len(rows) for c, rows in pools.items()
                                             if c != 4},
            "repeats": args.author_test_repeats, "composition_first_draw": composition[0],
            "metrics": {k: {"mean": float(np.mean([r[k] for r in runs])), "std": float(np.std([r[k] for r in runs]))}
                        for k in keys},
            "first_draw": {k: runs[0][k] for k in keys}}


def auc(scores, positive):
    n_pos = int(positive.sum())
    n_neg = len(positive) - n_pos
    if not n_pos or not n_neg:
        return None
    return float((rankdata(scores)[positive].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def metrics(probs, y, num_classes):
    pred = probs.argmax(1)
    present = [k for k in range(num_classes) if (y == k).any()]
    precision, recall, f1, aucs = [], [], [], []
    for k in present:
        tp = int(((pred == k) & (y == k)).sum())
        n_pred, n_true = int((pred == k).sum()), int((y == k).sum())
        p = tp / n_pred if n_pred else 0.0
        r = tp / n_true
        precision.append(p)
        recall.append(r)
        f1.append(2 * p * r / (p + r) if p + r else 0.0)
        aucs.append(auc(probs[:, k], y == k))
    out = {"accuracy": float((pred == y).mean()), "precision_macro": float(np.mean(precision)),
           "sensitivity_macro": float(np.mean(recall)), "f1_macro": float(np.mean(f1)),
           "auc_macro_ovr": float(np.mean([a for a in aucs if a is not None])) if any(
               a is not None for a in aucs) else None,
           "counts": {str(k): int((y == k).sum()) for k in range(num_classes)}}
    if num_classes == 2 and len(present) == 2:
        out.update({"precision_seizure": precision[1], "sensitivity_seizure": recall[1],
                    "f1_seizure": f1[1], "auc_seizure": aucs[1]})
    ictal = num_classes - 1  # ictal is the last class in every task map
    if ictal in present:
        j = present.index(ictal)
        out.update({"precision_ictal": precision[j], "sensitivity_ictal": recall[j], "f1_ictal": f1[j]})
    out["per_class"] = {str(k): {"precision": precision[j], "sensitivity": recall[j], "f1": f1[j]}
                        for j, k in enumerate(present)}
    return out


def balanced(probs, cats, task_map, num_classes, repeats, seed):
    """Equal windows per present category (as the paper builds its 400-per-category sets)."""
    present = [c for c in range(5) if (cats == c).any()]
    n = min(int((cats == c).sum()) for c in present)
    rng = np.random.default_rng(seed)
    runs = []
    for _ in range(repeats):
        idx = np.concatenate([rng.choice(np.flatnonzero(cats == c), n, replace=False) for c in present])
        runs.append(metrics(probs[idx], task_map[cats[idx]], num_classes))
    keys = [k for k, v in runs[0].items() if isinstance(v, float)]
    summary = {k: {"mean": float(np.mean([r[k] for r in runs])), "std": float(np.std([r[k] for r in runs]))}
               for k in keys}
    return {"per_category_windows": n, "categories": [CATEGORIES[c] for c in present],
            "repeats": repeats, "metrics": summary}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--case-dir", required=True, type=Path)
    p.add_argument("--task", type=int, choices=(2, 3, 5), default=2)
    p.add_argument("--epochs", type=int, default=200)
    p.add_argument("--lr", type=float, default=0.01)
    p.add_argument("--batch-size", type=int, default=32, help="Not reported in the paper")
    p.add_argument("--grad-clip", type=float, default=0.0, help="0 = off (paper does not mention clipping)")
    p.add_argument("--width", type=int, default=64)
    p.add_argument("--features", type=int, default=56, help="64x56 gives ~1.4M params (paper Table 9: 1,428k)")
    p.add_argument("--norm", choices=("train", "record", "window"), default="train")
    p.add_argument("--postictal-s", type=int, default=3600)
    p.add_argument("--interictal-guard-s", type=int, default=3600)
    p.add_argument("--split", choices=("chronological", "random", "random-overlap"), default="chronological",
                   help="random / random-overlap = leakage upper bounds (adjacent / 50%%-overlapping windows on both sides), not the stated protocol")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--device", default="auto")
    p.add_argument("--eval-batch-size", type=int, default=256)
    p.add_argument("--eval-repeats", type=int, default=10)
    p.add_argument("--log-every", type=int, default=10)
    p.add_argument("--output", type=Path)
    p.add_argument("--checkpoint", type=Path)
    # v6 (author's reply of 2026-12-07); every default keeps the v1-v5 behaviour.
    p.add_argument("--episode-gap-s", type=int, default=0,
                   help="Seizures starting < this many s after the previous offset form one training episode (v6: 3600)")
    p.add_argument("--noise-aug", type=float, default=0.0,
                   help="Std (z-score units) of white noise added to with-replacement training draws (v6: 0.1, level assumed)")
    p.add_argument("--cwt", choices=("three", "scales150"), default="three",
                   help="three = 3 scales/band + mean (v1-v5); scales150 = pywt totalscal=150 recipe + FC over scales (v6)")
    p.add_argument("--author-test-files", default="",
                   help="Comma-separated EDFs for an extra author-style 500 s test, e.g. chb01_15.edf,chb01_21.edf,chb01_26.edf")
    p.add_argument("--author-test-ictal-s", type=int, default=100)
    p.add_argument("--author-test-total-s", type=int, default=500)
    p.add_argument("--author-test-repeats", type=int, default=10)
    args = p.parse_args(argv)
    args.author_test_files = [f for f in args.author_test_files.split(",") if f]
    device = resolve_device(args.device)
    case = args.case_dir.name
    text = (args.case_dir / f"{case}-summary.txt").read_text(encoding="utf-8")
    listed = {s.filename for s in parse_timeline(text)}
    # EDFs absent from the summary (chb24) are seizure-free recordings without clock times.
    for extra in sorted(p.name for p in args.case_dir.glob(f"{case}_*.edf") if p.name not in listed):
        text += "\n".join(("", f"File Name: {extra}", "Number of Seizures in File: 0", ""))
    names =[s.filename for s in parse_timeline(text)]
    present = [n for n in names if (args.case_dir / n).is_file()]
    if present != names:
        raise FileNotFoundError(f"Missing EDFs: {sorted(set(names) - set(present))[:5]}...")
    labels = label_case(parse_timeline(text, edf_seconds(args.case_dir, names)), args.postictal_s)
    if args.split == "random-overlap":
        starts, test_pool, sampling = overlap_split(labels, args.seed)
    else:
        train_pool, test_pool = split_case(labels, args.interictal_guard_s, args.split, args.episode_gap_s)
        starts, sampling = sample_training(labels, train_pool, args.seed)
        test_pool = exclude_training(test_pool, starts)
        test_pool = {c: [(i, s * FS) for i, s in rows] for c, rows in test_pool.items()}
        sampling["lead_seizure_index"] = labels.lead
        sampling["training_episode_seizures"] = [labels.seizures[k] for k in labels.lead_set]
        sampling["unique_ictal_seconds"] = len(train_pool[4])
    task_map = np.array(TASK_MAPS[args.task])
    normalizer = Normalizer(args.norm)
    noisy = replacement_mask(starts, sampling) if args.noise_aug > 0 and args.split != "random-overlap" else None
    clips, cats = load_training(args.case_dir, labels, starts, normalizer, noisy, args.noise_aug, args.seed)
    if noisy is not None:
        sampling["noise_augmented"] = {CATEGORIES[c]: int(m.sum()) for c, m in noisy.items()}
    log(f"{case}: task {args.task}, {len(cats)} training windows on {device}, "
        f"test windows per category {[len(test_pool[c]) for c in range(5)]}")
    model, history, train_s = train(clips, task_map[cats], args, device, args.task)
    if args.checkpoint:
        args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"model": model.state_dict(), "args": vars(args) | {"case_dir": str(args.case_dir)},
                    "norm_mean": normalizer.mean, "norm_std": normalizer.std}, args.checkpoint)
    probs, test_cats, test_keys = predict(args.case_dir, labels, test_pool, model, normalizer, args, device)
    author = None
    if args.author_test_files:
        if args.task != 2:
            author = {"skipped": "author-style test is defined for the binary task only"}
        else:
            pools = author_test_pools(labels, args.author_test_files)
            a_probs, _, a_keys = predict(args.case_dir, labels, pools, model, normalizer, args, device)
            by_key = {(int(i), int(s)): q for (i, s), q in zip(a_keys, a_probs)}
            author = author_test(labels, pools, starts, by_key, args, task_map)
    out = {"protocol": "paper_5category", "case": case, "task": args.task,
           "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()},
           "environment": environment(device),
           "parameters": sum(q.numel() for q in model.parameters()),
           "seizures_absolute_s": labels.seizures, "training_sampling": sampling,
           "test_windows_per_category": {CATEGORIES[c]: len(test_pool[c]) for c in range(5)},
           "train_losses": history, "train_seconds": train_s,
           "test_natural": metrics(probs, task_map[test_cats], args.task),
           "test_balanced": balanced(probs, test_cats, task_map, args.task, args.eval_repeats, args.seed),
           "test_per_category_accuracy": {CATEGORIES[c]: float((probs[test_cats == c].argmax(1) == task_map[c]).mean())
                                          for c in range(5) if (test_cats == c).any()},
           # rows: the 5 window categories; columns: predicted task class (natural distribution)
           "test_confusion_by_category": {CATEGORIES[c]: np.bincount(probs[test_cats == c].argmax(1),
                                                                     minlength=args.task).tolist()
                                          for c in range(5) if (test_cats == c).any()},
           "test_ictal_recall_by_seizure": ictal_recall_by_seizure(labels, probs, test_cats, test_keys, task_map),
           "test_author_style": author}
    report = json.dumps(out, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
