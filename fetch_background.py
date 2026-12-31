"""Fetch one seizure and one seizure-free file per new patient outside pilot caches."""

import re
from pathlib import Path

NEW = (19, 20, 22, 23)
ROOT = Path("data/background")


def recordings(summary):
    selected = {}
    for block in summary.split("File Name: ")[1:]:
        filename = block.split()[0]
        if not re.fullmatch(r"chb\d+[a-z]?_\d+\.edf", filename):
            continue
        count = re.search(r"Number of Seizures in File:\s*(\d+)", block)
        if count:
            selected.setdefault("event" if int(count[1]) else "free", filename)
    if len(selected) != 2:
        raise ValueError("Missing annotated event or seizure-free recording")
    return selected


def fetch():
    import fetch_pilot

    api = fetch_pilot.KaggleApi()
    api.authenticate()
    for i in NEW:
        name = f"chb{i:02}"
        folder = f"chb_mit_part2/{name}/"
        summary = fetch_pilot.get(
            api, folder + name + "-summary.txt", root=ROOT
        ).read_text()
        for filename in recordings(summary).values():
            print(fetch_pilot.get(api, folder + filename, root=ROOT), flush=True)


if __name__ == "__main__":
    fetch()
