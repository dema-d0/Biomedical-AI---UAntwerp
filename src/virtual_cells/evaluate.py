"""Step 6: GEARS predictions as Δ on pooled labels, ready for ``metrics.py``.

A GEARS run (``results/gears/<run>/predictions.npz``, written by ``gears_run.train_one_run``)
stores, for each test **label**, the mean predicted and the mean true log-expression over
the cells of that label, the number of cells, and the mean of the control cells.

Here we turn them into the same quantity the baselines predict:
- Δ = mean(perturbed) − mean(control), per gene;
- on pooled labels: ``A+ctrl`` and ``ctrl+A`` are one perturbation, so their two means are
  combined weighted by their number of cells (= the mean over all their cells, exactly as
  ``data.compute_delta`` does for the truth).

See docs/02_methods_and_workflow.md §7.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .data import canonical_condition

RUN_FILES = ("meta.json", "predictions.npz")      # what we keep in results/gears/<run>/


def pooled_deltas(npz) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Predicted Δ, true Δ (pooled perturbations × genes) and cells per pooled perturbation.

    ``npz``: a loaded ``predictions.npz`` (or any mapping with the same keys).
    """
    conds = [str(c) for c in npz["conditions"]]
    n = np.asarray(npz["n_cells"], float)
    genes = pd.Index(np.asarray(npz["gene_ids"], dtype=str))
    pooled = [canonical_condition(c) for c in conds]
    assert "ctrl" not in pooled, "control cells among the test predictions"

    def pool(means):
        df = pd.DataFrame(np.asarray(means, float) * n[:, None], columns=genes)
        return df.groupby(pooled).sum().div(pd.Series(n).groupby(pooled).sum(), axis=0)

    ctrl = np.asarray(npz["ctrl_mean"], float)
    pred = pool(npz["pred_mean"]) - ctrl
    truth = pool(npz["truth_mean"]) - ctrl
    n_cells = pd.Series(n).groupby(pooled).sum().astype(int)
    return pred, truth, n_cells


def load_run(run_dir) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.Series]:
    """``meta``, predicted Δ, true Δ and cell counts of one GEARS run folder."""
    run_dir = Path(run_dir)
    meta = json.loads((run_dir / "meta.json").read_text())
    assert meta.get("done"), f"{run_dir.name}: run not finished"
    with np.load(run_dir / "predictions.npz") as z:
        pred, truth, n_cells = pooled_deltas(z)
    return meta, pred, truth, n_cells
