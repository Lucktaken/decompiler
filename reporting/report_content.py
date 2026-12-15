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
            "When source code is lost or unavailable, a decompiler may be the only practical way to read a program. It translates machine instructions back into C. The result can look convincing even when an argument has the wrong type or a return value has disappeared. As we explain in Section 2, compilation discards names, types, and structure, leaving the decompiler to infer them. A maintainer or analyst with hundreds of functions to review has to decide which to trust, which to test first, and when to try a second decompiler. Can a model help before any tests run?",
            "Each row in our study represents one function, build setting, and decompiler. To pass, the recovered C must work as a drop-in replacement at the known original interface and match all ten ExeBench input and output examples. We use the test results to label each row. To predict that label, the model sees only the target's machine instructions, the recovered C, and the build settings. A function that passes can still behave differently on other inputs.",
            f"We began with {s['dev_records']:,} functions in the development set and {s['valid_records']:,} in the final set. We built the functions at -O0 and -O3 and made a copy without symbols for each usable binary. We used Ghidra throughout the main experiment. To compare the tools on the same inputs and builds, we also ran RetDec on a stratified sample of {s['paired_requested']:,} development functions.",
            "Our study addresses four questions. Can a model rank passing outputs ahead of failures for functions it has never seen? Which features help it do so, and how well does the ranking transfer across optimization levels or tools? Can reviewers use the scores to set aside the least promising outputs for closer inspection? When two decompilers recover the same function, can the scores help a reviewer choose between them?",
            f"On Ghidra outputs, the {s['model_lower']} achieved a ROC-AUC of {s['ghidra_dev_auc']} for held-out development functions, {s['ghidra_sem_auc']} for development outputs that compiled, and {s['ghidra_final_auc']} for the clean final set. Pooling both tools gave a development ROC-AUC of {s['dev_auc']}. To understand what the model picks up, we distinguish missing outputs and failures of the original from candidates that fail to compile or fail during execution.",
        ]),
        ("Background", [
            (SUB, "2.1 What a compiler discards"),
            "A compiler preserves a program's behavior as it translates source code into machine instructions. In the process, it discards or leaves implicit much of what people use to read code, including comments, names, types, and the structure of loops and if statements. Two build choices affect what survives. At -O0, GCC translates individual statements fairly directly into instructions. At -O3, it inlines calls, reorders operations, unrolls and vectorizes loops, and removes computations whose results go unused [1]. Independently of optimization, a binary can retain a symbol table that names each function. The strip tool removes that table [2]. We call the original and stripped copies symbol twins because their instruction bytes are identical.",
            (SUB, "2.2 What a decompiler does"),
            "To reconstruct C, a decompiler disassembles the bytes into instructions and arranges them in a control-flow graph. It infers variables and their types from the way the program uses registers and memory, then turns jumps into if, while, and switch statements [3, 4, 5]. The resulting C is one possible reconstruction of the source. We studied two widely used open-source tools. The U.S. National Security Agency released Ghidra as a reverse engineering framework [6]. RetDec, originally developed by Avast, first translates machine code into the LLVM intermediate representation and then decompiles that representation [7].",
            "Consider a function that adds two unsigned 16-bit values and returns an unsigned 16-bit sum. If the decompiler infers a 32-bit int for both parameters and the result, the recovered code looks natural, compiles, and agrees with the original on small inputs. The difference appears at 65,535 + 1. The recovered function returns 65,536 where the original returns 0. We devised this example, but Dramko et al. document similar errors in real programs, including changes to types and expressions [18]. Such errors can escape a reader's notice. They explain both why we run the code to assign labels and why a reviewer might want a score that flags risky outputs.",
            (SUB, "2.3 Why people decompile, and how decompilers are misused"),
            "Security analysts decompile malware to understand what it does and how to detect it. Auditors examine closed-source or third-party binaries for vulnerabilities before deployment. Engineers use decompilers to maintain legacy systems whose source code is lost, and developers study file formats and protocols to make their own programs work with existing ones. In observational studies, reverse engineers scanned many functions before choosing a few to examine in depth [8, 9]. A ranking could help them make that choice.",
            "These uses raise legal and ethical questions because the same tools also lend themselves to misuse. An attacker can study a program's logic to disable license checks or copy protection, copy a proprietary algorithm, develop cheats for online games, or exploit a vulnerability. Some attackers repackage popular mobile apps with advertising or malicious code and publish them again. Zhou et al. developed a detector for these repackaged apps in third-party Android marketplaces [10]. Legal exceptions for reverse engineering have a narrow scope. In the United States, 17 U.S.C. §1201(f) permits circumvention of a technical protection measure for the sole purpose of achieving interoperability with an independently created program [11]. The EU Software Directive permits decompilation without the rightholder's permission only when indispensable for interoperability and prohibits using the results to build a substantially similar program [12]. Samuelson and Scotchmer examine how courts and statutes balance these interests [13]. Vendors also use obfuscation and tamper-proofing to make recovered code harder to use [14].",
            "We limited the study to open-source functions that ExeBench distributes with their license information [15, 16]. We decompiled no proprietary programs. We supplied both tools with each function's entry address, and the model ranks only the outputs they produce. It bypasses no protections. We expect analysts and maintainers who review large amounts of recovered code to benefit most from a better ranking. The same time savings would also be available to attackers, so the score shares the dual-use risks of the tools themselves.",
        ]),
        ("Related work", [
            "For decades, researchers have worked on how to recover readable C while preserving behavior. Cifuentes and Gough separated the machine-specific front end of a decompiler from machine-independent analysis and a C back end [3]. Later tools broadly follow that design. Schwartz et al. developed a way to structure control flow while preserving program semantics. They evaluated Phoenix, their decompiler, in part by checking whether its output still passed tests after recompilation [4]. Yakdan et al. showed how to eliminate goto statements altogether, making the result easier to read [5]. We take the decompiler as given and ask how much a reviewer can trust an individual output.",
            "Liu and Wang compiled the original C, decompiled the binaries, and compared the behavior of the recompiled output with the original [17]. Dramko et al. cataloged the defects that can arise in recovered C [18]. Both studies help explain why we distinguish readability, compilation, and behavior on tests. Cluttered code can pass every test, while a seemingly clear expression can quietly change an operation. ExeBench lets us make these comparisons at scale because it supplies C functions along with their build dependencies and observed input and output pairs [15].",
            "Most applications of machine learning to decompilation aim to improve the code a tool produces. DIRE predicts meaningful variable names [19]. Tan et al. trained LLM4Decompile both to generate C from disassembly and to refine the output of conventional decompilers [20]. DecompileBench compares conventional and learned tools using recovered functions, execution checks, and human judgments [21]. In a study of five commercial language models, Pelayo-Benedet, Borgolte, and Rodríguez compared different program representations [22]. Higher compilation rates did not always translate into better execution results. Their finding that features related to Halstead complexity helped explain difficulty led us to measure how the code uses operators and operands.",
            "Even a tool that wins most comparisons can consistently lose on a small set of functions. To see how much that matters, we compare both tools on each function under the same build setting. The gain a perfect selector could achieve over the better fixed tool gives us an upper bound on what a router could gain. Choosing between tools also requires comparable probabilities. As Niculescu-Mizil and Caruana showed, models that rank examples equally well can assign very different probabilities [23]. A ranking suffices to prioritize tests within a tool. We calibrate the scores so we can also compare them across tools.",
            "The studies we reviewed measure how often decompilers succeed or explore ways to improve that rate. We found no study that predicts before testing whether an individual output will pass. That is the decision a reviewer faces when testing every function would cost too much.",
        ]),
        ("Methods", [
            "For each function, we compiled the source, decompiled the binary, then recompiled and tested the recovered C (Figure 1). The model predicts the outcome using only information available before testing.",
            (FIGURE, "pipeline"),
            (SUB, "4.1 Data"),
            f"ExeBench v1.01 is available from the project's public GitHub repository [15, 16]. Many open-source functions cannot compile in isolation, so ExeBench supplies their build dependencies. We used test_real for development and reserved valid_real for the final evaluation. File paths identified repositories, and hashes of normalized function bodies grouped exact duplicates. We removed {s['overlap']:,} final records that shared a repository or body hash with a development record. Table A1 lists the record and supported interface counts for each split.",
            "We built position-independent shared objects with GCC on x86-64 Linux. To keep the target function in the binary, we removed static and inline from its definition. We retained its dependency block and disabled the stack protector. After recording the target's address and size, we stripped a copy of the binary and verified that the .text sections matched byte for byte. We also checked that neither symbol table in the stripped copy named the target. Both tools received the same entry address, so even for stripped binaries the function boundary was known. Identical instructions let us reuse the original binary's assembly features for its twin. We extracted C features separately because a decompiler can produce different C for the two copies.",
            (SUB, "4.2 Labels"),
            "The test harness reads the declared signature, the typed input and output fields, and the shapes of all ten cases. It supports fixed-width integers, booleans, 32- and 64-bit floats, strings, and fixed-size arrays. For a scalar pointer, the harness passes the address of a typed value. It preserves declared array lengths and allocates enough writable space for each input string and its terminator. We set aside functions with globals or unsupported types such as structs. Each test case runs in a separate process.",
            "For the reference run, we called the original function at the optimization level of its build. We compiled all recovered programs at -O0. A wrapper we generate for each candidate, the adapter, converts ExeBench arguments to the types in the recovered signature. Before invoking GCC, it checks that the signatures agree on the number of arguments and on whether the function returns a value. Either discrepancy causes a rejection. For the raw label, the adapter uses the tool's own type definitions. The shimmed variant adds a header that supplies known widths for some Ghidra type names.",
            "We allowed five seconds of wall-clock time per test. We compared integers, strings, and booleans exactly and checked arrays element by element. We used a relative tolerance of 1e-5 for Float32. For Float64 we used a relative tolerance of 1e-9 and an absolute tolerance of 1e-12. If the original disagreed with ExeBench, we lacked a stable reference and excluded the function. We labeled an output only if the original passed all ten cases and the tool produced a candidate. Any adapter, compilation, or test failure gave it a raw label of zero. Under this strict rule, an incompatible signature counts as a failure at the tested interface.",
            f"In all, we planned {s['matrix']:,} combinations of tools and builds and verified {s['twins']:,} binary pairs. Section 5.1 accounts for the {s['reference_bad']:,} exclusions at the reference check.",
            (SUB, "4.3 Features and models"),
            f"Our {s['feature_count']} predictors come from GNU objdump, a tree-sitter parse of the recovered C [24], and the build settings. From the disassembly we measured the size and shape of the control-flow graph and counted instructions such as jumps, calls, arithmetic operations, and memory moves. In the recovered C we counted tokens, casts, dereferences, warnings, and placeholders the tools left behind. Halstead measures describe the variety and frequency of operators and operands. Ratios tell us how common each pattern is within a function. We could compute every feature before running the recovered code.",
            "We compared four families of supervised models in scikit-learn [25]. L2 logistic regression gave us an interpretable linear baseline. If it matched the other models, feature interactions would add little. An RBF support vector classifier can fit smooth nonlinear boundaries in standardized feature space. A random forest averages decision trees and can capture interactions, such as frequent casts at -O3, even when counts are skewed. Histogram gradient boosting often works well on tabular data and fits each new tree to correct earlier errors. We filled missing values with the training median because it resists the influence of skewed counts. We standardized features for logistic regression and the SVM because scale affects the penalty and kernel, respectively. Trees split on thresholds and need no rescaling. We used equal class weights and selected hyperparameters for each estimator in three inner folds.",
            "We grouped the five shared development folds by body hash to keep every version of a function together across tools, optimization levels, and symbol settings. In a second evaluation we held out entire repositories with at least five records and removed duplicate bodies from training. We report both pooled performance and the mean across repositories with both outcomes. To isolate failures during execution, we also refit on outputs that compiled. We chose the model by development average precision, fit it on development, and scored the clean final set once. The majority baseline ties all outputs. Each of three logistic baselines uses a single predictor, either optimization level, instruction count, or tool identity. Paired comparisons share the same 1,000 repository bootstrap draws.",
            "ROC-AUC measures how often a randomly chosen pass outranks a randomly chosen failure, with half credit for a tie. Average precision (AP) measures how closely passes cluster near the top of the ranking. Both use raw scores. We used calibrated probabilities for the classification cutoff, Brier score, and expected calibration error (ECE). The Brier score is the mean squared error of the predicted probabilities. ECE compares mean predicted probability with observed pass rate in ten bins, weighting each bin by its size. We fit a non-decreasing step function to the inner-fold predictions to map scores to pass rates (isotonic calibration). When the scores or class counts gave too little support for that fit, we used a sigmoid.",
            "Within each setting, we ranked outputs by calibrated pass probability and evaluated the top 50%, 70%, and 90%. We express gains in percentage points (pp). To choose between tools, the router fits a model for each tool using aligned function folds. It switches to RetDec when the predicted advantage exceeds a margin learned in training. We compared it with each fixed tool, the tool with the higher training pass rate, and an oracle that always selects a passing output if one exists. The oracle sets the upper bound.",
            (SUB, "4.4 Code overview"),
            f"We run the pipeline with make. The label/ scripts build binaries, run Ghidra and RetDec, and test the outputs. The features/ scripts extract {s['feature_count']} predictors. We fit the four model families and baselines and evaluate calibration, coverage, and routing in models/. The reporting/ scripts produce the figures and deliverables. We keep the tables cited here in evidence/ so that make reproduce can refit the models without running the decompilers again. We used NumPy, SciPy, pandas, Matplotlib, and ReportLab [26-30]. The Dockerfile pins tool versions by SHA-256, and every pull request runs the unit tests.",
        ]),
        ("Discussion and conclusion", [
            "When a reviewer knows the original calling interface, the score can help prioritize tests. Even among Ghidra outputs that compile, it distinguishes likely passes from likely failures. RetDec's low pass rate under the strict rule reflects how often the adapter rejects its signatures, particularly when RetDec infers a return value for a void function. Removing these rejections makes little difference to the pooled ranking.",
            "Counting every interface difference as a failure makes errors easy to identify but penalizes RetDec. Section 5.5 shows what changes when we relax the return rule. Supplying the entry address also makes our results on stripped binaries optimistic because the tools never have to recover function boundaries themselves. Ten tests can miss rare failures, and we studied only x86-64 shared objects built with GCC. The selected model ranks outputs well, but even with permutation importance and ablations, its predictions are harder to explain than those of logistic regression.",
            limitations(s),
            "Most failures occurred at the interface or compilation stage, before a single test ran. For a reviewer, the harder question is what to do with code that compiles. The score still helped rank those outputs. It offered less help in choosing a tool because RetDec seldom passed when Ghidra failed. With limited time, a reviewer can use the ranking to decide which functions to test first.",
            "With another six to twelve months, we would extend the study to Clang, ARM, and binaries whose entry addresses the tools must recover. We would test more inputs per function, for example through fuzzing, to make a pass more informative. We would also evaluate learned decompilers alongside Ghidra and RetDec and package the model as a Ghidra script that flags risky functions. In a blinded study, we would compare readers' ratings of naming, types, control flow, and trust with the test outcomes and model scores.",
        ]),
        ("Reflection", [
            "The hardest part was getting the original functions to reproduce the supplied examples. In the unfiltered round trip, even the driver could cause a disagreement. We reviewed a sample and found strings with too little writable space, mismatched array sizes, and pointer relationships the driver could not represent. Some cases still have no clear explanation. If we started over, we would first check the driver against small, independently reviewed examples with different buffer sizes and shared pointers. We would then sample original functions across return types before running the full set.",
            "We would also decide earlier which interface differences matter. The strict rule exposed signature errors, yet a void caller would simply discard an extra return value. Allowing that behavior recovered many RetDec passes and gave the router more room to improve. Keeping the function folds fixed let us compare both rules on the same pairs. Next time we would plan that comparison from the outset.",
            "Two choices made the results easier to check. Freezing each run's cohort and keeping the results in evidence/ let us rebuild every table and figure without rerunning the decompilers. Recording the reason for each failure made the strict labels easy to audit. We could see early on that interface rejections accounted for most of RetDec's failures.",
            "Getting Ghidra to run at scale took some tuning of batch sizes and Java worker limits. One probe processed all 72 binaries successfully in 136 seconds, with peak resident memory of about 1.37 GiB for a single process. We capped the number of workers for the full run. Repeating the labeling gave the same result for nearly all sampled outputs. Next time we would profile a full batch sooner and record peak memory across workers so another team could size the run for its own machine.",
        ]),
    ]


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
        f"Across the eight development settings, {s['compile_fails']:,} of {failures:,} failures "
        f"({s['compile_fails']/max(1, failures):.1%}) occurred at the compilation stage. The remaining "
        f"{s['execution_fails']:,} occurred during execution. We compared models in the {s['headline_cells']} "
        "settings where pass rates fell between 10% and 90%. Both RetDec -O3 settings fell below 10%, but we "
        "included them in Figure 2 and the routing experiment. Table A2 reports counts and Wilson intervals by "
        "setting.",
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
        "tests. With so many passes, average precision can stay high even if the model misses many failures. A "
        "reviewer who already knows the code compiles still needs to decide what to test first. ROC-AUC tells us "
        "how often the model ranks a pass above a crash or an output mismatch in that subset.",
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
    sections += [("Discrimination and failure examples", by_tool[:4] + case_notes(s)),
                 ("Calibration and acceptance", acceptance[:2]), ("Tool choice and return sensitivity", routing)]
    notes += [("B.3 Instruction-group permutation", by_tool[4:]),
              ("B.4 Label sensitivity and symbol twins", acceptance[2:])]
    return sections, [(title, paragraphs) for title, paragraphs in notes if paragraphs]


def analysis_pages(s):
    return analysis(s)[0]


def appendix_notes(s):
    return analysis(s)[1]
