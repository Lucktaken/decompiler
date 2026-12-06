"""Export small, source-free evidence files for the private project repository."""

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from features.extract import schema
from .deliverables import ci, conditional_metrics, load, value
from .report_content import NAMES

TABLES = ("comparison.csv", "paired_differences.csv", "repository_macro.csv", "reliability.csv", "coverage.csv",
          "within_tool.csv", "permutation.csv", "ablation.csv", "transfer.csv", "size_transfer.csv", "router.json", "selections.json",
          "compile_breakdown.csv", "failure_mix.csv", "stripped_pairs.csv", "instruction_subgroups.csv", "case_context.csv",
          "adapter_rejections.csv", "interface_exclusions.csv",
          "reference_review.json", "return_sensitivity.json", "return_sensitivity_rows.csv",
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
        row.pop("candidate_excerpt", None)
    (out / "case_studies.json").write_text(json.dumps(cases, indent=2) + "\n", encoding="utf-8")
    summary = ["# Measured project results", "",
               "Full ExeBench evaluation on Voyager. The strict target is a drop-in replacement under the known original "
               "interface that passes all ten tests. ROC-AUC and average precision (AP) use pre-calibration scores.", "",
               f"The main matrix planned {s['matrix']:,} rows across {s['dev_records']+s['valid_records']:,} functions. "
               f"We verified {s['twins']:,} binary twins and excluded {s['overlap']:,} final records with development overlap. "
               f"The headline evaluation used {s['headline_cells']} development cells after the 10%-90% pass-rate gate.", "",
               f"For Ghidra, the selected {s['model_lower']} reached ROC-AUC {s['ghidra_dev_auc']} "
               f"({s['ghidra_dev_ci']}) in function-grouped development, {s['ghidra_sem_auc']} ({s['ghidra_sem_ci']}) "
               f"on compilable development outputs, and {s['ghidra_final_auc']} ({s['ghidra_final_ci']}) on the clean final set. "
               "The table below pools the headline cells from both tools. [Within-tool comparisons](within_tool.csv)", "",
               "| Function-grouped development | Rows | Passes | ROC-AUC | Average precision |", "| --- | ---: | ---: | ---: | ---: |"]
    headline = models[(models.target == "raw") & (models.split == "function")].sort_values("pr_auc", ascending=False)
    for row in headline.itertuples():
        summary.append(f"| {NAMES[row.model]} | {row.n:,} | {row.positive:,} | {value(row.roc_auc)} | {value(row.pr_auc)} |")
    summary += ["", f"Pooled grouped AUC was {s['dev_auc']} (95% repository bootstrap interval {s['dev_auc_ci']}). "
                f"The clean final test had {s['final_n']:,} Ghidra rows and AP {s['final_ap']}. "
                f"Pooled AUC among already-compilable development rows was {s['sem_auc']}.", "",
                f"At 70% coverage, the pass-rate difference against the cell base rate ranged from "
                f"{s['coverage_min']} to {s['coverage_max']} percentage points. "
                f"The router passed {s['router_rate']} versus {s['fixed_rate']} for the fixed comparator across {s['router_n']:,} pairs. "
                f"The absolute gain was {s['router_delta']} points (95% interval {s['router_delta_ci']}). "
                f"The oracle gap was {s['oracle_gap']} points and the share closed was {s['share_closed']}.", "",
                s["transfer_summary"], ""]
    if ref := s["review"].get("reference_review"):
        accepted = ref["population"]["eligible"]["attempts"]
        blocked = ref["population"]["reference_mismatch"]["attempts"]
        summary.extend([
            f"The reference gate excluded {blocked:,} of {accepted+blocked:,} supported function/level attempts "
            f"({blocked/(accepted+blocked):.2%}). The hand audit covers {ref['sampling']['n']} randomly selected exclusions. "
            "[Population and audit summary](reference_review.json) · [Sample notes](reference_audit_notes.csv)", "",
        ])
    if "interface_exclusions" in s["review"]:
        exclusions = s["review"]["interface_exclusions"].set_index(["cohort", "tool"])
        summary.extend([
            "For interface sensitivity, we refit on the original function folds after removing one rejection category "
            "from both training and held-out rows. [Row-level adapter reasons](adapter_rejections.csv) · "
            "[ROC-AUC, sample sizes, and intervals](interface_exclusions.csv)", "",
            "| Development cohort | Pooled ROC-AUC | Ghidra ROC-AUC | RetDec ROC-AUC |",
            "| --- | ---: | ---: | ---: |",
        ])
        for key, label in [("full", "Full strict cohort"), ("without_return_presence", "Exclude return presence"),
                           ("without_argument_count", "Exclude argument count")]:
            scores = [value(exclusions.loc[(key, tool), "roc_auc"]) for tool in ("pooled", "ghidra", "retdec")]
            summary.append(f"| {label} | " + " | ".join(scores) + " |")
        summary.append("")
    if sensitivity := s["review"].get("return_sensitivity"):
        strict, relaxed = (sensitivity[key]["paired"] for key in ("strict", "relaxed"))
        summary.extend([
            f"On {strict['n']:,} matched pairs, discarding extra inferred returns for void targets raised the RetDec pass "
            f"rate from {strict['retdec']:.1%} to {relaxed['retdec']:.1%}. The router's gain over the fixed tool was "
            f"{100*strict['gain']:+.2f} points under strict labels ({ci(strict['gain_ci'], 100, 2)}) and "
            f"{100*relaxed['gain']:+.2f} points under relaxed labels ({ci(relaxed['gain_ci'], 100, 2)}). "
            "[Both protocols](return_sensitivity.json) · [Rerun outcomes](return_sensitivity_rows.csv)", "",
            "[Compilation-stage breakdown](compile_breakdown.csv) · [Instruction permutation](instruction_subgroups.csv) "
            "· [Stripped twin outcomes](stripped_pairs.csv)", "",
        ])
    summary.extend([
        "This directory contains numeric predictors and outcome statuses. Original and recovered code, binaries, "
        "I/O examples, validator traces, and annotation keys are held in the private experiment cache. "
        "`make reproduce` refits the grouped comparison from this directory.", "",
    ])
    (out / "README.md").write_text("\n".join(summary), encoding="utf-8")
    pitch = ("# Poster pitch\n\n"
             "Decompilers can return plausible C that fails when you test it. We asked whether you can predict that from the output alone. "
             f"We used {s['dev_records']+s['valid_records']:,} ExeBench functions and checked whether recovered C could "
             "serve as a drop-in replacement under the original interface and pass ten tests. "
             f"We compared four classifiers using static features and held entire functions out of training. On Ghidra, "
             f"ROC-AUC was {s['ghidra_dev_auc']} in grouped validation, {s['ghidra_sem_auc']} after conditioning on "
             f"compilation, and {s['ghidra_final_auc']} on the clean final set. "
             f"At seventy percent coverage, the best setting gained {s['coverage_max']} percentage points. "
             f"Routing between Ghidra and RetDec gained {s['router_delta']} points over the fixed tool with the strict "
             "harness. That gain held when we let the harness ignore extra inferred returns.\n")
    (out / "POSTER_PITCH.md").write_text(pitch, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    write(args.run_dir, args.out)


if __name__ == "__main__":
    main()
