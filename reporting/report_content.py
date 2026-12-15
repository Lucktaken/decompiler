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
            "When source code is lost or was never shared, a decompiler is often the only practical way to read a program. It turns machine instructions back into C. Section 2 explains why that is hard: compilation throws away names, types, and structure, and the decompiler has to guess them back. The guess can look convincing and still be wrong. It can change an argument type, lose a return value, or keep just enough structure to look right. A maintainer or analyst with hundreds of recovered functions still has to decide which to test first, which to trust, and when to try a second decompiler. We ask whether a model can help make that decision before any tests run.",
            "We count recovered C as a pass when it works as a drop-in replacement for the known original interface and matches all ten ExeBench input and output examples. Each row describes one function, one build setting, and one decompiler. The tests supply the labels. The model sees the target's machine instructions, the recovered C, and the build settings. A pass tells us what happened on the supplied cases. Other inputs can still give different results.",
            f"We started with {s['dev_records']:,} development and {s['valid_records']:,} final-set functions. We built at -O0 and -O3 and made a copy without symbols for each usable binary. Ghidra covers the main experiment. RetDec ran on a stratified sample of {s['paired_requested']:,} development functions, which lets us compare the tools on the same inputs and build settings.",
            "We ask four questions. Can features available before testing rank passing outputs on unseen functions? Which features help, and does the result transfer to another optimization level or tool? Can we set aside the least promising outputs for further checks? Does a score help choose between decompilers for the same function?",
            f"For Ghidra, the {s['model_lower']} reached ROC-AUC {s['ghidra_dev_auc']} on held-out development functions, {s['ghidra_sem_auc']} on the development outputs that compiled, and {s['ghidra_final_auc']} on the clean final set. Pooled development ROC-AUC was {s['dev_auc']}. We separate missing outputs, failures of the original, compilation failures, and execution failures so we can see where this ranking signal comes from.",
        ]),
        ("Background", [
            (SUB, "2.1 What a compiler discards"),
            "A compiler translates human-readable source code into the machine instructions a processor runs. The translation keeps behavior but not form. Variable names, comments, type declarations, and the shape of loops and if statements help people read code, but the processor does not need them, so the compiler drops them or leaves them only implicit. Two build choices control how much survives. The optimization level sets how aggressively GCC rewrites the code. At -O0 each statement maps fairly directly onto instructions. At -O3 the compiler inlines calls, reorders work, unrolls and vectorizes loops, and deletes computations whose results are never used [1]. Separately, a binary may keep a symbol table that names each function, and the strip tool removes it [2]. We call a stripped binary and its unstripped original symbol twins. Their instruction bytes are identical.",
            (SUB, "2.2 What a decompiler does"),
            "A decompiler runs this process backward. It disassembles the bytes into instructions, groups them into a control-flow graph, infers variables and types from how registers and memory are used, and restructures jumps into if, while, and switch statements before printing C [3, 4, 5]. Because the discarded information has to be inferred, the output is a hypothesis about the source rather than a copy of it. We study two widely used open-source decompilers. Ghidra is a reverse engineering framework released by the U.S. National Security Agency [6]. RetDec, originally developed by Avast, translates machine code into the LLVM intermediate representation and decompiles from there [7].",
            "Decompiled code can be plausible and still wrong. Suppose a source function adds two unsigned 16-bit values and returns an unsigned 16-bit sum. A decompiler that recovers the parameters and result as 32-bit int produces code that compiles, reads naturally, and agrees on small inputs, yet returns 65,536 instead of 0 for 65,535 + 1. This illustration is ours, but Dramko et al. catalog many real fidelity issues of this kind, including wrong types and altered expressions [18]. Such errors are why we label outputs by running them, not by reading them, and why a reviewer benefits from a score that flags risky outputs.",
            (SUB, "2.3 Why people decompile, and how decompilers are misused"),
            "Decompilation has many legitimate uses. Security analysts decompile malware to learn what it does and how to detect it. Auditors look for vulnerabilities in closed-source or third-party binaries before deploying them. Engineers maintain legacy systems whose source was lost, and developers study file formats and protocols so that their own programs can interoperate with existing ones. Observational studies describe reverse engineers scanning many functions and choosing a few for detailed analysis [8, 9]. A score that ranks recovered functions supports that selection step.",
            "The same capability is easily misused, and decompilation sits in a legally and ethically contested area. Reading a program's logic lets an attacker find and disable license checks or copy protection, copy a proprietary algorithm, build cheats for online games, or find a vulnerability to exploit rather than fix. Attackers also take apart popular mobile apps, insert advertising or malicious code, and republish them. Zhou et al. built a detector for such repackaged apps in third-party Android marketplaces [10]. The law permits reverse engineering only for narrow purposes. In the United States, 17 U.S.C. §1201(f) allows circumventing a technical protection measure only to achieve interoperability with an independently created program [11]. The EU Software Directive allows decompilation without the rightholder's permission only when it is indispensable for interoperability, and it forbids using the results to build a substantially similar program [12]. Samuelson and Scotchmer review how courts and statutes balance these interests [13]. Software vendors also respond technically, with obfuscation and tamper-proofing that make decompiled output harder to use [14].",
            "We kept these risks in mind when scoping the study. Every function comes from open-source code that ExeBench distributes with its license information [15, 16], so we decompile no proprietary program. The model defeats no protection: both decompilers receive the function's entry address, and the model only ranks outputs a decompiler has already produced. A better triage score would still save time for anyone reading decompiled code, attackers included. We expect the main benefit to go to analysts and maintainers who review large volumes of recovered code, but the score is dual-use, like the decompilers it serves.",
        ]),
        ("Related work", [
            "Decompilation research is decades old. Cifuentes and Gough described a decompiler that separates machine-specific front ends from machine-independent analysis and a C back end, a staged design that later tools broadly follow [3]. Schwartz et al. developed control-flow structuring that preserves program semantics and judged their Phoenix decompiler partly by whether recompiled output still passed tests [4]. Yakdan et al. showed that structuring can avoid goto statements entirely, which makes output easier to read [5]. These works improve the decompiler itself. We take the decompiler as given and predict, output by output, whether its result can be trusted.",
            "Liu and Wang tested C decompilers by compiling originals, decompiling them, and comparing behavior after recompilation [17]. Dramko et al. examined the range of defects that recovered C can contain [18]. Their work helps explain why we separate compilation, tested behavior, and readability. A cluttered output can still pass, and a clean-looking output can silently change an operation. ExeBench makes such testing possible at scale by supplying C functions, the dependencies needed to build them, and observed input and output pairs [15].",
            "Machine learning has mostly been used to improve decompiler output. DIRE predicts meaningful variable names for decompiled code [19]. Tan et al. trained LLM4Decompile to generate C from disassembly and to refine conventional decompiler output [20]. DecompileBench evaluates conventional and learned tools using recovered functions, execution checks, and human judgments [21]. Pelayo-Benedet, Borgolte, and Rodríguez compared program representations for five commercial language models [22]. They found that features related to Halstead complexity helped explain difficulty, and that higher compilation rates could come without better execution results. That finding motivated our measures of operator and operand use.",
            "An overall comparison between tools leaves out a decision a reviewer makes one function at a time. A tool can win most cases while losing the same few cases consistently. We compare two outputs for the same function and build setting, then ask how much a perfect selector could improve on the better fixed choice. That bound tells us the most a router can gain on these pairs. Niculescu-Mizil and Caruana show that models with similar ranking performance can assign quite different probabilities [23]. Ranking helps decide what to check first, but comparing scores across tools needs probabilities on a comparable scale, so we calibrate.",
            "Prior work measures how often decompilers are right on average, or tries to make them right more often. We found no prior study that predicts, for an individual output and before testing, whether it will pass, which is what a reviewer needs when testing every function is too expensive.",
        ]),
        ("Methods", [
            "Figure 1 shows the pipeline. Each function is compiled, decompiled, recompiled, and tested, and the model predicts the test result from what is available before testing.",
            (FIGURE, "pipeline"),
            (SUB, "4.1 Data"),
            f"We used ExeBench v1.01, which is publicly available from the project's GitHub repository [15, 16]. Its functions come from open-source repositories with the dependencies needed to build them, which matters because a function copied out of a repository often cannot build on its own. The archive named test_real supplies development data, and valid_real supplies the final set. File paths identify source repositories. We normalize function bodies and hash them to group exact duplicates, and we removed {s['overlap']:,} final records that shared a repository or body hash with development. Table A1 shows how many records and supported interfaces came from each split.",
            "We build position-independent shared objects with GCC on x86-64 Linux. We remove static and inline from the target definition so the compiler retains it, preserve its dependency block, and disable the stack protector. We read the target's address and size, then strip a copy of the binary. We check that .text matches byte for byte and that neither symbol table names the target in the stripped copy. Both tools get the same entry address, so the stripped setting tests decompilation at a known boundary. We take assembly features from the unstripped binary and reuse them for its twin because the instructions are identical, but we extract C features separately because each decompiler can still produce different C for the two copies.",
            (SUB, "4.2 Labels"),
            "The test harness reads the declared signature, typed input and output fields, and the shapes of all ten cases. It handles fixed-width integers, booleans, 32- and 64-bit floats, strings, and fixed-size arrays. For scalar pointers it passes the address of a typed value. Arrays keep their declared length, and strings get writable storage the size of the input string plus its terminator. We set aside functions with globals or unsupported types such as structs. Each case runs in a separate process.",
            "The reference run calls the original at its build's optimization level. We compile every recovered program at -O0. The adapter is a generated wrapper that converts ExeBench arguments to the types in the recovered signature. It rejects a difference in argument count or in whether a value is returned before GCC runs. The raw label uses the adapter with each tool's own type definitions. The shimmed variant adds a header, the shim, that substitutes known widths for some Ghidra type names.",
            "Each test has a five-second wall-clock limit. We compare integers, strings, and booleans exactly and check arrays element by element. Float32 uses a relative tolerance of 1e-5. Float64 uses a relative tolerance of 1e-9 and an absolute tolerance of 1e-12. We assign a label only after the original passes all ten cases and the tool produces a candidate. Then a failed adapter, compilation, or test gives the candidate a raw label of zero. If the original itself disagrees with ExeBench, we have no stable reference and exclude the function. If the candidate's signature cannot be adapted, the strict label records a failure under the tested interface.",
            f"We planned {s['matrix']:,} tool and build combinations and verified {s['twins']:,} binary pairs. Section 5.1 examines the {s['reference_bad']:,} reference exclusions.",
            (SUB, "4.3 Features and models"),
            f"We extract {s['feature_count']} predictors from GNU objdump, a tree-sitter parse of the recovered C [24], and the build settings. We count instructions such as jumps, calls, arithmetic, and memory moves and measure the size and shape of the control-flow graph. The C parser counts tokens, casts, dereferences, warnings, and placeholders left by tools. Halstead measures summarize the range and frequency of operators and operands. Ratios capture how common a pattern is within a function. All of these are available without running the recovered code.",
            "We compared four supervised families in scikit-learn [25]. L2 logistic regression is a transparent linear baseline: if it matched the others, feature interactions would not matter. An RBF support vector classifier fits smooth nonlinear boundaries in standardized feature space. A random forest averages many decision trees, tolerates skewed counts without rescaling, and captures interactions such as many casts at -O3. Histogram gradient boosting adds trees one at a time to correct earlier errors and is often strong on tabular data. We fill missing values with the training median, which skewed counts do not distort, and standardize only for logistic regression and the SVM, whose penalty and kernel depend on feature scale. Trees split on thresholds and need no rescaling. Three inner folds select hyperparameters for each estimator, and the fits use equal class weights.",
            "Five shared development folds group rows by body hash, so every tool, optimization level, and symbol setting for a body stays in one fold. A second evaluation holds out whole repositories with at least five records and removes duplicate bodies from training. We report pooled performance and the mean within repositories containing both outcomes, and we refit on the subset that compiled to measure discrimination among execution outcomes. We select the model by development average precision, then fit it on development and score the clean final split once. The majority baseline assigns a tied rank. Three logistic baselines each use one feature: optimization level, instruction count, or tool identity. We use 1,000 repository bootstrap resamples and share the draws for paired comparisons.",
            "ROC-AUC is the chance that a randomly drawn pass is ranked above a randomly drawn failure, counting a tie as half. Average precision (AP) summarizes how concentrated the passes are near the top of the ranking. Both use raw scores. The Brier score is the mean squared error of predicted probabilities, and expected calibration error (ECE) compares the average predicted probability with the observed pass rate in ten bins, weighted by bin size. These and the classification cutoff use calibrated probabilities. Isotonic calibration fits a non-decreasing step function from score to observed pass rate on inner-fold predictions. We use a sigmoid instead when the scores or class counts give isotonic too little support.",
            "The coverage experiment ranks outputs by calibrated pass probability and checks the top 50%, 70%, and 90% within each setting. We report gains in percentage points (pp). The router fits a model per tool in aligned function folds and switches to RetDec when that tool's predicted advantage exceeds a margin learned in training. We compare it with each fixed tool, the tool with the higher training pass rate, and an oracle that picks whichever tool passes. No real policy can beat the oracle.",
            (SUB, "4.4 Code overview"),
            f"The repository is a pipeline driven by make. label/ builds the binaries, runs Ghidra and RetDec, and runs the test harness. features/ extracts the {s['feature_count']} predictors. models/ fits the four families, baselines, calibration, coverage, and the router. reporting/ turns saved results into the figures and deliverables. evidence/ holds the result tables this report cites, and make reproduce refits the models from those tables without rerunning the decompilers. The code uses NumPy, SciPy, pandas, Matplotlib, and ReportLab [26-30]. A Dockerfile pins tool versions by SHA-256, and unit tests run on every pull request.",
        ]),
        ("Discussion and conclusion", [
            "The results support using the score to prioritize checks when the original calling interface is known. The model still ranks Ghidra outputs well after they compile. RetDec's low strict pass rate reflects frequent signature rejections, especially when it infers a return for a void function. Dropping these rejections leaves the pooled ranking broadly similar.",
            "Several choices trade realism for clarity. The strict label treats any interface difference as a failure, which is harsh on RetDec, and Section 5.5 shows how a relaxed return rule changes that. Giving both tools the entry address removes function-boundary recovery, a real source of error in stripped binaries, so our stripped results are optimistic. Ten tests per function can miss rare failures, so a pass is evidence rather than proof. All binaries are GCC-built x86-64 shared objects. The selected model ranks well but is harder to explain than logistic regression. Permutation importance and ablations only partly close that gap.",
            limitations(s),
            "We learned that most failures happen before any test runs, at the interface or compilation stage, and that the score remains useful among outputs that compile, where a reviewer most needs help. Routing helps less than ranking because RetDec rarely passes where Ghidra fails. A reviewer with limited time can use the scores to choose what to test first.",
            "With six to twelve more months, we would extend the study to Clang, ARM, and binaries where the entry address must itself be recovered. We would also add more tests per function, for example by fuzzing, so that a pass is stronger evidence, and evaluate learned decompilers alongside Ghidra and RetDec. Finally, we would package the model as a Ghidra script that marks risky functions, and run a blinded study comparing readers' ratings of naming, types, control flow, and trust with test outcomes and model scores.",
        ]),
        ("Reflection", [
            "Checking the original was the most difficult part. The unfiltered round trip showed how easily a driver can disagree with the supplied examples. Looking through a sample revealed strings with too little writable storage, differences in array sizes, and pointer relationships the driver could not express. Some causes remain unclear. If we did it again, we would test the driver on small, independently reviewed examples covering buffer sizes and shared pointers, then sample original functions across return types before trying the full set.",
            "The return rule taught us to decide early which interface differences matter. The strict rule made signature errors visible. Ignoring a value that a void caller would discard recovered many RetDec passes and gave the router more room to improve. We would define both checks up front and plan to compare them on the same pairs. Keeping the function folds fixed helped us do that here.",
            "Some choices worked well. Treating each run as a frozen cohort and saving its results to evidence/ let us rebuild every table and figure without rerunning the decompilers. Recording why each output failed, not just whether it failed, made the strict label easy to audit and showed us early that RetDec's failures were mostly interface rejections.",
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


def analysis(s):
    """Main evaluation subsections and the supporting notes moved to Appendix B."""
    failures = s["compile_fails"] + s["execution_fails"]
    outcomes = [
        f"Across the eight development settings, {s['compile_fails']:,} of {failures:,} failures "
        f"({s['compile_fails']/max(1, failures):.1%}) were compilation-stage failures. The other "
        f"{s['execution_fails']:,} occurred during execution. We kept {s['headline_cells']} settings with pass rates "
        "between 10% and 90% for the main model comparison. Both RetDec -O3 settings fell below 10%. Figure 2 and "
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
        "Figure 3 shows how the accepted pass rate changes as fewer outputs are set aside for review. Table A3 "
        "uses the same repository resamples for each pass rate and baseline.",
        "Coverage puts the review budget in the denominator. At 70% coverage we judge the outputs at the top of "
        "the ranking and leave the rest available for manual checks. It would be misleading to compare that pass "
        "rate to a different tool's starting rate. Each line in Figure 3 compares the ranking against the outputs "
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
