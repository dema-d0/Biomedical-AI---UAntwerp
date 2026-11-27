import sys
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
import pytest
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from virtual_cells.data import (  # noqa: E402
    compute_delta,
    condition_class,
    group_means,
    in_gears_go_graph,
    parse_condition,
)


@pytest.mark.parametrize(
    "label, genes, cls",
    [
        ("ctrl", (), "ctrl"),
        ("KLF1+ctrl", ("KLF1",), "single"),
        ("ctrl+KLF1", ("KLF1",), "single"),
        ("AHR+FEV", ("AHR", "FEV"), "pair"),
    ],
)
def test_parse_and_classify(label, genes, cls):
    assert parse_condition(label) == genes
    assert condition_class(label) == cls


@pytest.mark.parametrize("label", ["A+B+C", "ctrl+ctrl", "A", "A+", "+B"])
def test_unexpected_labels_raise(label):
    with pytest.raises(ValueError):
        condition_class(label)


def _toy_adata(sparse=True):
    # 2 ctrl cells, 2 cells of A+ctrl, 1 cell of A+B; 3 genes
    X = np.array(
        [
            [1.0, 0.0, 2.0],
            [3.0, 0.0, 2.0],  # ctrl mean = [2, 0, 2]
            [4.0, 1.0, 2.0],
            [4.0, 3.0, 2.0],  # A+ctrl mean = [4, 2, 2]
            [0.0, 0.0, 5.0],  # A+B mean = [0, 0, 5]
        ]
    )
    obs = pd.DataFrame({"condition": ["ctrl", "ctrl", "A+ctrl", "A+ctrl", "A+B"]})
    obs.index = obs.index.astype(str)
    var = pd.DataFrame(index=["g1", "g2", "g3"])
    return ad.AnnData(X=sp.csr_matrix(X) if sparse else X, obs=obs, var=var)


@pytest.mark.parametrize("sparse", [True, False])
def test_group_means(sparse):
    a = _toy_adata(sparse)
    cats, means = group_means(a.X, a.obs["condition"])
    m = dict(zip(cats, means))
    np.testing.assert_allclose(m["ctrl"], [2, 0, 2])
    np.testing.assert_allclose(m["A+ctrl"], [4, 2, 2])


def test_compute_delta():
    d = compute_delta(_toy_adata())
    assert "ctrl" not in d.index
    np.testing.assert_allclose(d.loc["A+ctrl"].values, [2, 2, 0])
    np.testing.assert_allclose(d.loc["A+B"].values, [-2, 0, 3])
    assert list(d.columns) == ["g1", "g2", "g3"]


def test_compute_delta_needs_ctrl():
    a = _toy_adata()
    a = a[a.obs["condition"] != "ctrl"].copy()
    with pytest.raises(ValueError):
        compute_delta(a)


def test_in_gears_go_graph():
    genes = {"A", "B"}
    assert in_gears_go_graph("ctrl", genes)
    assert in_gears_go_graph("A+ctrl", genes)
    assert in_gears_go_graph("A+B", genes)
    assert not in_gears_go_graph("A+C", genes)
