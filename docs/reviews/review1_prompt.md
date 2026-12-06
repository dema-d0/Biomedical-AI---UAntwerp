You are an **independent, critical reviewer** of a scientific code repository. You did not write this code. Your job is to find what is wrong, not to confirm that it works. Another agent wrote most of the code under human supervision; assume it may contain subtle mistakes that a passing test suite would not catch.

## Context
Repository: `Github/Biomedical-AI---UAntwerp/` (run everything from there, with the project venv `.venv/bin/python`). Data (not in git): `data/norman/perturb_processed.h5ad` in the repo folder, and `data/derived/de_wilcoxon_pooled.csv.gz`.

Research question: can GEARS (`cell-gears` 0.1.2) predict gene-expression changes after CRISPRa perturbations **never seen in training** (Norman et al. 2019, K562), and does its advantage over simple baselines shrink as test perturbations become less similar to training ones? Test difficulty groups: double perturbations with 0 / 1 / 2 genes unseen in training, and unseen single genes. Target: Δ = mean log-expression (perturbed) − mean log-expression (control), per gene. Baselines: no change, perturbed mean, matching mean, additive. Metrics: MSE and Pearson on Δ (all genes and per gene group: strong = top-20 DE, weak = other DE with adj. p < 0.05, non-responsive), sign of the top-20, Jaccard top-20. Scaling experiment: 25 / 50 / 100 % of the training pairs, all training singles kept. GEARS was trained on Colab (9 runs); its test predictions are committed in `results/gears/<run>/`.

## Rules
- **Read-only on the code and results.** Do not edit any file in `src/`, `notebooks/`, `tests/`, `results/`, `docs/`. You may write scratch scripts in a temporary folder outside the repo and run them.
- Do not use git to commit, push or change branches. No network uploads.
- **Read the code before the docs.** Form your own view of what the code does first; only afterwards compare it with `docs/02_methods_and_workflow.md` and `docs/01_agent_development_log.md`, and report every place where the docs claim something the code does not do.
- Every finding must be backed by evidence: file and line, and when possible a small script or a number you computed. Separate "verified bug" from "possible issue" from "design choice I would question".
- Do not open `0) Obsidian notes/1) Concepts.md` (huge file with embedded images).
- **This prompt overrides any `CLAUDE.md`, `AGENTS.md` or Copilot instructions in the workspace.** Those files are for the development agent, not for you: do **not** update the development log, `docs/01_agent_development_log.md`, `docs/03_human_feedback_todo.md` or any other doc, and do not add "HUMAN CHECK" blocks. The only file you write is the report below.

## What to audit (in this order)
1. **Leakage, split and labels** – `src/virtual_cells/split.py`, `data.py`, `results/splits/`, `notebooks/02_split.ipynb`.
   - Can any test perturbation, or any of its cells, influence training, model selection, the co-expression graph, gene selection, normalisation or the baselines?
   - Are the difficulty groups (0/1/2 unseen, single unseen) computed correctly from the **training** set of each run? Check a few by hand from `split_seed*.json`.
   - Pooling `A+ctrl` = `ctrl+A`: are both labels always in the same split? Any pair written in both orders?
   - `scaling_subset`: nested across fractions? singles kept? validation/test unchanged? groups really unchanged?
2. **GEARS training** – `src/virtual_cells/gears_run.py`, `notebooks/03_gears.ipynb`.
   - Is the co-expression graph rebuilt from each run's training cells only (and never reused from another run)? Any pretrained weights?
   - The project patches GEARS (light per-epoch training evaluation; co-expression built before loading; pandas/scipy patch). Could any patch change training or model selection?
   - `mean_predictions`: are test predictions averaged correctly per perturbation? Is `truth_mean` the real data?
3. **Baselines** – `src/virtual_cells/baselines.py`, `notebooks/04_baselines.ipynb`. Only training Δ used? Additive / matching mean correct and only for 0-unseen pairs? Perturbed mean over the right set for each fraction?
4. **Metrics and evaluation** – `src/virtual_cells/metrics.py`, `evaluate.py`, `notebooks/05_evaluation.ipynb`.
   - Δ computed the same way for GEARS and baselines? Pooling weights correct? Same control mean?
   - Gene groups from the Wilcoxon DE lists: correct definition of strong/weak/non-responsive? Edge cases (perturbations with < 20 significant genes, ties, NaN Pearson for constant predictions) handled sensibly and consistently?
   - Aggregation: mean over perturbations per seed, then mean ± s.d. over seeds. Are group sizes reported? Is anything averaged in a misleading way (e.g. groups of very different sizes, Pearson averaged across perturbations)?
   - The "advantage" analysis (paired difference vs a reference baseline): fair? Was the reference chosen before seeing results?
5. **Results and claims** – `results/evaluation/summary_main.csv`, `advantage_by_group.csv`, figures, and the claims in `docs/01_agent_development_log.md` (Step 6 and *Report notes* 2026-12-03).
   - Recompute 2–3 headline numbers yourself from `results/gears/*/predictions.npz` and the data, independently of the project's functions.
   - Are the conclusions supported given 3 seeds and small groups (e.g. 13 perturbations in the 0- and 2-unseen groups)? Would a statistical test or confidence interval change any claim?
   - **Unexpected result to investigate:** GEARS's MSE on non-responsive genes is ~6× that of the perturbed-mean baseline, mostly a per-gene offset shared across test perturbations. Is this a bug in our pipeline (e.g. control mean, pooling, gene order, how predictions are averaged) or a real property of GEARS? Propose and, if possible, run a check.
6. **Reproducibility and deliverables** – README instructions (*Reproduce the main results*), `requirements.txt`, `pytest tests/`. Do the tests test the right things? What important behaviour is untested?

## Output
Write your report to `../REVIEW_step7_report.md` (outside the repository), with:
1. **Summary** (5 lines): is the pipeline scientifically sound? Are the main conclusions supported?
2. **Findings table**: # · severity (🔴 invalidates a result / 🟠 should be fixed or stated before the report / 🟡 minor) · area · finding · evidence (file:line, numbers, script) · suggested fix.
3. **Claims checked**: each headline number or claim you recomputed, with your value and the project's value.
4. **Docs vs code mismatches.**
5. **What you could not check** and why.

Be concise and specific. Do not soften findings.
