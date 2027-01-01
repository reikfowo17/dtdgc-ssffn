import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import rankdata
from torch.utils.data import DataLoader, TensorDataset

from ...runtime import environment, resolve_device, seed_everything
from ...data import FS, read_edf
from ...models import BASELINES, DTDGCSSFFN
from .paper_protocol import (CATEGORIES, TASK_MAPS, exclude_training, label_case, overlap_80_20_split,
                       overlap_split, parse_timeline, sample_training, split_case)


def log(message):
    print(message, file=sys.stderr, flush=True)


def edf_seconds(case_dir, filenames):
    import mne

    out = {}
    for name in filenames:
        raw = mne.io.read_raw_edf(case_dir / name, preload=False, verbose="ERROR")
        out[name] = int(raw.n_times // FS)
    return out


class Normalizer:
    def __init__(self, mode):
        self.mode, self.mean, self.std = mode, None, None

    def record(self, signal):
        if self.mode != "record":
            return None
        return signal.mean(axis=1, keepdims=True), signal.std(axis=1, keepdims=True).clip(min=1e-12)

    def fit(self, clips):
        if self.mode == "train":
            axes = (0, 1, 3) if clips.ndim == 4 else (0, 2)
            self.mean = clips.mean(axis=axes)[:, None]
            self.std = clips.std(axis=axes)[:, None].clip(min=1e-12)

    def __call__(self, clips, stats=None):
        if self.mode == "window":
            mean = clips.mean(axis=-1, keepdims=True)
            std = clips.std(axis=-1, keepdims=True).clip(min=1e-12)
        elif self.mode == "record":
            mean, std = stats
        else:
            mean, std = self.mean, self.std
        return ((clips - mean) / std).astype(np.float32)


def load_training(case_dir, labels, starts, normalizer, fetch_missing=False):
    by_file = {}
    for c, rows in starts.items():
        for i, start in rows:
            by_file.setdefault(int(i), []).append((c, int(start)))
    clips, cats = [], []
    for i, rows in sorted(by_file.items()):
        signal = read_edf(case_dir / labels.files[i].filename, fetch_missing=fetch_missing)
        stats = normalizer.record(signal)
        batch = np.stack([signal[:, s:s + FS] for _, s in rows])
        if stats is not None:
            batch = normalizer(batch, stats)
        clips.append(batch)
        cats.extend(c for c, _ in rows)
        del signal
    clips, cats = np.concatenate(clips), np.array(cats, dtype=np.int64)
    if normalizer.mode != "record":
        normalizer.fit(clips)
        clips = normalizer(clips)
    return clips.astype(np.float32), cats


def train(clips, targets, args, device, num_classes, on_epoch=None, model=None):
    seed_everything(args.seed)
    if model is None and getattr(args, "arch", "dtdgc") in BASELINES:
        options = ({"context_s": getattr(args, "context_s", 1), "context": getattr(args, "context", None)}
                   if args.arch == "eegnet" else {})
        model = BASELINES[args.arch](num_classes=num_classes, **options)
    elif model is None:
        model = DTDGCSSFFN(args.width, args.features, num_classes, cwt=getattr(args, "cwt", "legacy"),
                           temporal=getattr(args, "temporal", "legacy"),
                           context_s=getattr(args, "context_s", 1),
                           stem=getattr(args, "stem", None), context=getattr(args, "context", None),
                           readout=getattr(args, "readout", "project"), embed=getattr(args, "embed", "linear"),
                           context_norm=getattr(args, "context_norm", "layer"),
                           spectrum=getattr(args, "spectrum", "linear"),
                           graph=getattr(args, "graph", "dual"))
    model = model.to(device)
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
        if on_epoch is not None:
            on_epoch(epoch + 1, model)
    return model, history, time.perf_counter() - started


@torch.inference_mode()
def predict(case_dir, labels, test, model, normalizer, args, device):
    model.eval()
    by_file = {}
    for c, rows in test.items():
        for i, s in rows:
            by_file.setdefault(i, []).append((s, c))
    probs, cats = [], []
    for i, rows in sorted(by_file.items()):
        signal = read_edf(case_dir / labels.files[i].filename)
        stats = normalizer.record(signal)
        offsets = np.array([s for s, _ in rows])
        for j in range(0, len(rows), args.eval_batch_size):
            part = offsets[j:j + args.eval_batch_size]
            clips = np.stack([signal[:, s:s + FS] for s in part])
            x = torch.from_numpy(normalizer(clips, stats)).to(device)
            probs.append(model(x).softmax(-1).cpu().numpy())
        cats.extend(c for _, c in rows)
        log(f"evaluated {labels.files[i].filename}: {len(rows)} test windows")
        del signal
    return np.concatenate(probs), np.array(cats)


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
    return out


def balanced(probs, cats, task_map, num_classes, repeats, seed):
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


def balanced_by_class(probs, y, num_classes, repeats, seed):
    present = [k for k in range(num_classes) if (y == k).any()]
    n = min(int((y == k).sum()) for k in present)
    rng = np.random.default_rng(seed)
    runs = []
    for _ in range(repeats):
        idx = np.concatenate([rng.choice(np.flatnonzero(y == k), n, replace=False) for k in present])
        runs.append(metrics(probs[idx], y[idx], num_classes))
    keys = [k for k, v in runs[0].items() if isinstance(v, float)]
    summary = {k: {"mean": float(np.mean([r[k] for r in runs])), "std": float(np.std([r[k] for r in runs]))}
               for k in keys}
    return {"per_class_windows": n, "classes": present, "repeats": repeats, "metrics": summary}


def main(argv=None):
    p = argparse.ArgumentParser(description="Train/evaluate DTDGC-SSFFN on one CHB-MIT case with the paper's 2/3/5-class protocol.")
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
    p.add_argument("--split", choices=("chronological", "random", "random-overlap", "overlap-80-20"),
                   default="chronological",
                   help="random / random-overlap / overlap-80-20 = leakage diagnostics, not the stated protocol")
    p.add_argument("--train-balance", choices=("category", "class"), default="category",
                   help="category = 400 per category; class = equal total training windows per target class")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--device", default="auto")
    p.add_argument("--eval-batch-size", type=int, default=256)
    p.add_argument("--eval-repeats", type=int, default=10)
    p.add_argument("--log-every", type=int, default=10)
    p.add_argument("--output", type=Path)
    p.add_argument("--checkpoint", type=Path)
    args = p.parse_args(argv)
    if args.split == "chronological" and args.norm == "record":
        p.error("Chronological evaluation requires train or window normalization")
    device = resolve_device(args.device)
    case = args.case_dir.name
    text = (args.case_dir / f"{case}-summary.txt").read_text(encoding="utf-8")
    listed = {s.filename for s in parse_timeline(text)}
    for extra in sorted(p.name for p in args.case_dir.glob(f"{case}_*.edf") if p.name not in listed):
        text += f"\nFile Name: {extra}\nNumber of Seizures in File: 0\n"
    names = [s.filename for s in parse_timeline(text)]
    present = [n for n in names if (args.case_dir / n).is_file()]
    if present != names:
        raise FileNotFoundError(f"Missing EDFs: {sorted(set(names) - set(present))[:5]}...")
    labels = label_case(parse_timeline(text, edf_seconds(args.case_dir, names)), args.postictal_s)
    if args.split == "overlap-80-20":
        starts, test_pool, sampling = overlap_80_20_split(labels, args.seed)
    elif args.split == "random-overlap":
        starts, test_pool, sampling = overlap_split(labels, args.seed)
    else:
        train_pool, test_pool = split_case(labels, args.interictal_guard_s, args.split)
        if args.train_balance == "class":
            train_target = {
                2: {0: 250, 1: 250, 2: 250, 3: 250, 4: 1000},
                3: {0: 667, 1: 222, 2: 222, 3: 223, 4: 666},
                5: {0: 400, 1: 400, 2: 400, 3: 400, 4: 400},
            }[args.task]
        else:
            train_target = 400
        starts, sampling = sample_training(labels, train_pool, args.seed, target=train_target)
        test_pool = exclude_training(test_pool, starts)
        test_pool = {c: [(i, s * FS) for i, s in rows] for c, rows in test_pool.items()}
    task_map = np.array(TASK_MAPS[args.task])
    normalizer = Normalizer(args.norm)
    clips, cats = load_training(args.case_dir, labels, starts, normalizer)
    log(f"{case}: task {args.task}, {len(cats)} training windows on {device}, "
        f"test windows per category {[len(test_pool[c]) for c in range(5)]}")
    model, history, train_s = train(clips, task_map[cats], args, device, args.task)
    if args.checkpoint:
        args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"model": model.state_dict(), "args": vars(args) | {"case_dir": str(args.case_dir)},
                    "norm_mean": normalizer.mean, "norm_std": normalizer.std}, args.checkpoint)
    probs, test_cats = predict(args.case_dir, labels, test_pool, model, normalizer, args, device)
    out = {"protocol": "paper_5category", "case": case, "task": args.task,
           "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()},
           "environment": environment(device),
           "parameters": sum(q.numel() for q in model.parameters()),
           "seizures_absolute_s": labels.seizures, "training_sampling": sampling,
           "test_windows_per_category": {CATEGORIES[c]: len(test_pool[c]) for c in range(5)},
           "train_losses": history, "train_seconds": train_s,
           "test_natural": metrics(probs, task_map[test_cats], args.task),
           "test_balanced": balanced(probs, test_cats, task_map, args.task, args.eval_repeats, args.seed),
           "test_balanced_by_class": balanced_by_class(probs, task_map[test_cats], args.task, args.eval_repeats, args.seed),
           "test_per_category_accuracy": {CATEGORIES[c]: float((probs[test_cats == c].argmax(1) == task_map[c]).mean())
                                          for c in range(5) if (test_cats == c).any()}}
    report = json.dumps(
        out,
        indent=2,
        allow_nan=False,
        default=lambda o: int(o) if isinstance(o, np.integer) else float(o) if isinstance(o, np.floating) else str(o),
    )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
