"""Download missing CHB files for chronological evaluation, resuming by validated EDF."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
import hashlib
import time
import threading
import requests

ROOT = Path("data/personal")
BASE = "https://physionet.org/files/chbmit/1.0.0/"
local = threading.local()


def plan():
    seizure = set((ROOT / "RECORDS-WITH-SEIZURES").read_text().splitlines())
    names = (ROOT / "RECORDS").read_text().splitlines()
    result = {}
    for i in range(1, 25):
        case = f"chb{i:02}"
        files = [r for r in names if r.startswith(case + "/")]
        first = next(j for j, f in enumerate(files) if f in seizure)
        result[case] = files[first:]
    return result


def valid(path):
    if not path.exists():
        return False
    with path.open("rb") as f:
        header = f.read(256)
        if len(header) < 256 or header[:8].strip() != b'0':
            return False
        size = int(header[184:192])
        n = int(header[252:256])
        fields = header + f.read(size-256)
        stride = sum(int(fields[256+216*n+8*i:264+216*n+8*i]) for i in range(n))
        return size + int(header[236:244])*2*stride == path.stat().st_size


def prepare_edf(tmp, dest):
    # The canonical CHB17b_69 has 256 trailing NUL bytes beyond its declared duration.
    if dest.name == "chb17b_69.edf" and not valid(tmp):
        data = tmp.read_bytes()
        if (hashlib.sha256(data).hexdigest() !=
                "31d8cad8b6908b796d9c52875ed94949118c826f6bb027695b64af8104dd7f0c"
                or data[-256:] != bytes(256)):
            raise ValueError("Unexpected CHB17b_69 source")
        dest.with_suffix(".original").write_bytes(data)
        tmp = dest.with_suffix(".unpadded")
        tmp.write_bytes(data[:-256])
    if not valid(tmp):
        raise ValueError("invalid EDF size")
    tmp.replace(dest)


def fetch(name):
    dest = ROOT / Path(name).name
    if not hasattr(local, "session"):
        local.session = requests.Session()
    for attempt in range(4):
        try:
            with local.session.get(BASE + quote(name), timeout=(15, 90), stream=True) as r:
                r.raise_for_status()
                tmp = dest.with_suffix(".part")
                with tmp.open("wb") as out:
                    for chunk in r.iter_content(262144):
                        out.write(chunk)
            prepare_edf(tmp, dest)
            return dest.stat().st_size
        except Exception as exc:
            print(name, attempt, str(exc)[:140], flush=True)
            time.sleep(2**attempt)
    return 0


if __name__ == "__main__":
    cases = plan()
    existing = {p.name for p in Path("data").rglob("chb*.edf") if valid(p)}
    names = ["chb02/chb02_15.edf", "chb20/chb20_11.edf"] + [v[0] for v in cases.values()]
    for group in zip(*[v[1:2] for v in cases.values()]):
        names.extend(group)
    names.extend(f for files in cases.values() for f in files)
    todo = [r for r in dict.fromkeys(names) if Path(r).name not in existing]
    print("Missing", len(todo), flush=True)
    start = time.monotonic()
    size = 0
    with ThreadPoolExecutor(4) as pool:
        for i, n in enumerate(pool.map(fetch, todo), 1):
            size += n
            if i % 10 == 0 or i == len(todo):
                print(i, len(todo), round(size/1e9, 2), round(size/1e6/(time.monotonic()-start), 2), "MB/s", flush=True)
