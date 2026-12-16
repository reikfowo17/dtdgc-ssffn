"""Train/evaluate DTDGC-SSFFN on one CHB-MIT case with the protocol clarified by the first author.

    python -m src.author_run --case-dir data/chb01 --task 2 --output results/author_protocol/chb01_2class.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

from .author_protocol import (CATEGORIES, FS, TASK_MAPS, add_noise, choose_lead, draw_test, draw_training,
                              episodes, label_file, pooled_split, split_files, test_pools, training_pools)

SPLITS = {"email": None,  # e-mail protocol: train on the first episode's files, test 500 s on other files
          "pool-train-augment": ("train", "augment"),  # augment, then 400/100 split, within training files
          "pool-all-augment": ("all", "augment"),  # same, pooling training and test files
          "pool-all-overlap": ("all", "overlap")}  # contiguous 0.5 s overlap, then 400/100 (report p. 4)
from .cli import environment, resolve_device
from .data import read_edf
from .paper_run import Normalizer, auc, train
from .protocol import parse_timeline


def plan_case(text, case, test_files=None, seed=7, case_dir=None):
    """Timeline, labels and file split; true EDF lengths are used for files present in case_dir."""
    spans = parse_timeline(text)
    if case_dir is not None:
        seconds = {s.filename: s.seconds for s in spans}
        for name in seconds:
            if (case_dir / name).is_file():
                import mne
                raw = mne.io.read_raw_edf(case_dir / name, preload=False, verbose="ERROR")
                seconds[name] = int(raw.n_times // FS)
        spans = parse_timeline(text, seconds)
    eps = episodes(spans)
    labels = {s.filename: label_file(s, eps) for s in spans}
    lead = choose_lead(spans, labels, eps)
    train_files, test_files, support = split_files(spans, eps, case, test_files, seed, lead)
    pools, train_sources = training_pools(spans, labels, train_files, eps[lead].onset)
    return spans, eps, labels, train_files, test_files, support, pools, train_sources


def needed_files(text, case, seed=7):
    """EDFs a run reads: training sources, test files and support files."""
    *_, train_files, test_files, support, pools, sources = plan_case(text, case, None, seed)
    files = {f for fs in sources.values() for f in fs} | set(test_files) | set(support)
    order = [s.filename for s in parse_timeline(text)]
    return sorted(files, key=order.index)


def log(message):
    print(message, file=sys.stderr, flush=True)


def clips_for(case_dir, rows):
    """rows: (file, start sample) -> (n, 18, FS) float32 in row order; one EDF in memory at a time."""
    out = np.empty((len(rows), 18, FS), dtype=np.float32)
    by_file = {}
    for k, (name, start) in enumerate(rows):
        by_file.setdefault(name, []).append((k, start))
    for name, items in by_file.items():
        signal = read_edf(case_dir / name)
        for k, start in items:
            if start + FS > signal.shape[1]:
                raise ValueError(f"{name}: window at sample {start} passes the end of the EDF")
            out[k] = signal[:, start:start + FS]
        del signal
    return out


def scores(y, probs, num_classes):
    """Per-label precision/recall/F1 from the confusion matrix, then macro average (author's rule)."""
    pred = probs.argmax(1)
    confusion = np.zeros((num_classes, num_classes), dtype=np.int64)
    np.add.at(confusion, (y, pred), 1)
    per = {}
    for k in range(num_classes):
        tp, n_pred, n_true = confusion[k, k], confusion[:, k].sum(), confusion[k].sum()
        p = tp / n_pred if n_pred else 0.0
        r = tp / n_true if n_true else None
        f = (2 * p * r / (p + r) if p + r else 0.0) if r is not None else None
        per[k] = {"precision": float(p), "sensitivity": r if r is None else float(r),
                  "f1": f if f is None else float(f), "auc": auc(probs[:, k], y == k), "support": int(n_true)}
    present = [k for k in range(num_classes) if per[k]["support"]]
    mean = lambda key: float(np.mean([per[k][key] for k in present]))  # noqa: E731
    aucs = [per[k]["auc"] for k in present if per[k]["auc"] is not None]
    return {"accuracy": float((pred == y).mean()), "precision_macro": mean("precision"),
            "sensitivity_macro": mean("sensitivity"), "f1_macro": mean("f1"),
            "auc_macro_ovr": float(np.mean(aucs)) if aucs else None,
            "per_class": per, "confusion": confusion.tolist()}


def summarize(runs):
    keys = ("accuracy", "precision_macro", "sensitivity_macro", "f1_macro", "auc_macro_ovr")
    return {k: {"mean": float(np.mean([r[k] for r in runs])), "std": float(np.std([r[k] for r in runs]))}
            for k in keys if all(r[k] is not None for r in runs)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--case-dir", required=True, type=Path)
    p.add_argument("--task", type=int, choices=(2, 3, 5), default=2)
    p.add_argument("--test-files", nargs="+", help="Default: author's files for chb01, else one per later episode")
    p.add_argument("--epochs", type=int, default=200)
    p.add_argument("--lr", type=float, default=0.01, help="Paper: 0.01")
    p.add_argument("--batch-size", type=int, default=32, help="Not reported in the paper")
    p.add_argument("--grad-clip", type=float, default=0.0)
    p.add_argument("--width", type=int, default=64)
    p.add_argument("--features", type=int, default=56)
    p.add_argument("--cwt", choices=("scales150", "legacy"), default="scales150")
    p.add_argument("--temporal", choices=("moderntcn", "legacy"), default="moderntcn",
                   help="moderntcn = block of luodhhh/ModernTCN (large 51 + small 5, drop 0.1)")
    p.add_argument("--noise-std", type=float, default=0.1, help="Relative to each clip's channel std (assumed)")
    p.add_argument("--split", choices=tuple(SPLITS), default="email",
                   help="pool-* = leakage diagnostics: samples are generated BEFORE the train/test split")
    p.add_argument("--norm", choices=("train", "window", "none"), default="train",
                   help="z-score with train statistics (assumed), per window, or raw")
    p.add_argument("--aug-step", type=float, default=0.5,
                   help="Shift (s) of overlapping training windows when a category is short (assumed 0.5)")
    p.add_argument("--eval-every", type=int, default=0,
                   help="E-mail split: score the first 500 s test draw every N epochs (diagnostic curve)")
    p.add_argument("--test-draws", type=int, default=20)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--device", default="auto")
    p.add_argument("--eval-batch-size", type=int, default=64)
    p.add_argument("--log-every", type=int, default=10)
    p.add_argument("--output", type=Path)
    args = p.parse_args(argv)
    device = resolve_device(args.device)
    case = args.case_dir.name
    text = (args.case_dir / f"{case}-summary.txt").read_text(encoding="utf-8")
    spans, eps, labels, train_files, test_files, support, pools, train_sources = plan_case(
        text, case, args.test_files, args.seed, args.case_dir)
    if SPLITS[args.split] is None:
        rows, sampling = draw_training(pools, args.seed, step=round(args.aug_step * FS))
    else:
        scope, mode = SPLITS[args.split]
        files = sorted({f for fs in train_sources.values() for f in fs}, key=[s.filename for s in spans].index)
        if scope == "all":
            files = sorted(set(files) | set(test_files) | set(support), key=[s.filename for s in spans].index)
        rows, test_rows, sampling = pooled_split(spans, labels, files, args.seed, mode)
        sampling = {"pool_files": files, **sampling}
    log(f"{case}: split {args.split}, episodes {[(e.onset, e.offset, e.files) for e in eps]}")
    log(f"train files {train_files}, test files {test_files}, support {support}")

    clips = clips_for(args.case_dir, [(f, s) for f, s, _, _ in rows])
    clips = add_noise(clips, np.array([n for *_, n in rows]), np.random.default_rng(args.seed + 1), args.noise_std)
    cats = np.array([c for _, _, c, _ in rows])
    if args.norm == "none":
        normalizer = lambda x: np.asarray(x, dtype=np.float32)  # noqa: E731
    else:
        normalizer = Normalizer(args.norm)
        normalizer.fit(clips)
    clips = normalizer(clips)
    task_map = np.array(TASK_MAPS[args.task])

    curve, on_epoch = [], None
    if args.eval_every and SPLITS[args.split] is None:
        tpools0, _ = test_pools(spans, labels, test_files, support, args.task)
        flat = [w for c in range(5) for w in tpools0[c]]
        flat_cats = np.concatenate([np.full(len(tpools0[c]), c) for c in range(5)])
        idx0 = draw_test(tpools0, args.task, args.seed + 1000)
        x0 = normalizer(clips_for(args.case_dir, [(flat[k][0], flat[k][1] * FS) for k in idx0]))
        y0 = task_map[flat_cats[idx0]]

        def on_epoch(epoch, model):
            if epoch % args.eval_every and epoch != args.epochs:
                return
            model.eval()
            with torch.inference_mode():
                pr = np.concatenate([model(torch.from_numpy(x0[j:j + args.eval_batch_size]).to(device))
                                     .softmax(-1).cpu().numpy() for j in range(0, len(x0), args.eval_batch_size)])
            s = scores(y0, pr, args.task)
            curve.append({"epoch": epoch, "accuracy": s["accuracy"], "f1_macro": s["f1_macro"]})
            model.train()

    model, history, train_s = train(clips, task_map[cats], args, device, args.task, on_epoch)
    del clips
    if curve:
        best = max(curve, key=lambda r: r["accuracy"])
        log(f"test curve (draw 0): best acc {100 * best['accuracy']:.2f} at epoch {best['epoch']}, "
            f"last {100 * curve[-1]['accuracy']:.2f}")

    if SPLITS[args.split] is not None:
        x = add_noise(clips_for(args.case_dir, [(f, st) for f, st, _, _ in test_rows]),
                      np.array([n for *_, n in test_rows]), np.random.default_rng(args.seed + 2), args.noise_std)
        x = normalizer(x)
        model.eval()
        with torch.inference_mode():
            probs = np.concatenate([model(torch.from_numpy(x[j:j + args.eval_batch_size]).to(device))
                                    .softmax(-1).cpu().numpy() for j in range(0, len(x), args.eval_batch_size)])
        y = task_map[np.array([c for _, _, c, _ in test_rows])]
        run = scores(y, probs, args.task)
        out = {"protocol": "author_reply", "split": args.split, "case": case, "task": args.task,
               "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()},
               "environment": environment(device), "parameters": sum(q.numel() for q in model.parameters()),
               "training_sampling": sampling, "train_losses": history, "train_seconds": train_s,
               "test_counts": {CATEGORIES[c]: sum(r[2] == c for r in test_rows) for c in range(5)},
               "test_noise_copies": int(sum(r[3] for r in test_rows)),
               "test_500s": {"draws": 1, "metrics": summarize([run]), "first_draw": run}}
        report = json.dumps(out, indent=2, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(report + "\n", encoding="utf-8")
        log(" ".join(f"{k}={100 * v['mean']:.2f}" for k, v in out["test_500s"]["metrics"].items()))
        return

    tpools, test_sources = test_pools(spans, labels, test_files, support, args.task)
    cand_cats = np.concatenate([np.full(len(tpools[c]), c) for c in range(5)])
    model.eval()
    probs = np.empty((len(cand_cats), args.task), dtype=np.float32)
    by_file = {}
    for k, (f, s) in enumerate(w for c in range(5) for w in tpools[c]):
        by_file.setdefault(f, []).append((k, s * FS))
    with torch.inference_mode():
        for name, items in by_file.items():
            x_all = clips_for(args.case_dir, [(name, s) for _, s in items])
            index = np.array([k for k, _ in items])
            for j in range(0, len(items), args.eval_batch_size):
                x = torch.from_numpy(normalizer(x_all[j:j + args.eval_batch_size])).to(device)
                probs[index[j:j + args.eval_batch_size]] = model(x).softmax(-1).cpu().numpy()
            del x_all
            log(f"evaluated {name}: {len(items)} candidate windows")
    y_all = task_map[cand_cats]
    draws = [draw_test(tpools, args.task, args.seed + 1000 + r) for r in range(args.test_draws)]
    runs = [scores(y_all[idx], probs[idx], args.task) for idx in draws]
    out = {"protocol": "author_reply", "split": "email", "case": case, "task": args.task,
           "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()},
           "environment": environment(device), "parameters": sum(q.numel() for q in model.parameters()),
           "episodes": [{"onset": e.onset, "offset": e.offset, "files": e.files} for e in eps],
           "train_files": train_files, "train_sources": train_sources, "training_sampling": sampling,
           "test_files": test_files, "support_files": support, "test_sources": test_sources,
           "test_candidates_per_category": {CATEGORIES[c]: len(tpools[c]) for c in range(5)},
           "test_draw_counts": {CATEGORIES[c]: int((cand_cats[draws[0]] == c).sum()) for c in range(5)},
           "train_losses": history, "train_seconds": train_s,
           "test_500s": {"draws": args.test_draws, "metrics": summarize(runs), "first_draw": runs[0]},
           "test_all_candidates": scores(y_all, probs, args.task),
           "test_curve_draw0": curve}
    report = json.dumps(out, indent=2, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
    m = out["test_500s"]["metrics"]
    log(" ".join(f"{k}={100 * v['mean']:.2f}±{100 * v['std']:.2f}" for k, v in m.items()))


if __name__ == "__main__":
    main()
