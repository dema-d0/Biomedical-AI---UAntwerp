# EDA plan – Norman et al. 2019 (GEARS version) on Google Colab T4

Status: plan approved by the team on 2026-11-23. The notebook is not written yet.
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
- The numbers match the papers (Norman 2019, GEARS): the number of perturbations, the number of pairs and the number of cells.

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
- if the GEARS code uses its DE lists during training (e.g. for a loss term or for model selection), state this. We check this in the GEARS session.

The DE lists of test perturbations are computed from test cells. This is not leakage: they are evaluation labels, like the true Δ.

### Assumption 8 in more detail: a critical limitation for the report
If the GEARS version selected its ~5,000 highly variable genes using all cells, then the cells of future test perturbations helped decide **which genes we measure**. A gene that varies mainly because of a test perturbation is more likely to be in the gene set, and this violates our rule "never use test perturbations for gene selection".

How serious it is:
- It **does not favour GEARS over the baselines**: all methods are evaluated on the same genes, so the *comparison* (our research question) stays fair.
- It **may inflate absolute performance** (e.g. Pearson on Δ) for all methods, because the gene set is enriched in genes that respond to test perturbations.
- It is shared by most published work that uses this GEARS version of Norman, but that does not remove it.

Actions:
1. Confirm it (paper Methods + preprocessing code) before writing about it.
2. State it in the **Limitations** section of the report and inform the supervisor.
3. Optional sensitivity check, if time allows: start from the scPerturb raw counts, select highly variable genes on **training cells only**, and see whether the conclusions change. This is a larger change, so it needs a team decision.

## Decisions for the team (from this plan)
- Approve the scope rule above (done, 2026-11-23).
- After the EDA: decide on any split-agnostic filter (e.g. a minimum number of cells), the DE source (expected: our Wilcoxon lists), and whether to run the sensitivity check for assumption 8.
