import requests, re, numpy as np
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path("data/external")
H = "https://zenodo.org/records/2547147/files/"
S = "https://physionet.org/files/siena-scalp-eeg/1.0.0/"


def get(url):
    p = D / url.split("/")[-1]
    if not p.exists():
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        p.write_bytes(r.content)
    return p


def download(url):
    print(get(url), flush=True)


def labels():
    a = np.stack(
        [
            np.genfromtxt(D / f"annotations_2017_{c}.csv", delimiter=",", skip_header=1)
            for c in "ABC"
        ]
    )
    return np.where(np.isin(a, [0, 1]).all(0), (a == 1).sum(0) >= 2, -1).T


if __name__ == "__main__":
    D.mkdir(parents=True, exist_ok=True)
    cases = re.findall('href="(PN[0-9]+)/"', requests.get(S).text)
    print(cases, flush=True)
    with ThreadPoolExecutor(4) as pool:
        list(
            pool.map(
                download,
                [H + f"annotations_2017_{c}.csv" for c in "ABC"]
                + [S + p + "/Seizures-list-" + p + ".txt" for p in cases],
            )
        )
        ids = [i + 1 for i, y in enumerate(labels()) if (y == 1).any()][:8]
        print(ids, flush=True)
        list(pool.map(download, [H + f"eeg{i}.edf" for i in ids]))
