# Project docs

| File | What it is | Use it for |
|---|---|---|
| [01_development.md](01_development.md) | What we did, step by step, with assumptions and decisions. Also the team's *Human Feedback* and the *Report notes*, both in date order. | Writing the report and the agent development record |
| [02_methods_and_workflow.md](02_methods_and_workflow.md) | The method as it stands now (data, split, model, baselines, metrics, scaling) and the status of each step | Knowing what the project does; the report's Methods |
| [03_human_feedback_todo.md](03_human_feedback_todo.md) | What the team still has to check or decide, with urgency (🔴 blocks the next step, 🟡 needed before the report), where to write the result, and **how to do a check** (who does what, template) | Before each step: clear the 🔴 items; the 🟡 ones can wait |

[reviews/](reviews/) holds the two critical reviews of Step 7 (prompt and report of each), done by a separate agent (GitHub Copilot); they are evidence for the agent development record.

## How to keep `01_development.md` up to date
- **After each work session:**
  - update the section of the step you worked on;
  - add a dated entry under *Human Feedback* with what we checked and how;
  - add a dated entry under *Report notes* if there is something for the report.
- **When a decision changes:** change it in `02_methods_and_workflow.md` as well.

How to run the code: see the [repository README](../README.md) (`make test`, `make results`).
