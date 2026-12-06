# Critical review — Step 7

> Note (2026-12-03): the links pointed to absolute paths on the computer where the review ran; they were changed to repository-relative links. The text is otherwise unchanged.

## 1. Summary
The split, Δ pooling, truth-data alignment, baselines, and metric implementations are internally consistent, and the 39 tests pass. The co-expression graph implementation is run-only, uses run-specific cache names, and the scaling subsets are nested and keep all training singles.

The strict “test data never used before final evaluation” claim is not fully true: the supplied 5,045-gene dataset already selected 5,000 HVGs using all cells, including test cells. The documentation admits this, but it is a leakage-related limitation rather than a neutral feature-selection choice.

The truth values in committed GEARS predictions match direct AnnData recomputation (seed 1–3 maximum absolute mismatch about 7.1e-6). The non-responsive MSE offset is also not a control/pooling/gene-order bug: in seed 1 it is a large positive residual shared strongly across test perturbations.

The headline trend (GEARS improves strongly for 0/1 unseen pairs and loses most of that advantage for 2-unseen pairs/unseen singles) is qualitatively supported, but 3 seeds and only 9–15 perturbations in the 0/2-unseen groups make the seed-level conclusions noisy.

The report should state the HVG limitation, remove or correct the “72%” and “12 perturbations” claims, and add seed-level uncertainty rather than treating a mean ± seed s.d. over non-identical test sets as definitive.

## 2. Findings table

| # | Severity | Area | Finding | Evidence | Suggested fix |
|---|---|---|---|---|---|
| 1 | 🟠 | Leakage / gene selection | The processed 5,045-gene file used by GEARS was not selected without test exposure. It contains 5,000 HVGs chosen on all cells, and test cells therefore influenced which genes are evaluated. | [02_methods_and_workflow.md](../../docs/02_methods_and_workflow.md):36 and :59; [01_agent_development_log.md](../../docs/01_agent_development_log.md):357. | State this explicitly in Methods and Limitations. It does not affect the GEARS-vs-baseline comparison if all methods use the same genes, but it prevents a claim of fully held-out preprocessing. |
| 2 | 🟠 | Non-responsive offset | The “~72% of MSE is a per-gene offset” claim has no reproducible formula and was not independently established. The offset is real: seed 1 residual mean is approximately +0.029 for non-responsive genes, compared with +0.003 in truth. | [01_agent_development_log.md](../../docs/01_agent_development_log.md):324. Independent seed-1 recomputation: pair-0 residual MSE 0.004387, overall mean residual +0.02895. | Report the measured mean residual and MSE, or omit the 72% number unless a documented decomposition is rerun and checked. |
| 3 | 🟠 | DE edge cases / docs | The report materials disagree: Step 6 says 12 perturbations have fewer than 20 significant Wilcoxon genes, while the methods section says 5. Independent data recomputation gives 5: PLK4+ctrl, KIF18B+KIF2C, BCL2L11+ctrl, BCL2L11+BAK1, NCL+ctrl. | [01_agent_development_log.md](../../docs/01_agent_development_log.md):356; [02_methods_and_workflow.md](../../docs/02_methods_and_workflow.md):107. Independent script read `data/derived/de_wilcoxon_pooled.csv.gz`. | Correct the development/report note to 5. In [metrics.py](../../src/virtual_cells/metrics.py):32, state that strong means rank ≤20 even if its padj is ≥0.05. |
| 4 | 🟠 | Uncertainty / aggregation | The “n=13” 0-unseen and “n=13” 2-unseen summaries are mean perturbation counts across seeds, not fixed group sizes. Seed 1/2/3 have 15/15/9 0-unseen perturbations and 12/14/13 2-unseen perturbations, while the mean-±s.d. summary pools per-seed results across different test sets. | [notebooks/05_evaluation.ipynb](../../notebooks/05_evaluation.ipynb):746-750; [summary_main.csv](../../results/evaluation/summary_main.csv):1. | Report seed-specific n values or an explicit range, and add bootstrap/pseudoreplicate confidence intervals or a paired test across seeds rather than only mean ± s.d. |
| 5 | 🟠 | Statistical support | The decreasing strong-gene advantage (0.421 → 0.278 → 0.150 → 0.021 MSE units in the 100% seed averages) is suggestive but not a demonstrated monotonic trend: only 3 seeds, the 0/2-unseen groups contain 9–15 perturbations, and no confidence interval or test is reported. | [summary_main.csv](../../results/evaluation/summary_main.csv):1; [advantage_by_group.csv](../../results/evaluation/advantage_by_group.csv):1. | Qualify the claim as an observed trend; add CI/bootstrap and note uncertainty at 2-unseen/unseen-single groups. |
| 6 | 🟡 | Split implementation | `difficulty_groups` defines “seen” by the presence of a gene single in training. It is recomputed consistently from the final split, and 0-unseen pairs are checked against the actual training singles. | [split.py](../../src/virtual_cells/split.py):67-88. | No code fix; retain this independent recomputation. |
| 7 | 🟡 | Pair pooling / split | No pair written in both orders was found in seeds 1–3, and no split label is shared across train/val/test through canonical pooling. | `split_seed1.json`, `split_seed2.json`, `split_seed3.json`; [baselines.py](../../src/virtual_cells/baselines.py):33-49. | No code fix; add a reverse-pair assertion to the automatic checks for future data. |
| 8 | 🟡 | Scaling | The 25/50/100% subsets keep all training singles, preserve val/test, and are nested as implemented. Seed 1 retains 68 training singles at every fraction and subsamples 128 training pairs. | [split.py](../../src/virtual_cells/split.py):137-158; `tests/test_split.py`. | No result fix; keep the report wording explicit that this varies pair fractions, not total perturbed-gene/cell counts. |
| 9 | 🟡 | Metric edge cases | The strong mask uses rank ≤20 even if fewer than 20 genes are significant, and sign/Jaccard masks can be misleading for ties or edge cases. Pearson is correctly NaN for constant or one-element groups, but the tests do not cover tied ranks, NaN DE fields, or fewer-than-20 significant genes. | [metrics.py](../../src/virtual_cells/metrics.py):32-68. | Add tie/NaN tests and clearly document that strong is rank-based, not significance-based. |
| 10 | 🟡 | Test coverage | Unit tests cover split, baselines, metrics, and pooling, but not direct truth-vs-Anndata equality, pair-reverse labels in real data, run co-expression isolation, or the 72% offset claim. | `tests/test_evaluate.py`, `tests/test_split.py`, `tests/test_baselines_metrics.py`; 39 tests pass. | Add a small direct-data truth test and explicit co-expression cache isolation test. |

## 3. Claims checked

- **Seed-1 truth Δ.** Independent direct recomputation of pooled perturbation means minus direct control mean matched `predictions.npz` truth Δ. Maximum absolute mismatch was 6.18e-6 for seed 1, 7.05e-6 for seed 2, and 7.08e-6 for seed 3. Project claims about 1e-5; supported.
- **Seed-1 0-unseen strong-gene MSE.** Independent result: GEARS 0.1736; project 100% seed average 0.1457. The project value is an average over 3 seeds, not seed 1. The values are compatible but not directly comparable.
- **Seed-1 0-unseen non-responsive MSE.** Independent: GEARS 0.004382; perturbed mean 0.000456, ratio 9.61×. Project overall mean: 0.003898 vs 0.000595, ratio 6.55×. Both show a substantial GEARS penalty.
- **Seed-1 2-unseen non-responsive MSE.** Independent: GEARS 0.005472; perturbed mean 0.000834. Project overall mean: 0.003944 vs 0.000665.
- **Offset.** Independent seed-1 0-unseen result: residual mean +0.02895 and truth mean also positive, but not in a 72%-formula. The project claim of “~72%” is therefore not verified.
- **Main headline MSE trend.** Project strong-gene seed means: 0/1/2/unseen-single GEARS 0.146/0.236/0.367/0.222 vs perturbed mean 0.567/0.514/0.517/0.243. The trend is clearly visible, although the 2-unseen and single values are close to/noisy for some metrics.
- **Additive for 0-unseen.** Project values: MSE 0.001876, Pearson 0.927144, sign 0.998889, Jaccard 0.479354. It beats GEARS on the reported metrics. Supported.

## 4. Docs vs code mismatches

- [02_methods_and_workflow.md](../../docs/02_methods_and_workflow.md):59 says test perturbations are never used for graph building, gene selection or normalization. This is true for the run-time split and co-expression code, but false at the inherited dataset level because the 5,045-gene HVG selection used all cells.
- [01_agent_development_log.md](../../docs/01_agent_development_log.md):356 says 12 perturbations have fewer than 20 significant genes; data and [02_methods_and_workflow.md](../../docs/02_methods_and_workflow.md):107 show 5. Development note is inconsistent.
- [01_agent_development_log.md](../../docs/01_agent_development_log.md):324 presents the 72% offset as an established explanation but gives no decomposition formula or source script. It should be changed to a measured finding or removed.
- The development and methods documents otherwise match the implemented split recomputation, scaling choice, pooling, baselines, Wilcoxon metric lists, and GEARS run-specific co-expression caches.

## 5. What you could not check

- No GEARS retraining was performed; the review used committed predictions and did not validate GPU/epoch-to-epoch nondeterminism.
- The exact source of the paper-processed HVG list could not be used to reverse or redo feature selection because the supplied file is already filtered.
- No formal confidence interval/bootstrap was computed against the original per-perturbation CSV; the result is sufficiently clear to identify uncertainty, but a final statistical claim should use the project’s per-seed/per-perturbation files.
