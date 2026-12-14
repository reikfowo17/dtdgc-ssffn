"""Benchmark the DTDGC-SSFFN baseline (2-class seizure detection) beyond the paper's 500 s test.

See docs/benchmark-plan.md. Three models per patient p, all scored on every second of p's test files:
    PS  patient-specific: trained on p's first-episode training set;
    CP  cross-patient: trained on the other patients' training sets only (leave-one-patient-out);
    FT  CP fine-tuned on p's training set (patient-adaptive transfer).
Metrics: window-level (continuous), 500 s balanced draws, event-level (seizure sensitivity, latency,
false alarms per hour) and robustness to Gaussian / EMG noise, channel loss and motion artefacts.

    python -m src.benchmark bundle --cases chb01 chb02 --data-dir /tmp/data --cache /tmp/cache
    python -m src.benchmark fold --case chb01 --cache /tmp/cache --out results/benchmark
    python -m src.benchmark summary --out results/benchmark
"""
import argparse
import copy
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.signal import butter, sosfiltfilt

from .author_protocol import CATEGORIES, FS, TASK_MAPS, add_noise, draw_training

UV = 1e6  # bundles store microvolts as float16
ICTAL = 4
PERTURBATIONS = {"gaussian": (20, 10, 5, 0), "emg": (20, 10, 5, 0),  # SNR in dB
                 "dropout": (1, 2, 4, 8),  # zeroed channels out of 18
                 "motion": (2, 5, 10, 20)}  # artefact peak / channel std, on 2 channels
SMOOTHING = (1, 5, 10)
THRESHOLD = 0.5
COLLAR_S = 30  # alarms within 30 s of a seizure count as detections, not false alarms
MERGE_S = 30  # alarms closer than this are one alarm
NOISE_SUBSET_BACKGROUND = 2000


def log(message):
    print(time.strftime("%H:%M:%S"), message, file=sys.stderr, flush=True)


# ----------------------------------------------------------------------------------------- bundles

def build_bundle(case_dir, out, seed=7, aug_step=0.5):
    """Training clips (author protocol, 400 per category) and every 1 s window of the test files."""
    from .author_run import clips_for, plan_case
    from .data import read_edf

    case = case_dir.name
    text = (case_dir / f"{case}-summary.txt").read_text(encoding="utf-8")
    spans, eps, labels, train_files, test_files, _, pools, sources = plan_case(text, case, None, seed, case_dir)
    rows, sampling = draw_training(pools, seed, step=round(aug_step * FS))
    train_x = clips_for(case_dir, [(f, s) for f, s, _, _ in rows]) * UV
    xs, cats, files, secs = [], [], [], []
    for k, name in enumerate(test_files):
        signal = read_edf(case_dir / name)
        n = min(len(labels[name]), signal.shape[1] // FS)
        xs.append((signal[:, :n * FS] * UV).reshape(18, n, FS).transpose(1, 0, 2).astype(np.float16))
        cats.append(labels[name][:n])
        files.append(np.full(n, k, dtype=np.int16))
        secs.append(np.arange(n, dtype=np.int32))
        del signal
    meta = {"case": case, "train_files": train_files, "train_sources": sources, "test_files": test_files,
            "training_sampling": sampling, "seed": seed, "aug_step": aug_step,
            "episodes": [{"onset": e.onset, "offset": e.offset, "files": e.files} for e in eps]}
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, train_x=train_x.astype(np.float16), train_cat=np.array([c for _, _, c, _ in rows], np.int8),
             train_noisy=np.array([n for *_, n in rows]), test_x=np.concatenate(xs),
             test_cat=np.concatenate(cats).astype(np.int8), test_file=np.concatenate(files),
             test_sec=np.concatenate(secs), meta=json.dumps(meta))
    return meta


def load_bundle(path, with_test=True):
    z = np.load(path)
    keys = ("train_x", "train_cat", "train_noisy") + (("test_x", "test_cat", "test_file", "test_sec")
                                                      if with_test else ())
    b = {k: z[k] for k in keys}
    b["meta"] = json.loads(str(z["meta"]))
    return b


# ------------------------------------------------------------------------------------ perturbations

def _band_noise(shape, band, rng):
    sos = butter(4, band, btype="bandpass", fs=FS, output="sos")
    return sosfiltfilt(sos, rng.standard_normal(shape), axis=-1)


def perturb(x, kind, level, rng):
    """x: (n, 18, FS) float32 microvolts after the 0.5-50 Hz filter. Returns a perturbed copy."""
    x = np.array(x, dtype=np.float32, copy=True)
    n, ch, t = x.shape
    if kind in ("gaussian", "emg"):
        noise = _band_noise(x.shape, (0.5, 50) if kind == "gaussian" else (20, 50), rng)
        power = x.var(axis=-1, keepdims=True) / 10 ** (level / 10)
        x += (noise / noise.std(axis=-1, keepdims=True).clip(min=1e-12) * np.sqrt(power)).astype(np.float32)
    elif kind == "dropout":
        for i in range(n):
            x[i, rng.choice(ch, int(level), replace=False)] = 0
    elif kind == "motion":
        tau = 0.1 * FS
        for i in range(n):
            for c in rng.choice(ch, 2, replace=False):
                t0 = int(rng.integers(0, t))
                pulse = np.zeros(t, dtype=np.float32)
                pulse[t0:] = np.exp(-np.arange(t - t0) / tau)
                x[i, c] += rng.choice((-1, 1)) * level * x[i, c].std() * pulse
    else:
        raise ValueError(f"Unknown perturbation: {kind}")
    return x


# ------------------------------------------------------------------------------------------ metrics

def window_metrics(p, y, threshold=THRESHOLD):
    from .paper_run import auc

    pred = p >= threshold
    tp, fp = int((pred & y).sum()), int((pred & ~y).sum())
    fn, tn = int((~pred & y).sum()), int((~pred & ~y).sum())
    sens = tp / (tp + fn) if tp + fn else None
    spec = tn / (tn + fp) if tn + fp else None
    prec = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * prec * sens / (prec + sens) if sens and prec + sens else 0.0
    return {"auc": auc(p, y), "sensitivity": sens, "specificity": spec,
            "balanced_accuracy": (sens + spec) / 2 if sens is not None and spec is not None else None,
            "precision": prec, "f1": f1, "n_ictal": int(y.sum()), "n_background": int((~y).sum())}


def balanced_draws(p, y, draws=20, seed=0, ictal=100, background=400):
    """Accuracy on 500 s draws (100 ictal + 400 non-seizure), as in the author protocol."""
    pos, neg = np.flatnonzero(y), np.flatnonzero(~y)
    accs = []
    for r in range(draws):
        rng = np.random.default_rng(seed + r)
        idx = np.concatenate((rng.choice(pos, min(ictal, len(pos)), replace=False),
                              rng.choice(neg, min(background, len(neg)), replace=False)))
        accs.append(float(((p[idx] >= THRESHOLD) == y[idx]).mean()))
    return {"accuracy_mean": float(np.mean(accs)), "accuracy_std": float(np.std(accs)), "draws": draws}


def _runs(mask):
    """[start, end) of every run of True."""
    edges = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    return list(zip(np.flatnonzero(edges == 1).tolist(), np.flatnonzero(edges == -1).tolist(), strict=True))


def causal_smooth(p, k):
    c = np.concatenate(([0.0], np.cumsum(p, dtype=np.float64)))
    i = np.arange(1, len(p) + 1)
    return (c[i] - c[np.maximum(i - k, 0)]) / np.minimum(i, k)


def event_metrics(p, cat, file_idx, k, threshold=THRESHOLD, collar=COLLAR_S, merge=MERGE_S):
    """Seizure sensitivity, latency and false alarms per hour; seconds are contiguous within each file."""
    seizures, detected, latencies, false_alarms = 0, 0, [], 0
    for f in np.unique(file_idx):
        sel = file_idx == f
        s = causal_smooth(p[sel].astype(np.float64), k)
        alarms = []
        for a, b in _runs(s >= threshold):
            if alarms and a - alarms[-1][1] < merge:
                alarms[-1] = (alarms[-1][0], b)
            else:
                alarms.append((a, b))
        events = _runs(cat[sel] == ICTAL)
        seizures += len(events)
        for a, b in events:
            hits = [s0 for s0, e0 in alarms if s0 < b + collar and e0 > a - collar]
            if hits:
                detected += 1
                latencies.append(max(min(hits) - a, -collar))
        false_alarms += sum(not any(s0 < b + collar and e0 > a - collar for a, b in events) for s0, e0 in alarms)
    hours = float((cat != ICTAL).sum()) / 3600
    return {"smoothing_s": k, "seizures": seizures, "detected": detected,
            "sensitivity": detected / seizures if seizures else None,
            "latencies_s": latencies, "false_alarms": false_alarms, "background_hours": hours,
            "fa_per_hour": false_alarms / hours if hours else None}


# --------------------------------------------------------------------------------- train / predict

def _targets(cat):
    return np.array(TASK_MAPS[2], dtype=np.int64)[cat]


def training_set(bundles, seed, noise_std):
    """Float32 microvolt clips with the protocol's noise copies applied, and binary targets."""
    x = np.concatenate([b["train_x"].astype(np.float32) for b in bundles])
    noisy = np.concatenate([b["train_noisy"] for b in bundles])
    x = add_noise(x, noisy, np.random.default_rng(seed + 1), noise_std)
    return x, _targets(np.concatenate([b["train_cat"] for b in bundles]))


def fit(x, y, normalizer, args, device, epochs, lr, model=None):
    from .paper_run import train

    cfg = SimpleNamespace(seed=args.seed, epochs=epochs, lr=lr, batch_size=args.batch_size, grad_clip=0.0,
                          log_every=args.log_every, width=args.width, features=args.features,
                          cwt="scales150", temporal=getattr(args, "temporal", "moderntcn"),
                          context_s=getattr(args, "context_s", 1))
    model, history, seconds = train(normalizer(x), y, cfg, device, 2, model=model)
    return model, {"epochs": epochs, "lr": lr, "final_loss": history[-1], "seconds": seconds}


def predict(model, normalizer, x, device, batch=64, transform=None):
    """P(ictal) per window or causal sequence; transform perturbs each 1s slice before normalising."""
    import torch

    model.eval()
    out = np.empty(len(x), dtype=np.float32)
    with torch.inference_mode():
        for j in range(0, len(x), batch):
            part = x[j:j + batch].astype(np.float32)
            if transform is not None:
                if part.ndim == 4:
                    b, l, c, t = part.shape
                    part = transform(part.reshape(b * l, c, t)).reshape(b, l, c, t)
                else:
                    part = transform(part)
            out[j:j + batch] = model(torch.from_numpy(normalizer(part)).to(device)).softmax(-1)[:, 1].cpu().numpy()
    return out


def predict_stream(model, normalizer, x_contiguous, device, batch=64):
    """Fast causal streaming inference on a contiguous block (T, C, 256).

    For models with a CausalMultiScaleContext head, encodes each 1s window once and applies
    the strictly-causal temporal head across the entire contiguous block in one pass.
    """
    import torch

    if getattr(model, "context_head", None) is None:
        return predict(model, normalizer, x_contiguous, device, batch=batch)
    model.eval()
    embs = []
    with torch.inference_mode():
        for j in range(0, len(x_contiguous), batch):
            part = x_contiguous[j:j + batch].astype(np.float32)
            embs.append(model.encode_1s(torch.from_numpy(normalizer(part)).to(device)))
        seq = torch.cat(embs, dim=0).unsqueeze(0)  # (1, T, D)
        logits = model.context_head.forward_all(seq).squeeze(0)  # (T, 2)
        return logits.softmax(-1)[:, 1].cpu().numpy().astype(np.float32)


def noise_subset(cat, seed):
    rng = np.random.default_rng(seed)
    background = np.flatnonzero(cat != ICTAL)
    picks = rng.choice(background, min(NOISE_SUBSET_BACKGROUND, len(background)), replace=False)
    return np.sort(np.concatenate((np.flatnonzero(cat == ICTAL), picks)))


def evaluate(model, normalizer, b, device, args):
    y = b["test_cat"] == ICTAL
    p = predict(model, normalizer, b["test_x"], device)
    report = {"window": window_metrics(p, y), "balanced_500s": balanced_draws(p, y, seed=args.seed + 1000),
              "events": [event_metrics(p, b["test_cat"], b["test_file"], k) for k in SMOOTHING]}
    sub = noise_subset(b["test_cat"], args.seed + 2000)
    xs, ys = b["test_x"][sub], y[sub]
    clean = window_metrics(predict(model, normalizer, xs, device), ys)
    robustness = {"clean": {"auc": clean["auc"], "balanced_accuracy": clean["balanced_accuracy"],
                            "sensitivity": clean["sensitivity"], "specificity": clean["specificity"]}}
    for kind, levels in PERTURBATIONS.items():
        for level in levels:
            rng = np.random.default_rng(args.seed + 3000)
            m = window_metrics(predict(model, normalizer, xs, device,
                                       transform=lambda part, kind=kind, level=level: perturb(part, kind, level, rng)), ys)
            robustness[f"{kind}:{level}"] = {k: m[k] for k in ("auc", "balanced_accuracy", "sensitivity", "specificity")}
    report["robustness"] = robustness
    return report, p


def run_fold(case, cache, out, args, device):
    from .cli import environment
    from .paper_run import Normalizer

    target = load_bundle(cache / f"{case}.npz")
    others = sorted(c.stem for c in cache.glob("chb*.npz") if c.stem != case)
    report = {"case": case, "meta": target["meta"], "args": {k: str(v) for k, v in vars(args).items()},
              "environment": environment(device), "cross_patient_sources": others, "models": {}}
    probs = {}

    x, y = training_set([target], args.seed, args.noise_std)
    norm_ps = Normalizer("train")
    norm_ps.fit(x)
    model, info = fit(x, y, norm_ps, args, device, args.ps_epochs, args.lr)
    log(f"{case}: PS trained ({info['seconds']:.0f}s)")
    report["models"]["PS"], probs["PS"] = evaluate(model, norm_ps, target, device, args)
    report["models"]["PS"]["training"] = info
    del model

    if others:
        xo, yo = training_set([load_bundle(cache / f"{c}.npz", with_test=False) for c in others],
                              args.seed, args.noise_std)
        norm_cp = Normalizer("train")
        norm_cp.fit(xo)
        cp, info = fit(xo, yo, norm_cp, args, device, args.cp_epochs, args.lr)
        del xo, yo
        log(f"{case}: CP trained on {len(others)} patients ({info['seconds']:.0f}s)")
        report["models"]["CP"], probs["CP"] = evaluate(cp, norm_cp, target, device, args)
        report["models"]["CP"]["training"] = info
        ft, info = fit(x, y, norm_cp, args, device, args.ft_epochs, args.ft_lr, model=copy.deepcopy(cp))
        log(f"{case}: FT done ({info['seconds']:.0f}s)")
        report["models"]["FT"], probs["FT"] = evaluate(ft, norm_cp, target, device, args)
        report["models"]["FT"]["training"] = info

    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"{case}_probs.npz", cat=target["test_cat"], file_idx=target["test_file"],
                        sec=target["test_sec"], **{k: v.astype(np.float16) for k, v in probs.items()})
    (out / f"{case}.json").write_text(json.dumps(report, indent=2, default=float) + "\n", encoding="utf-8")
    return report


# ------------------------------------------------------------------------------------------ summary

def _mean(values):
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else None


def summarise(out):
    reports = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(out.glob("chb*.json"))]
    table = {}
    for name in ("PS", "CP", "FT"):
        rs = [r["models"][name] for r in reports if name in r["models"]]
        if not rs:
            continue
        row = {"patients": len(rs)}
        for key in ("auc", "sensitivity", "specificity", "balanced_accuracy", "f1"):
            row[f"window_{key}"] = _mean([r["window"][key] for r in rs])
        row["balanced_500s_accuracy"] = _mean([r["balanced_500s"]["accuracy_mean"] for r in rs])
        for i, k in enumerate(SMOOTHING):
            ev = [r["events"][i] for r in rs]
            lat = [v for e in ev for v in e["latencies_s"]]
            fa, hours = sum(e["false_alarms"] for e in ev), sum(e["background_hours"] for e in ev)
            row[f"event_k{k}"] = {"seizures": sum(e["seizures"] for e in ev),
                                  "sensitivity": sum(e["detected"] for e in ev) / max(1, sum(e["seizures"] for e in ev)),
                                  "median_latency_s": float(np.median(lat)) if lat else None,
                                  "fa_per_hour": fa / hours if hours else None}
        row["robustness"] = {cond: {m: _mean([r["robustness"][cond][m] for r in rs])
                                    for m in ("auc", "balanced_accuracy")} for cond in rs[0]["robustness"]}
        table[name] = row
    (out / "summary.json").write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
    pct = lambda v: "--" if v is None else f"{100 * v:.1f}"  # noqa: E731
    lines = ["| Model | n | AUC | Sen | Spe | BAcc | F1 | Acc 500 s |", "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {n} | {r['patients']} | {pct(r['window_auc'])} | {pct(r['window_sensitivity'])} | "
              f"{pct(r['window_specificity'])} | {pct(r['window_balanced_accuracy'])} | {pct(r['window_f1'])} | "
              f"{pct(r['balanced_500s_accuracy'])} |" for n, r in table.items()]
    lines += ["", "| Model | k (s) | Seizures | Sensitivity | Median latency (s) | FA/h |", "|---|---|---|---|---|---|"]
    for n, r in table.items():
        for k in SMOOTHING:
            e = r[f"event_k{k}"]
            lat = "--" if e["median_latency_s"] is None else f"{e['median_latency_s']:.0f}"
            fa = "--" if e["fa_per_hour"] is None else f"{e['fa_per_hour']:.2f}"
            lines.append(f"| {n} | {k} | {e['seizures']} | {pct(e['sensitivity'])} | {lat} | {fa} |")
    if table:
        conds = list(next(iter(table.values()))["robustness"])
        lines += ["", "| Condition | " + " | ".join(f"{n} AUC | {n} BAcc" for n in table) + " |",
                  "|---|" + "---|---|" * len(table)]
        lines += [f"| {c} | " + " | ".join(f"{pct(r['robustness'][c]['auc'])} | "
                                           f"{pct(r['robustness'][c]['balanced_accuracy'])}" for r in table.values())
                  + " |" for c in conds]
    text = "\n".join(lines) + "\n"
    (out / "summary.md").write_text(text, encoding="utf-8")
    return text


# ---------------------------------------------------------------------------------------------- CLI

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("bundle", help="Download EDFs, cut windows into <cache>/<case>.npz, delete fetched EDFs")
    b.add_argument("--cases", nargs="+", default=[f"chb{i:02d}" for i in range(1, 25)])
    b.add_argument("--data-dir", type=Path, required=True)
    b.add_argument("--cache", type=Path, required=True)
    b.add_argument("--seed", type=int, default=7)
    f = sub.add_parser("fold", help="Train PS / CP / FT for one patient and evaluate them")
    f.add_argument("--case", required=True)
    f.add_argument("--cache", type=Path, required=True)
    f.add_argument("--out", type=Path, required=True)
    f.add_argument("--lr", type=float, default=1e-3)
    f.add_argument("--ps-epochs", type=int, default=100)
    f.add_argument("--cp-epochs", type=int, default=15)
    f.add_argument("--ft-epochs", type=int, default=30)
    f.add_argument("--ft-lr", type=float, default=1e-4)
    f.add_argument("--batch-size", type=int, default=32)
    f.add_argument("--noise-std", type=float, default=0.1)
    f.add_argument("--width", type=int, default=64)
    f.add_argument("--features", type=int, default=56)
    f.add_argument("--seed", type=int, default=7)
    f.add_argument("--device", default="auto")
    f.add_argument("--log-every", type=int, default=0)
    s = sub.add_parser("summary")
    s.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    if args.cmd == "bundle":
        from .author_run import needed_files
        from .author_table import fetch

        failures = {}
        for case in args.cases:
            target = args.cache / f"{case}.npz"
            if target.is_file():
                continue
            case_dir = args.data_dir / case
            case_dir.mkdir(parents=True, exist_ok=True)
            fetched = []
            try:
                fetch(case_dir, f"{case}-summary.txt")
                names = needed_files((case_dir / f"{case}-summary.txt").read_text(encoding="utf-8"), case, args.seed)
                fetched = [n for n in names if fetch(case_dir, n)]
                meta = build_bundle(case_dir, target, args.seed)
                log(f"{case}: bundle with test files {meta['test_files']}")
            except Exception as error:  # noqa: BLE001 - recorded, next case continues
                failures[case] = repr(error)
                log(f"{case}: FAILED {error!r}")
            finally:
                for name in fetched:
                    (case_dir / name).unlink(missing_ok=True)
        args.cache.mkdir(parents=True, exist_ok=True)
        (args.cache / "failures.json").write_text(json.dumps(failures, indent=2) + "\n", encoding="utf-8")
    elif args.cmd == "fold":
        from .cli import resolve_device

        run_fold(args.case, args.cache, args.out, args, resolve_device(args.device))
    else:
        print(summarise(args.out))


if __name__ == "__main__":
    main()
