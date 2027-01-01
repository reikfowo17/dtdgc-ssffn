from external_data import D, labels, np
from src.montage import CHANNELS
from src.spectral.features import extract
from short_features import short
from scipy.signal import firwin, lfilter
import edfio, torch

torch.set_num_threads(1)
CASES = {
    "helsinki": ["eeg" + str(i) for i in [1, 4, 5, 7, 9, 11, 13, 14]],
    "siena": ["PN" + str(i).zfill(2) for i in [0, 1, 3, 5, 6, 7, 9, 10]],
}


def training_excerpt(p, ann):
    name = p.stem
    eeg = edfio.read_edf(p)
    if name.startswith("PN"):
        y = np.load(p.with_suffix(".npy"))
        start = 0
        fs = 512
    else:
        fs = 256
        y = ann[int(name[3:]) - 1, : int(eeg.duration)]
        first = np.where(y == 1)[0][0]
        end = next((i for i in range(first, len(y)) if y[i] != 1), len(y))
        start = max(0, first - 300)
        y = y[start : end + 300]
        y = y[: next(iter(np.where(y < 0)[0]), len(y))]
    assert (y >= 0).all() and 0 < y.sum() < len(y)
    refs = {}
    for sig in eeg.signals:
        key = sig.label.upper().removeprefix("EEG ").removesuffix("-REF").strip()
        key = {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8"}.get(key, key)
        if key in {k for c in CHANNELS for k in c.split("-")}:
            assert sig.sampling_frequency == fs and sig.physical_dimension == "uV"
            refs[key] = sig.data[start * fs : (start + len(y)) * fs]
    raw = np.stack([refs[a] - refs[b] for a, b in (c.split("-") for c in CHANNELS)])
    if fs == 512:
        raw = lfilter(firwin(41, 0.5), 1, raw)[:, ::2]
    x = lfilter(firwin(41, 0.5), 1, raw)[:, ::2].reshape(18, -1, 128).transpose(1, 0, 2)
    return raw, x, y


def process(p, ann):
    raw, x, y = training_excerpt(p, ann)
    print(p.stem, len(y), y.sum(), flush=True)
    np.save(
        p.with_suffix(".raw.npy"),
        raw.reshape(18, -1, 256).transpose(1, 0, 2).astype("f"),
    )
    np.savez(p.with_suffix(".excerpt.npz"), *extract(x), y)
    np.savez(
        p.with_suffix(".short.npz"), four=short(x, 4, (1,)), eight=short(x, 8, (1, 2))
    )


if __name__ == "__main__":
    ann = labels()
    for names in CASES.values():
        for name in names:
            p = D / (name + ".edf")
            if not p.with_suffix(".short.npz").exists():
                process(p, ann)
