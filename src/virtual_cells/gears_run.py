"""Train GEARS on one of our splits and save its test predictions.

One *run* = one (seed, fraction of training pairs). For each run:
- the split comes from ``results/splits/split_seed{seed}.json`` (Step 3), reduced
  to ``frac`` of the training pairs for the scaling experiment, keeping all training
  singles (``virtual_cells.split.scaling_subset``); validation and test never change;
- GEARS is trained from scratch with the default hyperparameters of cell-gears 0.1.2;
  GEARS builds its co-expression graph from the **training** cells of this run only.
  Its cache file is deleted first, and its name is made unique per run, because GEARS
  names it only by split / seed / gene-set size and would otherwise reuse another
  run's graph (leakage between runs);
- model selection is GEARS's own: the epoch with the lowest validation MSE on its
  top-20 DE genes;
- the test predictions (mean over the cells of each perturbation) are saved;
  GEARS's built-in test analysis is skipped (we compute our own metrics in Step 6).

A run is skipped if ``meta.json`` says it is done, so an interrupted session can be
restarted and continues where it stopped.
"""

from __future__ import annotations

import gc
import itertools
import json
import os
import pickle
import random
import resource
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from .data import CTRL
from .split import check_split, difficulty_groups, scaling_subset

GEARS_DEFAULTS = {"hidden_size": 64, "epochs": 20, "lr": 1e-3, "batch_size": 32, "test_batch_size": 128}


def run_id(seed: int, frac: float) -> str:
    return f"seed{seed}_frac{int(round(frac * 100)):03d}"


def set_seeds(seed: int) -> None:
    """Fix Python, NumPy and torch seeds. GPU kernels may still be slightly non-deterministic."""
    import torch

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def load_split(splits_dir, seed: int, frac: float) -> dict:
    """``{condition: 'train'|'val'|'test'}`` for this run (``ctrl`` in train)."""
    d = json.loads((Path(splits_dir) / f"split_seed{seed}.json").read_text())
    split = {c: s for s, cs in d["split"].items() for c in cs}
    split[CTRL] = "train"
    if frac < 1:
        split = scaling_subset(split, frac, seed)
    check_split(split)
    return split


def _compat_patches() -> None:
    """Make cell-gears 0.1.2 work with current pandas/scipy (no change in behaviour).

    GEARS indexes a scipy sparse matrix with a boolean pandas Series
    (``adata.X[adata.obs.condition == 'ctrl']`` in ``GEARS.__init__``); recent scipy
    calls ``.nonzero()`` on it, which pandas Series no longer have. We give Series
    that method (same result as on the NumPy array).
    """
    import pandas as pd

    if not hasattr(pd.Series, "nonzero"):
        pd.Series.nonzero = lambda self: np.asarray(self).nonzero()


def load_pert_data(data_dir):
    """GEARS ``PertData.load('norman')``.

    The first call builds ``norman/data_pyg/cell_graphs.pkl`` (3.6 GB, independent
    of the split) inside ``data_dir``; later calls only read it.
    Memory: the file stores the raw counts as a dense 1.8 GB layer that GEARS never
    uses; we drop it right after reading, before the cell graphs are loaded
    (peak RAM ~13.6 → ~9-10 GB, so it fits a free Colab runtime with 12.7 GB).
    """
    import gears.pertdata as gp
    from gears import PertData

    _compat_patches()
    original = gp.sc.read_h5ad

    def read_without_counts(*args, **kwargs):
        a = original(*args, **kwargs)
        a.layers.clear()
        return a

    gp.sc.read_h5ad = read_without_counts
    try:
        pert_data = PertData(str(data_dir))
        pert_data.load(data_name="norman")
    finally:
        gp.sc.read_h5ad = original
    return pert_data


TRAIN_EVAL_BATCHES = 100   # batches of 32 cells used for GEARS's per-epoch *training-set* score


@contextmanager
def _light_train_evaluation(train_loader, n_batches: int | None = None):
    """Score the training set on ``n_batches`` random batches instead of all of it.

    After every epoch ``GEARS.train()`` calls ``evaluate`` on the whole training set
    (~50,000 cells × 5,045 genes, predictions and truth kept in Python lists): ~4 GB
    on top of the data, which crashed a free Colab runtime (12.7 GB) in epoch 2.
    That training score is only printed; model selection uses the **validation**
    score, which is unchanged. The training itself is unchanged too: the shuffled
    loader draws the same random numbers whether it is read fully or not.
    """
    import gears.gears as gg

    n_batches = n_batches or TRAIN_EVAL_BATCHES
    original = gg.evaluate

    def evaluate(loader, *args, **kwargs):
        if loader is train_loader:
            loader = itertools.islice(loader, n_batches)
        return original(loader, *args, **kwargs)

    gg.evaluate = evaluate
    try:
        yield
    finally:
        gg.evaluate = original


def mean_predictions(loader, model, device):
    """Mean predicted and true expression per perturbation, summed batch by batch.

    Same computation as GEARS's ``evaluate`` (model in eval mode, no gradients,
    truth = ``batch.y``), but it keeps one running sum per perturbation instead of
    every cell's prediction, so memory does not grow with the number of test cells.
    """
    import torch

    model.eval()
    model.to(device)
    sums = {}
    with torch.no_grad():
        for batch in loader:
            batch.to(device)
            p = model(batch).cpu().double().numpy()
            t = batch.y.cpu().double().numpy()
            for i, c in enumerate(batch.pert):
                if c not in sums:
                    sums[c] = [np.zeros(p.shape[1]), np.zeros(p.shape[1]), 0]
                sums[c][0] += p[i]; sums[c][1] += t[i]; sums[c][2] += 1
    conds = sorted(sums)
    n = np.array([sums[c][2] for c in conds])
    pred = np.stack([sums[c][0] for c in conds]) / n[:, None]
    truth = np.stack([sums[c][1] for c in conds]) / n[:, None]
    return conds, pred, truth, n


_PREBUILT: set[Path] = set()   # co-expression files built in this session by build_coexpression


def coexpression_path(data_dir, seed: int, rid: str) -> Path:
    """Where GEARS caches the co-expression graph of a run (its own naming, made unique by ``rid``)."""
    return Path(data_dir) / "norman" / f"custom_{seed}_{rid}_0.4_20_co_expression_network.csv"


def build_coexpression(data_dir, splits_dir, seed: int, frac: float = 1.0) -> Path:
    """Build a run's co-expression graph **before** ``load_pert_data``, to save RAM.

    Inside ``GEARS.model_initialize`` the graph is built while the 8.4 GB of cell graphs
    are in memory, and the build needs ~3.2 GB more (peak 11.6 GB with the seed-1
    split): too much for a free Colab runtime. Here we call GEARS's own function
    (``gears.utils.get_coexpression_network_from_train``) with the same inputs:
    the expression matrix of the same file, this run's ``set2conditions``, threshold
    0.4, k = 20 (GEARS defaults), and the same file name. GEARS then finds the file
    and reads it instead of building it. The graph uses only the training cells of
    this run (training singles + control), as in GEARS.
    """
    import scanpy as sc
    from gears.utils import get_coexpression_network_from_train

    rid = run_id(seed, frac)
    split = load_split(splits_dir, seed, frac)
    set2conditions = {s: sorted(c for c, v in split.items() if v == s) for s in ("train", "val", "test")}
    path = coexpression_path(data_dir, seed, rid)
    path.unlink(missing_ok=True)
    adata = sc.read_h5ad(Path(data_dir) / "norman" / "perturb_processed.h5ad")
    adata.layers.clear()
    get_coexpression_network_from_train(adata, 0.4, 20, str(data_dir), "norman", "custom",
                                        seed, rid, set2conditions)
    del adata
    gc.collect()
    assert path.exists()
    _PREBUILT.add(path)
    print(f"[{rid}] co-expression graph built from this run's training cells -> {path.name}")
    return path


def peak_ram_gb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 2  # Linux: kB


def train_one_run(pert_data, splits_dir, out_dir, seed: int, frac: float = 1.0,
                  device: str = "cuda", epochs: int = GEARS_DEFAULTS["epochs"],
                  split_override: dict | None = None) -> dict:
    """Train one GEARS run and save ``predictions.npz``, ``model.pt``, ``meta.json`` in ``out_dir/run_id``.

    ``split_override`` replaces the split (used only by the smoke test).
    """
    import torch
    from gears import GEARS

    rid = run_id(seed, frac) if split_override is None else f"smoke_seed{seed}"
    run_dir = Path(out_dir) / rid
    meta_path = run_dir / "meta.json"
    if meta_path.exists() and json.loads(meta_path.read_text()).get("done"):
        print(f"[{rid}] already done, skipped")
        return json.loads(meta_path.read_text())
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    split = split_override or load_split(splits_dir, seed, frac)
    set2conditions = {s: sorted(c for c, v in split.items() if v == s) for s in ("train", "val", "test")}
    known = set(pert_data.adata.obs["condition"].astype(str).unique())
    missing = set(split) - known
    assert not missing, f"split labels not in GEARS's data: {sorted(missing)[:5]}"
    with open(run_dir / "split.pkl", "wb") as f:
        pickle.dump(set2conditions, f)

    pert_data.prepare_split(split="custom", split_dict_path=str(run_dir / "split.pkl"))
    # make GEARS's co-expression cache file unique to this run, and rebuild it
    pert_data.seed, pert_data.train_gene_set_size, pert_data.subgroup = seed, rid, None
    coexp = coexpression_path(pert_data.data_path, seed, rid)
    prebuilt = coexp in _PREBUILT          # built in this session by build_coexpression
    if not prebuilt:
        coexp.unlink(missing_ok=True)      # never reuse a file from another session

    set_seeds(seed)
    # note: cell-gears 0.1.2 ignores test_batch_size (its validation and test loaders use batch_size);
    # predictions are summed batch by batch, so the batch size does not change them
    pert_data.get_dataloader(batch_size=GEARS_DEFAULTS["batch_size"], test_batch_size=GEARS_DEFAULTS["test_batch_size"])
    model = GEARS(pert_data, device=device)
    model.model_initialize(hidden_size=GEARS_DEFAULTS["hidden_size"])
    assert coexp.exists(), "co-expression graph was not rebuilt for this run"

    # train without GEARS's own test analysis: hide the test loader during training
    test_loader = model.dataloader.pop("test_loader")
    gc.collect()
    t_train = time.time()
    with _light_train_evaluation(model.dataloader["train_loader"]):
        model.train(epochs=epochs, lr=GEARS_DEFAULTS["lr"])
    train_s = time.time() - t_train
    model.dataloader["test_loader"] = test_loader

    # test predictions: mean over the cells of each perturbation
    conds, pred_mean, truth_mean, n_cells = mean_predictions(test_loader, model.best_model, device)
    adata = pert_data.adata
    X = adata.X
    ctrl_mean = np.asarray(X[(adata.obs["condition"] == CTRL).values].mean(axis=0)).ravel()
    np.savez_compressed(
        run_dir / "predictions.npz",
        conditions=np.asarray(conds, dtype=str),
        pred_mean=pred_mean.astype(np.float32),
        truth_mean=truth_mean.astype(np.float32),
        n_cells=n_cells,
        ctrl_mean=ctrl_mean.astype(np.float32),
        gene_ids=np.asarray(adata.var_names, dtype=str), gene_names=np.asarray(adata.var["gene_name"], dtype=str),
    )
    torch.save(model.best_model.state_dict(), run_dir / "model.pt")

    meta = {
        "run_id": rid, "seed": seed, "frac": frac, "epochs": epochs, **{k: v for k, v in GEARS_DEFAULTS.items() if k != "epochs"},
        "n_train_labels": len(set2conditions["train"]) - 1, "n_val_labels": len(set2conditions["val"]),
        "n_test_labels": len(set2conditions["test"]),
        "test_groups": difficulty_groups(split, "test"),
        "device": device,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "train_seconds": round(train_s), "total_seconds": round(time.time() - t0),
        "peak_ram_gb": round(peak_ram_gb(), 1), "coexpression_prebuilt": prebuilt,
        "torch": torch.__version__, "code_commit": os.environ.get("VC_CODE_COMMIT"),
        "done": True,
    }
    meta_path.write_text(json.dumps(meta, indent=1))
    print(f"[{rid}] done in {meta['total_seconds']} s (training {meta['train_seconds']} s), peak RAM {meta['peak_ram_gb']} GB")
    return meta
