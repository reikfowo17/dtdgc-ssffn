import numpy as np

from . import window_benchmark as bm

GUARD_S = 60
GAP_S = 5
POOL_S = 3 * 3600
WARMUP_S = 30


def plan(first_file, onset, earlier, limit=POOL_S, guard=GUARD_S):
    out, left = [], limit
    stop = onset - guard
    if stop > 0:
        out.append((first_file, max(0, stop - left), stop))
        left -= out[-1][2] - out[-1][1]
    return out, left, list(reversed(earlier))


def build_pool(case, manifest, args, open_edf, read_windows):
    records = manifest[case]
    i = next(k for k, (_, intervals) in enumerate(records) if intervals)
    first_file, intervals = records[i]
    onset = intervals[0][0]
    spans, left, earlier = plan(first_file, onset, [name for name, _ in records[:i]])
    xs, seg, sec, names, skipped = [], [], [], [], []

    def add(raw, name, a, b):
        warm = min(a, WARMUP_S)
        xs.append(read_windows(raw, a - warm, b, False)[warm:].astype(np.float16))
        seg.append(np.full(b - a, len(names), np.int16))
        sec.append(np.arange(a, b, dtype=np.int32))
        names.append(name)

    for name, a, b in spans:
        with open_edf(case, name, args.raw_dir) as raw:
            add(raw, name, a, b)
    for name in earlier:
        if left <= 0:
            break
        with open_edf(case, name, args.raw_dir) as raw:
            n = raw.n_times // bm.FS
            a = max(0, n - left)
            try:
                add(raw, name, a, n)
            except ValueError as error:
                if 'Missing EEG electrodes' not in str(error):
                    raise
                skipped.append(name)
                continue
            left -= n - a
    if not xs:
        raise ValueError(f'{case}: no background before the first seizure')
    return {'x': np.concatenate(xs), 'seg': np.concatenate(seg), 'sec': np.concatenate(sec),
            'names': np.array(names), 'skipped': np.array(skipped, dtype=str),
            'first_file': np.array(first_file), 'onset': np.array(onset)}


def prepare_pool(case, manifest, args, open_edf, read_windows):
    target = args.pool / f'{case}.npz'
    if target.is_file():
        return
    pool = build_pool(case, manifest, args, open_edf, read_windows)
    args.pool.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix('.tmp.npz')
    np.savez(tmp, **pool)
    tmp.replace(target)
    bm.log(f"{case}: background pool {len(pool['x'])} s from {len(pool['names'])} files, skipped {len(pool['skipped'])}")


def load_pool(path):
    with np.load(path) as z:
        pool = {k: z[k] for k in z.files}
    first = pool['names'][pool['seg']] == pool['first_file']
    if (pool['sec'][first] >= pool['onset'] - GUARD_S).any():
        raise ValueError(f'{path}: background pool reaches the first seizure')
    return pool


def already_used(pool, seed, limit):
    onset = int(pool['onset'])
    picked = np.random.default_rng(seed).choice(onset, min(onset, limit), replace=False)
    first = pool['names'][pool['seg']] == pool['first_file']
    return first & np.isin(pool['sec'], picked)


def pick(score, seg, sec, k, blocked=None, gap=GAP_S):
    free = np.ones(len(score), bool) if blocked is None else ~blocked
    out = []
    for i in np.argsort(-score, kind='stable'):
        if len(out) == k:
            break
        if free[i]:
            out.append(i)
            lo, hi = max(0, i - gap), i + gap + 1
            free[lo:hi] &= (seg[lo:hi] != seg[i]) | (np.abs(sec[lo:hi] - sec[i]) >= gap)
    return np.array(out, dtype=np.int64)


def pool_scores(model, normalizer, pool, device, batch):
    seg = pool['seg']
    return np.concatenate([bm.predict_stream(model, normalizer, pool['x'][seg == s], device, batch=batch, logit=True)
                           for s in np.unique(seg)])


def context(pool, idx, context_s):
    if context_s <= 1:
        return pool['x'][idx]
    seg = pool['seg']
    start = np.searchsorted(seg, seg[idx])
    offsets = np.arange(context_s - 1, -1, -1)
    return pool['x'][np.maximum(start[:, None], idx[:, None] - offsets[None, :])]


def extra_background(pool, model, normalizer, args, device, used_limit, k):
    score = pool_scores(model, normalizer, pool, device, args.eval_batch)
    blocked = already_used(pool, args.seed, used_limit)
    chance = np.random.default_rng(args.seed + 5000).random(len(score))
    chosen = {'rand': pick(chance, pool['seg'], pool['sec'], k, blocked),
              'hard': pick(score, pool['seg'], pool['sec'], k, blocked)}
    n = min(map(len, chosen.values()))
    chosen = {arm: idx[:n] for arm, idx in chosen.items()}
    info = {'pool_s': len(score), 'blocked': int(blocked.sum()), 'added': n, 'pool_fp': float((score > 0).mean()),
            **{f'{arm}_mean_logit': float(score[idx].mean()) if n else None for arm, idx in chosen.items()},
            **{f'{arm}_seconds': [[str(pool['names'][pool['seg'][i]]), int(pool['sec'][i])] for i in np.sort(idx)]
               for arm, idx in chosen.items()}}
    return {arm: context(pool, idx, args.context_s).astype(np.float16) for arm, idx in chosen.items()}, info
