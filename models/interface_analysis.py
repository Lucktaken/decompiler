"""Audit adapter rejections and refit on the development rows that remain."""

import argparse
import json
from functools import cache
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from features.extract import schema
from label.dataset import load_split
from label.harness import ADAPTER_REASONS
from label.parse_c import declarator_name, definitions, function_declarator, function_parameters, nodes
from .experiment import evaluate, jobs, load
from .metrics import model_stats
from .reproduce import load_evidence

KEY = ["record", "split", "tool", "level", "stripped"]


def recovered_arity(path):
    found = list(definitions(path.read_bytes()))
    if len(found) != 1:
        return None
    declarator = function_declarator(found[0][0].child_by_field_name("declarator"))
    if declarator is None:
        return None
    params = function_parameters(declarator)
    if any(param.type != "parameter_declaration" for param in params):
        return None
    return len(params)


def source_references(record):
    """Count expected argument names mentioned in the original C body."""
    matches = [(node, body) for node, name, body in definitions(record.source.encode())
               if name.text.decode() == record.name]
    if len(matches) != 1:
        return None
    node, body = matches[0]
    declarator = function_declarator(node.child_by_field_name("declarator"))
    if declarator is None or body.has_error:
        return None
    params = function_parameters(declarator)
    names = [declarator_name(param.child_by_field_name("declarator")) for param in params]
    expected = {arg.encode() for arg in record.args}
    if len(names) != len(expected) or any(name is None for name in names) or {name.text for name in names} != expected:
        return None
    mentioned = {node.text for node in nodes(body) if node.type == "identifier"}
    return len(mentioned & expected)


def arity_category(expected, inferred, referenced):
    if inferred is None or inferred == expected:
        return "unsupported_parameter_list"
    if inferred > expected:
        return "extra_arguments"
    if referenced is None:
        return "source_reference_unknown"
    if inferred >= referenced:
        return "compatible_with_unreferenced_arguments"
    return "fewer_slots_than_source_references"


def export_rejections(run, data):
    columns = KEY + ["raw_status", "raw_detail", "raw_y", "target_c"]
    labels = pd.read_parquet(run / "labels.parquet", columns=columns)
    labeled = labels[labels.raw_y.notna()].set_index(KEY, verify_integrity=True)
    rejected = labeled[labeled.raw_status.eq("compile_fail") & labeled.raw_detail.isin(ADAPTER_REASONS)]
    records = {record.id: record for split in sorted(rejected.index.unique("split")) for record in load_split(data, split)}

    @cache
    def arity(candidate):
        return recovered_arity(run / candidate)

    @cache
    def references(record_id):
        return source_references(records[record_id])

    rows = []
    for key, row in rejected.iterrows():
        record_id, split, tool, level, stripped = key
        record = records[record_id]
        reason = ADAPTER_REASONS[row.raw_detail]
        entry = {**dict(zip(KEY, key)), "adapter_reason": reason, "expected_arguments": len(record.args)}
        if reason == "return_presence":
            entry["detail"] = "missing_required_return" if record.spec["returnvarname"] else "extra_return_for_void"
        if reason == "argument_count":
            inferred = arity(row.target_c)
            referenced = references(record_id)
            entry.update(inferred_arguments=inferred, source_referenced_arguments=referenced,
                         detail=arity_category(len(record.args), inferred, referenced))
            twin = (record_id, split, tool, "O0", stripped)
            if level == "O3" and twin in labeled.index:
                entry["o0_matching_arity"] = arity(labeled.at[twin, "target_c"]) == len(record.args)
        rows.append(entry)
    columns = KEY + ["adapter_reason", "detail", "expected_arguments", "inferred_arguments",
                     "source_referenced_arguments", "o0_matching_arity"]
    frame = pd.DataFrame(rows, columns=columns)
    numbers = ["expected_arguments", "inferred_arguments", "source_referenced_arguments"]
    return frame.astype({**{name: "Int64" for name in numbers}, "o0_matching_arity": "boolean"}).sort_values(KEY)


def exclusion_comparison(headline, rejections, winner, workers, bootstrap):
    dev = headline[headline.split.eq("test_real")].merge(rejections[KEY + ["adapter_reason"]],
                                                         on=KEY, how="left", validate="one_to_one")
    if not dev.loc[dev.adapter_reason.notna(), "raw_y"].eq(0).all():
        raise ValueError("adapter rejections must be failures in the strict development labels")
    cohorts = {
        "full": dev,
        "without_return_presence": dev[~dev.adapter_reason.eq("return_presence")],
        "without_argument_count": dev[~dev.adapter_reason.eq("argument_count")],
    }
    columns = list(schema())

    def fit(task):
        name, frame, fold = task
        train, held = frame[frame.fold_function != fold], frame[frame.fold_function == fold]
        prediction, _, _ = evaluate(winner, "raw", "function", fold, train, held, columns)
        return prediction.assign(cohort=name)

    tasks = [(name, frame, fold) for name, frame in cohorts.items() for fold in sorted(frame.fold_function.unique())]
    with threadpool_limits(limits=1):
        predictions = pd.concat(jobs(tasks, fit, workers, "interface exclusion fits"), ignore_index=True)
        rows = []
        for name, part in predictions.groupby("cohort", sort=False):
            groups = [("pooled", part), *part.groupby("tool")]
            for tool, group in groups:
                summary, _ = model_stats(group, bootstrap)
                metrics = ["n", "positive", "roc_auc", "roc_auc_lo", "roc_auc_hi", "pr_auc", "pr_auc_lo", "pr_auc_hi"]
                rows.append({"cohort": name, "tool": tool, **{metric: summary[metric] for metric in metrics}})
    return pd.DataFrame(rows).sort_values(["cohort", "tool"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path("evidence"))
    parser.add_argument("--run-dir", type=Path, help="also export adapter rejections from a frozen raw run")
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, default=Path("runs/interface-analysis"))
    parser.add_argument("--jobs", type=int, default=10)
    parser.add_argument("--bootstrap", type=int, default=1000)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.run_dir is not None:
        rejections = export_rejections(args.run_dir, args.data)
        rejections.to_csv(args.out / "adapter_rejections.csv", index=False)
        _, headline, _ = load(args.run_dir)
        configuration = args.run_dir / "results" / "winner.json"
    else:
        rejections = pd.read_csv(args.evidence / "adapter_rejections.csv")
        _, headline, _ = load_evidence(args.evidence)
        configuration = args.evidence / "winner.json"
    winner = json.loads(configuration.read_text(encoding="utf-8"))["model"]
    comparisons = exclusion_comparison(headline, rejections, winner, args.jobs, args.bootstrap)
    comparisons.to_csv(args.out / "interface_exclusions.csv", index=False)
    print(comparisons.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
