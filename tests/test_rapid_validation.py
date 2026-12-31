import numpy as np
import pytest

from fetch_validation import select
from rapid_validation import measure, summary
from src.benchmark.fa_calibration import Case


def test_files_selected_in_summary_order():
    text = "".join(
        f"File Name: chb09_{i:02}.edf\nNumber of Seizures in File: {v}\n"
        for i, v in enumerate((1, 0, 3, 4, 0, 0))
    )
    assert list(select(text)) == [
        ("chb09_00.edf", 1),
        ("chb09_01.edf", 0),
        ("chb09_02.edf", 3),
        ("chb09_04.edf", 0),
    ]
    assert len(list(select(text, 0))) == 2
    with pytest.raises(ValueError):
        list(select(""))


def test_holdout_strict_hit_and_false_alarm_denominators(tmp_path):
    labels = np.zeros(3600)
    labels[100:110] = 4
    labels[200:210] = 4
    path = tmp_path / "sample.npz"
    np.savez(path, cat=labels, block_idx=np.zeros_like(labels))
    active = np.zeros(len(labels), bool)
    active[[111, 209, 400]] = True
    event = measure(Case(path), active)
    assert event["offsets"] == [None, 9]
    assert event["fa"] == 1 and event["strict_fa"] == 2
    np.savez(path, cat=np.zeros_like(labels), block_idx=np.zeros_like(labels))
    free = measure(Case(path), active)
    combined = summary([event, free])
    assert combined["free_fa_h"] == 3
    assert combined["fa_h"] == pytest.approx(4 * 3600 / 7180)
    assert combined["sensitivity"] == 0.5 and combined["under10"] == 1
    assert summary([event])["free_fa_h"] is None
