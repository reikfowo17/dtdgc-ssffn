"""Download the CHB-MIT summary and the EDFs one P1 run needs into a local case folder.

    python -m src.download --case chb01 --out /tmp/chbmit [--pilot]
"""
import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from .data import load_summary, split_p1

BASE = "https://physionet-open.s3.amazonaws.com/chbmit/1.0.0"


def edf_url(case, name):
    """S3 decodes '+' in a path as a space, so 'chb02_16+.edf' must be sent as 'chb02_16%2B.edf'."""
    return f"{BASE}/{case}/{quote(name)}"


def fetch(url, target, retries=3):
    if target.is_file() and target.stat().st_size > 0:
        return "cached"
    partial = target.with_name(target.name + ".part")
    for attempt in range(1, retries + 1):
        try:
            with urlopen(url, timeout=120) as response, partial.open("wb") as handle:
                expected = response.headers.get("Content-Length")
                while chunk := response.read(1 << 20):
                    handle.write(chunk)
            if expected is not None and partial.stat().st_size != int(expected):
                raise OSError(f"truncated download ({partial.stat().st_size} of {expected} bytes)")
            partial.replace(target)
            return "downloaded"
        except OSError as error:
            partial.unlink(missing_ok=True)
            if attempt == retries:
                raise RuntimeError(f"{url}: {error}") from error
            print(f"retry {attempt}/{retries - 1} for {target.name}: {error}", file=sys.stderr)


def download_case(case, out, pilot=False, workers=4, everything=False):
    if not re.fullmatch(r"chb\d{2}", case):
        raise ValueError(f"Not a CHB-MIT case: {case}")
    case_dir = Path(out) / case
    case_dir.mkdir(parents=True, exist_ok=True)
    fetch(f"{BASE}/{case}/{case}-summary.txt", case_dir / f"{case}-summary.txt")
    records = load_summary(case_dir)
    if everything:  # the 5-category paper protocol needs interictal/preictal from every file
        names = [record.filename for record in records]
        # RECORDS also lists seizure-free EDFs that some summaries omit (chb24).
        fetch(f"{BASE}/RECORDS", case_dir / "RECORDS")
        listed = [line.split("/", 1)[1] for line in (case_dir / "RECORDS").read_text().split()
                  if line.startswith(f"{case}/")]
        names += [name for name in listed if name not in names]
    else:
        train, tests = split_p1(records, pilot=pilot)
        names = [record.filename for record in (train, *tests)]

    def one(name):
        status = fetch(edf_url(case, name), case_dir / name)
        print(f"{status}: {name}", file=sys.stderr, flush=True)

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, names))
    return case_dir, names


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--case", default="chb01")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--pilot", action="store_true", help="Only the train EDF and the next seizure EDF")
    parser.add_argument("--all", action="store_true", help="Every EDF listed in the summary")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    case_dir, names = download_case(args.case, args.out, args.pilot, args.workers, args.all)
    print(f"{len(names)} EDFs ready in {case_dir}")


if __name__ == "__main__":
    main()
