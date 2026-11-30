# Project docs – start here

Read the files in number order. Each one has a single job:

| File | What it is | Who reads it, when |
|---|---|---|
| [01_methods_and_workflow.md](01_methods_and_workflow.md) | **The method as it is now**: workflow and status per step, data, split, model, baselines, metrics, scaling experiment, deliverables. Updated whenever a decision changes. | Everyone, to know what the project does. Starting point for the report's *Methods*. |
| [02_report_notes.md](02_report_notes.md) | **Material for the report**: EDA findings, team decisions with their reasons, limitations (the only copy) with suggested wording. | Whoever writes the report. |
| [03_human_checks.md](03_human_checks.md) | **What the team must verify, and how**: checklist per step, the EDA checking guide (`summary.csv`) with an independent snippet. | The team member doing the validation. |
| [04_agent_log.md](04_agent_log.md) | **History**: one entry per agent session (what was asked, what the agent did, results, open issues) + the team's *Human validation*. | Graders; the source for the *Agent development record*. |
| [05_eda_plan.md](05_eda_plan.md) | **Closed**: the EDA plan and its 15-assumption table, with the check after the run. | Only for reference. |

Results and code: `notebooks/` (one notebook per workflow step), `results/` (small outputs, committed), `src/virtual_cells/` (helper code), `tests/`. Data are never in the repo.

Renamed on 2026-11-30: older log entries use the previous names (`methods_and_workflow.md`, `report_notes.md`, `checking_eda_results.md` → merged into `03_human_checks.md`, `agent_log.md`, `eda_plan.md`).
