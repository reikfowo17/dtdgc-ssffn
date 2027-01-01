import re
from dataclasses import dataclass, field

import numpy as np

from ...data import FS

CATEGORIES = ("interictal", "preictal_I", "preictal_II", "preictal_III", "ictal")
TASK_MAPS = {2: (0, 0, 0, 0, 1), 3: (0, 1, 1, 1, 2), 5: (0, 1, 2, 3, 4)}
EXCLUDED = -1
PREICTAL_S = 3600
TARGET = 400
MIN_PREICTAL = 600
ISOLATED_GAP_S = 86400


@dataclass(frozen=True)
class FileSpan:
    filename: str
    start: int
    seconds: int
    seizures: tuple[tuple[int, int], ...]


@dataclass
class CaseLabels:
    files: list
    category: dict = field(default_factory=dict)
    event: dict = field(default_factory=dict)
    seizures: list = field(default_factory=list)
    lead: int = 0


def _clock(text):
    h, m, s = (int(v) for v in text.split(":"))
    return h * 3600 + m * 60 + s


def parse_timeline(text, seconds=None):
    parts = re.split(r"(?mi)^File Name:\s*(chb[\w+]+\.edf)\s*$", text)
    spans, offset, previous = [], 0, None
    for filename, body in zip(parts[1::2], parts[2::2], strict=True):
        start = re.search(r"(?mi)^File Start Time:\s*(\d+:\d\d:\d\d)", body)
        end = re.search(r"(?mi)^File End Time:\s*(\d+:\d\d:\d\d)", body)
        marks = re.findall(r"(?mi)^Seizure(?:\s+\d+)?\s+(Start|End) Time:\s*(\d+)", body)
        pairs = tuple((int(x), int(y)) for (_, x), (_, y) in zip(marks[::2], marks[1::2], strict=True))
        if start is None or end is None:
            length = seconds[filename] if seconds is not None else 3600
            absolute = 0 if previous is None else previous + ISOLATED_GAP_S
            spans.append(FileSpan(filename, absolute, length, pairs))
            previous = absolute + length
            continue
        a, b = _clock(start[1]) % 86400, _clock(end[1]) % 86400
        absolute = a + offset
        if previous is not None and absolute < previous:
            offset += 86400
            absolute += 86400
        length = (b - a) % 86400
        if seconds is not None:
            length = seconds[filename]
        spans.append(FileSpan(filename, absolute, length, pairs))
        previous = absolute + length
    origin = spans[0].start if spans else 0
    return [FileSpan(s.filename, s.start - origin, s.seconds, s.seizures) for s in spans]


def label_case(spans, postictal_s=3600):
    seizures = sorted((s.start + a, s.start + b) for s in spans for a, b in s.seizures)
    onsets = np.array([a for a, _ in seizures], dtype=np.int64)
    offsets = np.array([b for _, b in seizures], dtype=np.int64)
    labels = CaseLabels(spans, seizures=seizures)
    for span in spans:
        t = span.start + np.arange(span.seconds, dtype=np.int64)
        category = np.zeros(span.seconds, dtype=np.int8)
        event = np.full(span.seconds, -1, dtype=np.int16)
        if len(seizures):
            nxt = np.searchsorted(onsets, t + 1, side="left")
            has_next = nxt < len(onsets)
            until = np.where(has_next, onsets[np.minimum(nxt, len(onsets) - 1)] - t, np.iinfo(np.int64).max)
            pre = has_next & (until <= PREICTAL_S)
            category[pre] = np.select([until[pre] <= 1200, until[pre] <= 2400], [3, 2], 1)
            event[pre] = nxt[pre]
            prev = np.searchsorted(offsets, t, side="right") - 1
            post = (prev >= 0) & (t - offsets[np.maximum(prev, 0)] < postictal_s)
            category[post] = EXCLUDED
            event[post] = -1
            for k, (a, b) in enumerate(seizures):
                inside = (t < b) & (t + 1 > a)
                category[inside] = 4
                event[inside] = k
        labels.category[span.filename] = category
        labels.event[span.filename] = event
    return labels


def _windows(labels, mask_fn):
    out = []
    for i, span in enumerate(labels.files):
        t = span.start + np.arange(span.seconds)
        idx = np.flatnonzero(mask_fn(labels.category[span.filename], labels.event[span.filename], t))
        out.extend((i, int(s)) for s in idx)
    return out


def split_case(labels, interictal_guard_s=3600, mode="chronological"):
    if len(labels.seizures) < 2:
        raise ValueError("Paper protocol needs at least two seizures (one train, one test)")
    if mode == "random":
        pools = {c: _windows(labels, lambda cat, ev, t, c=c: cat == c) for c in range(5)}
        return pools, {c: list(v) for c, v in pools.items()}
    if mode != "chronological":
        raise ValueError(f"Unknown split mode: {mode}")
    lead = choose_lead(labels)
    labels.lead = lead
    pre_start = labels.seizures[lead][0] - PREICTAL_S
    cutoff = labels.seizures[lead][1]
    train, test = {}, {}
    for c in range(1, 5):
        train[c] = _windows(labels, lambda cat, ev, t, c=c: (cat == c) & (ev == lead))
        test[c] = _windows(labels, lambda cat, ev, t, c=c: (cat == c) & (ev > lead) & (t >= cutoff))
    interictal = sorted(_windows(labels, lambda cat, ev, t: cat == 0),
                        key=lambda w: labels.files[w[0]].start + w[1])
    if not interictal:
        raise ValueError("No interictal windows")
    absolute = lambda w: labels.files[w[0]].start + w[1]
    before = [w for w in interictal if absolute(w) + 1 <= pre_start]
    # Never borrow future background. sample_training can oversample a short pool.
    train[0] = before[:TARGET]
    last = absolute(train[0][-1]) + 1 if train[0] else 0
    test[0] = [w for w in interictal if absolute(w) >= max(cutoff, last + interictal_guard_s)]
    if not test[4]:
        raise ValueError("No seizure after training cutoff")
    return train, test


def choose_lead(labels, min_preictal=MIN_PREICTAL):
    counts = np.zeros((len(labels.seizures), 5), dtype=np.int64)
    for name in labels.category:
        cat, ev = labels.category[name], labels.event[name]
        ok = ev >= 0
        np.add.at(counts, (ev[ok], cat[ok]), 1)
    usable = [k for k in range(len(labels.seizures) - 1)
              if counts[k, 4] >= 1 and (counts[k, 1:4] >= min_preictal).all()]
    if usable:
        return usable[0]
    scored = [((counts[k, 1:4] > 0).sum(), counts[k, 1:4].sum(), -k) for k in range(len(labels.seizures) - 1)
              if counts[k, 4] >= 1]
    return -max(scored)[2]


def sample_training(labels, pool, seed, target=TARGET):
    rng = np.random.default_rng(seed)
    starts, info = {}, {}
    for c in range(5):
        per_target = int(target if isinstance(target, int) else target[c])
        grid = [(i, s * FS) for i, s in pool[c]]
        if not grid:
            info[CATEGORIES[c]] = {"pool_1s": 0, "unique": 0, "with_replacement": 0, "unavailable": True}
            continue
        candidates = grid
        if len(grid) < per_target:
            have = set(pool[c])
            half = [(i, s * FS + FS // 2) for i, s in pool[c] if (i, s + 1) in have]
            candidates = grid + half
        candidates = np.array(candidates, dtype=np.int64)
        if len(candidates) >= per_target:
            chosen = candidates[rng.choice(len(candidates), per_target, replace=False)]
            repeats = 0
        else:
            extra = candidates[rng.choice(len(candidates), per_target - len(candidates), replace=True)]
            chosen = np.concatenate((candidates, extra))
            repeats = per_target - len(candidates)
        starts[c] = chosen
        info[CATEGORIES[c]] = {"pool_1s": len(grid), "unique": int(min(len(candidates), per_target)),
                               "with_replacement": int(repeats)}
    return starts, info


def exclude_training(test, starts):
    covered = set()
    for rows in starts.values():
        for i, start in rows:
            first = int(start) // FS
            covered.add((int(i), first))
            if int(start) % FS:
                covered.add((int(i), first + 1))
    return {c: [w for w in rows if w not in covered] for c, rows in test.items()}


def overlap_split(labels, seed, target=TARGET):
    rng = np.random.default_rng(seed)
    train, test, info = {}, {}, {}
    for c in range(5):
        grid = _windows(labels, lambda cat, ev, t, c=c: cat == c)
        have = set(grid)
        pool = [(i, s * FS) for i, s in grid] + [(i, s * FS + FS // 2) for i, s in grid if (i, s + 1) in have]
        if not pool:
            raise ValueError(f"No windows for {CATEGORIES[c]}")
        if len(pool) >= target:
            picks = rng.choice(len(pool), target, replace=False)
        else:
            picks = np.concatenate((np.arange(len(pool)), rng.choice(len(pool), target - len(pool))))
        chosen = set(picks.tolist())
        train[c] = np.array([pool[k] for k in picks], dtype=np.int64)
        test[c] = [pool[k] for k in range(len(pool)) if k not in chosen]
        info[CATEGORIES[c]] = {"pool_half_s": len(pool), "unique": len(chosen), "test": len(test[c])}
    return train, test, info


def overlap_80_20_split(labels, seed, pool_size=500, train_frac=0.8):
    rng = np.random.default_rng(seed)
    train, test, info = {}, {}, {}
    n_train = int(round(pool_size * train_frac))
    for c in range(5):
        grid = _windows(labels, lambda cat, ev, t, c=c: cat == c)
        have = set(grid)
        pool = sorted(
            [(int(i), int(s * FS)) for i, s in grid]
            + [(int(i), int(s * FS + FS // 2)) for i, s in grid if (i, s + 1) in have]
        )
        if not pool:
            raise ValueError(f"No windows for {CATEGORIES[c]}")
        total_half = len(pool)
        if len(pool) >= pool_size:
            pool = pool[:pool_size]
        else:
            extra = rng.choice(len(pool), pool_size - len(pool), replace=True)
            pool = [pool[k] for k in range(len(pool))] + [pool[int(k)] for k in extra]
        perm = rng.permutation(pool_size)
        train[c] = np.array([pool[int(k)] for k in perm[:n_train]], dtype=np.int64)
        test[c] = [(int(pool[int(k)][0]), int(pool[int(k)][1])) for k in perm[n_train:]]
        info[CATEGORIES[c]] = {
            "pool_half_s_total": int(total_half),
            "pool_used": int(pool_size),
            "train": int(n_train),
            "test": int(pool_size - n_train),
        }
    return train, test, info
