from dataclasses import dataclass

import numpy as np

FS = 256
PREICTAL_S = 3600
EPISODE_GAP_S = 3600
TRAIN_PER_CATEGORY = 400
TEST_PER_CATEGORY = 100
CATEGORIES = ("interictal", "preictal_I", "preictal_II", "preictal_III", "ictal")
TASK_MAPS = {2: (0, 0, 0, 0, 1), 3: (0, 1, 1, 1, 2), 5: (0, 1, 2, 3, 4)}
AUTHOR_TEST_FILES = {"chb01": ("chb01_15.edf", "chb01_21.edf", "chb01_26.edf")}


@dataclass(frozen=True)
class Episode:
    onset: int
    offset: int
    seizures: tuple
    files: tuple


def episodes(spans, gap_s=EPISODE_GAP_S):
    events = sorted((s.start + a, s.start + b, s.filename) for s in spans for a, b in s.seizures)
    groups = []
    for onset, offset, name in events:
        if groups and onset - groups[-1][-1][1] < gap_s:
            groups[-1].append((onset, offset, name))
        else:
            groups.append([(onset, offset, name)])
    return [Episode(g[0][0], max(e[1] for e in g), tuple((a, b) for a, b, _ in g),
                    tuple(dict.fromkeys(n for _, _, n in g))) for g in groups]


def label_file(span, eps):
    t = span.start + np.arange(span.seconds, dtype=np.int64)
    category = np.zeros(span.seconds, dtype=np.int8)
    onsets = np.array([e.onset for e in eps], dtype=np.int64)
    if len(onsets):
        nxt = np.searchsorted(onsets, t + 1, side="left")
        has = nxt < len(onsets)
        until = np.where(has, onsets[np.minimum(nxt, len(onsets) - 1)] - t, np.iinfo(np.int64).max)
        pre = has & (until <= PREICTAL_S)
        category[pre] = np.select([until[pre] <= 1200, until[pre] <= 2400], [3, 2], 1)
    for e in eps:
        for a, b in e.seizures:
            category[(t < b) & (t + 1 > a)] = 4
    return category


def split_files(spans, eps, case, test_files=None, seed=0, lead=0):
    if len(eps) < lead + 2:
        raise ValueError("Need a training episode and at least one later episode")
    names = [s.filename for s in spans]
    train = list(eps[lead].files)
    if test_files is None and lead == 0:
        test_files = AUTHOR_TEST_FILES.get(case)
    if test_files is None:
        starts = list(dict.fromkeys(e.files[0] for e in eps[lead + 1:]))
        rng = np.random.default_rng(seed)
        test_files = sorted(rng.choice(starts, min(3, len(starts)), replace=False).tolist(), key=names.index)
    test_files = list(test_files)
    if set(test_files) & set(train):
        raise ValueError("A test file is also a training file")
    support = []
    for name in test_files:
        i = names.index(name)
        if i and names[i - 1] not in train and names[i - 1] not in test_files:
            support.append(names[i - 1])
    return train, test_files, support


def windows(spans, labels, files, category):
    by_name = {s.filename: s for s in spans}
    return [(f, int(s)) for f in files if f in by_name for s in np.flatnonzero(labels[f] == category)]


def training_pools(spans, labels, train_files, onset):
    names = [s.filename for s in spans]
    by_name = {s.filename: s for s in spans}
    first = min(names.index(f) for f in train_files)
    pools, sources = {}, {}
    for c in range(5):
        files = list(train_files)
        pool = windows(spans, labels, files, c)
        k = first
        while not pool and k > 0:
            k -= 1
            span = by_name[names[k]]
            if c in (1, 2, 3) and span.start + span.seconds <= onset - PREICTAL_S:
                break
            files.insert(0, names[k])
            pool = windows(spans, labels, files, c)
        pools[c], sources[CATEGORIES[c]] = pool, (files if pool else [])
    return pools, sources


def choose_lead(spans, labels, eps):
    for k, e in enumerate(eps[:-1]):
        pools, _ = training_pools(spans, labels, list(e.files), e.onset)
        if all(pools[c] for c in range(5)):
            return k
    return 0


def draw_training(pools, seed, target=TRAIN_PER_CATEGORY, step=FS // 2):
    shifts = range(step, FS, step)
    rng = np.random.default_rng(seed)
    rows, info = [], {}
    for c, pool in pools.items():
        if not pool:
            info[CATEGORIES[c]] = {"available_s": 0, "unavailable": True}
            continue
        candidates = [(f, s * FS) for f, s in pool]
        if len(candidates) < target:
            have = set(pool)
            candidates += [(f, s * FS + d) for f, s in pool if (f, s + 1) in have for d in shifts]
        if len(candidates) >= target:
            picks = rng.choice(len(candidates), target, replace=False)
            noisy = np.zeros(target, dtype=bool)
        else:
            extra = rng.choice(len(candidates), target - len(candidates), replace=True)
            picks = np.concatenate((np.arange(len(candidates)), extra))
            noisy = np.arange(target) >= len(candidates)
        rows += [(candidates[k][0], candidates[k][1], c, bool(n)) for k, n in zip(picks, noisy, strict=True)]
        info[CATEGORIES[c]] = {"available_s": len(pool), "distinct_windows": int(min(len(candidates), target)),
                               "noise_augmented": int(noisy.sum())}
    return rows, info


def add_noise(clips, noisy, rng, noise_std):
    out = clips.copy()
    if noisy.any():
        scale = clips[noisy].std(axis=-1, keepdims=True) * noise_std
        out[noisy] += rng.standard_normal(out[noisy].shape) * scale
    return out


def test_pools(spans, labels, test_files, support_files, task, per_category=TEST_PER_CATEGORY):
    pools, sources = {}, {}
    for c in range(5):
        pool = windows(spans, labels, test_files, c)
        files = list(test_files)
        if task > 2 and len(pool) < per_category and support_files:
            files += support_files
            pool += windows(spans, labels, support_files, c)
        pools[c], sources[CATEGORIES[c]] = pool, files
    return pools, sources


def draw_test(pools, task, seed, per_category=TEST_PER_CATEGORY):
    rng = np.random.default_rng(seed)
    offsets = np.cumsum([0] + [len(pools[c]) for c in range(5)])
    pick = lambda idx, n: rng.choice(idx, min(n, len(idx)), replace=False)
    if task == 2:
        background = np.arange(offsets[0], offsets[4])
        ictal = np.arange(offsets[4], offsets[5])
        return np.concatenate((pick(background, 4 * per_category), pick(ictal, per_category)))
    return np.concatenate([pick(np.arange(offsets[c], offsets[c + 1]), per_category) for c in range(5)])


POOL_PER_CATEGORY = 500
POOL_TRAIN = 400


def pooled_split(spans, labels, files, seed, mode):
    if mode not in ("augment", "overlap"):
        raise ValueError(f"Unknown pooled mode: {mode}")
    rng = np.random.default_rng(seed)
    order = {s.filename: i for i, s in enumerate(spans)}
    train, test, info = [], [], {}
    for c in range(5):
        grid = windows(spans, labels, files, c)
        if not grid:
            raise ValueError(f"No {CATEGORIES[c]} windows in {files}")
        have = set(grid)
        half = [(f, s * FS + FS // 2) for f, s in grid if (f, s + 1) in have]
        if mode == "overlap":
            pool = sorted([(f, s * FS) for f, s in grid] + half, key=lambda w: (order[w[0]], w[1]))
            base = pool[:POOL_PER_CATEGORY]
        else:
            pool = [(f, s * FS) for f, s in grid]
            if len(pool) < POOL_PER_CATEGORY:
                pool += half
            pick = rng.choice(len(pool), min(len(pool), POOL_PER_CATEGORY), replace=False)
            base = [pool[k] for k in pick]
        rows = [(f, int(s), c, False) for f, s in base]
        if len(rows) < POOL_PER_CATEGORY:
            extra = rng.choice(len(rows), POOL_PER_CATEGORY - len(rows), replace=True)
            rows += [(rows[k][0], rows[k][1], c, True) for k in extra]
        perm = rng.permutation(POOL_PER_CATEGORY)
        train += [rows[k] for k in perm[:POOL_TRAIN]]
        test += [rows[k] for k in perm[POOL_TRAIN:]]
        info[CATEGORIES[c]] = {"available_s": len(grid), "distinct": len(base),
                               "noise_copies": POOL_PER_CATEGORY - len(base)}
    return train, test, info
