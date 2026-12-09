"""v6: episode merging, author-style test pools, noise on replacement draws, 150-scale CWT."""
import numpy as np
import pytest
import torch

from src import protocol
from src.model import DTDGCSSFFN
from src.paper_run import author_test, load_training
from src.spectral import MorletBank, total_scale_bands

# Seizures: file 03 at 1800 s and file 04 at 40 s (30 min apart, one episode at 1 h), file 07 at 3000 s.


def _summary():
    text = """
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
Number of Seizures in File: 1
Seizure Start Time: 40 seconds
Seizure End Time: 67 seconds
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
    return protocol.label_case(protocol.parse_timeline(text))


def test_episodes_merge_seizures_closer_than_gap():
    seizures = [(0, 40), (1840, 1867), (20000, 20030), (23000, 23010)]
    assert protocol.episodes(seizures, 3600) == [[0, 1], [2, 3]]
    assert protocol.episodes(seizures, 0) == [[0], [1], [2], [3]]
    assert protocol.episodes(seizures, 1800) == [[0], [1], [2], [3]]  # 1800 s gap is not < 1800


def test_episode_split_trains_on_both_seizures_and_never_tests_them():
    labels = _summary()
    file_of = [s.filename for s in labels.files]
    train, test = protocol.split_case(labels, episode_gap_s=3600)
    assert labels.lead_set == [0, 1]
    assert {file_of[i] for i, _ in train[4]} == {"chb99_03.edf", "chb99_04.edf"}
    assert len(train[4]) == 40 + 27
    assert {file_of[i] for i, _ in test[4]} == {"chb99_07.edf"}
    # Without episodes the second seizure is a test seizure (v1-v5 behaviour).
    labels = _summary()
    train, test = protocol.split_case(labels)
    assert labels.lead_set == [0] and len(train[4]) == 40
    assert {file_of[i] for i, _ in test[4]} == {"chb99_04.edf", "chb99_07.edf"}


def test_replacement_mask_flags_only_the_duplicate_draws():
    labels = _summary()
    train, _ = protocol.split_case(labels, episode_gap_s=3600)
    starts, info = protocol.sample_training(labels, train, seed=7)
    mask = protocol.replacement_mask(starts, info)
    # 67 one-second windows + 39 + 26 half-shifted ones = 132 unique; 268 drawn with replacement.
    assert info["ictal"] == {"pool_1s": 67, "unique": 132, "with_replacement": 268}
    assert mask[4].sum() == 268 and not mask[4][:132].any()
    assert all(not mask[c].any() for c in range(4))


def test_author_pools_cover_only_the_given_files_and_do_not_touch_training():
    labels = _summary()
    train, _ = protocol.split_case(labels, episode_gap_s=3600)
    starts, _ = protocol.sample_training(labels, train, seed=7)
    pools = protocol.author_test_pools(labels, ["chb99_07.edf"])
    index = [s.filename for s in labels.files].index("chb99_07.edf")
    assert {i for rows in pools.values() for i, _ in rows} == {index}
    assert len(pools[4]) == 30 and sum(len(r) for r in pools.values()) == 3600
    assert set(pools) - {4} <= {-1, 0, 1, 2, 3}
    with pytest.raises(ValueError, match="no ictal"):
        protocol.author_test_pools(labels, ["chb99_05.edf"])


class _Args:
    seed = 7
    task = 2
    author_test_files = ["chb99_07.edf"]
    author_test_ictal_s = 20
    author_test_total_s = 100
    author_test_repeats = 3


def test_author_test_draws_fixed_counts_and_scores_macro_metrics():
    labels = _summary()
    train, _ = protocol.split_case(labels, episode_gap_s=3600)
    starts, _ = protocol.sample_training(labels, train, seed=7)
    pools = protocol.author_test_pools(labels, ["chb99_07.edf"])
    # Perfect scores: ictal -> class 1, everything else -> class 0.
    by_key = {w: np.array([0.0, 1.0]) if c == 4 else np.array([1.0, 0.0]) for c, rows in pools.items() for w in rows}
    out = author_test(labels, pools, starts, by_key, _Args, np.array(protocol.TASK_MAPS[2]))
    assert out["ictal_windows"] == 20 and out["non_seizure_windows"] == 80
    assert sum(out["composition_first_draw"].values()) == 100
    assert out["metrics"]["accuracy"]["mean"] == 1.0 and out["metrics"]["f1_macro"]["mean"] == 1.0


def test_noise_is_added_only_to_flagged_clips(monkeypatch, tmp_path):
    labels = _summary()
    signal = np.random.default_rng(0).normal(size=(18, 3600 * 256)).astype(np.float64)
    monkeypatch.setattr("src.paper_run.read_edf", lambda path: signal)

    class Norm:
        mode, mean, std = "train", None, None

        def record(self, s):
            return None

        def fit(self, clips):
            self.mean, self.std = 0.0, 1.0

        def __call__(self, clips, stats=None):
            return clips.astype(np.float32)

    starts = {4: np.array([[2, 0], [2, 256], [2, 0]]), 0: np.array([[0, 0], [0, 256]])}
    noisy = {4: np.array([False, False, True]), 0: np.array([False, False])}
    clean, cats = load_training(tmp_path, labels, starts, Norm())
    noised, cats2 = load_training(tmp_path, labels, starts, Norm(), noisy, 0.1, seed=7)
    np.testing.assert_array_equal(cats, cats2)
    changed = np.abs(noised - clean).reshape(len(cats), -1).max(1) > 0
    assert changed.sum() == 1 and cats[changed][0] == 4
    assert 0.08 < (noised - clean)[changed].std() < 0.12


def test_total_scale_recipe_band_sizes_and_range():
    bands = total_scale_bands()
    assert [len(b) for b in bands] == [3, 5, 5, 21, 23]
    assert bands[0][0] == pytest.approx(256 * 2 / 300) and bands[-1][-1] < 50


def test_mean_reduction_path_is_unchanged_for_equal_band_sizes():
    torch.manual_seed(0)
    x = torch.randn(2, 18, 256)
    bank = MorletBank()
    reference = bank.kernels  # same kernels, same mean over the three scales of every band
    spectrum = torch.fft.fft(x, n=bank.fft_size)
    c = torch.fft.ifft(spectrum[:, None] * reference[None, :, None])[..., 255:511].abs()
    torch.testing.assert_close(bank(x), c.unflatten(1, (5, 3)).mean(2), rtol=0, atol=0)


def test_fc_scale_compression_starts_as_the_mean_and_learns():
    torch.manual_seed(0)
    bands = total_scale_bands()
    fc, mean = MorletBank(bands=bands, reduce="fc"), MorletBank(bands=bands, reduce="mean")
    x = torch.randn(2, 18, 256)
    torch.testing.assert_close(fc(x), mean(x), rtol=1e-5, atol=1e-6)
    assert fc(x).shape == (2, 5, 18, 256)
    model = DTDGCSSFFN(width=16, features=8, num_classes=2, cwt="scales150")
    loss = torch.nn.functional.cross_entropy(model(x), torch.tensor([0, 1]))
    loss.backward()
    grad = model.spectral.cwt.compress[3].weight.grad
    assert grad is not None and torch.isfinite(grad).all() and grad.abs().sum() > 0


def test_unknown_cwt_is_rejected():
    with pytest.raises(ValueError, match="CWT"):
        DTDGCSSFFN(cwt="nope")
