import sys
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("scanpy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from virtual_cells.de import DE_COLUMNS, wilcoxon_de  # noqa: E402


def _toy(n=40, seed=0):
    """ctrl and two perturbations; gene g0 is strongly up in P1, g1 strongly down in P2."""
    rng = np.random.default_rng(seed)
    X = rng.normal(1.0, 0.1, size=(3 * n, 5)).clip(0)
    X[n:2 * n, 0] += 2.0   # P1: g0 up
    X[2 * n:, 1] -= 0.9    # P2: g1 down
    obs = pd.DataFrame({"condition": ["ctrl"] * n + ["P1+ctrl"] * n + ["P2+ctrl"] * n},
                       index=[f"c{i}" for i in range(3 * n)])
    return ad.AnnData(X=X, obs=obs, var=pd.DataFrame(index=[f"g{i}" for i in range(5)]))


def test_wilcoxon_de_finds_planted_genes():
    a = _toy()
    de = wilcoxon_de(a)
    assert list(de.columns) == DE_COLUMNS
    assert set(de.condition) == {"P1+ctrl", "P2+ctrl"}           # ctrl is the reference, not a group
    assert (de.groupby("condition").size() == 5).all()           # every gene ranked once
    top = de[de["rank"] == 1].set_index("condition")
    assert top.loc["P1+ctrl", "gene_id"] == "g0" and top.loc["P1+ctrl", "scores"] > 0
    assert top.loc["P2+ctrl", "gene_id"] == "g1" and top.loc["P2+ctrl", "scores"] < 0
    assert top.pvals_adj.max() < 0.05


def test_wilcoxon_de_does_not_modify_adata():
    a = _toy()
    uns_before = set(a.uns.keys())
    wilcoxon_de(a)
    assert set(a.uns.keys()) == uns_before


def test_wilcoxon_de_needs_reference():
    a = _toy()
    a = a[a.obs.condition != "ctrl"].copy()
    with pytest.raises(ValueError):
        wilcoxon_de(a)
