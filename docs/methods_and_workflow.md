# Methods and workflow – GEARS on unseen perturbations

The reference document for the workflow and the methods, with the reasoning behind each choice.
- **Report:** the Methods section and the Limitations paragraph start from here.
- **Updating this file:** when a decision changes, change it here and record the reason in `agent_log.md`.

Sources: the specification agreed with the supervisor (Prof. Wout Bittremieux) after the feedback on the implementation proposal, and the GEARS paper (Roohani et al., *Nat. Biotechnol.* 2024).

Status legend: ✅ done · 🟡 in progress · ⬜ not started · ❓ unverified assumption

---

## 1. Research question
Can GEARS predict gene-expression changes after genetic perturbations **never seen in training**? And does its advantage over simple baselines shrink as test perturbations become less similar to the training ones?

Scope of the claims: the dataset has a single cell line (K562), so we can only claim generalisation to **unseen perturbations in a known cell type**, not to new cell types (see §9).

## 2. Workflow and status
| # | Step | Output | Status | Details |
|---|---|---|---|---|
| 0 | Scientific design (questions, data, metrics, baselines) | Specification agreed with the supervisor | ✅ | this file |
| 1 | Environment + data loading | `print(adata)`, structure verified, pinned `requirements.txt` | ✅ 2026-11-27 | [eda_plan.md](eda_plan.md) §0–1 |
| 2 | EDA | `notebooks/01_eda.ipynb`, `results/eda/` | 🟡 run 2026-11-27, team decisions pending | [eda_plan.md](eda_plan.md) |
| 3 | Split + leakage checks | Saved splits, number of perturbations per group, passing `assert`s | ⬜ | §4 |
| 4 | Baselines (before GEARS) | First results table | ⬜ | §6 |
| 5 | GEARS training (3 seeds) | Models + predictions, training times | ⬜ | §5 |
| 6 | Evaluation + scaling experiment | Tables and figures per difficulty group and gene group | ⬜ | §7–8 |
| 7 | Critical review (separate agent session) + independent human checks | Review notes, `agent_log.md` | ⬜ | §10 |

Why the baselines come before GEARS: they force us to understand Δ and the data, and they give a reference number right away. If GEARS does worse than the "no change" baseline, there is a bug.

## 3. Data
- **Norman et al., Science 2019** (GEO GSE133344), in the version provided by GEARS (`PertData.load('norman')`).
- Perturb-seq with **CRISPRa**: the target genes are *activated*, not knocked out. One cell line (K562). Single and double perturbations.
- **Size (EDA, 2026-11-27):** 91,205 cells × 5,045 genes; 7,353 control cells, 105 single genes (152 single labels, because 47 genes appear as both `A+ctrl` and `ctrl+A`) and 131 pairs. After GEARS's GO filter: 102 singles and 128 pairs, as in the paper.
- The GEARS version is already filtered and per-cell log-normalised. Its 5,045 genes = 5,000 HVGs selected on **all** cells + the perturbed genes (authors' preprocessing notebook; see §9).
- **Cell line:** the file labels the cells `A549`, but they are **K562**. Evidence: the authors hard-coded the label (copied from a CPA template); the perturbations and guides are those of Norman 2019; control cells express embryonic/fetal haemoglobins and red-cell markers (HBZ, HBG2, GYPA, GYPB in > 93 % of cells), which K562 does and A549 (lung epithelium) does not. Check in `notebooks/01_eda.ipynb` §1.
- **Loading:** the EDA reads the `.h5ad` file directly instead of `PertData.load`, because `PertData.load` peaked at ~10.5 GB RAM and writes a 3.6 GB graph cache (free Colab has ~12.7 GB). The only filter `PertData.load` applies (7 conditions whose genes are not in the GO graph) is reproduced explicitly. GEARS training needs `PertData.load`, so its RAM use on Colab must be checked in the GEARS session.

## 4. Split and leakage control
- **Split by perturbation, never by cell:** all cells of a test perturbation are in test. GEARS `prepare_split(split='simulation', seed=…)` assigns perturbations to train, validation and test.
  - *Why:* if a random split by cell puts cells with the same perturbation in both train and test, we measure memorisation, not generalisation (supervisor's feedback).
- **Test difficulty groups** (as in GEARS Fig. 2e):

| Group | Meaning | Difficulty |
|---|---|---|
| combo, 0 unseen | A and B each seen alone in training, never together | easy |
| combo, 1 unseen | one of the two genes never perturbed in training | medium |
| combo, 2 unseen | neither gene perturbed in training | hard |
| unseen single | a single gene never perturbed in training | hard |

- **Automated checks (`assert`s):**
  - no perturbation in more than one split;
  - no cell in more than one split;
  - each test group really has 0, 1 or 2 unseen genes, recomputed by us from the training set (we do not just trust the GEARS labels).
- **Rule:** test perturbations are never used before the final evaluation. This covers graph building, gene selection, normalisation statistics and any choice of model or hyperparameters.
- **EDA exception:** the EDA describes the full dataset, but it may not drive any choice (scope rule in [eda_plan.md](eda_plan.md)).

## 5. Model: GEARS
- `cell-gears` (PyTorch Geometric), **trained from scratch** on our split, with no pretrained weights.
  - *Why:* a pretrained checkpoint may already have seen our test perturbations, which would be leakage (supervisor's feedback).
- Architecture (paper, Methods):
  - a GNN on the **gene co-expression graph** gives the gene embeddings;
  - a GNN on the **GO graph** gives the perturbation embeddings, which is what lets GEARS predict perturbations never seen in training;
  - the perturbation embeddings are summed, combined with every gene embedding, and passed through a cross-gene MLP and gene-specific decoders;
  - the output (the predicted change) is added to a control cell.
- **Co-expression graph built on training data only.** The paper says so explicitly (Methods: correlations "in the training dataset"), and our pipeline must keep it that way. The GO graph is external prior knowledge, not data from the experiment.
- Loss: autofocus + direction-aware, over all genes (paper, Methods).
- **Hyperparameters:** the defaults of `cell-gears` 0.1.2, read from the code: hidden_size 64, 1 GO-GNN layer, decoder_hidden_size 16, 20 neighbours per graph, co-expression threshold 0.4, direction_lambda 0.1, uncertainty off; 20 epochs, lr 1e-3, weight_decay 5e-4. GEARS selects the epoch with the lowest validation MSE on the top-20 DE genes (its t-test lists).
- **Model selection** on validation. **3 seeds**, or 5 if training is fast (5 matches the 5 splits of the paper).
  - *Why 3:* the minimum for reporting mean ± standard deviation within the budget of a free Colab GPU.
- **Compute:** one GPU (Google Colab T4). We expect ≤ ~1 h per run; to be measured and reported. ⚠️ RAM: `PertData.load` needs ~10.5 GB (measured locally); Colab free has ~12.7 GB.

## 6. Baselines
Δ = mean log-expression (perturbed) − mean log-expression (control), per gene.

| Baseline | Prediction | Where it exists |
|---|---|---|
| No change | Δ = 0 | all groups |
| Perturbed mean | mean Δ over **all training perturbations** | all groups |
| Matching mean | for A+B: (Δ_A + Δ_B) / 2, using the training singles | "0 unseen" only |
| Additive | for A+B: Δ_A + Δ_B, using the training singles | "0 unseen" only |

- *Why "no change":* the supervisor called it essential. Metrics on raw expression look good even for a model that predicts nothing.
- *Why "perturbed mean":* it measures **systematic variation**, a response shared by all perturbations (Systema paper). If GEARS does not beat it, GEARS has not learned anything specific to the perturbation.
- *Why "additive":* suggested by the supervisor for the double perturbations. It is also the "naive" model in the GEARS paper and the reference for non-additive interactions.
- In the 1- and 2-unseen groups, matching mean and additive are not defined, so we compare only against no change and perturbed mean.

## 7. Metrics
All metrics are computed on **Δ, never on raw expression**.
- *Why:* raw expression is dominated by the baseline expression level of each gene, so even a useless model gets a high correlation.

- **Magnitude:** MSE and Pearson correlation between predicted and true Δ.
- **Direction:** % of the top-20 DE genes with the correct sign.
  - *Why only the top-20:* for genes that do not respond, the sign is just noise.
- **Which genes change:** Jaccard between the predicted top-20 (the 20 largest |predicted Δ|) and the true top-20 DE genes.
  - "No change" has Jaccard = 0 by construction.
- **Gene groups** (MSE and Pearson reported separately for each):
  - strong = top-20 DE;
  - weak = other significant DE genes (adjusted p < 0.05);
  - non-responsive = the rest.
  - *Why:* the supervisor warned that the top-20 alone over-weights large changes, and all genes together are dominated by genes that do not move. The "weak" group tests whether a model captures small but significant changes.
- **DE genes:** Wilcoxon rank-sum test (scanpy `rank_genes_groups`), each perturbation vs control, with Benjamini–Hochberg correction. The GEARS precomputed lists use a t-test (confirmed in the code), so we use our own Wilcoxon lists for all methods (team decision 2026-11-27). 12 perturbations have fewer than 20 significant DE genes.
- Results are reported **per difficulty group** (§4), as mean ± s.d. over the seeds.

## 8. Extra experiment: scaling with the number of training perturbations
- Train on 25 / 50 / 100 % of the **training perturbations**, keeping all the cells of each one. The subsets are nested (25 % ⊂ 50 % ⊂ 100 %).
  - *Why perturbations and not cells:* our question is about generalisation to unseen perturbations, so the number of perturbations seen is the variable that matters. Keeping cells per perturbation fixed avoids mixing the two effects (supervisor's feedback).
- **Validation and test stay identical** in every run. 3 seeds per subset.
- **Difficulty groups are recomputed for each subset.** Removing training perturbations can turn a "0 unseen" test pair into a "1 unseen" one. We report how many test perturbations fall in each group for each subset, and we compare results within the same group.

## 9. Limitations (for the report)
1. **One cell line (K562):** no claim about new cell types.
2. **Inherited leakage in gene selection (confirmed 2026-11-27):** in the GEARS version, the ~5k genes were selected (HVG) on the full dataset, test perturbations included (`GEARS_misc/data/preprocessing/Norman19.ipynb`).
   - This does not change the comparison between methods: all methods are scored on the same genes.
   - It may inflate absolute scores.
   - To confirm, then report and tell the supervisor. Details in [eda_plan.md](eda_plan.md), assumption 8.
3. **Wrong cell-type label in the data file (team decision 2026-11-27: mention in the report):** `cell_type` = `A549`, but the cells are K562. The label was hard-coded by the GEARS authors; marker genes confirm K562 (notebook §1). It does not affect any computation, but it is a data-quality issue in a widely used benchmark file.
4. **Same single perturbation under two labels:** 47 genes appear as both `A+ctrl` and `ctrl+A` (Δ correlation 0.93). The split and the leakage checks must work on gene sets.
5. **EDA on the full dataset:** descriptive only, and no decision is based on it (scope rule in [eda_plan.md](eda_plan.md)).
6. **Compute budget:** 3 seeds instead of the paper's 5 splits means wider confidence intervals.
7. *(more to add as they come up)*

## 10. Human verification (cannot be delegated to the agent)
The course asks the team to check these independently. Results are recorded in the "Human validation" field of [agent_log.md](agent_log.md).
- [ ] Preprocessing: normalisation, selected genes, cell filters
- [ ] Split: by perturbation; no perturbation or cell in more than one split; the 0/1/2-unseen groups are correct
- [ ] Labels: `condition` parsed correctly (`ctrl`, `A+ctrl`, `A+B`)
- [ ] Controls: control cells really are `ctrl`; the CRISPRa target gene goes up
- [ ] Baselines: all four implemented as defined in §6
- [ ] Metrics: on Δ, correct gene groups, Jaccard with the agreed rule
- [ ] Leakage: co-expression graph on training only; test never used before the final evaluation
- [ ] Scaling: fixed test set, nested subsets, groups recomputed per subset

## 11. Deliverables (course guidelines)
- Project specification (1 page). ✅ Submitted.
- Git repository:
  - working code;
  - documented dependencies and data sources;
  - a README with instructions to run it;
  - tests;
  - one command or notebook that reproduces the main results.
- Scientific report (5–10 pages): Introduction, Methods, Results, Discussion, group contributions.
- Agent development record (1–2 pages), built from [agent_log.md](agent_log.md).
- Deadline: **6 December 2026**.
