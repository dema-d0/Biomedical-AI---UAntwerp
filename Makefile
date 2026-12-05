# One-command reproduction of the main results (CPU, ~5–10 min). See README, "Quick start".
# Needs the project environment (README, "Install") and, for the data, VC_DATA_DIR (default: data/ in the repo).
# GEARS training (notebook 04) needs a GPU and is run on Colab, not here: its test predictions are committed in results/gears/.

PYTHON ?= python
# "python -m nbconvert", not "python -m jupyter nbconvert": the latter takes jupyter-nbconvert from PATH,
# so with another Python environment active the notebooks would run in that environment.
RUN_NB = cd notebooks && "$(PYTHON)" -m nbconvert --to notebook --execute --inplace

.PHONY: help results eda split baselines evaluation test

help:
	@echo "make results     all tables and figures, in order: eda -> split -> baselines -> evaluation (~5-10 min, CPU)"
	@echo "make eda         01_eda.ipynb: data download, EDA, DE gene lists (Wilcoxon)"
	@echo "make split       02_split.ipynb: train/val/test split by perturbation + leakage checks"
	@echo "make baselines   03_baselines.ipynb: the four baselines + metrics"
	@echo "make evaluation  05_evaluation.ipynb: GEARS (committed predictions) vs baselines, report figures"
	@echo "make test        unit tests (pytest, a few seconds, no data needed)"

results:            # order matters: each notebook reads the outputs of the previous ones
	$(MAKE) eda
	$(MAKE) split
	$(MAKE) baselines
	$(MAKE) evaluation

eda:
	$(RUN_NB) 01_eda.ipynb

split:
	$(RUN_NB) 02_split.ipynb

baselines:
	$(RUN_NB) 03_baselines.ipynb

evaluation:
	$(RUN_NB) 05_evaluation.ipynb

test:
	"$(PYTHON)" -m pytest -q tests/
