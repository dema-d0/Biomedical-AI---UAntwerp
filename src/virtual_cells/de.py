"""Differentially expressed (DE) genes: Wilcoxon rank-sum test, each perturbation vs control.

These lists are **evaluation labels** (gene groups strong / weak / non-responsive,
% correct sign, Jaccard). They are never used as training inputs. Each
perturbation's test uses only its own cells and the control cells.
See docs1/02_methods_and_workflow.md §7.
"""

from __future__ import annotations

import pandas as pd

from .data import CTRL

DE_COLUMNS = ["condition", "gene_id", "scores", "logfoldchanges", "pvals", "pvals_adj", "rank"]


def wilcoxon_de(adata, groupby: str = "condition", reference: str = CTRL) -> pd.DataFrame:
    """Wilcoxon DE for every group of ``adata.obs[groupby]`` against ``reference``.

    Uses scanpy ``rank_genes_groups(method='wilcoxon')`` on the log-normalised
    ``adata.X``, all genes, ranked by |score|, Benjamini–Hochberg adjusted p-values.
    ``adata`` is not modified.

    Returns a long DataFrame with columns ``DE_COLUMNS``; ``rank`` = 1 is the most
    significant gene of that group. The top-20 DE genes of a perturbation are
    the rows with ``rank <= 20``.
    """
    import scanpy as sc  # imported here so the rest of the package does not need scanpy

    labels = adata.obs[groupby].astype(str)
    if reference not in set(labels):
        raise ValueError(f"No {reference!r} cells in obs[{groupby!r}]")
    tmp = sc.AnnData(X=adata.X, obs=pd.DataFrame({"group": labels.values}, index=adata.obs_names),
                     var=pd.DataFrame(index=adata.var_names))
    tmp.obs["group"] = tmp.obs["group"].astype("category")
    sc.tl.rank_genes_groups(tmp, groupby="group", reference=reference, method="wilcoxon",
                            n_genes=tmp.n_vars, rankby_abs=True, use_raw=False, key_added="de")
    de = sc.get.rank_genes_groups_df(tmp, group=None, key="de")
    if "group" not in de.columns:  # scanpy omits the column when there is only one group
        de.insert(0, "group", [g for g in tmp.obs["group"].cat.categories if g != reference][0])
    de = de.rename(columns={"group": "condition", "names": "gene_id"})
    de["condition"] = de["condition"].astype(str)
    de["rank"] = de.groupby("condition").cumcount() + 1
    return de[DE_COLUMNS].reset_index(drop=True)
