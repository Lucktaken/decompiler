"""Run pinned decompilers on the experiment's own ELF binaries."""

import os
import signal
import subprocess
import time
from pathlib import Path

from .harness import HERE


def ghidra_prefix():
    return str(Path(os.environ["GHIDRA_HOME"]).expanduser().resolve() / "support" / "analyzeHeadless")


def retdec_prefix():
    root = Path(os.environ["RETDEC_HOME"]).expanduser().resolve()
    return str(root if root.is_file() else root / "bin" / "retdec-decompiler")


def status_file(out, name):
    return out / f"{name}.status"


def status_of(out, name):
    status = status_file(out, name)
    if status.is_file():
        fields = status.read_text().strip().split("\t")
        return fields[0], float(fields[1]) / 1000, int(fields[2]) if len(fields) > 2 else None
    return "decompiler_error", None, None


def run_logged(cmd, log, timeout, env=None):
    with subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env,
                          start_new_session=True) as process:
        try:
            return process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            # Each job owns a process group, including the native tool helpers.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            return 124


def ghidra_batch(batch, path, out, long=False):
    path.mkdir(parents=True, exist_ok=True)
    inputs, project = path / "inputs", path / "project"
    inputs.mkdir(exist_ok=True)
    project.mkdir(exist_ok=True)
    manifest = path / "targets.tsv"
    manifest.write_text(''.join(f"{path.name}\t{address:x}\n" for path, address, _ in batch), encoding="ascii")
    for binary, _, _ in batch:
        target = inputs / binary.name
        if not target.exists():
            os.link(binary, target)
        status_file(out, binary.name).unlink(missing_ok=True)
        (out / f"{binary.name}.start").unlink(missing_ok=True)
        (out / f"{binary.name}.c").unlink(missing_ok=True)
    timeout = "90" if long else "25"
    cmd = [ghidra_prefix(), str(project), "si670", "-import", str(inputs), "-overwrite",
           "-scriptPath", str(HERE), "-preScript", "ExportTarget.java", str(manifest), str(out), "seed",
           "-postScript", "ExportTarget.java", str(manifest), str(out), "export", timeout,
           "-analysisTimeoutPerFile", timeout, "-max-cpu", "1", "-deleteProject"]
    env = os.environ.copy()
    env["JAVA_TOOL_OPTIONS"] = (env.get("JAVA_TOOL_OPTIONS", "") + " -XX:ActiveProcessorCount=2").strip()
    with (path / "headless.log").open("wb") as log:
        code = run_logged(cmd, log, 90 + len(batch) * (100 if long else 35), env)
    for binary, _, _ in batch:
        status = status_file(out, binary.name)
        if status.exists():
            state, seconds, _ = status_of(out, binary.name)
            status.write_text(f"{state}\t{round(seconds*1000)}\t{0 if state == 'ok' else code or -1}\n")
        else:
            status.write_text(f"decompiler_error\t0\t{code or -1}\n")
        (out / f"{binary.name}.start").unlink(missing_ok=True)
        (inputs / binary.name).unlink(missing_ok=True)
    return code


def retdec(binary, address, size, out, log_path):
    name = binary.name
    output = out / f"{name}.c"
    status = status_file(out, name)
    if status.is_file():
        return
    started = time.monotonic()
    for timeout in (15, 60):
        output.unlink(missing_ok=True)
        cmd = [retdec_prefix(), "-k", "--cleanup", "--backend-no-time-varying-info",
               "--select-ranges", f"0x{address:x}-0x{address+size:x}",
               "--timeout", str(timeout), "--max-memory", "2147483648",
               str(binary), "-o", str(output)]
        with log_path.open("ab") as log:
            code = run_logged(cmd, log, timeout+5)
        if code == 0 and output.is_file():
            break
    state = "ok" if code == 0 and output.is_file() else "decompiler_error"
    status.write_text(f"{state}\t{int((time.monotonic()-started)*1000)}\t{code}\n")
