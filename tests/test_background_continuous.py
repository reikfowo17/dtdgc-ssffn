import numpy as np
import pytest

from background_continuous import CAL, NEW, REPLAY, SEEDS
from background_events import summarize
from fetch_background import recordings
from src.spectral.features import extract


def test_new_subjects_are_disjoint():
    assert not set(NEW).intersection((*range(1, 7), *CAL, *REPLAY, 21))
    assert not set(REPLAY).intersection((*range(1, 7), *CAL, 21))


def test_record_selection_requires_explicit_negative():
    event = "File Name: chb19_04.edf\nNumber of Seizures in File: 2\n"
    negative = "File Name: chb19_02.edf\nNumber of Seizures in File: 0\n"
    assert recordings(event + negative + event.replace("04", "09")) == {
        "event": "chb19_04.edf",
        "free": "chb19_02.edf",
    }
    with pytest.raises(ValueError):
        recordings(event + negative.split("Number")[0])


def test_skip_repetition_preserves_power():
    x = np.random.default_rng(12).normal(size=(17, 18, 128))
    expected = extract(x, chunk=10)
    actual = extract(x, chunk=10, power_only=True)
    for a, b in zip(expected[:2], actual, strict=True):
        np.testing.assert_array_equal(a, b)


def test_free_hours_in_denominator_only():
    rows = []
    for seed in SEEDS:
        for kind in ("event", "free"):
            n = int(kind == "event")
            rows.append(
                {
                    "patient": 19,
                    "kind": kind,
                    "seed": seed,
                    "seizures": n,
                    "hits": n,
                    "during": n,
                    "offsets": [7] if n else [],
                    "seconds": 3600,
                    "hours": 1 - 0.01 * n,
                    "fa": 2 * (1 - n),
                }
            )
    r = summarize(rows, (19,))
    assert r["events"] == 1 and r["hours"] == 2 and r["during"] == 100
    assert r["median_offset"] == 7 and r["free_fa_h"] == 2
    assert r["fa_h"] == pytest.approx(2 / 1.99)
