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


def bootstrap_advantage(diffs: pd.DataFrame, groups, n_boot: int = 10_000, seed: int = 0,
                        level: float = 0.95) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bootstrap confidence intervals of GEARS's paired advantage per difficulty group.

    ``diffs`` has one row per (seed, test perturbation) with columns ``seed``, ``group`` and
    ``diff`` (GEARS vs reference on that perturbation, > 0 = GEARS better).

    The advantage of a group is the mean over seeds of the mean ``diff`` over its perturbations
    (the number in ``advantage_by_group.csv``). In each bootstrap replicate the perturbations
    are resampled with replacement, separately for each seed and group, and the advantage is
    recomputed. This measures how much the result depends on **which test perturbations** were
    drawn; the 3 trained models are kept fixed (the s.d. over seeds summarises the variation between
    seeds, including both the split and the trained model).

    Returns (per group: estimate, CI, share of replicates > 0) and (for each pair of groups
    a, b: advantage(a) − advantage(b), CI, share of replicates > 0).
    """
    rng = np.random.default_rng(seed)
    groups = list(groups)
    boot = {}
    for g in groups:
        per_seed = []
        for s, d in diffs[diffs.group == g].groupby("seed"):
            x = d["diff"].to_numpy(float)
            idx = rng.integers(0, len(x), size=(n_boot, len(x)))
            per_seed.append(x[idx].mean(axis=1))
        boot[g] = np.mean(per_seed, axis=0)
    est = diffs.groupby(["group", "seed"])["diff"].mean().groupby("group").mean()
    lo, hi = (1 - level) / 2, 1 - (1 - level) / 2

    def row(name, point, b):
        return {"comparison": name, "estimate": point, "ci_low": np.quantile(b, lo),
                "ci_high": np.quantile(b, hi), "share_boot_gt0": (b > 0).mean()}

    per_group = pd.DataFrame([row(g, est[g], boot[g]) for g in groups]).rename(columns={"comparison": "group"})
    between = pd.DataFrame([row(f"{a} − {b}", est[a] - est[b], boot[a] - boot[b])
                            for i, a in enumerate(groups) for b in groups[i + 1:]])
    return per_group, between
