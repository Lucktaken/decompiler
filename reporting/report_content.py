"""Report prose and references. Numerical findings are loaded from the run."""

from .figures import cell_label

NAMES = {"hist": "Histogram gradient boosting", "forest": "Random forest", "svm": "RBF SVM",
         "logistic": "L2 logistic regression", "level": "Level-only logistic regression", "prior": "Majority baseline",
         "size": "Size-only logistic regression", "tool": "Tool-only logistic regression"}

REFERENCES = [
    ("Jordi Armengol-Estapé, Jackson Woodruff, Alexander Brauckmann, José Wesley de Souza Magalhães, and Michael F. P. O'Boyle. 2022. ExeBench: An ML-Scale Dataset of Executable C Functions. Proceedings of MAPS 2022.", "https://doi.org/10.1145/3520312.3534867"),
    ("Zhibo Liu and Shuai Wang. 2020. How Far We Have Come: Testing Decompilation Correctness of C Decompilers. Proceedings of ISSTA 2020, 475-487.", "https://doi.org/10.1145/3395363.3397370"),
    ("Luke Dramko, Jeremy Lacomis, Edward J. Schwartz, Bogdan Vasilescu, and Claire Le Goues. 2024. A Taxonomy of C Decompiler Fidelity Issues. 33rd USENIX Security Symposium, 379-396.", "https://www.usenix.org/conference/usenixsecurity24/presentation/dramko"),
    ("Hanzhuo Tan, Qi Luo, Jing Li, and Yuqun Zhang. 2024. LLM4Decompile: Decompiling Binary Code with Large Language Models. Proceedings of EMNLP 2024, 3473-3487.", "https://doi.org/10.18653/v1/2024.emnlp-main.203"),
    ("Zeyu Gao, Yuxin Cui, Hao Wang, Siliang Qin, Yuanda Wang, Zhang Bolun, and Chao Zhang. 2025. DecompileBench: A Comprehensive Benchmark for Evaluating Decompilers in Real-World Scenarios. Findings of ACL 2025, 23250-23267.", "https://doi.org/10.18653/v1/2025.findings-acl.1194"),
    ("Tomás Pelayo-Benedet, Kevin Borgolte, and Ricardo J. Rodríguez. 2026. Does Representation Matter? Evaluating IRs for LLM-based Binary Decompilation. 9th Workshop on Binary Analysis Research.", "https://doi.org/10.14722/bar.2026.23077"),
    ("Fabian Pedregosa et al. 2011. Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research 12, 2825-2830.", "https://jmlr.org/papers/v12/pedregosa11a.html"),
    ("Alexandru Niculescu-Mizil and Rich Caruana. 2005. Predicting Good Probabilities with Supervised Learning. Proceedings of ICML 2005, 625-632.", "https://doi.org/10.1145/1102351.1102430"),
    ("ExeBench project. Version 1.01 data and original-source license notice. ExeBench-created inputs and wrappers are under MIT. Upstream repositories retain the licenses on their C functions.", "https://github.com/jordiae/exebench#license"),
    ("National Security Agency. Ghidra 12.2. The RetDec contributors. RetDec 5.0. Official release archives are pinned by SHA-256 in the replication Dockerfile.", "https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.2_build"),
    ("RetDec project. RetDec 5.0 release. The published binary distribution is used without modifying RetDec itself.", "https://github.com/avast/retdec/releases/tag/v5.0"),
    ("Tree-sitter contributors. Tree-sitter C grammar, version 0.24.1. GNU Project. GCC 13 and GNU Binutils 2.42.", "https://github.com/tree-sitter/tree-sitter-c"),
]


def pages(s):
    return [
        ("Introduction", [
            "Decompilers reconstruct C-like source from machine code. Their output can preserve enough structure to guide program comprehension while losing a declaration, changing signedness, or misrepresenting a return value. For tasks such as revisiting legacy software, a long list of plausible-looking functions leaves a reviewer with little basis for deciding which ones warrant a second tool or an execution check. A useful estimate of reliability would direct limited validation effort toward the places where the evidence is weakest.",
            "We predict whether recovered C works as a drop-in replacement under ExeBench's known original interface. A positive candidate must compile through the fixed adapter and pass all ten input/output examples. Each observation combines one target function, one optimization and symbol setting, and one decompiler. The same original function can contribute several observations. We use the tests to construct and evaluate labels. At prediction time the model sees the binary's target range, the recovered C, and the known build setting.",
            f"The study covers {s['dev_records']:,} development and {s['valid_records']:,} final-source records before exclusions. We build both -O0 and -O3 variants and make a symbol-stripped twin of each usable binary. Ghidra covers the main matrix. RetDec covers a stratified development subset of {s['paired_requested']:,} original functions so routing can be evaluated on outcomes from both tools for the same function and setting. The fixed build inputs and shared reference checks let us compare probabilities against a defined test protocol.",
            "The first question is whether features available before validation rank passing outputs ahead of failing ones on unseen functions. The second asks which feature families carry that signal and how it changes under a new optimization level or decompiler. The third asks whether a calibrated score supports selecting the safest fraction of outputs. The fourth asks whether choosing a decompiler by its predicted success beats choosing a fixed tool.",
            f"We compare a linear model, a kernel method, and two tree ensembles on identical function groups. For Ghidra, the selected {s['model_lower']} reached ROC-AUC {s['ghidra_dev_auc']} on held-out development functions, {s['ghidra_sem_auc']} among compilable development outputs, and {s['ghidra_final_auc']} on the clean final split. The pooled development ROC-AUC was {s['dev_auc']}. The paired experiment tests whether the score improves tool choice for the same function and build setting.",
            "The prediction target matters as much as the ranking. A program may pass all supplied examples while behaving differently on an untested input. A recovered implementation can also fail the C harness because its inferred interface does not represent the function in the form the harness expects. We track original reference failures, inability to find a target, compilation failures, and execution failures separately. The analysis asks how much of the measured discrimination survives after conditioning on successful recompilation.",
        ]),
        ("Related work", [
            "ExeBench supplies executable C functions, dependency context, and observed input/output behavior at a scale useful for machine learning [1]. Its task of making individual functions executable is especially relevant here. A bare function from a repository rarely carries all of the build context needed to measure its behavior in isolation. The benchmark gives us a uniform interface and a starting set of tests. We verify the original function under our own compiler and harness because that surrounding context can still alter a reference result.",
            "Liu and Wang evaluated the correctness of C decompilers through compilation, decompilation, recompilation, and differential execution [2]. Their work motivates testing beyond whether a C compiler accepts the output. Dramko et al. used qualitative coding to study a wider range of fidelity defects in four decompilers [3]. Their taxonomy separates issues in recovered structure and representation from the names and types that analysts also need. An output can contain a conspicuous stylistic artifact and still execute correctly. A plausible-looking output can omit a meaningful operation. These observations motivate reporting both compilability and execution behavior, with readability treated as its own target.",
            "Neural decompilation research has used re-executability as a comparison criterion. Tan et al. trained LLM4Decompile to generate C-like code from disassembly and to refine output from an existing decompiler [4]. DecompileBench uses function extraction, runtime-aware validation, and human-centric assessment to compare industrial and LLM-based tools [5]. Its results reinforce the distinction between an output someone can understand and one that preserves tested behavior. Both projects sharpen the question for our setting: after a conventional decompiler has already produced one output, can an inexpensive score tell a reviewer how much confidence to place in that particular output?",
            "Pelayo-Benedet, Borgolte, and Rodríguez evaluated representation levels for five commercial language models [6]. They reported that Halstead-style complexity measures helped explain difficulty and that improved compilability did not always accompany improved execution correctness. Their evidence motivates our Halstead and control-flow blocks. Their study concerned how models respond to representations of machine code. Our comparison asks how much complexity measures add to prediction on outputs from two fixed conventional decompilers, using groups that control for repeated functions.",
            "Our contribution is a conditional, per-output estimate and a decision evaluation around it. The study trains classifiers on features of the recovered artifact, tests on functions or repositories outside the training fold, and measures the practical value of the resulting probabilities at a fixed coverage or against a tool-selection baseline. It also measures the available improvement before interpreting the router. A benchmark-wide mean can tell us which tool more often succeeds. The paired oracle estimates how much a function-specific decision could improve on that mean within this sample.",
            "This framing connects model evaluation to calibration. Niculescu-Mizil and Caruana show that supervised learners with similar discrimination can yield differently scaled probabilities and discuss fitting a calibration map on held-out scores [8]. Calibration matters when a cutoff or a difference between two estimates triggers an action. Our calibration uses inner-fold predictions so that a reported outer-fold probability does not depend on that example's outcome. We report ranking, probability error, and decision utility as different measurements.",
        ]),
        ("Data and label construction", [
            f"We used the ExeBench v1.01 real-function splits. The archive named test_real was fixed as development and valid_real was reserved for the final comparison. File paths supply repository groups. We normalize whitespace in each function definition and hash it to group exact duplicate records. We removed {s['overlap']:,} final records with a repository or body hash also found in development. The final metrics apply to the remaining compatible and labeled settings. Table A1 gives the record counts, the interface counts, and the sizes that enter each stage.",
            "The interface audit reads the declared signature, typed input/output fields, and all ten case shapes. The harness supports fixed-width signed and unsigned integers, booleans, 32-bit and 64-bit floats, strings, and fixed-size arrays. Pointer parameters that represent a scalar receive the address of a typed value. Arrays use the declared length. Each string is duplicated in writable storage at its original length, as specified by the plan. We exclude globals and unsupported types, including struct and pointer-to-struct interfaces. Generated case values come from JSON, are embedded as typed C literals, and are selected by case number at runtime. This compiles the harness once per variant and still executes each case in its own process.",
            "The build code removes static and inline specifiers from the target definition, keeps the dependency block, and uses GCC on x86-64 Linux. It builds a hidden-symbol shared object with position-independent code and disables the stack protector for the experiment. We read the target's address and size from the unstripped binary, copy the binary, and strip the copy. We verify identical .text bytes and verify that neither symbol table names the target in the stripped twin. Ghidra and RetDec use the same target entry address. The stripped condition therefore measures decompilation at a supplied function boundary.",
            "The target is drop-in replacement under the original ExeBench interface, with agreement on all ten tests. The reference uses the original source at its matrix optimization level. The recovered validation executable always compiles at -O0. The adapter converts argument values to the recovered signature and rejects a mismatch in arity or return presence before GCC runs. The strict raw variant includes the adapter and fixed tool type definitions. A secondary shim substitutes known types for some Ghidra unknown-width parameters. Both variants adapt the signature without consulting expected outputs.",
            "A runner imposes a five-second wall-clock limit per case, gives each case a new process, and records exit and output status. The comparator checks integers, strings, and booleans exactly, and compares arrays element by element. It uses relative tolerances of 1e-5 for float32 and 1e-9 for float64, with an absolute tolerance of 1e-12 for float64. A successful original reference on all ten cases is a condition of labeling. Missing decompiler output and failed references stay outside the target. After this gate, an unsuccessful compilation or one unsuccessful execution makes the raw target zero.",
            f"The experiment planned {s['matrix']:,} tool and build rows including exclusions, and verified {s['twins']:,} compiled twin pairs. The label audit records {s['reference_bad']:,} reference exclusions across both source splits. Section 5 compares those attempts with the passing population. The repository implements this pipeline in four stages. The label/ module builds binaries, invokes both decompilers, and runs the validation harness. The features/ module extracts predictors. The models/ module handles fitting, evaluation, calibration, and routing. The reporting/ module turns the saved results into the figures, report, and poster.",
        ]),
        ("Models and evaluation", [
            f"The {s['feature_count']} input variables come from GNU objdump, the recovered C parse, and the build settings. Instruction features include counts and fractions for branches, calls, arithmetic, loads and stores, SIMD instructions, and other categories. Size and control-flow variables include basic blocks, edges, function bytes, backward jumps, and estimated stack size. The C parser measures structural tokens, casts, dereferences, warnings, parser errors, and Ghidra placeholders. Halstead quantities summarize operator and operand vocabulary and frequency. We combine some counts into ratios so that a long artifact and an artifact dense with unusual constructs can receive different scores. None of these inputs uses a compiler or an execution result at inference time.",
            "We compared L2 logistic regression, an RBF support vector classifier, a random forest, and histogram gradient boosting in scikit-learn [7]. The linear model offers a regularized additive reference. The kernel model can capture nonlinear boundaries among feature families. A random forest averages many independently varied trees. Histogram boosting fits a sequence of shallow trees to reduce remaining prediction error. Within each training fold we median-impute the features. We standardize for logistic regression and the SVM, and use the original scales for trees. Inner three-fold selection compares regularization, kernel width, tree depth, number of trees, and learning rate for their respective models. We use no class weights.",
            "Development uses one shared five-fold assignment by normalized body hash. Every optimization, symbol, and tool variant of a function travels with it. A secondary evaluation holds out whole repositories with at least five records, training on the remaining development repositories and removing any overlapping body hashes. We report a pooled score and the mean of within-repository scores for repositories with both labels. After selecting the model by grouped development average precision, we fit on development and evaluate the clean final split with frozen feature and split rules. The strongest final-test score plays no role in model choice.",
            "The majority baseline uses training prevalence for probabilities and a tied rank. One-feature logistic baselines use optimization level, instruction count, or tool identity. ROC-AUC and average precision use each estimator's pre-calibration scores. Development average precision selects the winner. Calibrated probabilities drive the classification cutoff, Brier score, and expected calibration error with ten equal-width bins. Intervals use 1,000 repository bootstrap resamples held in common for paired comparisons. We repeat training on compilable outputs to measure discrimination among outputs that reach execution.",
            "Isotonic maps use inner held-out scores. We use a sigmoid calibration when the score or class support is too small for a stable isotonic map. The acceptance policy orders outputs by calibrated pass probability within each decompiler and build setting. It measures the observed pass rate after selecting 50%, 70%, and 90% of those outputs. The routing policy fits separate models for Ghidra and RetDec with aligned function folds. It chooses RetDec when its predicted advantage clears a margin selected on inner pairs. We compare always using either tool, a fixed tool chosen from the training pairs, and an oracle that succeeds when at least one tool passes.",
        ]),
        ("Discussion and conclusion", [
            "The comparisons support prioritizing validation where the original calling interface is known. Ghidra shows discrimination on held-out functions and in the clean final set, including after conditioning on successful compilation. RetDec's low strict pass rate largely reflects the interface rules, especially inferred returns for void targets. Relaxing that check recovered some outputs, and the ranking experiment tested robustness to excluding interface rejections altogether. The study uses GCC-built x86-64 shared objects at supplied entry addresses. When the interface must itself be recovered, the validity of these estimates remains open.",
            "Selecting outputs by their scores can increase pass rate at a fixed review capacity. Routing needs output from both tools before making a choice. The paired sensitivity experiment shows how a change in the evaluation interface can alter that choice's available upside. Execution on ten examples gives finite evidence. Additional tests, independent source-project holdouts, and new tool versions would show how the policy behaves under different conditions.",
            "A future human study could test whether readers' judgments of naming, type clarity, control flow, and trust are associated with predicted failure and with observed test failure. Readers could be blinded to both, and time to complete a comprehension task could supplement their ratings. A separate panel would reduce the influence of familiarity with the project.",
        ]),
        ("Reflection", [
            "The biggest difficulty was establishing which tests the original could reproduce. The original-first gate let us trace failures before attributing an outcome to a decompiler. The unfiltered round trip showed that our wrapper and the supplied cases were an imperfect match. The hand audit found examples involving array extents, short string buffers, and pointer relationships the wrapper could not represent. It also left several causes unresolved. We would start with small, independently reviewed fixtures for buffer capacities and pointer aliasing, then sample originals across return types before scaling up. That would expose problems in the case representation as well as build dependencies.",
            "The inferred-return rule was a second challenge. The strict protocol made signature fidelity visible, but a caller can ignore an inferred value for a void interface. Relaxing just that check recovered many RetDec outputs and increased the oracle's advantage over a fixed tool. We would specify both endpoints before the full run and preserve the same evaluation pairs for both. The shared function folds worked well because we reused them even when the validation rule changed.",
            "Scaling Ghidra required batching binaries and limiting JVM parallelism. A 72-binary probe succeeded on all 72 inputs in 136 seconds and reached about 1.37 GiB of resident memory for one process. We used capped headless workers and verified that repeated labeling remained stable for almost all sampled outputs. We would run the batch and memory probe earlier and log peak memory across all workers in a representative full batch. That would make the concurrency settings easier to reuse on smaller machines.",
        ]),
    ]


def label_audit_notes(s):
    lines = []
    ref = s["review"].get("reference_review")
    if ref:
        eligible = ref["population"]["eligible"]
        excluded = ref["population"]["reference_mismatch"]
        counts = excluded["status_counts"]
        n = eligible["attempts"] + excluded["attempts"]
        lines.append(
            f"The original-reference gate excluded {excluded['attempts']:,} of {n:,} supported function/level attempts "
            f"({excluded['attempts']/n:.2%}), above our 5% review trigger. It retained {eligible['attempts']:,}. "
            f"Exclusions included {counts['output_mismatch']:,} output mismatches, {counts['crash']:,} crashes, "
            f"{counts['timeout']} timeouts, {counts['compile_fail']} reference compile failures, and "
            f"{counts['before_reference']} failures before reference execution."
        )
        categories = ref["sample_categories"]
        sample = ref["sampling"]["n"]
        lines.append(
            f"Review of {sample} seeded exclusions found evidence consistent with string capacity in "
            f"{categories['string_capacity']} ({categories['string_capacity']/sample:.0%}) and array extent in "
            f"{categories['array_extent']} ({categories['array_extent']/sample:.0%}). Two cases involved other undefined "
            "behavior, two involved pointer representation, one was host-dependent, and one lacked a build dependency. "
            f"We left {categories['unresolved']} unresolved. Median source length was "
            f"{excluded['median_source_lines']:.0f} versus {eligible['median_source_lines']:.0f} lines, pointer returns "
            f"were {excluded['return_shapes']['pointer']/excluded['attempts']:.1%} versus "
            f"{eligible['return_shapes']['pointer']/eligible['attempts']:.1%}, and array arguments were "
            f"{excluded['array_argument_rate']:.1%} versus {eligible['array_argument_rate']:.1%}. "
            "Those figures compare excluded and passing attempts in that order. All attempts had a pointer argument "
            "under our signature definition. These differences limit generalization "
            "to the excluded functions."
        )
    if pilot := s["marshal"]:
        lines.append(
            f"The unfiltered round trip matched {pilot['passed']} of {pilot['tested']} original cases "
            f"({pilot['passed']/pilot['tested']:.0%}). A separate rerun among reference-eligible cases checks repeatability "
            "after selection. Some original implementations assume buffer capacity or relationships between pointers that "
            "cannot be recovered from the case representation alone."
        )
    return lines


def case_notes(s):
    fp, fn = s["cases"]
    excerpts = {"return;": "The recovered body ends with a bare return. ",
                "return 0xffffffff;": "The recovered body finishes with the constant return 0xffffffff. "}
    lines = []
    if fp:
        reason = next(iter(fp["diagnostic"]), fp["outcome"].replace("_", " ")).rstrip(".")
        size = f"The target had {fp['instructions']} machine instructions. " if "instructions" in fp else ""
        lines.append(
            f"False positive. {fp['record']} ({cell_label(fp['tool'], fp['level'], fp['stripped'])}) received "
            f"{fp['probability']:.3f} against a {fp['threshold']:.3f} cutoff. "
            + size + excerpts.get(fp.get("candidate_excerpt", "").strip(), "")
            + f"The validator recorded “{reason}.” This blocked the candidate before compilation or execution. "
            "A plausible recovered body can still present the wrong interface to its caller."
        )
    if fn:
        lines.append(
            f"False negative. {fn['record']} ({cell_label(fn['tool'], fn['level'], fn['stripped'])}) received "
            f"{fn['probability']:.3f} against a {fn['threshold']:.3f} cutoff. "
            + excerpts.get(fn.get("candidate_excerpt", "").strip(), "")
            + "The candidate compiled and agreed with the original on all ten inputs. RetDec's low population pass "
            "rate can hide individual successes. This example confirms an error at the chosen cutoff and leaves "
            "behavior on untested inputs open."
        )
    return lines


def interface_notes(s):
    rejections = s["review"].get("adapter_rejections")
    if rejections is None:
        return []
    dev = rejections[rejections.split.eq("test_real")]
    signature = dev[dev.adapter_reason.isin(["argument_count", "return_presence"])]
    retdec = signature[signature.tool.eq("retdec")]
    arity = signature[signature.adapter_reason.eq("argument_count")]
    counts = arity.detail.value_counts()
    compatible = "compatible_with_unreferenced_arguments"
    fewer = "fewer_slots_than_source_references"
    paired = arity[arity.level.eq("O3") & arity.o0_matching_arity.eq(True)].detail.value_counts()
    lines = [
        f"Arity and return-presence checks rejected {len(signature):,} of {s['compile_fails']:,} development "
        f"compilation-stage failures ({len(signature)/s['compile_fails']:.1%}) before GCC ran. "
        f"Those checks account for {len(retdec):,} of RetDec's {s['retdec_compile']:,} compilation-stage "
        f"failures ({len(retdec)/s['retdec_compile']:.1%}). The adapter rejected another "
        f"{len(dev)-len(signature):,} outputs for parsing or declaration and conversion issues. "
        "Table 1 separates the adapter from the compiler and linker.",
        f"Of {len(arity):,} arity rejections, {counts.get(compatible, 0):,} recovered signatures had room for all "
        f"parameters mentioned in the original body, {counts.get(fewer, 0):,} had fewer slots than the number "
        f"mentioned, and {counts.get('extra_arguments', 0):,} had extra slots. The first two are syntactic "
        "comparisons. An unreferenced declaration can be omitted, and an optimizer can remove code that mentions "
        "a parameter. Identifying the omitted parameter and whether it was live would require a separate analysis "
        "of the compiled code.",
        f"For the same function, tool and symbol setting, {paired.get(compatible, 0):,} -O3 rejections compatible "
        f"with dropping unreferenced parameters had a matching -O0 arity. Another {paired.get(fewer, 0):,} "
        "-O3 outputs had fewer slots than original references despite matching -O0 arity. These pairs flag "
        "optimization-sensitive cases for inspection.",
    ]
    if "interface_exclusions" in s["review"]:
        comparison = s["review"]["interface_exclusions"].set_index(["cohort", "tool"])
        full = comparison.loc[("full", "retdec")]
        trimmed = comparison.loc[("without_return_presence", "retdec")]
        lines.append(
            f"Table 2 refits the {s['model_lower']} in the original function folds. Each variant removes one rejection "
            "category from both training and held-out rows and keeps the headline settings. Pooled ROC-AUC is "
            f"similar across the three cohorts. For RetDec, excluding return-presence rejections changes the sample "
            f"from {int(full.n):,} to {int(trimmed.n):,} outputs. The resulting AUC has a wider interval, "
            f"{trimmed.roc_auc_lo:.3f} to {trimmed.roc_auc_hi:.3f}."
        )
    return lines


def analysis_pages(s):
    failures = s["compile_fails"] + s["execution_fails"]
    outcomes = [
        f"Across the eight development cells, {s['compile_fails']:,} of {failures:,} failures "
        f"({s['compile_fails']/max(1, failures):.1%}) were compilation-stage failures. The other "
        f"{s['execution_fails']:,} occurred during execution. The 10%-90% positive-prevalence gate kept "
        f"{s['headline_cells']} cells for headline modeling. In this run both RetDec -O3 settings fell below the gate. "
        "They remain in Figure 1 and the paired router analysis. Table A2 gives the per-cell denominators and Wilson intervals.",
        *label_audit_notes(s),
    ]
    by_tool = [
        f"For Ghidra, the {s['model_lower']} reached ROC-AUC {s['ghidra_dev_auc']} "
        f"({s['ghidra_dev_ci']}) on {s['ghidra_dev_n']:,} held-out development outputs and {s['ghidra_sem_auc']} "
        f"({s['ghidra_sem_ci']}) among the {s['ghidra_sem_n']:,} Ghidra outputs that compiled. "
        f"On the Ghidra-only clean final split it reached {s['ghidra_final_auc']} ({s['ghidra_final_ci']}). "
        "For the within-tool results, we score the corresponding subset of held-out predictions from the shared model. "
        "The compilable-only comparisons use a separate fit on recompilable outputs.",
        f"The pooled model reached ROC-AUC {s['dev_auc']} and average precision {s['dev_ap']} on "
        f"{s['dev_n']:,} development outputs. These pool all four Ghidra cells with the two RetDec -O0 cells, "
        "whose lower pass rate makes tool identity informative. The tied majority baseline had AUC 0.500. "
        f"The one-feature scores were {s['baselines']}. The pooled comparison {s['auc_target']} the proposal's "
        f"0.75 ROC-AUC target. The repository-held-out comparison yielded ROC-AUC "
        f"{s['repo_auc']}. The pooled compilable-only ROC-AUC was {s['sem_auc']}, with within-condition AUCs from "
        f"{s['sem_cell_min']} to {s['sem_cell_max']}.",
        f"Among the {s['ghidra_sem_n']:,} recompilable Ghidra outputs, {s['ghidra_sem_pass']:,} passed all ten cases. "
        "This higher prevalence means that a score can have high average precision even if it misses many of the "
        "remaining execution failures. The conditional ROC-AUC tests whether the model still ranks observed passes "
        "ahead of crashes or output mismatches after the compiler and signature checks have succeeded. This matters "
        "when a reviewer already has a compiling artifact and needs to decide which tests to run first.",
        f"Block permutation found the largest loss from {s['best_block']}. Dropping that block and refitting "
        f"changed ROC-AUC by {s['best_ablation']}. {s['transfer_summary']} "
        "These shifts matter if a score trained on one set of artifacts is applied to another. Matched and transfer "
        "scores in Table A6 use the same function groups.",
    ]
    ap = s["subgroup_ap"]
    if ap:
        by_tool.append(
            f"Shuffling counts and fractions together within each held-out tool and optimization/symbol setting "
            f"reduced average precision by {ap['Floating point and SIMD']:.3f} for floating-point/SIMD features, "
            f"{ap['Moves and memory']:.3f} for moves/memory, "
            f"{ap['Arithmetic, logic, shift and divide']:.3f} for arithmetic/logic/shift/divide, and "
            f"{ap['Control flow and comparison']:.3f} for control flow/comparison. Each value averages ten "
            "permutations in each of five folds. Floating-point and SIMD usage can correlate with type mix and "
            "calling-convention demands. Permutation measures how the model uses the features. A separate experiment "
            "would be needed to connect this pattern to particular interface failures."
        )
    acceptance = [
        f"Calibration on grouped predictions changed the Brier score from {s['brier_before']} to {s['brier_after']} "
        f"and expected calibration error from {s['ece_before']} to {s['ece_after']}. At 70% coverage, the lift over "
        f"each condition's own base rate ranged from {s['coverage_min']} to {s['coverage_max']} percentage points. "
        f"{s['coverage_met']} of {s['headline_cells']} conditions met the ten-point target. {s['coverage_note']}"
        "Figure 2 shows the trade-off as the selected fraction grows. This policy is most useful when a reviewer "
        "can set aside the low-ranked fraction for an additional check. Table A3 reports uncertainty at 70% using "
        "the same repository resamples for each pass rate and its baseline. A large lift at low coverage leaves more "
        "outputs requiring a manual check, so the coverage threshold should reflect the review budget.",
        f"Test choice also matters. Checking five of the ten cases changed {s['five_diff']:,} development labels. "
        f"Across raw failures with a shimmed label, local type substitutions moved {s['shim_repairs']:,} to passes. "
        "These alternative protocols help identify outputs whose classification depends on test breadth or adaptation.",
    ]
    twins = s["review"].get("stripped_pairs")
    if twins is not None:
        g = twins[twins.tool == "ghidra"]
        r = twins[twins.tool == "retdec"]
        spread = ((g.stripped_pass-g.unstripped_pass).abs()/g.pairs).max()
        acceptance.append(
            f"With a known entry address and identical instruction bytes, stripping rarely changed a label. "
            f"RetDec agreed across both twins on {r.pairs.sum():,} paired build settings. Ghidra labels differed on "
            f"{g.different.sum()} of {g.pairs.sum():,} paired settings, and the largest pass-rate shift was "
            f"{100*spread:.2f} percentage points. The {s['labeled_dev']:,} labeled rows correspond to "
            f"{s['labeled_dev']-twins.pairs.sum():,} function/tool/level settings after grouping symbol twins. "
            "Further dependence comes from repeated functions across levels and tools. We keep all variants of each "
            "body in the same fold and resample by repository. "
            "The design leaves function discovery in a stripped binary outside the scope of this comparison."
        )
    routing = [
        f"Under the strict protocol, the router passed {s['router_rate']} versus {s['fixed_rate']} for the training-selected "
        f"fixed comparator across {s['router_n']:,} pairs from {s['router_functions']:,} functions. It gained "
        f"{s['router_delta']} percentage points ({s['router_delta_ci']}) and closed {s['share_closed']} of the "
        f"{s['oracle_gap']}-point oracle gap. It switched on {s['switches']} pairs. There were "
        f"{s['retdec_only']} RetDec-only passes and {s['ghidra_only']} Ghidra-only passes. The routing model for Ghidra "
        f"reached ROC-AUC {s['router_ghidra_auc']} on these paired Ghidra rows.",
    ]
    sensitivity = s["review"].get("return_sensitivity")
    if sensitivity:
        strict, relaxed = (sensitivity[rule]["paired"] for rule in ("strict", "relaxed"))
        routing.append(
            f"The strict interface rule rejected {sensitivity['return_presence_rejections']['retdec']} RetDec "
            "outputs for inferring a result for a void target. We reran return-presence rejections and let the "
            "wrapper discard an extra inferred result for void targets. A missing required return still failed. "
            f"RetDec recovered {sensitivity['new_passes']['retdec']} passes and Ghidra recovered "
            f"{sensitivity['new_passes']['ghidra']} across development. The paired comparison excludes "
            f"{sensitivity['excluded_unstable_or_harness_rows']} development rows without a stable relaxed label "
            f"from both rules. We refit on the same function folds and evaluate the same {strict['n']:,} pairs."
        )
        routing.append(
            f"On those pairs RetDec's pass rate increased from {strict['retdec']:.1%} to {relaxed['retdec']:.1%}. "
            f"RetDec alone passed {relaxed['r_only']} pairs under the relaxed rule versus {strict['r_only']} under "
            f"the strict rule. The available oracle gap rose from {strict['oracle_gap']*100:.2f} to "
            f"{relaxed['oracle_gap']*100:.2f} points and the refitted router improved on the fixed tool. "
            f"Table {3 if 'interface_exclusions' in s['review'] else 2} shows both rule variants. "
            "The main comparison retains the strict labels."
        )
    sections = [("Label audit", outcomes)]
    if "compile_breakdown" in s["review"] or "interface_exclusions" in s["review"]:
        sections.append(("Interface rejections", interface_notes(s)))
    return sections + [("Discrimination and failure examples", by_tool + case_notes(s)),
                       ("Calibration, acceptance, and symbol twins", acceptance), ("Tool choice and return sensitivity", routing)]
