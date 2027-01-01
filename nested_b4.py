"""Subject-grouped, nested evaluation on the personal B4 benchmark.

Scored intervals are read with empty annotation lists. Each subject has access
to their own labeled first event only. Meta models see other people only.
"""
import hashlib
import itertools
import json
import time
from pathlib import Path

import numpy as np
import torch
from scipy.ndimage import minimum_filter1d

from personal_b4 import (MODELS, SEEDS, atomic, logits, make_inputs, prefix,
                         read, train, write_csv)
from rapid_study import trailing
from rapid_validation import measure, summary
from src.benchmark.causal_norm import causal_z
from src.benchmark.fa_calibration import (Case, COLLAR_S, MAX_ALARM_S, MERGE_S, PAD,
                                          merge, overlaps, runs, split_long, subject)
from src.data import Record, parse_summary

BASE = Path("runs/b4-personal")
OUT = Path("runs/nested-b4")
CACHE = OUT / "features"
FOLDS = 5


def assignments():
    cases = [f"chb{i:02}" for i in range(1, 25)]
    people = sorted(set(map(subject, cases)))
    np.random.default_rng(7).shuffle(people)
    return {c: people.index(subject(c)) % FOLDS for c in cases}


def training_cases(groups, excluded):
    forbidden = {subject(c) for c, group in groups.items() if group in excluded}
    return [c for c in groups if subject(c) not in forbidden]


def ps_only(states):
    result = {k[3:]: v for k, v in states.items() if k.startswith("PS_")}
    if set(result) != {f"{mode}_{s}" for mode in MODELS for s in SEEDS}:
        raise ValueError("Unexpected PS model roster")
    return result


def manifest():
    source = json.loads((BASE / "protocol.json").read_text())
    if source["matched"] or set(source["folds"]) != set(assignments()):
        raise ValueError("Require full cohort")
    return source["folds"]


def verified_ps(case, fold):
    # Rebuild every weight and all BatchNorm buffers from this prefix only.
    cutoff = fold["cut"]
    path, = Path("data").rglob(case + "-summary.txt")
    first = next(r for r in parse_summary(path.read_text()) if r.seizures)
    if first.filename != fold["train"] or first.seizures[0][1] != cutoff:
        raise ValueError("Invalid training interval")
    stored = torch.load(BASE / (case + ".prefix.pt"), weights_only=True)
    data = prefix(case, Record(first.filename, first.seizures[:1]))
    torch.testing.assert_close(data, stored, atol=0, rtol=0)
    states = ps_only(torch.load(BASE / (case + ".pt"), weights_only=True))
    models = {}
    for mode, seed in itertools.product(MODELS, SEEDS):
        name = f"{mode}_{seed}"
        net = train([data], mode, seed)
        torch.testing.assert_close(net.state_dict(), states[name], atol=0, rtol=0)
        models[name] = net
    return models, data


def extract_case(case, fold, columns):
    from b4_candidates import features
    if all((CACHE / (f + ".npy")).exists() for f in fold["files"]):
        return
    models, data = verified_ps(case, fold)
    print(case, "verified PS refits", flush=True)
    for i, f in enumerate(fold["files"]):
        path = CACHE / (f + ".npy")
        if path.exists():
            continue
        start = fold["cut"] if not i else 0
        if not f.startswith(case) or (not i and f != fold["train"]):
            raise ValueError(f)
        x, _ = read(Record(f, ()), start)
        p, b = make_inputs(x)
        scores = logits(models, p, b)
        values = features(x, p, b, scores, data)
        if not columns.exists():
            atomic(columns, list(values))
        if list(values) != json.loads(columns.read_text()):
            raise ValueError("Inconsistent feature schema")
        a = np.column_stack(list(values.values())).astype(np.float32)
        if a.shape[0] != len(x) or not np.isfinite(a).all():
            raise ValueError(f)
        tmp = path.with_suffix(".tmp.npy")
        np.save(tmp, a)
        tmp.replace(path)


def extract_all():
    CACHE.mkdir(parents=True, exist_ok=True)
    check = OUT / "inputs.json"
    source = manifest()
    meta = dict(groups=assignments(), source=source, seeds=list(SEEDS),
                feature_sha256=hashlib.sha256(Path("b4_candidates.py").read_bytes()).hexdigest())
    if check.exists() and json.loads(check.read_text()) != meta:
        raise ValueError("A different input manifest already exists")
    atomic(check, meta)
    for case, fold in source.items():
        t = time.monotonic()
        extract_case(case, fold, OUT / "columns.json")
        print(case, len(fold["files"]), "files", round(time.monotonic() - t, 1), "s", flush=True)


def signals(raw):
    # Predictions are log odds. Keep absolute and past-normalized candidates.
    z = causal_z(raw, window_s=1200, guard_s=60, min_n=30, eps=1.25)
    adjusted = raw + 1.4*z.clip(-5, 8)
    result = {}
    for name, x in (("absolute", raw), ("adaptive", adjusted)):
        for width in (4, 10, 18):
            v = trailing(x, width)
            result[f"{name}_{width}"] = minimum_filter1d(v, 2, mode="nearest", origin=0)
    return result


def packed(x):
    return np.concatenate([np.pad(a, (0,PAD)) for a in x])


def counts(mask, a, b):
    starts, ends = runs(mask)
    hits = overlaps(a,b,starts,ends).sum()
    starts, ends = split_long(*merge(starts, ends, MERGE_S), MAX_ALARM_S)
    fa = (~overlaps(starts, ends, a-COLLAR_S, b+COLLAR_S)).sum()
    return int(hits), int(fa), int((ends-starts).sum())


def packed_counts(flags, targets):
    return counts(packed(flags), *runs(packed(targets)))


def expand(a):
    # Short versus sustained evidence, always reset on each file.
    return np.column_stack([a, trailing(a, 16).astype("f")])


def labels(f):
    with np.load(BASE / (f + ".npz")) as z:
        return z["cat"] == 4


def matrix(f):
    return np.load(CACHE / (f + ".npy"))


def training_rows(files):
    # Uniform sampling of background, retaining all seizures. Limit the
    # influence of long seizures via inverse square root duration weights.
    rng = np.random.default_rng(7)
    data, classes, weights = [], [], []
    for f in files:
        y = labels(f)
        ids = np.flatnonzero(y | (rng.random(len(y)) < 1/12))
        w = np.ones(len(y), dtype=np.float32)
        for start, stop in zip(*runs(y), strict=True):
            w[start:stop] = np.clip(np.sqrt(45 / (stop-start)), .4, 3)
        data.append(expand(matrix(f))[ids])
        classes.append(y[ids])
        weights.append(w[ids])
    return tuple(np.concatenate(a) for a in (data, classes, weights))


def fit_models(x, y, w):
    import lightgbm as lgb
    from torch import nn

    # Only the supplied training folds set normalization and class weights.
    tree_weight = w.copy()
    tree_weight[y] *= .25*w[~y].sum()/w[y].sum()
    config = dict(objective="binary", learning_rate=.065, num_leaves=15,
                  min_data_in_leaf=70, lambda_l2=8., feature_fraction=.72,
                  bagging_fraction=.82, bagging_freq=1, seed=7, max_bin=95,
                  deterministic=True, force_col_wise=True, num_threads=2, verbosity=-1)
    dataset = lgb.Dataset(x, label=y.astype("i"), weight=tree_weight)
    trees = lgb.train(config, dataset, num_boost_round=105)

    center = x.mean(0, dtype=np.float64).astype("f")
    scale = x.std(0, dtype=np.float64).astype("f").clip(.001)
    tx = torch.from_numpy(((x-center)/scale).clip(-6,6))
    ty = torch.from_numpy(y.astype("f"))
    probs = w.astype(np.float64)
    probs[y] *= .25*probs[~y].sum()/probs[y].sum()
    probs /= probs.sum()
    nets = []
    for seed in (7,11,23):
        torch.manual_seed(seed)
        net = nn.Sequential(nn.Dropout(.12), nn.Linear(x.shape[1], 64), nn.GELU(),
                            nn.Dropout(.35), nn.Linear(64,24), nn.GELU(),
                            nn.Dropout(.15), nn.Linear(24,1))
        opt = torch.optim.AdamW(net.parameters(), lr=.002)
        indices = np.random.default_rng(seed).choice(len(y), size=(700,256), p=probs)
        for ix in torch.from_numpy(indices):
            opt.zero_grad()
            score = net(tx[ix] + .075*torch.randn_like(tx[ix]))[:,0]
            loss = nn.functional.binary_cross_entropy_with_logits(score,ty[ix])
            loss.backward()
            opt.step()
        nets.append(net.eval())
    return trees, nets, center, scale


@torch.inference_mode()
def predict(models, a):
    tree, nets, center, scale = models
    x = expand(a)
    z = tree.predict(x, raw_score=True, num_threads=2)
    xx = torch.from_numpy(((x-center)/scale).clip(-6,6))
    mlp = torch.stack([net(xx)[:,0] for net in nets]).mean(0).numpy()
    if not np.isfinite(z).all() or not np.isfinite(mlp).all():
        raise ValueError("Invalid predictions")
    return np.column_stack([z, mlp]).astype("f")


def files_for(source, cases):
    return [f for case in cases for f in source[case]["files"]]


def crossfit(groups, source):
    # Each two-group exclusion serves both directions of inner validation.
    keys = sorted(set(groups.values()))
    for excluded in [*itertools.combinations(keys,2), *[(k,) for k in keys]]:
        path = OUT / ("omit-" + "-".join(map(str,excluded)))
        path.mkdir(exist_ok=True)
        fit = training_cases(groups, excluded)
        held = sorted(set(groups) - set(fit))
        spec = dict(excluded=list(excluded), training=fit, predicted=held)
        marker = path / "roster.json"
        if marker.exists():
            if json.loads(marker.read_text()) != spec:
                raise ValueError("Invalid cache roster")
            continue
        t = time.monotonic()
        models = fit_models(*training_rows(files_for(source, fit)))
        for f in files_for(source, held):
            np.save(path / (f + ".npy"), predict(models, matrix(f)))
        atomic(marker, spec)
        print("excluded", excluded, "elapsed", round(time.monotonic()-t), flush=True)


def predictions_for(outer, cases, groups, source):
    for c in cases:
        omit = sorted({outer, groups[c]})
        path = OUT / ("omit-" + "-".join(map(str,omit)))
        spec = json.loads((path / "roster.json").read_text())
        if spec["training"] != training_cases(groups, omit) or c not in spec["predicted"]:
            raise ValueError("Training roster mismatch")
        for f in source[c]["files"]:
            yield c, f, np.load(path / (f + ".npy"))


def evidence(pred):
    tree, mlp = pred.T
    joint = .5*(tree + mlp)
    return {"tree": tree, "mlp": mlp, "joint": joint}


def calibrate(values, target):
    # Pool validation records with inactive padding so alarms cannot merge
    # across EEG boundaries. Only the highest-scoring 5% can qualify.
    a, b, hours = target
    n = len(values)
    k = max(1, int(hours * 3600 * .05))
    lim = np.partition(values, n-k)[n-k]
    ids = np.flatnonzero(values >= lim)
    if len(ids) > k*2:
        ids = np.flatnonzero(values > lim)
    v = values[ids]
    order = np.sort(v)[::-1]
    if not len(order):
        return None
    # Alarm merging makes FA/h nonmonotonic. Test a coarse grid of alert
    # fractions, then refine around the most sensitive feasible point.
    def candidate(mid):
        threshold = order[mid]
        active = ids[v >= threshold]
        gaps, = np.where(np.diff(active) > 1)
        raw_a, raw_b = active[np.r_[0,gaps+1]], active[np.r_[gaps,len(active)-1]]+1
        starts, ends = split_long(*merge(raw_a, raw_b, MERGE_S), MAX_ALARM_S)
        fa = int((~overlaps(starts, ends, a-COLLAR_S, b+COLLAR_S)).sum())
        seconds = int((ends-starts).sum())
        if fa > hours or seconds > .05*hours*3600:
            return None
        hits = int(overlaps(a,b,raw_a,raw_b).sum())
        return dict(threshold=float(threshold), hits=hits, seizures=len(a),
                    fa=fa, hours=float(hours), alarm_s=seconds)

    points = np.unique(np.linspace(0, len(order)-1, 65, dtype=int))
    valid = [(j,r) for j in points if (r := candidate(j)) is not None]
    if not valid:
        return None
    last = valid[-1][0]
    stop = min(len(order)-1, last + int(np.ceil(len(order)/64)))
    for j in np.unique(np.linspace(last,stop,17,dtype=int)):
        row = candidate(j)
        if row:
            valid.append((j,row))
    return max(valid, key=lambda pair: (pair[1]["hits"], -pair[1]["fa"], pair[0]))[1]


def select(outer, groups, source):
    inner = training_cases(groups, (outer,))
    pairs = list(predictions_for(outer, inner, groups, source))
    y = [labels(f) for _,f,_ in pairs]
    hours = sum(int((~v).sum()) for v in y)/3600
    target = (*runs(packed(y)), hours)
    choices = []
    for model in ("joint","tree","mlp"):
        streams = [signals(evidence(d)[model]) for _,_,d in pairs]
        for rule in streams[0]:
            values = np.concatenate([np.pad(s[rule],(0,PAD),constant_values=-np.inf)
                                     for s in streams])
            choice = calibrate(values,target)
            if choice is not None:
                choices.append(dict(model=model, rule=rule, **choice))
    # Prefer the ensemble on near ties, then shorter smoothing and less alarm time.
    def rank(row):
        return (row["hits"] + 1.5*(row["model"]=="joint"),
                -int(row["rule"].split("_")[1]), -row["alarm_s"])
    return max(choices,key=rank), choices


def freeze(groups, source):
    plans = {}
    all_rows = []
    for fold in sorted(set(groups.values())):
        best, choices = select(fold, groups, source)
        # The joint classifier is a second, predeclared comparator. Evaluate
        # all three families at their own inner-selected operating points.
        plan = {"nested":best}
        for family in ("joint","tree","mlp"):
            plan[family] = max((r for r in choices if r["model"] == family),
                               key=lambda r:(r["hits"], -int(r["rule"].split("_")[1]), -r["alarm_s"]))
        plans[str(fold)] = plan
        all_rows.extend(dict(outer=fold,**row) for row in choices)
        print("locked calibration", fold, flush=True)
    write_csv(OUT / "inner.csv", all_rows)
    atomic(OUT / "locked.json", plans)


def issue(groups, source):
    # No target labels here. Materialize all alarms before opening test cases.
    plans = json.loads((OUT / "locked.json").read_text())
    dest = OUT / "alarms"
    dest.mkdir(exist_ok=True)
    for fold in sorted(set(groups.values())):
        held = [c for c,g in groups.items() if g == fold]
        for c, f, d in predictions_for(fold, held, groups, source):
            flags = {}
            for method, params in plans[str(fold)].items():
                score = evidence(d)[params["model"]]
                flags[method] = signals(score)[params["rule"]] >= params["threshold"]
            np.savez_compressed(dest / (f + ".npz"), **flags)


def evaluate(groups, source):
    rows, table = [], []
    for c, fold in source.items():
        for f in fold["files"]:
            ref = Case(BASE / (f + ".npz"))
            with np.load(OUT / "alarms" / (f + ".npz")) as z:
                for method in z.files:
                    rows.append(dict(case=c, fold=groups[c], file=f, model=method,
                                     **measure(ref,z[method])))
    for c in [*source, "all"]:
        for method in ("nested","joint","tree","mlp"):
            subset = [r for r in rows if r["model"] == method and c in (r["case"],"all")]
            stats = summary(subset)
            if c == "all":
                if len(subset)!=474 or stats["n"] != 174 or not np.isclose(stats["hours"],689.1858333333333):
                    raise ValueError("Incomplete evaluation")
                print(method, stats, flush=True)
            table.append(dict(case=c, model=method, **stats))
    write_csv(OUT / "events.csv", rows)
    write_csv(OUT / "summary.csv", table)


def code_hashes():
    files = ["nested_b4.py","competitive_report.py","b4_latency.py","baseline_study.py",
             "src/data.py","src/spectral/three_branch.py","src/montage.py","personal_b4.py","competitive_train.py","b4_candidates.py",
             "rapid_study.py","rapid_validation.py","src/benchmark/causal_norm.py",
             "src/benchmark/fa_calibration.py","src/spectral/features.py",
             "src/spectral/adaptive_background.py","src/spectral/bands.py"]
    return {f: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files}


def run():
    groups, source = assignments(), manifest()
    OUT.mkdir(exist_ok=True,parents=True)
    prereg = OUT / "design.json"
    design = dict(hashes=code_hashes(), groups=groups, primary="nested",
                  controls=["tree","mlp","joint"], training="other subjects only",
                  target_fa_h=1, reference="runs/b4-personal")
    if prereg.exists() and json.loads(prereg.read_text()) != design:
        raise ValueError("Changed design, use a fresh output directory")
    atomic(prereg, design)
    extract_all()
    crossfit(groups, source)
    freeze(groups, source)
    issue(groups, source)
    evaluate(groups, source)


if __name__ == "__main__":
    run()

