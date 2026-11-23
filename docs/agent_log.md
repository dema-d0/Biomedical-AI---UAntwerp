# Agent development log

One entry per agent session. Entries are only appended, never rewritten. The "Human validation" field is filled in by the team.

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
- **Human validation:** _TO BE FILLED BY THE TEAM_ (what we checked, what was wrong, what we corrected)
