"""Paper protocol (Ma et al., 2026, "Experiment setup", Fig. 6): five window categories.

Every complete 1 s window of a case is placed on one absolute timeline built from the
summary's File Start/End Time fields, so 60 min preictal periods may span EDF boundaries.

Categories: 0 interictal, 1 preictal-I (60-40 min before onset), 2 preictal-II (40-20),
3 preictal-III (20-0), 4 ictal. Tasks merge them as in Fig. 6.
Train: lead (first) seizure only -> its ictal and preictal windows, plus interictal windows
recorded before its preictal period; 400 per category (50% overlap, then resampling with
replacement, only when a category is short). Test: windows of all later seizures and the
remaining interictal windows; nothing from the training side is ever tested.
"""
import re
from dataclasses import dataclass, field

import numpy as np

from .data import FS

CATEGORIES = ("interictal", "preictal_I", "preictal_II", "preictal_III", "ictal")
TASK_MAPS = {2: (0, 0, 0, 0, 1), 3: (0, 1, 1, 1, 2), 5: (0, 1, 2, 3, 4)}
EXCLUDED = -1
PREICTAL_S = 3600
TARGET = 400
MIN_PREICTAL = 600  # windows per preictal sub-category for a seizure to serve as the training event
ISOLATED_GAP_S = 86400


@dataclass(frozen=True)
class FileSpan:
    filename: str
    start: int  # absolute seconds on the case timeline
    seconds: int  # complete 1 s windows
    seizures: tuple[tuple[int, int], ...]  # relative to the file


@dataclass
class CaseLabels:
    files: list
    category: dict = field(default_factory=dict)  # filename -> int8 array per window
    event: dict = field(default_factory=dict)  # filename -> int16 seizure index or -1
    seizures: list = field(default_factory=list)  # absolute (onset, offset), sorted
    lead: int = 0  # index of the training seizure, set by split_case
    lead_set: list = field(default_factory=list)  # seizures of the training episode, set by split_case


def _clock(text):
    h, m, s = (int(v) for v in text.split(":"))
    return h * 3600 + m * 60 + s


def parse_timeline(text, seconds=None):
    """Files with absolute start times; clock wraps past midnight are unrolled.

    `seconds` optionally maps filename -> true number of complete windows (from the EDF).
    """
    parts = re.split(r"(?mi)^File Name:\s*(chb[\w+]+\.edf)\s*$", text)
    spans, offset, previous = [], 0, None
    for filename, body in zip(parts[1::2], parts[2::2], strict=True):
        start = re.search(r"(?mi)^File Start Time:\s*(\d+:\d\d:\d\d)", body)
        end = re.search(r"(?mi)^File End Time:\s*(\d+:\d\d:\d\d)", body)
        marks = re.findall(r"(?mi)^Seizure(?:\s+\d+)?\s+(Start|End) Time:\s*(\d+)", body)
        pairs = tuple((int(x), int(y)) for (_, x), (_, y) in zip(marks[::2], marks[1::2], strict=True))
        if start is None or end is None:
            # No clock times (chb24): files are treated as isolated, i.e. separated by a day, so a
            # preictal or post-ictal period never crosses a file boundary (conservative assumption).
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
    origin = spans[0].start if spans else 0  # timeline starts at 0 s at the first file
    return [FileSpan(s.filename, s.start - origin, s.seconds, s.seizures) for s in spans]


def label_case(spans, postictal_s=3600):
    """Window categories on the absolute timeline (ictal > postictal exclusion > preictal)."""
    seizures = sorted((s.start + a, s.start + b) for s in spans for a, b in s.seizures)
    onsets = np.array([a for a, _ in seizures], dtype=np.int64)
    offsets = np.array([b for _, b in seizures], dtype=np.int64)
    labels = CaseLabels(spans, seizures=seizures)
    for span in spans:
        t = span.start + np.arange(span.seconds, dtype=np.int64)  # window [t, t+1)
        category = np.zeros(span.seconds, dtype=np.int8)
        event = np.full(span.seconds, -1, dtype=np.int16)
        if len(seizures):
            nxt = np.searchsorted(onsets, t + 1, side="left")  # first onset >= t+1
            has_next = nxt < len(onsets)
            until = np.where(has_next, onsets[np.minimum(nxt, len(onsets) - 1)] - t, np.iinfo(np.int64).max)
            pre = has_next & (until <= PREICTAL_S)
            category[pre] = np.select([until[pre] <= 1200, until[pre] <= 2400], [3, 2], 1)
            event[pre] = nxt[pre]
            prev = np.searchsorted(offsets, t, side="right") - 1  # last offset <= t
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
    """(file index, second) pairs where mask_fn(category, event, absolute time) is true."""
    out = []
    for i, span in enumerate(labels.files):
        t = span.start + np.arange(span.seconds)
        idx = np.flatnonzero(mask_fn(labels.category[span.filename], labels.event[span.filename], t))
        out.extend((i, int(s)) for s in idx)
    return out


def episodes(seizures, gap_s):
    """Group sorted seizures into episodes: a seizure starting < gap_s after the previous seizure's
    offset joins its episode (author's reply: seizures within 1 h are treated as one episode).
    gap_s = 0 keeps every seizure on its own."""
    groups = []
    for k, (onset, _) in enumerate(seizures):
        if groups and gap_s > 0 and onset - seizures[groups[-1][-1]][1] < gap_s:
            groups[-1].append(k)
        else:
            groups.append([k])
    return groups


def split_case(labels, interictal_guard_s=3600, mode="chronological", episode_gap_s=0):
    """Train-side and test-side window pools (1 s grid), keyed by category.

    mode="random" is a LEAKAGE UPPER BOUND, not the paper's stated protocol: every seizure's
    windows (and all interictal) form one pool per category; training draws from it and the test
    keeps every window not covered by a training clip (see exclude_training), so temporally
    adjacent seconds of the same seizure/hour appear on both sides.

    episode_gap_s > 0 (v6): the training event is the whole episode containing the lead seizure
    (e.g. chb01_03 + chb01_04, 34 min apart); none of its seizures is tested.
    """
    if len(labels.seizures) < 2:
        raise ValueError("Paper protocol needs at least two seizures (one train, one test)")
    if mode == "random":
        pools = {c: _windows(labels, lambda cat, ev, t, c=c: cat == c) for c in range(5)}
        return pools, {c: list(v) for c, v in pools.items()}
    if mode != "chronological":
        raise ValueError(f"Unknown split mode: {mode}")
    lead = choose_lead(labels)
    labels.lead = lead
    group = next(g for g in episodes(labels.seizures, episode_gap_s) if lead in g)
    labels.lead_set = group
    members = np.array(group)
    pre_start = labels.seizures[group[0]][0] - PREICTAL_S
    train, test = {}, {}
    for c in range(1, 5):
        train[c] = _windows(labels, lambda cat, ev, t, c=c: (cat == c) & np.isin(ev, members))
        test[c] = _windows(labels, lambda cat, ev, t, c=c: (cat == c) & (ev >= 0) & ~np.isin(ev, members))
    interictal = sorted(_windows(labels, lambda cat, ev, t: cat == 0),
                        key=lambda w: labels.files[w[0]].start + w[1])
    if not interictal:
        raise ValueError("No interictal windows")
    absolute = lambda w: labels.files[w[0]].start + w[1]  # noqa: E731
    # Interictal recorded before the training event's preictal period, capped at the earliest half of
    # all interictal windows so that later interictal remains for testing; at least TARGET windows.
    before = [w for w in interictal if absolute(w) + 1 <= pre_start]
    cap = max(TARGET, len(interictal) // 2)
    train[0] = before[:cap] if len(before) >= TARGET else interictal[:TARGET]
    last = absolute(train[0][-1]) + 1
    test[0] = [w for w in interictal if absolute(w) >= last + interictal_guard_s]
    return train, test


def choose_lead(labels, min_preictal=MIN_PREICTAL):
    """Earliest seizure with >= min_preictal windows in each preictal sub-category and >= 1 ictal
    window (the paper trains on the first seizure; recordings that start shortly before it cannot
    provide its 60 min preictal). Falls back to the best-covered seizure (see below)."""
    counts = np.zeros((len(labels.seizures), 5), dtype=np.int64)
    for name in labels.category:
        cat, ev = labels.category[name], labels.event[name]
        ok = ev >= 0
        np.add.at(counts, (ev[ok], cat[ok]), 1)
    usable = [k for k in range(len(labels.seizures))
              if counts[k, 4] >= 1 and (counts[k, 1:4] >= min_preictal).all()]
    if usable:
        return usable[0]
    # Fallback: most non-empty preictal sub-categories, then most preictal windows, then earliest.
    scored = [((counts[k, 1:4] > 0).sum(), counts[k, 1:4].sum(), -k) for k in range(len(labels.seizures))
              if counts[k, 4] >= 1]
    return -max(scored)[2]


def sample_training(labels, pool, seed, target=TARGET):
    """Return (file index, start sample) per category: 1 s grid, then 50% overlap, then replacement."""
    rng = np.random.default_rng(seed)
    starts, info = {}, {}
    for c in range(5):
        grid = [(i, s * FS) for i, s in pool[c]]
        if not grid:  # e.g. chb03: no seizure has a preictal-I period outside post-ictal exclusions
            info[CATEGORIES[c]] = {"pool_1s": 0, "unique": 0, "with_replacement": 0, "unavailable": True}
            continue
        candidates = grid
        if len(grid) < target:
            # Half-second shifted windows that stay inside the same category on the same file.
            have = set(pool[c])
            half = [(i, s * FS + FS // 2) for i, s in pool[c] if (i, s + 1) in have]
            candidates = grid + half
        candidates = np.array(candidates, dtype=np.int64)
        if len(candidates) >= target:
            chosen = candidates[rng.choice(len(candidates), target, replace=False)]
            repeats = 0
        else:
            extra = candidates[rng.choice(len(candidates), target - len(candidates), replace=True)]
            chosen = np.concatenate((candidates, extra))
            repeats = target - len(candidates)
        starts[c] = chosen
        info[CATEGORIES[c]] = {"pool_1s": len(grid), "unique": int(min(len(candidates), target)),
                               "with_replacement": int(repeats)}
    return starts, info


def replacement_mask(starts, info):
    """True for the training clips that sample_training drew WITH replacement (the last rows of a
    short category); v6 turns these duplicates into new samples by adding Gaussian noise."""
    out = {}
    for c, rows in starts.items():
        mask = np.zeros(len(rows), dtype=bool)
        repeats = info[CATEGORIES[c]]["with_replacement"]
        if repeats:
            mask[-repeats:] = True
        out[c] = mask
    return out


def author_test_pools(labels, filenames):
    """Author-style test (reply of 2026-12-07): windows of the given EDFs on a 1 s grid, split into
    ictal and non-seizure pools. Non-seizure = every other complete window of those files, whatever
    our labelling calls it (preictal, interictal or post-ictal exclusion), because the author draws
    the 400 s 'non-seizure period' from the same recordings. Returns {category: [(file, start sample)]}
    for the non-seizure categories found plus 4 for ictal."""
    index = {s.filename: i for i, s in enumerate(labels.files)}
    missing = [f for f in filenames if f not in index]
    if missing:
        raise ValueError(f"Author test files not in this case: {missing}")
    pools = {}
    for name in filenames:
        i = index[name]
        category = labels.category[name]
        for c in np.unique(category):
            pools.setdefault(int(c), []).extend((i, int(s) * FS) for s in np.flatnonzero(category == c))
    if not pools.get(4):
        raise ValueError("Author test files contain no ictal window")
    return pools


def exclude_training(test, starts):
    """Drop test seconds touched by any training clip (a half-shifted clip covers two seconds)."""
    covered = set()
    for rows in starts.values():
        for i, start in rows:
            first = int(start) // FS
            covered.add((int(i), first))
            if int(start) % FS:
                covered.add((int(i), first + 1))
    return {c: [w for w in rows if w not in covered] for c, rows in test.items()}


def overlap_split(labels, seed, target=TARGET):
    """LEAKAGE UPPER BOUND: one pool per category of windows on a 0.5 s grid (all seizures).

    Training draws `target` starts per category; the test keeps every other start, so test windows
    may share 50% of their samples with training windows. Returns (train starts, test starts, info),
    both as {category: [(file index, start sample)]}.
    """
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
        else:  # every window once, the rest drawn with replacement; nothing left for the test
            picks = np.concatenate((np.arange(len(pool)), rng.choice(len(pool), target - len(pool))))
        chosen = set(picks.tolist())
        train[c] = np.array([pool[k] for k in picks], dtype=np.int64)
        test[c] = [pool[k] for k in range(len(pool)) if k not in chosen]
        info[CATEGORIES[c]] = {"pool_half_s": len(pool), "unique": len(chosen), "test": len(test[c])}
    return train, test, info
