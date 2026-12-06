# Development log and report notes

This file is the record of the project. Entries are in the order the work happened (no dates), and everything is in the name of the team. It has three parts:
1. **Development**: one section per workflow step. Each says what was done, the critical assumptions and the decisions.
2. **Human Feedback**: the team's validation of the agent's work, in the order of the workflow steps.
3. **Report notes**: facts, decisions and limitations to use in the report, in the order of the work.

The method itself is in [02_methods_and_workflow.md](02_methods_and_workflow.md). The notebooks explain their own figures and tables.

### How we used the agent
- **Tool:** Claude Code (model: Opus), working in our local copy of the repository.
- **Instructions:** a `CLAUDE.md` file that we wrote from our project notes and the supervisor's feedback. It contains the fixed design decisions, the leakage rules and the workflow order. It also tells the agent three things:
  - never push to GitHub;
  - write down what it did in every session;
  - flag every change that affects the science for a human check.
- **Division of work:**
  - the agent wrote the code, tests and notebooks, read the GEARS code and the papers, ran the analyses and drafted these notes;
  - the team took every scientific decision, checked the results, and did all commits and pushes.

---

# Development

## Step 0 - EDA plan
**What.** The agent wrote a plan for the EDA notebook, in planning mode and without code. It also listed every assumption it could not check yet (15, see the table in Steps 1-2).

**Scope rule.** The split did not exist yet when the EDA ran, so we fixed this rule:
- The EDA describes the full dataset.
- Nothing it shows may set a model, gene or hyperparameter choice.
- A filter is allowed only if it is a rule fixed in advance, applied to all perturbations in the same way, and written down.
- Quantities that later become baselines (e.g. the mean Δ) are computed in the EDA only to describe the data.

**Planned content:**
- loading and structure;
- perturbation structure (labels, cells per perturbation, pairs with both singles);
- light cell QC;
- effects: Δ, DE genes, PCA/UMAP, a CRISPRa check, systematic variation;
- a summary table;
- a final list of decisions for the team.

**Decisions:**

| Decision | By |
|---|---|
| Docs live inside the repository | team, when the agent asked |
| EDA on the full dataset, descriptive only (scope rule above) | team, when the agent asked |
| Use our own Wilcoxon DE lists if the GEARS lists turn out to use another test | team, on the agent's proposal |

## Steps 1-2 - Data loading and EDA
**What.** The agent wrote and ran the following. The notebook runs top to bottom on CPU in ~4 min with ~4 GB RAM.

| Output | Content |
|---|---|
| [notebooks/01_eda.ipynb](../notebooks/01_eda.ipynb) | the EDA notebook |
| `src/virtual_cells/data.py` | label parsing, `canonical_condition`, Δ, data download, GEARS's GO filter |
| `src/virtual_cells/de.py` | Wilcoxon DE genes |
| `tests/` | 23 tests |
| [results/eda/](../results/eda/), [figures/eda/](../figures/eda/) | `summary.csv` and 4 other tables; 9 figures (moved to `figures/eda/` in the restructuring) |

To check the assumptions, it read the installed GEARS code and the authors' preprocessing notebook (`GEARS_misc/data/preprocessing/Norman19.ipynb`).

**Assumptions from the plan, and what we found:**

| #   | Assumption                                           | Result                                                                                               |
| --- | ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| 1   | `cell-gears` installs with `torch_geometric`         | No. `torch_geometric` must be installed explicitly. The Colab GPU install is still to test (Step 5). |
| 2   | The Dataverse download link works                    | Yes (161 MB zip).                                                                                    |
| 3   | ~90k cells × ~5k genes, log-normalised, sparse       | Yes: 91,205 × 5,045, per-cell normalisation + log1p, raw counts in `layers`.                         |
| 4   | `obs` has the expected columns                       | Yes, but `cell_type` = `A549`. This label is wrong; the cells are K562 (see Report notes).           |
| 5   | Labels are `ctrl`, `A+ctrl`, `A+B`                   | Also `ctrl+A`. 47 genes appear under both `A+ctrl` and `ctrl+A`.                                     |
| 6   | `uns` holds the GEARS DE lists                       | Yes, indexed by `condition_name`.                                                                    |
| 7   | The GEARS DE lists use a t-test                      | Yes (scanpy default). GEARS also uses them to pick its best epoch.                                   |
| 8   | The 5k genes were selected on all cells              | Yes: HVG on all cells, test cells included. This is a limitation.                                    |
| 9   | Perturbed genes are in `var`                         | All 105.                                                                                             |
| 10  | No `MT-` genes                                       | There are 12; mitochondrial QC is not meaningful on 5k genes.                                        |
| 11  | `A+B` and `B+A` are not both present                 | Correct (but see #5 for singles).                                                                    |
| 12  | GEARS default hyperparameters                        | Read from the code; listed in methods §5.                                                            |
| 13  | The `simulation` split gives the 0/1/2-unseen groups | Not checked yet (Step 3).                                                                            |
| 14  | Everything fits in Colab RAM                         | The EDA does (peak 3.7 GB). `PertData.load` needs ~10.5 GB, which is a risk for Step 5.              |
| 15  | Wilcoxon on ~280 groups runs in reasonable time      | ~3 min, cached on disk.                                                                              |

The code also confirms that GEARS builds the co-expression graph from training cells only (control + training singles).

**Decisions** (all by the team; the reasons are in the Report notes *Data and EDA findings* and *Methodological decisions and limitations*):
1. No minimum-cells filter.
2. DE genes from our Wilcoxon test for all metrics, with a fixed top-20 rule.
3. `A+ctrl` and `ctrl+A` are one perturbation. They go in the same split, and their cells are pooled for Δ and DE genes, so the DE genes were recomputed on pooled labels.
4. The 7 CRISPRa exceptions are kept and listed.
5. The HVG selection and the wrong cell label are reported as limitations.
6. The EDA reads the `.h5ad` file directly instead of `PertData.load`, because of RAM. The GO filter is reproduced in our code.

**Technical problems and fixes:**
- scanpy's `neighbors` crashes with scipy ≥ 1.16, so the UMAP is computed with `umap-learn`.
- `PertData.load` RAM, see #14.

**Agent errors** (all caught before any result was used):
- **Sanity check:** the first run of the pooled-DE sanity check failed because of a bug in the check itself (the label `ctrl+SLC38A2` was renamed). The check was fixed; the DE computation did not change.
- **Explanation:** the agent first wrote that the HVG leak "may inflate" scores, then corrected it to "direction uncertain" when we asked it to explain.
- **Count:** the agent wrote "284 conditions"; the right number is 283 perturbation labels.

**Checks for the team:**
- ☑ preprocessing (log1p, HVG);
- ☑ label parsing and pooling (`canonical_condition` and its tests);
- ☑ control cells and the CRISPRa check;
- ☑ DE genes (`wilcoxon_de`, the sanity check prints "passed: 189");
- ☑ `summary.csv` against the check cell at the end of the notebook, or the snippet below.

**Independent check of `summary.csv`** (uses only scanpy/pandas, not our code):

```python
import numpy as np, pandas as pd, scanpy as sc
PATH = "…/data/norman/perturb_processed.h5ad"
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
g = (a.var["gene_name"] == "KLF1").values
m = lambda lab: a[a.obs["condition"] == lab][:, g].X.mean()
print("8 Δ KLF1 in KLF1+ctrl:", round(float(m("KLF1+ctrl") - m("ctrl")), 3))  # > 0
```

## Supporting work - docs, environment, README, Colab
- **Docs:** reorganised twice. The final version is this folder (3 files). The older files stay in git history. The team then renamed `docs1/` to `docs/`; the agent then fixed the links in the README, the notebook, the docstrings and `CLAUDE.md`.
- **Local environment:**
  - `.venv/` in the repository (Python 3.11, ignored by git), registered as a Jupyter kernel;
  - a `data` link to the data folder outside the repository.
  - Agent error: it first built the environment in a temporary folder, which was deleted at reboot.
- **README:** run instructions (Colab and local), data sources, tests, layout.
- **Colab:** the first cell failed with `No module named 'virtual_cells'`.
  - Cause: the repository is private, so the silent `git clone` failed. The notebook then created an empty folder with the same name, so later runs skipped the clone.
  - Fix: the cell clones with a token from the Colab secret `GITHUB_TOKEN`, removes a leftover folder, stops with a clear error if the clone fails, and prints the code commit.
  - ☑ A successful Colab run after the fix is still to be confirmed.
  - A "Save in GitHub" from Colab (commit `c3c9f6c`) removed all saved outputs from the notebook. The agent restored the previous version (`1b82d47`); the code was identical. Rule: never save to GitHub from Colab.
  - On Colab the data download then failed with `HTTP Error 403: Forbidden`. Cause: Harvard Dataverse now refuses Python's default User-Agent (`Python-urllib`; it had worked a few days earlier). Fix in `virtual_cells.data._download`: a generic User-Agent, and the file is written to `.part` first, so an interrupted download leaves no broken file. Tested with a real download of a small file; 23 tests pass.
- **Session log:** the agent re-added a session entry that the team had deleted on purpose, then removed it again.

## Step 3 - Split and leakage checks
**What.** [notebooks/02_split.ipynb](../notebooks/02_split.ipynb) runs GEARS's own `simulation` split for seeds 1, 2, 3 and saves each split to `results/splits/split_seed{1,2,3}.json`. It also writes two tables: sizes per set and group (`summary.csv`) and one row per test perturbation (`test_groups.csv`).
- The code is in `src/virtual_cells/split.py`, with 9 tests in `tests/test_split.py`.
- The notebook runs in ~6 s, because it reads only the cell labels.
- The agent installed `cell-gears` 0.1.2, `torch_geometric` and torch in the local `.venv` to import GEARS's split code.

**How the GEARS split works** (read in `gears/data_utils.py`, `DataSplitter`):
- It picks 75 % of the perturbed genes for training. Pairs with one or two other genes go to test, and 25 % of the pairs with both genes in training also go to test.
- It then repeats the same procedure on the training set, with 90 %, to carve out validation.
- It works on genes, not labels, so `A+ctrl` and `ctrl+A` always land in the same split.
- The result depends only on the set of perturbations and the seed. We do not need `PertData.load` (10.5 GB RAM); our code calls the same `DataSplitter` on the label list.

**Assumptions checked:**
- #13: the split gives the groups `combo_seen0/1/2` and `unseen_single`. Yes, but see the finding on group labels below.
- How GEARS treats the two labels of a single: together, as described above.
- The conditions match what `PertData.load` keeps: 276 labels + `ctrl`, 230 pooled perturbations.

**Leakage checks** (`check_split`; the notebook stops if one fails). All pass for the 3 seeds:
- every label is in one split, and `ctrl` is in train;
- no gene set is in two splits;
- validation and test singles are genes never perturbed in training;
- every 0-unseen test pair has both singles in training;
- every cell gets one split.

The tests show that each check fails on a split built to break it.

**Finding: GEARS's group labels are not always right.**
- GEARS labels its test groups before it moves 10 % of the training genes to validation. A test pair that GEARS calls "both genes seen" can contain a gene that only appears in validation.
- Recomputed from the real training set, 7, 3 and 19 test perturbations change group (seeds 1, 2, 3).
- With seed 3, GEARS's "0 unseen" group has 19 pairs, but only 9 really have both genes in training.

**Sizes** (pooled perturbations in test):

| Seed | 0 unseen | 1 unseen | 2 unseen | unseen single | Test total | Train | Val |
|---|---|---|---|---|---|---|---|
| 1 | 15 | 44 | 12 | 26 | 97 | 107 | 26 |
| 2 | 15 | 51 | 14 | 26 | 106 | 105 | 19 |
| 3 | 9 | 52 | 13 | 26 | 100 | 100 | 30 |

**Decisions** (proposed by the agent; to be confirmed by the team):
- ☑ Difficulty groups are recomputed from the final training set, not taken from GEARS's labels (as `CLAUDE.md` asks).
- ☑ Seeds 1, 2, 3, used both for the split and for GEARS training. GEARS's default seed is 1; the paper used 5 splits. *(Confirmed by the team.)*
- ☑ The split is kept on GEARS's 276 labels (7 conditions outside its GO graph dropped). Baselines are evaluated on the same test set.

**Checks for the team:**
- ☑ read `check_split` in `src/virtual_cells/split.py` and run `pytest tests/test_split.py`:
  - We checked the asserts in the check split function:
    - Valid split names and ctrl assigned to train.
    - A gene set cannot appear in multiple splits.
    - Validation/test singles cannot have a gene seen in training.
    - Every 0-unseen test pair must have both singles in training.
    - Every cell’s condition label must map to a split.
  - We ran the test:
    - 10 passed in 18.63s
- ☑ for one seed, open `split_seed1.json` and check by hand 2-3 test pairs: are their genes in `train`? Does the group match?
  - We checked the three seed-1 pairs in the CSV and looked up their corresponding single perturbations in the split JSON. The number of unseen genes matches our groups: 0 for CNN1+MAPK1, 1 for BCL2L11+BAK1, and 2 for DUSP9+KLF1. For DUSP9+KLF1, the recomputed group differs from GEARS’s group.
- ☑ the table above against `results/splits/summary.csv`.
  - We checked the ‘Size’ table in the development file with results/splits/summary.csv. All requested test-group, train and val counts match for seeds 1-3.

## Step 4 - Baselines
**What.** [notebooks/03_baselines.ipynb](../notebooks/03_baselines.ipynb) predicts Δ for every test perturbation with the four baselines and scores them with the metrics GEARS will get. It covers every run: 3 seeds × 100 / 50 / 25 % of the training perturbations. Code: `src/virtual_cells/baselines.py`, `src/virtual_cells/metrics.py`, tests in `tests/test_baselines_metrics.py`. Outputs: `results/baselines/` (`summary_main.csv` = first results table). Runs in ~10 s.

**How.**
- Δ on pooled labels, for the 230 perturbations of the split (`compute_delta`).
- The baselines receive only the Δ of the training perturbations of that run; `predict_baselines` asserts that no test perturbation is among them.
- Perturbed mean = mean Δ over the training perturbations, each weighted equally (singles and pairs together).
- The metrics module is the one Step 6 will use for GEARS, so both are scored by the same code.

**Assumptions (agent, to confirm):**
- *Strong genes* = the 20 genes with the best Wilcoxon rank, even when fewer than 20 are significant (5 perturbations).
- *% correct sign:* a predicted Δ of exactly 0 counts as wrong (so "no change" gets 0 %).
- *Jaccard:* 0 for "no change" (no top-20 exists); Pearson is undefined (NaN) for "no change", because it predicts a constant.

**Results (100 %, mean ± s.d. over seeds; strong genes):**

| Group | Baseline | MSE | Pearson | % sign top-20 | Jaccard |
|---|---|---|---|---|---|
| 0 unseen | perturbed mean | 0.57 ± 0.21 | 0.67 | 88 % | 0.17 |
| 0 unseen | additive | **0.057 ± 0.012** | **0.98** | 100 % | 0.48 |
| 1 unseen | perturbed mean | 0.51 ± 0.04 | 0.68 | 84 % | 0.16 |
| 2 unseen | perturbed mean | 0.52 ± 0.12 | 0.70 | 81 % | 0.18 |
| single unseen | perturbed mean | 0.24 ± 0.06 | 0.55 | 79 % | 0.16 |

- **Additive is very strong on the 0-unseen pairs** (Pearson 0.98 on the strong genes): most double perturbations here are close to the sum of the two singles. Matching mean has the same Pearson (Pearson ignores scale) but a 3× larger MSE, so pairs add up, they do not average.
- **Perturbed mean** already reaches Pearson 0.5-0.6 on all genes: systematic variation (EDA §2C) is large. GEARS must beat it to show perturbation-specific learning.

### **Finding: the scaling subsets empty the 0-unseen group.** 
Removing training perturbations also removes singles, so test pairs move from "0 unseen" to "1/2 unseen" (`results/baselines/test_groups_per_subset.csv`):

| Seed | 0 unseen at 100 / 50 / 25 % | 2 unseen at 100 / 50 / 25 % |
|---|---|---|
| 1 | 15 / 7 / 3 | 12 / 40 / 54 |
| 2 | 15 / 3 / 0 | 14 / 41 / 61 |
| 3 | 9 / 3 / 3 | 13 / 34 / 55 |

This follows the agreed design (sample perturbations, recompute the groups), but it means the scaling experiment cannot compare the 0-unseen group across fractions.

**Why it happens.** A test pair A+B is "0 unseen" only if both A and B are perturbed alone somewhere in training. Sampling training perturbations at random removes singles too, so pairs drift to "1 unseen" and "2 unseen". The 2-unseen group grows from 12-14 to 54-61 while 0-unseen empties. So between 100 % and 25 % two things change at once - how much data the model saw, and which group each test pair is in - and the two effects cannot be separated.

### **The three options:**

| | What it does | Effect on the groups | Cost |
|---|---|---|---|
| (a) keep as is | sample training perturbations at random | 0-unseen: 15 → 0-3 pairs; empty for seed 2 at 25 % | the scaling curve cannot be read for 0-unseen (no group, or 3 pairs = noise) |
| (b) sample genes | a gene's single **and** its pairs go in or out together | still shifting: removing a gene still moves its pairs to 1/2-unseen | conceptually clean but does not fix the problem |
| (c) keep all singles, subsample only the pairs | the training singles (68 per seed) stay at every fraction; only the training pairs (32-39 per seed) are reduced | groups stay **stable** across 100/50/25 % | the varied quantity is "how many combinations", not "how many genes" - a narrower claim; at 25 % training still has ~77 of 107 perturbations (68 singles + ~9 pairs), so the fractions refer to pairs only |

**Suggested answer: (c).** → **Decided by the team: (c).** Implemented right after (agent): `scaling_subset` keeps all training singles and samples the training pairs (nested, one order per seed); test `test_scaling_subsets_keep_singles_and_nest_pairs`. Baselines rerun: the groups are now identical at 100 / 50 / 25 % (e.g. seed 1: 15 / 44 / 12 / 26), with 107 / 88 / 78 training perturbations for seed 1.
- It keeps the four difficulty groups comparable across fractions, so the only thing that changes is the amount of training data - the variable the research question is about. Validation and test stay fixed as before.
- (a) does not answer the question for the 0-unseen group: with 0-3 pairs there is nothing to plot. (b) has the same drift as (a).
- Honest cost, to state in the report: *"we subsample combinatorial perturbations only, keeping all single perturbations in training, so that test difficulty groups remain comparable across data fractions."* The experiment then measures generalisation as a function of the number of **combinations** seen, not of the number of perturbed genes seen.
- Practical note: (b) and (c) change `scaling_subset`, so the GEARS scaling runs (50 % and 25 %) must wait for this decision. The main runs (100 %) are not affected and can start first.

**Checks for the team:**
- ☑ the baselines use training perturbations only (`predict_baselines`, and its test);
- ☑ compute one number by hand: e.g. the additive prediction of one 0-unseen pair = Δ_A + Δ_B from `delta`;
- ☑ the metric definitions in `metrics.py` match §7 of the methods (and the assumptions above);
- ☑ decide the scaling subsampling (a / b / c above): **(c)**, team; the reason is in the Human Feedback on Step 4.

## Step 5 - GEARS training
**What.** [notebooks/04_gears_training.ipynb](../notebooks/04_gears_training.ipynb) trains GEARS for each run and saves the test predictions. A run is a seed and a fraction of the training perturbations: 3 seeds × 100 % for the main result, plus 3 seeds × 50 % and 25 % for scaling. The code is in `src/virtual_cells/gears_run.py`.
- **Storage:** results go to the shared Drive folder (`virtual_cells/gears_runs/<run>/`): `predictions.npz`, `model.pt`, and `meta.json` with time, RAM and GPU.
- **Restart:** a finished run is skipped, so an interrupted session can be restarted.
- **Who runs what:** the 9 runs are shared among the four of us on free Colab T4s, because one free GPU quota does not last for 9 runs of about 70 min (the first account ran out after one run, 72 min, peak RAM 10.8 GB). Instructions: guide in the shared Drive folder.

**How a run works:**
- **Split:** GEARS's `custom` split, loaded from our `results/splits/split_seed*.json`.
- **Scaling subsets:** `scaling_subset` keeps all training singles and a fraction of the training pairs (option c, decided by the team), with one random order per seed, so the subsets are nested; validation and test stay the same.
- **Seeds:** Python, NumPy and torch are seeded with the run's seed. GEARS does not do this itself.
- **Hyperparameters:** cell-gears 0.1.2 defaults (hidden 64, 20 epochs, lr 1e-3, batch 32). GEARS keeps the epoch with the lowest validation MSE on its top-20 DE genes.
- **Predictions:** the test predictions are averaged over the cells of each perturbation. GEARS's own test analysis is skipped; we compute our metrics in Step 6.

**Problems found in GEARS's code, and fixes** (all found by the agent before any run):
- **Co-expression cache (leakage risk).**
  - GEARS saves the co-expression graph to a file named only by split, seed and gene-set size. With our custom split, all runs with the same seed would have shared one graph, so the 25 % run could reuse the graph built from 100 % of the training perturbations.
  - Fix: the file name now contains the run id, the file is deleted before each run, and an `assert` checks that it was rebuilt.
- **RAM.**
  - `PertData.load` peaked at 13.6 GB locally. Colab has 12.7 GB.
  - Cause: the data file stores the raw counts as a dense 1.8 GB layer that GEARS never uses.
  - Fix: we drop it right after reading. The rest is the cell graphs (+7.7 GB).
- **RAM crash on Colab during training (seed 1, epoch 2).**
  - After every epoch `GEARS.train()` scores the model on the **whole training set** (~50,000 cells × 5,045 genes, kept in Python lists): ~4 GB on top of the ~9.5 GB of data. Epoch 1 fit; epoch 2 crashed the 12.7 GB runtime. The local smoke test did not catch it because its training set was tiny.
  - Fix: during training, that per-epoch *training* score uses 100 random batches (3,200 cells). It is only printed; model selection uses the **validation** score, which is unchanged. The training itself is unchanged too (the shuffled loader draws the same random numbers either way).
  - Same risk for the final test predictions (~25,000 cells): they are now summed per perturbation batch by batch (`mean_predictions`), checked against GEARS's `evaluate` on the smoke test.
- **RAM crash on Colab, second cause: the co-expression graph.**
  - GEARS builds it inside `model_initialize`, while the 8.4 GB of cell graphs are in memory, and the build needs ~3.2 GB more (measured with the seed-1 split: peak 11.6 GB, over Colab's limit with its own overhead).
  - Fix: the notebook builds it **before** loading the cell graphs (`build_coexpression`), with GEARS's own function, the same inputs and the same file name; GEARS then reads the file. Checked locally: the file is identical to the one GEARS builds itself (6,364 edges), GEARS does not touch it, and the peak drops to 4.1 GB at build time and 9.5 GB later. A file is reused only if it was built in the same session; otherwise it is deleted and rebuilt, as before.
- **pandas/scipy compatibility.** GEARS indexes a sparse matrix with a pandas Series, which current scipy rejects. A two-line patch gives the Series a `nonzero` method; the result is unchanged.
- **Determinism.** GEARS does not set seeds, so we set them. GPU kernels can still give tiny run-to-run differences.

**Local smoke test (agent).** A tiny split (5 train, 2 val, 3 test labels), 1 epoch, on CPU, using the same code end to end:
- load peak 8.4 GB, run peak 9.6 GB;
- the co-expression file was rebuilt under the run's own name;
- `predictions.npz` has the expected shapes: 3 test perturbations × 5,045 genes, plus control mean and cell counts;
- the test groups were recomputed correctly.

It only proves that the pipeline works; the numbers mean nothing after 1 epoch on 5 perturbations.

**Runs done.** All 9 runs finished on Colab T4s, run by the four of us. Training time **59-72 min** per run (100 %: 69-72 min; 50 %: 62-64; 25 %: 59-61), peak RAM 8.6-10.9 GB. Table: `results/evaluation/gears_runs.csv`.
- **Problems on the way:** free GPU quota ran out (→ runs reassigned); twice a session silently fell back to CPU (~40× slower; seen in the *Resources* panel: no "GPU RAM"), stopped and restarted on a T4; a Google account without the Drive shortcut wrote to a new empty `virtual_cells` folder and GEARS tried to re-download the data (stopped). None of these runs was kept.
- **Agent check of every run,** before copying it into the repo: split identical to `results/splits`, test perturbations = test set, genes = data genes, no NaN, true means = cell means recomputed from the data (max error ~7e-6), 20 epochs on a Tesla T4, code commit `33550aa` (seed 1 × 100 % used `2cb037f`, identical at 100 %: the option (c) change only affects 50 / 25 %).
- **In the repo:** `results/gears/<run>/meta.json` + `predictions.npz` (28 MB in all). `model.pt` stays on Drive; `split.pkl` is not needed (identical to the repo split).

**Checks for the team:**
- ☑ read `train_one_run` in `src/virtual_cells/gears_run.py`: the co-expression graph is rebuilt from this run's training cells only, and no pretrained weights are used;
- ☑ after the runs, the table in notebook §4 (time per run, RAM, GPU) goes into the Human Feedback.

## Step 6 - Evaluation and scaling
**What.** [notebooks/05_evaluation.ipynb](../notebooks/05_evaluation.ipynb) scores the 9 GEARS runs with the same Δ, DE gene groups and metric code as the baselines, and compares them per difficulty group, per gene group and per fraction. CPU only, ~10 s after loading the data. Outputs: `results/evaluation/`.

**How.**
- `virtual_cells.evaluate.pooled_deltas`: GEARS stores mean predicted / true expression per test **label**; the two labels of a single (`A+ctrl`, `ctrl+A`) are combined weighted by their cells, then Δ = mean - control mean (tested in `tests/test_evaluate.py`).
- Checks per run (asserts): test perturbations = split test set = baseline test set; same genes; **true Δ of GEARS = Δ from the data** (max error 1e-5), so GEARS and baselines are scored against the same truth.
- Difficulty groups recomputed from each run's training set (as for the baselines).
- **Assumption (agent, to confirm):** the reference baselines for "GEARS's advantage" were fixed from the method (§6), not picked from results: perturbed mean in every group, additive for 0-unseen pairs. The advantage is a paired difference on the same perturbations.

**Results (100 %, mean ± s.d. over 3 seeds).** Full tables: `results/evaluation/summary_main.csv`, `advantage_by_group.csv`.

| Group (n, mean over seeds) | MSE strong: GEARS / perturbed mean / additive | Pearson all genes: GEARS / perturbed mean / additive |
|---|---|---|
| 0 unseen (13) | 0.146 / 0.567 / **0.057** | 0.70 / 0.60 / **0.93** |
| 1 unseen (49) | **0.236** / 0.514 / - | **0.58** / 0.55 / - |
| 2 unseen (13) | **0.367** / 0.517 / - | 0.50 / **0.58** / - |
| single unseen (26) | **0.222** / 0.243 / - | 0.43 / **0.50** / - |

n differs per seed (seeds 1 / 2 / 3): 0 unseen 15 / 15 / 9, 1 unseen 44 / 51 / 52, 2 unseen 12 / 14 / 13, single 26 (`results/splits/summary.csv`); the table shows the mean (point raised by the Step 7 review).

- **Research question: yes, the advantage shrinks.** GEARS - perturbed mean on MSE strong: 0.42 → 0.28 → 0.15 → 0.02 (0 / 1 / 2 unseen / single). On Pearson over all genes GEARS is ahead only for 0 and 1 unseen, behind for 2 unseen and singles.
- **Additive beats GEARS on the 0-unseen pairs** on every metric.
- **Unexpected (agent found it, needs a team check):** GEARS's MSE on non-responsive genes is ~6× that of perturbed mean in the three pair groups (0.0039 vs ~0.0006) and ~2.6× for unseen singles (0.0013 vs 0.0005). (Agent error corrected during the human-feedback checks: an earlier version said "the same in every group", which holds only for the pairs.) ~72 % of it is a per-gene offset shared by all test perturbations in seed 1 (56 % in seed 2, 66 % in seed 3); share = Σ_g n_g·r̄_g² / Σ r², with r = predicted - true Δ on the non-responsive genes of the 100 % test perturbations and r̄_g the mean of r for gene g (recomputed after the Step 7 review). Mean predicted Δ on these genes +0.031 / +0.020 / +0.026 vs true +0.003. The truth is verified, so we read it as a property of the trained model, not an evaluation bug; we could not test this further without re-running GEARS.
- **Scaling: GEARS is almost flat** across 25 / 50 / 100 % of the training pairs (only 1 unseen improves, MSE strong 0.27 → 0.24); additive is flat by construction.
- Gene groups: GEARS improves over perturbed mean on the **weak** genes for 0 and 1 unseen (Pearson 0.80 vs 0.67; 0.70 vs 0.62), not for 2 unseen and singles.

**Checks for the team:**
- ☑ Metrics on Δ, with the gene groups taken from the pooled Wilcoxon lists (read `05_evaluation.ipynb` §1-2 and `evaluate.py`; run `pytest`).
- ☑ Scaling: the test set is fixed, the subsets are nested, and the groups are recomputed for each subset.
- ☑ Confirm the reference baselines (perturbed mean; additive for 0 unseen) and the paired "advantage".
- ☑ The non-responsive offset: look at one run (e.g. `seed1_frac100`) and decide how the report presents it.

**Reproducibility.** The README now has *Reproduce the main results*: level 1 (01 → 02 → 03 → 05, CPU, minutes) recomputes every table and figure from the committed GEARS predictions; levels 2-3 retrain GEARS on a GPU (~75 min per run, ~10 GPU-hours for all 9). Checked by the agent: rerunning 02, 04 (baselines, now 03) and 05 locally regenerates identical CSV files (only the `code_commit` field of the split JSON files changes).

## Step 7 - Critical review
- Review by a **separate agent**: GitHub Copilot (agent mode) in VS Code, new empty chat, started by the team with the prompt [reviews/review1_prompt.md](reviews/review1_prompt.md) (read-only, code before docs, recompute headline numbers, investigate the non-responsive offset). The prompt overrides `CLAUDE.md` so the reviewer would not edit the docs. Report: [reviews/review1_report.md](reviews/review1_report.md) (written outside the repo, one level higher than planned because of the prompt's `../`; moved into `docs/reviews/` by decision of the team, so the team and the professor can read both reviews). `git status` clean afterwards: the reviewer changed nothing in the repo.
- **Reviewer's verdict:** no bug that invalidates a result. Split, pooling, true Δ (max error 7e-6 vs the data), baselines and metrics consistent; 39 tests pass; co-expression per run; scaling subsets nested with singles kept.
- **Findings and the agent's (Claude Code) check of each.** Fix / state / reject is the team's decision (R14):

| # | Finding (reviewer) | Agent check | Proposed action |
|---|---|---|---|
| 1 | HVG selection on all cells contradicts "test data never used for gene selection" | True; already a team decision (Steps 1-2) to state it as a limitation. The rule in 02 §3 is about our own code | State it in Methods + Limitations; reword the rule in 02 as "in our pipeline" |
| 2 | "~72 % offset" has no formula | The number is right (72 % seed 1) but the formula was not written and only seed 1 was given | Done: formula and all 3 seeds added to Step 6 |
| 3 | "12 perturbations with < 20 significant DE genes" (Human Feedback on Steps 1-2) vs 5 in 02 | Both true: 12 on the per-label lists (before pooling `A+ctrl`/`ctrl+A`), 5 on the pooled lists used by the metrics (more cells → more power) | Report uses 5; team's text not changed (see Report notes) |
| 4 | Group n = mean over seeds, not fixed | True | Done: per-seed n added under the Step 6 table |
| 5 | Trend 0.42 → 0.28 → 0.15 → 0.02 without CI or test | True: 3 seeds, 9-15 perturbations in two groups | Done (the team asked for it): bootstrap CIs in `05` §5b, see below |
| 6-8 | Groups, reverse pairs, scaling: correct | - | Optional: assert that no pair appears in both orders |
| 9-10 | Tests miss ties / NaN DE / < 20 significant genes; no test against the real data | True | Optional small tests |

- **Limits of the review** (agent's reading): it did not really audit the GEARS patches and `mean_predictions` (§2 of the prompt), nor that baselines use training Δ only (§3), and it computed no confidence interval. These parts rely on the Step 4-5 checks and the team's checks (R10, R11).
- **Bootstrap CIs (decided by the team, written by the agent).** `evaluate.bootstrap_advantage` + `05_evaluation.ipynb` §5b → `results/evaluation/advantage_bootstrap.csv`. 10,000 replicates; test perturbations resampled within each seed and group; the 3 trained models fixed; seed 0. Added after seeing the results, but it changes no metric, reference or group: it only adds uncertainty to §5. One new unit test (40 pass). What it does and why, in plain words: [02 §7](02_methods_and_workflow.md#7-metrics).
  - MSE strong vs perturbed mean: 0.42 [0.31, 0.56] → 0.28 [0.22, 0.34] → 0.15 [0.10, 0.21] → 0.02 [-0.002, 0.05]. Every drop between neighbouring groups has a CI above 0 (0 → 1 unseen just: [0.01, 0.29]). Singles: GEARS ≈ perturbed mean.
  - Pearson all vs perturbed mean: +0.09 [0.03, 0.16] / +0.03 [-0.002, 0.06] / -0.08 [-0.11, -0.05] / -0.07 [-0.10, -0.04].
  - Additive vs GEARS, 0 unseen: GEARS worse, CIs well below 0 (MSE strong -0.09 [-0.12, -0.05]).
  - **Assumption (agent):** the CI covers which perturbations are in the test set, not training noise (3 seeds only); no correction for multiple comparisons (22 intervals). State both in the report.
- **Second review round (requested by the team):** prompt [reviews/review2_prompt.md](reviews/review2_prompt.md) for the parts the first review did not cover: GEARS patches and `mean_predictions`, baselines on training Δ only, the new bootstrap. Report: [reviews/review2_report.md](reviews/review2_report.md).
- **Second review (Copilot, new chat).** Report [reviews/review2_report.md](reviews/review2_report.md); `git status` clean afterwards. No bug found. Verified independently: GEARS defaults, from scratch (no `load_pretrained`), the patches do not change loss, training batches or validation-based epoch selection; co-expression graph from each run's training conditions only; `ctrl_mean` identical to the data (error 0.0); perturbed mean recomputed exactly (error 0.0); bootstrap reproduced, and with another seed (12345) no CI changes side of 0. Four minor findings, agent check and action:

| # | Finding | Agent check | Action |
|---|---|---|---|
| b1 | `test_batch_size=128` is ignored by GEARS 0.1.2 (validation and test use batch 32) | True (`gears/pertdata.py`, test loader built with `batch_size`). Predictions are summed per batch, so no effect | Comment in `gears_run.py`; stated in notebook 04, README *Limitations* and Report notes |
| b2 | "not a chance effect" over-claims: the bootstrap keeps the models fixed | Agree | Reworded in `05` §5b and §8 ("robust to which test perturbations were drawn") |
| b3 | 22 intervals without multiple-comparison correction | Already stated | Kept in Report notes and README |
| b4 | Light per-epoch training evaluation (100 batches) does not change training or selection | Agree | None |

- ☑ Team: decide on each finding (Human Feedback "about Step 7").

## Supporting work - repository restructuring and report figures
Asked by the team (plan: human feedback → restructuring → report); done before the team started the human feedback, so the paths in the docs are final.
- **Notebooks renamed to execution order:** `03_gears` → `04_gears_training`, `04_baselines` → `03_baselines` (`git mv`, history kept). Every path in README, docs, notebooks and `TEAM_GUIDE_running_GEARS.md` (outside the repo) updated; older entries in this file were updated only in their paths.
- **One command:** `Makefile` with `make results` (01 → 02 → 03 → 05) and `make test`; approved by the team. Measured: 78 s with cached data; 40 tests pass. Every CSV regenerated identically (only the EDA timings and the split JSON `code_commit` change; both restored). Agent error found by the team during the human-feedback checks (R16C): the Makefile called `python -m jupyter nbconvert`, which takes `jupyter-nbconvert` from the PATH, so with another Python environment active the notebooks ran in that environment and the first cell failed; the agent's run instructions had passed `PYTHON=` without activating the project environment. Fixed: `python -m nbconvert` always uses the Python given to make.
- **Tables vs figures:** `results/` keeps tables and GEARS predictions; all figures moved to `figures/` (`eda/`, `baselines/`, `evaluation/`). The old evaluation figures were replaced by numbered report figures.
- **New report figures (notebook 05, CPU):**
  - fig1: design, with the test groups and their sizes per seed;
  - fig2: main results;
  - fig3: advantage with bootstrap CIs and the per-seed means;
  - fig4: gene groups;
  - fig5: typical examples of predicted vs true Δ;
  - fig6: non-responsive offset, now with its formula and all 3 seeds computed in the notebook;
  - fig7: scaling. Agent error found by the team during the human-feedback checks: the legend's lines were too short, so the dashed "perturbed mean" lines looked solid like GEARS. Fixed: two legends (colour = test group, line style = method); the plotted values are unchanged.
- **Assumption (agent, for fig5):** the example of each group is the test perturbation with the **median** GEARS Pearson (seed 1), a rule fixed in the code, so the examples are typical and not chosen by eye.
- **README rewritten** in the style of a reference repository suggested by the team: question and short answer, *Quick start* (read the results / install / reproduce), main results table, design with the leakage safeguards, structure, Colab, reproducibility, limitations.
- **GEARS training curves: not available** (decided by the team: state it as a limitation). The per-epoch log was only printed on Colab; `meta.json` has no losses. Getting them would need all runs again (~10 GPU-hours).
- **Human-feedback guide** moved into `03_human_feedback_todo.md` (who does what, how to write a check, template), so the team has to look at 3 files at most.
- **Privacy pass before submission (asked by the team):** absolute paths of a team member's computer removed from the saved notebook outputs and from the links of `reviews/review1_report.md` (note added at its top; text unchanged); the setup cell of every notebook now calls `virtual_cells.hide_local_paths`, so printed paths and warnings show `<repo>` and `~` however the notebook is run (Jupyter, VS Code, `make`), and `tests/test_privacy.py` fails if a saved notebook shows a home folder (`make test`: 46 tests pass; a full `make results` rerun gave clean outputs and identical tables and figures); one personal detail removed from Step 5. No secrets or tokens were found in the tracked files. Still visible to anyone with access: the commit author e-mail and older file versions in the git history (see R17).
- **Human-feedback checks:** the agent guided the team through them one item at a time (what to open, what to run, where to write). The checks and the feedback text are the team's.
- ☑ Team: look at the 7 report figures (Human Feedback "about the restructuring and the report figures").

## Supporting work - report draft check and final consistency pass
Asked by the team before the submission.
- **Report draft:** the agent compared the team's draft report with the results files and the papers, and made a copy with its corrections as tracked changes, to accept or reject one by one. Main corrections: the GEO accession and the GEARS acronym; the scaling experiment (a fraction of the training pairs, all singles kept, so the difficulty groups stay the same); "lower MSE" limited to the top-20 DE genes; the Pearson and Jaccard comparisons per group, with the numbers; the description of the example figure; the comparison with the GEARS paper, whose baselines did not include the perturbed mean; the Norman 2019 and Systema references added; the AI-agent paragraph (Claude Code, Copilot as reviewer). Text written by the agent in the report must be declared in the agent development record.
- **Consistency pass of the repository:** 46 tests pass, every relative link resolves, and the numbers in the README, [02_methods_and_workflow.md](02_methods_and_workflow.md), notebook 05 §8 and the Report notes match the CSV files. Fixed:
  - notebook 05 §8: the Pearson advantage for unseen singles is -0.07, not -0.08;
  - wording left from the original scaling plan ("fraction of the training perturbations") in notebooks 03 and 04 and in `gears_run.py`: now "training pairs, all singles kept". Notebook 03 also said the group sizes change with the fraction; they do not;
  - the x-axis label of `figures/baselines/scaling.png` (notebook 03 rerun; tables unchanged);
  - the status table in 02 (team checks done) and "dated entries" in `docs/00_README.md`.
- **Figures changed at the team's request** (legends and bins only, the numbers are the same):
  - fig2 (report Figure 1): readable legend names ("no change (MSE only)", "perturbed mean", "matching mean" and "additive" marked "pair, 0 unseen only"), one legend above the panels;
  - fig5 (report Figure 4): legend moved above the panels, so it hides no point;
  - `figures/eda/top20_overlap_gears.png` (not in the report): one bar per k/20. The old bin edges fell exactly on the values k/20, so some bars were merged and others looked empty; the median (0.80) does not change.
  - Notebooks 01 and 05 rerun: every other figure and CSV file is identical (only the EDA timings change). In the final report these are Figures 2 and 5 (the design figure became Figure 1).
- **Not changed:** fig3 (per-seed dots) and fig6 (colours of the right panel) need their caption; in the EDA PCA/UMAP figure the legend covers a few points; a harmless FutureWarning in notebook 05.
- **Report updated on Drive meanwhile:** the team then filled in "Group contributions" in the report; the agent re-applied the same corrections to that version (no other text had changed).
- **File name and hyphens:** this file was renamed from `01_development.md` to `01_agent_development_log.md` (decided by the team: the agent development record cites it as the full log), with every reference updated; typographic dashes in 01 and 03 replaced by plain hyphens (asked by the team).

---

# Human Feedback
The team's own words, in the order of the workflow steps. Each entry says which part it is about.

### About Step 0 (EDA plan)
We have given the agent a claude.md file based on the project notes made until that moment (presentation material, notes about GEARS, critical assumptions and such).
We checked the plan for the EDA made by the agent, looking for mistakes or misunderstandings.
The scope rule for the EDA being on the whole dataset it's ok, not causing data leakage in any way since nothing it shows drives a decision of the model.
We confirm the rule regarding the Wilcoxon rank-sum test to define the top 20 DE genes, to be verified during the EDA by the agent, which looks for it in the GEARS code. → Checked during the EDA: GEARS uses a t-test for its own DE lists; we keep the Wilcoxon test for our metrics (see the Human Feedback on Steps 1-2).

### About Steps 1-2 (EDA results and decisions)
We checked the results from the EDA made by the agent.
- **Summary results:** we checked the summary results of the EDA (`results/eda/summary.csv` and figures) and reviewed their correctness, which is OK for the current state of the work. The numbers produced by the control cell at the end of the notebook, run on Colab, also match: the first 7 match `results/eda/summary.csv`, and the 8th (Δ KLF1 in KLF1+ctrl = 0.905) matches `crispra_check.csv`.
- **Cell line:** the file labels the cells as A549. We checked the marker-gene evidence added by the agent (red-blood-cell markers HBZ, HBG2, GYPA, GYPB in > 93 % of control cells, lung markers absent) and agree that the cells are K562. Decision: mention the wrong label in the report as a data-quality issue.
- **Minimum cells:** we decided not to filter perturbations measured on few cells, because the minimum is 49 cells, which we think is a reasonable amount (filters are usually applied at 5-10 cells). It is also the choice made in the GEARS paper. Decided before seeing any result.
- **DE genes:** the agent found in the GEARS code that GEARS computes its DE lists with a t-test (this answers the check left open in Step 0). We keep our Wilcoxon lists for all metrics; they share about 80 % of the top-20 genes with GEARS's lists. 12 perturbations have fewer than 20 significant DE genes because their effect is weak; for those, the top-20 also contains genes that don't really change, and the "weak" group is empty. Decision: keep the fixed top-20 rule and mention these 12 perturbations in the report. 
- **Gene selection (HVG):** the GEARS authors kept only 5,045 genes as "highly variable genes", and this selection was made using all the cells, including cells of perturbations that will later be in the test set. So if a gene changes a lot only when a test perturbation is applied, it is more likely to be on the list. We can't fix it, because the GEARS file no longer contains the other ~25,000 genes, and we can't measure its effect either. It affects all methods equally, so it doesn't touch the comparison between GEARS and the baselines, which is our research question. Decision: state it in the Limitations of the report (telling the supervisor is optional).
- **Double labels:** we decided to treat `A+ctrl` and `ctrl+A` as the same perturbation, since it is the same experiment (Δ correlation 0.93) → both labels will always go into the same split, and their cells will be pooled when computing Δ and the DE genes.
- **CRISPRa exceptions:** the target gene went up in 98.3 % of cases. We checked the 7 exceptions and decided to keep them and list them in the report, since after a closer analysis:
  - ZBTB25 accounts for 3 of the 7. It fails in every condition it appears in, with Δ ≈ 0: its activation most likely didn't work (probably a weak guide). It is still a valid test case (the right prediction is "almost no change").
  - CKS1B is the only clear decrease (-0.19).
  - CELF2, C3orf72 and PLK4 are essentially zero (\|Δ\| < 0.035), which is just noise.

### About Steps 1-2 (pooled labels, DE genes recomputed)
Perturbation pooling: It's to be noted that after pooling A+ctrl and ctrl+A, the merged perturbations now have more cells, so the test finds more DE genes.
After pooling, only 5 perturbations (instead of the pre-pooling 12) have fewer than 20 DE genes (PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL). Those 5 are the ones the metrics and the report use. We read the methods for the wilcoxon test and the pooling and saw that they passed the sanity check in the notebook.

### About Steps 1-2 (notebook explanations)
We reviewed the revised Markdown cells in the EDA notebook. They now explain the purpose of each section, how to interpret its tables and figures, and why the results matter for the next steps. This makes the notebook easier to follow without having to infer the rationale from the code.

### About supporting work (local environment)
Local python environment works fine, the current requirements are listed correctly.
We also tested the EDA run on Colab: the EDA notebook runs smoothly to completion in 17 minutes and 45 seconds (1065 s, up to the cell that saves the outputs), of which `load` 43.7 s, `delta` 0.4 s, `wilcoxon` 4.4 s, `wilcoxon_pooled` 798.6 s and `pca_umap` 141.3 s. The remaining 77 s are the setup (installation, Drive mount, clone, download). Since the first Wilcoxon test takes so little time, we know that this later run of the EDA used a cached result of that test, from a previous run. The pooled Wilcoxon test (`wilcoxon_pooled`) was computed from scratch and takes most of the time, so a run with no cache takes longer.
The RAM usage of the notebook reached a peak of 5.5 GB.
We also checked that the results summary produced by a later execution of the notebook on Colab matches the one in the repository (`results/eda/summary.csv`).

### About supporting work (README, Colab fix, docs in one folder)
We reorganised the documents that support the implementation in perspective of the final report: now there are only 3 docs: 
- the **readme** is a one liner to explain what each document does; 
- the **development** file reports every step as agent work + human feedback and also reports all the critical decision/important notes that may emerge during the process of implementation;
- the **methods and workflow** file explains the technical state of the project

We confirmed that \_download sends a User-Agent header with each request.

It writes to a .part file first and renames it to the destination only after the download completes successfully.

### About Step 3 (split and leakage checks)
We checked how the difficulty groups were assigned and compared them with GEARS's original labels.

We found that:
- The groups should be based on the **final training set**, not GEARS's original labels.
- For example, in seed 1, AHR+KLF1 is a test perturbation. AHR is in the training set, but KLF1 is only in validation. This means it belongs in the one-unseen-gene group.
- We also checked the split summaries for all three seeds.
- The baseline notebook uses the same saved splits and only uses training data for its predictions.

**Decision:** We agree with the updated difficulty-group assignment and using the same splits for GEARS and the baselines.

We chose three seeds as a practical balance: they allow us to report mean ± standard deviation while keeping compute manageable on the free Colab T4s; each run took about an hour.

We use seeds 1-3 consistently for both the perturbation split and GEARS training; this is a compute-budget choice, not a claim that three seeds capture all variability.

We compared the three seed-1 pairs in `test_groups.csv` with their single perturbations in `split_seed1.json`. We checked by hand CNN1+MAPK1 - both singles in train (0 unseen); BCL2L11+BAK1- BAK1 in train, BCL2L11 in test (1 unseen); DUSP9+KLF1 - DUSP9 in test, KLF1 in val (2 unseen). The counts match our groups; DUSP9+KLF1 is `pair_2_unseen`, while GEARS labels it `pair_1_unseen`, because neither single is in the final training split.

We verified in (`results/eda/perturbations.csv` and `results/splits/summary.csv`), and indeed GEARS dropped 7 conditions, these can be tracked back to 3 different genes present in these conditions:
- IER5L, it dropped 3 conditions with this gene, it's not very clear why this has been dropped.
- KIAA1804, this apeard in one condition and was dropped, likely because this is an alternative/ older name for MAP3K21 (which was the one likely used in the GO graph) and thus not recognised.
- RHOXF2BB, this also appeared 3 times and was dropped 3 times, this is most likely a typo and should be gene RHOXF2B, and thus wasn't recognised. 

This accounted to about 1848 cells dropped or around 2% of the dataset. If possible, in the future it would be better to keep these perturbations by renaming them to have more data.  

We also confirmed in (`notebooks/02_split.ipynb`§4) that indeed when using our own labels in each seed some test perturbations changed group (from 0 or 1 unseen to 1 or 2 unseen respectively).

### About Step 4 (baselines and metrics)
We checked the baseline and metric implementations in `baselines.py` and `metrics.py`.

A few things we confirmed:
- The baselines only receive training perturbations, so test data is not used to make predictions.
- The additive baseline predicts a double perturbation by adding the effects of its two single perturbations.
- The metrics use the top 20 DE genes as the strong genes. A predicted Δ of exactly 0 counts as an incorrect sign, and the Jaccard score is 0 when the prediction is no change.
- We also ran the baseline and metrics tests (4 passed).

By hand:
- Pair: CNN1+MAPK1, seed 1, 0-unseen group. Both singles are in train.
- Gene: ENSG00000130176, i.e. CNN1 itself. This makes sense: it is the gene activated by CRISPRa.
- Δ\_CNN1 = 1.1730, Δ\_MAPK1 = -0.0207, sum = 1.1524, additive prediction = 1.1524.
- The maximum difference over all 5,045 genes is 1e-16, i.e. only numerical rounding.

Decision: We chose option (c) for the scaling experiment: keep all training singles and only subsample the training pairs. This keeps the difficulty groups comparable across fractions, so we can focus on the effect of having fewer training combinations.

### About Step 5 (GEARS: plan, code and runs)
- We verified that the co-expression graph is rebuilt for each run from training-control and training-single-perturbation cells, using a run-specific cache filename.
- We confirmed that Python, NumPy and PyTorch are seeded before model initialization, and found no load_pretrained call in the training code or notebook.
- We checked that the settings match GEARS defaults: hidden size 64, 20 epochs, learning rate 1e-3, batch size 32 and weight decay 5e-4; cell-gears 0.1.2 ignores the configured test batch size of 128.
- The compatibility and memory fixes leave optimization and validation-based model selection unchanged; the co-expression cache fix is model-relevant because it prevents reusing a graph from another run.
- For seed 1, the metadata records 20 epochs, learning rate 0.001 and a Tesla T4; train/validation/test label counts (138/31/107) match the split summary.
- We compared the nine runs with the overall Step 5 ranges: training took 58.72-71.85 minutes (59-72 minutes rounded), peak RAM was 8.6-10.9 GB, and all runs used a Tesla T4.
- For each seed, the 25% run trained faster than the corresponding 50% and 100% runs; peak RAM did not decrease consistently as the training fraction decreased.
- We distributed the runs across the four free Colab accounts and ran them in parallel, saving the results to a shared Google Drive folder.

Run log (`results/evaluation/gears_runs.csv`):

| Run | Seed | Training pairs | Training (min) | Total (min) | Peak RAM (GB) | GPU |
|---|---|---|---|---|---|---|
| seed1_frac100 | 1 | 100 % | 71 | 72 | 10.8 | Tesla T4 |
| seed1_frac050 | 1 | 50 % | 63 | 64 | 8.6 | Tesla T4 |
| seed1_frac025 | 1 | 25 % | 59 | 60 | 10.9 | Tesla T4 |
| seed2_frac100 | 2 | 100 % | 72 | 73 | 8.6 | Tesla T4 |
| seed2_frac050 | 2 | 50 % | 63 | 64 | 10.9 | Tesla T4 |
| seed2_frac025 | 2 | 25 % | 59 | 60 | 10.0 | Tesla T4 |
| seed3_frac100 | 3 | 100 % | 69 | 70 | 10.7 | Tesla T4 |
| seed3_frac050 | 3 | 50 % | 62 | 63 | 10.6 | Tesla T4 |
| seed3_frac025 | 3 | 25 % | 61 | 62 | 10.7 | Tesla T4 |

### About Step 6 (evaluation and scaling)
- We confirmed that pooled_deltas combines the two labels of a single perturbation using cell-count weighting and subtracts the control; the focused tests passed (3 tests).
- By hand, CDKN1A’s two labels had 144 and 131 cells (275 total); the supplied check matched at Δ = 0.0, and an additional non-zero HBZ check matched at Δ = 1.0216744.
- The saved checks in the evaluation notebook verify that GEARS and the baselines use the same test perturbations, genes and true Δ; the saved outputs show no errors. We inspected the outputs without rerunning the notebook.
- Across scaling fractions, n_test stays fixed per seed (97, 106 and 100); the group-count table is also unchanged within each seed. The nested-subset test passed (1 test).
- We agree with the pre-specified references: perturbed mean for every group and additive for 0-unseen pairs; the advantage is compared pairwise on the same perturbations.

We can see in `results/evaluation/summary_main.csv` that the MSE for the unresponsive genes is about 6 times higher for GEARS than for **no_change** and **perturbed_mean** in the three pair groups (0.0039 vs 0.0006-0.0007), and for the unseen singles it is 2.6 times higher than **perturbed_mean** and 4.4 times higher than no_change (0.0013 vs 0.0005 and 0.0003). This is most likely a limitation of the model instead of a finding. The fact that GEARS is worse in predicting genes that don’t change could be because the measurement of their expression will never be 1:1 the same in perturbed vs unperturbed state,it might be that GEARS learned these differences and overpredicts expression changes in unperturbed genes and thus classified these genes as weakly perturbed instead of unperturbed. Looking at `fig6_nonresponsive_offset.png` also shows us that a large part of the MSE is explained by the per gene offset, and thus isn’t random noise.

### About Step 7 (critical review)
We went through the findings from the two independent Copilot reviews and checked the points relevant to our biological interpretation.

A few important corrections were identified:
- The original gene selection included all cells, including test cells. We therefore need to mention this as a limitation.
- The correct number of perturbations with fewer than 20 significant genes is 5, not 12, after pooling the two labels of the same perturbation.
- The number of perturbations per difficulty group varies between seeds, so we should report the ranges rather than a fixed average.

We also considered the bootstrap confidence intervals. They give us a better idea of how sensitive the results are to the test perturbations, but they do not include variation between independently trained models.

Decision: We agree with these corrections and limitations and will make sure the report does not overstate the results.

Correction :  The report wording and numbers should reflect these findings.

- **Finding 1 (gene selection):** covered in the above paragraph
- **Finding 2 (Non-responsive offset):**\
  We checked this together with R13. The offset formula and results for all three seeds are documented in Step 6.
- **Finding 5 (Bootstrap code):**\
  We verified that the bootstrap resamples test perturbations with replacement within each seed and group, while keeping the three trained models fixed. It uses 10,000 replicates with seed 0 and calculates 95% percentile intervals.\
  The synthetic bootstrap test passed (1 passed, 2 deselected).\
  We checked that the pair_0_unseen strong-MSE estimate is 0.421082 in both CSV files.
- **Finding 5 (Bootstrap wording, b2, b3):**\
  The CIs show how results change when test perturbations are resampled; the models and splits stay fixed. For MSE strong, all group differences exclude zero; GEARS’s advantage over perturbed mean excludes zero for 0/1/2 unseen groups, but not for singles. For Pearson, the 0-1 and 2-single differences include zero; GEARS’s advantage is above zero for 0 unseen, unclear for 1, and below zero for 2 and singles. Additive is better for 0-unseen pairs on both metrics. The 22 intervals are unadjusted.
- **Finding 6 (difficulty groups):**\
  Confirmed: a gene is "seen" only if its single perturbation is in training. This matches the protocol and the manual R3 check. Decision: no code change.
- **Finding 7 (reverse-order pairs):**\
  The split check catches A+B and B+A assigned to different splits. The data check found no pairs listed in both orders. If both orders were in the same split, that would not be split leakage, but could duplicate a perturbation. Decision: no extra assertion for the current dataset.
- **Finding 8 (scaling):**\
  Confirmed: all training singles and validation/test are kept; training pairs are subsampled, with all cells for each retained perturbation. Therefore the number of training cells also changes. The full split test suite passed (10 tests). Decision: no code change; clarify this in the report.
- **Finding 9 (Metric edge cases):**\
  We confirmed that “strong” is defined by rank ≤20, regardless of adjusted p-value, as agreed. The existing test does not cover every edge case, but we found no demonstrated issue requiring code or test changes.
- **Finding 10 (Test coverage):**\
  We reviewed the four reported gaps against the checks already completed: true Δ was independently verified, reverse-order pairs were checked in the three splits, co-expression cache isolation was checked in R9 and enforced per run, and the offset was recalculated for all three seeds. We decided not to add duplicate or data-dependent tests to the standard test suite.
- **Finding b1 (Test batch size):**\
  We confirmed that GEARS 0.1.2 ignores test_batch_size=128 and uses batches of 32 for validation and test. In evaluation, predictions are computed per cell and then averaged by condition, so the batch size does not meaningfully change them. The README limitation is sufficient; no code change or retraining is needed.
- **Finding b4 (Light training evaluation):**\
  We checked that the 100-batch limit applies only to the training-set score printed after each epoch. Training updates are unchanged, and the full validation set is still used to select the best epoch. No code change or retraining is needed.

### About the restructuring and the report figures
We looked through the seven evaluation figures and checked whether they matched the results described in the README and evaluation notebook.
- Figures 1-3 explain the experimental design and main findings, including the bootstrap confidence intervals.
- Figures 4-5 show the results across gene groups and examples of individual perturbations.
- Figure 6 illustrates the unexpected offset in predictions for non-responsive genes.
- Figure 7 shows the scaling experiment.

We also checked how the examples in Figure 5 were selected. The notebook uses the perturbation with the median GEARS Pearson correlation in each group (seed 1, 100% training pairs), rather than choosing the best-performing examples.

Decision: The seven figures cover the main results and are consistent with the evaluation notebook. Figure 4 should be checked for readability in the final report.
- We noticed that in the legend for Fig. 7, the lines for GEARS and the "perturbed mean" appeared identical; the agent corrected this, and we have since re-examined the figure. This serves as a good example of supervision for the report.

**Reproducibility run**:

We ran *make results* from a clean clone on a Linux laptop (16 CPU cores, 30 GB RAM, CPU only), using the project’s Python 3.11 environment. The cold run downloaded about 2.4 GB and finished in 5 min 24 s, within the README’s 5-10 min estimate. The agent’s cached test-clone run took 64 s. The first attempt failed because the Makefile did not use the supplied PYTHON= path and selected an environment without the project dependencies; this was a Makefile issue, later corrected. In the clean clone, git status showed only the expected notebook, timing and split code_commit changes; all other CSVs and figures were regenerated identically.

---

# Report notes
Material for the report, in the order of the work. Each note says which report section it is for.

## Scope of the EDA (Methods)
- The EDA was run on the full dataset, before the split, as a description only. No model, gene or hyperparameter choice was based on it.
- Suggested sentence: *"The exploratory analysis was descriptive only and did not inform any modelling choice."*

## Data and EDA findings (Data, Exploratory analysis)
**Dataset.** Norman et al., *Science* 2019 (GEO GSE133344), in the version processed by GEARS (`perturb_processed.h5ad`, Harvard Dataverse).

| Item | Value |
|---|---|
| Size | 91,205 cells × 5,045 genes, log-normalised, 91.9 % zeros |
| Control cells | 7,353 |
| Perturbed genes | 105 distinct |
| Single-perturbation labels | 152 |
| Double perturbations | 131, all with both singles in the data |
| Kept by GEARS | 102 singles and 128 pairs, as in the GEARS paper. It drops 7 conditions whose genes are not in its GO graph (IER5L, KIAA1804, RHOXF2BB). |

**Wrong cell-line label.**
- The file says `A549` (a lung line), but the cells are K562. The label is hard-coded in the GEARS preprocessing.
- Red-blood-cell markers are expressed in almost all control cells (HBZ/HBG2 95 %, GYPA/GYPB 93-94 %), and lung markers are absent.
- Suggested sentence: *"The GEARS-processed file labels all cells as A549; marker genes and the original publication confirm K562. This metadata error does not affect our analysis."*

**Same perturbation under two labels.**
- 47 genes appear as both `A+ctrl` and `ctrl+A`.
- Their Δ profiles agree (median Pearson 0.93, against 0.23 between different genes), so they are the same perturbation.

**Loading.** We read the `.h5ad` file directly instead of calling `PertData.load`, which peaked at ~10.5 GB RAM. We reproduce its GO filter in our code.

**EDA findings:**

| Finding | Number | Why it matters |
|---|---|---|
| Cells per perturbation | min 49, median ≈ 260-290; 1 perturbation below 50 cells | Δ is a mean over enough cells to be stable |
| Overlap of our Wilcoxon top-20 with the GEARS t-test top-20 | median 80 %, min 35 % | The choice of DE test changes the metrics a little, so we fixed one test |
| CRISPRa target gene goes up | 407 of 414 (condition, target) pairs = 98.3 %. Exceptions: ZBTB25 in all 3 of its conditions (Δ ≈ 0), CKS1B (Δ = -0.19), CELF2, C3orf72, PLK4 (\|Δ\| < 0.035) | The perturbations worked; ZBTB25 activation probably failed |
| Systematic variation | median Pearson 0.59 between a perturbation's Δ and the mean Δ of the others | Many perturbations share a common response, so the perturbed-mean baseline will be strong |
| Most genes barely move | median 95 % of genes with \|Δ\| < 0.1 | MSE over all genes is dominated by genes that do not respond, so we report per gene group |
| PCA/UMAP | perturbed and control cells overlap heavily | Effects are subtle at the single-cell level |

**DE test.** GEARS computes its own DE lists with a t-test, and uses them to select its best epoch on validation. That part stays as in the official code. All *our* metrics use our Wilcoxon lists, for every method.

## Methodological decisions and limitations (Methods, Limitations)
**Decisions:**
1. **No minimum-cells filter.**
   - The smallest perturbation has 49 cells, which is enough for a stable mean.
   - It is the same choice as GEARS.
   - It was decided before seeing any result.
   - Report the number of cells of each test perturbation.
2. **Pooled labels.** `A+ctrl` and `ctrl+A` are one perturbation.
   - Both labels always go to the same split. Otherwise an "unseen" test gene would be seen in training under its other label.
   - Their cells are pooled for Δ and the DE genes.
   - Result: 236 perturbations (105 singles, 131 pairs); median 263 DE genes per perturbation.
3. **Fixed top-20 rule.**
   - 5 perturbations have fewer than 20 significant DE genes: PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL. Before pooling there were 12; pooling gives the merged singles more cells.
   - For these 5, the top-20 includes genes that do not really change, and the "weak" group is empty.
   - We mention them instead of changing the rule. PLK4 is also a CRISPRa exception.
4. **CRISPRa exceptions are kept.**
   - Removing perturbations because of an EDA result would be data-driven selection.
   - A perturbation whose activation failed is still a valid test case: the right prediction is "almost no change".
5. **GEARS hyperparameters:** the defaults of `cell-gears` 0.1.2, read from the code.

**Limitations:**
1. **One cell line (K562).** Our conclusions are about unseen perturbations, not new cell types.
2. **Genes selected on all cells, test cells included** (inherited from GEARS).
   - The experiment measured ~30,000 genes. The GEARS authors kept the 5,045 most variable ones, computed over all cells, including the cells of our future test perturbations. So the test data influenced which genes we evaluate on.
   - It is minor: no test expression values are used for training, and each perturbation is about 1 % of the cells.
   - All methods are scored on the same genes, so the comparison between methods stays fair.
   - Absolute scores may differ slightly, and we cannot tell in which direction. We cannot measure the effect, because the other genes are not in the file.
   - Suggested sentence: *"The 5,045 genes in the GEARS-processed dataset were selected as highly variable across all cells, including cells from our test perturbations. This affects only the choice of evaluated genes, equally for all methods, so method comparisons remain fair, but absolute scores may differ slightly from a fully held-out pipeline."*
3. **Wrong cell-type label** in the data file (see *Data and EDA findings* above).
4. **Two labels for the same single perturbation**, handled by pooling.
5. **Compute:** 3 seeds instead of the 5 splits of the GEARS paper, so the confidence intervals are wider.

## Split (Methods, Results)
- We use GEARS's `simulation` split (cell-gears 0.1.2 defaults), seeds 1-3, by perturbation; ~100 test perturbations per seed (sizes per group: Development, Step 3).
- The difficulty groups are recomputed from the final training set. GEARS's own labels misplace 3-19 test perturbations per seed, because GEARS assigns the groups before carving the validation set out of the training genes. Worth a sentence in Methods, and in Discussion when comparing with the GEARS paper, whose groups were built the same way.
- The groups are small (9-15 perturbations with 0 unseen, 12-14 with 2 unseen), so report mean ± s.d. over seeds and the number of perturbations per group.

## Baselines (Methods, Results)
- Four baselines on Δ, trained on the training perturbations only: no change, perturbed mean, matching mean, additive. Same metric code for baselines and GEARS.
- First results (100 %, strong genes): additive Pearson 0.98 / MSE 0.057 on the 0-unseen pairs; perturbed mean Pearson 0.55-0.70 / MSE 0.24-0.57 on the other groups. Full table: `results/baselines/summary_main.csv`.
- Suggested sentence: *"On double perturbations whose single perturbations were both seen in training, the additive baseline already explains most of the response (Pearson 0.98 on the top-20 DE genes), so this group mainly tests whether GEARS captures non-additive interactions."*
- Scaling: with 25 % of the training perturbations, the 0-unseen group has 0-3 test pairs (see Development, Step 4). Whatever the team decides, the report must give the group sizes per subset.

## Scaling design (Methods, Limitations)
- Team decision: the scaling experiment keeps all training singles and subsamples the training pairs (25 / 50 / 100 %), because sampling all perturbations emptied the 0-unseen group (0-3 pairs at 25 %).
- Suggested sentence: *"To keep the test difficulty groups comparable across data fractions, we subsampled only the combinatorial (double) training perturbations and kept all single perturbations; the experiment therefore measures how performance depends on the number of training combinations, not on the number of perturbed genes."*

## GEARS results and compute (Methods, Results, Discussion)
- Compute: 9 runs on free Colab T4s, 59-72 min of training each, peak RAM ≤ 10.9 GB (`results/evaluation/gears_runs.csv`).
- Main result: GEARS beats the perturbed-mean baseline on the top-20 DE genes, and the margin shrinks from 0 to 1 to 2 unseen genes and is near zero for unseen single genes. On Pearson over all genes GEARS is worse than perturbed mean for 2-unseen pairs and unseen singles. For pairs of seen genes the additive baseline beats GEARS on every metric.
- Scaling: with all singles kept, 25 → 100 % of the training pairs barely changes GEARS.
- Unexpected: a per-gene offset in GEARS's predictions on non-responsive genes (Development, Step 6); explain or state as a limitation.
- Suggested sentence: *"GEARS outperformed the perturbed-mean baseline on the strongest responding genes, but its advantage decreased steadily as test perturbations became less similar to training ones (from 0.42 to 0.02 MSE units from seen-gene pairs to unseen single genes), and for pairs of genes seen individually in training a simple additive model was better on every metric."*

## After the critical review (Methods, Results, Limitations)
- Gene selection: the 5,045 genes were selected by the GEARS authors on all cells, test cells included. Our own pipeline uses no test data, but the report must not claim fully held-out preprocessing.
- DE genes with fewer than 20 significant genes: **5** perturbations on the pooled lists used for the metrics (PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL). The "12" in the Human Feedback on Steps 1-2 was counted before pooling `A+ctrl`/`ctrl+A`.
- Group sizes vary by seed (0 unseen 9-15, 2 unseen 12-14): give the range, not "13".
- Uncertainty: 95 % bootstrap CIs over test perturbations (`advantage_bootstrap.csv`) support the shrinking advantage. Suggested sentence: *"The advantage of GEARS over the perturbed-mean baseline on the top-20 DE genes decreased from 0.42 (95 % CI 0.31-0.56) for pairs of seen genes to 0.15 (0.10-0.21) for pairs of two unseen genes, and was not distinguishable from zero for unseen single genes (0.02, -0.002-0.05); intervals reflect the sampling of test perturbations with the three trained models held fixed."* **Two limits to state with it:** (1) the CIs cover only which perturbations are in the test set: the 3 trained models are fixed, so training noise is not included; the s.d. over seeds summarises the variation between seeds, including both the split and the trained models; (2) 22 intervals are reported without correction for multiple comparisons.
- Agent development record: example of an independent review by a different agent (Copilot) and how its findings were checked.

## Figures, reproduction and limitations after the restructuring (Methods, Results, Limitations)
- **Figures for the report:** `figures/evaluation/fig1_design.png` (Methods) · `fig2_main_by_group.png`, `fig3_advantage_ci.png` (Results, the research question) · `fig4_gene_groups.png`, `fig5_examples.png` (Results) · `fig6_nonresponsive_offset.png` (Results or Discussion) · `fig7_scaling.png` (Results, extra experiment). EDA figures for the Data section or a supplement: `figures/eda/`.
- **fig5 caption:** *"For each test group, the perturbation with the median GEARS Pearson correlation (split seed 1), so the examples are typical rather than selected."*
- **Non-responsive offset (fig6):** the per-gene offset explains 72 / 56 / 66 % of GEARS's MSE on non-responsive genes (seeds 1 / 2 / 3), against 24 / 30 / 34 % for the perturbed mean. Formula: share = Σ_g n_g·r̄_g² / Σ r², with r = predicted - true Δ.
- **Reproduction (Methods or the repository paragraph):** *"All tables and figures are regenerated with one command (`make results`, ~5-10 min on a CPU) from the committed test predictions of the nine GEARS runs; GEARS training itself (≈ 10 GPU-hours on a T4) is run from a separate notebook."*
- **Limitations to add:**
  - no training curves (the per-epoch errors were not saved);
  - GEARS 0.1.2 ignores `test_batch_size`, so validation and test ran in batches of 32. This has no effect on the predictions, but `meta.json` lists 128.

## Agent development record (examples, updated as we go)
- **Cell label:** we doubted the `A549` label ("are we sure it's the right dataset?"). The agent answered with marker genes and the authors' code.
- **Pooling:** we decided to pool the two labels. The agent's sanity check then failed on a bug, which was found and fixed before any result was used.
- **Explanation:** asked to explain the HVG limitation, the agent corrected its own earlier claim.
- **Problems the agent found that we had missed:**
  - `torch_geometric` missing from `cell-gears`;
  - the t-test in the GEARS code;
  - the HVG selection on all cells.
- **Our control of the record:** we removed an entry we did not want, rewrote validation notes, and restructured these documents.
- **Report draft:** the agent checked the team's draft against the results and proposed corrections as tracked changes, for the team to accept or reject one by one (Development, "report draft check").
