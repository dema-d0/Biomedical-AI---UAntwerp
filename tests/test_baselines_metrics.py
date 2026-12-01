import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from virtual_cells.baselines import pooled_groups, pooled_split, predict_baselines  # noqa: E402
from virtual_cells.metrics import gene_groups, perturbation_metrics  # noqa: E402

GENES = [f"g{i}" for i in range(30)]


def delta(rows: dict) -> pd.DataFrame:
    return pd.DataFrame(rows, index=GENES).T


def test_pooling_merges_the_two_labels_of_a_single():
    split = {"ctrl": "train", "A+ctrl": "train", "ctrl+A": "train", "B+ctrl": "test", "A+B": "test"}
    assert pooled_split(split) == {"A+ctrl": "train", "B+ctrl": "test", "A+B": "test"}
    assert pooled_groups({"ctrl+B": "single_unseen", "B+ctrl": "single_unseen"}) == {"B+ctrl": "single_unseen"}


def test_baselines_by_hand():
    a, b, c = np.arange(30.0), np.ones(30), -np.arange(30.0)
    train = delta({"A+ctrl": a, "B+ctrl": b, "C+D": c})
    groups = {"A+B": "pair_0_unseen", "A+E": "pair_1_unseen", "E+ctrl": "single_unseen"}
    p = predict_baselines(train, groups)
    assert (p["no_change"].to_numpy() == 0).all()
    np.testing.assert_allclose(p["perturbed_mean"].loc["E+ctrl"], (a + b + c) / 3)
    np.testing.assert_allclose(p["additive"].loc["A+B"], a + b)
    np.testing.assert_allclose(p["matching_mean"].loc["A+B"], (a + b) / 2)
    assert list(p["additive"].index) == ["A+B"]          # only defined for 0-unseen pairs


def test_baselines_refuse_test_data_as_training():
    train = delta({"A+ctrl": np.ones(30)})
    with pytest.raises(AssertionError, match="test perturbations"):
        predict_baselines(train, {"A+ctrl": "single_seen"})


def test_gene_groups_and_metrics():
    # DE table: g0..g19 are the top-20; g20..g24 also significant (weak); the rest not
    de = pd.DataFrame({"gene_id": GENES, "rank": np.arange(1, 31),
                       "pvals_adj": [1e-5] * 25 + [0.5] * 5})
    m = gene_groups(de, GENES)
    assert m["strong"].sum() == 20 and m["weak"].sum() == 5 and m["non_responsive"].sum() == 5
    truth = np.r_[np.full(20, 2.0), np.full(5, -0.5), np.zeros(5)]
    truth[:10] *= -1
    perfect = perturbation_metrics(truth, truth, m)
    assert perfect["mse_all"] == 0 and perfect["pearson_strong"] == pytest.approx(1)
    assert perfect["sign_top20"] == 1 and perfect["jaccard_top20"] == 1
    zero = perturbation_metrics(np.zeros(30), truth, m)
    assert zero["sign_top20"] == 0 and zero["jaccard_top20"] == 0 and np.isnan(zero["pearson_all"])
    assert zero["mse_strong"] == pytest.approx(4.0)
    # flipped sign on half of the top-20, top-20 by |pred| still the same genes
    half = truth.copy(); half[:10] *= -1
    r = perturbation_metrics(half, truth, m)
    assert r["sign_top20"] == 0.5 and r["jaccard_top20"] == 1
