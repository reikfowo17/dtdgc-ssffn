import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
LR = float(sys.argv[5]) if len(sys.argv) > 5 else 1e-4
NAME = "memorize.json" if LR == 1e-4 else f"memorize_lr{sys.argv[5]}.json"
sys.path.insert(0, str(REPO))

from src.author_protocol import add_noise, draw_training
from src.author_run import clips_for, plan_case
from src.paper_run import Normalizer, train
from src.runtime import resolve_device

case_dir = REPO / "data" / "chb01"
text = (case_dir / "chb01-summary.txt").read_text(encoding="utf-8")
*_, pools, _ = plan_case(text, "chb01", None, 7, case_dir)
rows, _ = draw_training(pools, 7)
clips = clips_for(case_dir, [(f, s) for f, s, _, _ in rows])
clips = add_noise(clips, np.array([n for *_, n in rows]), np.random.default_rng(8), 0.1)
cats = np.array([c for _, _, c, _ in rows])
norm = Normalizer("train")
norm.fit(clips)
clips = norm(clips).astype(np.float32)
device = resolve_device("auto")
results = {}
for arch in sys.argv[3].split(","):
    for labels in ("true", "shuffled"):
        y = cats.copy() if labels == "true" else np.random.default_rng(11).permutation(cats)
        args = SimpleNamespace(arch=arch, seed=7, epochs=int(sys.argv[4]), lr=LR, batch_size=32, grad_clip=0.0,
                               width=64, features=56, cwt="scales150", temporal="moderntcn", log_every=1000)
        model, history, seconds = train(clips, y, args, device, 5)
        model.eval()
        with torch.inference_mode():
            pred = np.concatenate([model(torch.from_numpy(clips[i:i + 128]).to(device)).argmax(-1).cpu().numpy()
                                   for i in range(0, len(clips), 128)])
        results[f"{arch}_{labels}"] = {"train_accuracy": float((pred == y).mean()), "final_loss": history[-1],
                                       "seconds": seconds, "windows": int(len(y))}
        print(arch, labels, results[f"{arch}_{labels}"], flush=True)
        (OUT / NAME).write_text(json.dumps(results, indent=1, default=float), encoding="utf-8")
