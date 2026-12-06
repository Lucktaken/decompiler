"""Produce an evidence record for the harness acceptance criteria in TODO.md."""

import argparse
import json
import random
import re
from pathlib import Path

import pandas as pd

from .dataset import load_split
from .pipeline import SEED


def check(run, data_dir):
    index = pd.read_csv(run / "index.csv")
    labels = pd.read_parquet(run / "labels.parquet")
    audit = json.loads((run / "label_audit.json").read_text())
    rng = random.Random(SEED)
    by_id = {r.id: r for r in load_split(data_dir, "test_real")}
    # Draw across the already-audited symbol classes, using the original dataset
    # only for this test. Preserve failed symbol checks in the denominator.
    candidates = {"static": [], "inline": [], "external": []}
    for record, rows in index[index.split == "test_real"].groupby("record"):
        if rows.status.eq("unsupported_interface").all():
            continue
        header = re.sub(r"(?m)^\s*#.*$", "", by_id[record].source).split("{", 1)[0]
        if re.search(r"\b(?:inline|__inline|__inline__)\b", header):
            group = "inline"
        elif re.search(r"\bstatic\b", header):
            group = "static"
        else:
            group = "external"
        candidates[group].append((record, bool(rows.text_identical.notna().all()), group))
    twin_sample = [item for group, count in [("external", 20), ("static", 15), ("inline", 15)]
                   for item in rng.sample(candidates[group], min(count, len(candidates[group])))]

    cases, eligible = [], []
    for row in index[index.reference_status.notna()].itertuples():
        path = run / "work" / "build" / row.key / "reference.json"
        result = json.loads(path.read_text())
        for case, actual in enumerate(result["cases"]):
            item = (row.key, case, actual["status"])
            cases.append(item)
            if row.status == "eligible":
                eligible.append(item)
    unfiltered = rng.sample(cases, min(200, len(cases)))
    eligible_sample = rng.sample(eligible, min(200, len(eligible)))
    decompiled = labels[labels.decompiler_status == "ok"]
    extraction = {}
    for tool, group in decompiled.groupby("tool"):
        sample = group.sample(n=min(100, len(group)), random_state=SEED)
        extraction[tool] = {"selected": len(sample), "found": int(sample.target_c.notna().sum())}
    rerun = audit["evidence"]["rerun"]
    rerun_functions = {re.search(r"(?:test|valid)_real_\d+", r["result"])[0] for r in rerun}
    report = {"build_twins": {"tested": len(twin_sample), "pass_both_levels": sum(v for _, v, _ in twin_sample),
                              "classes": {g: sum(group == g for _, _, group in twin_sample) for g in candidates},
                              "record_ids": [k for k, _, _ in twin_sample]},
              "marshal_unfiltered": {"tested": len(unfiltered), "passed": sum(status == "pass" for _, _, status in unfiltered)},
              "marshal_label_eligible": {"tested": len(eligible_sample), "passed": sum(status == "pass" for _, _, status in eligible_sample)},
              "paired_raw_compilable_functions": audit["evidence"]["both_raw_compile_functions"],
              "extraction": extraction,
              "stability": {"rows": len(rerun), "functions": len(rerun_functions), "disagreements": sum(r["cases_match"] is False for r in rerun)},
              "harness_error_rows": int(labels.raw_status.eq("harness_error").sum()),
              "matrix_rows": len(labels)}
    (run / "acceptance.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    check(args.run_dir, args.data)


if __name__ == "__main__":
    main()
