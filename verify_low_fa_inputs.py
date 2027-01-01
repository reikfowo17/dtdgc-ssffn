"""Recreate every cached second-stage model while denying held-out labels."""
import hashlib
import itertools
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

import nested_b4 as base

PROOF = Path("runs/low-fa-refits.json")


def check():
    groups = base.assignments()
    source = base.manifest()
    inputs = json.loads((base.OUT / "inputs.json").read_text())
    design = json.loads((base.OUT / "design.json").read_text())
    if (groups != inputs["groups"] or source != inputs["source"]
            or base.code_hashes() != design["hashes"]):
        raise ValueError("Changed experiment inputs")
    results = []
    for size in (1, 2):
        for omit in itertools.combinations(range(base.FOLDS), size):
            folder = base.OUT / ("omit-" + "-".join(map(str, omit)))
            roster = json.loads((folder/"roster.json").read_text())
            held = sorted(c for c, g in groups.items() if g in omit)
            fit = [c for c in groups if c not in held]
            if (set(map(base.subject, held)) & set(map(base.subject, fit))
                    or roster != dict(excluded=list(omit), training=fit, predicted=held)):
                raise ValueError("Invalid subject exclusions")
            allowed = base.files_for(source, fit)
            visited = set()
            labels = base.labels

            def guard(name):
                if name not in allowed:
                    raise PermissionError(name)
                visited.add(name)
                return labels(name)

            digest = hashlib.sha256()
            with patch.object(base, "labels", guard):
                models = base.fit_models(*base.training_rows(allowed))
                files = base.files_for(source, held)
                for name in files:
                    actual = base.predict(models, base.matrix(name))
                    np.testing.assert_array_equal(actual, np.load(folder/(name+".npy")))
                    digest.update(name.encode())
                    digest.update(actual.tobytes())
            if visited != set(allowed):
                raise ValueError("Incomplete training set")
            row = dict(excluded=list(omit), training_files=len(allowed),
                       held_files=len(files), sha256=digest.hexdigest())
            results.append(row)
            print(row, flush=True)
    base.atomic(PROOF, results)


if __name__ == "__main__":
    check()
