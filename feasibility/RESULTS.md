# Feasibility pilot results

We ran the pilot on 2026-10-31 in WSL2 with Ubuntu 22.04, GCC 11.4, 18 CPU
cores, and no GPU. We used Ghidra 12.2 headless with Temurin JDK 25.0.5,
RetDec 5.0, and scikit-learn 1.9.1. Run the same checks from the repository root.

```
python feasibility/check_exebench.py      # -> results.json
python feasibility/check_ghidra.py        # -> ghidra.json, decompiled/*.c
python feasibility/check_retdec.py        # -> retdec.json, decompiled_retdec/*.c
python feasibility/check_label_loop.py    # -> label_loop.json
python feasibility/check_build_risks.py   # -> build_risks.json
```

## ExeBench v1.01 development data (`test_real`)

`results.json` → `dataset_check`

| item | value |
| --- | --- |
| archive | 9,241,028 bytes (`test_real.tar.gz`) |
| records | 2,134 |
| I/O pairs per function | 10.0 (mean) |
| functions with trivial I/O | 0 |
| mean function length | 13.2 lines |
| prebuilt assembly variants | `real_gcc_x86` O0/Os/O3, `real_gcc_arm` O0/Os/O3, `angha_gcc_x86` O0/Os/O3, `angha_gcc_arm` O0/Os/O3 |

Each record exposes `func_def`, `real_deps`, `signature`, `real_io_pairs`,
`real_iospec`, `asm` (prebuilt assembly text per optimization level) and
`real_exe_wrapper`. On 2026-12-03 we corrected the wrapper count after
checking the actual field name. All 2,134 records provide a C++ wrapper that
requires `clib/synthesizer.h`, nlohmann/json, and an absolute `/tmp/...c`
include. Our harness uses the typed I/O pairs to build its own driver.

## Compiling the original functions

`results.json` → `compile_check`

- 50 sampled functions, `real_deps + func_def` compiled with `gcc -O0 -c`: **48/50 (96%)**.
- Failures are missing system headers only: `R90deg` needs `ncurses.h`,
  `memCheckReservedLock` needs `sqlite3ext.h`. Installing `libncurses-dev` and
  `libsqlite3-dev` removes both; exclusions are otherwise reported.

## Ghidra headless decompilation

`ghidra.json`, outputs in `decompiled/`

- We compiled five of the six sampled functions to `-O0` shared objects. The
  remaining function needed `ncurses.h`. Ghidra decompiled all five binaries that built.
- Each export contains the target and five GCC runtime or PLT stubs. Files
  ran from 1,014 to 1,289 bytes, and each binary took about 15 seconds.
- `ExportDecomp.java` writes the functions. The headless logs are in
  `decompiled/f*_ghidra.log`.

## Round-trip test on one function

`label_loop.json` — function `num2str` (record 0, source
`chris-se/dietlibc-packaging/libugly/asctime_r.c`)

1. Both decompiler outputs are parsed to recover the decompiled body: Ghidra's
   `decompiled/exebench_f0_num2str.c` via `/*FUNC` markers, RetDec's
   `decompiled_retdec/exebench_f0.c` via its function block (the `int64_t`
   signature is mapped back to the ExeBench `(char *, int)` interface).
2. The same three ExeBench I/O pairs are turned into a C `main` for the
   original (`real_deps + func_def`) and for each decompiled body.
3. Every variant is compiled with `gcc -O0` and executed.

| input | expected | original | Ghidra 12.2 | RetDec 5.0 |
| --- | --- | --- | --- | --- |
| `("ytclefy", 42)` | `42clefy` | ✓ | ✓ | ✓ |
| `("vejghmlev", 62)` | `62jghmlev` | ✓ | ✓ | ✓ |
| `("ofhhhubowiivwgrlspjtqbxyofo", 28)` | `28hhhubowiivwgrlspjtqbxyofo` | ✓ | ✓ | ✓ |

Both tools passed all three tests with the hand-written driver. The pilot
established that this driver could generate a passing label automatically
for one function. The full dataset was needed to measure failures.

## RetDec 5.0 decompilation

`retdec.json`, outputs in `decompiled_retdec/`

- Release `RetDec-v5.0-Linux-Release.tar.xz` (181 MB) unpacks to `bin/`, `lib/`,
  `share/retdec/`; **the archive must be extracted without stripping its top
  level**, otherwise the decompiler cannot find `share/retdec` and exits
  silently after initialisation.
- All 5 sample binaries decompile (2,201–2,849 bytes, 8 function prototypes
  each) and every whole-file output compiles with `gcc -O0 -c`.
- Note: RetDec's output is one translation unit per input binary with `int64_t`
  prototypes, whereas Ghidra emits per-function bodies wrapped in `/*FUNC`
  markers. Both shapes are handled by the label loop.

## Build and interface checks (2026-12-03)

`check_build_risks.py` → `build_risks.json`

Dataset facts (test_real):

| item | value |
| --- | --- |
| target linkage | 1,525 extern, 314 `static`, 203 `static inline`, 92 `inline` |
| interface | 33 records with struct / pointer-to-struct types, 29 with globals, 11 in both: 51 outside the first-pass harness; 8 more need `bool` only |
| floating point | 755 records (35%) have a `float32`/`float64` in their interface |
| duplicate bodies | 6 groups, 12 functions; 5 groups span repositories |

Toolchain facts (gcc 11.4, `-shared -fPIC`):

| build | O0 | O3 |
| --- | --- | --- |
| `static` target in `.symtab` | yes | **no — removed** |
| non-static `inline` target emitted | **no** | **no** |
| exported name after `gcc -s` | still in `.dynsym` | still in `.dynsym` |
| `-fvisibility=hidden`, then `strip --strip-all` on a copy | kept; no name in either symbol table; `.text` identical to the unstripped build | same |

Consequences for the plan (now in `TODO.md`, "Label protocol"): remove
`static`/`inline` from the target header before building, build with
`-fvisibility=hidden -fno-stack-protector`, and make the stripped variant by
stripping a copy. The WSL host has 18 cores and 7 GB RAM, which limits how many
Ghidra JVMs can run at once.

## Artifacts

| path | content |
| --- | --- |
| `check_exebench.py` / `results.json` | dataset statistics + 50-function compile check |
| `check_ghidra.py` / `ghidra.json` | build + decompile 6 samples with Ghidra, copy output here |
| `ExportDecomp.java` | Ghidra post-script that dumps decompiled C per function |
| `check_retdec.py` / `retdec.json` | decompile the same binaries with RetDec, compile the output |
| `check_label_loop.py` / `label_loop.json` | recompile + I/O comparison for original and both decompilers |
| `check_build_risks.py` / `build_risks.json` | linkage, interface and duplicate statistics; symbol survival under O0/O3, `-s` and hidden visibility |
| `decompiled/*.c`, `decompiled/*.log` | raw Ghidra output and headless logs |
| `decompiled_retdec/*.c`, `decompiled_retdec/*.log` | raw RetDec output and logs |
| `data/test_real.tar.gz`, `data/samples/*.c` | cached dataset and the 6 sampled sources |

## What this pilot covered

The pilot used a driver written for `num2str` at `-O0`. It preceded the
general harness, stripped and optimized runs, and model training. The
[full experiment results](../evidence/README.md) cover those later stages.
