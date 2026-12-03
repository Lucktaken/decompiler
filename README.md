# Predicting When Decompilers Fail

SI 670 Applied Machine Learning, Fall 2026. Team MAN: Yifei Xu, Chenxi Jiang, and Wentao He.

We predict whether C recovered by Ghidra or RetDec will recompile and pass all ten ExeBench cases for a target function. The score is computed from the binary, recovered C, and build metadata. We evaluate whether the score helps prioritize validation and choose between the two tools.

- [Final report](output/pdf/SI670F26_Final_Report_MAN.pdf) and [48 × 36 inch poster](output/pdf/SI670F26_Poster_MAN.pdf)
- [Measured results](evidence/README.md), [run manifest](runs/manifest.json), and [poster pitch](evidence/POSTER_PITCH.md)
- [Milestones and acceptance criteria](TODO.md), [proposal](SI670F26_project_proposal_MAN.pdf), and [feasibility pilot](feasibility/RESULTS.md)

The automated evaluation covers four supervised estimators, two baselines, function- and repository-held-out evaluation, a clean final split, calibration, routing, and the optional `-Os` transfer check. The readability study has three blind packets and an analysis script. Its results require independent ratings from the three team members.

The random forest reached ROC-AUC 0.960 with function-grouped validation and 0.916 on the clean final test. In the paired evaluation, the router improved on the best fixed tool by 1.72 percentage points and closed 66.7% of the available oracle gap. The report gives the confidence intervals, per-condition metrics, and performance on outputs that compiled.

## Reproduce the experiment

Use Linux x86-64 with Python 3.12, GNU GCC and Binutils, Ghidra 12.2, JDK 25, and RetDec 5.0. The Voyager run used Ubuntu 24.04 and GCC 13.3. The Dockerfile pins and checks the three tool archives. On Windows, use WSL2, Docker, or the Linux checkout on Voyager for the pipeline. The earlier scripts under `feasibility/` intentionally retain their WSL-only pilot setup.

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

`make labels`, `make features`, `make models`, and `make figures` expose the individual stages. `make results` can reuse the frozen local run cache. Set `RUN` to a fresh directory to change the label protocol or start a new experiment. Set `GHIDRA_WORKERS`, `RETDEC_WORKERS`, and `JOBS` to fit the host. On Voyager we used 24 Ghidra batch workers with in-JVM parallelism capped. The pipeline pins the SHA-256 of each ExeBench archive. With the official tool releases extracted, `make results` downloads only ExeBench and creates its own artifacts under `runs/full/`.

```bash
docker build --platform linux/amd64 -t si670-man .
docker run --rm -v "$PWD:/work" si670-man make results
```

Choose a writable mount for the container's non-root user. On Ubuntu without Docker, install `gcc`, `binutils`, `libncurses-dev`, and `libsqlite3-dev`. If development headers are extracted into a user-owned prefix, set `SI670_INCLUDE` to its include directory.

## Evaluation design

- `label/` builds hidden-symbol shared objects, verifies the stripped twins, and generates and runs a typed harness. Ghidra is told the target entry point, including for stripped objects, and RetDec uses the same address range. Any unsupported interface, failed original, or absent target has an explicit exclusion rather than a negative label.
- `features/` and [`features.yaml`](features.yaml) define 69 predictors across disassembly, control flow, decompiled C, Halstead measures, ratios, and build metadata. Source paths, IDs, compiler errors, label statuses, and test results are excluded from estimator inputs.
- `models/` saves common outer folds, tunes estimators and calibrators inside those folds, and removes cross-split repository and body-hash overlap from final evaluation. The paired router learns a switching margin in training and is compared with the fixed tools and an oracle in held-out pairs.
- `reporting/` generates figures, the final report, the poster, and separately randomized readability packets. `make readability` creates those packets under `runs/full/blind_packets/`. After ratings are collected, put the independently filled sheets in `A.csv`, `B.csv`, and `C.csv` and run `python -m reporting.readability --ratings path/to/ratings`. The analysis computes ordinal agreement, proposes a second round when appropriate, and draws the scatter only once human data exist.

The primary target is the raw harness result. RetDec's and Ghidra's extra or missing inferred return values are counted against the raw label per the frozen protocol. `-Os` is evaluated separately and does not inform the model comparison. A pass measures agreement on the supplied tests. The report gives the reference exclusions and shows performance within the subset that compiled.

## Artifacts and licenses

The portable cache includes `index.csv`, `labels.parquet`, `features.parquet`, fold assignments, measured results, and plot inputs. Per-output validation traces and full decompiled bodies remain with the original run on Voyager. The repository tracks source-free copies of the labels, numeric features, results, and manifest. Downloaded archives, binaries, decompiled bodies, run logs, and the blind answer key stay in the private cache. The GitHub working branch follows [the experiment plan](TODO.md) based on `9d2bd87`.

ExeBench's inputs and wrapper additions are MIT licensed. The original C functions keep their [upstream repository licenses](https://github.com/jordiae/exebench#license), which also matter when redistributing recovered code. Ghidra is Apache 2.0 and RetDec is MIT. The course handout is kept in the private repository. Remove it before making the project public.
