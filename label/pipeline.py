"""Build, decompile, and label a reproducible ExeBench experiment matrix."""

import argparse
import collections
import json
import math
import os
import platform
import random
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .build import BUILD_FLAGS, make_pair
from .dataset import digest, interface_reasons, load_split, paired_sample
from .decompile import ghidra_batch, ghidra_prefix, retdec, retdec_prefix, status_of
from .harness import HERE, AdapterError, adapt, compile_run, gcc_args
from .parse_c import ghidra_body, retdec_body

SEED = 670
LABELED = {"pass": 1, "compile_fail": 0, "timeout": 0, "crash": 0, "output_mismatch": 0}


def dump(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def parallel(work, worker, jobs, description):
    values = []
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks = [pool.submit(worker, item) for item in work]
        for index, task in enumerate(as_completed(tasks), 1):
            values.append(task.result())
            if index == len(tasks) or index % max(10, min(250, len(tasks) // 8)) == 0:
                print(f"{description} {index}/{len(tasks)} in {time.monotonic()-start:.1f}s", flush=True)
    return values


def classify(record, row, settings, paths, runner):
    tool, short = settings
    key = f"{row['key']}_{short}"
    binary = key + ".so"
    folder = paths["work"] / "validate" / key / tool
    report = folder / "result.json"
    if report.exists():
        return json.loads(report.read_text())
    folder.mkdir(parents=True, exist_ok=True)
    label = {field: row[field] for field in ("record", "split", "repo", "body_hash", "level", "key", "target")}
    label.update(tool=tool, stripped=short == "s", reference_status=row.get("reference_status"))
    state, seconds, code = status_of(paths[tool], binary)
    label.update(decompiler_status=state if "address" in row else None,
                 decompiler_seconds=seconds, decompiler_exit=code,
                 artifact=str((paths[tool] / f"{binary}.c").relative_to(paths["root"])),
                 result=str(report.relative_to(paths["root"])))
    recovered = None
    if state == "ok":
        text = (paths[tool] / f"{binary}.c").read_text(encoding="utf-8", errors="replace")
        recovered = ghidra_body(text) if tool == "ghidra" else retdec_body(text, row["address"])
    if recovered:
        (folder / "target.c").write_text(recovered, encoding="utf-8")
    if row["status"] != "eligible":
        status = row["status"]
    elif state != "ok":
        status = state
    elif recovered is None:
        status = "not_found"
    else:
        status = None

    if status:
        variants = {mode: {"status": status, "cases": []} for mode in ("raw", "shimmed")}
    else:
        variants = {}
        source = {}
        for mode in ("raw", "shimmed"):
            try:
                source[mode] = adapt(record, recovered, tool, shimmed=mode == "shimmed")
                if mode == "shimmed" and source.get("raw") == source[mode]:
                    variants[mode] = variants["raw"]
                else:
                    variants[mode] = compile_run(record, source[mode], folder, mode, runner)
            except AdapterError as error:
                variants[mode] = {"status": "compile_fail", "detail": str(error), "cases": []}
            except (ValueError, KeyError, TypeError) as error:
                variants[mode] = {"status": "harness_error", "detail": str(error), "cases": []}
    label["variants"] = variants
    label["target_c"] = str((folder / "target.c").relative_to(paths["root"])) if recovered else None
    dump(report, label)
    return label


def rerun(label, record, root, runner):
    if label["variants"]["raw"]["status"] not in LABELED:
        return {"result": label["result"], "cases_match": None}
    folder = (root / label["result"]).parent
    checks = {}
    for mode, old in label["variants"].items():
        source = folder / f"{mode}.c"
        if not source.exists() and mode == "shimmed":
            source = folder / "raw.c"
        if source.exists():
            other = compile_run(record, source.read_text(encoding="utf-8"), folder, "rerun_"+mode, runner)
            checks[mode] = old["status"] == other["status"] and [x["status"] for x in old["cases"]] == [
                x["status"] for x in other["cases"]]
        else:
            # A deterministic interface rejection was made before compilation.
            checks[mode] = old["status"] == "compile_fail" and not old["cases"]
    return {"result": label["result"], "cases_match": all(checks.values()), "variants_match": checks}


def flatten(label, unstable):
    out = {k: v for k, v in label.items() if k != "variants"}
    for mode, result in label["variants"].items():
        status = "nondeterministic" if label["result"] in unstable else result["status"]
        out[f"{mode}_status"] = status
        out[f"{mode}_y"] = LABELED.get(status)
        out[f"{mode}_compilable"] = status in {"pass", "timeout", "crash", "output_mismatch"}
        if mode == "raw":
            passed = [x["status"] == "pass" for x in result["cases"]]
            selection = sorted(random.Random(f"{SEED}:{label['record']}").sample(range(10), 5))
            out["raw_n_pass"] = sum(passed) if status in LABELED else None
            out["raw_y5"] = (int(bool(passed) and all(passed[i] for i in selection)) if status in LABELED else None)
            out["raw_detail"] = result.get("detail", "").split("\n")[0]
    return out


def prepare(args, paths):
    records = [r for split in args.splits for r in load_split(args.data, split, args.download)]
    reasons = {r.id: interface_reasons(r) for r in records}
    dump(paths["root"] / "interface.json", {r.id: {"supported": not reasons[r.id],
                                                   "reasons": reasons[r.id], "repo": r.repo} for r in records})
    all_dev = [r for r in records if r.split == "test_real"]
    dev_repos, dev_bodies = {r.repo for r in all_dev}, {r.body_hash for r in all_dev}
    overlaps = [{"record": r.id, "repo": r.repo, "repo_overlap": r.repo in dev_repos,
                 "body_hash_overlap": r.body_hash in dev_bodies} for r in records
                if r.split == "valid_real" and (r.repo in dev_repos or r.body_hash in dev_bodies)]
    dump(paths["root"] / "split_overlap.json", overlaps)
    sample = paired_sample([r for r in all_dev if not reasons[r.id]], args.paired, SEED)
    if args.limit:
        selected = paired_sample(all_dev, args.limit, SEED + 1)
        records = [r for r in records if r.id in selected]
    runner = paths["work"] / "runner.o"
    subprocess.run(["gcc", "-O2", "-c", str(HERE / "runner.c"), "-o", str(runner)], check=True)
    build = parallel([(r, level) for r in records for level in args.levels],
                     lambda item: make_pair(*item, paths["work"], runner, reasons[item[0].id]),
                     args.jobs, "build/reference")
    build.sort(key=lambda row: row["key"])
    pd.DataFrame(build).to_csv(paths["root"] / "index.csv", index=False)
    return records, sample, build, runner


def recover(args, paths, sample, build):
    launch = {tool: [] for tool in ("ghidra", "retdec")}
    for row in build:
        if "address" not in row:
            continue
        for short in ("u", "s"):
            binary = paths["work"] / "build" / row["key"] / f"{row['key']}_{short}.so"
            unit = (binary, row["address"], row["size"])
            if not (paths["ghidra"] / f"{binary.name}.status").is_file():
                launch["ghidra"].append(unit)
            if row["record"] in sample:
                launch["retdec"].append(unit)
    batches = [launch["ghidra"][i:i+args.batch] for i in range(0, len(launch["ghidra"]), args.batch)]
    log_path = paths["work"] / "retdec-logs"
    log_path.mkdir(exist_ok=True)

    def run_ghidra(item):
        index, batch = item
        folder = paths["work"] / "ghidra-batches" / f"batch_{index:04}"
        ghidra_batch(batch, folder, paths["ghidra"])
        retry = [unit for unit in batch if status_of(paths["ghidra"], unit[0].name)[0] == "decompiler_error"]
        if retry:
            ghidra_batch(retry, folder / "retry", paths["ghidra"], long=True)
        return index

    # Keep independent tools occupied while respecting separate worker limits.
    with ThreadPoolExecutor(max_workers=2) as tools:
        ghidra_job = tools.submit(parallel, list(enumerate(batches)), run_ghidra,
                                 args.ghidra_workers, "Ghidra batches")
        retdec_job = tools.submit(parallel, launch["retdec"],
                                  lambda unit: retdec(*unit, paths["retdec"], log_path / f"{unit[0].name}.log"),
                                  args.retdec_workers, "RetDec")
        ghidra_job.result()
        retdec_job.result()


def versions():
    def describe(cmd):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return (result.stdout or result.stderr).splitlines()[0]

    application = Path(ghidra_prefix()).parent.parent / "Ghidra" / "application.properties"
    ghidra_info = [line for line in application.read_text().splitlines() if line.startswith("application.version=")]
    return {"ghidra": ghidra_info[0].partition("=")[2], "retdec": describe([retdec_prefix(), "--version"]),
            "java": describe(["java", "-version"]), "gcc": describe(["gcc", "--version"]),
            "objdump": describe(["objdump", "--version"]), "python": platform.python_version()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--splits", nargs="+", choices=("test_real", "valid_real"), default=["test_real", "valid_real"])
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--limit", type=int, help="stratified development pilot size")
    parser.add_argument("--paired", type=int, default=500)
    parser.add_argument("--levels", nargs="+", choices=("O0", "O3", "Os"), default=["O0", "O3"])
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--ghidra-workers", type=int, default=4)
    parser.add_argument("--retdec-workers", type=int, default=4)
    parser.add_argument("--batch", type=int, default=96)
    parser.add_argument("--build-only", action="store_true")
    args = parser.parse_args(argv)
    root = args.run_dir.resolve()
    paths = {"root": root, "work": root / "work", "ghidra": root / "work" / "ghidra",
             "retdec": root / "work" / "retdec"}
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    # A resumed run can reuse expensive outputs only when its design has not
    # changed. Start in another directory when varying study parameters.
    design = {"splits": args.splits, "levels": args.levels, "limit": args.limit, "paired": args.paired,
              "seed": SEED, "build_flags": [*gcc_args(), *BUILD_FLAGS]}
    guard = root / "design.json"
    if guard.exists() and json.loads(guard.read_text()) != design:
        raise ValueError(f"{root} already contains a different run design")
    dump(guard, design)
    timing = {}
    start = time.monotonic()
    records, sample, build, runner = prepare(args, paths)
    timing["build_and_reference"] = round(time.monotonic() - start, 2)
    if args.build_only:
        return
    tool_versions = versions()
    recover(args, paths, sample, build)
    timing["decompilation"] = round(time.monotonic() - start - sum(timing.values()), 2)
    lookup = {r.id: r for r in records}
    work = [(row, (tool, short)) for row in build for short in ("u", "s")
            for tool in (("ghidra", "retdec") if row["record"] in sample else ("ghidra",))]
    labels = parallel(work, lambda item: classify(lookup[item[0]["record"]], *item, paths, runner),
                      args.jobs, "validation")
    labels.sort(key=lambda item: item["result"])
    timing["validation"] = round(time.monotonic() - start - sum(timing.values()), 2)
    labelable = [label for label in labels if label["variants"]["raw"]["status"] in LABELED]
    rerun_sample = random.Random(SEED).sample(labelable, math.ceil(.05 * len(labelable)))
    determinism = parallel(rerun_sample, lambda label: rerun(label, lookup[label["record"]], root, runner),
                           args.jobs, "5% deterministic rerun")
    timing["rerun"] = round(time.monotonic() - start - sum(timing.values()), 2)
    dump(root / "determinism.json", sorted(determinism, key=lambda x: x["result"]))
    unstable = {item["result"] for item in determinism if item["cases_match"] is False}
    frame = pd.DataFrame(flatten(label, unstable) for label in labels)
    frame.to_parquet(root / "labels.parquet", index=False)
    counts = frame.groupby(["split", "tool", "level", "stripped", "raw_status"], sort=True).size().rename("n")
    counts.to_csv(root / "counts.csv")
    dump(root / "manifest.json", {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
         "seed": SEED, "host": socket.gethostname(), "platform": platform.platform(),
         "archive_sha256": {split: digest(args.data / f"{split}.tar.gz") for split in args.splits},
         "source_program_sha256": {p.name: digest(p) for p in sorted(HERE.iterdir()) if p.suffix in {".py", ".c", ".h", ".java"}},
         "tools": tool_versions, "build_flags": [*gcc_args(), *BUILD_FLAGS], "label_gcc_level": "O0",
         "ghidra_workers": args.ghidra_workers, "retdec_workers": args.retdec_workers, "batch_size": args.batch,
         "levels": args.levels,
         "planned_paired_functions": len(sample & lookup.keys()), "paired_ids": sorted(sample & lookup.keys()),
         "records": dict(collections.Counter(r.split for r in records)), "matrix_rows": len(labels),
         "wall_seconds": timing, "rerun_rows": len(determinism), "unstable_rows": len(unstable),
         "clean_valid_exclude": len(json.loads((root / "split_overlap.json").read_text())),
         "counts": counts.reset_index().to_dict(orient="records")})
    print(counts.to_string(), flush=True)


if __name__ == "__main__":
    main()
