"""Generate one executable per variant and invoke it in a fresh process per case."""

import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

from .compare import mismatches
from .dataset import ARRAY
from .parse_c import declarator_name, definitions, function_declarator, function_parameters

HERE = Path(__file__).resolve().parent
PREFIX = b"\n@SI670@"
RETURN_PRESENCE_ERROR = "inferred return presence differs from ExeBench"
ARGUMENT_COUNT_ERROR = "inferred parameter count differs from ExeBench"
ADAPTER_REASONS = {
    ARGUMENT_COUNT_ERROR: "argument_count",
    RETURN_PRESENCE_ERROR: "return_presence",
    "expected exactly one parseable recovered definition": "definition_parse",
    "unnamed recovered parameter": "unnamed_parameter",
    "unrecognised recovered parameter": "unknown_declarator",
    "unsupported recovered parameter declaration": "unsupported_declaration",
    "cannot value-convert floating point to pointer": "unsupported_conversion",
}
CTYPES = {f"{prefix}int{width}": f"{prefix}int{width}_t"
          for prefix in ("", "u") for width in (8, 16, 32, 64)}
CTYPES.update(float32="float", float64="double", bool="_Bool", string="char *")
BASE = '#include <stdint.h>\n#include <stddef.h>\n#include <stdbool.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <math.h>\n#include "runner.h"\n'


class AdapterError(ValueError):
    """The recovered definition cannot be called through the interface."""


def literal(tag, value):
    if tag == "string":
        return '"' + ''.join(f"\\{byte:03o}" for byte in value.encode("utf-8")) + '"'
    if tag == "bool":
        return "1" if value else "0"
    if tag.startswith("float"):
        if math.isnan(value):
            return "NAN"
        if math.isinf(value):
            return "-INFINITY" if value < 0 else "INFINITY"
        return float(value).hex() + ("f" if tag == "float32" else "")
    return f"(({CTYPES[tag]})0x{int(value) % (1 << 64):x}ULL)"


def argument_type(tag, signature):
    if ARRAY.fullmatch(tag) or tag == "string" or "*" in signature or "[" in signature:
        return "void *"
    return CTYPES[tag]


def emit_scalar(tag, value, bound="4096"):
    if tag == "string":
        return f"__si_string((const char *)({value}), {bound});"
    if tag.startswith("float"):
        return f"__si_float((double)({value}));"
    if tag == "bool":
        return f'__si_out(({value}) ? "true" : "false");'
    if tag.startswith("uint"):
        return f'printf("%llu", (unsigned long long)({value}));'
    return f'printf("%lld", (long long)({value}));'


def emit_value(tag, value, bound="4096"):
    array = ARRAY.fullmatch(tag)
    if not array:
        return emit_scalar(tag, value, bound)
    scalar, length = array.groups()
    return ('__si_out("["); '\
            f'for (size_t __si_j = 0; __si_j < {length}; ++__si_j) {{ '\
            f'if (__si_j) __si_out(","); {emit_scalar(scalar, f"({value})[__si_j]")} }} '\
            '__si_out("]");')


def harness(record, target, original):
    signature = record.data["signature"]
    names = {name: f"__si_v{i}" for i, name in enumerate(record.args)}
    returns = record.spec["returnvarname"]
    sections = ["\nint main(int argc, char **argv) {", "  if (argc != 2) return 125;",
                "  switch (atoi(argv[1])) {"]
    for case, pair in enumerate(record.pairs):
        sections.append(f"  case {case}: {{")
        args, liveouts, bounds = [], {}, {}
        for name, sig in zip(record.args, signature[1:]):
            tag, var, value = record.types[name], names[name], pair["input"][name]
            arr = ARRAY.fullmatch(tag)
            if arr:
                scalar, n = arr.groups()
                if len(value) != int(n):
                    raise ValueError(f"input {name} has length {len(value)}, expected {n}")
                storage = ', '.join(literal(scalar, v) for v in value)
                sections.append(f"    {CTYPES[scalar]} {var}[{n}] = {{ {storage} }};")
                param = var
            elif tag == "string":
                sections.append(f"    char *{var} = strdup({literal(tag, value)});")
                sections.append(f"    if (!{var}) return 125;")
                bounds[name] = str(len(value.encode("utf-8")) + 1)
                param = var
            else:
                sections.append(f"    {CTYPES[tag]} {var} = {literal(tag, value)};")
                param = f"&{var}" if "*" in sig or "[" in sig else var
            args.append(f"(void *){param}" if argument_type(tag, sig) == "void *" else param)
            liveouts[name] = var
        call = f"{target}({', '.join(args)})"
        if returns:
            tag = record.types[returns[0]]
            if original:
                sections.append(f"    __auto_type __si_return = {call};")
            else:
                sections.append(f"    {adapter_return(tag, signature[0])} __si_return = {call};")
            if ARRAY.fullmatch(tag):
                liveouts[returns[0]] = f"(({CTYPES[ARRAY.fullmatch(tag)[1]]} *)__si_return)"
            elif tag != "string" and "*" in signature[0]:
                liveouts[returns[0]] = f"*(({CTYPES[tag]} *)__si_return)"
            else:
                liveouts[returns[0]] = "__si_return"
        else:
            sections.append(f"    {call};")
        sections.append('    __si_out("\\n@SI670@{");')
        for index, name in enumerate(sorted(pair["output"])):
            key = literal("string", ("," if index else "") + json.dumps(name) + ":")
            sections.append(f"    __si_out({key}); " + emit_value(
                record.types[name], liveouts[name], bounds.get(name, "4096")))
        sections.extend(('    __si_out("}\\n");', '    return 0;', '  }'))
    sections.extend(('  default: return 125;', '  }', '}', ''))
    return "\n".join(sections)


def adapter_return(tag, signature):
    if tag == "string" or ARRAY.fullmatch(tag) or "*" in signature:
        return "void *"
    return CTYPES[tag]


def adapt(record, recovered, tool, shimmed=False, *, ignore_extra_return=False):
    code = recovered.encode()
    found = list(definitions(code))
    if len(found) != 1:
        raise AdapterError("expected exactly one parseable recovered definition")
    node, name, _ = found[0]
    decl = function_declarator(node.child_by_field_name("declarator"))
    raw_params = function_parameters(decl)
    if len(raw_params) != len(record.args) or any(p.type != "parameter_declaration" for p in raw_params):
        raise AdapterError(ARGUMENT_COUNT_ERROR)
    is_void = code[node.start_byte:name.start_byte].strip() == b"void"
    returns = record.spec["returnvarname"]
    # The sensitivity policy permits discarding a recovered result when the
    # benchmark expects only live-outs. It still requires every expected result.
    if (is_void and returns) or (not is_void and not returns and not ignore_extra_return):
        raise AdapterError(RETURN_PRESENCE_ERROR)

    # Rename the definition and any recursive calls. Token boundaries prevent
    # changing similarly named variables. Leading warning comments are kept.
    old = name.text.decode()
    normalized = re.sub(rf"\b{re.escape(old)}(?=\s*\()", "__si_recovered", recovered)
    # Obtain the original parameters' declarations and their inferred value types.
    # Function pointers and variadics are intentionally not inferred by this adapter.
    signature = record.data["signature"]
    wrapped, call_args = [], []
    for i, (param, arg, sig) in enumerate(zip(raw_params, record.args, signature[1:])):
        param_decl = param.child_by_field_name("declarator")
        if param_decl is None:
            raise AdapterError("unnamed recovered parameter")
        param_name = declarator_name(param_decl)
        if param_name is None:
            raise AdapterError("unrecognised recovered parameter")
        prefix = code[param.start_byte:param_name.start_byte].decode().strip()
        suffix = code[param_name.end_byte:param.end_byte].decode().strip()
        if "(" in prefix or (suffix and not suffix.startswith("[")):
            raise AdapterError("unsupported recovered parameter declaration")
        if suffix:
            prefix += " *"
        tag = record.types[arg]
        atype = argument_type(tag, sig)
        if shimmed and re.search(r"\bundefined(?:[1248])?\b", prefix):
            scalar = ARRAY.fullmatch(tag)
            replacement = CTYPES[scalar[1] if scalar else tag]
            if tag == "string":
                replacement = "char" if "*" in prefix else "char *"
            if atype == "void *" and "*" not in prefix and "*" not in replacement:
                replacement += " *"
            source_type = prefix.removesuffix(" *") if suffix else prefix
            inferred = re.sub(r"\bundefined(?:[1248])?\b", replacement, source_type)
            normalized = re.sub(rf"(?<!\w){re.escape(source_type)}\s*{re.escape(param_name.text.decode())}\b",
                                lambda match: inferred + " " + param_name.text.decode(), normalized, count=1)
            prefix = inferred + (" *" if suffix else "")
        name = f"__si_arg{i}"
        wrapped.append(f"{atype} {name}")
        if atype == "void *" and "*" not in prefix:
            name = f"(uintptr_t){name}"
        elif atype != "void *" and "*" in prefix:
            if atype in {"float", "double"}:
                raise AdapterError("cannot value-convert floating point to pointer")
            name = f"(uintptr_t){name}"
        call_args.append(f"({prefix})({name})")

    declaration = ', '.join(wrapped) or 'void'
    call = f"__si_recovered({', '.join(call_args)})"
    if returns:
        result_type = adapter_return(record.types[returns[0]], signature[0])
        recovered_pointer = b"*" in code[node.start_byte:decl.start_byte]
        convert = result_type == "void *" or recovered_pointer
        expression = f"({result_type})" + ("(uintptr_t)" if convert else "") + call
        adapter = f"static {result_type} __si_target({declaration}) {{ return {expression}; }}"
    else:
        adapter = f"static void __si_target({declaration}) {{ {call}; }}"
    include = '#include "ghidra_types.h"\n' if tool == "ghidra" else ""
    return BASE + include + normalized + "\n" + adapter + harness(record, "__si_target", False)


def reference_source(record, source):
    if record.name == "main":
        source = "#define main __si_original_main\n" + source + "\n#undef main\n"
    name = "__si_original_main" if record.name == "main" else record.name
    # Avoid a prototype collision with benchmark definitions of libc functions.
    headers = BASE.replace('#include <string.h>\n', 'extern char *strdup(const char *);\n')
    # Read the original's entry from a volatile pointer. The O3 compiler must
    # emit the call instead of specialising the function to fixed case values.
    entry = f"\nstatic __typeof__(&{name}) volatile __si_original_entry = &{name};\n"
    return headers + source + entry + harness(record, "__si_original_entry", True)


def cases(record, executable, timeout=5.0):
    outcomes = []
    for index, pair in enumerate(record.pairs):
        try:
            with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                result = subprocess.run([str(executable), str(index)], stdin=subprocess.DEVNULL,
                                        stdout=stdout, stderr=stderr, timeout=timeout, cwd=executable.parent,
                                        env={"LC_ALL": "C", "TZ": "UTC", "PATH": "/usr/bin:/bin"})
                stdout.seek(0)
                stderr.seek(0)
                output_bytes = stdout.read(131073)
                error_bytes = stderr.read(500)
        except subprocess.TimeoutExpired:
            outcomes.append({"status": "timeout"})
            continue
        detail = {"exit_code": result.returncode,
                  "stderr": error_bytes.decode(errors="replace")}
        if result.returncode == 125:
            status = "harness_error"
        elif result.returncode:
            status = "crash"
            if result.returncode < 0:
                detail["signal"] = -result.returncode
        else:
            _, sep, output = output_bytes.rpartition(PREFIX)
            try:
                actual = json.loads(output) if sep else None
            except (ValueError, UnicodeError):
                actual = None
            bad = mismatches(record.types, actual, pair["output"])
            status = "output_mismatch" if bad else "pass"
            if bad:
                detail.update(mismatches=bad, stdout=output_bytes[-350:].decode(errors="replace"))
        outcomes.append({"status": status, **detail})
    return outcomes


def gcc_args():
    flags = ["-w", "-std=gnu11", "-fno-stack-protector"]
    if os.environ.get("SI670_INCLUDE"):
        flags.extend(["-isystem", os.environ["SI670_INCLUDE"]])
    return flags


def compile_run(record, content, work, key, runner, level="O0"):
    source, executable = work / f"{key}.c", work / key
    source.write_text(content, encoding="utf-8")
    flags = ["-fPIC", "-fvisibility=hidden"] if key == "reference" else []
    libraries = ["-lm"]
    if key == "reference":
        if re.search(r"(?m)^\s*#\s*include\s*[<\"](?:n?curses|ncursesw/)", content):
            libraries.append("-l:libncurses.so.6")
        if re.search(r"(?m)^\s*#\s*include\s*[<\"]sqlite3", content):
            libraries.append("-l:libsqlite3.so.0")
    cmd = ["gcc", f"-{level}", *gcc_args(), *flags, "-I", str(HERE), str(source), str(runner),
           *libraries, "-o", str(executable)]
    try:
        compiler = subprocess.run(cmd, capture_output=True, timeout=30)
    except subprocess.TimeoutExpired:
        return {"status": "harness_error", "detail": "validation compiler timeout", "cases": []}
    if compiler.returncode:
        return {"status": "compile_fail", "detail": compiler.stderr[:1200].decode(errors="replace"), "cases": []}
    try:
        outcomes = cases(record, executable)
    finally:
        executable.unlink(missing_ok=True)
    status = next((value for value in ("harness_error", "timeout", "crash", "output_mismatch")
                   if any(case["status"] == value for case in outcomes)), "pass")
    return {"status": status, "cases": outcomes}
