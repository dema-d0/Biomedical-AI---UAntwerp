# Virtual Cells: can GEARS predict unseen genetic perturbations?

Group project for the **Biomedical Artificial Intelligence** course, University of Antwerp (2026/27). Supervisor: Prof. Wout Bittremieux.

**Question.** Can **GEARS** (Roohani et al., *Nat. Biotechnol.* 2024), a graph neural network, predict how gene expression changes after a genetic perturbation it has **never seen in training**? And does its advantage over simple baselines shrink as the test perturbations become less similar to the training ones?

**Answer (in short).** Yes, the advantage shrinks. On the 20 most strongly changed genes of each perturbation, GEARS beats the "perturbed mean" baseline clearly for gene pairs whose genes were seen in training, less for pairs with one or two unseen genes, and not measurably for unseen single genes. For pairs of seen genes, simply adding the two single-gene effects (additive baseline) beats GEARS on every metric.

![GEARS's advantage over the baselines per difficulty group, with 95 % bootstrap confidence intervals](figures/evaluation/fig3_advantage_ci.png)

## Quick start

### 1 · Read the results without running anything
| What | Where |
|---|---|
| Report figures (design, main results, advantage with CIs, gene groups, examples, non-responsive offset, scaling) | [figures/evaluation/](figures/evaluation/) `fig1_…` to `fig7_…` |
| Main table (100 % of the training data, mean ± s.d. over 3 seeds) | [results/evaluation/summary_main.csv](results/evaluation/summary_main.csv) |
| Confidence intervals of GEARS's advantage | [results/evaluation/advantage_bootstrap.csv](results/evaluation/advantage_bootstrap.csv) |
| Every notebook, executed, with its outputs and findings (04, GEARS training, ran on Colab and is saved without outputs; its run info is in `results/gears/<run>/meta.json`) | [notebooks/](notebooks/) |
| Method, decisions, development log, report notes | [docs/](docs/00_README.md) |

### 2 · Install (local, Linux/macOS, Python 3.11)
```bash
git clone https://github.com/dema-d0/Biomedical-AI---UAntwerp.git
cd Biomedical-AI---UAntwerp
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt torch          # CPU torch is enough for everything except GEARS training
export VC_DATA_DIR=/path/to/data               # optional: data folder (~2.5 GB); default: data/ in the repo (git-ignored)
```

### 3 · Reproduce
```bash
make test        # unit tests: a few seconds, no data needed
make results     # every table and figure: 01 → 02 → 03 → 05 (CPU, ≥ 8 GB RAM)
```
`make results` takes ~5–10 min the first time (data download and DE tests) and ~1.5 min afterwards. Measured 5.4 min on a 16-core laptop; on a 2-core machine such as free Colab the DE tests take much longer (one of them ~13 min). It runs the notebooks in order, because each one reads the outputs of the previous ones: 01 writes the DE gene lists, 02 the splits, 03 the baseline results, 05 compares them with GEARS. Single steps: `make eda`, `make split`, `make baselines`, `make evaluation`.

Expected outcome: every CSV and figure in `results/` and `figures/` is regenerated identically. Only the `code_commit` field of `results/splits/split_seed*.json` and the measured times in `results/eda/timings_seconds.csv` change (checked 2026-12-03).

**GEARS training is not part of `make results`.** It is the only expensive step (9 runs × 59–72 min on a T4 GPU, ~10 GPU-hours; [results/evaluation/gears_runs.csv](results/evaluation/gears_runs.csv)), so the test predictions of every run are committed in `results/gears/<run>/` and notebook 05 starts from them. To retrain, see [Running on Colab](#running-on-colab).

| Level | Reproduces | How | Time | Needs |
|---|---|---|---|---|
| **1 (recommended)** | all tables and figures, from the committed GEARS predictions | `make results` | ~5–10 min | CPU |
| 2 | one GEARS run (e.g. seed 1, 100 %), to compare with the committed one | notebook 04 with `MY_RUNS = [(1, 1.0)]` | ~75 min | Colab T4 GPU |
| 3 | all 9 GEARS runs, then `make evaluation` | notebook 04, all runs (independent: can be spread over several sessions) | ~10 GPU-hours | Colab T4 GPU |

## Main results
100 % of the training data, mean ± s.d. over 3 seeds (split seeds 1, 2, 3). *Strong genes* = the top-20 differentially expressed (DE) genes of each perturbation. Advantage = perturbed mean − GEARS on the same perturbations (> 0 = GEARS better), with its 95 % bootstrap CI.

| Test group (perturbations per seed) | MSE strong: GEARS / perturbed mean / additive | GEARS's advantage [95 % CI] | Pearson all genes: GEARS / perturbed mean / additive |
|---|---|---|---|
| pair, 0 unseen genes (9–15) | 0.146 / 0.567 / **0.057** | 0.42 [0.31, 0.56] | 0.70 / 0.60 / **0.93** |
| pair, 1 unseen gene (44–52) | **0.236** / 0.514 / – | 0.28 [0.22, 0.34] | **0.58** / 0.55 / – |
| pair, 2 unseen genes (12–14) | **0.367** / 0.517 / – | 0.15 [0.10, 0.21] | 0.50 / **0.58** / – |
| single, unseen (26) | 0.222 / 0.243 / – | 0.02 [−0.002, 0.05] | 0.43 / **0.50** / – |

- **The advantage shrinks with difficulty**, and each step between neighbouring groups has a CI above 0 ([fig. 3](figures/evaluation/fig3_advantage_ci.png)). On unseen single genes GEARS is not distinguishable from the perturbed mean.
- **On all genes** (Pearson) GEARS is better than the perturbed mean only for 0-unseen pairs; for 2-unseen pairs and unseen singles it is worse.
- **Additive beats GEARS** on pairs of seen genes, on every metric ([fig. 2](figures/evaluation/fig2_main_by_group.png)).
- **GEARS shifts non-responsive genes.** Its MSE on genes that do not respond is ~6× that of the perturbed mean for pairs (~2.6× for unseen singles), mostly a per-gene offset shared by all test perturbations ([fig. 6](figures/evaluation/fig6_nonresponsive_offset.png)).
- **Scaling:** with 25 / 50 / 100 % of the training pairs (all singles kept), GEARS barely changes ([fig. 7](figures/evaluation/fig7_scaling.png)).

All numbers, per gene group and per fraction: [notebooks/05_evaluation.ipynb](notebooks/05_evaluation.ipynb).

## Experimental design
- **Data:** Norman et al., *Science* 2019 (GEO [GSE133344](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE133344)). It is a Perturb-seq screen with CRISPR **activation** in K562 cells: 105 single genes, 131 gene pairs. We use the preprocessed version distributed by GEARS (Harvard Dataverse, downloaded by the notebooks; never stored in this repository): 5,045 genes, log-normalised.
- **Target:** Δ = mean log-expression of the perturbed cells − mean of the control cells, per gene. All metrics are computed on Δ.
- **Split by perturbation, never by cell:** GEARS's `simulation` split, seeds 1, 2, 3. The test perturbations fall into four **difficulty groups** ([fig. 1](figures/evaluation/fig1_design.png)): pairs with 0, 1 or 2 genes unseen in training, and unseen single genes. A gene counts as *seen* if its single perturbation is in training. We recompute the groups from each training set ourselves.
- **Model:** GEARS (`cell-gears` 0.1.2) trained from scratch with its default hyperparameters (hidden size 64, 20 epochs, lr 1e-3, batch 32). The epoch is selected on the validation set. The co-expression graph is rebuilt from each run's training cells.
- **Baselines** (they use training perturbations only):

  | Baseline | Prediction | Groups |
  |---|---|---|
  | no change | Δ = 0 | all |
  | perturbed mean | mean Δ of all training perturbations | all |
  | matching mean | (Δ_A + Δ_B) / 2 | 0-unseen pairs |
  | additive | Δ_A + Δ_B | 0-unseen pairs |

- **Metrics:** MSE and Pearson on Δ, over all genes and per gene group:
  - *strong* = top-20 DE genes;
  - *weak* = other significant DE genes (Wilcoxon vs control, BH-adjusted p < 0.05);
  - *non-responsive* = the rest.

  Also the % of the top-20 DE genes with the correct sign, and the Jaccard overlap between the predicted and the true top-20.
- **Uncertainty:** mean ± s.d. over the 3 seeds. The advantage also gets a 95 % bootstrap CI, from 10,000 replicates that resample the test perturbations within each seed and group. The 22 intervals are not corrected for multiple comparisons.
- **Scaling experiment:** 25 / 50 / 100 % of the training pairs, in nested subsets. All training singles are kept, and validation and test are fixed.
- **Safeguards against leakage:**
  - automatic checks (`split.check_split`): no perturbation in two splits, and both labels of a single (`A+ctrl`, `ctrl+A`) in the same split;
  - every difficulty group verified from the training set;
  - the baselines refuse test perturbations;
  - notebook 05 checks that GEARS and the baselines are scored on the same perturbations, genes and true Δ.

Full method and the reasons for each choice: [docs/02_methods_and_workflow.md](docs/02_methods_and_workflow.md).

## Repository structure
```
Makefile            make test · make results (and single steps)
requirements.txt    pinned dependencies
notebooks/          one notebook per workflow step, in execution order, saved with their outputs
  01_eda              data loading, exploratory analysis, DE genes (Wilcoxon)
  02_split            split by perturbation + leakage checks
  03_baselines        the four baselines + metrics
  04_gears_training   GEARS training on a GPU (Colab), one run per seed × fraction
  05_evaluation       GEARS vs baselines per difficulty and gene group, CIs, scaling, report figures
src/virtual_cells/  code used by the notebooks
  data.py             condition labels, Δ, data download
  de.py               DE genes (Wilcoxon test vs control)
  split.py            split by perturbation (GEARS 'simulation'), difficulty groups, leakage checks
  baselines.py        no change, perturbed mean, matching mean, additive
  gears_run.py        one GEARS training run + saved test predictions
  metrics.py          MSE, Pearson per gene group, sign of the top-20, Jaccard top-20
  evaluate.py         GEARS predictions → Δ; bootstrap CIs of the advantage
tests/              unit tests (pytest)
results/            tables: CSV / JSON, and the GEARS test predictions (results/gears/<run>/)
  eda/ splits/ baselines/ gears/ evaluation/
figures/            figures: PNG
  eda/ baselines/ evaluation/ (report figures fig1–fig7)
docs/               methods, development log, team checks (start at docs/00_README.md)
```

## Running on Colab
Every notebook also runs on Google Colab with *Runtime → Run all*. Run them in the order 01, 02, 03, 05; only 04 (GEARS training) needs a GPU.
1. Open the notebook: <https://colab.research.google.com/github/dema-d0/Biomedical-AI---UAntwerp/blob/main/notebooks/01_eda.ipynb>. For the other notebooks, replace `01_eda` with `02_split`, `03_baselines`, `04_gears_training` or `05_evaluation`.
2. The repository is public, so no GitHub token is needed. **Only if the repository is private:**
   - allow Colab to access your GitHub account, including private repositories;
   - create a GitHub **classic** token with the `repo` scope (fine-grained tokens cannot read a repository owned by another personal account);
   - save the token as the Colab secret `GITHUB_TOKEN` (key icon), with *Notebook access* on.

   The setup cell uses the token only to clone the repository and does not keep it.
3. The first cell installs the packages, mounts Google Drive, clones the repository, and caches the data in `MyDrive/virtual_cells/data` (or `VC_DATA_DIR`).
4. **GEARS (notebook 04):**
   - choose *Runtime → Change runtime type → T4 GPU*;
   - before *Run all*, check that the *Resources* panel shows "GPU RAM" (Colab may silently give a CPU runtime);
   - set `MY_RUNS` to the runs you want.

   Runs are saved to `MyDrive/virtual_cells/gears_runs/<run>/`. Copy `meta.json` and `predictions.npz` into `results/gears/<run>/`, then run `make evaluation`.

## Reproducibility
- **Seeds:** fixed everywhere. `SEED = 0` for the EDA; splits and GEARS runs use seeds 1, 2, 3 (Python, NumPy and torch seeded per run); the bootstrap uses seed 0.
- **Versions:** every notebook prints the package versions and the code commit. Every GEARS run stores its settings, time, peak RAM, GPU and commit in `meta.json`.
- **Rerunning:** `results/` and `figures/` are produced only by the notebooks. `make results` regenerates them identically.
- **GPU training is not deterministic:** with fixed seeds, GEARS on a GPU still gives close but not bit-for-bit identical predictions. This is why the predictions are committed.

## Limitations
- **One cell line (K562):** the conclusions are about unseen perturbations, not about new cell types.
- **Gene selection:** the 5,045 genes of the GEARS file were selected by its authors on all cells, test cells included. Our own pipeline uses no test data before the evaluation, but this inherited step cannot be redone (the other genes are not in the file). It affects GEARS and the baselines equally.
- **Uncertainty:**
  - small groups: 9–15 perturbations in the 0-unseen group, 12–14 in the 2-unseen group;
  - only 3 seeds;
  - the bootstrap CIs cover the choice of test perturbations, not training noise, and the 22 intervals are not corrected for multiple comparisons.
- **No training curves:** GEARS's per-epoch training and validation errors were only printed in the Colab log, not saved.
- **GEARS 0.1.2 ignores `test_batch_size`,** so validation and test also run in batches of 32. Predictions are summed batch by batch, so this does not change them.
- **Data label:** the GEARS file labels the cells `A549`, but marker genes show they are K562 ([docs/01_agent_development_log.md](docs/01_agent_development_log.md), Report notes).

## Tests
`make test` (or `pytest tests/`). The tests need no download and cover:
- condition labels and pooling (`A+ctrl` = `ctrl+A`);
- the Δ computation;
- the DE-gene function, on synthetic data with planted DE genes;
- the split, its leakage checks and the scaling subsets (nested, singles kept, groups unchanged);
- the baselines and metrics, computed by hand on toy data, and that the baselines refuse test perturbations;
- the pooling of GEARS predictions;
- the bootstrap CIs;
- that saved notebooks show no local folders (the setup cell hides them).

## Documentation and use of AI
| File | Content |
|---|---|
| [docs/01_agent_development_log.md](docs/01_agent_development_log.md) | what we did per step, decisions, the team's human feedback, report notes |
| [docs/02_methods_and_workflow.md](docs/02_methods_and_workflow.md) | the method and the status of every step |
| [docs/03_human_feedback_todo.md](docs/03_human_feedback_todo.md) | the checks the team still has to do, and how to do them |

Parts of the code and documentation were written with an AI coding agent (Claude Code), under the team's supervision. Two critical reviews were done by a separate agent (GitHub Copilot) in a separate session ([docs/reviews/](docs/reviews/): prompts and reports). What the agents did, and how the team checked their work, is in [docs/01_agent_development_log.md](docs/01_agent_development_log.md).

## References
- Norman T. M. et al. (2019). Exploring genetic interaction manifolds constructed from rich single-cell phenotypes. *Science* 365, 786–793.
- Roohani Y., Huang K., Leskovec J. (2024). Predicting transcriptional outcomes of novel multigene perturbations with GEARS. *Nature Biotechnology* 42, 927–935.

## License
Code: [MIT](LICENSE). Data: Norman et al. (2019), GEO GSE133344, obtained through GEARS; it is not redistributed here (the notebooks download it) and stays under its original terms.

## Authors
Marco De Meo · Sebastián Van Dooren · Inas Yachou · Younes Alem
