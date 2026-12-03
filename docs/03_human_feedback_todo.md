# Human feedback – to-do list

Every check or decision the team still has to make on the agent's work, in one place. The course grades **how we supervised the agent**: for each item, one of us checks something and writes, in their own words, what they checked and what they found.

**Urgency:**
- 🔴 **blocking**: must be done before the step named in the row starts, because that step depends on it or would have to be redone;
- 🟡 **before the report**: does not block the code, but the report needs it.

## How to do the checks

**Split by background.** Suggested order: R1–R3 (split) → R11 (baselines) → R9, R10 (GEARS) → R12, R13 (evaluation) → R14–R16 (review, figures). This follows the workflow, so later checks can rely on earlier ones.

| Pack | Who | Items | In practice |
|---|---|---|---|
| **A – biology and interpretation** | biomedical / biotech members | R1, R2, R13, R14 (findings 1, 3, 4), R15 (wording), R16 | Read the explanation in [01_development.md](01_development.md) and the figures or tables named in the row. Does it make biological sense? Would we defend it to the professor? No code needed: CSV files open in Excel, figures are PNGs in `figures/`. |
| **B – code** | the computer scientist | R3, R5, R9, R11, R12, R14 (findings 6–10, b1–b4), R15 (method) | Read the function named in the row, run `make test`, check one number by hand. |
| **C – runs and logistics** | whoever did it | R4, R8 (EDA on Colab), R10 (who ran which GEARS run), R6 (author of the 2026-11-30 feedback), R17 (repo access for the professor) | Write down facts: what ran, where, how long. |

Also still open (see *Done*): write **why** we chose seeds 1–3 (B1, Step 3), the GPU plan (B2, Step 5) and option (c) for scaling (B3, Step 4).

**One item, step by step:**
1. **What** = the question; **Where to check** = what to open.
2. Check it. A check is something you *did*, e.g. "opened `results/splits/split_seed1.json`: `AHR+KLF1` is in `test`, `AHR+ctrl` in `train`, `KLF1+ctrl` in `val` → 1 unseen gene, as in `results/splits/test_groups.csv` (GEARS's own label says 0 unseen: this is the R1 case) ✔".
3. **Where to write:**
   - tick the `☐` in [01_development.md](01_development.md) → `☑` (only that character; never reword the agent's text);
   - under *Human Feedback*, at the heading named in the row, replace `_TO BE FILLED BY THE TEAM_` with 3–6 lines (template below);
   - here, move the row to *Done* with the date and your initials.
4. If you **disagree** or find a mistake, write it in the feedback and tell Marco: the agent fixes it in the next session. Do not change code without telling the others.
5. Pull before editing (several of us edit the same files); if you ran a notebook, run `make test` before committing (it also catches local folders in saved outputs); commit with a clear message, e.g. `Human feedback R12`.

**Template** (in English, your own words; say what *you* did, not what the agent did; one verified number or example beats a long text; if you could not check something, say so and why):
```
**R12 – Evaluation (YI, 2026-12-04).** Checked: read `pooled_deltas` in evaluate.py and §1–2 of 05; ran `make test` (40 passed).
By hand: for TGFBR2+ctrl (labels with 120 and 80 cells), the pooled mean matches the notebook value.
Decision: agree with perturbed mean and additive as references, fixed from the methods before the results.
Correction: none.
```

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
| R10 | **Run log:** copy the run table (time, RAM, GPU per run; now in `results/evaluation/gears_runs.csv`) and note who ran what. | `results/evaluation/gears_runs.csv`, `notebooks/04_gears_training.ipynb` §4 | Human Feedback "about Step 5" |
| R11 | **Baselines and metrics:** read `predict_baselines` and `perturbation_metrics`, run `pytest`, check one additive prediction by hand, confirm the 3 metric assumptions (strong = top-20 by rank; Δ = 0 counts as wrong sign; Jaccard 0 for no change). | `src/virtual_cells/baselines.py`, `metrics.py`; Step 4 in [01_development.md](01_development.md) | ☐ in Step 4 *Checks* + Human Feedback "about Step 4" |
| R12 | **Evaluation (Step 6):** read `evaluate.py` (pooling of the two labels of a single, weighted by cells) and §1–2 of `05_evaluation.ipynb` (checks: same test set, genes and true Δ as the baselines); run `pytest`; confirm the reference baselines for the "advantage" (perturbed mean; additive for 0 unseen). | `src/virtual_cells/evaluate.py`, `notebooks/05_evaluation.ipynb`; Step 6 in [01_development.md](01_development.md) | 4 ☐ in Step 6 *Checks* + Human Feedback "2026-12-03 – about Step 6" |
| R13 | **Unexpected result:** GEARS's MSE on non-responsive genes is ~6× that of perturbed mean, mostly a per-gene offset shared by all perturbations. Look at one run and decide how the report presents it (finding or limitation). | Step 6 *Results* in [01_development.md](01_development.md); `results/gears/seed1_frac100/predictions.npz` | Human Feedback "about Step 6" |
| R14 | **Critical reviews (Step 7):** two reviews by Copilot in a separate chat, 2026-12-03 (10 findings + 4 minor b1–b4; no bug). For each finding, decide fix / state in report / reject, and why. The agent's check and proposal per finding are in the two Step 7 tables. | [reviews/review1_report.md](reviews/review1_report.md), [reviews/review2_report.md](reviews/review2_report.md); Step 7 in [01_development.md](01_development.md) | ☐ in Step 7 + Human Feedback "about Step 7" |
| R15 | **Uncertainty (review finding 5):** Marco chose to add bootstrap CIs (2026-12-03); the agent implemented them. Check the method (resampling of test perturbations within seed and group, models fixed, no multiple-comparison correction) and the wording for the report. Scientific choice (metrics). | `src/virtual_cells/evaluate.py` (`bootstrap_advantage`), `05_evaluation.ipynb` §5b, `results/evaluation/advantage_bootstrap.csv`; Step 7 in [01_development.md](01_development.md) | Human Feedback "about Step 7" |
| R16 | **Report figures and restructuring:** look at the 7 report figures (do they show what the text claims? readable for the report?) and check the rule for the examples in fig5 (median GEARS Pearson per group, seed 1). Try `make results` once (local, ~5–10 min) and note the time. | `figures/evaluation/fig1…fig7`, `notebooks/05_evaluation.ipynb` §2b, §5b, §6–7; README *Quick start* | Human Feedback "about the restructuring and the report figures" |
| R17 | **Submission access:** the repository is **private**, so Prof. Bittremieux cannot open it. Decide: add him as a collaborator (ask for his GitHub username) or make the repo public (Marco would like it public, 2026-12-03: everyone must agree, since our names are in it). Before going public: commit e-mail set to the GitHub *noreply* address, a secret scan of the whole history (`gitleaks git -v .`), a LICENSE chosen together. Local paths and personal details were removed from the current files on 2026-12-03 (the agent's privacy check). Still visible to anyone with access: the commit author e-mail and older file versions in the git history. A collaborator keeps both private; a public repo exposes them. Optional: tag the submitted commit. | GitHub → repo *Settings* → *Collaborators* (or *Danger zone* → *Change visibility*) | Human Feedback "about the restructuring and the report figures": what you chose and when |

## Done
- 2026-12-02 – B3: scaling subsampling decided by the team: option (c), keep all training singles and subsample the training pairs. Implemented in `scaling_subset`; baselines rerun. Still to write in the Human Feedback "about Step 4": why this choice.
- 2026-12-01 – Steps 1–2 checks (preprocessing, labels, controls, DE genes, `summary.csv`), ticked in [01_development.md](01_development.md).
- 2026-12-01 – Authors filled in the README.
- 2026-12-01 – R7: agent note removed from the 2026-11-27 feedback.
- 2026-12-01 – B1: seeds 1, 2, 3 confirmed by the team (ticked in Step 3 *Decisions*). Still to write in the Human Feedback of Step 3: why this choice.
- 2026-12-01 – B2: GPU plan decided by the team. All 4 members run on free Colab T4s in parallel; if that is not possible, one member runs them overnight. The 3 main runs come first, then the 6 scaling runs. Results go to a shared Google Drive folder. To write in the Human Feedback, new entry "about Step 5 (plan)".
