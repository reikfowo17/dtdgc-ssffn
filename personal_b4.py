"""Fixed rapid B4 rules on paired, chronological CHB-MIT intervals."""
import argparse
import copy
import csv
import hashlib
import json
import time
from pathlib import Path

import edfio
import numpy as np
import torch
from scipy.signal import firwin, upfirdn
from torch.nn import functional as F

from competitive_detector import CHECKPOINT
from competitive_report import SEEDS
from competitive_temporal import features
from competitive_train import Pooled, train
from fetch_personal import ROOT, plan, valid
from rapid_detector import FOCUS, MODELS, THRESHOLD
from rapid_study import focus, stream
from rapid_validation import EXPECTED, measure, summary
from src.benchmark.clean_benchmark import calibration
from src.benchmark.fa_calibration import Case, other_cases
from src.data import Record, parse_summary, referential_electrodes
from src.montage import CHANNELS
from src.spectral.adaptive_background import AdaptiveBackground, references
from src.spectral.features import extract

BUDGETS = (60, 180, 300)
ARMS = ("CP", "PS", "FT60", "FT180", "FT300")
PREVIOUS = {"chb02": "chb02_15.edf", "chb20": "chb20_11.edf"}
torch.set_num_threads(1)


def study():
    cases = {}
    for c, names in plan().items():
        path, = Path("data").rglob(c + "-summary.txt")
        rows = {r.filename: r for r in parse_summary(path.read_text())}
        cases[c] = []
        for f in names:
            name = Path(f).name
            if name not in rows and c != "chb24":
                raise ValueError(name)
            cases[c].append(rows.get(name, Record(name, ())))
        if not cases[c][0].seizures:
            raise ValueError(c)
    return cases


def sources(case, cases):
    return other_cases(case, cases)


def find(name):
    path = ROOT / name
    if not path.exists():
        path = next(Path("data").rglob(name), None)
    return path if path and valid(path) else None


def read(record, start=0, stop=None):
    path = find(record.filename)
    if not path:
        raise FileNotFoundError(record.filename)
    eeg = edfio.read_edf(path)
    length = int(eeg.duration)
    stop = length if stop is None else stop
    if not 0 <= start < stop <= length:
        raise ValueError((record.filename, start, stop, length))
    y = np.zeros(length, dtype=np.uint8)
    for a, b in record.seizures:
        if not 0 <= a < b <= length or y[max(0,a-1):b].any():
            raise ValueError((record.filename, a, b, length))
        y[a:b] = 1
    signals = {}
    for sig in eeg.signals:
        signals.setdefault(sig.label.upper().strip(), sig)

    def samples(sig):
        if sig.sampling_frequency != 256 or sig.physical_dimension != "uV":
            raise ValueError((record.filename, sig.label))
        return sig.data[256*start:256*stop]

    if all(c in signals for c in CHANNELS):
        raw = (samples(signals[c]) for c in CHANNELS)
    else:
        refs = referential_electrodes([s.label for s in eeg.signals])
        def pair(c):
            a, b = c.split("-")
            return samples(eeg.signals[refs[a]]) - samples(eeg.signals[refs[b]])
        raw = (pair(c) for c in CHANNELS)
    # Same causal FIR as fusion_pilot, reset at the training boundary.
    coef = firwin(41, 0.5)
    x = np.empty((stop-start, 18, 128), np.float32)
    for i, v in enumerate(raw):
        x[:, i] = upfirdn(coef, v, down=2)[:len(v)//2].reshape(-1,128)
    return x, y[start:stop]


def split_record(y):
    pos = np.flatnonzero(y)
    if not len(pos) or not pos[0]:
        raise ValueError("A first seizure and preceding background are required")
    end = np.flatnonzero(y[pos[0]:] == 0)
    cut = pos[0] + end[0] if len(end) else len(y)
    return int(cut), y[cut:]


def budget_indices(y, seconds):
    ix = calibration(np.asarray(y) * 4, seconds)
    if len(ix) != seconds:
        raise ValueError("Insufficient calibration data")
    return ix


def make_inputs(x):
    p, b = (torch.from_numpy(a).float() for a in extract(x, power_only=True))
    return p, references(p, b, False)


def prefix(case, first):
    cut = first.seizures[0][1]
    x, y = read(first, stop=cut)
    if split_record(y)[0] != cut:
        raise ValueError(case)
    p, b = make_inputs(x)
    if cut < max(BUDGETS):
        # Only borrow the missing negative seconds from the previous recording.
        previous = Record(PREVIOUS[case], ())
        x0, _ = read(previous)
        n = max(BUDGETS) - cut
        p0, b0 = make_inputs(x0[-n:])
        p, b = torch.cat((p0, p)), torch.cat((b0, b))
        y = np.r_[np.zeros(n), y]
    return p, b, torch.tensor(y, dtype=torch.float32)


@torch.no_grad()
def logits(models, p, b):
    # Share the fixed B4 transform. Fold eval-mode BatchNorm into each channel lift.
    weights, biases = [], []
    for model in models.values():
        if model.training:
            raise ValueError("Inference requires frozen batch statistics")
        norm = model.norm
        scale = norm.weight / (norm.running_var + norm.eps).sqrt()
        weights.append(model.lift.weight * scale)
        biases.append(model.lift(norm.bias - norm.running_mean * scale))
    w, bias = torch.cat(weights), torch.cat(biases)
    out = {k: [] for k in models}
    for a, c in zip(p.split(256), b.split(256), strict=True):
        v = torch.log10(10**a + 1e-2)
        bases = torch.log10(10**c + 1e-2)
        delta = (v.unsqueeze(-2) - bases.unsqueeze(-1)).flatten(2)
        parts = torch.cat((v.flatten(2), delta.relu(), (-delta).relu()), 2)
        h = F.gelu(F.linear(parts, w, bias))
        for (key, net), hidden in zip(models.items(), h.split(16, -1), strict=True):
            if isinstance(net, Pooled):
                hidden = torch.cat([hidden.mean(1), hidden.topk(3, dim=1).values.mean(1)], 1)
            else:
                hidden = hidden.flatten(1)
            out[key].append(net.head(net.neck(hidden))[:, 0].numpy())
    return {k: np.concatenate(v) for k, v in out.items()}

def adapt(net, record, seconds, seed):
    p, b, y = record
    ix = budget_indices(y.numpy(), seconds)
    net = copy.deepcopy(net).train()
    torch.manual_seed(seed)
    optim = torch.optim.AdamW(net.parameters(), lr=1e-4)
    weight = (seconds - y[ix].sum()) / y[ix].sum()
    for _ in range(30):
        for batch in torch.as_tensor(ix)[torch.randperm(seconds)].split(32):
            loss = F.binary_cross_entropy_with_logits(
                net(p[batch], b[batch]), y[batch], pos_weight=weight)
            optim.zero_grad()
            loss.backward()
            optim.step()
    return net.eval()


def new_net(mode, state):
    net = Pooled() if mode == "pool" else AdaptiveBackground("B4")
    net.load_state_dict(state)
    return net.eval()


def fit_case(case, target, others, pinned):
    models = {}
    for seed in SEEDS:
        for mode in MODELS:
            key = f"{mode}_{seed}"
            cp = new_net(mode, pinned[key]) if pinned else train(others, mode, seed)
            models["CP_" + key] = cp
            models["PS_" + key] = train([target], mode, seed)
            for n in BUDGETS:
                models[f"FT{n}_" + key] = adapt(cp, target, n, seed)
        print(case, "trained", seed, flush=True)
    return models


def alarms(models, x):
    p, b = make_inputs(x)
    aux = features(p).numpy()
    anomaly = np.abs(aux[:, :10]).max(1)
    sustained = focus(aux, anomaly) >= FOCUS
    scores = logits(models, p, b)
    flags = {}
    for arm in ARMS:
        per_mode = [np.stack([scores[f"{arm}_{mode}_{s}"] for s in SEEDS]) for mode in MODELS]
        by_seed = np.mean(per_mode, axis=0)
        ensemble = np.mean([a.mean(0) for a in per_mode], axis=0)
        for seed, z in zip((*SEEDS, "mean"), [*by_seed, ensemble], strict=True):
            flags[f"{arm}_{seed}"] = (stream(z, anomaly, 7, 3, 0.5) <= THRESHOLD) | sustained
    return flags


def atomic(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False))
    tmp.replace(path)


def evaluate(out, case, record, start, models):
    x, y = read(record, start)
    active = alarms(models, x)
    dest = out / (record.filename + ".npz")
    np.savez_compressed(dest, cat=y*4, block_idx=np.zeros_like(y), **active)
    ref = Case(dest)
    if len(ref.sz_start) != len(record.seizures) - int(start != 0):
        raise ValueError(f"Unexpected test labels for {record.filename}")
    rows = []
    for name, flags in active.items():
        arm, seed = name.split("_")
        rows.append(dict(case=case, file=record.filename, start=start, seconds=len(y),
                         arm=arm, seed=seed, **measure(ref, flags)))
    atomic(out / (record.filename + ".json"), rows)


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def report(out, cases):
    rows = []
    for c, records in cases.items():
        for j, record in enumerate(records):
            path = out / (record.filename + ".json")
            data = json.loads(path.read_text())
            expected = {(a, str(s)) for a in ARMS for s in (*SEEDS, "mean")}
            if len(data) != len(expected) or {(r["arm"], r["seed"]) for r in data} != expected:
                raise ValueError(path)
            start = 0 if j else record.seizures[0][1]
            if any(r["case"] != c or r["start"] != start or r["file"] != record.filename
                   or r["seconds"] != data[0]["seconds"] or r["hours"] != data[0]["hours"]
                   or len(r["offsets"]) != len(record.seizures) - int(not j) for r in data):
                raise ValueError(path)
            rows.extend(data)
    write_csv(out / "events.csv", rows)
    table = []
    for c in [*cases, "all"]:
        for arm in ARMS:
            for seed in ["mean", *map(str, SEEDS)]:
                subset = [r for r in rows if (c == "all" or r["case"] == c)
                          and r["arm"] == arm and r["seed"] == seed]
                stats = summary(subset)
                result = dict(case=c, arm=arm, seed=seed, **stats)
                table.append(result)
                if c == "all" and seed == "mean":
                    print(result, flush=True)
    write_csv(out / "summary.csv", table)


def run(out, matched, wait):
    cases = study()
    pinned = None
    if matched:
        if hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest() != EXPECTED:
            raise ValueError("Frozen detector required")
        pinned = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
        names = {p.name for p in Path("data/validation").rglob("*.edf")}
        cases = {c: [r for r in cases[c] if r.filename in names]
                 for c in ("chb09", "chb12", "chb24")}
        if sum(len(r.seizures) for group in cases.values() for r in group) != 13:
            raise ValueError("Incomplete validation subset")
    out.mkdir(parents=True, exist_ok=True)
    manifest = dict(matched=matched, seeds=list(SEEDS), threshold=THRESHOLD, focus=FOCUS,
                    ft_seconds=list(BUDGETS), ft_epochs=30, ft_lr=0.0001,
                    frozen_sha256=EXPECTED if matched else None,
                    folds={c:dict(sources="frozen" if matched else sources(c,cases),
                                  train=v[0].filename, cut=v[0].seizures[0][1],
                                  earlier_background=PREVIOUS.get(c),
                                  files=[r.filename for r in v]) for c,v in cases.items()})
    spec = out / "protocol.json"
    if spec.exists() and json.loads(spec.read_text()) != manifest:
        raise ValueError("Existing run has a different protocol")
    atomic(spec, manifest)
    records = {}
    for c, group in cases.items():
        cache = out / (c + ".prefix.pt")
        if not cache.exists():
            data = prefix(c, group[0])
            torch.save(data, cache.with_suffix(".tmp"))
            cache.with_suffix(".tmp").replace(cache)
            print("prefix", c, len(data[-1]), flush=True)
        records[c] = torch.load(cache, weights_only=True)
    for c in cases:
        path = out / (c + ".pt")
        if not path.exists():
            others = [records[k] for k in sources(c, records)] if not matched else []
            models = fit_case(c, records[c], others, pinned)
            torch.save({k: net.state_dict() for k,net in models.items()}, path.with_suffix(".tmp"))
            path.with_suffix(".tmp").replace(path)
    remaining = [(c,r,0 if i else r.seizures[0][1])
                 for c,v in cases.items() for i,r in enumerate(v)
                 if not (out / (r.filename + ".json")).exists()]
    loaded = None
    while remaining:
        available = [(c,r,start) for c,r,start in remaining if find(r.filename)]
        if not available:
            if not wait:
                raise FileNotFoundError(remaining[0][1].filename)
            time.sleep(30)
            continue
        for c, r, start in available:
            if c != loaded:
                weights = torch.load(out / (c + ".pt"), weights_only=True)
                models = {k: new_net(k.split("_")[1], v) for k,v in weights.items()}
                loaded = c
            t = time.monotonic()
            evaluate(out, c, r, start, models)
            remaining.remove((c,r,start))
            print("scored", r.filename, round(time.monotonic()-t,1), "s, left", len(remaining), flush=True)
    report(out, cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--matched", action="store_true")
    parser.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    run(args.out, args.matched, args.wait)
