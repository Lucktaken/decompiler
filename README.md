# Predicting When Decompilers Fail

SI 670 Applied Machine Learning, Fall 2026. Team MAN (Yifei Xu, Chenxi Jiang, and Wentao He).

A decompiler can recover C that looks plausible and still fails to compile or produces the wrong output. We train a model to flag those cases before testing. An output passes when it compiles through an adapter for the known original interface and matches all ten ExeBench tests.

- [Final report](output/pdf/SI670F26_Final_Report_MAN.pdf)
- [48 × 36 inch poster](output/pdf/SI670F26_Poster_MAN.pdf), [editable PowerPoint](output/pdf/SI670F26_Poster_MAN.pptx), and [one-minute pitch](evidence/POSTER_PITCH.md)
- [Results and intervals](evidence/README.md), [run manifest](runs/manifest.json), and [project checklist](TODO.md)
- [Original proposal](SI670F26_project_proposal_MAN.pdf) and [feasibility pilot](feasibility/RESULTS.md)

## What we found

The random forest reached ROC-AUC **0.956** on Ghidra development outputs, **0.938** on the development outputs that compiled, and **0.916** on the clean Ghidra final set. The pooled development ROC-AUC was 0.961. It was 0.963 after excluding return-presence rejections and 0.960 after excluding argument-count rejections.

On 1,630 development pairs, choosing between Ghidra and RetDec gained 1.72 percentage points over the best fixed tool. On the same 1,624 pairs with stable labels under both return rules, that gain was 1.97 points under the strict rule and 2.59 points when the caller could discard an extra inferred return. RetDec ran only on development. [Routing results](evidence/router.json) · [Matched return-rule comparison](evidence/return_sensitivity.json)

## Refit the models and run tests

Use Python 3.12 and GNU Make. The checked-in labels, features, and fold assignments are enough to refit the comparison. Set `JOBS` for your machine. Results go to `runs/reproduced/`.

```bash
python -m pip install -r requirements.txt
make reproduce
python -m models.interface_analysis
```

The last command refits the interface-exclusion checks using the saved adapter reasons. ROC-AUC and average precision use scores before calibration. Brier score, expected calibration error, coverage, and routing use calibrated probabilities.

```bash
python -m pip install -r requirements-test.txt
make test
```

The tests use local fixtures for signatures, output comparison, disassembly, folds, and metrics.

## Run the full experiment

We ran the experiment on Voyager, a University of Michigan School of Information server with 80 logical CPUs, 503 GiB of RAM, Ubuntu 24.04, and GCC 13.3. The pipeline uses x86-64 Linux, GNU GCC and Binutils, Ghidra 12.2, JDK 25, and RetDec 5.0. On Ubuntu, install `gcc`, `binutils`, `libncurses-dev`, and `libsqlite3-dev`. Set `SI670_INCLUDE` if development headers live in a separate include directory.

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
```

`make results` can reuse a cache or download the pinned ExeBench archives and build a run in `runs/full/`. The individual stages are `make labels`, `make features`, `make models`, and `make figures`. Use a fresh `RUN` for a different label protocol. Set `GHIDRA_WORKERS`, `RETDEC_WORKERS`, and `JOBS` for the host. Voyager used 24 Ghidra workers and capped parallelism inside each JVM.

Use the frozen study cache to rebuild the report and poster with the follow-up analyses. The reference audit uses the sample recorded against that run.

```bash
python -m models.review_diagnostics --out runs/full/results
python -m models.return_sensitivity --out runs/full/results
python -m label.reference_review --notes evidence/reference_audit_notes.csv --out runs/full/results/reference_review.json
python -m models.interface_analysis --run-dir runs/full --out runs/full/results
make report poster
```

We verified the native run on Voyager. The Dockerfile pins the tool archives and remains untested. Use a writable mount for the container's non-root user.

```bash
docker build --platform linux/amd64 -t si670-man .
docker run --rm -v "$PWD:/work" si670-man make results
```

## How the code fits together

- `label/` builds and strips binaries, calls both decompilers at a supplied entry address, and checks their output against the original. Unsupported interfaces, failed references, and missing outputs have their own exclusion statuses.
- `features/` extracts the 69 predictors in [features.yaml](features.yaml) from disassembly, recovered C, and build settings. Test results and diagnostics stay out of the model inputs.
- `models/` builds shared folds, fits and calibrates models within those folds, and compares the router with fixed tools and an oracle. It removes development repositories and exact body matches from the final test.
- `reporting/` builds the figures, report, and poster. For a future readability study, `make readability` creates blind packets in `runs/full/blind_packets/`. After the three readers submit `A.csv`, `B.csv`, and `C.csv`, run `python -m reporting.readability --ratings path/to/ratings` to compare their ratings with model scores and test outcomes.

## Limits of the results

- The target assumes a known interface and agreement on ten tests. The final test contains Ghidra outputs. Coverage and routing were studied inside development folds, and selecting the model family on development can make its development score optimistic.
- The body hash normalizes preprocessor lines and whitespace. Comments and renamed identifiers can still let near-duplicates cross function folds. Holding out whole repositories gave ROC-AUC 0.949.
- The -O0 to -O3 comparison trains on both tools at -O0 and tests Ghidra at -O3. The -O3 control trains on Ghidra alone. The gap between 0.858 and 0.946 includes differences in training size and tool mix.
- Of 839 argument-count rejections, 546 signatures had enough slots for every parameter mentioned by the source, including 498 of 573 Ghidra rejections. This check cannot establish which parameters remain live in the binary. Ghidra's ROC-AUC was 0.953 after dropping argument-count rejections.
- On Windows, the pinned dependencies reproduced all baselines exactly and the random forest's raw-label ROC-AUC and average precision to three decimals. The final subset that compiled has just 33 failures. Its ROC-AUC was 0.867 on Windows and 0.886 on Voyager. Other estimators moved by up to 0.024 on raw labels and 0.067 on compilable subsets. [Frozen feature check for `bt`](evidence/bt_feature_check.md)

## Artifacts and licenses

The repository includes outcome tables, numeric features, fold assignments, and the run manifest. Original and recovered code from the full experiment, I/O examples, binaries, validation traces, and the readability answer key live in the private run cache.

ExeBench's inputs and wrapper additions use the MIT license. The original C functions retain their [upstream licenses](https://github.com/jordiae/exebench#license). Ghidra uses Apache 2.0 and RetDec uses MIT. Keep the course handout in the private repository.
