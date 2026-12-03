import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from virtual_cells.evaluate import pooled_deltas  # noqa: E402


def fake_npz(conds, n, pred, truth, ctrl):
    return {"conditions": np.array(conds), "n_cells": np.array(n),
            "gene_ids": np.array(["g0", "g1"]), "pred_mean": np.array(pred, float),
            "truth_mean": np.array(truth, float), "ctrl_mean": np.array(ctrl, float)}


def test_two_labels_of_a_single_are_pooled_by_cell_count():
    z = fake_npz(["A+ctrl", "ctrl+A", "A+B"], [10, 30, 5],
                 pred=[[1, 2], [3, 4], [5, 6]], truth=[[2, 0], [6, 4], [1, 1]], ctrl=[1, 1])
    pred, truth, n = pooled_deltas(z)
    assert list(pred.index) == ["A+B", "A+ctrl"]
    # A: (10·1 + 30·3)/40 = 2.5 → Δ 1.5 ; (10·2 + 30·4)/40 = 3.5 → Δ 2.5
    np.testing.assert_allclose(pred.loc["A+ctrl"], [1.5, 2.5])
    np.testing.assert_allclose(truth.loc["A+ctrl"], [(10 * 2 + 30 * 6) / 40 - 1, (30 * 4) / 40 - 1])
    np.testing.assert_allclose(pred.loc["A+B"], [4, 5])
    assert n.to_dict() == {"A+B": 5, "A+ctrl": 40}


def test_control_among_predictions_is_refused():
    z = fake_npz(["ctrl"], [3], pred=[[0, 0]], truth=[[0, 0]], ctrl=[0, 0])
    with pytest.raises(AssertionError, match="control"):
        pooled_deltas(z)
