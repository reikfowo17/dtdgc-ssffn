"""Match full DTDGC, its gated extension and spectral controls at a small CPU budget."""

import csv

import numpy as np
import torch

from baseline_report import metrics
from own_study import (
    ROOT,
    SEEDS,
    Joint,
    batches,
    benchmark_dtdgc,
    branch_loss,
    load_raw,
    model_for,
    normalize,
    prepare,
    split,
)

OUT = ROOT / "full"


def sample(ps, seeds, steps=40):
    data = list(map(prepare, ps))
    labels = [r[-1] for r in data]
    draws = {seed: batches(labels, "random", steps, 4, seed) for seed in seeds}
    selected = torch.cat([ix.flatten() for ix, _ in draws.values()]).unique()
    train = []
    offset = 0
    for p, (power, back, rep, y) in zip(ps, data, strict=True):
        ix = selected[(selected >= offset) & (selected < offset + len(y))] - offset
        x = load_raw(p)
        train.append(
            (
                power[ix],
                back[ix],
                rep[ix],
                normalize(x[ix], "window"),
                normalize(x, "running")[ix],
                y[ix],
            )
        )
        offset += len(y)
    return tuple(map(torch.cat, zip(*train, strict=True))), {
        seed: (torch.searchsorted(selected, ix), pos)
        for seed, (ix, pos) in draws.items()
    }


def validation(p):
    power, back, rep, y = prepare(p)
    x = load_raw(p)
    return (
        power[::8],
        back[::8],
        rep[::8],
        normalize(x[::8], "window"),
        normalize(x, "running")[::8],
        y[::8],
    )


def fit(mode, seed, data, draws, test):
    torch.manual_seed(seed)
    if mode in ("joint", "ungated"):
        model = Joint(full=True)
        if mode == "ungated":
            # Keep the multiplier exactly one without changing initialization or dropout draws.
            model.gate.requires_grad_(False)
    elif mode in ("tri", "dual"):
        model = model_for(mode)
    else:
        model = benchmark_dtdgc()
    opt = torch.optim.AdamW(model.parameters(), lr=0.002)

    def forward(v):
        p, b, r, window, running, _ = v
        if mode in ("joint", "ungated"):
            return model(p, b, r, running)
        if mode in ("tri", "dual"):
            return model.each(p, b, r)
        logits = model(window if mode == "window" else running)
        return logits[:, 1:] - logits[:, :1]

    ix, pos = draws
    losses = []
    for i in ix:
        opt.zero_grad()
        values = [v[i] for v in data]
        z = forward(values)
        loss = branch_loss(z, values[-1], pos)
        loss.backward()
        opt.step()
        losses.append(loss.item())
    model.eval()
    out = {"loss": losses, "params": sum(p.numel() for p in model.parameters())}
    with torch.inference_mode():
        for patient, record in test.items():
            out[patient] = torch.cat(
                [
                    forward(batch)
                    for batch in zip(*(v.split(4) for v in record), strict=True)
                ]
            ).numpy()
            out["y_" + patient] = record[-1].numpy()
            assert np.isfinite(out[patient]).all()
    np.savez(OUT / f"{mode}_{seed}.npz", **out)
    print(mode, seed, out["params"], flush=True)


def report():
    with (OUT / "patients.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "seed", "patient", "auc", "ap", "bce"])
        for path in sorted(OUT.glob("*.npz")):
            mode, seed = path.stem.split("_")
            with np.load(path) as data:
                for key in data:
                    if not key.startswith("y_"):
                        continue
                    patient = key[2:]
                    z = data[patient]
                    predictions = {mode: z.mean(1)}
                    if mode in ("joint", "ungated"):
                        predictions[mode + "-spectral"] = z[:, :2].mean(1)
                        predictions[mode + "-raw"] = z[:, 2]
                    if mode == "running":
                        with np.load(OUT / f"dual_{seed}.npz") as dual:
                            assert np.array_equal(dual[key], data[key])
                            predictions["late"] = (z[:, 0] + dual[patient].sum(1)) / 3
                    for k, v in predictions.items():
                        w.writerow([k, seed, patient, *metrics(v, data[key])])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    train, test = split()
    data, draws = sample(train, SEEDS)
    evaluation = {p.stem: validation(p) for p in test}
    for seed in SEEDS:
        for mode in ("tri", "dual", "running", "joint", "window", "ungated"):
            if not (OUT / f"{mode}_{seed}.npz").exists():
                fit(mode, seed, data, draws[seed], evaluation)
                report()


if __name__ == "__main__":
    main()
