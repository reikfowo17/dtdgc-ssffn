"""Second seizure files from the four Phase 2 patients. Never used for calibration."""

import argparse

import numpy as np

from background_continuous import OUT, SEEDS, inputs, models, predict
from fetch_background import ROOT

FOLLOWUP = {19: "chb19_29", 20: "chb20_13", 22: "chb22_25", 23: "chb23_08"}


def fetch():
    from fetch_pilot import KaggleApi, get

    api = KaggleApi()
    api.authenticate()
    for i, name in FOLLOWUP.items():
        print(get(api, f"chb_mit_part2/chb{i}/{name}.edf", root=ROOT), flush=True)


def score():
    nets = models()
    nets = {f"B4_{s}": nets[f"B4_{s}"] for s in SEEDS}
    for i, name in FOLLOWUP.items():
        path = ROOT / f"chb_mit_part2/chb{i}/{name}.edf"
        dest = OUT / (name + ".npz")
        if not dest.exists():
            data = predict(nets, *inputs(i, "event", path))
            print(name, len(data["y"]), data["y"].sum(), flush=True)
            np.savez(dest, **data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true")
    if parser.parse_args().fetch:
        fetch()
    else:
        score()
