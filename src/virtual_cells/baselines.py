"""Simple baselines, predicting Δ for the test perturbations from the training ones.

Δ = mean log-expression (perturbed) − mean log-expression (control), per gene,
on pooled labels (``A+ctrl`` and ``ctrl+A`` are one perturbation).
See docs/02_methods_and_workflow.md §6.

| baseline        | prediction for a test perturbation         | defined for      |
|-----------------|--------------------------------------------|------------------|
| no_change       | Δ = 0                                      | all              |
| perturbed_mean  | mean Δ over all training perturbations     | all              |
| matching_mean   | A+B → (Δ_A + Δ_B) / 2, training singles    | pair_0_unseen    |
| additive        | A+B → Δ_A + Δ_B, training singles          | pair_0_unseen    |

The functions only receive the Δ of **training** perturbations; test Δ is never
an input (an ``assert`` checks that train and test labels are disjoint).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import CTRL, canonical_condition, condition_class, parse_condition

BASELINES = ["no_change", "perturbed_mean", "matching_mean", "additive"]


def pooled_split(split: dict) -> dict:
    """``{pooled perturbation: split}`` (``ctrl`` dropped). Both labels of a single share a split."""
    out = {}
    for c, s in split.items():
        if c == CTRL:
            continue
        p = canonical_condition(c)
        assert out.get(p, s) == s, f"{p}: its labels are in different splits"
        out[p] = s
    return out


def pooled_groups(groups: dict) -> dict:
    """Difficulty groups (``split.difficulty_groups``) keyed by pooled perturbation."""
    out = {}
    for c, g in groups.items():
        p = canonical_condition(c)
        assert out.get(p, g) == g
        out[p] = g
    return out


def predict_baselines(delta_train: pd.DataFrame, test_groups: dict) -> dict[str, pd.DataFrame]:
    """Predictions of every baseline for the test perturbations.

    ``delta_train``: Δ of the training perturbations (pooled labels × genes).
    ``test_groups``: ``{pooled test perturbation: difficulty group}``.
    Returns ``{baseline: DataFrame (test perturbations × genes)}``; matching mean and
    additive only have rows for the ``pair_0_unseen`` perturbations.
    """
    test = sorted(test_groups)
    assert not set(test) & set(delta_train.index), "test perturbations given as training data"
    assert CTRL not in delta_train.index
    genes = delta_train.columns
    zeros = np.zeros((len(test), len(genes)))
    mean = delta_train.to_numpy().mean(axis=0)
    out = {"no_change": pd.DataFrame(zeros, index=test, columns=genes),
           "perturbed_mean": pd.DataFrame(np.tile(mean, (len(test), 1)), index=test, columns=genes)}

    pairs = [c for c in test if test_groups[c] == "pair_0_unseen"]
    single = {parse_condition(c)[0]: c for c in delta_train.index if condition_class(c) == "single"}
    sums = []
    for c in pairs:
        a, b = parse_condition(c)
        assert a in single and b in single, f"{c}: a single is missing from training"
        sums.append(delta_train.loc[single[a]].to_numpy() + delta_train.loc[single[b]].to_numpy())
    sums = np.array(sums).reshape(len(pairs), len(genes))
    out["additive"] = pd.DataFrame(sums, index=pairs, columns=genes)
    out["matching_mean"] = pd.DataFrame(sums / 2, index=pairs, columns=genes)
    return out
