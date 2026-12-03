# Independent review — Step 7b

## Summary

- I found no verified bug that invalidates the prediction, delta, or bootstrap results.
- GEARS is trained from scratch; the project does not call `load_pretrained`, and the project patches do not alter the loss or validation-based epoch selection.
- The run-specific co-expression cache is correctly unique and is built with the run's training conditions only; no test or validation cells enter it.
- Seed-0 bootstrap values reproduce the committed CSV exactly. Re-running with seed 12345 changes CI boundaries only; none of the sign conclusions change.
- The strongest remaining issues are presentation/overclaiming and an unused test-batch-size parameter, not pipeline invalidation.

## Findings table

| # | Severity | Area | Finding | Evidence | Suggested fix |
|---|---|---|---|---|---|
| 1 | 🟡 minor | GEARS data loader | `test_batch_size=128` is requested, but installed GEARS `PertData.get_dataloader` creates the test loader with `batch_size=32` and ignores `test_batch_size`. This can change only batching of test/evaluation, not means or model training, and the project already uses batch-by-batch running sums. | Project: `src/virtual_cells/gears_run.py:249`; GEARS: `.venv/lib/python3.11/site-packages/gears/pertdata.py:460-468`. | State that test batching is 32 or patch GEARS to use the parameter correctly; neither requires retraining unless exact floating behavior is treated as material. |
| 2 | 🟡 minor | Bootstrap interpretation | The notebook's wording “shrinking advantage is not a chance effect” is stronger than the method: the bootstrap resamples test perturbations only while keeping all three trained models fixed. It does not bootstrap training/model noise. | Notebook §5b at lines 1203-1207 of `notebooks/05_evaluation.ipynb`; implementation in `src/virtual_cells/evaluate.py:65-94`; the three seed means in `advantage_by_group.csv`. | Use “robust to test-set resampling” rather than “not a chance effect”; keep the training-noise distinction explicit. |
| 3 | 🟡 minor | Multiple comparisons | The bootstrap output includes many pairwise group comparisons, but §5b explicitly says they are uncorrected. This is appropriately disclosed, not a computational bug. | 22 rows in `results/evaluation/advantage_bootstrap.csv`, and `05_evaluation.ipynb:1205-1207`. | If the report claims family-wide significance, apply a multiple-comparison correction or report that each interval is one comparison at a time. |
| 4 | 🟡 minor | Light training evaluation | The per-epoch training evaluation is reduced to 100 batches. It does not alter training batches, backward pass, optimizer, scheduler, or the validation score used for selection. | Wrapper: `gears_run.py:78-106`; original: `.venv/lib/python3.11/site-packages/gears/gears.py:499-575`, especially validation selection at 570-572. | No fix; retain the change as an explicit implementation/verification caveat. |

## What I verified, with numbers

- GEARS signature defaults match the project: hidden 64, epochs 20, learning rate 0.001, batch 32, test batch 128. GEARS `model_initialize` also defaults 1 GO/GNN layer, 16 decoder hidden, 20 neighbors, threshold 0.4, uncertainty off, direction lambda 0.1. GEARS `train` defaults weight decay 0.0005 and the project uses that because it does not override it.
- Run `seed1_frac100`: prediction and truth shapes are `(107, 5045)`, 97 unique test perturbations, 28,754 test cells. Both gene-id arrays exactly match `adata.var_names`, and gene-name arrays match `adata.var["gene_name"]`.
- Stored `ctrl_mean` differs from a direct control-cell mean over the H5AD by `0.0` exactly for seed 1. Stored pooled test truth differs from direct H5AD weighted-pool truth by at most `6.180035738267975e-06`, consistent with float32 storage.
- The independent seed-1 fraction-100 perturbed-mean vector is replicated across all 97 test rows with maximum error `0.0`. Recomputed norms for fraction 100/50/25 are 2.285440/2.124660/1.932606, respectively.
- Baseline fraction-100 training data contained 107 pooled training perturbations; fraction 50 and 25 contained 88 and 78 pooled training perturbations. Singles remained in all subsets. These counts and the nested pair sampling follow `scaling_subset`.
- Seed-0 reruns reproduce all 22 project bootstrap rows and exact point estimates. Examples: MSE strong pair-0 `0.42108205`, pair-1 `0.27811571`, pair-2 `0.15020557`, single `0.02089589`; all match `advantage_bootstrap.csv`/`advantage_by_group.csv` within roundoff.
- Alternate seed 12345 leaves every sign and every interval's inclusion/exclusion of zero unchanged. The MSE-singles CI remains the only principal 100%-data group CI crossing zero (both seed 0 and seed 12345). Additive comparisons remain below zero.
- No direct GEARS retraining or GPU execution was needed or performed.

## What could not check

- I could not independently verify a model's 20-epoch weights, stochastic Colab execution, or GPU nondeterminism. I verified the source, hyperparameter signatures, patch semantics, prediction aggregation, truth/controls, splits, baselines, and bootstrap from the committed files.
- I could not rerun 9 GEARS trainings; the prompt limited this review to no training.
