# TODO — from proposal to final deliverable

Baseline: `SI670F26_project_proposal_MAN.pdf` (one page, Team MAN).
Everything below is sequenced so that each milestone produces an artifact the
next one consumes. Checkboxes are the unit of progress; "done when" is the
acceptance test, not a suggestion.

## Research questions

The proposal states these in prose; the IDs below are used throughout this
file and in the report.

| ID | Question | Answered in |
| --- | --- | --- |
| RQ1 | Do features available right after decompilation predict `y`? | M5 |
| RQ2 | Which feature groups carry the signal, and does it transfer across levels and tools? | M7 |
| RQ3 | Are the probabilities calibrated enough to accept the safest functions first? | M6.1-M6.2 |
| RQ4 | Does a probability-based router beat the best fixed decompiler? | M6.3-M6.5 |
| RQ5 | Does predicted failure track human-rated readability? (exploratory) | M8 |

Success targets (from the proposal): ROC-AUC >= 0.75 on function-grouped CV;
at 70% coverage, a pass rate at least 10 points above the base rate of that
cell; >= 40% of the oracle routing gap closed, reported next to the absolute
gap.

## 0. Ground truth already measured

Do not re-derive these; they come from `feasibility/*.json` and the scripts in
that folder.

| Fact | Value | Source |
| --- | --- | --- |
| test_real functions | 2,134 (valid_real: 2,133, not downloaded yet) | `results.json` |
| I/O pairs per function | exactly 10 (min = median = max) | measured |
| functions with trivial I/O | 0 | `results.json` |
| distinct repositories (owner/repo) | 1,146; 773 singletons | measured |
| repos with >= 5 functions | 78, covering 620 functions (29%) | measured |
| exact duplicate bodies | 6 groups, 12 functions; 5 groups span repos | `build_risks.json` |
| prebuilt x86 asm text O0/Os/O3 | present for all 2,134, but built by ExeBench, not by us — not used for features | measured |
| `real_exe_wrapper` | present for all, but C++ with `clib/synthesizer.h`, nlohmann/json and an absolute `/tmp/...c` include — not reusable as is | measured |
| target linkage | 1,525 extern; 314 `static`; 203 `static inline`; 92 `inline` (609 = 28.5% need rewriting, see M1.0) | `build_risks.json` |
| interface types | 33 records use struct/pointer-to-struct types; 29 use globals; 11 overlap; 51 excluded in the first pass. `bool` is supported (8 records need it) | `build_risks.json` |
| floating-point interfaces | 755 records (35%) — comparison needs a tolerance | `build_risks.json` |
| return types | void 1,376; int 436; char* 131; float 69; other 122 | measured |
| calls to functions defined in `real_deps` | 0 — a decompiled body needs no call renaming | measured |
| compile rate | 48 / 50 with gcc 11.4 | `results.json` |
| Ghidra 12.2 | 5 / 5 binaries that built (6th sample failed gcc on `ncurses.h`); 6 functions each; ~15 s per binary incl. JVM start | `ghidra.json` |
| RetDec 5.0 | 5 / 5 binaries that built; whole-file C compiles | `retdec.json` |
| label loop | original + Ghidra + RetDec all pass 3/3 cases for `num2str` (driver hand-written for this one function) | `label_loop.json` |
| `static` at `-O3 -shared` | function removed from the binary | `build_risks.json` |
| non-static `inline` at `-O0` | no definition emitted at all | `build_risks.json` |
| `-s` on a shared object | exported names stay in `.dynsym` — not a stripped binary | `build_risks.json` |
| `-fvisibility=hidden` + `strip --strip-all` on a copy | function kept at O0 and O3, no name in `.symtab` or `.dynsym`, `.text` byte-identical to the unstripped twin | `build_risks.json` |
| WSL host | 18 cores, 7 GB RAM | `build_risks.json` |

Compute arithmetic: (2,134 + 2,133) functions x {O0, O3} x {unstripped,
stripped} = 17,068 Ghidra runs. At the measured ~15 s per binary with one JVM
per binary and 4 workers (the host has 7 GB RAM; memory per headless JVM is
not measured yet), that is ~18 h worst case. Importing a batch of binaries per JVM (`-import dir/*`)
removes most of the start-up cost; measure it in backlog step 3 before
scaling. RetDec on a 500-function paired subset x 2 levels x 2 strip states
= 2,000 runs, under an hour serial. Storage is dominated by decompiled C and
logs, roughly 0.6-0.8 GB.

## 1. Milestones

| ID | Milestone | Output | Blocks |
| --- | --- | --- | --- |
| M1 | Harness and label engine | `label/` package, `labels.parquet` | M2, M3 |
| M2 | Full experiment matrix | binaries, decompiled C, run logs | M3, M4.3 |
| M3 | Label audit | base rates, failure taxonomy, stability | M5-M8 |
| M4 | Feature table | `features.parquet`, `features.yaml` | M5-M7 |
| M5 | Models and validation | results tables, calibration curves | M6-M7 |
| M6 | Calibration and router | coverage curve, gap-closed estimate with CI | M9 |
| M7 | Explanation (RQ2) | importance and ablation tables | M9 |
| M8 | Human study (RQ5) | 360 ratings, alpha, correlation | M9 |
| M9 | Report, poster, release | PDF, poster, tagged repo | — |

M4.1-M4.2 (assembly features) need only the binaries from M2.1, and the model
code in M5 can be written against pilot labels, so features and models can
start while M1 is in progress.

## Label protocol (applies to M1-M3)

- **Build.** `gcc -O{0,3} -shared -fPIC -fvisibility=hidden
  -fno-stack-protector`. Before compiling, remove `static` and `inline` from
  the target function's header (only the target; `real_deps` is untouched).
  Without this, 609 functions vanish at O3 or never get a definition.
- **Stripped twin.** Copy the built `.so` and run `strip --strip-all` on the
  copy. Do not rebuild with `-s`: that keeps exported names in `.dynsym`. The
  twin has the same `.text` bytes and addresses as the unstripped binary.
- **Recompile for the label.** Decompiled body + harness, always
  `gcc -O0 -fno-stack-protector`, regardless of the level the binary was
  built at.
- **Reference check.** For each (function, level), the original source built
  with that level's flags and run through the same harness must reproduce the
  ExeBench outputs. If it does not (undefined behaviour, harness limits), the
  pair is excluded as `reference_mismatch` and never labeled.
- **Comparison.** One comparator, `label/compare.py`, used by M1.2 and by
  every label: exact for integers, strings and bools;
  `isclose(rel_tol=1e-5)` for `float32`, `isclose(rel_tol=1e-9,
  abs_tol=1e-12)` for `float64`, element-wise for arrays.
- **Raw vs shimmed.** `raw` = decompiled body, unedited, plus the
  decompiler's own type definitions (a fixed `ghidra_types.h` for
  `undefinedN`, `CONCATxy`, `SUBxy`, `code`, ...; `<stdint.h>` for RetDec)
  plus the signature adapter of M1.3. `shimmed` = `raw` plus the typemap-driven
  edits of M1.5. Both are computed for every row.
- **Outcome categories.** Labeled: `pass` (y = 1); `compile_fail`,
  `timeout`, `crash`, `output_mismatch` (y = 0). Excluded and counted, never
  y = 0: `unsupported_interface`, `reference_mismatch`, `decompiler_error`,
  `not_found`, `nondeterministic`, `harness_error`.

## M1 — Harness and label engine

- [ ] M1.0 Build script implementing the label protocol's Build and Stripped
      twin rules; one entry per (function, level) in `runs/index.csv`.
      Done when: for 50 functions including static and inline ones, the
      target appears in `nm` of the unstripped twin at both levels and in
      neither symbol table of the stripped twin.
- [ ] M1.1 Freeze the interface subset. Parse `signature`, `real_iospec.typemap`,
      `real_iospec.globals` and `real_io_pairs` for all records; emit
      `label/interface.json` with a support flag and reason per record.
      Support: `bool`, `int8/16/32/64`, `uint8/16/32/64`, `float32/64`,
      `string`, `array(T#N)` of those. First pass excludes struct and
      pointer-to-struct types (33 in test_real) and records with globals (29;
      11 overlap) — 51 in total. Supporting globals is an optional extension.
      Done when: supported + excluded = 2,134 (and 2,133 for valid_real), and
      the exclusion reasons are counted by type.
- [ ] M1.2 Parameter marshalling. Build one C `main` per (function, case):
      read a JSON case, declare variables exactly as the typemap says, call the
      function, print liveouts as JSON. Fixed-size arrays are declared on the
      stack; strings are `strdup`-ed into a buffer of the original length.
      Done when: 200 random cases round-trip through the harness with the
      original function and match `real_io_pairs` under `label/compare.py`.
- [ ] M1.3 Signature adapter. Ghidra infers `(long, long)`; RetDec emits
      `int64_t`. Rename the decompiled definition and add a wrapper with the
      ExeBench signature that calls it, converting each argument by C value
      conversion (pointers to `long` by cast). A missing or extra return value
      is the decompiler's error and yields y = 0, not `harness_error`.
      Done when: for 20 functions, both decompilers' bodies compile against the
      original signature with no manual edit.
- [ ] M1.4 Function extraction. Ghidra: split on `/*FUNC name */`; RetDec: take
      the block whose header contains the name. For stripped binaries, read
      the target's address from `nm` of the unstripped twin (same addresses)
      and select the function at that address (`FUN_<addr>` in Ghidra,
      `// Address range:` in RetDec).
      Done when: extraction finds the target in 100/100 sampled outputs, and
      reports `not_found` instead of silently taking the wrong body.
- [ ] M1.5 Type shim. `shimmed` adds: declared prototype, `undefined*` and
      `unaff_*` replaced by the typemap type, explicit casts. Data-driven from
      `typemap`, not hand-coded per function.
      Done when: the raw-vs-shimmed disagreement rate is reported.
- [ ] M1.6 Runner. One process per case, 5 s timeout, capture exit code,
      stdout, stderr, signal; classify into the protocol's categories.
      Done when: rerunning 100 functions gives identical labels for all of
      them (any disagreement is investigated and the function marked
      `nondeterministic`); `harness_error` is < 2%.

## M2 — Experiment matrix

- [ ] M2.1 Build all supported functions of test_real and valid_real at O0 and
      O3 with M1.0, plus the stripped twins. Store SHA-256 of source and
      binary, and a body hash of the normalised `func_def`, in
      `runs/index.csv`.
- [ ] M2.2 Decompile every binary with Ghidra headless: 4 workers (raise
      `memory=` in `%UserProfile%\.wslconfig` before going higher), each
      importing a batch of binaries into its own project, `-deleteProject`.
      Log exit code and duration per binary.
- [ ] M2.3 Pair subset: 500 test_real functions with both Ghidra and RetDec
      outputs at O0 and O3, unstripped and stripped (2,000 RetDec runs).
      Stratify by feature-free criteria only (function length quartile,
      return type) so the subset is not selected by outcome.
- [ ] M2.4 Optional, not in the proposal: Os on 300 functions, Ghidra only,
      as an extra transfer check. Report it as an extension if it is run.
- [ ] M2.5 Failure recovery: retry a decompiler crash once with a longer
      timeout, then mark `decompiler_error`; never drop silently.
- [ ] M2.6 Manifest. `runs/manifest.json` with tool versions, flags, date,
      host, and counts per cell.
      Done when: every row in `runs/index.csv` has a label or an explicit
      exclusion reason; the cell counts match the planned matrix.
- [ ] M2.7 Split hygiene: list valid_real functions whose repository or body
      hash also occurs in test_real; report them and exclude them from the
      final valid_real evaluation.

## M3 — Label audit (do this before modelling)

- [ ] M3.1 Base rates per cell: decompiler x level x strip. Table plus a
      stacked bar figure.
      Done when: the positive rate is stated with a 95% Wilson interval.
- [ ] M3.2 Failure taxonomy: share of `compile_fail` vs `semantic_fail`
      (`timeout`, `crash` or `output_mismatch` after compiling). This decides
      whether the headline AUC is meaningful or is just predicting compilation.
      Done when: both shares are reported per cell, and the compilable-subset
      AUC is computed in M5.
- [ ] M3.3 Label stability: recompute labels with 5 of the 10 pairs, compare
      with the 10-pair label (Cohen's kappa, disagreement examples).
- [ ] M3.4 Raw vs shimmed: agreement rate, and how many functions move from 0
      to 1 only because of the shim. `raw` is the primary label. If the shim
      flips more than 25% of raw failures, the shimmed label is measuring
      repair; report it only as a secondary analysis.
- [ ] M3.5 Exclusion report: counts per exclusion category per cell, and
      determinism on a 5% rerun sample of the full matrix.
- [ ] M3.6 Decision gate: if the positive rate is > 90% or < 10% in a cell,
      that cell is not used for the headline model. If that leaves fewer than
      two usable cells, change the target before M5 instead of scaling a
      degenerate label: either the fraction of the 10 pairs passed
      (regression / ordinal) or the outcome category (pass / compile_fail /
      semantic_fail). Record which target was used in the report.

## M4 — Feature extraction

- [ ] M4.1 Assembly features from `objdump -d` of our own unstripped twin,
      limited to the target's address range (the stripped twin has the same
      bytes): counts and ratios of mov, arithmetic, logic, shift, cmp/test,
      conditional branch, unconditional jump, indirect jump, call, SIMD,
      float, divide, load, store.
- [ ] M4.2 CFG and size from the same disassembly: instruction count, basic
      blocks, edges, cyclomatic complexity, backward jumps, call sites,
      indirect calls, stack frame bytes (prologue `sub rsp, imm`), function
      bytes (symbol size), local labels.
- [ ] M4.3 Decompiled-C features from a tree-sitter-c parse (no compiler, no
      execution): lines, tokens, goto, labels, if/loop/switch, casts,
      dereferences, `undefined` and `unaff_` tokens, declarations, call sites,
      string literals, max brace depth, warning comments, parse-error nodes,
      and Halstead measures (distinct/total operators and operands, volume,
      difficulty).
- [ ] M4.4 Ratios and metadata: goto/line, branch/instruction,
      indirect/call, undefined/line, cyclomatic/instruction; level (O0/O3,
      plus Os if M2.4 runs), stripped, decompiler.
- [ ] M4.5 Freeze schema: `features.yaml` lists every feature (about 55-70;
      the proposal's "roughly 55"), its block (asm / cfg / c / ratio / meta),
      extractor, dtype, direction, and scope (`agnostic`, `ghidra_only`,
      `retdec_only`). No feature may invoke the compiler, run code, or read
      the source body. Rows excluded in the label protocol have no features.
- [ ] M4.6 Leakage audit: correlate each feature with the label within a
      single cell; flag any |r| > 0.95 for manual review.
      Done when: the full matrix is materialised, missing < 1%, and the
      blocks and scopes are selectable by name.

## M5 — Models and validation

- [ ] M5.1 Splits, computed once and saved in `folds.csv`, reused by every
      model and by both decompilers:
      (a) primary: `GroupKFold(5)` on test_real by body hash, so all
      settings of a function and its exact duplicates share a fold;
      (b) repository-held-out: the 620 functions from the 78 repos with >= 5
      functions are split by repo into 5 folds; each model trains on all
      other test_real functions (singletons included) plus the remaining
      repo folds; report micro and macro;
      (c) final: train on all of test_real, evaluate once on valid_real after
      M2.7. No tuning on valid_real.
- [ ] M5.2 Preprocessing inside folds: median impute + standardise for LR/SVM;
      no scaling for trees. No class weights by default; the threshold for F1
      and balanced accuracy is chosen in inner folds. If class weights are
      tried, Brier and ECE are reported only after M6.1 calibration.
- [ ] M5.3 Four estimators: L2 logistic regression, RBF SVM, random forest,
      histogram gradient boosting. Nested inner 3-fold grid over C, gamma,
      depth, trees, learning rate.
- [ ] M5.4 Metrics: ROC-AUC, PR-AUC (primary), F1 and balanced accuracy at the
      inner-fold threshold, Brier, ECE (10 bins).
- [ ] M5.5 Baselines: majority class; logistic regression on optimization
      level alone.
- [ ] M5.6 Headline table: model x split x metric with bootstrap CIs
      (1,000 resamples, clustered by repository). Model-vs-baseline
      differences use the same clustered bootstrap on the paired difference
      (no McNemar: rows of one function are not independent).
- [ ] M5.7 Semantic-only evaluation: repeat M5.3-M5.6 on the compilable subset
      so `y = 0` means "compiles but wrong". Report both AUCs side by side.
- [ ] M5.8 Ablations: asm-only, decompiler-only, no-metadata; report ΔAUC.
      Done when: the table is reproducible from `make results` and each cell
      has n and positive count.

## M6 — Calibration and router (RQ3, RQ4)

- [ ] M6.1 Calibrate inside folds (isotonic; Platt as fallback), report
      reliability diagrams before and after.
- [ ] M6.2 Risk-coverage: pass rate among accepted functions at 50/70/90%
      coverage, with CIs, against the cell's base rate.
- [ ] M6.3 Router on the paired subset: route to RetDec when
      `p_fail(Ghidra) - p_fail(RetDec) > margin`. Both probabilities come from
      models whose training folds exclude the function (shared `folds.csv`);
      the margin is tuned on inner folds only.
- [ ] M6.4 Comparators: always-Ghidra, always-RetDec, best fixed tool (chosen
      on training folds), oracle. Report the absolute oracle gap and the share
      closed, with CIs.
- [ ] M6.5 Sanity: if the router does not beat the best fixed tool, report the
      negative result and diagnose (calibration vs signal), do not re-tune on
      the test folds.

## M7 — RQ2 explanation

- [ ] M7.1 Permutation importance (10 repeats) per feature block, on held-out
      folds (block-level permutation, since counts and ratios are
      correlated).
- [ ] M7.2 Feature-group ablation: CFG, instruction mix, decompiler artifacts,
      Halstead, ratios, metadata.
- [ ] M7.3 Cross-transfer: train O0, test O3 (level feature removed); train
      Ghidra, test RetDec using only `agnostic` features, because
      Ghidra-only artifact tokens are always zero in RetDec output.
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
      failure, plus a cluster-robust check by function.
- [ ] M8.6 Bias note: annotators are the authors; state it, keep the
      probability hidden, and treat RQ5 as exploratory.

## M9 — Report, poster, release

- [ ] M9.1 Report (6-7 pages): introduction, related work, data and label
      protocol, methods, evaluation, results, discussion, reflection,
      references. Related-work candidates to read and verify before citing:
      Liu & Wang, "How far we have come: testing decompilation correctness of
      C decompilers" (ISSTA 2020); Dramko et al., "A taxonomy of C decompiler
      fidelity issues" (USENIX Security 2024). Also complete the full
      reference for Pelayo-Benedet et al. (2026).
- [ ] M9.2 Figures (at least six): label base rates by cell, calibration
      curve, risk-coverage, permutation importance, router gain, RQ5 scatter.
- [ ] M9.3 Tables: dataset summary, model comparison with CIs, ablation,
      routing.
- [ ] M9.4 Poster 48 x 36 in, one-minute pitch rehearsed.
- [ ] M9.5 Reproducibility: `requirements.txt`, Dockerfile for Ghidra/RetDec,
      `make labels|features|models|figures`, fixed seeds, `runs/manifest.json`.
- [ ] M9.6 Repository hygiene: `README` updated, `feasibility/` kept as the
      pilot record, licence note for ExeBench and for redistributed
      decompiled code; remove the course handout before making the repo
      public.
- [ ] M9.7 Tag `v1.0` and archive the exact PDF submitted to Canvas.

## 2. Risks and kill criteria

| Risk | Trigger | Response |
| --- | --- | --- |
| Harness coverage | supported < 80% of functions (expected ~97.6%) | extend the generator to one more type family (globals first), report coverage |
| Reference mismatch | > 5% of (function, level) pairs fail the reference check | inspect for UB and harness bugs before labeling anything |
| Degenerate label | positive rate > 90% or < 10% in a cell | M3.6: drop the cell from the headline, or change the target |
| Shim dominance | shim flips > 25% of raw failures | shimmed label reported as secondary only |
| Nondeterminism | any label disagreement on rerun | mark `nondeterministic`, report count and share |
| Repo split weak | only 78 repos with >= 5 functions | report function-grouped as primary, repo-held-out as secondary |
| Uninformative features | best AUC < 0.65 | check label noise first, then feature coverage; do not add models |
| Memory | Ghidra workers killed (OOM) on 7 GB | fewer workers, batch imports, or raise WSL memory |
| Annotation bias | alpha < 0.6 | adjudication round, narrower rubric, exploratory framing |

## 3. Definition of done (course)

- [ ] Three supervised families compared on the same splits, with a table.
- [ ] At least one visualization in the report.
- [ ] Report 6-7 pages, PDF, references for every claim.
- [ ] Poster printed and pitch under one minute.
- [ ] Code, labels, features, results and seeds in the repo; `make` reproduces
      the tables from cached artifacts.
- [ ] Proposal claims match what was actually run (if the matrix or target
      changes, say so in the report's methods section).

## 4. Ownership

| Area | Owner | Backup |
| --- | --- | --- |
| Compilation, decompilation, labels, harness | Yifei Xu | Chenxi Jiang |
| Features, models, cross-validation | Chenxi Jiang | Wentao He |
| Calibration, router, RQ5, figures | Wentao He | Yifei Xu |
| Report and poster | all three | — |

## 5. Ordered backlog (start here)

1. M1.0 build script and M1.1 interface audit (one script, one table each).
2. M1.2 + M1.4 harness and extraction on 200 cases, with the reference check.
3. M2.1 + M2.2 on 200 functions: measure wall clock and memory per stage,
   including batched Ghidra imports.
4. M3.1 + M3.2 base rate and failure split on that pilot.
5. Only then download valid_real, scale M2, and run M4 on the full matrix.

In parallel with 1-4: M4.1/M4.2 extractors on the pilot binaries, and the M5
training code against pilot labels.

## 6. Pitfalls already paid for (do not rediscover)

- WSL paths: `/mnt/c/...`, lowercase drive letter; `C:` produces "No such file".
- Passing a multi-line bash script from Windows Python to `wsl ... bash -c`
  mangles quotes; send it on stdin as bytes (`bash -s`, `input=script.encode()`)
  — text mode turns `\n` into `\r\n`.
- Ghidra 12.2 rejects JDK 21; use JDK 25 (`$HOME/tools/jdk-25.0.5+8`).
- RetDec release archive must be extracted without stripping its top level,
  otherwise `share/retdec` is missing and the tool exits after initialisation.
- ExeBench archives are multi-frame zstd; use `stream_reader`, not `decompress`.
- `/tmp` inside WSL does not survive between `wsl` invocations; use `$HOME`.
- Ghidra's shipped native helpers lose their executable bit after unzip;
  `chmod +x` everything under `os/linux_x86_64` before the first headless run.
- RetDec emits one translation unit per binary with `int64_t` prototypes;
  Ghidra emits per-function bodies. Normalise both before running.
- `static` targets disappear at `-O3`; non-static `inline` targets are never
  emitted. Strip both keywords from the target header before building.
- `gcc -s` on a shared object keeps exported names in `.dynsym`. Use
  `-fvisibility=hidden` and `strip --strip-all` on a copy.
- Precaution, not yet observed in the pilot: Ubuntu's gcc enables the stack
  protector by default, and for functions with local arrays Ghidra then emits
  `in_FS_OFFSET` / `__stack_chk_fail` code that fails to recompile for
  harness reasons. Build with `-fno-stack-protector`.
