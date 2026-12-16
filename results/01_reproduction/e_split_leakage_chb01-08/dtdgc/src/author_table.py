"""Run the author-clarified protocol over CHB-MIT cases, one case at a time, within a small disk budget.

    python -m src.author_table --cases chb01 chb02 --data-dir data --out results/author_protocol_24 -- --lr 0.01

Per case: fetch the summary and only the EDFs the run reads, run every task, then delete the EDFs it
fetched (files that were already present are kept). Finished reports are skipped on rerun.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlretrieve

import numpy as np


BASE = "https://physionet-open.s3.amazonaws.com/chbmit/1.0.0"
KEYS = ("accuracy", "precision_macro", "f1_macro", "auc_macro_ovr", "sensitivity_macro")


def log(message):
    print(time.strftime("%H:%M:%S"), message, flush=True)


def fetch(case_dir, name):
    target = case_dir / name
    if target.is_file():
        return False
    part = target.with_name(name + ".part")
    for attempt in range(3):
        try:
            urlretrieve(f"{BASE}/{case_dir.name}/{quote(name)}", part)
            part.replace(target)
            return True
        except OSError:
            if attempt == 2:
                raise
            time.sleep(5)


def needed_files(case_dir, case):
    """Computed in a child process so this long-lived parent never imports torch (RAM is tight)."""
    code = ("import json,sys; from pathlib import Path; from src.author_run import needed_files; "
            "print(json.dumps(needed_files(Path(sys.argv[1]).read_text(encoding='utf-8'), sys.argv[2])))")
    run = subprocess.run([sys.executable, "-c", code, str(case_dir / f"{case}-summary.txt"), case],
                         capture_output=True, text=True, check=True)
    return json.loads(run.stdout.strip().splitlines()[-1])


def summarise(out, cases, tasks):
    table, rows = {}, []
    for task in tasks:
        per_case = {}
        for case in cases:
            path = out / f"{case}_{task}class.json"
            if path.is_file():
                m = json.loads(path.read_text(encoding="utf-8"))["test_500s"]["metrics"]
                per_case[case] = [100 * m[k]["mean"] if k in m else float("nan") for k in KEYS]
        if not per_case:
            continue
        values = np.array(list(per_case.values()))
        table[task] = {"cases": per_case, "mean": np.nanmean(values, 0).tolist(), "std": np.nanstd(values, 0).tolist()}
        rows.append(f"\n{task}-CLASS (500 s test, %)   Acc    Pre     F1    AUC    Sen")
        rows += [f"{c:>8} " + " ".join(f"{v:6.2f}" for v in vals) for c, vals in per_case.items()]
        rows.append(f"{'Mean':>8} " + " ".join(f"{v:6.2f}" for v in table[task]["mean"]))
        rows.append(f"{'Std':>8} " + " ".join(f"{v:6.2f}" for v in table[task]["std"]))
    (out / "summary.json").write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
    return "\n".join(rows)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    extra = []
    if "--" in argv:
        cut = argv.index("--")
        argv, extra = argv[:cut], argv[cut + 1:]
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--cases", nargs="+", default=[f"chb{i:02d}" for i in range(1, 25)])
    p.add_argument("--tasks", nargs="+", type=int, default=[2, 3, 5])
    p.add_argument("--data-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    failures = json.loads((args.out / "failures.json").read_text()) if (args.out / "failures.json").is_file() else {}
    for case in args.cases:
        reports = {t: args.out / f"{case}_{t}class.json" for t in args.tasks}
        if all(r.is_file() for r in reports.values()):
            continue
        case_dir = args.data_dir / case
        case_dir.mkdir(parents=True, exist_ok=True)
        fetched = []
        try:
            fetch(case_dir, f"{case}-summary.txt")
            names = needed_files(case_dir, case)
            t0 = time.time()
            fetched = [n for n in names if fetch(case_dir, n)]
            log(f"{case}: {len(names)} EDFs ({len(fetched)} fetched) in {time.time() - t0:.0f}s: {names}")
        except Exception as error:  # noqa: BLE001 - recorded, next case continues
            failures[case] = f"plan/download: {error}"
            log(f"{case}: SKIPPED ({error})")
        else:
            for task, report in reports.items():
                if report.is_file():
                    continue
                t0 = time.time()
                for attempt in range(2):  # one retry: failures so far were transient out-of-RAM errors
                    run = subprocess.run([sys.executable, "-m", "src.author_run", "--case-dir", str(case_dir),
                                          "--task", str(task), "--log-every", "0", "--output", str(report), *extra],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
                    if not run.returncode:
                        break
                (args.out / f"{case}_{task}class.log").write_text(run.stderr, encoding="utf-8")
                if run.returncode:
                    failures[f"{case}_{task}"] = run.stderr.strip().splitlines()[-1] if run.stderr.strip() else "?"
                    log(f"{case} {task}-class FAILED: {failures[f'{case}_{task}']}")
                else:
                    failures.pop(f"{case}_{task}", None)
                    log(f"{case} {task}-class done in {time.time() - t0:.0f}s: {run.stderr.strip().splitlines()[-1]}")
        for name in fetched:
            (case_dir / name).unlink(missing_ok=True)
        (args.out / "failures.json").write_text(json.dumps(failures, indent=2) + "\n", encoding="utf-8")
    print(summarise(args.out, args.cases, args.tasks))


if __name__ == "__main__":
    main()
