# Methods and workflow – GEARS on unseen perturbations

The reference document for the workflow and the methods, with the reasoning behind each choice.
- **Report:** the Methods section and the Limitations paragraph start from here.
- **Updating this file:** when a decision changes, change it here and record the reason in [01_agent_development_log.md](01_agent_development_log.md).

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
| 1 | Environment + data loading | `print(adata)`, structure verified, pinned `requirements.txt` | ✅ | [01_agent_development_log.md](01_agent_development_log.md) Step 0 |
| 2 | EDA | `notebooks/01_eda.ipynb`, `results/eda/`, `figures/eda/` | ✅ run, decisions confirmed by the team | [01_agent_development_log.md](01_agent_development_log.md) Steps 1–2 |
| 3 | Split + leakage checks | `notebooks/02_split.ipynb`, `results/splits/` | ✅ (checked by the team) | §4 |
| 4 | Baselines (before GEARS) | `notebooks/03_baselines.ipynb`, first results table (`results/baselines/`) | ✅ (checked by the team) | §6 |
| 5 | GEARS training (3 seeds + scaling) | `notebooks/04_gears_training.ipynb`, `results/gears/` (predictions + run info), training times | ✅ 9 runs done (checked by the team) | §5 |
| 6 | Evaluation + scaling experiment | `notebooks/05_evaluation.ipynb`, `results/evaluation/`, report figures `figures/evaluation/fig1–fig7` | ✅ (checked by the team) | §7–8 |
| 7 | Critical review (separate agent session) + independent human checks | Review notes, `01_agent_development_log.md` | ✅ two reviews done (Copilot); findings checked by the team (R14-R16) | §10 |

**Notebooks** are numbered in execution order (renamed in the restructuring; before, 03 was GEARS and 04 the baselines): 01 EDA → 02 split → 03 baselines → 04 GEARS training (GPU, Colab) → 05 evaluation. `make results` runs 01 → 02 → 03 → 05 on the committed GEARS predictions; tables go to `results/`, figures to `figures/`.

Why the baselines come before GEARS: they force us to understand Δ and the data, and they give a reference number right away. If GEARS does worse than the "no change" baseline, there is a bug.

## 3. Data
- **Norman et al., Science 2019** (GEO GSE133344), in the version provided by GEARS (`PertData.load('norman')`).
- Perturb-seq with **CRISPRa**: the target genes are *activated*, not knocked out. One cell line (K562). Single and double perturbations.
- **Size (EDA):** 91,205 cells × 5,045 genes; 7,353 control cells, 105 single genes (152 single labels, because 47 genes appear as both `A+ctrl` and `ctrl+A`) and 131 pairs. After GEARS's GO filter: 102 singles and 128 pairs, as in the paper.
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
- **Implementation:** `virtual_cells.split` runs GEARS's `DataSplitter` (simulation, `train_gene_set_size=0.75`, `combo_seen2_train_frac=0.75`) on the 276 GEARS-kept labels, seeds 1, 2, 3; `check_split` holds the asserts, plus: `A+ctrl`/`ctrl+A` in the same split, 0-unseen pairs have both singles in training. Splits saved in `results/splits/split_seed{1,2,3}.json`.
- **Group definition:** "seen" = perturbed in the final training set. GEARS assigns its groups before moving 10 % of the training genes to validation, so its labels differ from ours for 3–19 test perturbations per seed; we use ours.
- **Sizes per seed** (test, pooled perturbations): 0 unseen 9–15, 1 unseen 44–52, 2 unseen 12–14, unseen single 26.
- **Rule:** in our pipeline, test perturbations are never used before the final evaluation (the inherited HVG gene selection of the GEARS file used all cells: see Limitations, 01 Report notes *Data and EDA findings*). This covers graph building, gene selection, normalisation statistics and any choice of model or hyperparameters.
- **EDA exception:** the EDA describes the full dataset, but it may not drive any choice (scope rule in [01_agent_development_log.md](01_agent_development_log.md) Step 0).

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
- **Compute:** one GPU (Google Colab T4) per run; the team runs in parallel on 4 accounts, results in a shared Drive folder (team decision). Measured: 59–72 min of training per run on a T4, peak RAM ≤ 10.9 GB (`results/evaluation/gears_runs.csv`). RAM: `PertData.load` peaked at 13.6 GB because of an unused dense raw-count layer; we drop it on load (`virtual_cells.gears_run.load_pert_data`), which brings it under Colab's 12.7 GB.
- **Implementation:** `notebooks/04_gears_training.ipynb` + `virtual_cells.gears_run`: GEARS `custom` split from our JSON files; co-expression graph rebuilt from each run's training cells (GEARS's cache file is made unique per run and deleted first, otherwise runs with the same seed would share a graph); seeds fixed for Python/NumPy/torch; test predictions averaged per perturbation and saved; GEARS's built-in test analysis skipped.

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
- **DE genes:** Wilcoxon rank-sum test (scanpy `rank_genes_groups`), each perturbation vs control, with Benjamini–Hochberg correction. The GEARS precomputed lists use a t-test (confirmed in the code), so we use our own Wilcoxon lists for all methods (team decision). `A+ctrl` and `ctrl+A` are pooled before computing Δ and DE (team decision; `virtual_cells.data.canonical_condition`). The DE lists for the metrics are `DATA_DIR/derived/de_wilcoxon_pooled.csv.gz` (236 perturbations, computed with `virtual_cells.de.wilcoxon_de` in notebook §2C); 5 of them have fewer than 20 significant DE genes (PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL). The per-label cache `de_wilcoxon_all.csv.gz` is descriptive only.
- Results are reported **per difficulty group** (§4), as mean ± s.d. over the seeds.
- **GEARS's advantage** (Step 6) = paired difference, on the same test perturbations, between GEARS and a reference baseline fixed in advance: perturbed mean in every group, additive for 0-unseen pairs. GEARS predictions are pooled like the truth (`virtual_cells.evaluate`).
- **Uncertainty (added after the Step 7 review, decided by the team):** 95 % bootstrap CI of the advantage per group and of the difference between groups; test perturbations resampled within each seed and group (10,000 replicates, seed 0), trained models fixed (`evaluate.bootstrap_advantage`, `05` §5b, `advantage_bootstrap.csv`).
  - *What and why:* the advantage of a group is a mean over few test perturbations (9-15 in the 0-unseen group, 12-14 in the 2-unseen group), so it could depend on which perturbations happened to land in the test set. The bootstrap redraws the test perturbations of each group with replacement (same number, some twice, some not at all), recomputes the advantage, and repeats this 10,000 times; the middle 95 % of these values is the CI. If the CI of a difference between groups excludes 0, the result is robust to resampling the test perturbations. It does not cover training noise (the 3 models are fixed); the s.d. over seeds summarises the variation between seeds, including both the split and the trained model. The 22 intervals are not corrected for multiple comparisons. Added because the first critical review (finding 5) noted that the trend had no CI or test.

## 8. Extra experiment: scaling with the number of training combinations
- **Decision (team, option c):** keep **all training singles** and train on 25 / 50 / 100 % of the **training pairs**, keeping all the cells of each perturbation. The pair subsets are nested (25 % ⊂ 50 % ⊂ 100 %), one random order per seed (`virtual_cells.split.scaling_subset`).
  - *Why:* sampling all training perturbations (the original plan) also removes singles, so test pairs move from "0 unseen" to "1/2 unseen" and the 0-unseen group empties at 25 % (found in Step 4, see Development). Keeping the singles keeps every difficulty group identical across fractions, so only the amount of combinatorial training data changes.
  - *Cost (state in the report):* the experiment measures generalisation as a function of the number of **combinations** seen, not of the number of perturbed genes. At 25 %, training still has 76–78 of 100–107 perturbations (all singles + ~9 pairs).
  - *Why perturbations and not cells:* our question is about generalisation to unseen perturbations, so the number of perturbations seen is the variable that matters. Keeping cells per perturbation fixed avoids mixing the two effects (supervisor's feedback).
- **Validation and test stay identical** in every run. 3 seeds per subset.
- **Difficulty groups:** still recomputed for each subset (`results/baselines/test_groups_per_subset.csv`); with this sampling they are identical across fractions (checked by a test).
- The additive and matching-mean baselines use only singles, so they do not change with the fraction; perturbed mean does.

## 9. Limitations (for the report)
Kept in one place only: [01_agent_development_log.md](01_agent_development_log.md), Report notes (*Methodological decisions and limitations*, *After the critical review* and *Figures, reproduction and limitations after the restructuring*), with suggested report wording. The README has the short list.

## 10. Human verification (cannot be delegated to the agent)
The checks for each step are listed in [01_agent_development_log.md](01_agent_development_log.md) (☐ items under each step). The team's validation goes under its "Human Feedback" heading.

## 11. Deliverables (course guidelines)
- Project specification (1 page). ✅ Submitted.
- Git repository:
  - working code;
  - documented dependencies and data sources;
  - a README with instructions to run it;
  - tests;
  - one command or notebook that reproduces the main results.
- Scientific report (5–10 pages): Introduction, Methods, Results, Discussion, group contributions.
- Agent development record (1–2 pages), built from [01_agent_development_log.md](01_agent_development_log.md).
- Deadline: **6 December 2026**.
