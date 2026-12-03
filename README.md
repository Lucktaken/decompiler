# Decompiler Reliability Prediction

Course project (SI 670 Applied Machine Learning, Fall 2026). This repository
contains the one-page proposal and the feasibility checks that back it up.

Current proposal: [Team MAN (.docx)](SI670F26_project_proposal_MAN.docx).

The project does **not** train a decompiler. It trains a function-level
classifier that predicts, *before any validation is run*, whether a decompiler's
output is functionally correct, and turns that calibrated probability into a
routing decision between two decompilers.

## Repository layout

```
.
├── SI670F26_project_proposal_MAN.docx / .pdf        current Team MAN proposal (1 page, Helvetica)
├── TODO.md                                          milestone plan with acceptance criteria
├── Final Project Requirements - FA26.pdf / .docx    course handout
├── archive/                                         superseded proposal draft (TeamName)
└── feasibility/
    ├── RESULTS.md               every check, with numbers and caveats
    ├── check_exebench.py        dataset statistics + 50-function compile check
    ├── check_ghidra.py          build + decompile 6 samples with Ghidra 12.2
    ├── check_retdec.py          decompile the same samples with RetDec 5.0
    ├── check_label_loop.py      recompile + run I/O cases: original vs decompiled
    ├── ExportDecomp.java        Ghidra post-script that dumps decompiled C
    ├── data/samples/*.c         the 6 sampled ExeBench sources
    ├── decompiled/              Ghidra output + headless logs
    ├── decompiled_retdec/       RetDec output + logs
    └── results.json, ghidra.json, retdec.json, label_loop.json
```

## Idea

The unit of analysis is a tuple `(function, optimization level, compiler,
decompiler)`. Its label is defined mechanically:

```
y = 1  iff  the decompiled body compiles after being plugged back in
           and every I/O test case produces the same output as the original
```

Model inputs are roughly 55 pre-validation features: control flow and size,
instruction mix, decompiler artifacts (`goto`/label counts, `undefined` types,
`unaff_` variables, casts, warnings), and metadata. The label is obtained by
recompiling and running, never by reading the code.

## Results at a glance

| Check | Result |
| --- | --- |
| ExeBench v1.01 `test_real` | 2,134 records, 10.0 I/O pairs per function, 0 trivial pairs, mean 13.2 lines |
| Compilation | 48 / 50 sampled functions compile with `gcc -O0` (2 failures are missing `ncurses.h` and `sqlite3ext.h`) |
| Ghidra 12.2 headless | 5 / 6 sample binaries decompiled (1,014-1,289 bytes each) |
| RetDec 5.0 | 5 / 5 decompiled, every whole-file output compiles |
| Label loop | original, Ghidra and RetDec versions of `num2str` all pass the same 3 I/O cases |

Details and logs: [feasibility/RESULTS.md](feasibility/RESULTS.md).

## Reproducing the checks

Environment used: Windows with WSL2 Ubuntu 22.04, `gcc` 11.4, 18 CPU cores, no
GPU. Python needs `zstandard` (the dataset is `.jsonl.zst` inside a `.tar.gz`).

External tools, expected at the paths below (override with environment
variables `GHIDRA_HOME`, `JAVA_HOME`, `RETDEC_HOME`):

| Tool | Path | Notes |
| --- | --- | --- |
| Ghidra 12.2 | `$HOME/tools/ghidra_12.2_PUBLIC` | requires JDK 25 (`$HOME/tools/jdk-25.0.5+8`); JDK 21 is rejected |
| RetDec v5.0 | `$HOME/tools/retdec5` | extract the release archive **without** stripping its top level, otherwise `share/retdec` is lost and the decompiler exits silently |

```bash
python feasibility/check_exebench.py      # -> results.json
python feasibility/check_ghidra.py        # -> ghidra.json,   decompiled/*.c
python feasibility/check_retdec.py        # -> retdec.json,   decompiled_retdec/*.c
python feasibility/check_label_loop.py    # -> label_loop.json
```

`test_real.tar.gz` (9.2 MB) is downloaded on first use and is intentionally not
committed.

## Status

Verified: dataset access, the compile/label pipeline, headless decompilation
with two tools, and a closed label loop for one function.

Not done yet: the loop has only been run at `-O0` on one function (no negative
labels yet), feature extraction is specified but not implemented, and no model
has been trained - so there are no accuracy numbers in this repository.
