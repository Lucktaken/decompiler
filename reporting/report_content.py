"""Report prose and references. Numerical findings are loaded from the run."""

from pathlib import Path

from .figures import cell_label

POSTER_PITCH = Path(__file__).resolve().parents[1] / "evidence" / "POSTER_PITCH.md"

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
            "A decompiler gives someone a starting point when the source code is missing. It reconstructs C from machine instructions, but its output can change an argument type, lose a return value, or preserve just enough structure to look convincing. A person maintaining old software still has to decide which recovered functions to test first and when it is worth trying a second decompiler. We ask whether a model can help make that decision before the tests run.",
            "We count recovered C as a pass when it works as a drop-in replacement for the known original interface and matches all ten ExeBench input and output examples. Each row describes one function, one build setting, and one decompiler. The tests supply the labels. The model sees the target's machine instructions, the recovered C, and the build settings. A pass tells us what happened on the supplied cases. Other inputs can still give different results.",
            "Consider a maintainer working with a library whose callers still document the expected arguments and return values. The maintainer may have hundreds of recovered functions to check. A score can suggest an order for that work, and a low score can justify trying the other decompiler or checking the signature by hand. The question is how often the model puts a passing candidate ahead of a failing one when the maintainer has yet to run either.",
            f"We started with {s['dev_records']:,} development and {s['valid_records']:,} final-set functions. We built at -O0 and -O3 and made a copy without symbols for each usable binary. Ghidra covers the main experiment. RetDec ran on a stratified sample of {s['paired_requested']:,} development functions, which lets us compare the tools on the same inputs and build settings.",
            "We ask four questions. Can features available before testing rank passing outputs on unseen functions? Which features help, and does the result transfer to another optimization level or tool? Can we set aside the least promising outputs for further checks? Does a score help choose between decompilers for the same function?",
            f"For Ghidra, the {s['model_lower']} reached ROC-AUC {s['ghidra_dev_auc']} on held-out development functions, {s['ghidra_sem_auc']} on the development outputs that compiled, and {s['ghidra_final_auc']} on the clean final set. Pooled development ROC-AUC was {s['dev_auc']}. We separate missing outputs, failures of the original, compilation failures, and execution failures so we can see where this ranking signal comes from.",
        ]),
        ("Related work", [
            "ExeBench provides C functions, the dependencies needed to build them, and observed input and output pairs [1]. The dependencies matter because a single function copied from a repository often cannot build on its own. ExeBench gives us a common way to call each function. We run the original ourselves because differences in compiler, dependencies, or how we pass arguments can change the reference output.",
            "Liu and Wang tested C decompilers by compiling originals, decompiling them, and comparing the outputs after recompilation [2]. Dramko et al. examined the range of defects that recovered C can contain [3]. Their work helps explain why we separate compilation, tested behavior, and readability. A cluttered output can still pass, and a clean-looking output can silently change an operation.",
            "Recent machine learning work also uses execution to judge decompilation. Tan et al. trained LLM4Decompile to generate C from disassembly and to refine conventional decompiler output [4]. DecompileBench evaluates conventional and learned tools using recovered functions, execution checks, and human judgments [5]. We study a later decision in the same workflow. Given an output from a conventional decompiler, how should a reviewer prioritize it?",
            "Pelayo-Benedet, Borgolte, and Rodríguez compared program representations for five commercial language models [6]. They found that features related to Halstead complexity helped explain difficulty, and that higher compilation rates could come without better execution results. That work motivated our measures of operator and operand use. We ask how much those measures add when the code already comes from Ghidra or RetDec.",
            "An overall comparison between tools leaves out a decision a reviewer makes one function at a time. A tool can win most cases while losing the same few cases consistently. We compare two outputs for the same function and build setting, then ask how much a perfect selector could improve on the better fixed choice. That comparison tells us the most a router can gain on these pairs, even if its probabilities improve.",
            "Niculescu-Mizil and Caruana show that supervised models with similar ranking performance can assign quite different probabilities [8]. That distinction matters here. Ranking helps us decide what to check first. Comparing scores across tools calls for probabilities on a comparable scale. We fit calibration using predictions from inner training folds and measure both ranking and decisions on outer held-out rows.",
        ]),
        ("Data and label construction", [
            f"We used ExeBench v1.01. The archive named test_real supplies development data, and valid_real supplies the final set. File paths identify source repositories. We normalize function bodies and hash them to group exact duplicates. We removed {s['overlap']:,} final records that shared a repository or body hash with development. Table A1 shows how many records and supported interfaces came from each split.",
            "The harness reads the declared signature, typed input and output fields, and the shapes of all ten cases. It handles fixed-width integers, booleans, 32- and 64-bit floats, strings, and fixed-size arrays. For scalar pointers it passes the address of a typed value. Arrays keep their declared length, and strings get writable storage the size of the input string plus its terminator. We set aside functions with globals or unsupported types such as structs. We compile typed case values into the driver and select each case by number in a separate process.",
            "We build position-independent shared objects with GCC on x86-64 Linux. We remove static and inline from the target definition so the compiler retains it, preserve its dependency block, and disable the stack protector for the study. We read the target's address and size, then strip a copy of the binary. We check that .text matches byte for byte and that neither symbol table names the target in the copy. Both tools get the same entry address. The stripped setting therefore tests decompilation at a known boundary.",
            "The two copies help isolate what the symbol information contributes. We take assembly features from the target address range of the unstripped binary and use those values for both copies because the instructions are identical. Each decompiler can still produce different C for the two copies, so we extract the C features separately. This design lets the model see any difference in the recovered code while holding the machine instructions fixed.",
            "The reference calls the original at its build's optimization level. We compile every recovered validation program at -O0. The adapter converts arguments to the types in the recovered signature and rejects a difference in argument count or return presence before GCC runs. The raw variant uses the adapter and the tool's fixed type definitions. The shimmed variant can also substitute known widths for some Ghidra types. Declared signatures determine those conversions.",
            "Each test has a five-second wall-clock limit. We compare integers, strings, and booleans exactly and check arrays element by element. Float32 uses a relative tolerance of 1e-5. Float64 uses a relative tolerance of 1e-9 and an absolute tolerance of 1e-12. We assign a label only after the original passes all ten cases and the tool produces a candidate. Then a failed adapter, compilation, or test gives the candidate a raw label of zero.",
            "Exclusions and negative labels answer different operational questions. If a reference disagrees with ExeBench, we lack a stable reference for judging either tool. If we have a reference and a candidate but the candidate's signature cannot be adapted, the strict label records a failure under the tested interface. We retain the reason for both decisions so the report can show how many cases reach GCC and how many reach execution.",
            f"We planned {s['matrix']:,} tool and build combinations and verified {s['twins']:,} binary pairs. Section 5 examines the {s['reference_bad']:,} reference exclusions. In the repository, label/ builds binaries and runs the harness, features/ extracts predictors, models/ fits and evaluates models, and reporting/ turns the saved results into the figures and deliverables.",
        ]),
        ("Models and evaluation", [
            f"We extract {s['feature_count']} predictors from GNU objdump, a parse of the recovered C, and the build settings. We count instructions such as jumps, calls, arithmetic, and memory moves and measure the size and shape of the control-flow graph. The C parser counts tokens, casts, dereferences, warnings, and placeholders left by tools. Halstead measures summarize the range and frequency of operators and operands. Ratios capture how common a pattern is within a function. At prediction time we can compute all of these without running the recovered code.",
            "We compared L2 logistic regression, an RBF support vector classifier, random forest, and histogram gradient boosting in scikit-learn [7]. This gives us a linear baseline and three ways to model interactions among features. We fill missing values with the training median and standardize for the two models that depend on feature scale. Three inner folds select hyperparameters for each estimator. The fits use equal class weights.",
            "Five shared development folds group rows by body hash. Every tool, optimization level, and symbol setting for a given body stays in one fold. A second evaluation holds out whole repositories with at least five records and removes duplicate bodies from training. We report pooled performance and the mean within repositories containing both outcomes. We select the model by development average precision, then fit it on development and score the clean final split once.",
            "The majority baseline assigns a tied rank and uses the training pass rate for its probabilities. Three logistic baselines each use a single feature: optimization level, instruction count, or tool identity. ROC-AUC and average precision (AP) use raw scores. The classification cutoff, Brier score, and ten-bin expected calibration error use calibrated probabilities. We use 1,000 repository bootstrap resamples and share the draws for paired comparisons. We also refit on the subset that compiled to measure discrimination among execution outcomes.",
            "Average precision summarizes how concentrated the passes are near the top of the ranking. ROC-AUC compares a randomly drawn pass with a randomly drawn failure, counting a tie as half. The metrics answer questions that a single classification cutoff can hide. The Brier score measures squared errors in the probabilities. Expected calibration error compares the average predicted probability with the observed pass rate in each bin, weighted by how many predictions fall there.",
            "We fit isotonic calibration to inner-fold predictions and use a sigmoid when the scores or class counts give too little support for isotonic. The coverage experiment ranks outputs by the calibrated chance of passing and checks the top 50%, 70%, and 90% within each setting. The router fits a model per tool in aligned function folds. It switches to RetDec when that tool's predicted advantage exceeds a margin learned in training. We compare it with each fixed tool, the tool with the higher training pass rate, and an oracle that succeeds whenever either tool does.",
        ]),
        ("Discussion and conclusion", [
            "The results support using the score to prioritize checks when the original calling interface is known. The model still ranks Ghidra outputs well after they compile. RetDec's low strict pass rate reflects frequent signature rejections, especially when it infers a return for a void function. Dropping these rejects leaves the pooled ranking broadly similar. These estimates come from GCC-built x86-64 shared objects with known entry addresses. Recovering the entry address or interface would add another source of error.",
            limitations(s),
            "A reviewer with limited time can use the scores to choose what to test first. The result on routing is smaller and requires both decompiler outputs. A broader study could run more tests on each function, reserve whole programs for a final comparison, and try other tool versions. In a separate study, blinded readers could rate naming, types, control flow, and trust. We could compare their ratings with test outcomes and model scores.",
        ]),
        ("Reflection", [
            "Checking the original was the most difficult part. The unfiltered round trip showed how easily a driver can disagree with the supplied examples. Looking through a sample revealed strings with too little writable storage, differences in array sizes, and pointer relationships the driver could not express. Some causes remain unclear. If we did it again, we would test the driver on small, independently reviewed examples covering buffer sizes and shared pointers, then sample original functions across return types before trying the full set.",
            "The return rule taught us to decide early which interface differences matter. The strict rule made signature errors visible. Ignoring a value that a void caller would discard recovered many RetDec passes and gave the router more room to improve. We would define both checks up front and plan to compare them on the same pairs. Keeping the function folds fixed helped us do that here.",
            "Scaling Ghidra meant tuning the batch size and Java worker limits. One 72-binary probe took 136 seconds, succeeded on all inputs, and reached about 1.37 GiB of resident memory in one process. The full run capped workers, and repeated labeling agreed for nearly all sampled outputs. Next time we would profile a full batch earlier and record peak memory across workers so another team can size the run for its own machine.",
        ]),
    ]


def limitations(s):
    text = (
        "We chose the model family using the development folds, so performance there can be optimistic. "
        "Calibration and routing use inner folds for fitting. We evaluated the routing policy only in development "
        "because RetDec did not run on the final set. The body hash can miss near-duplicates with changed comments "
        f"or identifiers. Holding out repositories gave ROC-AUC {s['repo_auc']}. The -O0 to -O3 comparison trains "
        "on both tools and tests on Ghidra, while the -O3 control trains on Ghidra alone. Differences in training "
        "size and tool mix contribute to that gap. The signature audit counts parameters mentioned in source. "
        "Checking which of those parameters are live in compiled code would take a separate analysis."
    )
    exclusions = s["review"].get("interface_exclusions")
    if exclusions is not None:
        trimmed = exclusions.set_index(["cohort", "tool"]).loc[("without_argument_count", "ghidra")]
        text += f" Ghidra reached ROC-AUC {trimmed.roc_auc:.3f} after excluding argument-count rejections."
    return text


def label_audit_notes(s):
    lines = []
    ref = s["review"].get("reference_review")
    if ref:
        eligible = ref["population"]["eligible"]
        excluded = ref["population"]["reference_mismatch"]
        counts = excluded["status_counts"]
        n = eligible["attempts"] + excluded["attempts"]
        lines.append(
            f"We checked the original first at each optimization level. The reference check excluded "
            f"{excluded['attempts']:,} of {n:,} supported attempts ({excluded['attempts']/n:.2%}), above our 5% review "
            f"trigger. It kept {eligible['attempts']:,}. We recorded {counts['output_mismatch']:,} output mismatches "
            f"and {counts['crash']:,} crashes. There were also {counts['timeout']} timeouts, "
            f"{counts['compile_fail']} reference compile failures, and {counts['before_reference']} earlier failures."
        )
        categories = ref["sample_categories"]
        sample = ref["sampling"]["n"]
        lines.append(
            f"We inspected {sample} exclusions sampled with a fixed seed. The evidence pointed to string capacity "
            f"in {categories['string_capacity']} cases ({categories['string_capacity']/sample:.0%}) and array size "
            f"in {categories['array_extent']} ({categories['array_extent']/sample:.0%}). Two cases involved other "
            "undefined behavior, two involved how the harness represented pointers, one depended on the host, and "
            f"one needed a missing build dependency. We left {categories['unresolved']} cases unresolved. "
            f"Median source length was {excluded['median_source_lines']:.0f} versus "
            f"{eligible['median_source_lines']:.0f} lines, pointer returns "
            f"were {excluded['return_shapes']['pointer']/excluded['attempts']:.1%} versus "
            f"{eligible['return_shapes']['pointer']/eligible['attempts']:.1%}, and array arguments were "
            f"{excluded['array_argument_rate']:.1%} versus {eligible['array_argument_rate']:.1%}. "
            "The excluded attempts are the first group in each comparison. Every supported attempt had a pointer "
            "argument under our signature definition. These differences limit how far the results can generalize."
        )
    if pilot := s["marshal"]:
        lines.append(
            f"Before filtering, the original functions matched {pilot['passed']} of {pilot['tested']} test cases "
            f"({pilot['passed']/pilot['tested']:.0%}). A separate rerun checked repeatability after filtering. "
            "Some originals assume a certain buffer size or require pointers into the same allocation. The test "
            "representation can leave that information out."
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
            f"False positive. The model gave {fp['record']} ({cell_label(fp['tool'], fp['level'], fp['stripped'])}) "
            f"a pass probability of {fp['probability']:.3f} with a cutoff of {fp['threshold']:.3f}. "
            + size + excerpts.get(fp.get("candidate_excerpt", "").strip(), "")
            + f"The harness recorded “{reason}.” It rejected the candidate before compiling it."
        )
    if fn:
        lines.append(
            f"False negative. The model gave {fn['record']} ({cell_label(fn['tool'], fn['level'], fn['stripped'])}) "
            f"a pass probability of {fn['probability']:.3f} with a cutoff of {fn['threshold']:.3f}. "
            + excerpts.get(fn.get("candidate_excerpt", "").strip(), "")
            + "The candidate compiled and agreed with the original on all ten inputs. RetDec rarely passed under "
            "the strict protocol, but this output did."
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
        "Table 1 shows where those failures occurred.",
        f"Of {len(arity):,} argument-count rejections, {counts.get(compatible, 0):,} recovered signatures had room for all "
        f"parameters mentioned in the original body, {counts.get(fewer, 0):,} had fewer slots than the number "
        f"mentioned, and {counts.get('extra_arguments', 0):,} had extra slots. The audit counts mentions in source. "
        "An optimizer can remove code that mentions a parameter. Identifying the missing parameter and whether "
        "the binary uses it would take a separate analysis.",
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
        f"Across the eight development settings, {s['compile_fails']:,} of {failures:,} failures "
        f"({s['compile_fails']/max(1, failures):.1%}) were compilation-stage failures. The other "
        f"{s['execution_fails']:,} occurred during execution. We kept {s['headline_cells']} settings with pass rates "
        "between 10% and 90% for the main model comparison. Both RetDec -O3 settings fell below 10%. Figure 1 and "
        "the routing experiment still include them. Table A2 gives the counts and Wilson intervals for each setting.",
        *label_audit_notes(s),
    ]
    by_tool = [
        f"For Ghidra, the {s['model_lower']} reached ROC-AUC {s['ghidra_dev_auc']} "
        f"({s['ghidra_dev_ci']}) on {s['ghidra_dev_n']:,} held-out development outputs and {s['ghidra_sem_auc']} "
        f"({s['ghidra_sem_ci']}) among the {s['ghidra_sem_n']:,} Ghidra outputs that compiled. "
        f"On the Ghidra-only clean final split it reached {s['ghidra_final_auc']} ({s['ghidra_final_ci']}). "
        "We took the Ghidra rows from the shared model's held-out predictions. For the compilable subset we fit "
        "a separate model, using only rows that compiled.",
        f"Across both tools, the model reached ROC-AUC {s['dev_auc']} and average precision {s['dev_ap']} on "
        f"{s['dev_n']:,} development outputs. The two RetDec -O0 settings pass less often than the four Ghidra "
        "settings, so the decompiler name carries some signal. The majority baseline tied at AUC 0.500. "
        f"The one-feature scores were {s['baselines']}. The pooled score {s['auc_target']} our 0.75 target. "
        f"Holding out whole repositories gave ROC-AUC {s['repo_auc']}. The pooled ROC-AUC after conditioning "
        f"on compilation was {s['sem_auc']}, with individual settings ranging from "
        f"{s['sem_cell_min']} to {s['sem_cell_max']}.",
        f"Among the {s['ghidra_sem_n']:,} recompilable Ghidra outputs, {s['ghidra_sem_pass']:,} passed all ten cases. "
        "When passes are that common, average precision can remain high even if the model misses many failures. "
        "ROC-AUC measures whether the model still puts passing outputs ahead of crashes or mismatches among code "
        "the compiler accepts. It tells a reviewer with a compiling artifact whether the score can help prioritize tests.",
        f"Shuffling {s['best_block']} did the most damage to average precision. Removing that feature group "
        f"and refitting changed ROC-AUC by {s['best_ablation']}. {s['transfer_summary']} "
        "The comparisons in Table A6 hold out the same function groups.",
    ]
    ap = s["subgroup_ap"]
    if ap:
        by_tool.append(
            f"Shuffling counts and fractions together within each held-out tool and optimization/symbol setting "
            f"reduced average precision by {ap['Floating point and SIMD']:.3f} for floating-point/SIMD features, "
            f"{ap['Moves and memory']:.3f} for moves/memory, "
            f"{ap['Arithmetic, logic, shift and divide']:.3f} for arithmetic/logic/shift/divide, and "
            f"{ap['Control flow and comparison']:.3f} for control flow/comparison. Each value averages ten "
            "shuffles in each of five folds. These drops measure how much the model relies on the features."
        )
    acceptance = [
        f"Calibration changed the Brier score from {s['brier_before']} to {s['brier_after']} and expected "
        f"calibration error from {s['ece_before']} to {s['ece_after']}. Keeping the top 70% raised the pass rate by "
        f"{s['coverage_min']} to {s['coverage_max']} percentage points over each setting's starting rate. "
        f"{s['coverage_met']} of {s['headline_cells']} settings met our ten-point target. {s['coverage_note']}"
        "Figure 2 shows how the accepted pass rate changes as fewer outputs are set aside for review. Table A3 "
        "uses the same repository resamples for each pass rate and baseline.",
        "Coverage puts the review budget in the denominator. At 70% coverage we judge the outputs at the top of "
        "the ranking and leave the rest available for manual checks. It would be misleading to compare that pass "
        "rate to a different tool's starting rate. Each line in Figure 2 compares the ranking against the outputs "
        "from that same tool, optimization level, and symbol setting.",
        f"Using five of the ten cases changed {s['five_diff']:,} development labels. On raw failures with a "
        f"shimmed label, substituting known types let {s['shim_repairs']:,} outputs pass.",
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
            "The levels and tools also share functions, so we keep variants of each body together and resample by "
            "repository. The test addresses are given to both decompilers."
        )
    routing = [
        "We evaluated routing only in the development folds because RetDec did not run on the final split. "
        f"Under the strict rule, the router passed {s['router_rate']} across {s['router_n']:,} pairs from "
        f"{s['router_functions']:,} functions. Always choosing the tool that won in training passed {s['fixed_rate']}. "
        "Routing gained "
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
            f"{sensitivity['excluded_unstable_or_harness_rows']} development rows without a stable relaxed label. "
            f"After dropping the {s['router_n']-strict['n']} affected pairs, we refit under each rule in the same "
            f"function folds. The strict gain on these {strict['n']:,} pairs was {100*strict['gain']:+.2f} points. "
            f"The {s['router_delta']}-point gain above uses all {s['router_n']:,} pairs."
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
