# Human feedback – to-do list

Every check or decision the team still has to make on the agent's work, in one place.
- **Where to check:** the file or notebook to look at.
- **Where to write:** where the result goes. This is usually a `☐` to tick in [01_development.md](01_development.md) plus a few lines under its *Human Feedback* heading (what you checked, how, what you corrected).
- When an item is done, move it to *Done* at the bottom, with the date.

**Urgency:**
- 🔴 **blocking**: must be done before the step named in the row starts, because that step depends on it or would have to be redone;
- 🟡 **before the report**: does not block the code, but the report needs it.

## 🔴 Blocking

| # | What | Blocks | Where to check | Where to write |
|---|---|---|---|---|
| – | none open | | | |

## 🟡 Before the report

| #   | What                                                                                                                                                                                                                         | Where to check                                                                            | Where to write                                                                              |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| R1  | **Difficulty groups** recomputed from the real training set, not GEARS's labels (3–19 test perturbations per seed change group). Confirm. Needed before the final per-group results (Step 6).                                | Step 3 *Finding* in [01_development.md](01_development.md); `notebooks/02_split.ipynb` §4 | ☐ in Step 3 *Decisions* + Human Feedback Step 3                                             |
| R2  | **Test set = GEARS's 276 labels** (7 conditions outside the GO graph dropped, for baselines too). Confirm.                                                                                                                   | Step 3 *Decisions*                                                                        | ☐ in Step 3 *Decisions*                                                                     |
| R3  | **Split checks:** read `check_split`, run `pytest tests/test_split.py`, check 2–3 test pairs by hand in `results/splits/split_seed1.json`, compare the size table with `results/splits/summary.csv`.                         | `src/virtual_cells/split.py`, `results/splits/`                                           | 3 ☐ in Step 3 *Checks* + Human Feedback Step 3                                              |
| R4  | **EDA on Colab:** the run after the fixes (private repo, Dataverse 403) reaches the end. Note the time and RAM, and compare Colab's `summary.csv` with the repo's.                                                           | Colab, `notebooks/01_eda.ipynb`                                                           | ☐ in *Supporting work* + correct the 2026-11-30 "local environment" feedback (time/RAM)     |
| R5  | **Download fix:** `_download` now sends a User-Agent and writes to `.part` first. Read the change.                                                                                                                           | `src/virtual_cells/data.py`                                                               | Human Feedback "2026-12-01 – about supporting work"                                         |
| R6  | **Notebook explanations** feedback (2026-11-30) says what the agent did ("We produced…"). Rewrite it as what you checked.                                                                                                    | `notebooks/01_eda.ipynb` markdown cells                                                   | Human Feedback "2026-11-30 – about Steps 1–2 (notebook explanations)"                       |
| R8  | **Independent check of the EDA numbers:** the check cell at the end of `01_eda.ipynb` gave all 8 values equal to `summary.csv` (Δ KLF1 = 0.905 = `crispra_check.csv`). Write it down, and say where it ran (local or Colab). | `notebooks/01_eda.ipynb`, last cell                                                       | Human Feedback "2026-11-27 – about Steps 1–2" (*Summary results*) or a new 2026-12-01 entry |
| R9  | **GEARS run code:** read `train_one_run` (co-expression graph rebuilt from each run's training cells, cache file unique per run, seeds fixed, no pretrained weights) and the fixes (cache, RAM at load, RAM during training, pandas/scipy). | `src/virtual_cells/gears_run.py`; Step 5 in [01_development.md](01_development.md) | ☐ in Step 5 *Checks* + Human Feedback "about Step 5" |
| R10 | **Run log:** copy the run table (time, RAM, GPU per run; now in `results/evaluation/gears_runs.csv`) and note who ran what. | `results/evaluation/gears_runs.csv`, `notebooks/03_gears.ipynb` §4 | Human Feedback "about Step 5" |
| R11 | **Baselines and metrics:** read `predict_baselines` and `perturbation_metrics`, run `pytest`, check one additive prediction by hand, confirm the 3 metric assumptions (strong = top-20 by rank; Δ = 0 counts as wrong sign; Jaccard 0 for no change). | `src/virtual_cells/baselines.py`, `metrics.py`; Step 4 in [01_development.md](01_development.md) | ☐ in Step 4 *Checks* + Human Feedback "about Step 4" |
| R12 | **Evaluation (Step 6):** read `evaluate.py` (pooling of the two labels of a single, weighted by cells) and §1–2 of `05_evaluation.ipynb` (checks: same test set, genes and true Δ as the baselines); run `pytest`; confirm the reference baselines for the "advantage" (perturbed mean; additive for 0 unseen). | `src/virtual_cells/evaluate.py`, `notebooks/05_evaluation.ipynb`; Step 6 in [01_development.md](01_development.md) | 4 ☐ in Step 6 *Checks* + Human Feedback "2026-12-03 – about Step 6" |
| R13 | **Unexpected result:** GEARS's MSE on non-responsive genes is ~6× that of perturbed mean, mostly a per-gene offset shared by all perturbations. Look at one run and decide how the report presents it (finding or limitation). | Step 6 *Results* in [01_development.md](01_development.md); `results/gears/seed1_frac100/predictions.npz` | Human Feedback "about Step 6" |
| R14 | **Critical review (Step 7):** review done 2026-12-03 (Copilot, separate chat). For each of the 10 findings, decide fix / state in report / reject, and why (the agent's check and proposal per finding are in the Step 7 table). | `Project/Github/REVIEW_step7_report.md`; Step 7 in [01_development.md](01_development.md) | ☐ in Step 7 + Human Feedback "about Step 7" |
| R15 | **Uncertainty (review finding 5):** Marco chose to add bootstrap CIs (2026-12-03); the agent implemented them. Check the method (resampling of test perturbations within seed and group, models fixed, no multiple-comparison correction) and the wording for the report. Scientific choice (metrics). | `src/virtual_cells/evaluate.py` (`bootstrap_advantage`), `05_evaluation.ipynb` §5b, `results/evaluation/advantage_bootstrap.csv`; Step 7 in [01_development.md](01_development.md) | Human Feedback "about Step 7" |

## Done
- 2026-12-02 – B3: scaling subsampling decided by the team: option (c), keep all training singles and subsample the training pairs. Implemented in `scaling_subset`; baselines rerun. Still to write in the Human Feedback "about Step 4": why this choice.
- 2026-12-01 – Steps 1–2 checks (preprocessing, labels, controls, DE genes, `summary.csv`), ticked in [01_development.md](01_development.md).
- 2026-12-01 – Authors filled in the README.
- 2026-12-01 – R7: agent note removed from the 2026-11-27 feedback.
- 2026-12-01 – B1: seeds 1, 2, 3 confirmed by the team (ticked in Step 3 *Decisions*). Still to write in the Human Feedback of Step 3: why this choice.
- 2026-12-01 – B2: GPU plan decided by the team. All 4 members run on free Colab T4s in parallel; if that is not possible, one member runs them overnight. The 3 main runs come first, then the 6 scaling runs. Results go to a shared Google Drive folder. To write in the Human Feedback, new entry "about Step 5 (plan)".
