# Virtual Cells: can GEARS predict unseen genetic perturbations?

Group project for the **Biomedical Artificial Intelligence** course, University of Antwerp (2026/27). Supervisor: Prof. Wout Bittremieux.

## Research question
Can **GEARS** (Roohani et al., *Nat. Biotechnol.* 2024) predict the gene-expression changes caused by genetic perturbations it has **never seen in training**? And does its advantage over simple baselines shrink as the test perturbations become less similar to the training ones?

We compare GEARS with four simple baselines on four test groups of increasing difficulty:
- double perturbations with 0, 1 or 2 genes unseen in training;
- unseen single genes.

We also run a scaling experiment with 25 / 50 / 100 % of the training perturbations.

The full method, with the reasoning behind each choice, is in [docs/02_methods_and_workflow.md](docs/02_methods_and_workflow.md).

## Status
| # | Step | Where | Status |
|---|---|---|---|
| 1–2 | Data loading + exploratory data analysis | [notebooks/01_eda.ipynb](notebooks/01_eda.ipynb), [results/eda/](results/eda/) | ✅ done |
| 3 | Split by perturbation + leakage checks | [notebooks/02_split.ipynb](notebooks/02_split.ipynb), [results/splits/](results/splits/) | ✅ done |
| 4 | Baselines (no change, perturbed mean, matching mean, additive) | [notebooks/04_baselines.ipynb](notebooks/04_baselines.ipynb) | ✅ |
| 5 | GEARS training (from scratch, 3 seeds + scaling runs) | [notebooks/03_gears.ipynb](notebooks/03_gears.ipynb), [results/gears/](results/gears/) | ✅ 9 runs |
| 6 | Evaluation + scaling experiment | [notebooks/05_evaluation.ipynb](notebooks/05_evaluation.ipynb), [results/evaluation/](results/evaluation/) | ✅ |

## Data
- **Norman et al., *Science* 2019**, "Exploring genetic interaction manifolds constructed from rich single-cell phenotypes" (GEO [GSE133344](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE133344)). It is a Perturb-seq screen with CRISPR activation in the K562 cell line, covering 105 single genes and 131 gene pairs.
- We use the **preprocessed version distributed by GEARS**. It comes from the Harvard Dataverse, the same files that `cell-gears` 0.1.2 downloads:

  | File | Size |
  |---|---|
  | `norman.zip` | ~160 MB zipped, ~2.2 GB unzipped |
  | GO gene list | small |
  | essential-gene list | small |

- The notebook downloads the data automatically the first time it runs (code in [src/virtual_cells/data.py](src/virtual_cells/data.py)).
- **The data are never stored in this repository.** On Colab they are cached in Google Drive; locally they go in a folder you choose.
- Known data issues are documented in [docs/01_development.md](docs/01_development.md) (Report notes):
  - the file labels the cells `A549`, but they are K562;
  - genes were selected on all cells.

## Repository layout
```
notebooks/          one notebook per workflow step (01_eda, 02_split, 03_gears)
src/virtual_cells/  helper code used by the notebooks
  data.py           condition labels, Δ (perturbed − control mean), data download
  de.py             differentially expressed genes (Wilcoxon test vs control)
  split.py          train/val/test split by perturbation (GEARS 'simulation') + leakage checks
  gears_run.py      one GEARS training run (seed, fraction of training perturbations) + saved predictions
tests/              unit tests for src/ (pytest)
results/            small outputs (figures, CSV tables), committed
docs/               development log + report notes, methods (start at docs/00_README.md)
requirements.txt    pinned dependencies
```

## How to run

### Option A – Google Colab (recommended)
1. Open the notebook in Colab: <https://colab.research.google.com/github/dema-d0/Biomedical-AI---UAntwerp/blob/main/notebooks/01_eda.ipynb>
2. **While the repository is private:**
   - when Colab asks, allow it to access your GitHub account, including private repositories;
   - create a GitHub fine-grained token with read-only *Contents* access to this repository;
   - save the token as a Colab secret named `GITHUB_TOKEN` (key icon in the left sidebar), and turn on *Notebook access*.

   The setup cell uses the token only to clone the repository and does not keep it in the clone.
3. Choose **Runtime → Run all**. The first cell does the setup:
   - installs the packages;
   - mounts Google Drive and clones this repository;
   - downloads the data once to `MyDrive/virtual_cells/data`. To use another folder, set the environment variable `VC_DATA_DIR`.

The EDA does not need a GPU. The GEARS steps will need a T4 GPU runtime.

### Option B – Local (Linux/macOS, Python 3.11)
```bash
git clone https://github.com/dema-d0/Biomedical-AI---UAntwerp.git   # private repo: needs your GitHub login
cd Biomedical-AI---UAntwerp
python3.11 -m venv .venv && source .venv/bin/activate
# EDA and tests only (no torch needed):
pip install scanpy==1.11.5 anndata==0.12.19 umap-learn==0.6.0 matplotlib pandas numpy scipy pytest jupyter
# data folder outside the repo (about 2.5 GB free space needed)
export VC_DATA_DIR=/path/to/data
cd notebooks && jupyter nbconvert --to notebook --execute --inplace 01_eda.ipynb
```
- With `uv`, run `uv venv --python 3.11 .venv` and then `uv pip install …` with the same packages.
- If `VC_DATA_DIR` is not set, the notebook uses `data/` inside the repo, which `.gitignore` excludes.
- The GEARS packages (`cell-gears`, `torch_geometric`, `torch`) are listed in [requirements.txt](requirements.txt). They are needed from step 3 onwards (the split uses GEARS's code): `pip install cell-gears==0.1.2 torch_geometric==2.8.1 torch`.

**Run time and memory of the EDA**, measured locally on CPU (per-step timings are in [results/eda/timings_seconds.csv](results/eda/timings_seconds.csv)):

| Situation | Time |
|---|---|
| First run (download + DE tests) | ~4 min |
| Cached data | ~1–2 min |

Peak RAM is ~4 GB.

### Tests
```bash
pytest tests/
```
The tests check:
- condition-label parsing and pooling (`A+ctrl` = `ctrl+A`);
- the Δ computation;
- the DE-gene function, on small synthetic data where the planted differentially expressed genes must be found.

They need no download and run in a few seconds.

## Reproducibility
- Fixed random seed (`SEED = 0`) in every notebook. The package versions are printed in the first cell.
- Results in `results/` are produced only by the notebooks. To regenerate them, run the notebooks top to bottom.
- Split rule: perturbations, not cells, are assigned to train, validation or test. Test perturbations are never used before the final evaluation. This includes graph building, gene selection and normalisation statistics.

## Documentation
| File | Content |
|---|---|
| [docs/01_development.md](docs/01_development.md) | what we did per step, assumptions and decisions, the team's human feedback, report notes |
| [docs/02_methods_and_workflow.md](docs/02_methods_and_workflow.md) | method and status of every step |
| [docs/03_human_feedback_todo.md](docs/03_human_feedback_todo.md) | open human checks and decisions, with urgency |

## Use of AI assistance
Parts of the code and documentation were written with an AI coding agent (Claude Code), under the team's supervision. What the agent did, the decisions, and how the team checked the work are in [docs/01_development.md](docs/01_development.md).

## References
- Norman T. M. et al. (2019). Exploring genetic interaction manifolds constructed from rich single-cell phenotypes. *Science* 365, 786–793.
- Roohani Y., Huang K., Leskovec J. (2024). Predicting transcriptional outcomes of novel multigene perturbations with GEARS. *Nature Biotechnology* 42, 927–935.

## Authors
Marco De Meo
Sebastián Van Dooren
Inas Yachou
Younes Alem
