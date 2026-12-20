from dataclasses import dataclass

import numpy as np
from scipy.stats import rankdata


def binary_window_metrics(probabilities, labels, threshold=0.5):
    probabilities, labels = np.asarray(probabilities), np.asarray(labels)
    if (labels.ndim != 1 or labels.shape != probabilities.shape or not len(labels)
            or not np.isin(labels, [0, 1]).all() or not np.isfinite(probabilities).all()):
        raise ValueError("Expected aligned, non-empty vectors of finite scores and binary labels")
    positive = labels == 1
    predicted = probabilities >= threshold
    n_pos, n_pred = int(positive.sum()), int(predicted.sum())
    n_neg = len(labels) - n_pos
    tp = int((positive & predicted).sum())
    auc = (float(rankdata(probabilities)[positive].sum()) - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg) if n_pos and n_neg else None
    return {"accuracy": float(np.mean(positive == predicted)),
            "precision": tp / n_pred if n_pred else None,
            "f1": 2 * tp / (n_pred + n_pos) if n_pred + n_pos else None,
            "roc_auc": auc, "sensitivity": tp / n_pos if n_pos else None}


@dataclass(frozen=True)
class EventScore:
    detected: int
    reference: int
    false_alarms: int
    delays: tuple[int, ...]


def alarm_intervals(probabilities, threshold):
    events = []
    start = None
    for i, p in enumerate(probabilities):
        if p >= threshold and start is None:
            start = i
        elif p < threshold and start is not None:
            events.append((start, i))
            start = None
    if start is not None:
        events.append((start, len(probabilities)))
    return events


def score_record(alarms, seizures):
    def overlaps(a, b):
        return max(a[0], b[0]) < min(a[1], b[1])

    delays = []
    for interval in seizures:
        # Alarm is available at the END of the first classified 1 s window.
        onsets = [a[0] + 1 for a in alarms if overlaps(a, interval)]
        if onsets:
            delays.append(max(0, min(onsets) - interval[0]))
    false_alarms = sum(not any(overlaps(a, s) for s in seizures) for a in alarms)
    return EventScore(len(delays), len(seizures), false_alarms, tuple(delays))
