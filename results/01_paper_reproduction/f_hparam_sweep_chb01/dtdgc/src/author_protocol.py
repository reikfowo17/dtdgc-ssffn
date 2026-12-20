"""Protocol as clarified by the first author (Rui Ma, e-mail reply; see docs/author-reply.md).

Stated by the author:
  * seizures closer than 1 h are one episode; chb01 trains on chb01_03 + chb01_04 (first episode);
  * the chb01 test set is 500 s drawn at random from chb01_15/21/26 with 1 s windows, 400 s non-seizure;
  * F1 is computed per label from the confusion matrix and averaged (macro);
  * short categories are filled by overlapping windows and Gaussian white noise;
  * the binary non-seizure class merges preictal and interictal windows.

Assumptions of this implementation (not stated by the author):
  * categories are relative to the EPISODE onset: 60-40 / 40-20 / 20-0 min before it are preictal-I/II/III,
    seizure seconds are ictal, every other second (including gaps inside an episode and after it) is
    interictal; no post-ictal exclusion, because the author's chb01 test files contain post-seizure data;
  * training draws 400 windows per category (the paper's 2000 s set) from the first episode's files,
    extending to earlier files only for a category those files lack (preictal only within its hour);
    when the first episode has no recorded preictal-I/II/III at all (recording gap, e.g. chb11, chb19),
    the earliest episode that has all five categories is used for training instead;
  * the 3/5-class test takes 100 windows per category (5 x 100 = 500 s); when the test files lack a
    category (chb01: preictal-I), the file recorded just before each test file is added for that category;
  * 1 s windows on a 1 s grid for testing; Gaussian noise std = noise_std x the clip's channel std.
"""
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
    seizures: tuple  # absolute (onset, offset) pairs
    files: tuple  # files that contain one of its seizures


def episodes(spans, gap_s=EPISODE_GAP_S):
    """Merge seizures whose onset is < gap_s after the previous seizure's offset."""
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
    """Category per complete 1 s window of one file (see module docstring)."""
    t = span.start + np.arange(span.seconds, dtype=np.int64)
    category = np.zeros(span.seconds, dtype=np.int8)
    onsets = np.array([e.onset for e in eps], dtype=np.int64)
    if len(onsets):
        nxt = np.searchsorted(onsets, t + 1, side="left")  # first episode onset >= t + 1
        has = nxt < len(onsets)
        until = np.where(has, onsets[np.minimum(nxt, len(onsets) - 1)] - t, np.iinfo(np.int64).max)
        pre = has & (until <= PREICTAL_S)
        category[pre] = np.select([until[pre] <= 1200, until[pre] <= 2400], [3, 2], 1)
    for e in eps:
        for a, b in e.seizures:
            category[(t < b) & (t + 1 > a)] = 4
    return category


def split_files(spans, eps, case, test_files=None, seed=0, lead=0):
    """(train files, test files, support files): train on episode `lead`, test on later episodes."""
    if len(eps) < lead + 2:
        raise ValueError("Need a training episode and at least one later episode")
    names = [s.filename for s in spans]
    train = list(eps[lead].files)
    if test_files is None and lead == 0:
        test_files = AUTHOR_TEST_FILES.get(case)
    if test_files is None:  # generic rule: up to 3 random later episodes, the file holding each onset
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
    """(file, second) of every 1 s window of `category` in `files` (file order)."""
    by_name = {s.filename: s for s in spans}
    return [(f, int(s)) for f in files if f in by_name for s in np.flatnonzero(labels[f] == category)]


def training_pools(spans, labels, train_files, onset):
    """Window pool per category. A category absent from train_files is looked up in earlier files:
    interictal in any earlier file, preictal only in files that overlap the hour before `onset`."""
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
    """First episode whose files (see training_pools) hold all five categories; 0 if none does."""
    for k, e in enumerate(eps[:-1]):
        pools, _ = training_pools(spans, labels, list(e.files), e.onset)
        if all(pools[c] for c in range(5)):
            return k
    return 0


def draw_training(pools, seed, target=TRAIN_PER_CATEGORY, step=FS // 2):
    """Rows (file, start sample, category, noisy) per category: distinct 1 s windows, then windows shifted
    by multiples of `step` samples (default 0.5 s), then Gaussian-noise copies of random candidates
    (noisy=True) to reach `target`."""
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
    """Gaussian white noise scaled to each clip's per-channel standard deviation."""
    out = clips.copy()
    if noisy.any():
        scale = clips[noisy].std(axis=-1, keepdims=True) * noise_std
        out[noisy] += rng.standard_normal(out[noisy].shape) * scale
    return out


def test_pools(spans, labels, test_files, support_files, task, per_category=TEST_PER_CATEGORY):
    """Candidate test windows per category; support files only fill multi-class categories."""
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
    """Indices into the concatenated pools (category order) for one 500 s test draw.

    Binary: 100 ictal + 400 non-seizure drawn uniformly from every non-ictal window of the test files.
    Multi-class: 100 per category (fewer, without replacement, when a category is short)."""
    rng = np.random.default_rng(seed)
    offsets = np.cumsum([0] + [len(pools[c]) for c in range(5)])
    pick = lambda idx, n: rng.choice(idx, min(n, len(idx)), replace=False)  # noqa: E731
    if task == 2:
        background = np.arange(offsets[0], offsets[4])
        ictal = np.arange(offsets[4], offsets[5])
        return np.concatenate((pick(background, 4 * per_category), pick(ictal, per_category)))
    return np.concatenate([pick(np.arange(offsets[c], offsets[c + 1]), per_category) for c in range(5)])


POOL_PER_CATEGORY = 500  # 400 train + 100 test per category: the paper's 2000 s and the e-mail's 500 s
POOL_TRAIN = 400


def pooled_split(spans, labels, files, seed, mode):
    """LEAKAGE DIAGNOSTIC: build POOL_PER_CATEGORY samples per category from `files`, THEN split 400/100.

    mode="augment": distinct 1 s windows, then 0.5 s shifted windows, then Gaussian-noise copies, only as
        far as needed to reach 500 (the e-mail's augmentation applied before the split);
    mode="overlap": the earliest 500 starts of the contiguous 0.5 s grid (adjacent samples share half
        their signal), noise copies if short; this repeats the report's overlap-then-80/20 experiment.
    Returns train rows and test rows, each (file, start sample, category, noisy), and per-category info.
    """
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
