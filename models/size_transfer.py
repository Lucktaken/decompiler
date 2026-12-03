"""Optional out-of-setting evaluation on 300 presampled Os functions."""

import argparse
import json
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from features.extract import schema
from .experiment import evaluate, load, point


def analyze(run, extension):
    all_labeled, _, folds = load(run)
    winner = json.loads((run / "results" / "winner.json").read_text())["model"]
    os_rows = pd.read_parquet(extension / "features.parquet").merge(
        folds[["record", "fold_function"]], on="record", validate="many_to_one")
    os_rows = os_rows.sort_values(["record", "stripped"]).reset_index(drop=True).reset_index(names="row_id")
    columns = [name for name in schema() if name not in {"meta_o3", "meta_retdec"}]
    dev = all_labeled[(all_labeled.split == "test_real") & (all_labeled.tool == "ghidra")]
    results = []
    with threadpool_limits(limits=1):
        for level in ("O0", "O3"):
            predictions = []
            for fold in range(5):
                train = dev[(dev.level == level) & (dev.fold_function != fold)]
                held = os_rows[os_rows.fold_function == fold]
                prediction, _, _ = evaluate(winner, "raw", "function", fold, train, held, columns)
                predictions.append(prediction)
            results.append(point(pd.concat(predictions), f"{level}_to_Os"))
    pd.DataFrame(results).to_csv(run / "results" / "size_transfer.csv", index=False)
    print(pd.DataFrame(results).to_string(index=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--extension", type=Path, default=Path("runs/size_transfer"))
    args = parser.parse_args()
    analyze(args.run_dir, args.extension)


if __name__ == "__main__":
    main()
