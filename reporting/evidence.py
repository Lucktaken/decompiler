"""Export small, source-free evidence files for the private project repository."""

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from features.extract import schema
from .deliverables import conditional_metrics, load, value
from .report_content import NAMES

TABLES = ("comparison.csv", "paired_differences.csv", "repository_macro.csv", "reliability.csv", "coverage.csv",
          "permutation.csv", "ablation.csv", "transfer.csv", "size_transfer.csv", "router.json", "selections.json",
          "readability_design.json", "readability_results.json", "winner.json")


def write(run, out):
    out.mkdir(parents=True, exist_ok=True)
    s, audit, _, models, _, _, _, _ = load(run)
    result = run / "results"
    for name in TABLES:
        path = result / name
        if path.exists():
            shutil.copyfile(path, out / name)
    for name in ("acceptance.json", "feature_audit.json", "label_audit.csv", "counts.csv", "folds.csv", "split_overlap.json"):
        shutil.copyfile(run / name, out / name)
    for name in ("verified_twins.json", "roundtrip_rerun.json"):
        supplement = run.parent / "acceptance-supplement" / name
        if supplement.exists():
            shutil.copyfile(supplement, out / name)
    memory = run.parent / "acceptance-supplement" / "memory"
    if all((memory / name).exists() for name in ("resource.json", "outcomes.json")):
        probe = {**json.loads((memory / "outcomes.json").read_text()), **json.loads((memory / "resource.json").read_text())}
        (out / "ghidra_resource_probe.json").write_text(json.dumps(probe, indent=2) + "\n", encoding="utf-8")
    extension_manifest = run.parent / "size_transfer" / "manifest.json"
    if extension_manifest.exists():
        shutil.copyfile(extension_manifest, out / "size_transfer_manifest.json")
    # Retain deidentified outcomes and numeric predictors for the course
    # handoff. The explicit column lists exclude the input/output examples,
    # the source paths, validation logs, and the recovered text.
    key = ["record", "split", "body_hash", "level", "stripped", "tool"]
    outcomes = ["raw_status", "raw_y", "raw_compilable", "raw_n_pass", "raw_y5", "shimmed_status", "shimmed_y",
                "shimmed_compilable"]
    pd.read_parquet(run / "labels.parquet", columns=key+outcomes).to_parquet(out / "labels.parquet", index=False)
    pd.read_parquet(run / "features.parquet", columns=key+list(schema())).to_parquet(out / "features.parquet", index=False)
    conditional_metrics(pd.read_parquet(result / "predictions.parquet")).to_csv(out / "condition_metrics.csv", index=False)
    audit["evidence"].pop("rerun", None)
    (out / "label_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    cases = json.loads((result / "case_studies.json").read_text(encoding="utf-8"))
    for row in cases:
        row.pop("candidate_excerpt")
    (out / "case_studies.json").write_text(json.dumps(cases, indent=2) + "\n", encoding="utf-8")
    summary = ["# Measured project results", "",
               "Full ExeBench evaluation on Voyager. See the final report for the label and split protocol.", "",
               f"The main matrix planned {s['matrix']:,} rows across {s['dev_records']+s['valid_records']:,} functions. "
               f"We verified {s['twins']:,} binary twins and excluded {s['overlap']:,} final records with development overlap. "
               f"The headline evaluation used {s['headline_cells']} development cells after the 10%-90% pass-rate gate.", "",
               "| Function-grouped development | Rows | Passes | ROC-AUC | Average precision |", "| --- | ---: | ---: | ---: | ---: |"]
    headline = models[(models.target == "raw") & (models.split == "function")].sort_values("pr_auc", ascending=False)
    for row in headline.itertuples():
        summary.append(f"| {NAMES[row.model]} | {row.n:,} | {row.positive:,} | {value(row.roc_auc)} | {value(row.pr_auc)} |")
    summary += ["", f"{s['model']} was selected by development AP. Its grouped AUC was {s['dev_auc']} "
                f"(95% repository bootstrap interval {s['dev_auc_ci']}). Its clean final test had {s['final_n']:,} rows, "
                f"AUC {s['final_auc']} and AP {s['final_ap']}. AUC among already-compilable development rows was {s['sem_auc']}.", "",
                f"At 70% coverage, the pass-rate difference against the cell base rate ranged from "
                f"{s['coverage_min']} to {s['coverage_max']} percentage points. "
                f"The router passed {s['router_rate']} versus {s['fixed_rate']} for the fixed comparator across {s['router_n']:,} pairs. "
                f"The absolute gain was {s['router_delta']} points (95% interval {s['router_delta_ci']}). "
                f"The oracle gap was {s['oracle_gap']} points and the share closed was {s['share_closed']}.", "",
                f"{s['transfer_summary']} The packet generation identified 120 main outputs and ten practice items. "
                "See the report for the status of the independent human ratings.", "",
                "This directory contains numeric predictors and outcome statuses. Original and recovered code, binaries, "
                "I/O examples, validator traces, and annotation keys are held in the private experiment cache. "
                "`make results` regenerates the statistics and figures.", ""]
    (out / "README.md").write_text("\n".join(summary), encoding="utf-8")
    pitch = ("# Poster pitch\n\n"
             "Decompilers can return plausible C that fails when you test it. We asked whether you can predict that from the output alone. "
             f"We built {s['dev_records']+s['valid_records']:,} ExeBench functions and checked whether recovered C recompiled and passed ten tests. "
             f"We compared four classifiers using static features and held entire functions out of training. The best model reached "
             f"ROC-AUC {s['dev_auc']} in grouped validation and {s['final_auc']} on the clean final set. "
             f"At seventy percent coverage, the best setting gained {s['coverage_max']} percentage points. "
             f"Routing between Ghidra and RetDec gained {s['router_delta']} points over the fixed tool. Our results show where confidence can help prioritize tests.\n")
    (out / "POSTER_PITCH.md").write_text(pitch, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    write(args.run_dir, args.out)


if __name__ == "__main__":
    main()
