# EDA plan – Norman et al. 2019 (GEARS version) on Google Colab T4

> **Status: closed (historical).** This was the plan for the EDA (approved 2026-11-23, executed 2026-11-27). The decisions it asked for were taken on 2026-11-27/29 and are recorded in [02_report_notes.md](02_report_notes.md) §3 and in [04_agent_log.md](04_agent_log.md). Kept for the assumption table and the record.

Status: plan approved by the team on 2026-11-23. Notebook written and run on 2026-11-27: `notebooks/01_eda.ipynb`, results in `results/eda/`. The outcome of each assumption is in the section "Assumption check after the first run" at the end of this file.
Workflow steps 1–2 of the project (environment + data loading, then EDA). These come before the split, the baselines and GEARS.

## Why the EDA comes first
The decisions made here feed every later step:
- which perturbations are reliable test cases (enough cells);
- whether the CRISPRa target gene really goes up (a data-quality check);
- how many pairs have both singles in the data (this sets the size of the "0 unseen" group);
- how strong systematic variation is (this explains how strong the perturbed-mean baseline will be).

## Scope rule: EDA on the full dataset, descriptive only
The split does not exist yet when the EDA runs, but the project rule is that test perturbations must not be used for anything before final evaluation. We resolve this as follows:

- The EDA runs on **all** perturbations, because its purpose is to describe the dataset.
- **Nothing the EDA shows may set a model, gene or hyperparameter choice.** For example, we do not choose genes, thresholds or settings because they look good on perturbations that may later be in the test set.
- Any filter the EDA suggests (e.g. a minimum number of cells per perturbation) must be **split-agnostic**: defined by a rule fixed in advance, applied to all perturbations in the same way, and written down here and in the report.
- Quantities that will later become baselines (e.g. the mean Δ over all perturbations) are computed here only to describe the data. The real baselines use training perturbations only.

This rule must be stated in the Methods section of the report.

## Planned location of files (created in the next session)
- `notebooks/01_eda.ipynb`: one notebook, run top to bottom.
- `results/eda/`: figures and a summary CSV.
- `requirements.txt`: pinned versions found on Colab.

---

## Notebook plan

### 0. Setup (Colab T4)
- Check the runtime: `nvidia-smi`, torch and CUDA versions. The EDA does not need the GPU, but this shows early whether `cell-gears` and `torch_geometric` install cleanly on the current Colab torch.
- Install `cell-gears` and `scanpy`. Print the exact versions, which will go into `requirements.txt`.
- Mount Google Drive and use a Drive folder as `data_path`, so that the dataset downloads only once.
- Fix the seeds (`random`, `numpy`, `torch`) with one `SEED` constant at the top.
- Record the wall-clock time of each section (download, load, DE test).

### 1. Loading and structure
- `PertData(data_path).load(data_name='norman')`, then `adata = pert_data.adata`.
- Print `adata`, then:
  - shape (cells × genes), dtype and sparse format of `X`, and **sparsity = 1 − nnz / (n_cells × n_genes)**;
  - each `obs` column with its dtype and number of unique values (`condition`, `cell_type`, `control`, `dose_val`, `condition_name`, …);
  - the `var` columns, the first rows, and whether `gene_name` is unique;
  - each `uns` key with its type, its length and one example entry (e.g. the DE list of one perturbation);
  - `layers` and `obsm`, if present.
- Check that X is log-normalised: min and max, whether the values are integers, and the distribution of the per-cell `expm1(X).sum()` (about constant if the cells were normalised to a fixed total).
- Confirm that `cell_type` has a single value (K562). This supports the limitation that we cannot claim generalisation to new cell types.

### 2A. Perturbation structure (most important)
- Parse `condition` into three classes: `ctrl`, single (`A+ctrl`, and also check for `ctrl+A`) and pair (`A+B`). An `assert` checks that every cell falls into exactly one class, and any condition that does not match the pattern is printed.
- Counts: control cells, the number of single and pair perturbations, and the number of cells in each class.
- Histogram of **cells per perturbation** (log x-axis), separately for singles and pairs. Report the minimum, the median and how many perturbations have fewer than 50 or 100 cells. These thresholds are only for description.
- The number of **distinct perturbed genes**, and how many of them are in `var` (needed for the CRISPRa check).
- For each pair A+B, whether A alone and B alone exist in the data. This is the upper bound for the size of the "0 unseen" group, whatever the split. Table: pairs with both, one or neither of their singles.
- Check whether `A+B` and `B+A` both occur as separate conditions, which would matter for the split and for leakage.

### 2B. Cell quality (light version, because the GEARS data are already filtered)
- Per cell: the number of detected genes (X > 0) and the total log-expression. Histograms per class (ctrl / single / pair).
- Mitochondrial genes: count the `MT-` genes in `var`. They are probably absent because the data were reduced to highly variable genes. If they are absent, we state that mitochondrial QC is not possible on the GEARS version and that the cell filtering was inherited from the original preprocessing.
- Sparsity, overall and per class. This is the justification for log(1+x).
- **No filtering is applied in this section.** Anything worrying is noted for the team.

### 2C. Perturbation effects
- **Δ per perturbation** = mean of X over the perturbation's cells − mean of X over the control cells, on log-normalised X (see CLAUDE.md). Build the perturbations × genes Δ matrix once, so that later steps can reuse it.
- Δ distribution for 4–6 perturbations, singles and pairs, weak and strong. They are chosen by a rule fixed in advance (e.g. quantiles of ‖Δ‖), not by eye.
- **DE genes per perturbation:**
  - read the DE lists that GEARS precomputed in `uns` and find out which test produced them (assumption 7);
  - recompute the DE genes with `sc.tl.rank_genes_groups(method='wilcoxon', reference='ctrl')`, count the genes with adjusted p < 0.05 per perturbation, and plot a histogram of these counts;
  - compare our top-20 with the GEARS top-20 (overlap per perturbation).
- **PCA (and UMAP)** of a subsample of cells (fixed seed): ctrl vs single vs pair, and a few perturbations highlighted. We expect the clouds to overlap a lot.
- **CRISPRa check:** for each perturbed gene that is in `var`, compare the Δ of the target gene in its own perturbation(s) with the control. Report the fraction with Δ > 0, plot the distribution, and list the exceptions, which may point to a data problem or a weak guide.
- **Systematic variation (Systema):** compute the mean Δ over all perturbations, which is the perturbed-mean vector. Report:
  - its norm relative to the typical ‖Δ‖;
  - the mean cosine similarity and Pearson correlation between each perturbation's Δ and the mean Δ.

  If these values are high, they explain why the perturbed mean is a strong baseline. Descriptive only (see the scope rule).

### 3. Outputs
- Figures saved in `results/eda/` with fixed names. A summary table saved as CSV: counts, sparsity, DE counts, CRISPRa fraction and systematic-variation numbers.
- A final markdown cell, "Findings and decisions to confirm", that lists each item the team must approve (e.g. whether to exclude perturbations with few cells, which DE source to use).

### 4. Verification
- The notebook runs top to bottom on a fresh Colab T4 runtime ("Restart and run all").
- These `assert`s pass: condition parsing is complete; there is at least one control cell; `cell_type` has a single value; Δ of ctrl vs ctrl is 0.
- The numbers match the papers (Norman 2019, GEARS): the number of perturbations, the number of pairs and the number of cells. The GEARS paper (Roohani et al., Nat. Biotechnol. 2024) reports 131 two-gene perturbations, and 102 single genes in its Fig. 4. If our counts differ, the difference must be explained (e.g. a different dataset version).

---

## Assumptions not verified yet
None of these can be checked before the notebook runs, because no code has run yet. "When" says which step answers each one.

| # | Assumption | How to check | When |
|---|---|---|---|
| 1 | `cell-gears` installs on the current Colab torch/CUDA without conflicts with `torch_geometric` | Install cell; `import gears, torch_geometric`; print versions | EDA §0 |
| 2 | `PertData.load(data_name='norman')` still downloads from the GEARS Dataverse link | Run it. If it fails, check the GEARS GitHub README and issues for the current link | EDA §1 |
| 3 | About 90k cells × about 5,000 genes, already log-normalised, sparse CSR | `print(adata)`, `type(adata.X)`, value checks | EDA §1 |
| 4 | `obs` has `condition`, `cell_type`, `control`, `condition_name`, `dose_val` | `adata.obs.columns` | EDA §1 |
| 5 | The condition format is `ctrl`, `A+ctrl`, `A+B` (maybe also `ctrl+A`) | Parsing `assert` + list of unmatched values | EDA §2A |
| 6 | `uns` keys such as `top_non_dropout_de_20`, `top_non_zero_de_20`, `rank_genes_groups_cov_all`, `non_dropout_gene_idx`, indexed by `condition_name` (e.g. `K562_A+B_1+1`) | `adata.uns.keys()` + one entry printed | EDA §1 |
| 7 | **The GEARS precomputed DE lists come from a t-test, not a Wilcoxon test** | Read `gears/data_utils.py` (`get_DE_genes` / `rank_genes_groups_by_cov`, the `method=` argument); compare with our Wilcoxon recomputation | EDA §2C |
| 8 | **The ~5k genes were selected on the full dataset, including future test perturbations** (see the limitation below) | GEARS paper Methods + GEARS preprocessing code; if not documented, ask in the GEARS repo issues | Before the report |
| 9 | Most CRISPRa target genes are in `var` | Count | EDA §2A |
| 10 | There are no `MT-` genes in `var`, so mitochondrial QC is not possible | Count | EDA §2B |
| 11 | `A+B` and `B+A` are not separate conditions | Check | EDA §2A |
| 12 | GEARS defaults (hidden_size = 64, lr = 1e-3, epochs = 20, batch_size = 32?, uncertainty off). These values are from memory | Signatures of `GEARS.model_initialize` and `GEARS.train` in the installed version | GEARS session |
| 13 | The `simulation` split produces the groups `combo_seen0/1/2` and `unseen_single` | `pert_data.subgroup` | Split session |
| 14 | The EDA fits in Colab RAM (~12 GB). The Δ matrix (~280 perturbations × 5k genes) is small, but densifying X is not | Never call `X.toarray()` on the full matrix; compute means on the sparse matrix; watch RAM | EDA §2C |
| 15 | The Wilcoxon test for ~280 groups vs ctrl runs in reasonable time | Time it; if slow, run it once and cache the result on Drive | EDA §2C |

### Assumption 7 in more detail: t-test vs Wilcoxon
- **t-test:** compares the *means* of two groups (perturbed cells vs control cells) and assumes the values are roughly normally distributed.
- **Wilcoxon rank-sum test:** replaces the values by their ranks and asks whether one group tends to have higher values. It does not assume normality, so it is more robust for single-cell data, which have many zeros and skewed distributions.

The two tests usually agree on very strong genes, but they can rank borderline genes differently.

**If assumption 7 is true,** the GEARS top-20 lists are not the "Wilcoxon top-20" we committed to with the supervisor. The DE lists define the strong / weak / non-responsive gene groups, the % correct sign, and the Jaccard. Plan:
- use **our own Wilcoxon DE lists** for all of our metrics, for all models and baselines in the same way;
- report the overlap between the two lists in the EDA;
- if the GEARS code uses its DE lists during training (e.g. for a loss term or for model selection), state this. We check this in the GEARS session. According to the paper's Methods, the training loss (autofocus + direction-aware) is computed over **all K genes** and does not use the DE lists. The DE lists appear only in the evaluation (top-20 MSE, Supplementary Note 8). The code may still use them for model selection on validation, so this still has to be checked in the code.

The main text of the GEARS paper does not name the DE test. It only says "top 20 most differentially expressed genes" (Supplementary Note 8). The answer is therefore in the Supplementary Information or the code.

The DE lists of test perturbations are computed from test cells. This is not leakage: they are evaluation labels, like the true Δ.

### Assumption 8 in more detail: a critical limitation for the report
**Bottom line:** it must go in the report, but it does not invalidate the work, because it does not affect the comparison between GEARS and the baselines, which is our research question.

If the GEARS version selected its ~5,000 highly variable genes using all cells, then the cells of future test perturbations helped decide **which genes we measure**. A gene that varies mainly because of a test perturbation is more likely to be in the gene set, and this violates our rule "never use test perturbations for gene selection".

How serious it is:
- It **does not favour GEARS over the baselines**: all methods are evaluated on the same genes, so the *comparison* (our research question) stays fair.
- It **may inflate absolute performance** (e.g. Pearson on Δ) for all methods, because the gene set is enriched in genes that respond to test perturbations.
- It is shared by most published work that uses this GEARS version of Norman, but that does not remove it.

What the GEARS paper says (checked 2026-11-23):
- The main text and Methods do **not** describe how the genes were selected. It is not confirmed and not ruled out; the answer is in the Supplementary Information (Notes 3–4 on the datasets) or the preprocessing code (`GEARS_misc`).
- The Methods say explicitly that the **co-expression graph is computed "in the training dataset"**. This supports our fixed decision, and it shows that the authors cared about leakage for the graph. Whether the same was done for gene selection is a separate question.

Actions:
1. Confirm it (Supplementary Information + preprocessing code) before writing about it.
2. State it in the **Limitations** section of the report and inform the supervisor.
3. Optional sensitivity check, if time allows: start from the scPerturb raw counts, select highly variable genes on **training cells only**, and see whether the conclusions change. This is a larger change, so it needs a team decision.

## Decisions for the team (from this plan)
- Approve the scope rule above (done, 2026-11-23).
- After the EDA: decide on any split-agnostic filter (e.g. a minimum number of cells), the DE source (expected: our Wilcoxon lists), and whether to run the sensitivity check for assumption 8.
  → Decided 2026-11-29: no minimum-cells filter; our Wilcoxon lists on pooled labels; no sensitivity check for assumption 8 (reported as a limitation only).

---

## Assumption check after the first run (2026-11-27)
Source: `notebooks/01_eda.ipynb` (run locally on CPU), the installed `cell-gears` 0.1.2 code, and the GEARS authors' preprocessing notebook `GEARS_misc/data/preprocessing/Norman19.ipynb`.

| # | Result | Status |
|---|---|---|
| 1 | `cell-gears` 0.1.2 installs, but it **does not install `torch_geometric`** (`import gears` fails). It must be installed explicitly. Tested on Python 3.11 with torch 2.4.1 CPU; the Colab GPU install still needs to be tested in the GEARS session. | ✅ with a fix |
| 2 | The Dataverse link works (file 6154020, 161 MB zip). The download took ~3 min locally. | ✅ |
| 3 | 91,205 cells × 5,045 genes (89,357 after the GEARS GO filter). Sparse CSR, log-normalised per cell (+`log1p`). `layers['counts']` holds raw counts. 91.9 % zeros. | ✅ |
| 4 | `obs`: `condition`, `cell_type`, `dose_val`, `control`, `condition_name`. ⚠️ `cell_type` = **`A549`**: a wrong label (the cells are K562), hard-coded in the authors' preprocessing notebook. | ✅ + ⚠️ label |
| 5 | Formats: `ctrl`, `A+ctrl`, **`ctrl+A`** and `A+B`. No unexpected labels. | ✅ |
| 6 | `uns` keys as expected, indexed by `condition_name` (e.g. `A549_AHR+FEV_1+1`). The gene lists use Ensembl IDs. | ✅ |
| 7 | **Confirmed: the GEARS DE lists use a t-test** (scanpy's default, because `gears/data_utils.py` passes no `method=`), computed on all perturbations. GEARS also selects the best epoch on validation with the MSE on these top-20 genes. Overlap with our Wilcoxon top-20: median 80 %, minimum 35 %. → we use our Wilcoxon lists for our metrics. | ✅ answered |
| 8 | **Confirmed:** `normalize_total` + `log1p` + `highly_variable_genes(n_top_genes=5000)` were run on all cells, test perturbations included; then the perturbed genes were added (→ 5,045 genes). `normalize_total` also uses one global scalar, the median of total counts over all cells (negligible effect). | ✅ limitation |
| 9 | All 105 perturbed genes are in `var`, because they were added on purpose. | ✅ |
| 10 | There are 12 `MT-` genes, so a standard % mitochondrial QC is not meaningful on 5,045 genes. | ✅ |
| 11 | `A+B` / `B+A`: no duplicates. **But 47 single genes appear both as `A+ctrl` and `ctrl+A`.** Their Δ correlate at r = 0.93 (median), so they are the same perturbation. | ⚠️ matters for the split |
| 12 | GEARS defaults in the code: `hidden_size=64`, `num_go_gnn_layers=1`, `decoder_hidden_size=16`, 20 similar genes in each graph, `coexpress_threshold=0.4`, `direction_lambda=0.1`, `uncertainty=False`; `train(epochs=20, lr=1e-3, weight_decay=5e-4)`. | ✅ (read in the code) |
| 13 | Not checked yet (split session). | ⬜ |
| 14 | The notebook's peak RAM was 3.7 GB. ⚠️ But `PertData.load` (needed for GEARS) took **10.5 GB RAM** and wrote a 3.6 GB cache. It is close to the free Colab limit, so we need to check whether it fits in the GEARS session. | ✅ EDA / ⚠️ GEARS |
| 15 | The Wilcoxon test for 283 groups took ~3 min on CPU. It is cached in `DATA_DIR/derived/de_wilcoxon_all.csv.gz`. | ✅ |

Also confirmed in the code:
- the co-expression graph uses **training data only**: control cells plus training singles (`get_coexpression_network_from_train`, `gears/utils.py`);
- GEARS drops 7 conditions whose genes are not in its GO graph, which leaves 102 single genes and 128 pairs, as in the paper.

The findings and the decisions for the team are in the last cell of the notebook (§4).
