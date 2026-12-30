"""Train mean-logit temporal pooling end to end, targeting the last second."""

import numpy as np
import torch
from torch.nn import functional as F

from baseline_study import MODELS, OUT, batches, load_raw, normalize, prepare, split


def history(end, start, width):
    return torch.maximum(end[:, None] - torch.arange(width - 1, -1, -1), start[:, None])


def main():
    dest = OUT / "stride1_b4"
    dest.mkdir(parents=True, exist_ok=True)
    train, test = split()
    x = list(map(load_raw, train + test))
    labels = [prepare(p)[-1] for p in train]
    y = torch.cat(labels)
    lengths = torch.tensor(list(map(len, labels)))
    starts = torch.repeat_interleave(lengths.cumsum(0) - lengths, lengths)
    idx, pos = batches(labels, "random", 24, 4, 7)
    for model in ("eegnet", "tcn", "dtdgc"):
        for width in (1, 4, 8, 16):
            path = dest / f"{model}_ctx{width}_7_0.002_24.npz"
            if path.exists():
                continue
            torch.manual_seed(7)
            net = MODELS[model]()
            opt = torch.optim.AdamW(net.parameters(), lr=0.002)

            def logits(v, net=net):
                z = net(normalize(v, "window"))
                return z[:, 1] - z[:, 0]

            losses = []
            for ends in idx:
                opt.zero_grad()
                frames = history(ends, starts[ends], width)
                windows = []
                for row in frames:
                    origin = starts[row[-1]]
                    patient = int((lengths.cumsum(0) <= origin).sum())
                    windows.append(x[patient][row - origin])
                score = logits(torch.cat(windows)).view(4, width).mean(1)
                loss = F.binary_cross_entropy_with_logits(
                    score, y[ends], pos_weight=pos
                )
                loss.backward()
                opt.step()
                losses.append(loss.item())
            net.eval()
            scores = {}
            import time

            start = time.perf_counter()
            with torch.inference_mode():
                for p, v in zip(test, x[len(train) :], strict=True):
                    z = torch.cat([logits(part) for part in v.split(32)])
                    times = torch.arange(len(z))
                    scores[p.stem] = (
                        z[history(times, torch.zeros_like(times), width)]
                        .mean(1)
                        .numpy()
                    )
                    scores["y_" + p.stem] = prepare(p)[-1].numpy()
            np.savez(
                path,
                loss=losses,
                params=sum(p.numel() for p in net.parameters()),
                infer_s=time.perf_counter() - start,
                **scores,
            )
            print(path, flush=True)


if __name__ == "__main__":
    main()
