"""Fetch separate test excerpts. Do not use for model selection."""

import re
from fetch_pilot import KaggleApi, get

PATIENTS = (10, 11, 13, 14)


def fetch(api, i):
    p = f"chb{i:02}"
    for part in (1, 2, 3):
        folder = f"chb_mit_part{part}/{p}/"
        try:
            summary = get(api, folder + p + "-summary.txt").read_text()
        except Exception as exc:
            print(p, part, type(exc).__name__, flush=True)
            continue
        block = next(
            b
            for b in summary.split("File Name: ")[1:]
            if re.search(r"Seizure (?:\d+ )?Start", b)
        )
        return get(api, folder + block.split()[0])
    raise FileNotFoundError(p)


if __name__ == "__main__":
    api = KaggleApi()
    api.authenticate()
    for i in PATIENTS:
        try:
            print(fetch(api, i), flush=True)
        except Exception as exc:
            print(i, type(exc).__name__, flush=True)
