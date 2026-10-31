"""Reproduce the feasibility checks reported in the SI 670 proposal.

Usage:  python feasibility/check_exebench.py

Checks
  1. ExeBench test_real is downloadable and parses; report size, record count,
     I/O coverage and the prebuilt optimization levels.
  2. The first 50 functions compile with the local gcc (via WSL) when the
     dependency block is prepended.

Writes feasibility/results.json. Requires WSL2 with gcc; the dataset is cached
in feasibility/data/ on the first run.
"""

import io
import json
import os
import subprocess
import tarfile
import urllib.request
from datetime import date
from pathlib import Path

import zstandard

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ARCHIVE = DATA / "test_real.tar.gz"
URL = "https://huggingface.co/datasets/jordiae/exebench/resolve/main/test_real.tar.gz"
MEMBER = "real_test/data_0_time1678114487_default.jsonl.zst"
WSL_DISTRO = "Ubuntu-22.04"


def download():
    DATA.mkdir(parents=True, exist_ok=True)
    if ARCHIVE.exists():
        return ARCHIVE.stat().st_size
    urllib.request.urlretrieve(URL, ARCHIVE)
    return ARCHIVE.stat().st_size


def records():
    archive = tarfile.open(ARCHIVE, "r:gz")
    handle = archive.extractfile(MEMBER)
    with zstandard.ZstdDecompressor().stream_reader(handle) as reader:
        for line in io.TextIOWrapper(reader, encoding="utf-8"):
            yield json.loads(line)["text"]


def dataset_stats(size):
    count = pairs = trivial = 0
    levels = set()
    loc = []
    for rec in records():
        count += 1
        pairs += len(rec["real_io_pairs"] or [])
        trivial += int(bool(rec["real_io_pairs_are_trivial"]))
        loc.append(rec["func_def"].count("\n"))
        levels.update(rec["asm"].keys())
    return {
        "archive_bytes": size,
        "records": count,
        "io_pairs_per_function": round(pairs / count, 2),
        "trivial_io_functions": trivial,
        "mean_function_lines": round(sum(loc) / len(loc), 1),
        "prebuilt_asm_variants": sorted(levels),
    }


def compile_check(n=50):
    ok, failures = 0, []
    for i, rec in enumerate(records()):
        if i >= n:
            break
        src = (rec["real_deps"] or "") + "\n" + rec["func_def"] + "\n"
        proc = subprocess.run(
            ["wsl", "-d", WSL_DISTRO, "--", "gcc", "-O0", "-x", "c", "-", "-c",
             "-o", "/tmp/exebench_check.o"],
            input=src.encode("utf-8"), capture_output=True, timeout=60)
        if proc.returncode == 0:
            ok += 1
        else:
            err = proc.stderr.decode("utf-8", "replace").splitlines()
            failures.append({"index": i, "fname": rec["fname"],
                             "error": err[0] if err else "unknown"})
    return {"sampled": n, "compiled": ok, "failures": failures}


def main():
    size = download()
    report = {
        "generated": date.today().isoformat(),
        "dataset": "ExeBench v1.01 test_real (jordiae/exebench)",
        "dataset_check": dataset_stats(size),
        "compile_check": compile_check(),
    }
    out = ROOT / "results.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("written", out)


if __name__ == "__main__":
    main()
