import sys
from pathlib import Path

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
ARCH = sys.argv[3]
SEED = sys.argv[5] if len(sys.argv) > 5 else "7"
LR = sys.argv[6] if len(sys.argv) > 6 else "1e-4"
TASKS = [int(t) for t in sys.argv[7].split(",")] if len(sys.argv) > 7 else [2, 3, 5]
TAG = ("" if SEED == "7" else f"_s{SEED}") + ("" if LR == "1e-4" else f"_lr{LR}")
sys.path.insert(0, str(REPO))

from src import author_run

original = author_run.train


def train(clips, targets, args, device, num_classes, on_epoch=None, model=None):
    args.arch = ARCH
    return original(clips, targets, args, device, num_classes, on_epoch, model)


author_run.train = train

for split in sys.argv[4].split(","):
    for task in TASKS:
        target = OUT / f"{ARCH}_{split}_{task}class{TAG}.json"
        if target.is_file():
            continue
        author_run.main(["--case-dir", str(REPO / "data" / "chb01"), "--task", str(task), "--split", split,
                         "--epochs", "200", "--lr", LR, "--seed", SEED, "--log-every", "50",
                         "--output", str(target)])



