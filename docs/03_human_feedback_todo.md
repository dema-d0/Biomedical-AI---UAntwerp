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
| B3 | **Scaling subsampling:** with the agreed sampling (by perturbation) the 0-unseen test group shrinks to 0–3 pairs at 25 %. Keep it (a), sample genes (b), or keep all singles and subsample pairs (c)? | GEARS **scaling** runs (50 %, 25 %): they use these subsets and would have to be redone. The 100 % runs are not blocked. | Step 4 *Finding* in [01_development.md](01_development.md); `results/baselines/test_groups_per_subset.csv` | ☐ in Step 4 *Checks* + Human Feedback "about Step 4" |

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
| R10 | **Run log:** after the runs, copy the status table (notebook `03_gears` §4: time, RAM, GPU per run) and note who ran what. | `notebooks/03_gears.ipynb` §4 | Human Feedback "about Step 5" |
| R11 | **Baselines and metrics:** read `predict_baselines` and `perturbation_metrics`, run `pytest`, check one additive prediction by hand, confirm the 3 metric assumptions (strong = top-20 by rank; Δ = 0 counts as wrong sign; Jaccard 0 for no change). | `src/virtual_cells/baselines.py`, `metrics.py`; Step 4 in [01_development.md](01_development.md) | ☐ in Step 4 *Checks* + Human Feedback "about Step 4" |

## Done
- 2026-12-01 – Steps 1–2 checks (preprocessing, labels, controls, DE genes, `summary.csv`), ticked in [01_development.md](01_development.md).
- 2026-12-01 – Authors filled in the README.
- 2026-12-01 – R7: agent note removed from the 2026-11-27 feedback.
- 2026-12-01 – B1: seeds 1, 2, 3 confirmed by the team (ticked in Step 3 *Decisions*). Still to write in the Human Feedback of Step 3: why this choice.
- 2026-12-01 – B2: GPU plan decided by the team. All 4 members run on free Colab T4s in parallel; if that is not possible, one member runs them overnight. The 3 main runs come first, then the 6 scaling runs. Results go to a shared Google Drive folder. To write in the Human Feedback, new entry "about Step 5 (plan)".
