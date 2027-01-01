import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src import data
from src.benchmark import window_benchmark as bm
from src.original.reproduction.paper_protocol import FileSpan, label_case, split_case


def test_only_future_windows_in_chronological_test():
    labels = label_case([FileSpan("a", 0, 30000, ((100, 120), (10000, 10020), (20000, 20020)))])
    train, test = split_case(labels)
    assert test[4]
    assert max(s for rows in train.values() for _, s in rows) < min(
        s for rows in test.values() for _, s in rows
    )


def test_no_future_background_fallback():
    labels = label_case([FileSpan("a", 0, 20000, ((3650, 3700), (11000, 11100)))])
    train, test = split_case(labels)
    assert len(train[0]) == 50
    assert min(s for rows in test.values() for _, s in rows) >= 3700


def test_filter_does_not_see_future(monkeypatch):
    samples = np.zeros((18, 1024))
    raw = SimpleNamespace(info={"sfreq": 256}, ch_names=data.CHANNELS,
                          get_data=lambda picks: samples[picks])
    monkeypatch.setitem(sys.modules, "mne", SimpleNamespace(
        io=SimpleNamespace(read_raw_edf=lambda *args, **kwargs: raw)))
    before = data.read_local_edf("example")
    samples[:, 512] = 1
    after = data.read_local_edf("example")
    assert np.any(after[:, 512:])
    np.testing.assert_array_equal(before[:, :512], after[:, :512])


def test_reject_old_filtered_bundle(tmp_path):
    path = tmp_path / "chb01.npz"
    np.savez(path, train_x=[], train_cat=[], train_noisy=[], meta=json.dumps({"case": "chb01"}))
    with pytest.raises(ValueError, match="rebuild"):
        bm.load_bundle(path, with_test=False)


def test_alias_is_excluded_from_cross_patient_sources():
    assert bm.other_cases("chb01", ["chb01", "chb02", "chb21"]) == ["chb02"]
    assert bm.other_cases("chb21", ["chb01", "chb02", "chb21"]) == ["chb02"]


def test_holdout_checks_real_identity_and_duplicates():
    from rapid_validation import check_roles
    check_roles({"fit": ["chb01"], "validation": ["chb09"]})
    with pytest.raises(ValueError):
        check_roles({"fit": ["chb01"], "validation": ["chb21"]})
    with pytest.raises(ValueError):
        check_roles({"fit": ["chb01"], "screen": ["chb09"], "validation": ["chb09"]})


def test_search_cannot_consume_validation_or_repeats():
    from competitive_report import development_recordings
    first = (19, "event", Path("chb19_28.edf"))
    repeat = (19, "event", Path("chb19_29.edf"))
    assert list(development_recordings([first, repeat], False)) == [first]
    with pytest.raises(ValueError):
        list(development_recordings([(9, "event", Path("chb09_06.edf"))], True))
    with pytest.raises(ValueError):
        list(development_recordings([(19, "event", Path("chb09_06.edf"))], False))


def test_annotation_changes_do_not_crop_validation(tmp_path, monkeypatch):
    import fusion_pilot
    import rapid_validation as validation
    path = tmp_path / "chb09_01.edf"
    summary = tmp_path / "summary.txt"
    raw = np.random.default_rng(17).normal(size=256 * 700)
    signals = [SimpleNamespace(label=c, sampling_frequency=256, physical_dimension="uV", data=raw)
               for c in data.CHANNELS]
    monkeypatch.setattr(fusion_pilot.edfio, "read_edf", lambda p: SimpleNamespace(signals=signals))
    summary.write_text("File Name: chb09_01.edf\nNumber of Seizures in File: 0\n")
    import torch
    from competitive_verify import COMPONENTS, SEEDS
    from competitive_train import Pooled
    from src.spectral.adaptive_background import AdaptiveBackground

    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(6)
        weights = {f"{mode}_{seed}": (Pooled() if mode == "pool" else AdaptiveBackground("B4")).state_dict()
                   for mode in COMPONENTS for seed in SEEDS}
    original = validation.score(path, weights)
    summary.write_text("File Name: chb09_01.edf\nNumber of Seizures in File: 1\n"
                       "Seizure Start Time: 20 seconds\nSeizure End Time: 30 seconds\n")
    relabeled = validation.score(path, weights)
    assert len(relabeled["cat"]) == 700
    assert relabeled["cat"].sum() == 40 and original["cat"].sum() == 0
    raw[317 * 256:] *= 100
    perturbed = validation.score(path, weights)
    for model in ("rapid", "previous"):
        np.testing.assert_array_equal(original[model], relabeled[model])
        np.testing.assert_array_equal(original[model][:317], perturbed[model][:317])
    assert np.any(original["rapid"][317:] != perturbed["rapid"][317:])
