"""Build the fixed feature table with no reference to source or test output."""

import argparse
import collections
import functools
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from label.parse_c import nodes, parse

ROOT = Path(__file__).resolve().parent.parent
MIX = "mov arithmetic logic shift compare branch jump indirect_jump call simd float divide load store".split()
INS = re.compile(r"^\s*([0-9a-f]+):\s*([a-z][\w.]*)\s*(.*?)\s*$", re.IGNORECASE)
MEM = re.compile(r"\[.*\]")
PREFIXES = {"lock", "rep", "repe", "repz", "repne", "repnz", "bnd", "data16", "cs", "notrack"}
HALSTEAD_OPERANDS = {"identifier", "field_identifier", "statement_identifier", "type_identifier",
                     "number_literal", "char_literal", "string_literal", "true", "false", "null"}
HALSTEAD_SEPARATORS = {"(", ")", "{", "}", ";", ",", ":"}


def schema():
    raw = yaml.safe_load((ROOT / "features.yaml").read_text())
    return {name: dict(zip(raw["fields"], fields, strict=True)) for name, fields in raw["features"].items()}


def divide(a, b):
    return a / b if b else 0.0


def instructions(text):
    parsed = []
    for line in text.splitlines():
        match = INS.match(line)
        if not match:
            continue
        address, op, operands = match.groups()
        op = op.lower()
        while op in PREFIXES and operands:
            parts = operands.split(maxsplit=1)
            op, operands = parts[0].lower(), parts[1] if len(parts) > 1 else ""
        parsed.append((int(address, 16), op, operands.partition("#")[0].strip()))
    return parsed


def is_branch(op):
    return (op.startswith("j") and not op.startswith("jmp")) or op.startswith("loop")


def destination(operands):
    target = re.match(r"^(?:0x)?([0-9a-f]+)(?:\s|$)", operands, re.I)
    return int(target[1], 16) if target else None


def asm_features(text, size):
    inst = instructions(text)
    if not inst:
        raise ValueError("no target instructions in objdump")
    counts = collections.Counter()
    backward = indirect_calls = stack = 0
    for address, op, operands in inst:
        fields = operands.split(",")
        if op.startswith(("mov", "cmov", "vmov")):
            counts["mov"] += 1
        if op.startswith(("add", "sub", "mul", "imul", "adc", "sbb", "inc", "dec", "neg", "lea")):
            counts["arithmetic"] += 1
        if op.startswith(("xor", "and", "or", "not")):
            counts["logic"] += 1
        if op.startswith(("shl", "shr", "sar", "sal", "rol", "ror", "rcl", "rcr")):
            counts["shift"] += 1
        if op.startswith(("cmp", "test", "ucom", "comis", "vcmp")):
            counts["compare"] += 1
        branch, jump, call = is_branch(op), op.startswith("jmp"), op.startswith("call")
        counts["branch"] += branch
        counts["jump"] += jump
        counts["call"] += call
        target = destination(operands) if (branch or jump or call) else None
        counts["indirect_jump"] += int(jump and target is None)
        indirect_calls += int(call and target is None)
        backward += int((branch or jump) and target is not None and target < address)
        counts["divide"] += op.startswith(("div", "idiv", "vdiv", "fdiv"))
        vector = bool(re.search(r"\b(?:xmm|ymm|zmm|mm)\d+\b", operands))
        counts["simd"] += vector
        counts["float"] += op.startswith(("fld", "fst", "fadd", "fsub", "fmul", "fdiv", "fcom", "fild", "fist")) or (
            vector and bool(re.search(r"(?:ss|sd|ps|pd|ph)$", op)))
        if not op.startswith(("lea", "nop")) and any(MEM.search(field) for field in fields):
            memory_first = bool(MEM.search(fields[0]))
            readonly = branch or jump or call or op == "bt" or op.startswith(("cmp", "test", "push"))
            counts["store"] += int(memory_first and not readonly)
            counts["load"] += int(not memory_first or readonly or not op.startswith(("mov", "vmov", "set", "pop")))
        frame = re.match(r"rsp,\s*(0x[0-9a-f]+|\d+)$", operands)
        if op == "sub" and frame:
            stack = max(stack, int(frame[1], 0))

    addresses = {address for address, _, _ in inst}
    leaders, targets = {inst[0][0]}, set()
    after = []
    for i, (_, op, operands) in enumerate(inst):
        branch, jump, stop = is_branch(op), op.startswith("jmp"), op.startswith(("ret", "ud2", "hlt"))
        target = destination(operands) if branch or jump else None
        if target in addresses:
            leaders.add(target)
            targets.add(target)
        following = inst[i+1][0] if i+1 < len(inst) else None
        if (branch or jump or stop) and following is not None:
            leaders.add(following)
        after.append((branch, jump, stop, target, following))
    edges = collections.defaultdict(set)
    block = inst[0][0]
    for (address, _, _), (branch, jump, stop, target, following) in zip(inst, after):
        if address in leaders:
            block = address
        if branch or jump:
            edges[block].add(target if target in addresses else None)
        if stop or (following is None and not jump):
            edges[block].add(None)
        elif not jump and following in leaders:
            edges[block].add(following)
    reached, pending = set(), [inst[0][0]]
    while pending:
        block = pending.pop()
        if block in reached:
            continue
        reached.add(block)
        pending.extend(edges.get(block, ()))
    total_edges = sum(len(edges[block]) for block in reached)
    features = {f"asm_{metric}": int(counts[metric]) for metric in MIX}
    features.update({f"asm_{metric}_frac": divide(counts[metric], len(inst)) for metric in MIX})
    features.update(cfg_instructions=len(inst), cfg_blocks=len(reached - {None}), cfg_edges=total_edges,
                    cfg_cyclomatic=max(1, total_edges-len(reached)+2), cfg_backward_jumps=backward,
                    cfg_call_sites=int(counts["call"]), cfg_indirect_calls=indirect_calls,
                    cfg_stack_bytes=stack, cfg_function_bytes=size, cfg_local_targets=len(targets))
    return features


def brace_depth(root):
    highest, todo = 0, [(root, 0)]
    while todo:
        node, depth = todo.pop()
        depth += (node.type == "compound_statement")
        highest = max(highest, depth)
        todo.extend((child, depth) for child in node.named_children)
    return highest


def c_features(code):
    tree = parse(code.encode("utf-8"))
    count = collections.Counter(node.type for node in nodes(tree.root_node))
    op, operand, n_tokens = set(), set(), 0
    op_count = operand_count = dereferences = undefined = unaff = 0
    stack = [tree.root_node]
    while stack:
        node = stack.pop()
        if node.type == "comment" or node.is_missing:
            continue
        if node.type == "pointer_expression" and node.children and node.children[0].type == "*":
            dereferences += 1
        if node.type in HALSTEAD_OPERANDS:
            value = node.text
            operand.add(value)
            operand_count += 1
            if node.type in {"identifier", "type_identifier"}:
                undefined += bool(re.fullmatch(rb"undefined\d*", value))
                unaff += value.startswith(b"unaff_")
        elif node.children:
            stack.extend(node.children)
            continue
        elif node.type not in HALSTEAD_SEPARATORS:
            op.add(node.type)
            op_count += 1
        n_tokens += 1
    vocab = len(op) + len(operand)
    return dict(c_lines=sum(bool(line.strip()) for line in code.splitlines()), c_tokens=n_tokens,
                c_goto=count["goto_statement"], c_labels=count["labeled_statement"], c_if=count["if_statement"],
                c_loops=sum(count[key] for key in ("for_statement", "while_statement", "do_statement")),
                c_switch=count["switch_statement"], c_casts=count["cast_expression"], c_deref=dereferences,
                c_undefined=undefined, c_unaff=unaff, c_declarations=count["declaration"],
                c_calls=count["call_expression"], c_strings=count["string_literal"], c_depth=brace_depth(tree.root_node),
                c_warnings=len(re.findall(r"(?:/\*|//)\s*WARNING\s*:", code, flags=re.I)),
                c_parse_errors=count["ERROR"] + sum(n.is_missing for n in nodes(tree.root_node)),
                hal_ops_unique=len(op), hal_operands_unique=len(operand), hal_ops_total=op_count,
                hal_operands_total=operand_count, hal_volume=(op_count+operand_count) * math.log2(max(1, vocab)),
                hal_difficulty=divide(len(op) * operand_count, 2 * len(operand)))


def feature_row(label, directory, index):
    key = label.key
    build = index.loc[key]
    assembly = directory / "work" / "build" / key / "objdump.txt"
    values = dict(assembly_row(assembly, int(build["size"])))
    values.update(c_features((directory / label.target_c).read_text(encoding="utf-8")))
    values.update(ratio_goto_line=divide(values["c_goto"], values["c_lines"]),
                  ratio_branch_instruction=divide(values["asm_branch"], values["cfg_instructions"]),
                  ratio_indirect_call=divide(values["cfg_indirect_calls"], values["cfg_call_sites"]),
                  ratio_undefined_line=divide(values["c_undefined"], values["c_lines"]),
                  ratio_cyclomatic_instruction=divide(values["cfg_cyclomatic"], values["cfg_instructions"]),
                  meta_o3=int(label.level == "O3"), meta_stripped=int(label.stripped), meta_retdec=int(label.tool == "retdec"))
    return values


@functools.lru_cache(maxsize=8192)
def assembly_row(path, size):
    return asm_features(path.read_text(encoding="utf-8"), size)


def leakage(frame, names):
    flags = []
    for cell, sample in frame[frame.split == "test_real"].groupby(["tool", "level", "stripped"]):
        for name in names:
            values, target = sample[name].to_numpy(), sample.raw_y.to_numpy()
            if len(values) < 3 or not np.std(values) or not np.std(target):
                continue
            corr = np.corrcoef(values, target)[0, 1]
            if abs(corr) > .95:
                flags.append(dict(zip(("tool", "level", "stripped"), cell), feature=name,
                                  r=float(corr), n=len(values)))
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    args = parser.parse_args()
    directory = args.run_dir.resolve()
    labels = pd.read_parquet(directory / "labels.parquet")
    index = pd.read_csv(directory / "index.csv").set_index("key")
    labeled = labels[labels.raw_y.notna()].reset_index(drop=True)
    declared = schema()
    features = pd.DataFrame(feature_row(label, directory, index) for label in labeled.itertuples())
    if set(features) != set(declared):
        raise ValueError(f"schema mismatch: generated {set(features) ^ set(declared)}")
    features = features[list(declared)].astype({k: v["dtype"] for k, v in declared.items()})
    frame = pd.concat([labeled, features], axis=1)
    frame.to_parquet(directory / "features.parquet", index=False)
    audit = {"rows": len(frame), "columns": len(declared), "missing_fraction": float(features.isna().mean().mean()),
             "leakage_flags": leakage(frame, declared), "finite": bool(np.isfinite(features.to_numpy()).all())}
    (directory / "feature_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(audit, flush=True)


if __name__ == "__main__":
    main()
