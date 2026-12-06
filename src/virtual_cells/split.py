"""Train / validation / test split by perturbation, and leakage checks.

The split itself is GEARS's own 'simulation' split (``gears.data_utils.DataSplitter``,
the code behind ``PertData.prepare_split(split='simulation')``), run on the list of
condition labels. It depends only on the set of labels and the seed, not on the
cells, so it does not need ``PertData.load`` (~10.5 GB RAM).

Difficulty groups are **recomputed by us** from the final training set
(``difficulty_groups``) instead of using GEARS's labels: GEARS assigns its test
groups before it moves ~10 % of the training genes to validation, so a gene that
GEARS calls "seen" can be absent from training. See docs/02_methods_and_workflow.md §4.

Naming: GEARS's ``combo_seenK`` = K genes seen; our ``pair_N_unseen`` = N genes unseen
(``combo_seen2`` ≈ ``pair_0_unseen``).
"""

from __future__ import annotations

from collections import defaultdict

import pandas as pd

from .data import CTRL, canonical_condition, condition_class, parse_condition

SPLITS = ("train", "val", "test")
GEARS_TO_OURS = {
    "combo_seen2": "pair_0_unseen",
    "combo_seen1": "pair_1_unseen",
    "combo_seen0": "pair_2_unseen",
    "unseen_single": "single_unseen",
}
GROUP_ORDER = ["pair_0_unseen", "pair_1_unseen", "pair_2_unseen", "single_unseen"]


def gears_simulation_split(conditions, seed: int, train_gene_set_size: float = 0.75,
                           combo_seen2_train_frac: float = 0.75):
    """Run GEARS's 'simulation' split on a list of condition labels.

    Parameters are the defaults of ``PertData.prepare_split`` in cell-gears 0.1.2.
    Returns ``(split, subgroups)``: ``split`` maps every condition (``ctrl`` included,
    always ``train``) to ``'train' | 'val' | 'test'``; ``subgroups`` is GEARS's
    ``{'test_subgroup': {...}, 'val_subgroup': {...}}`` with GEARS's group names.
    """
    import anndata as ad
    from gears.data_utils import DataSplitter

    conds = sorted(set(map(str, conditions)) | {CTRL})
    tmp = ad.AnnData(obs=pd.DataFrame({"condition": conds}, index=[str(i) for i in range(len(conds))]))
    tmp, subgroups = DataSplitter(tmp, split_type="simulation").split_data(
        train_gene_set_size=train_gene_set_size, combo_seen2_train_frac=combo_seen2_train_frac, seed=seed)
    split = dict(zip(tmp.obs["condition"], tmp.obs["split"]))
    subgroups = {k: {g: sorted(map(str, v)) for g, v in d.items()} for k, d in subgroups.items()}
    return split, subgroups


def train_genes(split: dict) -> set[str]:
    """Genes perturbed in at least one training condition."""
    return {g for c, s in split.items() if s == "train" for g in parse_condition(c)}


def train_single_genes(split: dict) -> set[str]:
    """Genes whose single perturbation is in training."""
    return {parse_condition(c)[0] for c, s in split.items()
            if s == "train" and c != CTRL and condition_class(c) == "single"}


def difficulty_groups(split: dict, which: str = "test") -> dict:
    """Group of every ``which``-split condition, recomputed from the training set.

    A gene counts as **seen** if its single perturbation is in training.
    ``pair_N_unseen``: a pair with N of its 2 genes unseen.
    ``single_unseen`` / ``single_seen``: a single gene unseen / seen.
    On GEARS's full splits this equals "perturbed in any training condition"
    (every training gene has its single in training); in the scaling subsets a gene
    can appear in training only inside a pair, and then it counts as unseen.
    """
    seen = train_single_genes(split)
    out = {}
    for c, s in split.items():
        if s != which:
            continue
        genes = parse_condition(c)
        n_unseen = sum(g not in seen for g in genes)
        if len(genes) == 1:
            out[c] = "single_unseen" if n_unseen else "single_seen"
        else:
            out[c] = f"pair_{n_unseen}_unseen"
    return out


def check_split(split: dict, obs_conditions=None) -> None:
    """Leakage checks (``AssertionError`` if any fails).

    1. every label is in exactly one of train / val / test, and ``ctrl`` is in train;
    2. the two labels of one perturbation (``A+ctrl`` / ``ctrl+A``) are in the same split,
       so no gene set is in more than one split;
    3. no single gene of val or test is perturbed alone in training
       (val/test singles are unseen genes);
    4. every pair in the 0-unseen test group has both its singles in training
       (needed by the matching-mean and additive baselines);
    5. if ``obs_conditions`` (one label per cell) is given: every cell gets exactly one split.
    """
    assert set(split.values()) <= set(SPLITS), set(split.values())
    assert split.get(CTRL) == "train", "ctrl must be in train"

    by_geneset = defaultdict(set)
    for c, s in split.items():
        if c != CTRL:
            by_geneset[frozenset(parse_condition(c))].add(s)
    multi = {tuple(sorted(k)): v for k, v in by_geneset.items() if len(v) > 1}
    assert not multi, f"gene sets in more than one split: {multi}"

    seen = train_genes(split)
    for c, s in split.items():
        if s in ("val", "test") and condition_class(c) == "single":
            assert parse_condition(c)[0] not in seen, f"{c} is in {s} but its gene is perturbed in train"

    train_singles = train_single_genes(split)
    for c, g in difficulty_groups(split, "test").items():
        if g == "pair_0_unseen":
            assert set(parse_condition(c)) <= train_singles, f"{c}: a single is missing from train"

    if obs_conditions is not None:
        mapped = pd.Series(obs_conditions).astype(str).map(split)
        assert mapped.notna().all(), "some cells have a label that is not in the split"


def group_table(split: dict, subgroups: dict, which: str = "test") -> pd.DataFrame:
    """One row per ``which``-split condition: pooled label, our group, GEARS's group."""
    ours = difficulty_groups(split, which)
    gears = {c: GEARS_TO_OURS.get(g, g) for g, cs in subgroups[f"{which}_subgroup"].items() for c in cs}
    rows = [{"condition": c, "pooled": canonical_condition(c), "group": ours[c],
             "gears_group": gears.get(c)} for c in sorted(ours)]
    return pd.DataFrame(rows)


def scaling_subset(split: dict, frac: float, seed: int) -> dict:
    """Scaling experiment: keep all training singles and a fraction of the training **pairs**.

    Team decision 2026-12-02 (option c, docs/01_agent_development_log.md Step 4): sampling all
    training perturbations would also remove singles, and test pairs would move from
    "0 unseen" to "1/2 unseen" (the 0-unseen group empties at 25 %). Keeping every
    training single keeps the difficulty groups identical across fractions, so only
    the number of training combinations changes.

    Pairs are sampled with one fixed random order per seed, so the subsets are nested
    (25 % ⊂ 50 % ⊂ 100 %). ``ctrl``, validation and test are unchanged. All cells of
    a kept perturbation are kept. Removed training pairs are dropped from the split.
    """
    import numpy as np

    if not 0 < frac <= 1:
        raise ValueError("frac must be in (0, 1]")
    pairs = sorted({c for c, s in split.items() if s == "train" and c != CTRL and condition_class(c) == "pair"})
    order = np.random.default_rng(seed).permutation(len(pairs))
    keep = {pairs[i] for i in order[:int(round(frac * len(pairs)))]}
    return {c: s for c, s in split.items()
            if s != "train" or c == CTRL or condition_class(c) == "single" or c in keep}
