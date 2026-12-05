import numpy as np
import pytest

from src import data, metrics


def test_paper_sampling_uses_79_unique_ictal_windows_and_no_other_seizure():
    record = data.Record("chb01_03.edf", ((420, 460), (470, 471)))
    starts, labels = data.paper_training_starts(record, 500 * data.FS, seed=7)
    ictal, background = starts[labels == 1], starts[labels == 0]
    assert len(ictal) == len(background) == 400
    assert set(ictal) == set(range(420 * data.FS, 459 * data.FS + 1, data.FS // 2))
    assert len(set(background)) == 400
    assert all(not (a < s + data.FS and s < b) for s in background
               for a, b in ((420 * data.FS, 460 * data.FS), (470 * data.FS, 471 * data.FS)))
    np.testing.assert_array_equal(starts, data.paper_training_starts(record, 500 * data.FS, seed=7)[0])


def test_paper_sampling_does_not_overlap_when_ictal_is_long_enough():
    record = data.Record("chb01_03.edf", ((0, 401),))
    starts, labels = data.paper_training_starts(record, 801 * data.FS, seed=7)
    assert all(s % data.FS == 0 for s in starts)
    assert len(set(starts[labels == 1])) == 400


def test_paper_sampling_rejects_insufficient_background():
    record = data.Record("chb01_03.edf", ((0, 40),))
    with pytest.raises(ValueError, match="background"):
        data.paper_training_starts(record, 41 * data.FS, seed=7)


def test_binary_window_metrics_with_tied_probabilities():
    scores = metrics.binary_window_metrics([0.1, 0.5, 0.5, 0.9], [0, 0, 1, 1])
    assert scores == pytest.approx({"accuracy": 0.75, "precision": 2 / 3,
                                    "f1": 0.8, "roc_auc": 0.875, "sensitivity": 1})


def test_binary_window_metrics_missing_positive_class():
    scores = metrics.binary_window_metrics([0.1, 0.2], [0, 0])
    assert scores == {"accuracy": 1, "precision": None, "f1": None,
                      "roc_auc": None, "sensitivity": None}


def test_edf_source_fetches_missing_file_and_cleans_up(tmp_path, monkeypatch):
    case = tmp_path / "chb01"
    case.mkdir()
    downloads = []

    def retrieve(url, path):
        downloads.append(url)
        path.write_bytes(b"mock edf")

    monkeypatch.setattr(data, "urlretrieve", retrieve, raising=False)
    with data.edf_source(case / "chb01_15.edf", fetch_missing=True) as staged:
        assert staged.read_bytes() == b"mock edf"
        assert not (case / staged.name).exists()
    assert not staged.exists()
    assert len(downloads) == 1 and downloads[0].endswith("/chb01/chb01_15.edf")
