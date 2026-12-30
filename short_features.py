from fusion_pilot import excerpt, Path, np, prepare
from src.spectral.features import repetition, window


def paths():
    return [
        next(Path("data/pilot/chb_mit_part1/chb%02d" % i).glob("*.edf"))
        for i in range(1, 9)
    ]


def short(x, span, sizes):
    return np.concatenate(
        [
            repetition(window(x, i, min(len(x), i + 120), span), span, sizes)
            for i in range(0, len(x), 120)
        ]
    ).astype(np.float16)


if __name__ == "__main__":
    for path in paths():
        x, y = excerpt(path)
        assert np.array_equal(y, prepare(path)[-1].numpy())
        np.savez(
            path.with_suffix(".short.npz"),
            four=short(x, 4, (1,)),
            eight=short(x, 8, (1, 2)),
        )
        print(path.stem, flush=True)
