"""Produce source-free diagnostics for the frozen benchmark results."""

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits

from features.extract import schema
from label.harness import ADAPTER_REASONS
from .experiment import evaluate, jobs, load, splits
from .fit import SEED

INSTRUCTION_GROUPS = {
    "Floating point and SIMD": ("float", "simd"),
    "Arithmetic, logic, shift and divide": ("arithmetic", "logic", "shift", "divide"),
    "Control flow and comparison": ("branch", "jump", "indirect_jump", "call", "compare"),
    "Moves and memory": ("mov", "load", "store"),
}


def compile_reason(detail):
    first = re.search(r"\berror:\s*([^\n]+)", detail, re.I)
    message = first[1] if first else detail
    if re.search(r"undefined reference|collect2:|linker|multiple definition|cannot find -l", message, re.I):
        return "Linking"
    if re.search(r"undeclared|unknown type|incompatible|conflicting types|invalid (operands|use|type)|"
                 r"conversion|too (many|few) arguments|request for member|subscripted|pointer type|"
                 r"redeclar|type definition|not a function", message, re.I):
        return "Type / declaration"
    if re.search(r"expected|stray|unterminated|terminating|invalid suffix|unrecognized token", message, re.I):
        return "Syntax / parse"
    return "Other"


def failure_tables(run, out):
    labels = pd.read_parquet(run / "labels.parquet")
    dev = labels[labels.split.eq("test_real") & labels.raw_y.notna()]
    failed = dev[dev.raw_y.eq(0)]
    compile_rows = failed[failed.raw_status.eq("compile_fail")]
    kinds = []
    for row in compile_rows.itertuples():
        raw = json.loads((run / row.result).read_text(encoding="utf-8"))["variants"]["raw"]
        detail = raw.get("detail", "")
        adapter = ADAPTER_REASONS.get(detail)
        stage, reason = ("Adapter", adapter.replace("_", " ").capitalize()) if adapter else ("Toolchain", compile_reason(detail))
        kinds.append((stage, reason, row.tool))
    by_kind = pd.DataFrame(kinds, columns=["stage", "reason", "tool"]).value_counts(sort=False)
    counts = by_kind.unstack("tool", fill_value=0).reindex(columns=["ghidra", "retdec"], fill_value=0)
    counts["total"] = counts.sum(axis=1)
    counts.reset_index().sort_values(["stage", "total", "reason"], ascending=[True, False, True]).to_csv(
        out / "compile_breakdown.csv", index=False)
    mix = failed.groupby(["tool", "raw_status"], sort=True).size().rename("n").reset_index()
    mix.to_csv(out / "failure_mix.csv", index=False)

    pairs = dev.pivot(index=["tool", "level", "record"], columns="stripped", values="raw_y").dropna()
    rows = []
    for (tool, level), cells in pairs.groupby(level=["tool", "level"]):
        a, b = cells[False], cells[True]
        rows.append({"tool": tool, "level": level, "pairs": len(cells), "different": int((a != b).sum()),
                     "unstripped_pass": int(a.sum()), "stripped_pass": int(b.sum())})
    pd.DataFrame(rows).to_csv(out / "stripped_pairs.csv", index=False)


def instruction_importance(run, out, workers):
    _, headline, _ = load(run)
    columns = list(schema())
    results = run / "results"
    winner = json.loads((results / "winner.json").read_text())["model"]
    selections = json.loads((results / "selections.json").read_text())
    params = {row["fold"]: row["parameters"] for row in selections if row["target"] == "raw"
              and row["split"] == "function" and row["model"] == winner}
    group_columns = {name: [columns.index("asm_" + key + suffix) for key in keys for suffix in ("", "_frac")]
                     for name, keys in INSTRUCTION_GROUPS.items()}

    def inspect(task):
        split, fold, train, held = task
        _, _, fit = evaluate(winner, "raw", split, fold, train, held, columns, fixed=params[fold])
        x = held[columns].to_numpy(dtype=float)
        y = held.raw_y.to_numpy(dtype=int)
        reference = average_precision_score(y, fit.prediction(x)[0])
        cells = list(held.groupby(["tool", "level", "stripped"], sort=False).indices.values())
        records = []
        for name, indices in group_columns.items():
            for repeat in range(10):
                rng = np.random.default_rng(SEED + 100*fold + repeat)
                permuted = x.copy()
                for cell in cells:
                    permuted[np.ix_(cell, indices)] = x[np.ix_(rng.permutation(cell), indices)]
                ap = average_precision_score(y, fit.prediction(permuted)[0])
                records.append({"instruction_group": name, "fold": fold, "repeat": repeat,
                                "ap_loss": reference - ap})
        return records

    folds = [row for row in splits(headline, False) if row[0] == "function"]
    with threadpool_limits(limits=1):
        subsets = jobs(folds, inspect, min(len(folds), workers), "instruction subgroups")
    pd.DataFrame([row for fold in subsets for row in fold]).sort_values(
        ["instruction_group", "fold", "repeat"]).to_csv(out / "instruction_subgroups.csv", index=False)

    cases = json.loads((results / "case_studies.json").read_text())
    context = []
    keys = ["record", "tool", "level", "stripped"]
    for case in cases:
        matches = headline
        for key in keys:
            matches = matches[matches[key].eq(case[key])]
        row = matches.iloc[0]
        context.append({**{key: case[key] for key in [*keys, "case"]}, "instructions": int(row.cfg_instructions),
                        "c_lines": int(row.c_lines)})
    pd.DataFrame(context).to_csv(out / "case_context.csv", index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--out", type=Path, default=Path("runs/review-diagnostics"))
    parser.add_argument("--jobs", type=int, default=5)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    failure_tables(args.run_dir, args.out)
    instruction_importance(args.run_dir, args.out, args.jobs)


if __name__ == "__main__":
    main()
