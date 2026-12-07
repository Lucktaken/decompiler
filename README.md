# Predicting When Decompilers Fail

SI 670 Applied Machine Learning, Fall 2026. Team MAN: Yifei Xu, Chenxi Jiang, and Wentao He.

We predict whether C recovered by Ghidra or RetDec works as a drop-in replacement under the known original ExeBench interface. The recovered function must compile through the adapter and pass all ten tests. We use the binary, recovered C, and build metadata to score outputs before validation.

- [Final report](output/pdf/SI670F26_Final_Report_MAN.pdf) and [48 × 36 inch poster](output/pdf/SI670F26_Poster_MAN.pdf) ([editable PowerPoint](output/pdf/SI670F26_Poster_MAN.pptx))
- [Measured results](evidence/README.md), [run manifest](runs/manifest.json), and [poster pitch](evidence/POSTER_PITCH.md)
- [Milestones and acceptance criteria](TODO.md), [proposal](SI670F26_project_proposal_MAN.pdf), and [feasibility pilot](feasibility/RESULTS.md)

The evaluation compares four supervised estimators with majority, optimization-level, instruction-count, and tool-identity baselines. It uses function- and repository-held-out validation, a clean final split, calibration, routing, and an optional `-Os` transfer check.

On Ghidra outputs, the random forest reached ROC-AUC 0.956 in function-grouped validation, 0.938 on compilable development outputs, and 0.916 on the clean final test. The pooled development ROC-AUC was 0.961, compared with 0.963 after excluding return-presence rejections and 0.960 after excluding arity rejections. With strict return checking, the router gained 1.72 percentage points over the fixed tool across 1,630 development pairs. RetDec ran only on development, so routing has no clean held-out test. On the 1,624 pairs with a stable label under both return rules, the refitted gain was 1.97 points under the strict rule and 2.59 points when void callers ignored extra inferred returns. [Measured results and intervals](evidence/README.md)

## Refit the model comparison from this repository

With Python 3.12, GNU Make, and the packages in `requirements.txt` installed, run:

```bash
make reproduce
```

This refits all estimators and baselines using the committed Parquet files, frozen fold assignments, and headline-cell audit in [evidence/](evidence/). It writes comparison tables, paired intervals, within-tool results, and predictions under `runs/reproduced/`. Set `JOBS` to fit your machine. The command runs without the ExeBench archives, Ghidra, RetDec, or the private cache. Results can differ slightly across platforms. A Windows refit with the pinned requirements matched every baseline exactly, and the random forest's raw-label ROC-AUC and AP to three decimals. The compilable-only subsets have few failures (33 in the final split), so they move more: the forest's final compilable-only ROC-AUC was 0.867 against the committed 0.886. Weaker estimators moved by up to 0.024 on raw labels and 0.067 on compilable-only subsets.

ROC-AUC and average precision use pre-calibration scores. Brier score, ECE, coverage, and routing use calibrated probabilities. Run `python -m models.interface_analysis` to refit the interface exclusions from the committed data and per-row adapter reasons.

## Run the unit tests

```bash
python -m pip install -r requirements-test.txt
make test
```

The tests cover adapter rules, comparison tolerances, disassembly and control flow, fold assignments, and evaluation metrics. They use local fixtures.

## Run the full pipeline

The native run used Voyager, a University of Michigan School of Information Linux server with 80 logical CPUs and 503 GiB RAM. It ran Ubuntu 24.04, GCC 13.3, and Python 3.12. Use Linux x86-64 with GNU GCC and Binutils, Ghidra 12.2, JDK 25, and RetDec 5.0. The feasibility scripts retain their original WSL setup.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GHIDRA_HOME=/path/to/ghidra_12.2_PUBLIC
export JAVA_HOME=/path/to/jdk-25.0.1+8
export RETDEC_HOME=/path/to/retdec
export PATH="$JAVA_HOME/bin:$PATH"
make results
make size-transfer
make report poster
```

`make labels`, `make features`, `make models`, and `make figures` expose individual stages. `make results` can reuse the frozen local cache or download the pinned ExeBench archives and generate the run under `runs/full/`. Set `RUN` to a fresh directory for a different label protocol or experiment. Set `GHIDRA_WORKERS`, `RETDEC_WORKERS`, and `JOBS` to fit the host. Voyager used 24 Ghidra batch workers with in-JVM parallelism capped.

With the frozen raw run available, regenerate the supplemental evidence used by the revised report, then rebuild the PDFs:

```bash
python -m models.review_diagnostics --out runs/full/results
python -m models.return_sensitivity --out runs/full/results
python -m label.reference_review --notes evidence/reference_audit_notes.csv --out runs/full/results/reference_review.json
python -m models.interface_analysis --run-dir runs/full --out runs/full/results
make report poster
```

The Dockerfile pins and checks the three tool archives. The project verified the native Voyager run. The Docker image remains unbuilt.

```bash
docker build --platform linux/amd64 -t si670-man .
docker run --rm -v "$PWD:/work" si670-man make results
```

Choose a writable mount for the container's non-root user. On Ubuntu without Docker, install `gcc`, `binutils`, `libncurses-dev`, and `libsqlite3-dev`. If development headers are extracted into a user-owned prefix, set `SI670_INCLUDE` to its include directory.

## Evaluation design

- `label/` builds hidden-symbol shared objects, verifies the stripped twins, and generates and runs a typed harness. Ghidra is told the target entry point, including for stripped objects, and RetDec uses the same address range. Any unsupported interface, failed original, or absent target has an explicit exclusion rather than a negative label.
- `features/` and [`features.yaml`](features.yaml) define 69 predictors across disassembly, control flow, decompiled C, Halstead measures, ratios, and build metadata. Source paths, IDs, compiler errors, label statuses, and test results are excluded from estimator inputs.
- `models/` saves common outer folds, tunes estimators and calibrators inside those folds, and removes cross-split repository and body-hash overlap from final evaluation. The paired router learns a switching margin in training and is compared with the fixed tools and an oracle in held-out pairs.
- `reporting/` generates figures, the final report, and the poster. A future human readability study can use `make readability` to create blind packets under `runs/full/blind_packets/`. After collecting independent ratings in `A.csv`, `B.csv`, and `C.csv`, run `python -m reporting.readability --ratings path/to/ratings`. The analysis computes ordinal agreement and correlations with both predicted and observed failure for each rated output.

The primary target requires the original arity and return presence. The routing sensitivity run lets a void caller discard an extra inferred result while still requiring a result for value-returning targets. The `-Os` evaluation is separate. We interpret the comparison in settings where the original calling interface is known.

## Known limitations

- Model selection, calibration, coverage, and routing reuse the out-of-fold development predictions that are also reported, so development metrics are slightly optimistic. The clean final test is unaffected. RetDec ran only on development (`test_real`), so the router has no held-out check.
- The body hash (`label/dataset.py`) removes only preprocessor lines and whitespace. Near-duplicates that differ in comments or identifiers can fall into different function folds. The repository-held-out ROC-AUC of 0.949 bounds the effect.
- The -O0 to -O3 transfer (`models/experiment.py`) trains on Ghidra and RetDec -O0 rows but tests on Ghidra -O3 rows, while the -O3 control trains on Ghidra only. The gap between 0.858 and 0.946 mixes the level shift with tool mix and training size.
- The argument-count audit compares recovered slots with the parameters the source mentions and with the matched -O0 arity. It does not test whether an omitted parameter is live. 546 of 839 arity rejections (498 of 573 for Ghidra) had room for every mentioned parameter, so strict pass rates may understate Ghidra's fidelity. Ranking is not affected: Ghidra ROC-AUC was 0.953 without these rows.
- The `bt` opcode check in `features/extract.py` is recorded in [evidence/bt_feature_check.md](evidence/bt_feature_check.md). The frozen features contain no memory-operand `bt` instructions.

## Artifacts and licenses

The repository tracks source-free labels, numeric features, fold assignments, measured results, and the manifest. The full Voyager cache also holds the original index, validation traces, binaries, and decompiled bodies. Downloaded archives and the blind answer key stay in the private cache. The GitHub working branch follows [the experiment plan](TODO.md) based on `9d2bd87`.

ExeBench's inputs and wrapper additions are MIT licensed. The original C functions keep their [upstream repository licenses](https://github.com/jordiae/exebench#license), which also matter when redistributing recovered code. Ghidra is Apache 2.0 and RetDec is MIT. The course handout is kept in the private repository. Remove it before making the project public.
