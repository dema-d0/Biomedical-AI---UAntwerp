"""Metrics on Δ for one perturbation (used for the baselines and for GEARS).

See docs/02_methods_and_workflow.md §7. All metrics compare predicted and true Δ,
never raw expression.

Gene groups of a perturbation, from its Wilcoxon DE list (pooled labels):
- strong = its top-20 DE genes (``rank <= 20``, ranked by |Wilcoxon score|);
- weak = the other genes with adjusted p < 0.05;
- non_responsive = all the other genes.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TOP_K = 20
ALPHA = 0.05
GENE_GROUPS = ["all", "strong", "weak", "non_responsive"]


def gene_groups(de_one: pd.DataFrame, genes) -> dict[str, np.ndarray]:
    """Boolean masks over ``genes`` for each gene group of one perturbation.

    ``de_one``: the rows of the DE table for this perturbation
    (columns ``gene_id``, ``pvals_adj``, ``rank``).
    """
    genes = pd.Index(genes)
    rank = de_one.set_index("gene_id")["rank"].reindex(genes)
    padj = de_one.set_index("gene_id")["pvals_adj"].reindex(genes)
    assert rank.notna().all(), "DE table does not cover all genes"
    strong = (rank <= TOP_K).to_numpy()
    weak = ((padj < ALPHA) & (rank > TOP_K)).to_numpy()
    return {"all": np.ones(len(genes), bool), "strong": strong, "weak": weak,
            "non_responsive": ~(strong | weak)}


def _pearson(x, y) -> float:
    if len(x) < 2 or np.std(x) == 0 or np.std(y) == 0:
        return float("nan")          # undefined (e.g. the no-change baseline predicts a constant)
    return float(np.corrcoef(x, y)[0, 1])


def perturbation_metrics(pred, truth, masks: dict[str, np.ndarray]) -> dict:
    """All metrics for one perturbation.

    ``pred``, ``truth``: Δ vectors over the same genes. ``masks`` from ``gene_groups``.
    - ``mse_<group>``, ``pearson_<group>`` for each gene group (NaN if the group is empty);
    - ``sign_top20``: fraction of the strong genes where sign(predicted Δ) = sign(true Δ)
      (a prediction of exactly 0 counts as wrong);
    - ``jaccard_top20``: Jaccard between the 20 genes with the largest |predicted Δ|
      and the strong genes; 0 when the prediction is all zeros (no top-20 exists).
    """
    pred, truth = np.asarray(pred, float), np.asarray(truth, float)
    assert pred.shape == truth.shape
    out = {}
    for g, m in masks.items():
        out[f"n_{g}"] = int(m.sum())
        out[f"mse_{g}"] = float(np.mean((pred[m] - truth[m]) ** 2)) if m.any() else float("nan")
        out[f"pearson_{g}"] = _pearson(pred[m], truth[m])
    strong = masks["strong"]
    out["sign_top20"] = float(np.mean(np.sign(pred[strong]) == np.sign(truth[strong])))
    if np.all(pred == 0):
        out["jaccard_top20"] = 0.0
    else:
        top_pred = set(np.argsort(-np.abs(pred), kind="stable")[:TOP_K])
        top_true = set(np.flatnonzero(strong))
        out["jaccard_top20"] = len(top_pred & top_true) / len(top_pred | top_true)
    return out
