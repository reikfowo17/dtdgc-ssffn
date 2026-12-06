"""Run the paper protocol over many CHB-MIT cases on several GPUs and summarise like Table 1.

    python -m src.table1 --cases chb02 chb03 --gpus 2 --data-dir /tmp/chbmit --out results -- --lr 0.0001

One worker thread per GPU takes the next case from a queue: download it (all EDFs), run every task
on its GPU, then delete the EDFs. Finished JSON reports are skipped on rerun (resumable).
"""
import argparse
import json
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

KEYS = ("accuracy", "precision_macro", "f1_macro", "auc_macro_ovr", "sensitivity_macro")


def log(message):
    print(time.strftime("%H:%M:%S"), message, flush=True)


def worker(gpu, jobs, args, extra, failures):
    while True:
        try:
            case = jobs.get_nowait()
        except queue.Empty:
            return
        reports = {t: args.out / f"{case}_t{t}.json" for t in args.tasks}
        if all(p.is_file() for p in reports.values()):
            log(f"[gpu{gpu}] {case}: already done")
            continue
        started = time.time()
        fetch = subprocess.CompletedProcess([], 0, "", "") if args.no_download else subprocess.run([sys.executable, "-m", "src.download", "--case", case, "--out", str(args.data_dir),
                                "--all", "--workers", "8"], capture_output=True, text=True)
        if fetch.returncode:
            failures.append((case, "download", fetch.stderr[-800:]))
            log(f"[gpu{gpu}] {case}: download FAILED\n{fetch.stderr[-800:]}")
            continue
        log(f"[gpu{gpu}] {case}: downloaded in {time.time() - started:.0f}s")
        for task, report in reports.items():
            if report.is_file():
                continue
            t0 = time.time()
            cmd = [sys.executable, "-m", "src.paper_run", "--case-dir", str(args.data_dir / case),
                   "--task", str(task), "--device", args.device if args.device == "cpu" else f"cuda:{gpu}", "--log-every", "0",
                   "--output", str(report), *extra]
            run = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if run.returncode:
                failures.append((case, task, run.stderr[-1500:]))
                log(f"[gpu{gpu}] {case} t{task}: FAILED\n{run.stderr[-1500:]}")
            else:
                log(f"[gpu{gpu}] {case} t{task}: done in {time.time() - t0:.0f}s")
        if not args.keep_data:
            shutil.rmtree(args.data_dir / case, ignore_errors=True)


def summarise(out, cases, tasks):
    rows, table = [], {}
    for task in tasks:
        per_case = {}
        for case in cases:
            path = out / f"{case}_t{task}.json"
            if path.is_file():
                metrics = json.loads(path.read_text())["test_balanced"]["metrics"]
                per_case[case] = [100 * metrics[k]["mean"] for k in KEYS]
        if not per_case:
            continue
        values = np.array(list(per_case.values()))
        table[task] = {"cases": per_case, "mean": values.mean(0).tolist(), "std": values.std(0).tolist()}
        rows.append(f"\n{task}-CLASS (balanced test, %)  Acc   Pre    F1   AUC   Sen")
        rows += [f"{case:>8} " + " ".join(f"{v:6.2f}" for v in vals) for case, vals in per_case.items()]
        rows.append(f"{'Mean':>8} " + " ".join(f"{v:6.2f}" for v in values.mean(0)))
        rows.append(f"{'Std':>8} " + " ".join(f"{v:6.2f}" for v in values.std(0)))
    (out / "table1_summary.json").write_text(json.dumps(table, indent=2) + "\n")
    return "\n".join(rows)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    extra = []
    if "--" in argv:
        cut = argv.index("--")
        argv, extra = argv[:cut], argv[cut + 1:]
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--cases", nargs="+", required=True)
    p.add_argument("--tasks", nargs="+", type=int, default=[2, 3, 5])
    p.add_argument("--gpus", type=int, default=1)
    p.add_argument("--data-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--keep-data", action="store_true")
    p.add_argument("--no-download", action="store_true", help="Use EDFs already in --data-dir")
    p.add_argument("--device", default="cuda", help="cuda (one worker per GPU) or cpu (local checks)")
    args = p.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    jobs = queue.Queue()
    for case in args.cases:
        jobs.put(case)
    failures = []
    threads = [threading.Thread(target=worker, args=(g, jobs, args, extra, failures)) for g in range(args.gpus)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    print(summarise(args.out, args.cases, args.tasks))
    if failures:
        print(f"\n{len(failures)} failures:", *[f"  {c} {t}" for c, t, _ in failures], sep="\n")
    (args.out / "failures.json").write_text(json.dumps(failures, indent=2) + "\n")


if __name__ == "__main__":
    main()
