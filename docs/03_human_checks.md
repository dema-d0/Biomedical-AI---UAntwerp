# Human checks – what the team must verify, and how

The course grades the **human supervision** of the agent's work. This file collects everything the team must check independently, step by step.
After each check, write in the "Human validation" field of [04_agent_log.md](04_agent_log.md) **what** you checked, **how** (which file, figure, or your own code) and **what you corrected**. "We checked it and it is OK" without the how is weak evidence.

Status: ☐ to do · ☑ done (tick it yourself; the agent never ticks these).

## 1. Checklist per workflow step
| Step | What to verify | Where the evidence is | ✓ |
|---|---|---|---|
| Preprocessing | normalisation (log1p per cell), selected genes (HVG on all cells → limitation), no cell filters added by us | notebook §1; [02_report_notes.md](02_report_notes.md) §4.2 | ☐ |
| Labels | `condition` parsed correctly (`ctrl`, `A+ctrl`, `ctrl+A`, `A+B`); `A+ctrl` and `ctrl+A` pooled into one perturbation (`canonical_condition`) | notebook §2A; `src/virtual_cells/data.py`; tests | ☐ |
| Controls | control cells really are `ctrl`; the CRISPRa target gene goes up (98.3 %) | notebook §2C; `results/eda/crispra_check.csv` | ☐ |
| DE genes (evaluation labels) | Wilcoxon per perturbation vs control, BH correction, pooled labels; sanity check on the 189 unmerged perturbations passes | `src/virtual_cells/de.py`; notebook §2C pooled cell | ☐ |
| EDA numbers | `summary.csv` matches independent recomputation | §2 below | ☐ |
| Split | by perturbation; no perturbation, gene set or cell in more than one split; 0/1/2-unseen groups correct | split notebook (to come) | ☐ |
| Baselines | all four implemented as defined in [01_methods_and_workflow.md](01_methods_and_workflow.md) §6; Δ on pooled labels | baselines notebook (to come) | ☐ |
| Metrics | on Δ; correct gene groups; Jaccard with the agreed rule | metrics code (to come) | ☐ |
| Leakage | co-expression graph on training only; test never used before the final evaluation | GEARS notebook (to come) | ☐ |
| Scaling | fixed test set, nested subsets, groups recomputed per subset | scaling notebook (to come) | ☐ |

## 2. EDA: how to check `results/eda/summary.csv`
The goal is to confirm the agent's numbers **independently**: against the papers, against the figures, and by recomputing a few of them with code the agent did not write.

### 2.1 What each number means and how to check it

Tick a box when the check passes. "Snippet" refers to the code in §2.2.

### Size and structure
| Key | Value | Meaning | How to check | ✓ |
|---|---|---|---|---|
| `n_cells` | 91205 | cells in the file | snippet line 1; GEARS paper / Norman: ~91k cells | ☐ |
| `n_genes` | 5045 | genes kept by GEARS (HVG + perturbed genes) | snippet line 1 | ☐ |
| `sparsity_X` | 0.9189 | fraction of zeros in the expression matrix | snippet line 2 | ☐ |
| `cell_type_label_in_file` | A549 | the (wrong) label in the file; cells are K562 | notebook §1 marker table: HBZ/HBG2/GYPA/GYPB high, NAPSA/KRT19 ≈ 0 | ☐ |
| `n_ctrl_cells` | 7353 | control cells (non-targeting guides) | snippet line 3 | ☐ |

### Perturbations
| Key | Value | Meaning | How to check | ✓ |
|---|---|---|---|---|
| `n_single_perts` | 152 | single-perturbation **labels** (`A+ctrl` and `ctrl+A` counted separately) | snippet line 4 | ☐ |
| `n_pair_perts` | 131 | double perturbations | snippet line 4; GEARS paper Fig. 4: 131 two-gene perturbations | ☐ |
| `n_distinct_perturbed_genes` | 105 | different genes perturbed at least once | snippet line 6 | ☐ |
| `n_perturbed_genes_in_var` | 105 | of those, how many are among the measured genes (needed for the CRISPRa check) | — | ☐ |
| `n_single_genes_in_both_orders` | 47 | genes that appear as both `A+ctrl` and `ctrl+A` | snippet line 7 | ☐ |
| `median_pearson_same_gene_other_order` | 0.932 | how similar the two labels' responses are (different genes: ~0.23) | figure `single_orders.png`: the blue histogram sits far right of the grey one | ☐ |
| `pairs_with_both_singles` | 131 | pairs A+B whose A and B are also perturbed alone | — | ☐ |
| `n_conditions_dropped_by_gears_go` | 7 | conditions GEARS removes (gene not in its GO graph: IER5L, KIAA1804, RHOXF2BB) | notebook §2A table | ☐ |
| `n_cells_kept_by_gears` | 89357 | cells left after that removal | — | ☐ |
| (not a key) | 102 singles, 128 pairs | what GEARS keeps | GEARS paper Fig. 4: 102 single genes | ☐ |

### Cells per perturbation
| Key | Value | Meaning | How to check | ✓ |
|---|---|---|---|---|
| `median_cells_per_single` | 287.5 | typical cell count, singles | snippet line 5 | ☐ |
| `median_cells_per_pair` | 257 | typical cell count, pairs | snippet line 5 | ☐ |
| `n_perts_below_50_cells` | 1 | basis for "no minimum-cells filter" | snippet line 5; figure `cells_per_perturbation.png` | ☐ |
| `n_perts_below_100_cells` | 17 | idem | snippet line 5 | ☐ |

### Effects
| Key | Value | Meaning | How to check | ✓ |
|---|---|---|---|---|
| `median_de_genes_wilcoxon` | 232 | DE genes (adj. p < 0.05) per **label** | figure `de_counts.png` | ☐ |
| `n_perts_below_20_de_genes` | 12 | labels with fewer than 20 DE genes | — | ☐ |
| `median_top20_overlap_with_gears_ttest` | 0.8 | our top-20 (Wilcoxon) vs GEARS's (t-test) | figure `top20_overlap_gears.png` | ☐ |
| `crispra_fraction_target_up` | 0.983 | activated gene goes up | `crispra_check.csv`: 7 rows with `up = False` of 414; snippet line 8 for one gene by hand | ☐ |
| `systematic_norm_ratio` | 0.608 | size of the shared response vs a typical response | figure `systematic_variation.png` | ☐ |
| `median_pearson_to_loo_mean` | 0.588 | how much each response looks like the average of the others | idem | ☐ |

### Pooled labels (`A+ctrl` + `ctrl+A` merged; these DE lists are used for all metrics)
| Key | Value | Meaning | How to check | ✓ |
|---|---|---|---|---|
| `n_pooled_perturbations` | 236 | perturbations after merging the two labels (105 singles + 131 pairs) | 105 = `n_distinct_perturbed_genes`; 131 = `n_pair_perts` | ☐ |
| `n_pooled_singles` | 105 | = 152 labels − 47 duplicates | arithmetic | ☐ |
| `min_cells_per_pooled_pert` | 49 | smallest perturbation is still the same one | — | ☐ |
| `median_de_genes_wilcoxon_pooled` | 263 | DE genes per pooled perturbation (higher than 232: merged singles have more cells) | `de_counts_pooled.csv`, column `n_de` | ☐ |
| `n_pooled_perts_below_20_de_genes` | 5 | PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL | `de_counts_pooled.csv`, rows with `n_de` < 20 | ☐ |
| `median_top20_overlap_pooled_vs_label` | 0.85 | merged singles: pooled top-20 vs each label's own top-20 | — | ☐ |

Built-in sanity check (notebook §2C, pooled DE cell): the 189 perturbations that were **not** merged have the same cells as before, so their DE results must be identical to the per-label ones. The cell prints "sanity check passed: 189 …". The first run of this check failed because of a bug in the check itself (SLC38A2 exists only as `ctrl+SLC38A2` and is renamed `SLC38A2+ctrl`); after the fix, all 189 match exactly.

### 2.2 Independent snippet

Paste it into a **new** notebook (or a new cell at the end of `01_eda.ipynb`). It uses only `scanpy`/`pandas`, none of our project code, so it checks the agent's functions independently. Set the path to the `.h5ad` file first.

```python
import numpy as np, pandas as pd, scanpy as sc

PATH = "…/data/norman/perturb_processed.h5ad"   # Colab: /content/drive/MyDrive/virtual_cells/data/norman/perturb_processed.h5ad
a = sc.read_h5ad(PATH)

print("1 shape:", a.shape)                                                   # (91205, 5045)
print("2 sparsity:", round(1 - a.X.nnz / (a.shape[0] * a.shape[1]), 4))      # 0.9189
vc = a.obs["condition"].astype(str).value_counts()
print("3 ctrl cells:", vc["ctrl"])                                           # 7353
p = vc.drop("ctrl")
single = p[p.index.str.contains("ctrl")]; pair = p[~p.index.str.contains("ctrl")]
print("4 single labels / pairs:", len(single), len(pair))                    # 152 131
print("5 median cells single/pair:", single.median(), pair.median(),
      "| min:", p.min(), "| <50:", (p < 50).sum(), "| <100:", (p < 100).sum())  # 287.5 257 | 49 | 1 | 17
genes = {g for lab in p.index for g in lab.split("+") if g != "ctrl"}
print("6 distinct perturbed genes:", len(genes))                             # 105
both = {lab.split("+")[0] for lab in single.index if lab.endswith("+ctrl") and f"ctrl+{lab.split('+')[0]}" in single.index}
print("7 genes in both orders:", len(both))                                  # 47

# 8 CRISPRa by hand for one gene: KLF1 should go up in KLF1+ctrl
g = (a.var["gene_name"] == "KLF1").values
m = lambda lab: a[a.obs["condition"] == lab][:, g].X.mean()
print("8 Δ KLF1 in KLF1+ctrl:", round(float(m("KLF1+ctrl") - m("ctrl")), 3))  # > 0; compare with crispra_check.csv
```


## 3. Split (to be added in the split session)
