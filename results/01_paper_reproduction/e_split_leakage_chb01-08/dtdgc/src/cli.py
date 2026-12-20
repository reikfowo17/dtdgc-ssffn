import argparse
import json
import os
import platform
import random
import sys
import time
from pathlib import Path
from statistics import median

# Must be set before the first cuBLAS call for deterministic GPU matmuls.
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from .data import (FS, load_summary, make_windows, normalize, paper_training_starts,
                   prepare_training, read_edf, split_p1, standardize_training)
from .metrics import alarm_intervals, binary_window_metrics, score_record
from .model import DTDGCSSFFN


def resolve_device(name):
    if name == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if name.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable: enable a GPU accelerator (e.g. Kaggle T4)")
    return name


def seed_everything(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)  # also seeds every CUDA device
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.use_deterministic_algorithms(True, warn_only=True)


def environment(device):
    info = {"python": platform.python_version(), "torch": torch.__version__,
            "numpy": np.__version__, "device": device, "cuda": torch.version.cuda}
    if device.startswith("cuda"):
        info["gpu"] = torch.cuda.get_device_name(torch.device(device))
        info["cudnn"] = torch.backends.cudnn.version()
    return info


def log(message):
    print(message, file=sys.stderr, flush=True)


def load_selected_records(case_dir, pilot, fetch_missing=False):
    train, tests = split_p1(load_summary(case_dir), pilot=pilot)
    for record in [train, *tests]:
        if not fetch_missing and not (case_dir / record.filename).is_file():
            raise FileNotFoundError(f"Missing EDF: {case_dir / record.filename}")
    return train, tests


def audit_p1(case_dir, train, tests, fetch_missing=False):
    rows = []
    for record in [train, *tests]:
        x, y = make_windows(read_edf(case_dir / record.filename, fetch_missing), record.seizures)
        rows.append({"split": "train" if record == train else "test", "file": record.filename,
                     "shape": list(x.shape), "seizures": record.seizures, "ictal_windows": int(y.sum())})
    return rows


def fit_p1(case_dir, record, seed, epochs, batch_size, device, paper_p1=False, fetch_missing=False,
           log_every=0):
    seed_everything(seed)
    signal = read_edf(case_dir / record.filename, fetch_missing)
    sampling = None
    if paper_p1:
        starts, labels = paper_training_starts(record, signal.shape[-1], seed)
        sampling = {"unique_ictal_windows": len(np.unique(starts[labels == 1])),
                    "unique_background_windows": len(np.unique(starts[labels == 0])),
                    "repeated_ictal_draws": int(labels.sum()) - len(np.unique(starts[labels == 1]))}
        clips = np.stack([signal[:, s:s + FS] for s in starts])
        samples, labels, mean, std = standardize_training(clips, labels)
    else:
        samples, labels, mean, std = prepare_training(signal, record, seed)
    del signal
    dataset = TensorDataset(torch.from_numpy(samples), torch.from_numpy(labels))
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True, generator=torch.Generator().manual_seed(seed))
    model = DTDGCSSFFN().to(device)
    optim = torch.optim.Adam(model.parameters(), lr=0.01)
    history = []
    started = time.perf_counter()
    for epoch in range(epochs):
        model.train()
        total = torch.zeros((), dtype=torch.float64, device=device)
        for x, y in loader:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            optim.zero_grad(set_to_none=True)
            loss = torch.nn.functional.cross_entropy(model(x), y)
            loss.backward()
            optim.step()
            total += loss.detach() * len(y)  # no per-step host sync on GPU
        history.append(total.item() / len(dataset))
        if log_every and ((epoch + 1) % log_every == 0 or epoch + 1 == epochs):
            log(f"epoch {epoch + 1}/{epochs} loss={history[-1]:.4f} "
                f"elapsed={time.perf_counter() - started:.0f}s")
    return model, mean, std, history, int(labels.sum()), sampling


@torch.inference_mode()
def evaluate_p1(case_dir, records, model, mean, std, threshold, batch_size, device, window_metrics=False,
                fetch_missing=False):
    model.eval()
    rows = []
    all_delays = []
    all_probabilities, all_labels = [], []
    for record in records:
        signal = read_edf(case_dir / record.filename, fetch_missing)
        x, y = make_windows(signal, record.seizures)
        if not len(x):
            raise ValueError(f"{record.filename}: no complete windows")
        predictions = []
        for i in range(0, len(x), batch_size):
            batch = torch.from_numpy(normalize(x[i:i + batch_size], mean, std)).to(device)
            predictions.append(model(batch).softmax(-1)[:, 1].cpu().numpy())
        probabilities = np.concatenate(predictions)
        log(f"evaluated {record.filename}: {len(y)} windows, {int(y.sum())} ictal")
        if window_metrics:
            all_probabilities.append(probabilities)
            all_labels.append(y)
        alarms = alarm_intervals(probabilities, threshold)
        score = score_record(alarms, record.seizures)
        positive = probabilities >= threshold
        all_delays.extend(score.delays)
        rows.append({"file": record.filename, "windows": len(y), "ictal_windows": int(y.sum()),
                     "tp_windows": int(np.count_nonzero(positive & (y == 1))),
                     "fp_windows": int(np.count_nonzero(positive & (y == 0))),
                     "seizures": score.reference, "detected": score.detected,
                     "false_alarms": score.false_alarms, "alarms": len(alarms)})
    values = {key: sum(row[key] for row in rows) for key in (
        "windows", "ictal_windows", "tp_windows", "fp_windows", "seizures", "detected", "false_alarms", "alarms"
    )}
    # Each complete window is 1 s; no EDF gaps or discarded partial tails in denominator.
    hours = values["windows"] / 3600
    result = {"counts": values, "test_hours": hours, "sample_rate_hz": FS,
              "event_sensitivity": values["detected"] / values["seizures"] if values["seizures"] else None,
              "false_alarms_per_recorded_hour": values["false_alarms"] / hours,
              "median_delay_s": median(all_delays) if all_delays else None,
              "predicted_positive_fraction": (values["tp_windows"] + values["fp_windows"]) / values["windows"],
              "records": rows}
    if window_metrics:
        result["window_metrics"] = binary_window_metrics(np.concatenate(all_probabilities),
                                                         np.concatenate(all_labels), threshold)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Independent DTDGC-SSFFN P1 baseline")
    parser.add_argument("command", choices=("audit", "train"))
    parser.add_argument("--case-dir", required=True, type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--pilot", action="store_true", help="Test only on the next seizure-containing EDF")
    modes.add_argument("--paper-p1", action="store_true", help="Binary approximation of the paper's P1 sampling")
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--device", default="auto", help="auto (CUDA if available), cpu, cuda, cuda:0, ...")
    parser.add_argument("--eval-batch-size", type=int, default=256,
                        help="Inference batch size only; does not affect training")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--fetch-missing", action="store_true", help="Temporarily download missing CHB-MIT EDFs")
    parser.add_argument("--output", type=Path, help="Also save the JSON report to this path")
    parser.add_argument("--checkpoint", type=Path, help="Save final weights and train-set normalization here")
    parser.add_argument("--log-every", type=int, default=10, help="Log training loss every N epochs (0 = off)")
    args = parser.parse_args(argv)
    if args.epochs is None:
        args.epochs = 200 if args.paper_p1 else 1
    if (args.epochs < 1 or args.batch_size < 1 or args.eval_batch_size < 1 or args.log_every < 0
            or not 0 < args.threshold < 1):
        parser.error("Require positive epochs/batch sizes and a threshold in (0,1)")
    if args.paper_p1 and args.epochs > 200:
        parser.error("--paper-p1 permits at most 200 epochs")
    device = resolve_device(args.device)
    train, tests = load_selected_records(args.case_dir, args.pilot, args.fetch_missing)
    out = {"protocol": ("p1_binary_paper_approximation" if args.paper_p1 else
                        "p1_binary_pilot" if args.pilot else "p1_binary_file_disjoint"),
           "case": args.case_dir.name, "environment": environment(device)}
    if args.command == "audit":
        out["files"] = audit_p1(args.case_dir, train, tests, args.fetch_missing)
    else:
        log(f"Training {args.case_dir.name} on {device} ({args.epochs} epochs)")
        started = time.perf_counter()
        model, mean, std, history, n, sampling = fit_p1(args.case_dir, train, args.seed, args.epochs,
                                                        args.batch_size, device, args.paper_p1,
                                                        args.fetch_missing, args.log_every)
        train_seconds = time.perf_counter() - started
        if args.checkpoint is not None:
            args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
            torch.save({"model": model.state_dict(), "mean": mean, "std": std, "seed": args.seed,
                        "protocol": out["protocol"]}, args.checkpoint)
        out.update({"train_file": train.filename, "train_windows_per_class": n, "train_losses": history,
                    "seed": args.seed, "device": device, "epochs": args.epochs,
                    "batch_size": args.batch_size, "threshold": args.threshold,
                    "evaluation": evaluate_p1(args.case_dir, tests, model, mean, std, args.threshold,
                                               args.eval_batch_size, device, args.paper_p1,
                                               args.fetch_missing)})
        out["timing_s"] = {"train": train_seconds, "total": time.perf_counter() - started}
        if sampling is not None:
            out["training_sampling"] = sampling
    report = json.dumps(out, indent=2, allow_nan=False)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
