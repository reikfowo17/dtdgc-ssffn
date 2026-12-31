"""Frozen, patient-disjoint CHB audit. No fitting, calibration or model search."""

import argparse
import csv
import hashlib

import numpy as np
import torch

from competitive_detector import CHECKPOINT, predictions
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
)
from src.spectral.features import extract

OUT = DEST / "validation"
EXPECTED = "10779ec91478f871e3e86ce42b3aa598077942f324d1de6e502823fe906cc132"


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


def save(filename, rows):
    with (OUT / filename).open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(refresh=False):
    if hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("The original detector checkpoint is required")
    weights = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for i, path, count in files():
        cache = OUT / (path.stem + ".npz")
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
    save("events.csv", rows)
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
    save("summary.csv", table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    run(parser.parse_args().refresh)
