import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from virtual_cells.split import (  # noqa: E402
    check_split,
    difficulty_groups,
    gears_simulation_split,
    scaling_subset,
    train_genes,
)

# A small toy dataset: genes A..H, singles (some under both label orders) and pairs.
SINGLES = ["A+ctrl", "ctrl+A", "B+ctrl", "C+ctrl", "ctrl+C", "D+ctrl", "E+ctrl", "F+ctrl", "G+ctrl", "H+ctrl"]
PAIRS = ["A+B", "A+C", "B+D", "C+E", "D+F", "E+G", "F+H", "A+H", "B+G", "C+F", "D+E", "G+H"]


def toy_split():
    return {"ctrl": "train",
            "A+ctrl": "train", "ctrl+A": "train", "B+ctrl": "train", "C+ctrl": "train", "ctrl+C": "train",
            "D+ctrl": "val", "E+ctrl": "test",
            "A+B": "train", "A+C": "test", "B+D": "test", "D+E": "test"}


def test_difficulty_groups_from_training_set():
    groups = difficulty_groups(toy_split(), "test")
    assert groups == {"A+C": "pair_0_unseen", "B+D": "pair_1_unseen",
                      "D+E": "pair_2_unseen", "E+ctrl": "single_unseen"}
    assert train_genes(toy_split()) == {"A", "B", "C"}


def test_check_split_passes_on_valid_split():
    check_split(toy_split(), obs_conditions=["ctrl", "A+ctrl", "A+C", "A+C"])


@pytest.mark.parametrize("change, message", [
    ({"ctrl+A": "test"}, "more than one split"),        # the two labels of A split apart
    ({"ctrl": "val"}, "ctrl must be in train"),
    ({"E+ctrl": "val", "A+B": "nope"}, None),           # unknown split name
    ({"E+ctrl": "train", "ctrl+E": "test"}, "more than one split"),
])
def test_check_split_catches_leakage(change, message):
    split = {**toy_split(), **change}
    with pytest.raises(AssertionError, match=message):
        check_split(split)


def test_check_split_catches_unknown_cell_label():
    with pytest.raises(AssertionError, match="not in the split"):
        check_split(toy_split(), obs_conditions=["A+ctrl", "Z+ctrl"])


def test_gene_seen_only_in_a_training_pair_counts_as_unseen():
    # A and C are in training only through pairs, not as singles -> A+C has 2 unseen genes
    split = {"ctrl": "train", "A+X": "train", "C+X": "train", "X+ctrl": "train", "A+C": "test"}
    assert difficulty_groups(split, "test") == {"A+C": "pair_2_unseen"}
    check_split(split)


def test_scaling_subsets_are_nested_and_keep_val_test():
    split = toy_split()
    sub25, sub50, sub100 = (scaling_subset(split, f, seed=1) for f in (0.25, 0.5, 1.0))
    train = lambda d: {c for c, s in d.items() if s == "train"}
    assert train(sub25) <= train(sub50) <= train(sub100) == train(split)
    for sub in (sub25, sub50):
        assert {c: s for c, s in sub.items() if s != "train"} == {c: s for c, s in split.items() if s != "train"}
        assert sub["ctrl"] == "train"
        check_split(sub)
        # the two labels of A stay together
        assert ("A+ctrl" in sub) == ("ctrl+A" in sub)


def test_gears_split_keeps_both_labels_together_and_is_order_independent():
    pytest.importorskip("gears")
    conds = SINGLES + PAIRS
    for seed in (1, 2, 3):
        split, subgroups = gears_simulation_split(conds, seed)
        check_split(split)
        assert set(split) == set(conds) | {"ctrl"}
        assert set(subgroups) == {"test_subgroup", "val_subgroup"}
        shuffled = conds[:]
        random.Random(seed).shuffle(shuffled)
        assert gears_simulation_split(shuffled, seed)[0] == split
