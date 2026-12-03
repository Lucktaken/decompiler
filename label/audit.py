"""Summarize the label matrix and freeze the development cell gate."""

import argparse
import json
import math
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

CELL = ["tool", "level", "stripped"]
SEMANTIC_FAILURES = {"timeout", "crash", "output_mismatch"}


def wilson(k, n):
    if not n:
        return [None, None]
    p, z = k / n, 1.95996398454
    denominator = 1 + z*z/n
    center = (p + z*z/(2*n)) / denominator
    radius = z * math.sqrt((p*(1-p)+z*z/(4*n))/n) / denominator
    return [max(0, center-radius), min(1, center+radius)]


def summarize(run):
    labels = pd.read_parquet(run / "labels.parquet")
    index = pd.read_csv(run / "index.csv")
    interface = json.loads((run / "interface.json").read_text())
    rows = []
    for (split, *cell), group in labels.groupby(["split", *CELL], sort=True):
        raw = group[group.raw_y.notna()]
        n, pos = len(raw), int(raw.raw_y.sum())
        r = {"split": split, **dict(zip(CELL, cell)), "attempted": len(group), "labeled": n, "pass": pos,
             "pass_rate": pos / n if n else None, "pass_wilson": wilson(pos, n),
             "compile_fail": int((raw.raw_status == "compile_fail").sum()),
             "semantic_fail": int(raw.raw_status.isin(SEMANTIC_FAILURES).sum()),
             "outcomes": {str(k): int(v) for k, v in group.raw_status.value_counts().items()}}
        subset = raw[raw.shimmed_y.notna()]
        r["shim_comparable"] = len(subset)
        r["shim_agree"] = int((subset.raw_y == subset.shimmed_y).sum())
        r["shim_0_to_1"] = int(((subset.raw_y == 0) & (subset.shimmed_y == 1)).sum())
        r["shim_1_to_0"] = int(((subset.raw_y == 1) & (subset.shimmed_y == 0)).sum())
        r["shim_repair_share"] = r["shim_0_to_1"] / max(1, int((subset.raw_y == 0).sum()))
        r["five_pass"] = int(raw.raw_y5.sum())
        r["five_disagree"] = int((raw.raw_y5 != raw.raw_y).sum())
        r["five_kappa"] = float(cohen_kappa_score(raw.raw_y, raw.raw_y5)) if raw.raw_y.nunique() > 1 else None
        r["five_examples"] = raw.loc[raw.raw_y5 != raw.raw_y, "record"].head(3).tolist()
        rows.append(r)
    dev_cells = [tuple(r[k] for k in CELL) for r in rows if r["split"] == "test_real"
                 and r["pass_rate"] is not None and .10 <= r["pass_rate"] <= .90]
    target = "binary_pass" if len(dev_cells) >= 2 else "fraction_passed"
    accepted = index[index.status == "eligible"]
    evidence = {
        "reference": {str(k): int(v) for k, v in index.status.value_counts().items()},
        "reference_failures": {str(k): int(v) for k, v in index.loc[index.status == "reference_mismatch",
                                                                      "reference_status"].fillna("build_or_symbol").value_counts().items()},
        "reference_cases_passed": int(index.reference_pass_cases.sum()),
        "verified_twins": int(index.text_identical.count()),
        "verified_both_levels": int((index[index.text_identical.notna()].groupby("record")["level"].nunique() == 2).sum()),
        "eligible_functions": int(accepted.record.nunique()),
        "interfaces": {split: {"total": len(group), "supported": sum(value["supported"] for value in group),
                               "reasons": dict(pd.Series([reason for value in group for reason in value["reasons"]],
                                                         dtype=str).value_counts().astype(int))}
                       for split in sorted({name.rsplit("_", 1)[0] for name in interface})
                       for group in [[value for name, value in interface.items() if name.startswith(split + '_')]]},
        "target_extractions": {tool: {"found": int(part.target_c.notna().sum()),
                                      "decompiled": int((part.decompiler_status == "ok").sum())}
                               for tool, part in labels.groupby("tool")},
        "rerun": json.loads((run / "determinism.json").read_text()),
    }
    matched = labels.pivot(index=["record", "level", "stripped"], columns="tool", values="target_c")
    evidence["both_targets_found"] = int(matched.dropna().shape[0]) if matched.shape[1] == 2 else 0
    matched = labels.pivot(index=["record", "level", "stripped"], columns="tool", values="raw_compilable")
    evidence["both_raw_compile_functions"] = int(matched[matched.ghidra.eq(True) & matched.retdec.eq(True)].reset_index().record.nunique()) if "retdec" in matched else 0
    flags = {"target": target, "headline_cells": [dict(zip(CELL, cell)) for cell in dev_cells], "cells": rows,
             "evidence": evidence}
    (run / "label_audit.json").write_text(json.dumps(flags, indent=2, default=int, allow_nan=False) + "\n")
    pd.DataFrame(rows).drop(columns=["outcomes", "five_examples"]).to_csv(run / "label_audit.csv", index=False)
    print(f"{len(labels)} matrix rows, {len(dev_cells)} development cells pass 10%-90%; target = {target}", flush=True)
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    args = parser.parse_args()
    summarize(args.run_dir)


if __name__ == "__main__":
    main()
