"""Review a seeded sample of original-function reference exclusions."""

import argparse
import json
import random
from pathlib import Path

import pandas as pd

from .dataset import ARRAY, load_split
from .pipeline import SEED

SAMPLE = 50


def reference_population(run, data):
    index = pd.read_csv(run / "index.csv")
    gate = index[index.status.isin(["eligible", "reference_mismatch"])].copy()
    records = {r.id: r for split in sorted(gate.split.unique()) for r in load_split(data, split)}
    attributes = []
    for record_id in sorted(gate.record.unique()):
        record = records[record_id]
        result, *params = record.data["signature"]
        array = any(ARRAY.fullmatch(record.types[arg]) for arg in record.args)
        pointer = array or any("*" in arg or "[" in arg for arg in params)
        return_shape = "pointer" if "*" in result else "void" if result == "void" else "value"
        attributes.append({"record": record.id, "source_lines": len(record.source.splitlines()),
                           "array_argument": array, "pointer_argument": pointer, "return_shape": return_shape})
    # Records with unsupported signatures have already been removed by the gate.
    return gate.merge(pd.DataFrame(attributes), on="record", validate="many_to_one"), records


def seeded_sample(population):
    rejected = sorted(population.loc[population.status.eq("reference_mismatch"), "key"])
    return random.Random(SEED).sample(rejected, min(SAMPLE, len(rejected)))


def summarize(population):
    summary = {}
    for status, group in population.groupby("status"):
        shapes = group.return_shape.value_counts()
        summary[status] = {
            "attempts": len(group), "functions": group.record.nunique(),
            "median_source_lines": float(group.source_lines.median()),
            "pointer_argument_rate": float(group.pointer_argument.mean()),
            "array_argument_rate": float(group.array_argument.mean()),
            "return_shapes": {str(shape): int(n) for shape, n in shapes.items()},
            "status_counts": {str(k): int(v) for k, v in group.reference_status.fillna("before_reference").value_counts().items()},
        }
    return summary


def shape(obj):
    if isinstance(obj, (list, str, dict)):
        return f"{type(obj).__name__}[{len(obj)}]"
    return obj


def briefs(run, records, population, sample, start, end):
    by_key = population.set_index("key")
    for i, key in list(enumerate(sample, 1))[start-1:end]:
        row = by_key.loc[key]
        record = records[row.record]
        path = run / "work" / "build" / key / "reference.json"
        state = json.loads(path.read_text()) if path.is_file() else {}
        print(f"#{i:02} {key} | {row.reference_status} | signature {record.data['signature']} | tags {record.types}")
        if not state.get("cases"):
            print(str(row.detail if not state else state.get("detail", ""))[:520])
        for n, trace in enumerate(state.get("cases", [])):
            if trace["status"] != "pass":
                pair = record.pairs[n]
                print(f"  case {n + 1}: {trace['status']}; inputs { {k: shape(v) for k, v in pair['input'].items()} }; "
                      f"affected {trace.get('mismatches', [])}; signal {trace.get('signal', '')}")
                break
        print(" ".join(record.source.split())[:840], end="\n\n")


def write_summary(population, sample, notes, destination):
    annotated = pd.read_csv(notes)
    if annotated.key.duplicated().any() or set(annotated.key) != set(sample):
        raise ValueError("each sampled reference attempt must have one audit note")
    if annotated[["category", "observation"]].isna().any().any():
        raise ValueError("the reference review requires a category and observation for every sampled row")
    result = {
        "sampling": {"seed": SEED, "n": len(sample), "unit": "function/optimization-level attempt",
                     "method": "simple random sample of sorted reference-exclusion keys; manual review of source, input shapes and traces"},
        "population": summarize(population),
        "sample_categories": {str(k): int(v) for k, v in annotated.category.value_counts().items()},
    }
    destination.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--out", type=Path, default=Path("runs/reference_review.json"))
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=SAMPLE)
    args = parser.parse_args()
    population, records = reference_population(args.run_dir, args.data)
    sample = seeded_sample(population)
    if args.notes:
        write_summary(population, sample, args.notes, args.out)
    else:
        print(json.dumps(summarize(population)), end="\n\n")
        briefs(args.run_dir, records, population, sample, args.start, args.end)


if __name__ == "__main__":
    main()
