# Predicting When Decompilers Fail

Course project for SI 670 Applied Machine Learning (Fall 2026), Team MAN:
Yifei Xu, Chenxi Jiang, Wentao He.

The project trains a function-level classifier that predicts, before any test
is run, whether a decompiler's C output for a function will recompile and pass
that function's tests. The calibrated probability is then used to choose
between two decompilers, Ghidra and RetDec. The project does not train a
decompiler.

Real binaries come without tests, so an analyst cannot tell which decompiled
functions to trust. ExeBench provides real-world C functions that do have
tests. The predictor is trained on them, using only information that is
available right after decompilation.

- Proposal: [SI670F26_project_proposal_MAN.pdf](SI670F26_project_proposal_MAN.pdf) (Word source next to it)
- Plan: [TODO.md](TODO.md) (research questions, label protocol, milestones M1-M9, risks)
- Pilot results: [feasibility/RESULTS.md](feasibility/RESULTS.md)

## Status

As of 2026-12-03:

- The proposal is final; it was revised after peer review.
- The feasibility pilot is complete.
- The milestone plan in `TODO.md` is being finalised.
- Implementation starts with milestone M1 (harness and label engine). No labels,
  features or models exist yet, so this repository contains no accuracy numbers.

## Method

**Unit of analysis.** Each row is a `(function, compilation setting, decompiler)`
triple. The compilation setting is the optimization level (O0 or O3) and
whether the binary is symbol-stripped. Ghidra decompiles every function.
RetDec decompiles a paired subset of 500 functions, which is the subset the
router is evaluated on.

**Data.** The data is ExeBench v1.01 (Armengol-Estapé et al., 2022):
`test_real` (2,134 functions) is used for development, and `valid_real`
(2,133) is held out for a single final test. Each function comes with its
dependencies, a typed interface and 10 input/output pairs.

**Label.** The label is computed mechanically, never by reading the code:

```
y = 1  iff  the decompiled body, put back into a fixed C harness, compiles
           and all 10 I/O pairs produce the expected output
           (floating-point values within a tolerance)
y = 0  on compile failure, timeout, crash or wrong output
```

- A `raw` label adds only the decompiler's own type definitions and a signature
  adapter to the decompiled body. It is the primary label.
- A `shimmed` label also applies a documented type shim.
- A (function, level) pair is excluded rather than labelled when:
  - its original source fails the same harness,
  - its interface is unsupported, or
  - the decompiler crashes.

The full rules are under "Label protocol" in `TODO.md`.

**Features.** There are roughly 55-70 features, all available without
compiling or running anything:

- instruction mix and control-flow size from the disassembly of our own binaries;
- decompiler artifacts in the C output (`goto`, casts, `undefined`/`unaff_`
  tokens, warnings);
- Halstead and cyclomatic complexity;
- setting metadata.

**Models and evaluation.**

- Models: L2 logistic regression, RBF SVM, random forest and histogram
  gradient boosting.
- Validation:
  - 5-fold cross-validation on `test_real`, grouped by function;
  - a repository-held-out check;
  - one final test on `valid_real`.
- Metrics: PR-AUC, ROC-AUC, F1, balanced accuracy, Brier score and ECE. AUC is
  also reported on the compilable subset alone.
- After the model comparison, the project calibrates the probabilities, plots
  a risk-coverage curve, and compares a Ghidra/RetDec router with an oracle.

## Pilot results

| Check | Result |
| --- | --- |
| ExeBench `test_real` | 2,134 records, exactly 10 I/O pairs each, no trivial pairs, 1,146 source repositories |
| Compilation | 48 of 50 sampled functions compile with `gcc -O0`; the 2 failures need `ncurses.h` and `sqlite3ext.h` |
| Ghidra 12.2 (headless) | all 5 binaries that built were decompiled (the 6th sample failed in gcc), about 15 s per binary |
| RetDec 5.0 | all 5 binaries decompiled; every whole-file output compiles |
| Label loop | the original, Ghidra and RetDec versions of `num2str` pass the same 3 I/O cases |
| Build risks | 609 targets are `static` or `inline` and must be rewritten to survive an O3 build; `gcc -s` does not hide exported names; 51 records fall outside the first-pass harness |

No negative label has been produced yet; producing one needs the general
harness. Details, logs and caveats are in `feasibility/RESULTS.md`.

## Requirements

- Windows with WSL2 Ubuntu 22.04. The Python scripts run on Windows and call
  `wsl -d Ubuntu-22.04 -- ...` for every compiler and decompiler step.
- Python 3.12 with the packages in `requirements.txt`.
- Inside WSL:
  - gcc 11.4 (`build-essential`), plus `libncurses-dev` and `libsqlite3-dev`;
  - the decompilers listed below.

| Tool | Default path in WSL | Override (Windows environment variable holding a WSL path) | Note |
| --- | --- | --- | --- |
| Ghidra 12.2 | `$HOME/tools/ghidra_12.2_PUBLIC` | `GHIDRA_HOME` | needs JDK 25, rejects JDK 21; `chmod +x` the native helpers under `os/linux_x86_64` after unzip |
| JDK 25 (Temurin) | `$HOME/tools/jdk-25.0.5+8` | `JAVA_HOME` | |
| RetDec 5.0 | `$HOME/tools/retdec5` | `RETDEC_HOME` (path to `bin/retdec-decompiler`) | extract the archive without stripping its top level, or `share/retdec` is lost |

The pilot machine had 18 cores and 7 GB of RAM in the WSL VM. The RAM, not the
core count, limits how many Ghidra workers can run at once.

## Usage

Run the pilot checks from the repository root. Each check writes a JSON file
to `feasibility/`.

```powershell
pip install -r requirements.txt
python feasibility/check_exebench.py      # dataset statistics, 50-function compile check -> results.json
python feasibility/check_ghidra.py        # build and decompile 6 samples with Ghidra -> ghidra.json, decompiled/
python feasibility/check_retdec.py        # same binaries with RetDec -> retdec.json, decompiled_retdec/
python feasibility/check_label_loop.py    # original vs Ghidra vs RetDec on num2str -> label_loop.json
python feasibility/check_build_risks.py   # linkage, stripping and interface statistics -> build_risks.json
```

The first run downloads ExeBench `test_real.tar.gz` (9.2 MB) into
`feasibility/data/`; it is not committed. `check_label_loop.py` uses a driver
written by hand for a single function. The general harness is milestone M1.

## Repository layout

```
.
├── README.md
├── TODO.md                                     plan: research questions, label protocol, milestones, risks
├── SI670F26_project_proposal_MAN.pdf / .docx   proposal (one page)
├── Final Project Requirements - FA26.pdf/.docx course handout
├── requirements.txt
├── archive/                                    superseded proposal draft
└── feasibility/                                pilot record
    ├── RESULTS.md                              every check, with numbers and caveats
    ├── check_*.py                              one script per check
    ├── ExportDecomp.java                       Ghidra post-script that dumps decompiled C
    ├── data/samples/*.c                        the 6 sampled ExeBench sources
    ├── decompiled/, decompiled_retdec/         raw decompiler output and logs
    └── *.json                                  output of each check
```

Code from M1 onward goes into new top-level folders (`label/`, `features/`,
`models/`, `runs/`, as named in `TODO.md`). `feasibility/` stays as the record
of the pilot.

## Team

| Member | Responsibility |
| --- | --- |
| Yifei Xu | compilation, decompilation, labels, test harness |
| Chenxi Jiang | feature extraction, models, cross-validation |
| Wentao He | calibration, router, readability study, figures |

All three write the report and the poster. Backups for each area are listed in
`TODO.md`.

## Contributing

- The GitHub repository is the source of truth. Local clones are workspaces,
  so pull before starting and push when a step is done.
- Make code changes on a short-lived branch and merge them into `main` through
  a pull request.
- Do not commit generated binaries, decompiled output, run logs or datasets;
  they belong on the team's shared drive. Commit the code that produces them
  and small summary files.
- When a measured number changes, update `TODO.md` §0 and the script that
  produces the number in the same commit.

## Data and licences

- ExeBench is distributed through Hugging Face (`jordiae/exebench`) under its
  own licence. Check it before redistributing any data or derived decompiled
  code.
- Ghidra (Apache 2.0) and RetDec (MIT) are used unmodified.
- The course handout is kept here only while the repository is private. Remove
  it before the repository is made public.

## References

- Armengol-Estapé et al. ExeBench: an ML-scale dataset of executable C
  functions. 2022.
- Tan et al. LLM4Decompile: decompiling binary code with large language models.
  2024.
- Gao et al. DecompileBench. 2025.
- Pelayo-Benedet et al. Does representation matter? 2026.

Full citations will be in the report.
