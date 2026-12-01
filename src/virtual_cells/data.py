"""Data helpers for the Norman et al. 2019 Perturb-seq dataset (GEARS version).

Conventions (see docs/02_methods_and_workflow.md):
- condition labels are ``ctrl``, ``A+ctrl`` (or ``ctrl+A``) for single
  perturbations and ``A+B`` for double perturbations;
- Δ (delta) = mean log-expression of a perturbation − mean log-expression of
  control cells, computed per gene on the log-normalised matrix ``adata.X``.
"""

from __future__ import annotations

import pickle
import shutil
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

CTRL = "ctrl"

# Harvard Dataverse files used by cell-gears 0.1.2 (gears/pertdata.py).
NORMAN_URL = "https://dataverse.harvard.edu/api/access/datafile/6154020"
GENE2GO_URL = "https://dataverse.harvard.edu/api/access/datafile/6153417"
ESSENTIAL_GENES_URL = "https://dataverse.harvard.edu/api/access/datafile/6934320"


# ---------------------------------------------------------------------------
# Condition labels
# ---------------------------------------------------------------------------
def parse_condition(condition: str) -> tuple[str, ...]:
    """Return the perturbed genes of a condition label, without ``ctrl``.

    >>> parse_condition("ctrl")
    ()
    >>> parse_condition("KLF1+ctrl")
    ('KLF1',)
    >>> parse_condition("AHR+FEV")
    ('AHR', 'FEV')
    """
    parts = condition.split("+")
    if any(p == "" for p in parts):
        raise ValueError(f"Malformed condition label: {condition!r}")
    return tuple(p for p in parts if p != CTRL)


def condition_class(condition: str) -> str:
    """Classify a condition label as ``'ctrl'``, ``'single'`` or ``'pair'``.

    Raises ``ValueError`` for anything else (e.g. three genes, ``ctrl+ctrl``
    written differently), so that unexpected labels are never silently mixed in.
    """
    parts = condition.split("+")
    genes = parse_condition(condition)
    if condition == CTRL:
        return "ctrl"
    if len(parts) == 2 and len(genes) == 1:
        return "single"
    if len(parts) == 2 and len(genes) == 2:
        return "pair"
    raise ValueError(f"Unexpected condition label: {condition!r}")


def canonical_condition(condition: str) -> str:
    """One label per perturbation: ``ctrl+A`` becomes ``A+ctrl``.

    Team decision 2026-11-29: ``A+ctrl`` and ``ctrl+A`` are the same perturbation
    (same gene activated), so their cells are pooled for Δ and DE genes, and both
    labels always go into the same split. Pair labels are returned unchanged
    (the EDA found no pair written in both orders); ``ctrl`` stays ``ctrl``.

    >>> canonical_condition("ctrl+KLF1")
    'KLF1+ctrl'
    >>> canonical_condition("AHR+FEV")
    'AHR+FEV'
    """
    if condition_class(condition) == "single":
        return f"{parse_condition(condition)[0]}+{CTRL}"
    return condition


# ---------------------------------------------------------------------------
# Group means and Δ
# ---------------------------------------------------------------------------
def group_means(X, labels) -> tuple[np.ndarray, np.ndarray]:
    """Mean of the rows of ``X`` for each label, without densifying ``X``.

    Returns ``(categories, means)`` where ``means`` has shape
    ``(n_categories, n_genes)``.
    """
    labels = pd.Categorical(np.asarray(labels))
    codes = labels.codes
    n_cells = X.shape[0]
    indicator = sp.csr_matrix(
        (np.ones(n_cells), (codes, np.arange(n_cells))),
        shape=(len(labels.categories), n_cells),
    )
    counts = np.asarray(indicator.sum(axis=1)).ravel()
    sums = indicator @ X
    sums = sums.toarray() if sp.issparse(sums) else np.asarray(sums)
    return np.asarray(labels.categories), sums / counts[:, None]


def compute_delta(adata, condition_key: str = "condition") -> pd.DataFrame:
    """Δ per perturbation: mean(perturbed cells) − mean(control cells).

    Returns a DataFrame (perturbations × genes) indexed by condition label,
    columns = ``adata.var_names``. The control row is not included.
    """
    cats, means = group_means(adata.X, adata.obs[condition_key].astype(str))
    if CTRL not in cats:
        raise ValueError("No control cells found")
    ctrl = means[list(cats).index(CTRL)]
    keep = cats != CTRL
    return pd.DataFrame(means[keep] - ctrl, index=cats[keep], columns=adata.var_names)


# ---------------------------------------------------------------------------
# Downloads (same files as cell-gears, without importing torch)
# ---------------------------------------------------------------------------
# Harvard Dataverse answers 403 to Python's default User-Agent ("Python-urllib/…",
# seen on 2026-12-01), so we send a generic one.
USER_AGENT = "virtual-cells-course-project/0.1"


def _download(url: str, dest: Path) -> Path:
    """Download ``url`` to ``dest`` unless it exists. A partial download is never left at ``dest``."""
    dest = Path(dest)
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f, length=1 << 20)
        tmp.replace(dest)
    return dest


def download_norman(data_dir) -> Path:
    """Download and unzip the GEARS Norman dataset; return the .h5ad path."""
    data_dir = Path(data_dir)
    h5ad = data_dir / "norman" / "perturb_processed.h5ad"
    if not h5ad.exists():
        zpath = _download(NORMAN_URL, data_dir / "norman.zip")
        with zipfile.ZipFile(zpath) as zf:
            zf.extractall(data_dir)
    return h5ad


def gears_perturbable_genes(data_dir) -> set[str]:
    """Genes GEARS can perturb (default GO graph), as in ``PertData.set_pert_genes``."""
    # Note: these pickles are the same files cell-gears downloads and unpickles
    # itself (official GEARS Dataverse). Unpickling can execute code, so only
    # point this function at those official files.
    data_dir = Path(data_dir)
    with open(_download(GENE2GO_URL, data_dir / "gene2go_all.pkl"), "rb") as f:
        gene2go = pickle.load(f)
    with open(_download(ESSENTIAL_GENES_URL, data_dir / "essential_all_data_pert_genes.pkl"), "rb") as f:
        essential = pickle.load(f)
    return {g for g in essential if g in gene2go}


def in_gears_go_graph(condition: str, pert_genes: set[str]) -> bool:
    """True if GEARS keeps this condition (all its genes are in the GO graph)."""
    return all(g in pert_genes for g in parse_condition(condition))
