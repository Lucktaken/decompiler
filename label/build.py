"""Compile and verify binary twins, then test the corresponding original."""

import json
import re
import shutil
import subprocess

from .dataset import digest
from .harness import compile_run, gcc_args, reference_source
from .parse_c import build_source

BUILD_FLAGS = ["-shared", "-fPIC", "-fvisibility=hidden"]


def command(args, timeout=30):
    return subprocess.run(args, capture_output=True, timeout=timeout, text=True, errors="replace")


def make_pair(record, level, work, runner, reasons):
    key = f"{record.id}_{level}"
    folder = work / "build" / key
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / "build.json"
    if output.exists():
        return json.loads(output.read_text())

    row = {"record": record.id, "split": record.split, "repo": record.repo,
           "body_hash": record.body_hash, "source_path": record.data["path"],
           "target": record.name, "level": level, "key": key,
           "return_type": record.data["signature"][0]}
    if reasons:
        row.update(status="unsupported_interface", detail=", ".join(reasons))
    else:
        try:
            row.update(build(record, level, folder, key, runner))
        except (ValueError, subprocess.TimeoutExpired) as err:
            row.update(status="reference_mismatch", detail=str(err))
    tmp = output.with_suffix(".tmp")
    tmp.write_text(json.dumps(row, indent=2), encoding="utf-8")
    tmp.replace(output)
    return row


def build(record, level, folder, key, runner):
    source = build_source(record)
    path = folder / "source.c"
    path.write_text(source, encoding="utf-8")
    unstripped = folder / f"{key}_u.so"
    stripped = folder / f"{key}_s.so"
    compiler = command(["gcc", f"-{level}", *gcc_args(), *BUILD_FLAGS, str(path), "-lm", "-o", str(unstripped)])
    result = {"source_sha256": digest(path), "build_exit": compiler.returncode}
    if compiler.returncode:
        return {**result, "status": "reference_mismatch", "detail": "original build: " + compiler.stderr[:1000]}
    table = command(["nm", "-S", "--defined-only", str(unstripped)]).stdout
    match = re.search(rf"(?m)^([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+[tT]\s+{re.escape(record.name)}$", table)
    if not match or int(match[2], 16) == 0:
        return {**result, "status": "reference_mismatch", "detail": "target symbol not emitted with a size"}
    shutil.copyfile(unstripped, stripped)
    strip = command(["strip", "--strip-all", str(stripped)])
    if strip.returncode:
        raise ValueError(f"strip failed for {key}: {strip.stderr[:400]}")
    for kind in ([], ["-D"]):
        symbols = command(["nm", *kind, "--defined-only", str(stripped)]).stdout
        if any(line.split()[-1].split("@")[0] == record.name for line in symbols.splitlines() if line.strip()):
            raise ValueError("the target name survived stripping")

    before = folder / "before.text"
    after = folder / "after.text"
    for binary, section in ((unstripped, before), (stripped, after)):
        checked = folder / "section-check.o"
        exported = command(["objcopy", "--dump-section", f".text={section}", str(binary), str(checked)])
        if exported.returncode or not section.exists():
            raise ValueError("could not extract .text for twin comparison")
        checked.unlink()
    if before.read_bytes() != after.read_bytes():
        raise ValueError(".text changed during stripping")
    before.unlink()
    after.unlink()
    address, length = int(match[1], 16), int(match[2], 16)
    assembly = command(["objdump", "-d", "-Mintel", "--no-show-raw-insn",
                        f"--start-address={address}", f"--stop-address={address+length}", str(unstripped)])
    if assembly.returncode:
        raise ValueError(f"objdump failed for {key}")
    (folder / "objdump.txt").write_text(assembly.stdout, encoding="utf-8")
    reference = compile_run(record, reference_source(record, source), folder, "reference", runner, level)
    (folder / "reference.json").write_text(json.dumps(reference, indent=2), encoding="utf-8")
    status = "eligible" if reference["status"] == "pass" else "reference_mismatch"
    return {**result, "status": status, "reference_status": reference["status"],
            "detail": reference.get("detail", ""), "address": address, "size": length,
            "text_identical": True, "unstripped_sha256": digest(unstripped),
            "stripped_sha256": digest(stripped), "reference_pass_cases": sum(
                case["status"] == "pass" for case in reference["cases"])}
