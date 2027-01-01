"""Frozen CHB audit with optional exact retraining on development data only."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from background_continuous import CAL, NEW, REPLAY
from baseline_study import split
from competitive_detector import CHECKPOINT, fit_components, predictions
from competitive_train import full
from external_data import labels
from external_features import training_excerpt
from competitive_report import DEST, alarm, offsets, summarize
from competitive_verify import THRESHOLD
from competitive_verify import replay as previous
from fetch_validation import PATIENTS, files
from fusion_pilot import excerpt
from rapid_detector import replay as rapid
from src.benchmark.fa_calibration import (
    MAX_ALARM_S,
    MERGE_S,
    Case,
    merge,
    overlaps,
    runs,
    split_long,
    subject,
)
from src.spectral.adaptive_background import references
from src.spectral.features import extract

OUT = DEST / "validation"
EXPECTED = "10779ec91478f871e3e86ce42b3aa598077942f324d1de6e502823fe906cc132"


def check_roles(roles):
    seen = {}
    for role, cases in roles.items():
        for case in cases:
            person = subject(case)
            if person in seen:
                raise ValueError(f"{case} overlaps {seen[person]} and {role}")
            seen[person] = role


def protocol(training_ids, holdout):
    roles = {"fit": training_ids,
             "calibration": [f"chb{i:02}" for i in CAL],
             "development": [f"chb{i:02}" for i in REPLAY + NEW],
             "validation": [f"chb{i:02}" for i in PATIENTS]}
    check_roles(roles)
    if {i for i, _, _ in holdout} != set(PATIENTS) or len({p.stem for _, p, _ in holdout}) != len(holdout):
        raise ValueError("Missing or repeated validation recordings")
    for i, path, _ in holdout:
        if path.stem[:5] != f"chb{i:02}":
            raise ValueError(f"Wrong patient for {path}")
    return roles


def rebuild(paths):
    # Only training data may use event-centered clips. Bypass every feature cache.
    records = [full(path) for path in paths[:6]]
    ann = labels()
    for path in paths[6:]:
        _, x, y = training_excerpt(path, ann)
        p, b = (torch.tensor(a, dtype=torch.float32) for a in extract(x, power_only=True))
        records.append((p, references(p, b, False), torch.tensor(y, dtype=torch.float32)))
    return fit_components(records)


def score(path, weights):
    x, y = excerpt(path, continuous=True)
    power, background = extract(x, power_only=True)
    data, features = predictions(power, background, weights)
    return {
        "cat": 4 * y,
        "block_idx": np.zeros(len(y)),
        "rapid": rapid(data, features),
        "previous": alarm(previous(data)["ensemble"], "original") <= THRESHOLD,
    }


def measure(case, active):
    if active.dtype != bool or case.bounds != [(0, len(active))]:
        raise ValueError("Expected one Boolean per second")
    r = case.evaluate(~active, 0)
    a, b = split_long(*merge(*runs(active), MERGE_S), MAX_ALARM_S)
    strict = int((~overlaps(a, b, case.sz_start, case.sz_end)).sum())
    return {
        "hours": case.hours,
        "fa": r["false_alarms"],
        "strict_fa": strict,
        "alarm_s": r["alarm_s"],
        "offsets": offsets(case, ~active, 0),
    }


def summary(rows):
    stats = summarize(rows)
    free = [r for r in rows if not r["offsets"]]
    hours = sum(r["hours"] for r in free)
    return {
        **stats,
        "under10": sum(v is not None and v < 10 for r in rows for v in r["offsets"]),
        "strict_fa_h": sum(r["strict_fa"] for r in rows) / stats["hours"],
        "free_hours": hours,
        "free_fa_h": sum(r["fa"] for r in free) / hours if hours else None,
    }


def save(out, filename, rows):
    with (out / filename).open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(refresh=False, clean=None):
    if hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("The original detector checkpoint is required")
    weights = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
    # The pinned checkpoint can also be replayed without a local training corpus.
    training_ids = [f"chb{i:02}" for i in range(1, 7)]
    if clean is not None:
        paths, _ = split()
        training_ids = [p.stem[:5] if p.stem.startswith("chb") else p.stem for p in paths]
    holdout = list(files())
    roles = protocol(training_ids, holdout)
    out = clean if clean is not None else OUT
    out.mkdir(exist_ok=clean is None, parents=True)
    if clean is not None:
        print("Rebuilding from raw training data", roles, flush=True)
        rebuilt = rebuild(paths)
        torch.testing.assert_close(rebuilt, weights, rtol=0, atol=0)
        weights = rebuilt
        torch.save(weights, out / "detector.pt")
        manifest = dict(roles=roles, training=[str(p) for p in paths],
                        validation=[str(p) for _, p, _ in holdout],
                        reference_sha256=EXPECTED, exact_state_match=True,
                        networks=list(weights), tensors=sum(map(len, weights.values())))
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
        print("Exact match", manifest["tensors"], "tensors", flush=True)
        refresh = True
    rows = []
    for i, path, count in holdout:
        cache = out / (path.stem + ".npz")
        if refresh or not cache.exists():
            if (
                path.with_suffix(".edf.kaggle-partial").exists()
                or not path.stat().st_size
            ):
                raise ValueError(f"Incomplete download: {path}")
            np.savez(cache, **score(path, weights))
        case = Case(cache)
        if len(case.sz_start) != count:
            raise ValueError(f"Annotation mismatch for {path}")
        with np.load(cache) as data:
            for name in ("rapid", "previous"):
                row = {
                    "model": name,
                    "patient": i,
                    "file": path.stem,
                    **measure(case, data[name]),
                }
                rows.append(row)
                print(*row.values(), flush=True)
    save(out, "events.csv", rows)
    table = []
    for name in ("rapid", "previous"):
        for patient in (*PATIENTS, "all"):
            group = [
                r
                for r in rows
                if r["model"] == name and patient in ("all", r["patient"])
            ]
            table.append({"model": name, "patient": patient, **summary(group)})
            print(*table[-1].values())
    save(out, "summary.csv", table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--clean", type=Path, help="Rebuild and verify weights, then score into a new directory")
    args = parser.parse_args()
    run(args.refresh, args.clean)
