"""Report prose and references. Numerical findings are loaded from the run."""

from pathlib import Path

from .figures import cell_label

POSTER_PITCH = Path(__file__).resolve().parents[1] / "evidence" / "POSTER_PITCH.md"

NAMES = {"hist": "Histogram gradient boosting", "forest": "Random forest", "svm": "RBF SVM",
         "logistic": "L2 logistic regression", "level": "Level-only logistic regression", "prior": "Majority baseline",
         "size": "Size-only logistic regression", "tool": "Tool-only logistic regression"}

REFERENCES = [
    ("GNU Project. Using the GNU Compiler Collection: Options That Control Optimization. Online GCC manual. This study used GCC 13.", "https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html"),
    ("GNU Project. GNU Binary Utilities: strip. Online Binutils manual. This study used GNU Binutils 2.42.", "https://sourceware.org/binutils/docs/binutils/strip.html"),
    ("Cristina Cifuentes and K. John Gough. 1995. Decompilation of Binary Programs. Software: Practice and Experience 25, 7, 811-829.", "https://doi.org/10.1002/spe.4380250706"),
    ("Edward J. Schwartz, JongHyup Lee, Maverick Woo, and David Brumley. 2013. Native x86 Decompilation Using Semantics-Preserving Structural Analysis and Iterative Control-Flow Structuring. 22nd USENIX Security Symposium.", "https://www.usenix.org/conference/usenixsecurity13/technical-sessions/presentation/schwartz"),
    ("Khaled Yakdan, Sebastian Eschweiler, Elmar Gerhards-Padilla, and Matthew Smith. 2015. No More Gotos: Decompilation Using Pattern-Independent Control-Flow Structuring and Semantics-Preserving Transformations. Proceedings of NDSS 2015.", "https://doi.org/10.14722/ndss.2015.23185"),
    ("National Security Agency. Ghidra 12.2 release. The official release archive is pinned by SHA-256 in the replication Dockerfile.", "https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.2_build"),
    ("RetDec project. RetDec 5.0 release. The published binary distribution is used without modifying RetDec itself and is pinned by SHA-256 in the replication Dockerfile.", "https://github.com/avast/retdec/releases/tag/v5.0"),
    ("Daniel Votipka, Seth Rabin, Kristopher Micinski, Jeffrey S. Foster, and Michelle L. Mazurek. 2020. An Observational Investigation of Reverse Engineers' Processes. 29th USENIX Security Symposium.", "https://www.usenix.org/conference/usenixsecurity20/presentation/votipka-observational"),
    ("Alessandro Mantovani, Simone Aonzo, Yanick Fratantonio, and Davide Balzarotti. 2022. RE-Mind: a First Look Inside the Mind of a Reverse Engineer. 31st USENIX Security Symposium.", "https://www.usenix.org/conference/usenixsecurity22/presentation/mantovani"),
    ("Wu Zhou, Yajin Zhou, Xuxian Jiang, and Peng Ning. 2012. Detecting Repackaged Smartphone Applications in Third-Party Android Marketplaces. Proceedings of ACM CODASPY 2012, 317-326.", "https://doi.org/10.1145/2133601.2133640"),
    ("United States Code, Title 17, Section 1201. Circumvention of Copyright Protection Systems, subsection (f), Reverse Engineering. Legal Information Institute, Cornell Law School.", "https://www.law.cornell.edu/uscode/text/17/1201"),
    ("European Parliament and Council. 2009. Directive 2009/24/EC on the Legal Protection of Computer Programs, Article 6, Decompilation. EUR-Lex.", "https://eur-lex.europa.eu/eli/dir/2009/24/oj"),
    ("Pamela Samuelson and Suzanne Scotchmer. 2002. The Law and Economics of Reverse Engineering. Yale Law Journal 111.", "https://www.yalelawjournal.org/article/the-law-and-economics-of-reverse-engineering"),
    ("Christian S. Collberg and Clark Thomborson. 2002. Watermarking, Tamper-Proofing, and Obfuscation: Tools for Software Protection. IEEE Transactions on Software Engineering 28, 8, 735-746.", "https://doi.org/10.1109/TSE.2002.1027797"),
    ("Jordi Armengol-Estapé, Jackson Woodruff, Alexander Brauckmann, José Wesley de Souza Magalhães, and Michael F. P. O'Boyle. 2022. ExeBench: An ML-Scale Dataset of Executable C Functions. Proceedings of MAPS 2022, 50-59.", "https://doi.org/10.1145/3520312.3534867"),
    ("ExeBench project. Version 1.01 data and original-source license notice. ExeBench-created inputs and wrappers are under MIT. Upstream repositories retain the licenses on their C functions.", "https://github.com/jordiae/exebench#license"),
    ("Zhibo Liu and Shuai Wang. 2020. How Far We Have Come: Testing Decompilation Correctness of C Decompilers. Proceedings of ISSTA 2020, 475-487.", "https://doi.org/10.1145/3395363.3397370"),
    ("Luke Dramko, Jeremy Lacomis, Edward J. Schwartz, Bogdan Vasilescu, and Claire Le Goues. 2024. A Taxonomy of C Decompiler Fidelity Issues. 33rd USENIX Security Symposium, 379-396.", "https://www.usenix.org/conference/usenixsecurity24/presentation/dramko"),
    ("Jeremy Lacomis, Pengcheng Yin, Edward Schwartz, Miltiadis Allamanis, Claire Le Goues, Graham Neubig, and Bogdan Vasilescu. 2019. DIRE: A Neural Approach to Decompiled Identifier Naming. Proceedings of ASE 2019, 628-639.", "https://doi.org/10.1109/ASE.2019.00064"),
    ("Hanzhuo Tan, Qi Luo, Jing Li, and Yuqun Zhang. 2024. LLM4Decompile: Decompiling Binary Code with Large Language Models. Proceedings of EMNLP 2024, 3473-3487.", "https://doi.org/10.18653/v1/2024.emnlp-main.203"),
    ("Zeyu Gao, Yuxin Cui, Hao Wang, Siliang Qin, Yuanda Wang, Zhang Bolun, and Chao Zhang. 2025. DecompileBench: A Comprehensive Benchmark for Evaluating Decompilers in Real-World Scenarios. Findings of ACL 2025, 23250-23267.", "https://doi.org/10.18653/v1/2025.findings-acl.1194"),
    ("Tomás Pelayo-Benedet, Kevin Borgolte, and Ricardo J. Rodríguez. 2026. Does Representation Matter? Evaluating IRs for LLM-based Binary Decompilation. 9th Workshop on Binary Analysis Research.", "https://doi.org/10.14722/bar.2026.23077"),
    ("Alexandru Niculescu-Mizil and Rich Caruana. 2005. Predicting Good Probabilities with Supervised Learning. Proceedings of ICML 2005, 625-632.", "https://doi.org/10.1145/1102351.1102430"),
    ("Tree-sitter contributors. Tree-sitter C grammar, version 0.24.1.", "https://github.com/tree-sitter/tree-sitter-c"),
    ("Fabian Pedregosa et al. 2011. Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research 12, 2825-2830.", "https://jmlr.org/papers/v12/pedregosa11a.html"),
    ("Charles R. Harris et al. 2020. Array Programming with NumPy. Nature 585, 7825, 357-362. This study used NumPy 2.2.", "https://doi.org/10.1038/s41586-020-2649-2"),
    ("Pauli Virtanen et al. 2020. SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python. Nature Methods 17, 3, 261-272.", "https://doi.org/10.1038/s41592-019-0686-2"),
    ("Wes McKinney. 2010. Data Structures for Statistical Computing in Python. Proceedings of the 9th Python in Science Conference, 56-61. This study used pandas 2.3.", "https://doi.org/10.25080/Majora-92bf1922-00a"),
    ("John D. Hunter. 2007. Matplotlib: A 2D Graphics Environment. Computing in Science & Engineering 9, 3, 90-95.", "https://doi.org/10.1109/MCSE.2007.55"),
    ("ReportLab. ReportLab open-source PDF toolkit, version 4.4. Exact versions of all Python packages are pinned in requirements.txt.", "https://docs.reportlab.com/"),
]

# Section bodies hold paragraphs (strings), subsection headings (SUB, title), and drawn figures (FIGURE, name).
SUB, FIGURE = "subsection", "figure"


def pages(s):
    return [
        ("Introduction", [
            "When source code is unavailable, a decompiler may be the only practical way to read a program. It reconstructs C from machine instructions, inferring names, types, and structure lost in compilation (Section 2). Even plausible code can have the wrong argument type or omit a return value. How can a maintainer or analyst reviewing hundreds of functions decide which to trust, which to test first, and when to try another tool? We ask whether a model can help with that decision before any tests run.",
            "Each row in our study represents one function, build setting, and decompiler. To pass, the recovered C must work as a drop-in replacement at the known original interface and match all ten ExeBench input and output examples. We use the test results to label each row. To predict that label, the model sees only the target's machine instructions, the recovered C, and the build settings. A function that passes can still behave differently on other inputs.",
            f"We began with {s['dev_records']:,} functions in the development set and {s['valid_records']:,} in the final set. We built the functions at -O0 and -O3 and made a copy without symbols for each usable binary. We used Ghidra throughout the main experiment. To compare the tools on the same inputs and builds, we also ran RetDec on a stratified sample of {s['paired_requested']:,} development functions.",
            "Our study addresses four questions. Can a model rank passing outputs ahead of failures for functions it has never seen? Which features help it do so, and how well does the ranking transfer across optimization levels or tools? Can reviewers use the scores to set aside the least promising outputs for closer inspection? When two decompilers recover the same function, can the scores help a reviewer choose between them?",
            f"For Ghidra, the {s['model_lower']} achieved a ROC-AUC of {s['ghidra_dev_auc']} on held-out development functions, {s['ghidra_sem_auc']} on development outputs that compiled, and {s['ghidra_final_auc']} on the clean final set. Pooled development ROC-AUC was {s['dev_auc']}. To interpret these results, we distinguish missing outputs and failed originals from compilation and execution failures.",
        ]),
        ("Background", [
            (SUB, "2.1 What a compiler discards"),
            "A compiler translates human-readable source code into the machine instructions a processor runs. It keeps the program's behavior but not its form. Names, comments, types, and the shape of loops and if statements help people read code, but the processor does not need them, so the compiler drops them or leaves them implicit. Two build choices control how much survives. At -O0, GCC translates statements fairly directly into instructions. At -O3, it inlines calls, reorders operations, unrolls and vectorizes loops, and removes unused computations [1]. Independently of optimization, a binary can keep a symbol table that names each function, and the strip tool removes it [2]. We call the original and stripped binaries symbol twins because their instruction bytes match.",
            (SUB, "2.2 What a decompiler does"),
            "A decompiler disassembles the binary, builds a control-flow graph, infers variables and types from register and memory use, and reconstructs if, while, and switch statements from jumps [3, 4, 5]. Because the discarded information has to be inferred, the output is a hypothesis about the source rather than a copy of it. We studied two widely used open-source tools. Ghidra is a reverse engineering framework from the U.S. National Security Agency [6]. RetDec, originally developed by Avast, first translates machine code into the LLVM intermediate representation and then decompiles that representation [7].",
            "Suppose a function adds two unsigned 16-bit values and returns an unsigned 16-bit sum. If the decompiler infers 32-bit int for both arguments and the result, the code looks plausible, compiles, and agrees on small inputs. Yet 65,535 + 1 yields 65,536 instead of 0. We devised this example. Dramko et al. document similar type and expression errors in real programs [18]. Such errors are easy to miss by eye, which motivates both our execution tests and a score to flag risky outputs.",
            (SUB, "2.3 Why people decompile, and how decompilers are misused"),
            "Decompilation has many legitimate uses. Security analysts decompile malware to understand and detect it. Auditors check third-party or closed-source binaries for vulnerabilities before deployment. Engineers maintain systems whose source is lost, and developers study formats and protocols to make programs work together. Observational studies found that reverse engineers scan many functions before examining a few closely [8, 9]. A ranking could help them choose.",
            "The same capability is easily misused, which places decompilation in a legally and ethically contested area. Attackers use decompilers to bypass license checks, copy proprietary algorithms, build game cheats, or find vulnerabilities to exploit. Others repackage popular mobile apps with advertising or malicious code, and Zhou et al. built a detector for such apps [10]. Legal exceptions are narrow. In the United States, 17 U.S.C. §1201(f) permits circumvention only to identify and analyze the program elements needed for interoperability [11], and the EU Software Directive allows decompilation without permission only when it is indispensable for interoperability [12]. Samuelson and Scotchmer discuss how courts balance these interests [13], and vendors respond with obfuscation and tamper-proofing [14].",
            "We used only open-source functions that ExeBench distributes with license information [15, 16] and decompiled no proprietary program. The model only ranks outputs a decompiler has already produced, so it bypasses no protection. Analysts and maintainers should benefit most, but a better triage score would also save attackers time, so the score is dual-use, like the decompilers it serves.",
        ]),
        ("Related work", [
            "Researchers have long sought to recover readable C while preserving behavior. Many tools follow Cifuentes and Gough's design, with a machine-specific front end, machine-independent analysis, and a C back end [3]. Schwartz et al. structured control flow to preserve semantics and tested whether Phoenix's recompiled output still passed tests [4]. Yakdan et al. improved readability by eliminating goto statements [5]. We ask how much a reviewer can trust each output from an existing tool.",
            "Liu and Wang compared the behavior of original C functions with their decompiled and recompiled counterparts [17]. Dramko et al. cataloged defects in recovered C [18]. These studies illustrate why we assess compilation and tested behavior separately from readability. Cluttered code can pass, while a clear expression can change an operation. ExeBench supplies functions, build dependencies, and observed input and output pairs for testing at scale [15].",
            "Most machine learning work on decompilation aims to improve the recovered code. DIRE predicts variable names [19]. Tan et al. trained LLM4Decompile to generate C from disassembly and refine conventional decompiler output [20]. DecompileBench compares conventional and learned tools using recovered functions, execution checks, and human judgments [21]. Pelayo-Benedet, Borgolte, and Rodríguez compared program representations across five commercial language models [22]. They found that higher compilation rates did not always translate into better execution results. Their finding that Halstead complexity features helped explain difficulty led us to measure operator and operand use.",
            "The better tool overall may consistently lose on particular functions. We compare both tools on identical builds and use a perfect selector's gain over the better fixed tool as an upper bound on routing gains. Ranking suffices to prioritize tests within one tool. Across tools, we calibrate because models with similar rankings can assign very different probabilities, as Niculescu-Mizil and Caruana showed [23].",
            "The studies we reviewed measure how often decompilers succeed or explore ways to improve that rate. We found no study that predicts before testing whether an individual output will pass. That is the decision a reviewer faces when testing every function would cost too much.",
        ]),
        ("Methods", [
            "We compiled each function, decompiled the binary, and recompiled and tested the recovered C. The model predicts the outcome before testing (Figure 1).",
            (FIGURE, "pipeline"),
            (SUB, "4.1 Data"),
            f"ExeBench v1.01 supplies open-source functions and their build dependencies on GitHub [15, 16]. We used test_real for development and valid_real for final evaluation. We identified repositories by file path and duplicates by hashing normalized bodies, then removed {s['overlap']:,} final records sharing a repository or hash with development. Of the {s['valid_records']-s['overlap']:,} final functions left, {s['final_functions']:,} passed the interface and reference checks. They gave {s['final_n']:,} labeled Ghidra rows across the four build settings, {s['final_pass']:,} of them passes. Table A1 gives record and supported interface counts by split. Table A2 counts final rows before the overlap removal ({s['final_labeled_all']:,} labeled).",
            "We built position-independent shared objects with GCC on x86-64 Linux, preserving dependencies and disabling the stack protector. Removing static and inline kept the target in the binary. We recorded its address and size, stripped a copy, then verified identical .text bytes and the target's absence from both stripped symbol tables. Both tools received the same entry address. The twins shared assembly features, but we extracted C features separately because stripping can change the recovered code.",
            (SUB, "4.2 Labels"),
            "The harness reads the signature, typed inputs and outputs, and shapes of all ten cases. It supports fixed-width integers, booleans, 32- and 64-bit floats, strings, and fixed-size arrays. For scalar pointers it passes the address of a typed value, preserves array lengths, and allocates writable space for each string and terminator. We excluded functions that use globals or unsupported types such as structs. Each case runs in its own process.",
            "We ran originals at their build optimization level and recompiled recovered C at -O0. A generated adapter converts ExeBench arguments to the recovered types. Before GCC runs, it rejects mismatches in argument count or whether the function returns a value. Raw labels use the tool's type definitions. Shimmed labels add a header with known widths for some Ghidra types.",
            "Each test had a five-second wall-clock limit. We checked arrays elementwise and integers, strings, and booleans exactly. Relative tolerances were 1e-5 for Float32 and 1e-9 for Float64, the latter with an absolute tolerance of 1e-12. We required a candidate and a stable reference (the original passed all ten ExeBench cases) before assigning a label. Under the strict rule, an incompatible signature or any other adapter, compilation, or test failure scored zero.",
            f"We planned {s['matrix']:,} tool and build combinations and verified {s['twins']:,} binary pairs. Section 5.1 covers the {s['reference_bad']:,} reference exclusions.",
            (SUB, "4.3 Features and models"),
            f"We extracted {s['feature_count']} predictors before testing. GNU objdump supplied the disassembly for control-flow graph size and shape and counts of jumps, calls, arithmetic operations, and memory moves. A tree-sitter parse [24] let us count C tokens, casts, dereferences, warnings, and placeholders. We also measured operator and operand variety and frequency (Halstead measures), relative frequencies within functions, and build settings.",
            "We compared four supervised models in scikit-learn [25]. L2 logistic regression gave us an interpretable linear baseline for judging the value of interactions. An RBF support vector classifier fits smooth nonlinear boundaries. Random forests average trees and capture interactions such as frequent casts at -O3. Histogram gradient boosting fits successive trees to correct errors and often works well on tabular data. We imputed training medians to limit the influence of skewed counts. We standardized only for logistic regression and the SVM because scale affects the penalty and kernel, respectively. Tree thresholds need no rescaling.",
            f"We used equal class weights. Within each training fold, a grid search over three inner folds kept the setting with the highest average precision. The grids were small. Logistic regression tried C of 0.1, 1, or 10. The SVM tried C of 0.3, 3, or 15 with gamma set to scale or 0.012. The forest tried a maximum depth of 8 or unlimited with 96 or 192 trees and at least three samples per leaf. Gradient boosting ran 140 iterations and tried a maximum depth of 3 or 7 with a learning rate of 0.05 or 0.12. {selected_text(s)}",
            "We assigned rows to five shared development folds by body hash, keeping each function's variants together across tools, optimization levels, and symbol settings. We also held out whole repositories with at least five records and removed duplicate bodies from training. We report pooled results and the mean across repositories with both outcomes. A separate fit on compilable outputs isolates execution failures. We chose the model by development average precision, refit on development, and scored the clean final set once. The majority baseline ties all outputs. Three logistic baselines use optimization level, instruction count, or tool alone. All model and policy intervals use 1,000 repository bootstrap resamples. Paired comparisons share the same draws.",
            "ROC-AUC measures how often a random pass outranks a random failure, counting ties as half. Average precision (AP) measures how closely passes cluster at the top. Both use raw scores. We calibrated inner-fold predictions with isotonic regression, a non-decreasing step function, or a sigmoid when scores or class counts were sparse. Calibrated probabilities determine the cutoff, Brier score (mean squared probability error), and expected calibration error (ECE). ECE compares mean probabilities with pass rates in ten bins weighted by size.",
            "We evaluated the top 50%, 70%, and 90% by calibrated pass probability within each setting, measuring gains in percentage points (pp). The router fits one model per tool on aligned function folds and switches to RetDec when its predicted advantage exceeds a margin learned in training. We compared it with each fixed tool, the training winner, and an oracle that picks a passing output whenever possible, bounding the gain.",
            (SUB, "4.4 Code overview"),
            f"We use make to run the pipeline. Scripts in label/ build binaries, run Ghidra and RetDec, and test outputs. The features/ scripts extract {s['feature_count']} predictors. The models/ scripts fit models and baselines and evaluate calibration, coverage, and routing. The reporting/ scripts generate figures and deliverables. With the tables in evidence/, make reproduce refits models without decompiling again. We used NumPy, SciPy, pandas, Matplotlib, and ReportLab [26-30]. The Dockerfile pins tools by SHA-256. Unit tests run on every pull request.",
        ]),
        ("Discussion and conclusion", [
            "With a known calling interface, reviewers can prioritize tests even among Ghidra outputs that compile. RetDec often failed the strict check by inferring a return value for a void function. Excluding these rejections had little effect on the pooled ranking.",
            "The strict rule exposes interface errors but penalizes RetDec. Section 5.5 examines a less restrictive return rule. Supplying entry addresses makes the stripped results optimistic because the tools need not recover function boundaries. Ten tests can miss rare failures, and all binaries were GCC-built x86-64 shared objects. The selected model ranked outputs well, but even with permutation importance and ablations its predictions were harder to explain than those of logistic regression.",
            limitations(s),
            "Most failures arose during adaptation or compilation. Even after compilation, the score could help reviewers prioritize tests. Routing helped less because RetDec rarely passed when Ghidra failed.",
            "With another six to twelve months, we would test Clang, ARM, and binaries requiring entry address recovery. Fuzzing could strengthen the evidence for each pass. We would compare learned decompilers with Ghidra and RetDec, package the model as a Ghidra script to flag risky functions, and run a blinded study comparing readers' ratings of naming, types, control flow, and trust with test outcomes and scores.",
        ]),
        ("Reflection", [
            "The hardest part was getting the original functions to reproduce the supplied examples. In the unfiltered round trip, even the driver could cause a disagreement. We reviewed a sample and found strings with too little writable space, mismatched array sizes, and pointer relationships the driver could not represent. Some cases still have no clear explanation. If we started over, we would first check the driver against small, independently reviewed examples with different buffer sizes and shared pointers. We would then sample original functions across return types before running the full set.",
            "We would also decide earlier which interface differences matter. The strict rule exposed signature errors, yet a void caller would simply discard an extra return value. Allowing that behavior recovered many RetDec passes and gave the router more room to improve. Keeping the function folds fixed let us compare both rules on the same pairs. Next time we would plan that comparison from the outset.",
            "Two choices made the results easier to check. Freezing each run's cohort and keeping the results in evidence/ let us rebuild every table and figure without rerunning the decompilers. Recording the reason for each failure made the strict labels easy to audit. We could see early on that interface rejections accounted for most of RetDec's failures.",
            "Getting Ghidra to run at scale took some tuning of batch sizes and Java worker limits. One probe processed all 72 binaries successfully in 136 seconds, with peak resident memory of about 1.37 GiB for a single process. We capped the number of workers for the full run. Repeating the labeling gave the same result for nearly all sampled outputs. Next time we would profile a full batch sooner and record peak memory across workers so another team could size the run for its own machine.",
        ]),
    ]


def selected_text(s):
    """The winning family's hyperparameters on the final refit, in words."""
    p = {key.split("__")[-1]: value for key, value in s.get("selected_params", {}).items()}
    if not p:
        return ""
    if s.get("model_key") == "forest":
        depth = "unlimited depth" if p.get("max_depth") is None else f"a maximum depth of {p['max_depth']}"
        chosen = f"{depth} and {p['n_estimators']} trees"
    elif s.get("model_key") == "hist":
        chosen = f"a maximum depth of {p['max_depth']} and a learning rate of {p['learning_rate']}"
    elif s.get("model_key") == "svm":
        chosen = f"C of {p['C']} and gamma set to {p['gamma']}"
    else:
        chosen = f"C of {p['C']}"
    return f"Refit on all development data, the {s['model_lower']} chose {chosen}."


def family_text(s):
    """Direct comparison of the four supervised families for Section 5.3."""
    scores = s["family_scores"]
    names = [NAMES[row["name"]] for row in scores]
    def inline(name):
        first = name.split()[0]
        return f"the {name}" if first.isupper() and not any(ch.isdigit() for ch in first) else (
            name if any(ch.isdigit() for ch in first) else name[0].lower() + name[1:])
    rest = ", ".join(f"{inline(name)} ({row['dev_ap']})" for name, row in zip(names[1:-1], scores[1:-1]))
    last = inline(names[-1])
    text = (f"All four supervised families beat the single-feature baselines described below. "
            f"{names[0]} reached the highest development AP ({scores[0]['dev_ap']}), followed by {rest}, "
            f"and {last} ({scores[-1]['dev_ap']}).")
    final = [row["final_auc"] for row in scores]
    order = "The same order held" if final == sorted(final, reverse=True) else "The order changed"
    text += (f" {order} on the clean final set, where ROC-AUC was "
             + ", ".join(f"{row['final_auc']:.3f}" for row in scores[:-1]) + f", and {final[-1]:.3f}. "
             f"The two tree ensembles were close ({final[0]:.3f} and {final[1]:.3f}). "
             "The appendix model-comparison tables give intervals, F1, balanced accuracy, Brier score, and ECE.")
    return text


def limitations(s):
    text = (
        "We selected the model family on the development folds, so those scores may be optimistic. We fit "
        "calibration and routing in the inner folds. Because we ran RetDec only on development data, we could "
        "evaluate routing only there. Hashing function bodies can miss near-duplicates that differ in comments "
        f"or identifiers. When we held out entire repositories, ROC-AUC was {s['repo_auc']}. The -O0 to -O3 "
        "experiment trained on both tools and tested on Ghidra. Its -O3 control trained on Ghidra alone, so "
        "training size and tool mix also contribute to the gap. Our signature audit counts parameters mentioned "
        "in the source. Determining which remain live after compilation would require a separate analysis."
    )
    exclusions = s["review"].get("interface_exclusions")
    if exclusions is not None:
        trimmed = exclusions.set_index(["cohort", "tool"]).loc[("without_argument_count", "ghidra")]
        text += f" After we excluded argument-count rejections, Ghidra's ROC-AUC was {trimmed.roc_auc:.3f}."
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
            "At each optimization level, we first tested the original function. This check excluded "
            f"{excluded['attempts']:,} of {n:,} supported attempts ({excluded['attempts']/n:.2%}), exceeding our 5% "
            f"threshold for review. We retained {eligible['attempts']:,}. The exclusions comprised "
            f"{counts['output_mismatch']:,} output mismatches, {counts['crash']:,} crashes, {counts['timeout']} "
            f"timeouts, {counts['compile_fail']} failures to compile the original, and {counts['before_reference']} "
            "failures before the reference run."
        )
        categories = ref["sample_categories"]
        sample = ref["sampling"]["n"]
        lines.append(
            f"We drew a sample of {sample} exclusions using a fixed seed. The evidence pointed to string capacity in "
            f"{categories['string_capacity']} cases ({categories['string_capacity']/sample:.0%}) and array size in "
            f"{categories['array_extent']} ({categories['array_extent']/sample:.0%}). Two cases involved other "
            "undefined behavior, two involved the harness's representation of pointers, one depended on the host, "
            f"and one lacked a build dependency. We could not resolve {categories['unresolved']} cases. The excluded "
            "functions tended to be longer than those we retained, with median source lengths of "
            f"{excluded['median_source_lines']:.0f} and {eligible['median_source_lines']:.0f} lines, respectively. "
            "Pointer returns were more common among excluded attempts "
            f"({excluded['return_shapes']['pointer']/excluded['attempts']:.1%} versus "
            f"{eligible['return_shapes']['pointer']/eligible['attempts']:.1%}), while array arguments were less "
            f"common ({excluded['array_argument_rate']:.1%} versus {eligible['array_argument_rate']:.1%}). By our "
            "definition of the signature, every supported attempt had a pointer argument. These differences limit "
            "how widely we can generalize the results."
        )
    if pilot := s["marshal"]:
        lines.append(
            f"Before filtering, the original functions matched {pilot['passed']} of {pilot['tested']} test cases "
            f"({pilot['passed']/pilot['tested']:.0%}). We checked repeatability in a separate run after filtering. "
            "Some functions assume a particular buffer size or expect pointers into the same allocation, details the "
            "test representation can omit."
        )
    return lines


def case_notes(s):
    fp, fn = s["cases"]
    excerpts = {"return;": "The recovered body ends with a bare return. ",
                "return 0xffffffff;": "The recovered function returns the constant 0xffffffff. "}
    lines = []
    if fp:
        reason = next(iter(fp["diagnostic"]), fp["outcome"].replace("_", " ")).rstrip(".")
        size = f"The target had {fp['instructions']} machine instructions. " if "instructions" in fp else ""
        lines.append(
            f"False positive. For {fp['record']} ({cell_label(fp['tool'], fp['level'], fp['stripped'])}), the model "
            f"estimated a pass probability of {fp['probability']:.3f}, above the cutoff of {fp['threshold']:.3f}. "
            + size + excerpts.get(fp.get("candidate_excerpt", "").strip(), "")
            + f"The harness rejected it before compilation and recorded “{reason}.”"
        )
    if fn:
        lines.append(
            f"False negative. For {fn['record']} ({cell_label(fn['tool'], fn['level'], fn['stripped'])}), the "
            f"predicted pass probability was {fn['probability']:.3f}, below the cutoff of {fn['threshold']:.3f}. "
            + excerpts.get(fn.get("candidate_excerpt", "").strip(), "")
            + "Despite RetDec's low pass rate under the strict rule, this output compiled and matched "
            "the original on all ten inputs."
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
        f"Disagreements over argument count or the presence of a return value accounted for {len(signature):,} "
        f"of {s['compile_fails']:,} compilation-stage failures in development ({len(signature)/s['compile_fails']:.1%}). "
        f"For RetDec the share was {len(retdec):,} of {s['retdec_compile']:,} ({len(retdec)/s['retdec_compile']:.1%}). "
        f"The adapter caught these before GCC ran and rejected another {len(dev)-len(signature):,} outputs for "
        "problems with parsing, declarations, or conversions (Table 1).",
        f"Among the {len(arity):,} outputs rejected for an argument-count mismatch, {counts.get(compatible, 0):,} "
        "signatures still had room for every parameter mentioned in the original body. Another "
        f"{counts.get(fewer, 0):,} had fewer slots than the body referenced, and "
        f"{counts.get('extra_arguments', 0):,} had extra slots. An optimizer can remove the code that mentions a "
        "parameter. Finding which parameter went missing and whether the binary still "
        "uses it would require further analysis.",
        "We looked for signatures that had the correct argument count at -O0 but failed that check at -O3 "
        "for the same function, tool, and symbol setting. In "
        f"{paired.get(compatible, 0):,} cases, the change was consistent with dropping unreferenced parameters. "
        f"In another {paired.get(fewer, 0):,} cases, the -O3 signature had fewer slots than the source referenced "
        "despite matching at -O0. These pairs warrant a closer look at the effects of optimization.",
    ]
    if "interface_exclusions" in s["review"]:
        comparison = s["review"]["interface_exclusions"].set_index(["cohort", "tool"])
        full = comparison.loc[("full", "retdec")]
        trimmed = comparison.loc[("without_return_presence", "retdec")]
        lines.append(
            f"For Table 2, we refit the {s['model_lower']} in the original function folds. We kept the same main "
            "settings and removed one rejection category at a time from both training and held-out data. Pooled "
            "ROC-AUC varied little across the three cohorts. For RetDec, removing return-presence rejections reduced "
            f"the sample from {int(full.n):,} to {int(trimmed.n):,} outputs and gave a wider AUC interval, from "
            f"{trimmed.roc_auc_lo:.3f} to {trimmed.roc_auc_hi:.3f}."
        )
    return lines


def analysis(s):
    """Main evaluation subsections and the supporting notes moved to Appendix B."""
    failures = s["compile_fails"] + s["execution_fails"]
    outcomes = [
        f"Across eight development settings, {s['compile_fails']:,} of {failures:,} failures "
        f"({s['compile_fails']/max(1, failures):.1%}) occurred at the compilation stage and "
        f"{s['execution_fails']:,} during execution. We compared models in the {s['headline_cells']} settings "
        "with pass rates between 10% and 90%. Both RetDec -O3 settings fell below 10% but appear in Figure 2 "
        "and the routing analysis. Table A2 gives counts and Wilson intervals by setting.",
        *label_audit_notes(s),
    ]
    by_tool = [
        f"On the Ghidra portion of the shared {s['model_lower']}'s held-out predictions, ROC-AUC was "
        f"{s['ghidra_dev_auc']} ({s['ghidra_dev_ci']}) across {s['ghidra_dev_n']:,} development outputs. "
        f"A model fit only on code that compiled reached {s['ghidra_sem_auc']} ({s['ghidra_sem_ci']}) on "
        f"{s['ghidra_sem_n']:,} such Ghidra outputs. On the clean Ghidra-only final set, the shared model "
        f"reached {s['ghidra_final_auc']} ({s['ghidra_final_ci']}).",
        f"Pooling both tools gave a ROC-AUC of {s['dev_auc']} and an average precision of {s['dev_ap']} across "
        f"{s['dev_n']:,} development outputs. RetDec passed less often in its two -O0 settings than Ghidra did in "
        "its four settings, so tool identity alone tells us something about the outcome. The majority baseline "
        "gave all outputs the same score (AUC 0.500). The single-feature ROC-AUCs were "
        f"{s['baselines']}. The pooled model {s['auc_target']} our AUC target of 0.75. Holding out entire "
        f"repositories yielded a ROC-AUC of {s['repo_auc']}. Among outputs that compiled, pooled ROC-AUC was "
        f"{s['sem_auc']} and individual settings ranged from {s['sem_cell_min']} to {s['sem_cell_max']}.",
        f"Of the {s['ghidra_sem_n']:,} Ghidra outputs that compiled, {s['ghidra_sem_pass']:,} passed all ten "
        "tests. With passes so common, AP can stay high despite many missed failures. For reviewers prioritizing "
        "tests, ROC-AUC shows how often a pass outranks a crash or mismatch among compilable outputs.",
        f"Average precision fell most when we shuffled {s['best_block']}. Removing those features and refitting "
        f"changed ROC-AUC by {s['best_ablation']}. {s['transfer_summary']} In each comparison we held out the "
        "same groups of functions (Table A6).",
    ]
    ap = s["subgroup_ap"]
    if ap:
        by_tool.append(
            "To see which instructions the model relied on, we shuffled counts and fractions together within each "
            "held-out combination of tool, optimization level, and symbol setting. Average precision fell by "
            f"{ap['Floating point and SIMD']:.3f} for floating-point and SIMD instructions, "
            f"{ap['Moves and memory']:.3f} for moves and memory operations, "
            f"{ap['Arithmetic, logic, shift and divide']:.3f} for arithmetic, logic, shifts, and division, and "
            f"{ap['Control flow and comparison']:.3f} for control flow and comparisons. Each estimate averages ten "
            "shuffles per fold across five folds."
        )
    acceptance = [
        f"After calibration, the Brier score went from {s['brier_before']} to {s['brier_after']} and expected "
        f"calibration error from {s['ece_before']} to {s['ece_after']}. Keeping the top 70% of outputs raised "
        f"pass rates by {s['coverage_min']} to {s['coverage_max']} percentage points relative to each setting's "
        f"baseline. In {s['coverage_met']} of the {s['headline_cells']} settings, the gain met our ten-point "
        f"target. {s['coverage_note']}Figure 3 tracks the pass rate as we set aside fewer outputs for review. In "
        "Table A3 we used the same repository resamples for each pass rate and its baseline.",
        "How much we accept depends on the time available for review. At 70% coverage, we accept the "
        "highest-ranked outputs and leave the rest for manual checks. A comparison with another tool's baseline "
        "would be misleading. Each curve in Figure 3 uses the baseline for that same tool, optimization level, "
        "and symbol setting.",
        f"Using just five of the ten tests changed {s['five_diff']:,} development labels. Among outputs that "
        f"failed under the raw rule and also had a shimmed label, {s['shim_repairs']:,} passed once we "
        "substituted known types.",
    ]
    twins = s["review"].get("stripped_pairs")
    if twins is not None:
        g = twins[twins.tool == "ghidra"]
        r = twins[twins.tool == "retdec"]
        spread = ((g.stripped_pass-g.unstripped_pass).abs()/g.pairs).max()
        acceptance.append(
            "Both tools received the entry address, and the instruction bytes were identical across symbol twins. "
            "Under these conditions, stripping rarely changed the outcome. RetDec's labels agreed on all "
            f"{r.pairs.sum():,} pairs. Ghidra's differed on {g.different.sum()} of {g.pairs.sum():,} pairs, with a "
            f"maximum shift of {100*spread:.2f} percentage points in the pass rate. Grouping symbol twins reduced "
            f"{s['labeled_dev']:,} labeled rows to {s['labeled_dev']-twins.pairs.sum():,} distinct combinations of "
            "function, tool, and optimization level. Since the same functions also appear across levels and tools, "
            "we keep all variants of each body together and resample by repository."
        )
    routing = [
        "We evaluated routing only on development data because we did not run RetDec on the final set. Under the "
        f"strict rule, the router achieved a pass rate of {s['router_rate']} across {s['router_n']:,} pairs from "
        f"{s['router_functions']:,} functions. Always using the tool that won in training gave {s['fixed_rate']}. "
        f"The difference of {s['router_delta']} percentage points ({s['router_delta_ci']}) closed "
        f"{s['share_closed']} of the {s['oracle_gap']}-point gap to the oracle. The router switched tools on "
        f"{s['switches']} pairs. RetDec alone passed on {s['retdec_only']} pairs and Ghidra alone on "
        f"{s['ghidra_only']}. On these paired Ghidra outputs, the router's Ghidra model achieved a ROC-AUC of "
        f"{s['router_ghidra_auc']}.",
    ]
    sensitivity = s["review"].get("return_sensitivity")
    if sensitivity:
        strict, relaxed = (sensitivity[rule]["paired"] for rule in ("strict", "relaxed"))
        routing.append(
            f"The strict rule rejected {sensitivity['return_presence_rejections']['retdec']} RetDec outputs because "
            "the tool inferred a return value for a void function. We reran the return-presence rejections, this "
            "time letting the wrapper discard an extra value when the caller expected none. Omitting a required "
            f"return value still counted as a failure. Across development, {sensitivity['new_passes']['retdec']} more "
            f"RetDec outputs and {sensitivity['new_passes']['ghidra']} more Ghidra outputs passed. We could not "
            f"assign a stable relaxed label to {sensitivity['excluded_unstable_or_harness_rows']} development rows. "
            f"We dropped the {s['router_n']-strict['n']} affected pairs and refit the router under each rule in the same "
            f"function folds. On the remaining {strict['n']:,} pairs, the strict rule gave a gain of {100*strict['gain']:+.2f} "
            f"points, compared with {s['router_delta']} points on all {s['router_n']:,} pairs."
        )
        routing.append(
            f"On the matched subset, relaxing the rule raised RetDec's pass rate from {strict['retdec']:.1%} to "
            f"{relaxed['retdec']:.1%}. Only RetDec passed on {relaxed['r_only']} pairs under the relaxed rule, "
            f"compared with {strict['r_only']} under the strict rule. The gap between the fixed tool and the oracle "
            f"grew from {strict['oracle_gap']*100:.2f} to {relaxed['oracle_gap']*100:.2f} points, and the refitted "
            f"router outperformed the fixed tool. Table {3 if 'interface_exclusions' in s['review'] else 2} compares "
            "the two rules on this subset. We used the strict labels for the main comparison."
        )
    sections, notes = [("Label audit", outcomes[:2])], [("B.1 Reference audit details", outcomes[2:])]
    if "compile_breakdown" in s["review"] or "interface_exclusions" in s["review"]:
        interface = interface_notes(s)
        sections.append(("Interface rejections", [interface[0], *interface[3:]]))
        notes.append(("B.2 Argument-count rejections", interface[1:3]))
    sections += [("Discrimination and failure examples", [family_text(s), *by_tool[:4], *case_notes(s)]),
                 ("Calibration and acceptance", acceptance[:2]), ("Tool choice and return sensitivity", routing)]
    notes += [("B.3 Instruction-group permutation", by_tool[4:]),
              ("B.4 Label sensitivity and symbol twins", acceptance[2:])]
    return sections, [(title, paragraphs) for title, paragraphs in notes if paragraphs]


def analysis_pages(s):
    return analysis(s)[0]


def appendix_notes(s):
    return analysis(s)[1]
