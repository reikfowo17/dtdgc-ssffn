import re
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from urllib.request import urlretrieve

import numpy as np
from scipy.signal import butter, sosfiltfilt

from .topology import CHANNELS

FS = 256


@dataclass(frozen=True)
class Record:
    filename: str
    seizures: tuple[tuple[int, int], ...]


def parse_summary(text):
    """Read PhysioNet summaries with numbered or unnumbered seizure labels."""
    parts = re.split(r"(?mi)^File Name:\s*(chb[\w+]+\.edf)\s*$", text)
    result = []
    for filename, body in zip(parts[1::2], parts[2::2], strict=True):
        count = re.search(r"(?mi)^Number of Seizures in File:\s*(\d+)", body)
        if count is None:
            raise ValueError(f"{filename}: missing seizure count")
        marks = re.findall(r"(?mi)^Seizure(?:\s+\d+)?\s+(Start|End) Time:\s*(\d+)", body)
        n = int(count.group(1))
        if [kind.lower() for kind, _ in marks] != ["start", "end"] * n:
            raise ValueError(f"{filename}: expected {n} start/end pairs")
        pairs = tuple((int(a), int(b)) for (_, a), (_, b) in zip(marks[::2], marks[1::2], strict=True))
        if any(start >= end for start, end in pairs):
            raise ValueError(f"{filename}: invalid seizure interval")
        result.append(Record(filename, pairs))
    if not result or len({r.filename for r in result}) != len(result):
        raise ValueError("Missing or duplicate EDF entries in summary")
    return result


def split_p1(records, pilot=False):
    positives = [i for i, record in enumerate(records) if record.seizures]
    if len(positives) < 2:
        raise ValueError("P1 requires at least two seizure-containing EDF files")
    first, second = positives[:2]
    return records[first], [records[second]] if pilot else records[first + 1:]


@contextmanager
def edf_source(path, fetch_missing=False):
    path = Path(path)
    if path.is_file():
        yield path
        return
    if not fetch_missing:
        raise FileNotFoundError(f"Missing EDF: {path}")
    case = path.parent.name
    if not re.fullmatch(r"chb\d{2}", case) or not re.fullmatch(rf"{case}[a-c]?_\w+\+?\.edf", path.name):
        raise ValueError(f"Not a CHB-MIT path: {path}")
    base = "https://physionet-open.s3.amazonaws.com/chbmit/1.0.0"
    with TemporaryDirectory(prefix="dtdgc-edf-") as temp:
        staged = Path(temp) / path.name
        urlretrieve(f"{base}/{case}/{quote(path.name)}", staged)
        yield staged


def read_edf(path, fetch_missing=False):
    with edf_source(path, fetch_missing) as source:
        return read_local_edf(source)


def read_local_edf(path):
    import mne

    raw = mne.io.read_raw_edf(path, preload=False, verbose="ERROR")
    if raw.info["sfreq"] != FS:
        raise ValueError(f"{path}: expected {FS} Hz, got {raw.info['sfreq']}")
    names = {name.upper().strip(): i for i, name in enumerate(raw.ch_names)}
    # MNE suffixes duplicate labels (e.g. T8-P8-0 and -1); take the first montage occurrence.
    for i, name in enumerate(raw.ch_names):
        match = re.fullmatch(r"(.+)-(\d+)", name.upper().strip())
        if match and match[1] in CHANNELS:
            names.setdefault(match[1], i)
    missing = [channel for channel in CHANNELS if channel not in names]
    if not missing:
        x = raw.get_data(picks=[names[ch] for ch in CHANNELS])
    else:
        # Referential montage (e.g. chb12_27 "FP1-CS2", chb12_28 "FP1"/"01"): A-B = (A-ref) - (B-ref).
        electrodes = referential_electrodes(raw.ch_names)
        pairs = [channel.split("-") for channel in CHANNELS]
        absent = sorted({e for pair in pairs for e in pair if e not in electrodes})
        if absent:
            raise ValueError(f"{path}: missing required derivations {missing} (no referential {absent})")
        ref = raw.get_data(picks=sorted(set(electrodes.values())))
        row = {idx: k for k, idx in enumerate(sorted(set(electrodes.values())))}
        x = np.stack([ref[row[electrodes[a]]] - ref[row[electrodes[b]]] for a, b in pairs])
    # Filter one channel at a time into float32 to keep peak memory near one channel of float64 copies.
    sos = butter(4, [0.5, 50], btype="bandpass", fs=FS, output="sos")
    out = np.empty(x.shape, dtype=np.float32)
    for i in range(len(x)):
        out[i] = sosfiltfilt(sos, x[i])
    return out


REFERENCE_SUFFIXES = {"CS2", "REF", "LE", "AVG"}
ELECTRODE_ALIASES = {"01": "O1", "02": "O2"}  # chb12 labels O1 as "01"


def referential_electrodes(ch_names):
    """Map electrode name -> channel index for referential recordings (first occurrence wins)."""
    out = {}
    for i, name in enumerate(ch_names):
        label = name.upper().strip()
        if "-" in label:
            head, tail = label.split("-", 1)
            if tail not in REFERENCE_SUFFIXES:
                continue
            label = head
        out.setdefault(ELECTRODE_ALIASES.get(label, label), i)
    return out


def make_windows(signal, seizures):
    if signal.ndim != 2 or signal.shape[0] != len(CHANNELS):
        raise ValueError("Expected ordered EEG with shape (18, samples)")
    n = signal.shape[1] // FS
    x = signal[:, :n * FS].reshape(len(CHANNELS), n, FS).transpose(1, 0, 2)
    y = np.zeros(n, dtype=np.int64)
    for start, end in seizures:
        if not (0 <= start < end <= signal.shape[1] / FS):
            raise ValueError(f"Seizure {start}–{end}s outside EDF duration")
        y[start:end] = 1  # [start, end), integer-second CHB-MIT annotations
    return x, y


def prepare_training(signal, record, seed):
    """First seizure only; exclude all ictal windows from the negative pool."""
    x, y = make_windows(signal, record.seizures)
    start, end = record.seizures[0]
    if end > len(x):
        raise ValueError("First seizure ends in a partial one-second window")
    ictal = x[start:end]
    background = np.flatnonzero(y == 0)
    n = min(len(ictal), len(background))
    if not n:
        raise ValueError("Training EDF needs both complete ictal and background windows")
    rng = np.random.default_rng(seed)
    selected = background[rng.choice(len(background), n, replace=False)]
    samples = np.concatenate([ictal[:n], x[selected]])
    return standardize_training(samples, np.repeat([1, 0], n))


def standardize_training(samples, labels):
    mean = samples.mean(axis=(0, 2))[:, None]
    std = samples.std(axis=(0, 2))[:, None].clip(min=1e-12)
    return normalize(samples, mean, std), labels, mean, std


def paper_training_starts(record, n_samples, seed):
    """Return 400 starts per binary class, using only the training EDF."""
    target = 400
    if not record.seizures or any(not 0 <= a * FS < b * FS <= n_samples for a, b in record.seizures):
        raise ValueError(f"{record.filename}: invalid or missing training seizure intervals")
    start, end = (t * FS for t in record.seizures[0])
    ictal = np.arange(start, end - FS + 1, FS)
    if len(ictal) < target:
        ictal = np.arange(start, end - FS + 1, FS // 2)
    background = np.arange(0, n_samples - FS + 1, FS)
    for a, b in record.seizures:
        background = background[(background + FS <= a * FS) | (background >= b * FS)]
    if len(background) < target:
        raise ValueError(f"{record.filename}: fewer than 400 distinct background windows")
    rng = np.random.default_rng(seed)
    if len(ictal) < target:
        ictal = np.concatenate((ictal, rng.choice(ictal, target - len(ictal), replace=True)))
    else:
        ictal = rng.choice(ictal, target, replace=False)
    starts = np.concatenate((ictal, rng.choice(background, target, replace=False)))
    return starts, np.repeat([1, 0], target)


def normalize(x, mean, std):
    return ((x - mean) / std).astype(np.float32)


def load_summary(case_dir):
    case_dir = Path(case_dir)
    return parse_summary((case_dir / f"{case_dir.name}-summary.txt").read_text(encoding="utf-8"))
