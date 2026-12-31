"""Download the first seizure recording from each of eight CHB-MIT patients."""

from pathlib import Path
import re
import zipfile

from kaggle.api.kaggle_api_extended import KaggleApi

DATASET = "amudhans07/chbmit-eeg-full-physionet-archive"
ROOT = Path("data/pilot")


def get(api, name, *, root=ROOT):
    path = root / name
    if not path.exists() or not path.stat().st_size:
        api.dataset_download_file(DATASET, name, path=str(root), quiet=True, force=True)
        archive = Path(str(path) + ".zip")
        if archive.exists():
            with zipfile.ZipFile(archive) as z:
                path.write_bytes(z.read(z.namelist()[0]))
    return path


if __name__ == "__main__":
    api = KaggleApi()
    api.authenticate()
    for i in range(1, 9):
        patient = f"chb{i:02}"
        folder = f"chb_mit_part1/{patient}/"
        summary = get(api, folder + patient + "-summary.txt").read_text()
        block = next(
            b
            for b in summary.split("File Name: ")[1:]
            if re.search(r"Seizure (?:\d+ )?Start", b)
        )
        print(get(api, folder + block.split()[0]), flush=True)
