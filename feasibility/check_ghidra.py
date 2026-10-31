"""Reproduce the Ghidra decompilation check on ExeBench samples.

Builds the first N compilable ExeBench functions into shared objects with gcc
(inside WSL), decompiles each with Ghidra headless using ExportDecomp.java, and
copies the generated C plus the run log into feasibility/decompiled/.

Usage:  python feasibility/check_ghidra.py [N]
Requires WSL2 with gcc and a Ghidra install (env GHIDRA_HOME / JAVA_HOME, with
defaults pointing at $HOME/tools/ghidra_12.2_PUBLIC and $HOME/tools/jdk-25.0.5+8).
Writes feasibility/ghidra.json.
"""

import io
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import zstandard

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ARCHIVE = DATA / "test_real.tar.gz"
URL = "https://huggingface.co/datasets/jordiae/exebench/resolve/main/test_real.tar.gz"
MEMBER = "real_test/data_0_time1678114487_default.jsonl.zst"
DECOMP = ROOT / "decompiled"
WSL = ["wsl", "-d", "Ubuntu-22.04", "--", "bash", "-lc"]
WORK = "$HOME/exb_work"
GHIDRA = os.environ.get("GHIDRA_HOME", "$HOME/tools/ghidra_12.2_PUBLIC")
JAVA = os.environ.get("JAVA_HOME", "$HOME/tools/jdk-25.0.5+8")


def to_wsl_path(p):
    s = str(p).replace("\\", "/")
    if s[1:3] == ":/":
        return "/mnt/" + s[0].lower() + s[2:]
    return s


def load_records(n):
    import urllib.request

    DATA.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE.exists():
        urllib.request.urlretrieve(URL, ARCHIVE)
    archive = tarfile.open(ARCHIVE, "r:gz")
    handle = archive.extractfile(MEMBER)
    out = []
    with zstandard.ZstdDecompressor().stream_reader(handle) as reader:
        for line in io.TextIOWrapper(reader, encoding="utf-8"):
            rec = json.loads(line)["text"]
            out.append(rec)
            if len(out) >= n:
                break
    return out


def sh(cmd):
    return subprocess.run(WSL + [cmd], capture_output=True, text=True)


def build(records):
    DECOMP.mkdir(parents=True, exist_ok=True)
    src_dir = DATA / "samples"
    src_dir.mkdir(parents=True, exist_ok=True)
    built = []
    for i, rec in enumerate(records):
        src = (rec["real_deps"] or "") + "\n" + rec["func_def"] + "\n"
        local = src_dir / f"exebench_f{i}_{rec['fname']}.c"
        local.write_text(src, encoding="utf-8")
        cmd = (f"mkdir -p {WORK}/bins {WORK}/out {WORK}/proj && "
               f"gcc -O0 -shared -fPIC '{to_wsl_path(local)}' -o {WORK}/bins/f{i}.so")
        proc = sh(cmd)
        built.append({"index": i, "fname": rec["fname"], "path": rec["path"],
                      "source_file": str(local.relative_to(ROOT)),
                      "compiled": proc.returncode == 0,
                      "error": None if proc.returncode == 0 else proc.stderr.strip()[:200]})
    return built


def decompile(index, fname):
    out_c = f"{WORK}/out/f{index}.c"
    out_log = f"{WORK}/out/f{index}.log"
    script_dir = to_wsl_path(ROOT)
    ghidra = f"{GHIDRA}/support/analyzeHeadless"
    cmd = (
        f"export JAVA_HOME={JAVA}; "
        f"find {GHIDRA}/Ghidra {GHIDRA}/GPL -type f -path '*/os/linux_x86_64/*' "
        f"-exec chmod +x {{}} \\; 2>/dev/null; "
        f"DECOMP_OUT={out_c} {ghidra} {WORK}/proj p{index} "
        f"-import {WORK}/bins/f{index}.so -postScript ExportDecomp.java "
        f"-scriptPath {script_dir} -deleteProject > {out_log} 2>&1; "
        f"grep -c '/\\*FUNC' {out_c} 2>/dev/null; wc -c < {out_c} 2>/dev/null"
    )
    proc = sh(cmd)
    stats = proc.stdout.strip().splitlines()
    funcs = int(stats[0]) if stats and stats[0].isdigit() else 0
    size = int(stats[1]) if len(stats) > 1 and stats[1].isdigit() else 0
    target = DECOMP / f"exebench_f{index}_{fname}.c"
    log_target = DECOMP / f"f{index}_ghidra.log"
    if size:
        sh(f"cp {out_c} '{to_wsl_path(target)}' && cp {out_log} '{to_wsl_path(log_target)}'")
    return {"index": index, "fname": fname, "functions": funcs, "bytes": size,
            "decompiled_file": str(target.relative_to(ROOT)) if size else None,
            "log": str(log_target.relative_to(ROOT)) if size else None}


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    records = load_records(n)
    built = build(records)
    ok = [b for b in built if b["compiled"]]
    results = [decompile(b["index"], b["fname"]) for b in ok]
    report = {
        "ghidra": GHIDRA,
        "java_home": JAVA,
        "sampled": len(built),
        "built": built,
        "decompiled": results,
        "decompiled_ok": sum(1 for r in results if r["bytes"] > 0),
    }
    (ROOT / "ghidra.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("sampled", "decompiled_ok")}, indent=2))
    for r in results:
        print(r)


if __name__ == "__main__":
    main()
