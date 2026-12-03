"""Run RetDec v5.0 on the same ExeBench sample binaries used for Ghidra.

Companion to check_ghidra.py: decompiles $HOME/exb_work/bins/f*.so with
RetDec, copies the C output into feasibility/decompiled_retdec/, and records
size, function count and whether the output compiles with gcc.

Usage:  python feasibility/check_retdec.py
Requires WSL2 and RetDec v5.0 unpacked in $HOME/tools/retdec5; env RETDEC_HOME
overrides the path to bin/retdec-decompiler.
Writes feasibility/retdec.json.
"""

import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "decompiled_retdec"
WSL = ["wsl", "-d", "Ubuntu-22.04", "--", "bash", "-lc"]
WORK = "$HOME/exb_work"
RETDEC = os.environ.get("RETDEC_HOME", "$HOME/tools/retdec5/bin/retdec-decompiler")
INDICES = [0, 1, 3, 4, 5]


def to_wsl_path(p):
    s = str(p).replace("\\", "/")
    if s[1:3] == ":/":
        return "/mnt/" + s[0].lower() + s[2:]
    return s


def sh(cmd):
    return subprocess.run(WSL + [cmd], capture_output=True, text=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    for i in INDICES:
        out_c = f"{WORK}/retdec/f{i}.c"
        log = f"{WORK}/retdec/f{i}.log"
        sh(f"mkdir -p {WORK}/retdec && chmod +x {RETDEC}")
        proc = sh(f"{RETDEC} -k {WORK}/bins/f{i}.so -o {out_c} > {log} 2>&1")
        target = OUT / f"exebench_f{i}.c"
        target.unlink(missing_ok=True)
        if proc.returncode == 0:
            sh(f"cp {out_c} '{to_wsl_path(target)}' && "
               f"cp {log} '{to_wsl_path(OUT / f'f{i}_retdec.log')}'")
        text = target.read_text(encoding="utf-8", errors="replace") if target.exists() else ""
        section = text.split("Function Prototypes", 1)[-1].split("Global Variables", 1)[0]
        protos = section.count(");")
        compiles, gcc_error = False, None
        if text:
            c = sh(f"gcc -O0 -w -c '{to_wsl_path(target)}' -o /tmp/retdec_f{i}.o")
            compiles = c.returncode == 0
            gcc_error = c.stderr.strip().splitlines()[:1] or None
        results.append({
            "index": i,
            "decompiled_file": str(target.relative_to(ROOT)) if text else None,
            "bytes": len(text),
            "function_prototypes": protos,
            "compiles_with_gcc": compiles,
            "gcc_error": gcc_error,
            "exit_code": proc.returncode,
        })
    report = {"retdec": RETDEC, "results": results,
              "ok": sum(1 for r in results if r["bytes"] > 0),
              "compiled": sum(1 for r in results if r["compiles_with_gcc"])}
    (ROOT / "retdec.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
