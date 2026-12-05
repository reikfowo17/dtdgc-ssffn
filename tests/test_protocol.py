import numpy as np
import pytest

from src import protocol

# Three 1 h files; seizure A at 2.5 h (in file 3), seizure B late in file 5 after midnight.
SUMMARY = """
File Name: chb99_01.edf
File Start Time: 21:00:00
File End Time: 22:00:00
Number of Seizures in File: 0
File Name: chb99_02.edf
File Start Time: 22:00:00
File End Time: 23:00:00
Number of Seizures in File: 0
File Name: chb99_03.edf
File Start Time: 23:00:00
File End Time: 24:00:00
Number of Seizures in File: 1
Seizure Start Time: 1800 seconds
Seizure End Time: 1840 seconds
File Name: chb99_04.edf
File Start Time: 00:00:00
File End Time: 01:00:00
Number of Seizures in File: 0
File Name: chb99_05.edf
File Start Time: 01:00:00
File End Time: 02:00:00
Number of Seizures in File: 0
File Name: chb99_06.edf
File Start Time: 02:00:00
File End Time: 03:00:00
Number of Seizures in File: 0
File Name: chb99_07.edf
File Start Time: 03:00:00
File End Time: 04:00:00
Number of Seizures in File: 1
Seizure Start Time: 3000 seconds
Seizure End Time: 3030 seconds
"""


def test_timeline_unrolls_midnight_and_preictal_spans_files():
    spans = protocol.parse_timeline(SUMMARY)
    assert [s.start for s in spans] == [0, 3600, 7200, 10800, 14400, 18000, 21600]
    labels = protocol.label_case(spans, postictal_s=3600)
    seizure_a = 7200 + 1800
    assert labels.seizures[0] == (seizure_a, seizure_a + 40)
    cat2 = labels.category["chb99_02.edf"]
    # 60 min before A starts at 5400 s absolute = 1800 s into file 2.
    assert cat2[1799] == 0 and cat2[1800] == 1
    cat3 = labels.category["chb99_03.edf"]
    assert cat3[1800 - 1201] == 2 and cat3[1800 - 1200] == 3 and cat3[1799] == 3
    assert (cat3[1800:1840] == 4).all()
    # Postictal hour after A is excluded, then interictal resumes.
    assert (cat3[1840:] == protocol.EXCLUDED).all()
    cat4 = labels.category["chb99_04.edf"]
    assert cat4[1839] == protocol.EXCLUDED and cat4[1840] == 0


def test_split_keeps_lead_seizure_in_train_and_later_seizures_in_test():
    labels = protocol.label_case(protocol.parse_timeline(SUMMARY))
    train, test = protocol.split_case(labels, interictal_guard_s=3600)
    file_of = [s.filename for s in labels.files]
    assert {file_of[i] for i, _ in train[4]} == {"chb99_03.edf"} and len(train[4]) == 40
    assert {file_of[i] for i, _ in test[4]} == {"chb99_07.edf"} and len(test[4]) == 30
    for c in range(5):
        assert not set(train[c]) & set(test[c])
    # Train interictal precedes the lead preictal; test interictal is >= 1 h after it.
    absolute = lambda w: labels.files[w[0]].start + w[1]
    assert max(map(absolute, train[0])) < 5400
    assert min(map(absolute, test[0])) >= 5400 + 3600
    assert all(len(test[c]) for c in range(5))


def test_training_sampling_overlap_then_replacement_is_deterministic():
    labels = protocol.label_case(protocol.parse_timeline(SUMMARY))
    train, _ = protocol.split_case(labels)
    starts, info = protocol.sample_training(labels, train, seed=7)
    assert all(len(starts[c]) == protocol.TARGET for c in range(5))
    assert info["ictal"] == {"pool_1s": 40, "unique": 79, "with_replacement": 321}
    assert info["preictal_I"]["with_replacement"] == 0
    again, _ = protocol.sample_training(labels, train, seed=7)
    for c in range(5):
        np.testing.assert_array_equal(starts[c], again[c])


def test_single_seizure_case_is_rejected():
    text = SUMMARY.split("File Name: chb99_07.edf")[0]
    with pytest.raises(ValueError, match="two seizures"):
        protocol.split_case(protocol.label_case(protocol.parse_timeline(text)))


def test_random_split_never_tests_a_second_used_in_training():
    labels = protocol.label_case(protocol.parse_timeline(SUMMARY))
    train, test = protocol.split_case(labels, mode="random")
    starts, _ = protocol.sample_training(labels, train, seed=7)
    test = protocol.exclude_training(test, starts)
    touched = {(int(i), int(s) // protocol.FS) for rows in starts.values() for i, s in rows}
    touched |= {(int(i), int(s) // protocol.FS + 1) for rows in starts.values() for i, s in rows
                if s % protocol.FS}
    assert all(not set(test[c]) & touched for c in range(5))
    # Ictal windows of BOTH seizures are now on the training side (leakage upper bound).
    files = {labels.files[i].filename for i, _ in train[4]}
    assert files == {"chb99_03.edf", "chb99_07.edf"}
    assert len(test[4]) == 0 and len(test[0]) > 0  # < 400 ictal windows: all go to training


def test_overlap_split_shares_no_identical_start_but_allows_half_overlap():
    labels = protocol.label_case(protocol.parse_timeline(SUMMARY))
    train, test, info = protocol.overlap_split(labels, seed=7)
    for c in range(5):
        assert len(train[c]) == protocol.TARGET
        train_set = {tuple(map(int, w)) for w in train[c]}
        assert not train_set & set(test[c])
    assert info["interictal"]["pool_half_s"] == info["interictal"]["unique"] + info["interictal"]["test"]
    # Some test window starts exactly half a window after a training window (near-duplicate).
    starts = {tuple(map(int, w)) for w in train[0]}
    assert any((i, s + protocol.FS // 2) in starts or (i, s - protocol.FS // 2) in starts for i, s in test[0])


def test_lead_skips_first_seizure_without_full_preictal():
    # Seizure in the first 10 min of the recording has no 60 min preictal: train on the next one.
    text = SUMMARY.replace("File Name: chb99_01.edf\nFile Start Time: 21:00:00\nFile End Time: 22:00:00\n"
                           "Number of Seizures in File: 0",
                           "File Name: chb99_01.edf\nFile Start Time: 21:00:00\nFile End Time: 22:00:00\n"
                           "Number of Seizures in File: 1\nSeizure Start Time: 600 seconds\n"
                           "Seizure End Time: 620 seconds")
    labels = protocol.label_case(protocol.parse_timeline(text))
    train, test = protocol.split_case(labels)
    assert labels.lead == 1
    file_of = [s.filename for s in labels.files]
    assert {file_of[i] for i, _ in train[4]} == {"chb99_03.edf"}
    assert {file_of[i] for i, _ in test[4]} == {"chb99_01.edf", "chb99_07.edf"}
    assert all(len(train[c]) for c in range(5)) and len(test[0])


def test_summary_without_clock_times_isolates_files():
    text = "\n".join(line for line in SUMMARY.splitlines() if "File Start" not in line and "File End" not in line)
    spans = protocol.parse_timeline(text, {f"chb99_0{i}.edf": 3600 for i in range(1, 8)})
    gaps = [b.start - (a.start + a.seconds) for a, b in zip(spans, spans[1:])]
    assert gaps == [protocol.ISOLATED_GAP_S] * 6
    labels = protocol.label_case(spans)
    # Preictal never reaches back into the previous file.
    assert (labels.category["chb99_02.edf"] == 0).all()
