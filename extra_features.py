"""Prepare additional recordings separately from the eight development patients."""

from pathlib import Path
import numpy as np
from fetch_extra import PATIENTS
from short_features import short
from fusion_pilot import excerpt, prepare


def extra_paths():
    for i in PATIENTS:
        (path,) = Path("data/pilot").glob(f"*/chb{i:02}/*.edf")
        yield path


if __name__ == "__main__":
    for path in extra_paths():
        x, y = excerpt(path)
        assert np.array_equal(y, prepare(path)[-1].numpy())
        np.savez(
            path.with_suffix(".short.npz"),
            four=short(x, 4, (1,)),
            eight=short(x, 8, (1, 2)),
        )
        print(path, flush=True)
