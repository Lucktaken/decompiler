"""Refit the grouped comparison from the committed, source-free evidence."""

import argparse
from pathlib import Path

import pandas as pd

from features.extract import schema
from .experiment import evaluation_frames, fit_comparison

KEY = ["record", "split", "body_hash", "level", "stripped", "tool"]


def load_evidence(directory):
    features = pd.read_parquet(directory / "features.parquet", columns=KEY + list(schema()))
    labels = pd.read_parquet(directory / "labels.parquet", columns=KEY + ["raw_y", "raw_status", "raw_compilable"])
    labels = labels[labels.raw_y.notna()]
    joined = features.merge(labels, on=KEY, validate="one_to_one")
    if len(joined) != len(features) or len(joined) != len(labels):
        raise ValueError("committed feature/label keys differ")
    folds = pd.read_csv(directory / "folds.csv")
    source = folds[["record", "split", "body_hash", "repo"]]
    joined = joined.merge(source, on=["record", "split", "body_hash"], validate="many_to_one")
    if len(joined) != len(features):
        raise ValueError("committed folds do not match the data")
    # These run-cache paths are used by case-study export, not by model fitting.
    joined = joined.assign(target_c=None, result=None)
    return evaluation_frames(joined, folds, directory / "label_audit.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path("evidence"))
    parser.add_argument("--out", type=Path, default=Path("runs/reproduced"))
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--bootstrap", type=int, default=1000)
    args = parser.parse_args()
    if args.out.resolve() == args.evidence.resolve():
        parser.error("write the reproduction to a separate directory")
    _, headline, _ = load_evidence(args.evidence)
    table, _, _, _ = fit_comparison(headline, args.out, list(schema()), args.bootstrap, args.jobs)
    print(table[["target", "split", "model", "n", "positive", "roc_auc", "pr_auc"]].to_string(index=False))


if __name__ == "__main__":
    main()
