"""Export the results and the numeric data needed to reproduce them."""

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from features.extract import schema
from .deliverables import ci, conditional_metrics, load, value
from .report_content import NAMES, POSTER_PITCH

TABLES = ("comparison.csv", "paired_differences.csv", "repository_macro.csv", "reliability.csv", "coverage.csv",
          "within_tool.csv", "permutation.csv", "ablation.csv", "transfer.csv", "size_transfer.csv", "router.json", "selections.json",
          "compile_breakdown.csv", "failure_mix.csv", "stripped_pairs.csv", "instruction_subgroups.csv", "case_context.csv",
          "adapter_rejections.csv", "interface_exclusions.csv",
          "reference_review.json", "return_sensitivity.json", "return_sensitivity_rows.csv",
          "readability_design.json", "readability_results.json", "winner.json")


def write(run, out):
    out.mkdir(parents=True, exist_ok=True)
    data = load(run)
    s, audit, models = data.summary, data.audit, data.comparison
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
               "On Voyager, we tested whether recovered C could replace the original function at its known interface "
               "and match all ten ExeBench tests. ROC-AUC and average precision (AP) use scores before calibration.", "",
               f"We planned {s['matrix']:,} tool and build combinations across {s['dev_records']+s['valid_records']:,} functions. "
               f"We checked {s['twins']:,} pairs of binaries built with and without symbols. We dropped {s['overlap']:,} "
               "final records whose source repository or function body also appeared in development. "
               f"The main comparison uses {s['headline_cells']} development settings with pass rates between 10% and 90%.", "",
               f"For Ghidra, the {s['model_lower']} reached ROC-AUC {s['ghidra_dev_auc']} ({s['ghidra_dev_ci']}) "
               f"on development functions held out of training. Its ROC-AUC was {s['ghidra_sem_auc']} "
               f"({s['ghidra_sem_ci']}) on the development outputs that compiled and {s['ghidra_final_auc']} "
               f"({s['ghidra_final_ci']}) on the clean final set. [Results by tool](within_tool.csv)", "",
               "## Model comparison across both tools", "",
               "| Function-grouped development | Rows | Passes | ROC-AUC | Average precision |", "| --- | ---: | ---: | ---: | ---: |"]
    headline = models[(models.target == "raw") & (models.split == "function")].sort_values("pr_auc", ascending=False)
    for row in headline.itertuples():
        summary.append(f"| {NAMES[row.model]} | {row.n:,} | {row.positive:,} | {value(row.roc_auc)} | {value(row.pr_auc)} |")
    summary += ["", f"Pooled ROC-AUC was {s['dev_auc']} (95% repository bootstrap interval {s['dev_auc_ci']}). "
                f"The clean final test had {s['final_n']:,} Ghidra rows and AP {s['final_ap']}. "
                f"Pooled AUC among already-compilable development rows was {s['sem_auc']}.", "",
                "## Coverage and tool choice", "",
                f"Keeping the highest-scored 70% raised the pass rate by {s['coverage_min']} to "
                f"{s['coverage_max']} points over each setting's starting rate.", "",
                f"On {s['router_n']:,} development pairs, choosing a tool with the model passed {s['router_rate']}, "
                f"compared with {s['fixed_rate']} for the best fixed tool. That is {s['router_delta']} points "
                f"(95% interval {s['router_delta_ci']}) and {s['share_closed']} of the {s['oracle_gap']}-point oracle gap. "
                "RetDec ran only on development.", "",
                s["transfer_summary"], ""]
    if ref := s["review"].get("reference_review"):
        accepted = ref["population"]["eligible"]["attempts"]
        blocked = ref["population"]["reference_mismatch"]["attempts"]
        summary.extend([
            f"We set aside {blocked:,} of {accepted+blocked:,} supported function and optimization-level attempts "
            f"({blocked/(accepted+blocked):.2%}) during the reference check. We examined "
            f"{ref['sampling']['n']} randomly sampled exclusions by hand. "
            "[Population and audit summary](reference_review.json) · [Sample notes](reference_audit_notes.csv)", "",
        ])
    if "interface_exclusions" in s["review"]:
        exclusions = s["review"]["interface_exclusions"].set_index(["cohort", "tool"])
        summary.extend([
            "We reused the original function folds and refit after dropping each kind of signature rejection "
            "from both training and validation. [Adapter decisions by output](adapter_rejections.csv) · "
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
            f"The return-rule experiment set aside {sensitivity['excluded_unstable_or_harness_rows']} development "
            f"rows without a stable relaxed label. On {strict['n']:,} matched pairs, ignoring extra returns for "
            "void functions raised the RetDec pass "
            f"rate from {strict['retdec']:.1%} to {relaxed['retdec']:.1%}. The router's gain over the fixed tool was "
            f"{100*strict['gain']:+.2f} points under strict labels ({ci(strict['gain_ci'], 100, 2)}) and "
            f"{100*relaxed['gain']:+.2f} points under relaxed labels ({ci(relaxed['gain_ci'], 100, 2)}). "
            "[Both protocols](return_sensitivity.json) · [Rerun outcomes](return_sensitivity_rows.csv)", "",
            "[Compilation-stage breakdown](compile_breakdown.csv) · [Instruction permutation](instruction_subgroups.csv) "
            "· [Stripped twin outcomes](stripped_pairs.csv)", "",
        ])
    summary.extend([
        "`make reproduce` refits the comparison from the numeric features, labels, and folds here. "
        "The private cache holds the original and recovered C, binaries, I/O examples, validation traces, and "
        "readability answer keys.", "",
    ])
    (out / "README.md").write_text("\n".join(summary), encoding="utf-8")
    pitch = out / POSTER_PITCH.name
    if POSTER_PITCH.is_file() and pitch.resolve() != POSTER_PITCH:
        shutil.copyfile(POSTER_PITCH, pitch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    write(args.run_dir, args.out)


if __name__ == "__main__":
    main()
