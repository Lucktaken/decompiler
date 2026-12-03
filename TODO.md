# TODO — from proposal to final deliverable

Baseline: `SI670F26_project_proposal_MAN.docx` (one page, 663 words, Team MAN).
Everything below is sequenced so that each milestone produces an artifact the
next one consumes. Checkboxes are the unit of progress; "done when" is the
acceptance test, not a suggestion.

## 0. Ground truth already measured

Do not re-derive these; they come from `feasibility/*.json` and the scripts in
that folder.

| Fact | Value | Source |
| --- | --- | --- |
| test_real functions | 2,134 | `results.json` |
| I/O pairs per function | exactly 10 (min = median = max) | measured |
| functions with trivial I/O | 0 | `results.json` |
| distinct repositories (owner/repo) | 1,146; 773 singletons | measured |
| repos with >= 5 functions | 78, covering 620 functions (29%) | measured |
| prebuilt x86 asm text O0/Os/O3 | present for all 2,134 | measured |
| `real_exe_wrapper` | present for all, but C++ with `clib/synthesizer.h`, nlohmann/json and an absolute `/tmp/...c` include — not reusable as is | measured |
| interface types | 124 distinct strings; scalars, `string`, `array(T#N)`; 29 records carry pointer/struct types | measured |
| return types | void 1,376; int 436; char* 131; float 69; other 122 | measured |
| compile rate | 48 / 50 with gcc 11.4 | `results.json` |
| Ghidra 12.2 | 5 / 6 binaries, 6 functions each, ~15 s per binary | `ghidra.json` |
| RetDec 5.0 | 5 / 5 that built, whole-file C compiles | `retdec.json` |
| label loop | original + Ghidra + RetDec all pass 3/3 cases for `num2str` | `label_loop.json` |
| expected decompilations | ~11,000; ~2 h on 18 cores for Ghidra alone | arithmetic below |

Compute arithmetic: 2,134 functions x {O0, O3} x {stripped, unstripped} = 8,536
Ghidra runs; 8,536 x 15 s / 18 cores ~ 2 h. RetDec on a 500-function paired
subset x 2 levels x 2 strip states = 2,000 runs, under an hour serial. Storage
is dominated by decompiled C and logs, roughly 300-400 MB.

## 1. Milestones

| ID | Milestone | Output | Blocks |
| --- | --- | --- | --- |
| M1 | Harness and label engine | `label/` package, `labels.parquet` | M2-M7 |
| M2 | Full experiment matrix | binaries, decompiled C, run logs | M3 |
| M3 | Label audit | base rates, failure taxonomy, stability | M4-M8 |
| M4 | Feature table | `features.parquet`, `features.yaml` | M5-M7 |
| M5 | Models and validation | results tables, calibration curves | M6-M7 |
| M6 | Router | gap-closed estimate with CI | M9 |
| M7 | Explanation (RQ2) | importance and ablation tables | M9 |
| M8 | Human study (RQ5) | 360 ratings, alpha, correlation | M9 |
| M9 | Report, poster, release | PDF, poster, tagged repo | — |

## M1 — Harness and label engine

- [ ] M1.1 Freeze the interface subset. Parse `signature`, `real_iospec.typemap`
      and `real_io_pairs` for all 2,134 records; emit `label/interface.json`
      with a support flag per record.
      Support: `int8/16/32/64`, `uint8/16/32/64`, `float32/64`, `string`,
      `array(T#N)`. Exclude and log: any `struct`, pointer, or `const char *`
      outside `string` (29 records expected).
      Done when: supported + excluded = 2,134, and the exclusion reasons are
      counted by type.
- [ ] M1.2 Parameter marshalling. Build one C `main` per (function, case):
      read a JSON case, declare variables exactly as the typemap says, call the
      function, print liveouts as JSON. Fixed-size arrays are declared on the
      stack; strings are `strdup`-ed into a buffer of the original length.
      Done when: 200 random cases round-trip through the harness with the
      original function and produce byte-identical JSON to `real_io_pairs`.
- [ ] M1.3 Signature normalisation. Ghidra infers `(long, long)`; RetDec emits
      `int64_t`. Rewrite each decompiled function header to the ExeBench
      signature using a generated forward declaration plus a renamed definition.
      Done when: for 20 functions, both decompilers' bodies compile against the
      original signature with no manual edit.
- [ ] M1.4 Function extraction. Ghidra: split on `/*FUNC name */`; RetDec: take
      the block whose header contains the name. Fallback when the symbol was
      renamed: match by address from `asm.func_asm` labels.
      Done when: extraction finds the target in 100/100 sampled outputs, and
      reports `not_found` instead of silently taking the wrong body.
- [ ] M1.5 Type shim, two variants. `raw` (no edits) and `shimmed` (declared
      prototype, `undefined*`/`unaff_*` replaced by the typemap type, explicit
      casts). Both produce a label.
      Done when: the shim is data-driven from `typemap`, not hand-coded per
      function; the raw-vs-shimmed disagreement rate is reported.
- [ ] M1.6 Runner. One process per case, 5 s timeout, capture exit code,
      stdout, stderr, signal. Classify: `compile_fail`, `timeout`, `crash`,
      `output_mismatch`, `pass`, `harness_error`.
      Done when: rerunning 100 functions twice gives identical labels for
      >= 95% of them; `harness_error` is < 2% and never counted as `y = 0`.

## M2 — Experiment matrix

- [ ] M2.1 Compile all supported functions at O0 and O3, unstripped and
      stripped (`-s`), with `gcc -shared -fPIC`. Store SHA-256 of source and
      binary in `runs/index.csv`.
- [ ] M2.2 Decompile every setting with Ghidra headless (batch of 18 workers,
      one project per binary, `-deleteProject`), log exit code and duration.
- [ ] M2.3 Pair subset: 500 functions with both Ghidra and RetDec outputs at
      O0 and O3. Stratify the 500 by feature-free criteria only (function
      length quartile, return type) so the subset is not selected by outcome.
- [ ] M2.4 Os ablation on 300 functions, Ghidra only, to test whether the
      predictor transfers across optimization levels.
- [ ] M2.5 Failure recovery: retry a decompiler crash once with a longer
      timeout, then mark `decompiler_error`; never drop silently.
- [ ] M2.6 Manifest. `runs/manifest.json` with tool versions, flags, date,
      host, and counts per cell.
      Done when: every row in `runs/index.csv` has a label or an explicit
      exclusion reason; the cell counts match the planned matrix.

## M3 — Label audit (do this before modelling)

- [ ] M3.1 Base rates per cell: decompiler x level x strip. Table plus a
      stacked bar figure.
      Done when: the positive rate is stated with a 95% Wilson interval.
- [ ] M3.2 Failure taxonomy: share of `compile_fail` vs `semantic_fail`
      (compiles but mismatches). This decides whether the headline AUC is
      meaningful or is just predicting compilation.
      Done when: both shares are reported per cell, and the compilable-subset
      AUC is computed in M5.
- [ ] M3.3 Label stability: recompute labels with 5 of the 10 pairs, compare
      with the 10-pair label (Cohen's kappa, disagreement examples).
- [ ] M3.4 Raw vs shimmed: agreement rate, and how many functions move from 0
      to 1 only because of the shim. Cap: if the shim flips more than 25% of
      otherwise-failing functions, the label is measuring repair, not
      decompilation — report both and use `raw` as primary.
- [ ] M3.5 Determinism: rerun 100 functions twice; drop functions whose output
      is not stable (time, randomness, UB) and report how many.
- [ ] M3.6 Decision gate: if the positive rate is > 90% or < 10% in every cell,
      add difficulty (O3 + stripped + RetDec) before M4 instead of scaling a
      degenerate label.

## M4 — Feature extraction

- [ ] M4.1 Asm features from `asm.func_asm` text (no objdump needed): counts
      and ratios of mov, arithmetic, logic, shift, cmp/test, conditional
      branch, unconditional jump, indirect jump, call, SIMD, float, divide,
      load, store.
- [ ] M4.2 CFG and size: instruction count, basic blocks, edges, cyclomatic
      complexity, backward jumps, call sites, indirect calls, stack frame
      bytes, text bytes, asm labels.
- [ ] M4.3 Decompiled-C features: lines, tokens, goto, labels, if/loop/switch,
      casts, dereferences, `undefined` and `unaff_` tokens, declarations, call
      sites, string literals, max brace depth, warnings, syntax-error flag,
      decompiler-failure flag.
- [ ] M4.4 Ratios and metadata: goto/line, branch/instruction,
      indirect/call, undefined/line, cyclomatic/instruction; one-hot level
      (O0/O3/Os), stripped, decompiler.
- [ ] M4.5 Freeze schema: `features.yaml` lists exactly 55 features, their
      extractor, dtype, and direction. No feature may use the label, the
      decompiled output's runtime behaviour, or the source body.
- [ ] M4.6 Leakage audit: correlate each feature with the label within a
      single cell; flag any |r| > 0.95 for manual review.
      Done when: 55 x 8,536 matrix materialised, missing < 1%, and the
      asm-only vs decompiler-only feature blocks are separable by name.

## M5 — Models and validation

- [ ] M5.1 Splits: `GroupKFold(5)` by function (all settings of one function in
      one fold); secondary repository-held-out evaluation on the 78 repos with
      >= 5 functions, reported micro and macro.
- [ ] M5.2 Preprocessing inside folds: median impute + standardise for LR/SVM;
      no scaling for trees. Class weights balanced.
- [ ] M5.3 Four estimators: L2 logistic regression, RBF SVM, random forest,
      histogram gradient boosting. Nested inner 3-fold grid over C, gamma,
      depth, trees, learning rate.
- [ ] M5.4 Metrics: ROC-AUC, PR-AUC (primary), F1 and balanced accuracy at an
      inner-fold threshold, Brier, ECE (10 bins).
- [ ] M5.5 Baselines: majority class; logistic regression on optimization
      level alone.
- [ ] M5.6 Headline table: model x split x metric with bootstrap CIs
      (1,000 resamples, clustered by repository) and McNemar against the
      level-only baseline.
- [ ] M5.7 Semantic-only evaluation: repeat M5.3-M5.6 on the compilable subset
      so `y = 0` means "compiles but wrong". Report both AUCs side by side.
- [ ] M5.8 Ablations: asm-only, decompiler-only, no-metadata; report ΔAUC.
      Done when: the table is reproducible from `make results` and each cell
      has n and positive count.

## M6 — Calibration and router

- [ ] M6.1 Calibrate inside folds (isotonic; Platt as fallback), report
      reliability diagrams before and after.
- [ ] M6.2 Risk-coverage: pass rate among accepted functions at 50/70/90%
      coverage, with CIs.
- [ ] M6.3 Router: route to RetDec when `p_fail(Ghidra) - p_fail(RetDec) >
      margin`, margin tuned on inner folds only.
- [ ] M6.4 Comparators: always-Ghidra, always-RetDec, best fixed tool, oracle.
      Report share of the oracle gap closed with CI.
- [ ] M6.5 Sanity: if the router does not beat the best fixed tool, report the
      negative result and diagnose (calibration vs signal), do not re-tune on
      the test folds.

## M7 — RQ2 explanation

- [ ] M7.1 Permutation importance (10 repeats) per family, on held-out folds.
- [ ] M7.2 Feature-group ablation: CFG, instruction mix, decompiler artifacts,
      ratios, metadata.
- [ ] M7.3 Cross-transfer: train O0, test O3; train Ghidra, test RetDec.
      These two cells are the strongest test of whether the signal is about
      the function or about the tool.
- [ ] M7.4 Ten case studies: five false positives, five false negatives, with
      the decompiled body and the failing case (short excerpts only).
      Done when: each claim about "what drives failure" is backed by an
      ablation number, not by intuition.

## M8 — RQ5 human study

- [ ] M8.1 Sampling: 120 functions in four predicted-probability bins (30
      each), drawn only from held-out folds; record the sampling frame.
- [ ] M8.2 Instrument: four 1-5 dimensions (control-flow clarity, naming, type
      clarity, trust) with written anchors; randomised order; no probability
      shown; annotation sheet with function id only.
- [ ] M8.3 Three annotators x 120 outputs = 360 ratings; one practice round of
      10 to align anchors.
- [ ] M8.4 Reliability: Krippendorff's alpha per dimension; if alpha < 0.6,
      adjudicate a 20-item subset and re-report.
- [ ] M8.5 Analysis: Spearman correlation between readability and predicted
      failure, plus a mixed-effects or cluster-robust check by function.
- [ ] M8.6 Bias note: annotators are the authors; state it, keep the
      probability hidden, and treat RQ5 as exploratory.

## M9 — Report, poster, release

- [ ] M9.1 Report (6-7 pages): introduction, related work, data and label
      protocol, methods, evaluation, results, discussion, limitations.
- [ ] M9.2 Figures (at least six): label base rates by cell, calibration
      curve, risk-coverage, permutation importance, router gain, RQ5 scatter.
- [ ] M9.3 Tables: dataset summary, model comparison with CIs, ablation,
      routing.
- [ ] M9.4 Poster 48 x 36 in, one-minute pitch rehearsed.
- [ ] M9.5 Reproducibility: `requirements.txt`, Dockerfile for Ghidra/RetDec,
      `make labels|features|models|figures`, fixed seeds, `runs/manifest.json`.
- [ ] M9.6 Repository hygiene: `README` updated, `feasibility/` kept as the
      pilot record, licence note for ExeBench and for redistributed
      decompiled code.
- [ ] M9.7 Tag `v1.0` and archive the exact PDF submitted to Canvas.

## 2. Risks and kill criteria

| Risk | Trigger | Response |
| --- | --- | --- |
| Harness coverage | supported < 80% of functions | extend the generator to one more type family, report coverage |
| Degenerate label | positive rate > 90% or < 10% in all cells | add O3 + stripped + RetDec before scaling |
| Shim dominance | shim flips > 25% of failures | raw label becomes primary; shim becomes a secondary analysis |
| Nondeterminism | < 95% label agreement on rerun | drop unstable functions, report count and share |
| Repo split weak | only 78 repos with >= 5 functions | report function-grouped as primary, repo-held-out as secondary |
| Uninformative features | best AUC < 0.65 | check label noise first, then feature coverage; do not add models |
| Annotation bias | alpha < 0.6 | adjudication round, narrower rubric, exploratory framing |

## 3. Definition of done (course)

- [ ] Three supervised families compared on the same splits, with a table.
- [ ] At least one visualization in the report.
- [ ] Report 6-7 pages, PDF, references for every claim.
- [ ] Poster printed and pitch under one minute.
- [ ] Code, labels, features, results and seeds in the repo; `make` reproduces
      the tables from cached artifacts.
- [ ] Proposal claims match what was actually run (update §7 if the matrix
      changes).

## 4. Ownership

| Area | Owner | Backup |
| --- | --- | --- |
| Compilation, decompilation, labels, harness | Yifei Xu | Chenxi Jiang |
| Features, models, cross-validation | Chenxi Jiang | Wentao He |
| Calibration, router, RQ5, figures | Wentao He | Yifei Xu |
| Report and poster | all three | — |

## 5. Ordered backlog (start here)

1. M1.1 interface support audit (one script, one table).
2. M1.2 + M1.4 harness and extraction on 200 cases.
3. M2.1 compile matrix on 200 functions, measure wall clock per stage.
4. M3.1 + M3.2 base rate and failure split on that pilot.
5. Only then scale M2 to 2,134 and start M4.

## 6. Pitfalls already paid for (do not rediscover)

- WSL paths: `/mnt/c/...`, lowercase drive letter; `C:` produces "No such file".
- Ghidra 12.2 rejects JDK 21; use JDK 25 (`$HOME/tools/jdk-25.0.5+8`).
- RetDec release archive must be extracted without stripping its top level,
  otherwise `share/retdec` is missing and the tool exits after initialisation.
- ExeBench archives are multi-frame zstd; use `stream_reader`, not `decompress`.
- `/tmp` inside WSL does not survive between `wsl` invocations; use `$HOME`.
- Ghidra's shipped native helpers lose their executable bit after unzip;
  `chmod +x` everything under `os/linux_x86_64` before the first headless run.
- RetDec emits one translation unit per binary with `int64_t` prototypes;
  Ghidra emits per-function bodies. Normalise both before running.
