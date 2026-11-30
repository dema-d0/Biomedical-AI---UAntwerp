# Report notes – material for writing the report

**This is the single place for the limitations** (§4); other docs link here.

Collected facts, decisions and explanations to use when writing the report, together with [04_agent_log.md](04_agent_log.md) (who did what, and how we checked it).
Technical details live in [01_methods_and_workflow.md](01_methods_and_workflow.md) and [05_eda_plan.md](05_eda_plan.md); this file says **what to write and why**, in plain words.

Status tags: ✅ decided by the team · 🟡 proposed, waiting for team confirmation · 📝 must appear in the report.
All decisions below were confirmed by the team on 2026-11-29 (see the Human validation of 2026-11-27 in [04_agent_log.md](04_agent_log.md)).

---

## 1. Data (report: "Data" section)

📝 **Dataset:** Norman et al., Science 2019 (GEO GSE133344), GEARS-processed version (`perturb_processed.h5ad`, Harvard Dataverse).
- 91,205 cells × 5,045 genes, log-normalised, sparse (91.9 % zeros).
- 7,353 control cells; 105 distinct perturbed genes; 152 single-perturbation labels and 131 double perturbations.
- All 131 pairs have both of their single perturbations in the data.
- GEARS drops 7 conditions whose genes are not in its GO graph (IER5L, KIAA1804, RHOXF2BB), leaving 102 singles and 128 pairs, as in the GEARS paper.
- Source: [notebooks/01_eda.ipynb](../notebooks/01_eda.ipynb), [results/eda/summary.csv](../results/eda/summary.csv).

📝 **Cell line label is wrong in the file (✅ team decision 2026-11-27: mention it).**
- `cell_type` says `A549` (a lung cell line), but the cells are K562 (a leukaemia line).
- Evidence: the label is hard-coded in the GEARS preprocessing script; red-blood-cell markers are expressed in almost all control cells (HBZ/HBG2 95 %, GYPA/GYPB 93–94 %), lung markers are absent (NAPSA, KRT19 ≈ 0 %); the Norman paper uses K562.
- It does not affect any computation. Suggested wording: *"The GEARS-processed file labels all cells as A549; marker genes and the original publication confirm K562. This is a metadata error in a widely used benchmark file and does not affect our analysis."*

📝 **Loading deviation:** the EDA reads the `.h5ad` directly instead of calling `PertData.load`, because `PertData.load` peaked at ~10.5 GB RAM and writes a 3.6 GB graph cache (free Colab: ~12.7 GB). We reproduce its GO-graph filter in `virtual_cells.data.in_gears_go_graph`.

📝 **Same single perturbation under two labels:** 47 genes appear both as `A+ctrl` and `ctrl+A`. Their Δ profiles agree (median Pearson 0.93, vs 0.23 between different genes), so they are the same perturbation.
- ✅ Treated as one perturbation, so the same gene cannot end up in train under one label and in test under the other (§3.4).

## 2. EDA findings (report: "Exploratory analysis")

| Finding | Number | Why it matters |
|---|---|---|
| Cells per perturbation | min 49, median ≈ 260–290; 1 below 50, 17 below 100 | Δ is averaged over enough cells to be stable → no filter needed (§3) |
| DE genes per perturbation (Wilcoxon, adj. p < 0.05, `A+ctrl`/`ctrl+A` pooled) | 236 perturbations; median 263; **5** with < 20 (PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL). Per label, before pooling: median 232, 12 with < 20 | Defines the gene groups used in the metrics |
| Overlap of our top-20 with GEARS's top-20 (t-test) | median 80 %, min 35 % | The DE method changes the metric slightly → we fixed one method (§3) |
| CRISPRa target gene goes up | 407 of 414 (condition, target) pairs = 98.3 %. 7 exceptions: ZBTB25 in all 3 of its conditions (Δ ≈ 0), CKS1B Δ = −0.19 (the only clear decrease), CELF2, C3orf72, PLK4 (\|Δ\| < 0.035) | Sanity check that the perturbation worked; ZBTB25 activation probably failed (weak guide) |
| Systematic variation (Systema) | median Pearson 0.59 between a perturbation's Δ and the mean Δ of the others; mean-Δ norm ≈ 0.61 × typical ‖Δ‖ | Many perturbations share a common response → the "perturbed mean" baseline will be strong, and Pearson on Δ alone can look good without perturbation-specific skill |
| Most genes barely move | median 95 % of genes with \|Δ\| < 0.1 | MSE over all genes is dominated by non-responsive genes → report per gene group |
| PCA/UMAP | perturbed and control cells overlap heavily | Effects are subtle at the single-cell level |

Figures: [results/eda/](../results/eda/) (9 PNGs). Run time ≈ 3.5 min on CPU, peak RAM 3.7 GB.

## 3. Methodological decisions (report: "Methods")

1. **No minimum-cells filter.** ✅ team decision 2026-11-29.
   - Why: the smallest perturbation has 49 cells, enough for a stable mean; filters are meant for perturbations with 5–10 cells.
   - Keeps the same perturbations as GEARS, so our numbers stay comparable, and keeps the small "2 unseen" test group intact.
   - Decided *before* seeing any results, so it cannot be tuned to make scores look better.
   - 📝 Report the number of cells for each test perturbation.
2. **DE genes from our Wilcoxon test, for all methods.** ✅ team decision 2026-11-23.
   - GEARS's own lists use a t-test; GEARS also uses them to pick its best epoch on validation. That is internal to GEARS and stays as in the official code; all *our* metrics use the Wilcoxon lists.
   - **Fixed top-20 rule** ✅: always the 20 highest-ranked genes. For the **5** perturbations with fewer than 20 significant DE genes after pooling (PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL), the top-20 then includes some genes that do not really change, and the "weak" group is empty. 📝 Mention these 5 in the report instead of changing the rule for them only. (Before pooling, per label, there were 12; pooling gives the merged singles more cells, hence more power.) PLK4 is also a CRISPRa exception (target not up), consistent with a failed activation.
3. **Split by perturbation** (GEARS `simulation` split) with automated leakage checks; co-expression graph built on training data only (confirmed in GEARS code: control + training singles).
4. **`A+ctrl` and `ctrl+A` are the same perturbation.** ✅ team decision 2026-11-29.
   - Both labels always go to the same split (mandatory, otherwise a "unseen" test gene would be seen in training under the other label); a leakage `assert` checks it on gene sets.
   - For Δ and DE genes, cells of both labels are pooled (more cells → more stable Δ).
   - To verify in the split session: how GEARS's `simulation` split already handles the two labels.
5. **CRISPRa exceptions are kept.** ✅ team decision 2026-11-29.
   - Removing perturbations because of an EDA result would be a data-driven selection; GEARS keeps them too.
   - A perturbation where activation failed (ZBTB25) is still a valid test case: the right prediction is "almost no change".
   - 📝 Report the 98.3 % and list the exceptions.
6. **GEARS hyperparameters** = defaults of `cell-gears` 0.1.2, read from the code (list in [01_methods_and_workflow.md §5](01_methods_and_workflow.md)).

## 4. Limitations (report: "Limitations")

1. 📝 **One cell line (K562):** conclusions only about unseen perturbations, not new cell types.
2. 📝 **Gene selection used all cells, test cells included** (inherited from GEARS, confirmed 2026-11-27 in `GEARS_misc/data/preprocessing/Norman19.ipynb`). ✅ team decision 2026-11-29: state it in the Limitations.
   - *What happened:* the experiment measured ~30,000 genes. To make the data manageable, the GEARS authors kept only the 5,045 most variable genes ("highly variable genes", HVG), plus the perturbed genes. "Most variable" was computed over **all** cells, including the cells of perturbations that will be in our test set.
   - *Why it is a problem in principle:* the rule is that test data must not influence any choice. Here the test data influenced *which genes we evaluate on*: a gene that changes strongly only under a test perturbation is more likely to be in the list.
   - *Why it is minor:* no expression values of test cells are used for training; only the gene list is affected. Each perturbation is about 1 % of the cells, so no single test perturbation decides the list. All methods (GEARS and baselines) are scored on the same genes, so the comparison, which is our research question, stays fair.
   - *What it can change:* absolute scores (for every method). Usually this kind of leak makes results look slightly better; here even the direction is uncertain. We cannot measure it, because the GEARS file no longer contains the other ~25,000 genes; fixing it would mean reprocessing the raw GEO data, which is out of scope.
   - Suggested wording: *"The 5,045 genes in the GEARS-processed dataset were selected as highly variable across all cells, including cells from our test perturbations. This affects only the choice of evaluated genes, equally for all methods, so method comparisons remain fair, but absolute scores may differ slightly from a fully held-out pipeline."*
   - Telling the supervisor: optional (ℹ️ could be a short line in the next update).
3. 📝 **Wrong cell-type label** in the data file (see §1).
4. 📝 **Two labels for the same single perturbation** (see §1); handled by working on gene sets.
5. **EDA on the full dataset**, descriptive only: no model, gene or hyperparameter choice was based on it (scope rule in [05_eda_plan.md](05_eda_plan.md)).
6. 📝 **Compute:** 3 seeds instead of the paper's 5 splits → wider confidence intervals.

## 5. Agent use (report: "Agent development record")

- Session-by-session record: [04_agent_log.md](04_agent_log.md).
- Examples worth citing (team checks and corrections, and problems the agent found or made):
  - the team questioned the `A549` label ("are we sure it's the right dataset?"); the agent answered with marker genes and the authors' code;
  - the team asked to pool `A+ctrl`/`ctrl+A` and to recompute the DE genes; the agent's own sanity check then failed on a bug in the check (SLC38A2), which was found and fixed before any result was used;
  - the agent first described the gene-selection leak as "inflating" scores, then corrected it to "direction uncertain" when asked to explain it;
  - the team edited and reorganised the log itself (removed an entry it did not want, rewrote validation notes);
  - problems found by the agent: `torch_geometric` missing from `cell-gears`; the t-test vs Wilcoxon discrepancy in the GEARS code; the HVG selection on all cells.

---
*(Add new items as they come up; keep the status tags up to date.)*
