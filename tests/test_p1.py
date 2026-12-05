from pathlib import Path

import numpy as np
import pytest

from src.data import make_windows, parse_summary, split_p1


SUMMARY = """
File Name: chb01_01.edf
Number of Seizures in File: 0
File Name: chb01_03.edf
Number of Seizures in File: 1
Seizure Start Time: 2996 seconds
Seizure End Time: 3036 seconds
File Name: chb01_04.edf
Number of Seizures in File: 1
Seizure 1 Start Time: 1467 seconds
Seizure 1 End Time: 1494 seconds
"""


def test_pilot_holds_out_next_file_and_labels_exact_onsets():
    train, test = split_p1(parse_summary(SUMMARY), pilot=True)
    assert train.filename == "chb01_03.edf"
    assert [r.filename for r in test] == ["chb01_04.edf"]
    signal = np.zeros((18, 3600 * 256), dtype=np.float32)
    for record, (start, end) in zip([train, *test], [(2996, 3036), (1467, 1494)], strict=True):
        x, y = make_windows(signal, record.seizures)
        assert x.shape == (3600, 18, 256)
        assert np.flatnonzero(y).tolist() == list(range(start, end))


def test_refuse_truncated_annotations():
    with pytest.raises(ValueError, match="expected 1"):
        parse_summary("File Name: chb01_03.edf\nNumber of Seizures in File: 1\n")


def test_full_p1_does_not_use_pretrain_or_train_file_as_test():
    text = SUMMARY + "\nFile Name: chb01_05.edf\nNumber of Seizures in File: 0\n"
    train, tests = split_p1(parse_summary(text))
    assert Path(train.filename).stem == "chb01_03"
    assert [r.filename for r in tests] == ["chb01_04.edf", "chb01_05.edf"]


def test_referential_montage_maps_electrodes_and_aliases():
    from src.data import referential_electrodes
    cs2 = referential_electrodes(["FP1-CS2", "F7-CS2", "-", "O1-CS2"])
    assert cs2 == {"FP1": 0, "F7": 1, "O1": 3}
    plain = referential_electrodes(["FP1", "01", "EKG1-CHIN", "T8-P8"])
    assert plain == {"FP1": 0, "O1": 1}
