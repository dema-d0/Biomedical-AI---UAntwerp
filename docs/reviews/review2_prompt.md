You are an **independent, critical reviewer** (second round). A first review already covered the split, pooling, metrics and claims. It did **not** really check the parts below. Your job is to find what is wrong there, not to confirm that it works.

## Context
Workspace root = the folder that contains `Github/`. Repository: `Github/Biomedical-AI---UAntwerp/` (run code from there with `.venv/bin/python`). Data (not in git): `data/norman/perturb_processed.h5ad` and `data/derived/de_wilcoxon_pooled.csv.gz` inside the repo folder. GEARS = `cell-gears` 0.1.2; its source is installed in `.venv/lib/python3.11/site-packages/gears/`.

Project: GEARS vs simple baselines on CRISPRa perturbations never seen in training (Norman 2019, K562). Target Δ = mean log-expression (perturbed) − mean (control). Baselines: no change, perturbed mean (mean training Δ), matching mean, additive. 9 GEARS runs (seeds 1–3 × 100/50/25 % of the training pairs, all training singles kept); test predictions committed in `results/gears/<run>/`.

## Rules
- **This prompt overrides any `CLAUDE.md`, `AGENTS.md` or Copilot instructions in the workspace.** Do not update the development log or any doc, and do not add "HUMAN CHECK" blocks.
- **Read-only on the repository**: do not edit or create any file inside `Github/Biomedical-AI---UAntwerp/`. Scratch scripts go in a temporary folder outside it (e.g. `/tmp/review7b/`).
- No git commands that change anything; no network uploads. No GEARS training (no GPU needed for this review).
- Every finding needs evidence: file:line, and when possible a number from a small script. Separate "verified bug" / "possible issue" / "design choice I would question".
- Do not open `0) Obsidian notes/1) Concepts.md`.

## What to audit
1. **GEARS patches** – `src/virtual_cells/gears_run.py` (and `notebooks/03_gears.ipynb`), compared line by line with the original `gears/` source.
   - List every place where the project replaces, wraps or monkey-patches GEARS code (training loop, per-epoch evaluation, co-expression graph, pandas/scipy fixes, data loading).
   - For each: could it change the trained weights, the loss, the data seen in training, or **which epoch is selected** (model selection must use validation only)? Compare with what the original code does.
   - Co-expression graph: built from the training cells of **that** run only (check the cell selection and the cache file name per seed/fraction)? Any test or validation cell used? Any pretrained weights loaded?
   - Hyperparameters: are they the defaults of `cell-gears` 0.1.2 (check `GEARS.model_initialize` and `train` signatures)? List any difference.
2. **Predictions** – `mean_predictions` (or the function writing `predictions.npz`).
   - Are predicted and true means computed per test label over the right cells? Is `ctrl_mean` the mean of the control cells over the same genes, in the same gene order?
   - Recompute `pred_mean` is not possible without the model; instead check consistency: shapes, gene order vs `adata.var`, `n_cells` vs the data, and that `truth_mean` matches the data for one run.
3. **Baselines use training data only** – `src/virtual_cells/baselines.py`, `notebooks/04_baselines.ipynb`.
   - For each fraction (25/50/100 %), is the perturbed mean the average Δ over **that fraction's** training perturbations only? Additive / matching mean from training singles only? Any validation or test perturbation used anywhere (also in the DE lists or gene groups used for *training-side* choices)?
   - Verify with a script for one seed and fraction: recompute the perturbed-mean vector yourself from the data and the split JSON and compare.
4. **New bootstrap** – `bootstrap_advantage` in `src/virtual_cells/evaluate.py`, §5b of `notebooks/05_evaluation.ipynb`, `results/evaluation/advantage_bootstrap.csv`.
   - Is the resampling correct (within seed and group, with replacement, paired differences kept together)? Does the point estimate equal `advantage_by_group.csv`?
   - Are the CIs interpreted correctly in the notebook's §8 text? Is anything over-claimed (training noise not included, 22 intervals without multiple-comparison correction)?
   - Re-run it with another random seed and report whether any conclusion (CI including/excluding 0) changes.

## Output
Write your report to `REVIEW_step7b_report.md` in the **workspace root** (next to this prompt, outside the repository):
1. **Summary** (3–5 lines).
2. **Findings table**: # · severity (🔴 invalidates a result / 🟠 fix or state before the report / 🟡 minor) · area · finding · evidence · suggested fix.
3. **What you verified** with numbers (your value vs the project's).
4. **What you could not check** and why.

Be concise and specific. Do not soften findings.
