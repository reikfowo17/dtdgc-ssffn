"""Fixed CHB holdout for the rapid detector. Avoid training and calibration folders."""

import re
from pathlib import Path

ROOT = Path("data/validation")
PATIENTS = (9, 12, 24)


def select(summary, free=2):
    counts = {False: 0, True: 0}
    for block in summary.split("File Name: ")[1:]:
        name = block.split()[0]
        count = int(re.search(r"Number of Seizures in File:\s*(\d+)", block)[1])
        if counts[bool(count)] < (2 if count else free):
            counts[bool(count)] += 1
            yield name, count
    if counts != {False: free, True: 2}:
        raise ValueError("Missing expected holdout files")


def files(api=None):
    for i in PATIENTS:
        name = f"chb{i:02}"
        folder = f"chb_mit_part{1 if i < 13 else 2}/{name}/"

        def path(filename, folder=folder):
            if api is None:
                return ROOT / (folder + filename)
            from fetch_pilot import get

            return get(api, folder + filename, root=ROOT)

        # CHB24 lists only seizure recordings.
        for filename, count in select(
            path(name + "-summary.txt").read_text(), 0 if i == 24 else 2
        ):
            if not re.fullmatch(name + r"[a-z]?_\d+\.edf", filename):
                raise ValueError(filename)
            yield i, path(filename), count


if __name__ == "__main__":
    from fetch_pilot import KaggleApi

    api = KaggleApi()
    api.authenticate()
    for row in files(api):
        print(*row, flush=True)
