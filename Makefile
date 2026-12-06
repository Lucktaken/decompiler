PYTHON ?= python3
RUN ?= runs/full
DATA ?= data
JOBS ?= 12
GHIDRA_WORKERS ?= 4
RETDEC_WORKERS ?= 4
BOOTSTRAP ?= 1000
EXTENSION ?= runs/size_transfer
DELIVERABLES ?= output/pdf
REPLAY ?= runs/reproduced

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1

.PHONY: labels features models figures results report poster evidence readability size-transfer reproduce test
labels: $(RUN)/label_audit.json
features: $(RUN)/features.parquet
models: $(RUN)/results/.models-complete
figures: $(RUN)/results/figures/.figures-complete
results: figures
reproduce:
	$(PYTHON) -m models.reproduce --evidence evidence --out $(REPLAY) --jobs $(JOBS) --bootstrap $(BOOTSTRAP)
test:
	$(PYTHON) -m pytest -q
readability: $(RUN)/results/readability_design.json

# A run is a frozen cohort. Use a fresh RUN to evaluate changes to labeling.
$(RUN)/labels.parquet:
	$(PYTHON) -m label.pipeline --data $(DATA) --download --run-dir $(RUN) --jobs $(JOBS) --ghidra-workers $(GHIDRA_WORKERS) --retdec-workers $(RETDEC_WORKERS)

$(RUN)/label_audit.json: $(RUN)/labels.parquet label/audit.py
	$(PYTHON) -m label.audit --run-dir $(RUN)

$(RUN)/features.parquet: $(RUN)/label_audit.json $(wildcard features/*.py) features.yaml
	$(PYTHON) -m features.extract --run-dir $(RUN)

$(RUN)/results/.models-complete: $(RUN)/features.parquet $(wildcard models/*.py)
	$(PYTHON) -m models.experiment --run-dir $(RUN) --bootstrap $(BOOTSTRAP) --jobs $(JOBS)
	touch $@

$(RUN)/results/readability_design.json: $(RUN)/results/.models-complete reporting/readability.py
	$(PYTHON) -m reporting.readability --run-dir $(RUN)

$(RUN)/results/figures/.figures-complete: $(RUN)/results/.models-complete $(wildcard $(RUN)/results/readability_scatter.csv $(RUN)/results/instruction_subgroups.csv) reporting/figures.py
	$(PYTHON) -m reporting.figures --run-dir $(RUN)
	touch $@

size-transfer: $(RUN)/results/.models-complete
	$(PYTHON) -m label.pipeline --data $(DATA) --download --splits test_real --limit 300 --levels Os --paired 0 --run-dir $(EXTENSION) --jobs $(JOBS) --ghidra-workers $(GHIDRA_WORKERS)
	$(PYTHON) -m label.audit --run-dir $(EXTENSION)
	$(PYTHON) -m features.extract --run-dir $(EXTENSION)
	$(PYTHON) -m models.size_transfer --run-dir $(RUN) --extension $(EXTENSION) --jobs $(JOBS)

report poster: $(RUN)/results/figures/.figures-complete
	$(PYTHON) -m reporting.deliverables --run-dir $(RUN) --out $(DELIVERABLES) --only $@

evidence: $(RUN)/results/.models-complete
	$(PYTHON) -m label.acceptance --run-dir $(RUN) --data $(DATA)
	$(PYTHON) -m reporting.evidence --run-dir $(RUN) --out evidence
