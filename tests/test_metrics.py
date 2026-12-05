from src.metrics import alarm_intervals, score_record


def test_merging_and_matching_count_events_and_not_windows():
    alarms = alarm_intervals([0.1, 0.9, 0.8, 0.1, 0.2, 0.9, 0.7, 0.1], 0.5)
    assert alarms == [(1, 3), (5, 7)]
    score = score_record(alarms, [(2, 4), (7, 8)])
    assert (score.detected, score.reference, score.false_alarms) == (1, 2, 1)
    assert score.delays == (0,)
