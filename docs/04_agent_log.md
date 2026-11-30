# Agent development log

One entry per agent session. Entries are only appended, never rewritten. The "Human validation" field is filled in by the team.

> File names: on 2026-11-30 the docs were renamed with numbers (see [00_README.md](00_README.md)). Older entries keep the old names: `methods_and_workflow.md` → `01_…`, `report_notes.md` → `02_…`, `checking_eda_results.md` → merged into `03_human_checks.md`, `agent_log.md` → `04_…`, `eda_plan.md` → `05_…`.

## 2026-11-23 – EDA plan (planning only, no code)
- **Model:** Opus (Claude Code, plan mode). The session started on 2026-11-17 and the plan was approved on 2026-11-23.
- **Task requested:** "Write a plan for an EDA notebook that runs on Google Colab (T4 GPU) […] List every assumption you cannot verify yet […] Use plan mode […] No code."
- **What the agent did:**
  - Read CLAUDE.md, the ENG notes (implementation notes, feedback, response draft) and the course guidelines, and inspected the repo (only `README.md`, commit `a80f5ef`).
  - Asked the team two questions: where the docs go (answer: inside the repo, `docs/`) and how the EDA treats the full dataset (answer: full data, descriptive only).
  - Created `docs/eda_plan.md` and `docs/agent_log.md`. No commit and no push.
- **Outputs / results:**
  - EDA plan with sections 0–4: setup, loading/structure, perturbation structure, cell quality, perturbation effects, plus outputs and verification.
  - A table of 15 unverified assumptions.
  - No data loaded, no numbers produced.
- **Scientifically consequential decisions (team must verify):**
  - The EDA runs on the full dataset, descriptive only. Nothing it shows may set a model, gene or hyperparameter choice, and any filter it suggests must be split-agnostic and documented.
  - Proposal to use our own Wilcoxon DE lists rather than the GEARS precomputed ones, if those turn out to come from a t-test.
- **Open issues / assumptions the agent could not verify:**
  - All 15 assumptions in `docs/eda_plan.md`. The most important:
    - (7) the GEARS precomputed DE lists may come from a t-test, not a Wilcoxon test;
    - (8) the ~5k genes may have been selected on the full data, test perturbations included. If confirmed, this is a limitation for the report and for the supervisor;
    - (2) the Dataverse download link may have changed;
    - (12) the GEARS default hyperparameters are from memory.
  - The agent noticed that the CLAUDE.md copy loaded at session start pointed to `1) Github/`. The CLAUDE.md on disk has since been corrected to `Github/Biomedical-AI---UAntwerp/`.
- **Update (same session):**
  - The team added the GEARS paper (B2) as context. The agent updated `docs/eda_plan.md` with what the paper confirms and what it leaves open:
    - the co-expression graph is built on training data only (Methods);
    - the training loss uses all genes, not the DE lists;
    - the main text does not specify the DE test (#7) or the gene selection (#8), so both stay open and need the Supplementary Information or the code;
    - expected counts: 131 two-gene perturbations, 102 single genes (Fig. 4).
  - On the team's request, it added a one-line "bottom line" to the #8 limitation.
  - It created a symlink `5) Repo docs` in the team's Obsidian project folder, pointing to `docs/`.
  - It created `docs/methods_and_workflow.md`: the workflow with a status per step, data, split and leakage control, model, baselines, metrics, the scaling experiment, limitations, the human-verification checklist and the deliverables, with the reasoning for each choice. Sources: CLAUDE.md, the supervisor-feedback notes and the GEARS paper. No new decisions; it only consolidates the agreed specification.
- **Human validation:** 
We have given the agent a claude.md file based on the project notes made until that moment (presentation material, notes about GEARS, critical assumptions and such).
We checked the plan for the EDA made by the agent, looking for mistakes or misunderstandings. 
The scope rule for the EDA being on the whole dataset it's ok, not causing data leakage in any way since nothing it shows drives a decision of the model.
We confirm the rule regarding the Wilcoxon rank-sum test to define the top 20 DE genes, to be verified during the EDA by the agent, which looks for it in the GEARS code. → Checked on 2026-11-27: GEARS uses a t-test for its own DE lists; we keep the Wilcoxon test for our metrics (see the 2026-11-27 Human validation).
## 2026-11-27 – EDA notebook: written, run, assumptions checked
- **Model:** Opus (Claude Code).
- **Task requested:** "check if the human validation for this session pre-EDA is ok, and in case go ahead with the EDA".
- **What the agent did:**
  - Reviewed the team's Human validation for 2026-11-23: sufficient to proceed. It suggested additions (see below) but did not edit the field.
  - Installed `cell-gears` 0.1.2 + scanpy in a local Python 3.11 environment (outside the repo). Downloaded the data with GEARS into `Project/data/` (outside the repo, never committed).
  - Read the installed GEARS code (`data_utils.py`, `pertdata.py`, `gears.py`, `utils.py`) and the authors' preprocessing notebook `GEARS_misc/data/preprocessing/Norman19.ipynb` (fetched with `gh api`, read only).
  - Created:
    - `src/virtual_cells/data.py`: condition parsing, Δ computation, the same downloads and GO filter as GEARS;
    - `tests/test_data.py`: 14 tests, all passing;
    - `notebooks/01_eda.ipynb`: built from a script, executed end to end, outputs saved;
    - `results/eda/`: 9 figures and 4 CSV files;
    - `requirements.txt` and `.gitignore`.
  - Updated `docs/eda_plan.md` (assumption check table) and `docs/methods_and_workflow.md` (status, hyperparameters, DE test, limitations).
  - No commit, no push.
- **Outputs / results** (`results/eda/summary.csv`):
  - **Size:** 91,205 cells × 5,045 genes; 7,353 control cells; 131 pairs; 152 single conditions = **105 single genes** (47 genes appear as both `A+ctrl` and `ctrl+A`, Δ correlation 0.93); all 131 pairs have both singles; GEARS keeps 102 singles and 128 pairs.
  - **Effects:** median 232 Wilcoxon DE genes per perturbation; 12 perturbations have < 20.
  - **CRISPRa target up in 98.3 %** of cases.
  - **Strong systematic variation:** median r = 0.59 with the leave-one-out mean Δ.
  - Run time 3.5 min (first run) / 40 s (cached); peak RAM 3.7 GB.
- **Problems hit and how they were handled:**
  1. `cell-gears` does not install `torch_geometric`, so it was installed explicitly (noted in `requirements.txt`).
  2. `sc.pp.neighbors` in scanpy 1.11.5 crashes with scipy ≥ 1.16 (`csr_array.getnnz`), so the UMAP is now computed with `umap-learn` on the PCA coordinates.
  3. `PertData.load` needs 10.5 GB RAM, so the EDA reads the `.h5ad` file directly and reproduces GEARS's GO filter explicitly.
- **Scientifically consequential findings (team must verify):**
  - **Labels:** `cell_type` = `A549` in the file, but the cells are K562 (the label is hard-coded in the authors' preprocessing).
  - **Labels / split:** `A+ctrl` and `ctrl+A` are the same perturbation. The split and the leakage checks must compare gene sets.
  - **Metrics:** the GEARS DE lists are t-test (confirmed); our Wilcoxon top-20 overlaps them at a median of 80 %. GEARS also uses its t-test lists for model selection on validation.
  - **Preprocessing:** HVG selection on all cells is **confirmed** (assumption 8), so it goes in the report as a limitation.
  - **Leakage:** the co-expression graph is built from training cells only (control + training singles), confirmed in the code.
- **Open issues / assumptions the agent could not verify:**
  - The notebook was run locally, not yet on Colab.
  - `PertData.load` RAM use on Colab (GEARS session).
  - How GEARS's `simulation` split handles `A+ctrl` vs `ctrl+A` (split session).
  - Whether the 12 low-DE perturbations need special treatment in the metrics.
- **Update (same day), on the team's questions:**
  - The team asked whether the dataset is right, given the `A549` label. The agent added a marker check to the notebook (§1): erythroid genes HBZ, HBG2, GYPA and GYPB are expressed in > 93 % of control cells, and lung markers are absent. With the provenance (label hard-coded in the authors' preprocessing) and the matching perturbation counts, this confirms the data is the Norman K562 screen.
  - On the team's request, the deviation "EDA reads the `.h5ad` directly, not `PertData.load` (10.5 GB RAM)" is now noted in `docs/methods_and_workflow.md` §3 and §5, and flagged in the notebook.
- **Human validation:** We checked the results from the EDA made by the agent.
  - **Summary results:** we checked the summary results of the EDA (`results/eda/summary.csv` and figures) and reviewed their correctness, which is OK for the current state of the work.
  - **Cell line:** the file labels the cells as A549. We checked the marker-gene evidence added by the agent (red-blood-cell markers HBZ, HBG2, GYPA, GYPB in > 93 % of control cells, lung markers absent) and agree that the cells are K562. Decision: mention the wrong label in the report as a data-quality issue.
  - **Minimum cells:** we decided not to filter perturbations measured on few cells, because the minimum is 49 cells, which we think is a reasonable amount (filters are usually applied at 5–10 cells). It is also the choice made in the GEARS paper. Decided before seeing any result.
  - **DE genes:** the agent found in the GEARS code that GEARS computes its DE lists with a t-test (this answers the check left open on 2026-11-23). We keep our Wilcoxon lists for all metrics; they share about 80 % of the top-20 genes with GEARS's lists. 12 perturbations have fewer than 20 significant DE genes because their effect is weak; for those, the top-20 also contains genes that don't really change, and the "weak" group is empty. Decision: keep the fixed top-20 rule and mention these 12 perturbations in the report.
  - **Gene selection (HVG):** the GEARS authors kept only 5,045 genes as "highly variable genes", and this selection was made using all the cells, including cells of perturbations that will later be in the test set. So if a gene changes a lot only when a test perturbation is applied, it is more likely to be on the list. We can't fix it, because the GEARS file no longer contains the other ~25,000 genes, and we can't measure its effect either. It affects all methods equally, so it doesn't touch the comparison between GEARS and the baselines, which is our research question. Decision: state it in the Limitations of the report (telling the supervisor is optional).
  - **Double labels:** we decided to treat `A+ctrl` and `ctrl+A` as the same perturbation, since it is the same experiment (Δ correlation 0.93) → both labels will always go into the same split, and their cells will be pooled when computing Δ and the DE genes.
  - **CRISPRa exceptions:** the target gene went up in 98.3 % of cases. We checked the 7 exceptions and decided to keep them and list them in the report, since after a closer analysis:
    - ZBTB25 accounts for 3 of the 7. It fails in every condition it appears in, with Δ ≈ 0: its activation most likely didn't work (probably a weak guide). It is still a valid test case (the right prediction is "almost no change").
    - CKS1B is the only clear decrease (−0.19).
    - CELF2, C3orf72 and PLK4 are essentially zero (|Δ| < 0.035), which is just noise.

## 2026-11-29 – Report notes, confirmed EDA decisions, DE genes on pooled labels
- **Model:** Opus (Claude Code).
- **Task requested:** explain the gene-selection limitation and collect the report material in one document; review the team's Human validation fields; record the confirmed decisions; "The DE genes must be recomputed with the labels pooled – let's do this"; a guide to check `summary.csv`.
- **What the agent did:**
  - Docs: created `docs/report_notes.md` (findings, decisions, limitations with suggested report wording; the only place for the limitations) and `docs/checking_eda_results.md` (what each `summary.csv` number means, how to check it, an independent snippet using only scanpy/pandas). Updated `docs/methods_and_workflow.md` (§2 status, §7 DE genes, §9 now links to `report_notes.md`) and notebook §4.
  - On the team's request, rewrote the 2026-11-27 Human validation field into one bullet per topic (keeping the team's text) and added a pointer to the Wilcoxon answer in the 2026-11-23 field.
  - Code: `canonical_condition` in `src/virtual_cells/data.py` (`ctrl+A` → `A+ctrl`, pairs unchanged); new `src/virtual_cells/de.py` with `wilcoxon_de` (scanpy Wilcoxon, all genes, ranked by |score|, BH correction; does not modify `adata`). Tests: 3 new in `tests/test_data.py`, new `tests/test_de.py` (planted DE genes are found); **23 tests pass**.
  - Notebook §2C: new cell computing DE on pooled labels (cached `DATA_DIR/derived/de_wilcoxon_pooled.csv.gz`, outside the repo), with asserts and a sanity check; outputs `results/eda/de_counts_pooled.csv` and 6 new rows in `summary.csv`. Notebook re-executed end to end.
  - No commit, no push.
- **Outputs / results:**
  - 236 pooled perturbations (105 singles, 47 merged from two labels; 131 pairs). Median DE genes 263 (per label: 232). **5** perturbations with < 20 DE genes (per label: 12): PLK4, KIF18B+KIF2C, BCL2L11, BCL2L11+BAK1, NCL. Merged singles: pooled top-20 shares a median 85 % (min 55 %) with each label's own top-20.
  - Sanity check: the 189 unmerged perturbations give DE results identical to the per-label run.
  - ⚠️ The first run **failed** on this sanity check. Cause: a bug in the check itself (SLC38A2 exists only as `ctrl+SLC38A2` and is renamed `SLC38A2+ctrl`, so it was looked up under the wrong name). Fixed by mapping each pooled name back to its original label; no change to the DE computation.
  - The independent snippet in `checking_eda_results.md` was run by the agent: all 8 values match `summary.csv`.
  - CRISPRa exceptions: 7 of 414 (condition, target) pairs; ZBTB25 fails in all 3 of its conditions, CKS1B is the only clear decrease.
- **Open issues / assumptions the agent could not verify:**
  - ⚠️ Scientifically consequential: the pooled DE lists are the evaluation labels for all metrics. Δ for the metrics must also be computed on `condition_pooled` (`compute_delta(adata, condition_key="condition_pooled")`), in the baselines session.
  - How GEARS's `simulation` split handles the two labels (split session).
  - The 2026-11-27 Human validation still mentions "12 perturbations"; after pooling the number for the metrics is 5.
- **Human validation:** _TO BE FILLED BY THE TEAM_

## 2026-11-30 – EDA notebook: explanations for every figure and table
- **Model:** Opus (Claude Code).
- **Task requested:** explain `canonical_condition`, `wilcoxon_de` and the checking snippet; "enrich a bit the eda notebook description, so that it's clear what each graph is showing and what it is for, same for every table".
- **What the agent did:**
  - `notebooks/01_eda.ipynb`: added a markdown cell before each code cell, saying what the output shows, how to read it and why it matters; added one-line purposes to sections 2A, 2B, 2C and 3.
  - Corrected "284 conditions" to "283 perturbation labels" in §2C (the Δ matrix has 283 rows; 284 included `ctrl`).
  - In the team's results-check cell at the end, replaced the placeholder path with `h5ad_path`, so "Run all" does not fail there.
  - Text only; no code logic changed and the notebook was not re-executed. Backup of the previous version in the agent's scratchpad.
- **Outputs / results:** none new.
- **Open issues / assumptions the agent could not verify:** the team's results-check cell has not been run yet.
- **Human validation:** We produced a better description of the EDA process and results.

## 2026-11-30 – Review of the human-validation state; docs reorganised
- **Model:** Opus (Claude Code).
- **Task requested:** "let's get a good check on the current work and on the current state of the human validation part […] if it's complete or if it's missing critical parts, taking into perspective the report"; "sort the documents in the /docs folder: […] put a number […] or if it makes sense merge some of them".
- **What the agent did:**
  - Reviewed every Human validation field and the docs against the course deliverables; findings given in chat (summary under "Open issues" below).
  - Renamed the docs with numbers (`git mv`, local only): `01_methods_and_workflow.md`, `02_report_notes.md`, `03_human_checks.md`, `04_agent_log.md`, `05_eda_plan.md`; added the index `00_README.md`.
  - Merged `checking_eda_results.md` and the checklist of `methods_and_workflow.md` §10 into `03_human_checks.md` (one place for everything the team must verify; §10 now links there).
  - Marked `05_eda_plan.md` as closed (historical) and recorded there the decisions taken on 2026-11-29.
  - `02_report_notes.md`: corrected the loading-deviation sentence (10.5 GB is RAM, the cache is 3.6 GB); expanded §5 with examples for the agent development record.
  - Updated all links (docs, notebook markdown, two docstrings). Old log entries keep the old names (note added under the log title). Updated the log path in the project `CLAUDE.md` (outside the repo).
  - No commit, no push. Tests not re-run: the local test environment was deleted when the scratchpad was cleared; the only code changes are two docstring lines (files compile).
- **Outputs / results:** none new.
- **Open issues / assumptions the agent could not verify:**
  - Human validation missing or weak: 2026-11-29 empty; 2026-11-30 (first entry) describes what the agent did, not what the team checked; 2026-11-27 says the summary was "reviewed" without saying how.
  - Not yet recorded anywhere: who in the team did each check (needed for the report's group-contributions section).
  - Repo `README.md` is 2 lines (deliverable: run instructions, dependencies, data sources, tests, one reproducing command).
  - The EDA notebook has not yet been run on Colab.
- **Human validation:** _TO BE FILLED BY THE TEAM_
