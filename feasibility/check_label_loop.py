"""End-to-end label-loop check on one ExeBench function (num2str, record 0).

Steps: (1) take the Ghidra and RetDec output stored in decompiled/ and
decompiled_retdec/, (2) build a driver for the original function and for each
decompiled body, (3) compile and run all three under the same three I/O cases,
(4) compare against the expected outputs.

Usage: python feasibility/check_label_loop.py
Requires WSL2 + gcc; writes feasibility/label_loop.json. Run check_ghidra.py
and check_retdec.py first so that the decompiled outputs exist.
"""

import io
import json
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import zstandard

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ARCHIVE = DATA / "test_real.tar.gz"
URL = "https://huggingface.co/datasets/jordiae/exebench/resolve/main/test_real.tar.gz"
MEMBER = "real_test/data_0_time1678114487_default.jsonl.zst"
DECOMP = ROOT / "decompiled" / "exebench_f0_num2str.c"
RETDEC = ROOT / "decompiled_retdec" / "exebench_f0.c"
WSL = ["wsl", "-d", "Ubuntu-22.04", "--"]
FUNC = "num2str"
CASES = 3


def to_wsl_path(p):
    s = str(p).replace("\\", "/")
    if s[1:3] == ":/":
        return "/mnt/" + s[0].lower() + s[2:]
    return s


def load_record():
    DATA.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE.exists():
        urllib.request.urlretrieve(URL, ARCHIVE)
    archive = tarfile.open(ARCHIVE, "r:gz")
    handle = archive.extractfile(MEMBER)
    with zstandard.ZstdDecompressor().stream_reader(handle) as reader:
        for line in io.TextIOWrapper(reader, encoding="utf-8"):
            rec = json.loads(line)["text"]
            if rec["fname"] == FUNC:
                return rec
    raise RuntimeError("record not found")


def extract_function(path, name):
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip() == f"/*FUNC {name} */")
    end = next((i for i in range(start + 1, len(lines)) if "/*FUNC" in lines[i]), len(lines))
    return "\n".join(lines[start + 1:end]).strip()


def extract_retdec_function(path, name):
    """Pull one function out of RetDec's whole-binary output and adapt its
    signature to the ExeBench interface (char *, int)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines)
                 if l.startswith(("int", "void", "uint", "char", "float", "double"))
                 and f"{name}(" in l and l.rstrip().endswith("{"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == "}")
    body = lines[start:end + 1]
    body[0] = f"void {name}(char *a1, long a2) {{"
    return "\n".join(body)


def build(pairs, body):
    main = ["int main(void) {", "  char c[160];"]
    for p in pairs:
        text = p["input"]["c"]
        num = p["input"]["i"]
        main.append(f'  strcpy(c, "{text}"); {FUNC}(c, {num}); printf("%s\\n", c);')
    main.append("  return 0;\n}")
    return body + "\n\n" + "\n".join(main) + "\n"


def run(name, source):
    work = Path(tempfile.gettempdir()) / "si670_label_loop"
    work.mkdir(parents=True, exist_ok=True)
    src = work / f"{name}.c"
    src.write_text(source, encoding="utf-8")
    exe = f"/tmp/{name}"
    cmd = f"gcc -O0 -w '{to_wsl_path(src)}' -o {exe} && {exe}"
    proc = subprocess.run(WSL + ["bash", "-c", cmd], capture_output=True, text=True)
    if "error" in proc.stderr or "undefined reference" in proc.stderr:
        return None, proc.stderr.strip().splitlines()[:3]
    if proc.returncode != 0:
        return None, proc.stderr.strip().splitlines()[:3]
    return proc.stdout.strip().splitlines(), None


def main():
    rec = load_record()
    pairs = rec["real_io_pairs"][:CASES]
    expected = [p["output"]["c"] for p in pairs]
    orig_body = rec["real_deps"] + "\n" + rec["func_def"]
    ghidra_body = "#include <stdio.h>\n#include <string.h>\n" + extract_function(DECOMP, FUNC)
    retdec_body = ("#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\n"
                   + extract_retdec_function(RETDEC, FUNC))

    def variant(body, run_name):
        out, err = run(run_name, build(pairs, body))
        return {
            "output": out,
            "compile_error": err,
            "compiles": err is None,
            "matches_expected": out == expected,
            "label": int(out == expected),
        }

    report = {
        "function": FUNC,
        "source": rec["path"],
        "cases": [{"input": p["input"], "expected": e} for p, e in zip(pairs, expected)],
        "original": variant(orig_body, "orig_num2str"),
        "decompilers": {
            "ghidra_12.2": variant(ghidra_body, "dec_ghidra_num2str"),
            "retdec_5.0": variant(retdec_body, "dec_retdec_num2str"),
        },
    }
    (ROOT / "label_loop.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
