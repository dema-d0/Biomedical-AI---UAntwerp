# Human feedback - to-do list

Every check or decision the team still has to make on the agent's work, in one place. The course grades **how we supervised the agent**: for each item, one of us checks something and writes, in the team's words, what we checked and what we found. No dates and no names: the feedback is in the name of the team, in the order of the work.

**Urgency:**
- 🔴 **blocking**: must be done before the step named in the row starts, because that step depends on it or would have to be redone;
- 🟡 **before the report**: does not block the code, but the report needs it.

## How to do the checks

**Split by background.** Suggested order: R1-R3 (split) → R11 (baselines) → R9, R10 (GEARS) → R12, R13 (evaluation) → R14-R16C (review, figures, reproducibility run). This follows the workflow, so later checks can rely on earlier ones.

| Pack | Who | Items | In practice |
|---|---|---|---|
| **A - biology and interpretation** | biomedical / biotech members | R1, R2, R13, R14A (findings 1, 3, 4), R15A (wording), R16A | Read the explanation in [01_agent_development_log.md](01_agent_development_log.md) and the figures or tables named in the row. Does it make biological sense? Would we defend it to the professor? No code needed: CSV files open in Excel, figures are PNGs in `figures/`. |
| **B - code** | the computer scientist | R3, R5, R9, R11, R12, R14B (findings 6-10, b1-b4), R15B (method), R16C | Read the function named in the row, run `make test`, check one number by hand. |
| **C - runs and logistics** | whoever did it | R4, R8 (EDA on Colab), R10 (GEARS run log), R6 (feedback on the notebook explanations), R17 (repo access for the professor) | Write down facts: what ran, where, how long. |

Also still open (see *Done*): write **why** we chose seeds 1-3 (B1, Step 3).

**One item, step by step:**
1. **What** = the question; **Where to check** = what to open.
2. Check it. A check is something you *did*, e.g. "opened `results/splits/split_seed1.json`: `AHR+KLF1` is in `test`, `AHR+ctrl` in `train`, `KLF1+ctrl` in `val` → 1 unseen gene, as in `results/splits/test_groups.csv` (GEARS's own label says 0 unseen: this is the R1 case) ✔".
3. **Where to write:**
   - tick the `☐` in [01_agent_development_log.md](01_agent_development_log.md) → `☑` (only that character; never reword the agent's text);
   - under *Human Feedback*, at the heading named in the row, replace `_TO BE FILLED BY THE TEAM_` with 3-6 lines (template below);
   - here, move the row to *Done*.
4. If you **disagree** or find a mistake, write it in the feedback and tell Marco: the agent fixes it in the next session. Do not change code without telling the others.
5. Pull before editing (several of us edit the same files); if you ran a notebook, run `make test` before committing (it also catches local folders in saved outputs); commit with a clear message, e.g. `Human feedback R12`.

**Template** (in English, the team's words: "we checked..."; say what *we* did, not what the agent did; one verified number or example beats a long text; if you could not check something, say so and why):
```
**R12 - Evaluation.** Checked: read `pooled_deltas` in evaluate.py and §1-2 of 05; ran `make test` (40 passed).
By hand: for TGFBR2+ctrl (labels with 120 and 80 cells), the pooled mean matches the notebook value.
Decision: agree with perturbed mean and additive as references, fixed from the methods before the results.
Correction: none.
```

## 🔴 Blocking

| # | What | Blocks | Where to check | Where to write |
|---|---|---|---|---|
| - | none open | | | |

## 🟡 Before the report

| #   | What                                                                                                                                                                                                                         | Where to check                                                                            | Where to write                                                                              |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| R17 | **Submission access:** the repository is private, so Prof. Bittremieux cannot open it. At submission: change the visibility; optional: tag the submitted commit. | GitHub → repo *Settings* → *Danger zone* → *Change visibility* |  |
| R18 | **Report corrections:** the agent checked the report draft against the results and made a copy with its corrections as tracked changes. Accept or reject each change, then carry the final text into the report on Drive. Also replace report Figures 1 and 4 with the new [fig2_main_by_group.png](../figures/evaluation/fig2_main_by_group.png) and [fig5_examples.png](../figures/evaluation/fig5_examples.png) (clearer legends, same numbers). | the corrected copy of the report draft (tracked changes); for each number, `results/evaluation/summary_main.csv` and `advantage_bootstrap.csv` | Human Feedback "about the report draft check" |

## Done
- Steps 1-2 checks (preprocessing, labels, controls, DE genes, `summary.csv`), ticked in [01_agent_development_log.md](01_agent_development_log.md).
- R7: agent note removed from the Steps 1-2 feedback (EDA results and decisions).
- Authors filled in the README.
- B1: seeds 1, 2, 3 confirmed by the team (ticked in Step 3 *Decisions*). Still to write in the Human Feedback of Step 3: why this choice.
- R1: **Difficulty groups** recomputed from the real training set, not GEARS's labels (3-19 test perturbations per seed change group). Confirmed by the team.
- R2: **Test set = GEARS's 276 labels** (7 conditions outside the GO graph dropped, for baselines too). This was confirmed by the team. The dropping of the 7 labels was confirmed in the summary csv’s.
- R3: confirmed the split checks
- R4, R8: confirmed the EDA run on Colab (time, RAM, `summary.csv`, control cell). Text in the Human Feedback "About supporting work (local environment)" and "About Steps 1-2 (EDA results and decisions)".
- R5: confirmed the download fix
- R6: we updated and reviewed eda documentation
- R9-R10: confirmed the gears run code and noted the running times and ram usage parameters
- R11: baselines and metrics checked, one additive prediction computed by hand (Human Feedback Step 4).
- R12: Are GEARS and the baselines equally evaluated (same genes, test set, true delta, metrics)? Yes, we confirmed that GEARS and the baselines use the same test perturbations, genes, true Δ values, and metric definitions. The notebook checks these comparisons; `tests/test_evaluate.py` passed (3 tests), and a manual cell-weighted Δ check matched pooled_deltas.
- R13: non-responsive offset discussed (Human Feedback Step 6).
- R14A: We reviewed findings 1-4. Finding 2 was checked together with R13; the offset formula and results for all three seeds are documented in Step 6. (Human Feedback Step 7)
- R14B: We reviewed findings 6-10, b1 and b4. No code changes or additional tests were needed; we will clarify the rank-based definition of “strong” and what varies in the scaling experiment. Existing checks support finding 10, the README documents b1, and b4 affects only the training-set score reported after each epoch. The split tests passed (10 tests).
- R15A: We reviewed the bootstrap wording and all 22 intervals. The interpretation, zero-crossing results and multiple-comparison caveat are recorded in Human Feedback Step 7.
- R15B: We verified the bootstrap method, passed its targeted test (1 passed, 2 deselected), and confirmed that the pair_0_unseen strong-MSE estimate matches in both CSV files (0.421082).
- R16A: all figures reviewed, one had some minor changes needed to the legend.
- R16C: The first attempt failed because the Makefile ignored the supplied PYTHON= path and used the Python environment found on PATH, which lacked the project dependencies. This was a Makefile issue, not a project failure; after the Makefile fix, the clean-clone run completed in 5 min 24 s.
- R17: Decided by the team: make the repository public at submission, MIT licence.\
  Already done: secret scan of the whole history (`gitleaks`, nothing found), local paths removed from the current files.
- B3: scaling subsampling decided by the team: option (c), keep all training singles and subsample the training pairs. Implemented in `scaling_subset`; baselines rerun. The reason is in the Human Feedback "about Step 4".
- B2: GPU plan decided by the team. All 4 members run on free Colab T4s in parallel; if that is not possible, one member runs them overnight. The 3 main runs come first, then the 6 scaling runs. Results go to a shared Google Drive folder.
