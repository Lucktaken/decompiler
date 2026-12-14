"""Compare a `make reproduce` refit with the committed model comparison.

Sample sizes must match exactly, and the selected model must stay the same.
Scores may move a little across platforms, so each check has a tolerance.
The README records how far a Windows refit moved; these limits sit just above that.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

KEY = ["target", "split", "model"]
COUNTS = ["n", "positive", "functions", "repositories"]
BASELINES = {"tool", "size", "level", "prior"}


def tolerance(target, model):
    if model in BASELINES:
        return .001
    if target == "semantic":  # compilable-only rows have few failures, so scores move more
        return .08
    return .005 if model == "forest" else .03


def compare(evidence, reproduced):
    expected = pd.read_csv(evidence / "comparison.csv")
    actual = pd.read_csv(reproduced / "comparison.csv")
    joined = expected.merge(actual, on=KEY, suffixes=("_expected", "_actual"), how="outer", indicator=True)
    problems = [f"{'missing from refit' if row._merge == 'left_only' else 'not in evidence'}: "
                f"{row.target}/{row.split}/{row.model}" for row in joined[joined._merge != "both"].itertuples()]
    joined = joined[joined._merge == "both"]
    for row in joined.itertuples():
        name = f"{row.target}/{row.split}/{row.model}"
        for column in COUNTS:
            want, got = getattr(row, column+"_expected"), getattr(row, column+"_actual")
            if want != got:
                problems.append(f"{name}: {column} {got} != {want}")
        limit = tolerance(row.target, row.model)
        for column in ("roc_auc", "pr_auc"):
            want, got = getattr(row, column+"_expected"), getattr(row, column+"_actual")
            if abs(want-got) > limit:
                problems.append(f"{name}: {column} {got:.4f} differs from {want:.4f} by more than {limit}")
    want = json.loads((evidence / "winner.json").read_text())["model"]
    got = json.loads((reproduced / "winner.json").read_text())["model"]
    if want != got:
        problems.append(f"selected model {got} != {want}")
    return joined, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path("evidence"))
    parser.add_argument("--reproduced", type=Path, required=True)
    args = parser.parse_args()
    joined, problems = compare(args.evidence, args.reproduced)
    for column in ("roc_auc", "pr_auc"):
        joined["diff_"+column] = (joined[column+"_expected"]-joined[column+"_actual"]).abs()
    print(f"Compared {len(joined)} rows. Largest score differences:")
    print(joined.groupby(["target", "model"])[["diff_roc_auc", "diff_pr_auc"]].max().round(4).to_string())
    if problems:
        print(f"\n{len(problems)} problem(s):")
        print("\n".join(problems))
        sys.exit(1)
    print("\nThe refit matches the committed evidence.")


if __name__ == "__main__":
    main()
