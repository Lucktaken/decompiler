"""Retest extra-return rejections and refit the router on the matched pairs."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from threadpoolctl import threadpool_limits

from features.extract import schema
from label.dataset import load_split
from label.harness import RETURN_PRESENCE_ERROR, AdapterError, adapt, compile_run
from label.pipeline import LABELED
from .experiment import jobs, load
from .policy import PAIR, router_fold, router_stats


def evaluate_row(row, record, run, scratch):
    result = {"row_id": row.row_id, "record": row.record, "level": row.level,
              "stripped": bool(row.stripped), "tool": row.tool, "strict_status": row.raw_status}
    recovered = (run / row.target_c).read_text(encoding="utf-8")
    try:
        source = adapt(record, recovered, row.tool, ignore_extra_return=True)
    except AdapterError as error:
        return {**result, "eligible_to_ignore": bool(not record.spec["returnvarname"]),
                "relaxed_status": "compile_fail", "reason": str(error)}
    runner = run / "work" / "runner.o"
    with TemporaryDirectory(dir=scratch) as work:
        initial = compile_run(record, source, Path(work), "relaxed", runner)
        if initial["cases"]:
            repeat = compile_run(record, source, Path(work), "repeat", runner)
            if [c["status"] for c in initial["cases"]] != [c["status"] for c in repeat["cases"]]:
                return {**result, "eligible_to_ignore": True, "relaxed_status": "nondeterministic", "reason": "case status changed on rerun"}
    status = initial["status"]
    return {**result, "eligible_to_ignore": True, "relaxed_status": status,
            "reason": "observed in the relaxed adapter"}


def per_tool_rates(frame):
    return {tool: {"n": len(rows), "pass": int(rows.raw_y.sum()), "pass_rate": float(rows.raw_y.mean())}
            for tool, rows in frame.groupby("tool")}


def policies(frame, winner, workers):
    result = jobs(range(5), lambda fold: router_fold(frame, fold, winner, list(schema())),
                  min(workers, 5), "sensitivity router folds")
    return pd.concat(result, ignore_index=True).sort_values(PAIR).reset_index(drop=True)


def summarize_rules(strict, changes, winner, workers, bootstrap):
    relabels = changes.set_index("row_id").relaxed_status.map(LABELED)
    unstable = set(relabels[relabels.isna()].index)
    relaxed = strict.loc[~strict.row_id.isin(unstable)].copy()
    revised = relaxed.row_id.isin(relabels.index)
    relaxed.loc[revised, "raw_y"] = relaxed.loc[revised, "row_id"].map(relabels)
    strict = strict.loc[~strict.row_id.isin(unstable)]
    with threadpool_limits(limits=1):
        strict_pairs = policies(strict, winner, workers)
        relaxed_pairs = policies(relaxed, winner, workers)
    if not strict_pairs[PAIR + ["fold"]].equals(relaxed_pairs[PAIR + ["fold"]]):
        raise ValueError("strict and relaxed routing must use the same pairs and folds")
    return {
        "policy": "Discard an extra inferred result only when ExeBench expects no return. Keep the primary strict labels.",
        "split": "test_real", "model": winner, "bootstrap": bootstrap,
        "return_presence_rejections": {tool: len(part) for tool, part in changes.groupby("tool")},
        "discardable_returns": {tool: int(part.eligible_to_ignore.sum()) for tool, part in changes.groupby("tool")},
        "new_passes": {tool: int(part.relaxed_status.eq("pass").sum()) for tool, part in changes.groupby("tool")},
        "excluded_unstable_or_harness_rows": len(unstable),
        "strict": {"development": per_tool_rates(strict), "paired": router_stats(strict_pairs, bootstrap)},
        "relaxed": {"development": per_tool_rates(relaxed), "paired": router_stats(relaxed_pairs, bootstrap)},
    }


def run_sensitivity(run, data, out, workers, bootstrap, cached=None):
    out.mkdir(parents=True, exist_ok=True)
    features, _, _ = load(run)
    strict = features.loc[features.split.eq("test_real")].copy()
    suspects = strict[strict.raw_status.eq("compile_fail") & strict.raw_detail.eq(RETURN_PRESENCE_ERROR)]
    keys = ["row_id", "record", "level", "stripped", "tool", "strict_status"]
    if cached is None:
        records = {row.id: row for row in load_split(data, "test_real")}
        # Each candidate is compiled and run in its own disposable directory.
        rows = jobs(list(suspects.itertuples()), lambda row: evaluate_row(row, records[row.record], run, out),
                    workers, "return rule reruns")
        changes = pd.DataFrame(rows, columns=[*keys, "eligible_to_ignore", "relaxed_status", "reason"])
    else:
        changes = pd.read_csv(cached)
        original = suspects.rename(columns={"raw_status": "strict_status"})[keys]
        if not original.sort_values("row_id").reset_index(drop=True).equals(changes[keys].sort_values("row_id").reset_index(drop=True)):
            raise ValueError("cached rerun outcomes do not match the frozen return-presence rejections")
    changes.sort_values("row_id").to_csv(out / "return_sensitivity_rows.csv", index=False)
    winner = json.loads((run / "results" / "winner.json").read_text())["model"]
    summary = summarize_rules(strict, changes, winner, workers, bootstrap)
    (out / "return_sensitivity.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, default=Path("runs/return-sensitivity"))
    parser.add_argument("--jobs", type=int, default=10)
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--cached-outcomes", type=Path, help="reuse the saved execution outcomes without recompiling")
    args = parser.parse_args()
    run_sensitivity(args.run_dir.resolve(), args.data, args.out.resolve(), args.jobs, args.bootstrap, args.cached_outcomes)


if __name__ == "__main__":
    main()
