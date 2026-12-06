"""Render the SI 670 report and 48 by 36 inch poster from measured results."""

import argparse
import ast
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle
from sklearn.metrics import average_precision_score, roc_auc_score

from models.experiment import within_tool
from models.metrics import all_metrics
from .figures import BLOCK_NAMES, cell_label
from .report_content import NAMES, REFERENCES, analysis_pages, pages

TITLE = "Predicting When Decompilers Fail"
AUTHORS = "Yifei Xu, Chenxi Jiang, and Wentao He"
INK = colors.HexColor("#19334A")
TEAL = colors.HexColor("#157B72")
MUTED = colors.HexColor("#4F6377")
RULE = colors.HexColor("#DCE6EE")
PAPER = colors.HexColor("#F2F7FA")
WIDTH, HEIGHT = letter
MARGIN = 64
BODY = WIDTH - 2*MARGIN


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def value(score, precision=3):
    return f"{score:.{precision}f}" if score is not None and math.isfinite(score) else "n/a"


def pct(score, digits=1):
    return f"{100*score:.{digits}f}%" if score is not None and math.isfinite(score) else "n/a"


def signed(score):
    return f"{score:+.3f}" if round(score, 3) else "0.000"


def ci(pair, scale=1, digits=3):
    return " to ".join(value(v*scale, digits) if v is not None else "n/a" for v in pair)


def metric_ci(row, metric):
    return ci([row[f"{metric}_lo"], row[f"{metric}_hi"]])


def conditional_metrics(predictions):
    keys = ["target", "split", "model", "tool", "level", "stripped"]
    values = []
    for cell, group in predictions.groupby(keys):
        if group.y.nunique() == 2:
            auc, ap = roc_auc_score(group.y, group.score), average_precision_score(group.y, group.score)
        else:
            auc, ap = np.nan, np.nan
        values.append({**dict(zip(keys, cell)), "n": len(group), "positive": int(group.y.sum()),
                       "roc_auc": auc, "pr_auc": ap})
    return pd.DataFrame(values)


def review_artifacts(result):
    tables = ("compile_breakdown", "stripped_pairs", "instruction_subgroups", "case_context",
              "adapter_rejections", "interface_exclusions")
    findings = ("reference_review", "return_sensitivity")
    return {**{name: pd.read_csv(result / f"{name}.csv") for name in tables if (result / f"{name}.csv").is_file()},
            **{name: read_json(result / f"{name}.json") for name in findings if (result / f"{name}.json").is_file()}}


def load(run):
    result = run / "results"
    manifest = read_json(run / "manifest.json")
    audit = read_json(run / "label_audit.json")
    model = read_json(result / "winner.json")["model"]
    base_cells = [row for row in audit["cells"] if row["split"] == "test_real"]
    comparison = pd.read_csv(result / "comparison.csv")
    ablation, transfer = (pd.read_csv(result / f"{filename}.csv") for filename in ("ablation", "transfer"))
    size = result / "size_transfer.csv"
    if size.exists():
        transfer = pd.concat([transfer, pd.read_csv(size)], ignore_index=True)
    router = read_json(result / "router.json")
    cov = pd.read_csv(result / "coverage.csv").query("coverage == .70").copy()
    gain_ceiling = np.minimum(1, cov.n*cov.base_rate/cov.accepted) - cov.base_rate
    capped = gain_ceiling[gain_ceiling < .10]
    coverage_note = (f"For {len(capped)} conditions, even retaining every pass could add at most "
                     f"{100*capped.max():.1f} points at 70% coverage. ") if len(capped) else ""

    def model_row(split, name=model, target="raw"):
        f = comparison[(comparison.target == target) & (comparison.model == name) & (comparison.split == split)]
        return f.iloc[0]

    dev, final, repo, sem = model_row("function"), model_row("final"), model_row("repository"), model_row("function", target="semantic")
    perm = pd.read_csv(result / "permutation.csv").groupby("block").pr_auc_loss.mean().sort_values(ascending=False)
    largest = perm.index[0]
    dropped = ablation[ablation.analysis == "without_"+largest].iloc[0]
    predictions = pd.read_parquet(result / "predictions.parquet")
    by_tool = result / "within_tool.csv"
    by_tool = pd.read_csv(by_tool) if by_tool.exists() else within_tool(predictions[predictions.model == model], 1000)

    def ghidra(split, target):
        rows = by_tool[(by_tool.tool == "ghidra") & (by_tool.split == split)
                       & (by_tool.target == target) & (by_tool.model == model)]
        return rows.iloc[0]

    gh_dev = ghidra("function", "raw")
    gh_sem = ghidra("function", "semantic")
    gh_final = ghidra("final", "raw")
    p = predictions[(predictions.target == "raw") & (predictions.split == "function") & (predictions.model == model)]
    semantic_predictions = predictions[(predictions.target == "semantic") & (predictions.split == "function")
                                       & (predictions.model == model)]
    conditional = conditional_metrics(semantic_predictions)
    raw_p = p.raw_p.to_numpy()
    before = all_metrics(p.y.to_numpy(), raw_p, raw_p, (raw_p >= .5).astype(int), np.ones((1, len(p))))[0]
    transfer_rows = transfer.set_index("analysis")
    sentence = "Transfer ROC-AUC was {} from -O0 to -O3 and {} from Ghidra to RetDec.".format(
        value(transfer_rows.at["O0_to_O3", "roc_auc"]), value(transfer_rows.at["Ghidra_to_RetDec", "roc_auc"]))
    if "O0_to_Os" in transfer_rows.index:
        sentence += (f" On the optional -Os cohort it was {value(transfer_rows.at['O0_to_Os', 'roc_auc'])} "
                     f"after training on -O0 and {value(transfer_rows.at['O3_to_Os', 'roc_auc'])} after training on -O3.")
    cases = read_json(result / "case_studies.json")
    review = review_artifacts(result)
    context = review.get("case_context")
    if context is not None:
        key = ["record", "tool", "level", "stripped"]
        cases = pd.DataFrame(cases).merge(context.drop(columns="case"), on=key, validate="one_to_one").to_dict("records")
    cases = [next((row for row in cases if row["case"] == kind), None) for kind in ("false_positive", "false_negative")]
    readings = [f"{NAMES[name].lower()} {value(model_row('function', name).roc_auc)}"
                for name in ("level", "size", "tool") if name in comparison.model.unique()]
    clip = review.get("instruction_subgroups")
    subgroup_ap = {} if clip is None else clip.groupby("instruction_group").ap_loss.mean().to_dict()
    stats = dict(dev_records=manifest["records"]["test_real"], valid_records=manifest["records"]["valid_real"],
                 paired_requested=manifest["planned_paired_functions"], model=NAMES[model], model_lower=NAMES[model].lower(),
                 ghidra_dev_auc=value(gh_dev.roc_auc), ghidra_dev_ci=metric_ci(gh_dev, "roc_auc"),
                 ghidra_dev_n=int(gh_dev.n),
                 ghidra_sem_auc=value(gh_sem.roc_auc), ghidra_sem_ci=metric_ci(gh_sem, "roc_auc"), ghidra_sem_n=int(gh_sem.n),
                 ghidra_final_auc=value(gh_final.roc_auc), ghidra_final_ci=metric_ci(gh_final, "roc_auc"),
                 baselines=", ".join(readings),
                 marshal=read_json(run / "acceptance.json")["marshal_unfiltered"] if (run / "acceptance.json").exists() else None,
                 dev_ap=value(dev.pr_auc), dev_auc=value(dev.roc_auc), dev_n=int(dev.n),
                 final_ap=value(final.pr_auc), final_n=int(final.n), overlap=manifest["clean_valid_exclude"],
                 matrix=manifest["matrix_rows"], twins=audit["evidence"]["verified_twins"],
                 reference_bad=audit["evidence"]["reference"].get("reference_mismatch", 0),
                 feature_count=read_json(run / "feature_audit.json")["columns"], headline_cells=len(audit["headline_cells"]),
                 labeled_dev=sum(c["labeled"] for c in base_cells), ghidra_sem_pass=int(gh_sem.positive),
                 compile_fails=sum(c["compile_fail"] for c in base_cells), execution_fails=sum(c["semantic_fail"] for c in base_cells),
                 retdec_compile=sum(c["compile_fail"] for c in base_cells if c["tool"] == "retdec"),
                 five_diff=sum(c["five_disagree"] for c in base_cells), shim_repairs=sum(c["shim_0_to_1"] for c in base_cells),
                 dev_auc_ci=metric_ci(dev, "roc_auc"), auc_target="met" if dev.roc_auc >= .75 else "missed",
                 repo_auc=value(repo.roc_auc), sem_auc=value(sem.roc_auc),
                 sem_cell_min=value(conditional.roc_auc.min()), sem_cell_max=value(conditional.roc_auc.max()),
                 best_block=BLOCK_NAMES[largest].lower(), best_ablation=signed(dropped.delta_roc_auc),
                 brier_before=value(before[4]), ece_before=value(before[5]), brier_after=value(dev.brier), ece_after=value(dev.ece),
                 coverage_min=value(100*cov.gain.min(), 1), coverage_max=value(100*cov.gain.max(), 1),
                 coverage_met=int((cov.gain >= .10).sum()), coverage_note=coverage_note,
                 router_n=router["n"], router_functions=router["functions"],
                 router_rate=pct(router["router"]), fixed_rate=pct(router["fixed"]), router_delta=f"{100*router['gain']:+.2f}",
                 router_delta_ci=ci(router["gain_ci"], 100, 2), oracle_gap=value(100*router["oracle_gap"], 2),
                 share_closed=pct(router["share_closed"]), switches=router["switches"], retdec_only=router["r_only"],
                 ghidra_only=router["g_only"], transfer_summary=sentence, router_ghidra_auc=value(router.get("g_auc")),
                 review=review, cases=cases, subgroup_ap=subgroup_ap,
                 transfer_tool_auc=value(transfer_rows.at["Ghidra_to_RetDec", "roc_auc"]),
                 transfer_level_auc=value(transfer_rows.at["O0_to_O3", "roc_auc"]))
    return stats, audit, manifest, comparison, ablation, transfer, cov, router


def text_at(pdf, text, x, top, width, size=12, leading=13.5, font="Times-Roman", color=INK):
    style = ParagraphStyle("text", fontName=font, fontSize=size, leading=leading,
                           textColor=color, splitLongWords=True)
    p = Paragraph(text, style)
    _, height = p.wrap(width, 10000)
    p.drawOn(pdf, x, top-height)
    return top-height


def header(pdf, number, section):
    pdf.setLineWidth(.6)
    pdf.setStrokeColor(RULE)
    pdf.line(MARGIN, 740, WIDTH-MARGIN, 740)
    pdf.line(MARGIN, 47, WIDTH-MARGIN, 47)
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica", 8.5)
    pdf.drawString(MARGIN, 751, "SI 670   /   TEAM MAN")
    pdf.drawRightString(WIDTH-MARGIN, 751, section.upper())
    pdf.drawString(MARGIN, 31, TITLE)
    pdf.drawRightString(WIDTH-MARGIN, 31, str(number))


def paragraphs_at(pdf, paragraphs, top):
    for paragraph in paragraphs:
        top = text_at(pdf, escape(paragraph), MARGIN, top, BODY)-9
    return top


def check_floor(section, top):
    if top < 56:
        raise ValueError(f"report section {section} overflows at y={top:.1f}")


def prose(pdf, evidence, figure_dir):
    sections = pages(evidence)
    for i, (section, paragraphs) in enumerate(sections[:4], 1):
        header(pdf, i, "Final report")
        top = 716
        if i == 1:
            top = text_at(pdf, TITLE, MARGIN, top, BODY, 27, 30, "Helvetica-Bold")-7
            top = text_at(pdf, escape(AUTHORS), MARGIN, top, BODY, 11, 13, "Helvetica")-4
            top = text_at(pdf, "SI 670 Applied Machine Learning &nbsp; • &nbsp; Fall 2026 &nbsp; • &nbsp; University of Michigan",
                          MARGIN, top, BODY, 9, 11, "Helvetica", MUTED)-18
        top = text_at(pdf, f"{i}. {escape(section)}", MARGIN, top, BODY, 16, 19, "Helvetica-Bold")-10
        check_floor(section, paragraphs_at(pdf, paragraphs, top))
        pdf.showPage()
    page = evaluation(pdf, evidence, figure_dir, 5)
    header(pdf, page, "Final report")
    top = 716
    for section, paragraphs in sections[4:]:
        title = "6. Discussion and conclusion" if section == "Discussion and conclusion" else section
        top = text_at(pdf, escape(title), MARGIN, top, BODY, 16, 19, "Helvetica-Bold")-10
        top = paragraphs_at(pdf, paragraphs, top)-3
    check_floor("Discussion and conclusion", top)
    pdf.showPage()
    return page + 1


def image_at(pdf, path, x, top, width, max_height=None):
    image = ImageReader(str(path))
    native_w, native_h = image.getSize()
    height = width*native_h/native_w
    if max_height is not None and height > max_height:
        new_width = max_height*native_w/native_h
        x += (width-new_width)/2
        height, width = max_height, new_width
    pdf.drawImage(image, x, top-height, width, height, preserveAspectRatio=True, mask="auto")
    return top-height


def title_at(pdf, title, top=715):
    return text_at(pdf, escape(title), MARGIN, top, BODY, 18, 21, "Helvetica-Bold")-13


def table_at(pdf, title, rows, top, widths, fontsize=8.2):
    if not rows:
        return top
    top = text_at(pdf, escape(title), MARGIN, top, BODY, 10.5, 13, "Helvetica-Bold")-5
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", fontsize, fontsize+2.4),
                               ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", fontsize, fontsize+2.4),
                               ("TEXTCOLOR", (0, 0), (-1, -1), INK),
                               ("BACKGROUND", (0, 0), (-1, 0), RULE),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PAPER]),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 4.0),
                               ("TOPPADDING", (0, 0), (-1, -1), 4.0),
                               ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    width, height = table.wrap(BODY, 650)
    if width > BODY+.001 or top-height < 56:
        raise ValueError(f"report table overflow: {title}")
    table.drawOn(pdf, MARGIN, top-height)
    return top-height-17


def reference_page(pdf, page):
    header(pdf, page, "References")
    top = title_at(pdf, "References")
    for n, (citation, url) in enumerate(REFERENCES, 1):
        item = f'<b>[{n}]</b> {escape(citation)} <link href="{escape(url)}" color="#157B72">Source</link>'
        top = text_at(pdf, item, MARGIN, top, BODY, 10.5, 13)-10
    if top < 58:
        raise ValueError("references overflow")
    pdf.showPage()


def exhibit(pdf, directory, filename, caption, top, max_height=164):
    top = image_at(pdf, directory / f"{filename}.png", MARGIN, top, BODY, max_height=max_height)-6
    return text_at(pdf, escape(caption), MARGIN, top, BODY, 9.3, 11.2, "Helvetica", MUTED)-9


def evaluation(pdf, s, figure_dir, page):
    review = s["review"]
    for i, (section, paragraphs) in enumerate(analysis_pages(s), 1):
        header(pdf, page, "Evaluation and analysis")
        top = 716
        if i == 1:
            top = text_at(pdf, "5. Evaluation and analysis", MARGIN, top, BODY, 16, 19, "Helvetica-Bold")-7
        top = text_at(pdf, f"5.{i} {escape(section)}", MARGIN, top, BODY, 13, 16, "Helvetica-Bold")-9
        top = paragraphs_at(pdf, paragraphs, top)
        if i == 1:
            top = exhibit(pdf, figure_dir, "01_outcomes", "Figure 1. Outcomes across all eight development "
                          "settings. Exclusions include failed references and unsupported interfaces.", top, 185)
        if section == "Interface rejections":
            breakdown = review.get("compile_breakdown")
            if breakdown is not None:
                rows = [["Stage", "First blocking issue", "Ghidra", "RetDec", "Total"]]
                for r in breakdown.to_dict("records"):
                    rows.append([r.get("stage", ""), r["reason"], r["ghidra"], r["retdec"], r["total"]])
                top = table_at(pdf, "Table 1. Compilation-stage failures by adapter or toolchain reason",
                               rows, top, [80, 165, 74, 74, BODY-393])
            exclusions = review.get("interface_exclusions")
            if exclusions is not None:
                indexed = exclusions.set_index(["cohort", "tool"])
                rows = [["Development cohort", "Pooled", "Ghidra", "RetDec"]]
                for key, label in [("full", "Full strict cohort"),
                                   ("without_return_presence", "Exclude return-presence rejections"),
                                   ("without_argument_count", "Exclude argument-count rejections")]:
                    row = [label]
                    for tool in ("pooled", "ghidra", "retdec"):
                        result = indexed.loc[(key, tool)]
                        row.append(f"{value(result.roc_auc)} (n={int(result.n):,})")
                    rows.append(row)
                top = table_at(pdf, "Table 2. ROC-AUC on raw scores after refitting in the development folds",
                               rows, top, [209, 91, 91, BODY-391])
                top = text_at(pdf, "Repository bootstrap intervals are in the companion interface_exclusions.csv.",
                              MARGIN, top+8, BODY, 9.3, 11.2, "Helvetica", MUTED)-9
        if section == "Calibration, acceptance, and symbol twins":
            top = exhibit(pdf, figure_dir, "03_coverage", "Figure 2. Observed pass rate by fraction of outputs accepted "
                          "in each headline setting. The vertical mark shows 70% coverage.", top, 225)
        if section == "Tool choice and return sensitivity":
            top = exhibit(pdf, figure_dir, "05_routing", "Figure 3. Strict paired policies and their differences "
                          "from the fixed tool. The 95% intervals resample repositories.", top, 147)
            if sensitivity := review.get("return_sensitivity"):
                rules = [sensitivity[name]["paired"] for name in ("strict", "relaxed")]
                rows = [["Matched-pair outcome", "Strict returns", "Ignore extra inferred return"]]
                for label, key in [("Always Ghidra", "ghidra"), ("Always RetDec", "retdec"), ("Training-selected fixed", "fixed"),
                                   ("Router", "router"), ("Oracle", "oracle")]:
                    rows.append([label, *[pct(rule[key], 2) for rule in rules]])
                rows.append(["Router gain (95% CI), pp",
                             *[f"{100*rule['gain']:+.2f} ({ci(rule['gain_ci'], 100, 2)})" for rule in rules]])
                rows.append(["Oracle gap, pp", *[value(100*rule["oracle_gap"], 2) for rule in rules]])
                number = 3 if "interface_exclusions" in review else 2
                top = table_at(pdf, f"Table {number}. Sensitivity analysis on the same {rules[0]['n']:,} function/setting pairs",
                               rows, top, [184, 138, BODY-322])
        check_floor(section, top)
        pdf.showPage()
        page += 1
    return page


def exhibits(pdf, figure_dir, page, subgroups):
    header(pdf, page, "Appendix figures")
    top = title_at(pdf, "Appendix figures")
    top = exhibit(pdf, figure_dir, "02_calibration", "Figure A1. Reliability before and after calibration "
                  "on the same grouped predictions. Symbol size reflects the bin count.", top)
    top = exhibit(pdf, figure_dir, "04_permutation", "Figure A2. Average precision lost after permuting "
                  "one feature block. Error bars show the standard deviation of fold means.", top)
    if subgroups:
        top = exhibit(pdf, figure_dir, "07_instruction_subgroups", "Figure A3. Average precision lost after "
                      "within-setting permutation of instruction groups. Error bars show the standard deviation "
                      "of fold means.", top)
    check_floor("Appendix figures", top)
    pdf.showPage()


def result_tables(pdf, data, page):
    s, audit, manifest, comparison, ablation, transfer, coverage, router = data
    header(pdf, page, "Appendix tables")
    top = title_at(pdf, "Dataset, labels, and acceptance")
    dataset = [["Source split", "Functions", "Interfaces supported", "Final overlap", "I/O cases"]]
    for name in ("test_real", "valid_real"):
        part = audit["evidence"]["interfaces"][name]
        dataset.append([name, f"{part['total']:,}", f"{part['supported']:,}", f"{manifest['clean_valid_exclude']:,}" if name == "valid_real" else "-", "10 per record"])
    top = table_at(pdf, "Table A1. ExeBench audit and clean-split exclusions", dataset, top, [93, 77, 116, 82, BODY-368])
    labels = [["Split and setting", "Tried", "Labeled", "Pass", "Rate and 95% Wilson interval", "Comp. fail", "Exec. fail"]]
    for c in audit["cells"]:
        name = ("Dev " if c["split"] == "test_real" else "Final ")+cell_label(c["tool"], c["level"], c["stripped"])
        bounds = " to ".join(pct(v, 0) for v in c["pass_wilson"])
        labels.append([name, c["attempted"], c["labeled"], c["pass"], f"{pct(c['pass_rate'])} ({bounds})", c["compile_fail"], c["semantic_fail"]])
    top = table_at(pdf, "Table A2. Raw label prevalence and failure taxonomy", labels, top,
                   [143, 36, 42, 34, 121, 53, BODY-429], 7.8)
    selected = [["Headline setting", "Accepted at 70%", "Base", "Pass rate", "Gain (pp)", "95% CI (pp)"]]
    for r in coverage.itertuples():
        selected.append([cell_label(r.tool, r.level, r.stripped), r.accepted, pct(r.base_rate), pct(r.pass_rate),
                         f"{100*r.gain:+.1f}", ci(ast.literal_eval(r.gain_ci), 100, 1)])
    table_at(pdf, "Table A3. Lift over the condition base rate at 70% coverage", selected, top, [145, 91, 52, 55, 50, BODY-393])
    pdf.showPage()

    top = 0
    for label, split in [("Function-grouped development", "function"),
                         ("Repository-held-out development", "repository"), ("Clean final test", "final")]:
        if split in ("function", "final"):
            if split == "final":
                pdf.showPage()
            page += 1
            header(pdf, page, "Appendix tables")
            top = title_at(pdf, "Clean final and compilable results" if split == "final" else "Development model comparisons")
        group = comparison[(comparison.target == "raw") & (comparison.split == split)].sort_values("pr_auc", ascending=False)
        rows = [["Estimator", "ROC-AUC [95% CI]", "AP [95% CI]", "F1", "Bal. acc.", "Brier", "ECE"]]
        for r in group.to_dict("records"):
            name = NAMES[r["model"]].replace("-only logistic regression", "-only logistic")
            rows.append([name, f"{value(r['roc_auc'])} [{metric_ci(r, 'roc_auc')}]",
                         f"{value(r['pr_auc'])} [{metric_ci(r, 'pr_auc')}]", *[value(r[k]) for k in ("f1", "balanced_accuracy", "brier", "ece")]])
        n, pos = (int(group.iloc[0][column]) for column in ("n", "positive"))
        top = table_at(pdf, f"{label}  |  n = {n:,}, passes = {pos:,}", rows, top, [127, 97, 90, 38, 49, 39, BODY-440], 7.6)
    both = [["Target", "Split", "n", "Pass", "ROC-AUC [95% CI]", "AP [95% CI]"]]
    group = comparison[(comparison.model.map(NAMES) == s["model"]) & (comparison.target == "semantic")]
    for r in group.to_dict("records"):
        both.append(["Compilable subset", r["split"].title(), int(r["n"]), int(r["positive"]),
                     f"{value(r['roc_auc'])} [{metric_ci(r, 'roc_auc')}]", f"{value(r['pr_auc'])} [{metric_ci(r, 'pr_auc')}]"])
    table_at(pdf, "Table A4. Best development family on rows that compiled", both, top, [127, 73, 51, 48, 95, BODY-394], 7.9)
    pdf.showPage()

    header(pdf, page+1, "Appendix tables")
    top = title_at(pdf, "Ablations, transfer, and paired policy")
    rows = [["Features", "n", "Pass", "ROC-AUC", "ROC change", "AP", "AP change"]]
    for r in ablation.itertuples():
        name = r.analysis.removeprefix("without_")
        label = f"Without {BLOCK_NAMES[name].lower()}" if name in BLOCK_NAMES else r.analysis.replace("_", " ").capitalize()
        rows.append([label, r.n, r.positive, value(r.roc_auc), signed(r.delta_roc_auc),
                     value(r.pr_auc), signed(r.delta_pr_auc)])
    top = table_at(pdf, "Table A5. Effect of changing the feature set", rows, top, [140, 55, 51, 64, 64, 42, BODY-416])
    rows = [["Training to held-out test", "Rows", "Pass", "ROC-AUC", "Average precision"]]
    for r in transfer.itertuples():
        rows.append([r.analysis.replace("_to_", " to "), r.n, r.positive, value(r.roc_auc), value(r.pr_auc)])
    top = table_at(pdf, "Table A6. Transfer on shared function folds", rows, top, [155, 53, 57, 86, BODY-351])
    rows = [["Policy", "Pass rate", "95% interval"]]
    for key, label in [("ghidra", "Always Ghidra"), ("retdec", "Always RetDec"), ("fixed", "Best fixed (training selection)"),
                       ("router", "Calibrated router"), ("oracle", "Oracle")]:
        rows.append([label, pct(router[key], 2), " to ".join(pct(v, 2) for v in router[key+"_ci"])])
    rows.extend([["Router gain vs. fixed", f"{s['router_delta']} pp", s["router_delta_ci"]+" pp"],
                 ["Oracle gap vs. fixed", f"{s['oracle_gap']} pp", ci(router["oracle_gap_ci"], 100, 2)+" pp"],
                 ["Share of gap closed", s["share_closed"], " to ".join(pct(v) for v in router["share_closed_ci"])]] )
    table_at(pdf, "Table A7. Paired policies with matched repository intervals", rows, top, [193, 105, BODY-298])
    pdf.showPage()


def report(data, figure_dir, output):
    pdf = Canvas(str(output), pagesize=letter, pageCompression=1, invariant=1)
    pdf.setTitle(TITLE)
    pdf.setAuthor(AUTHORS)
    pdf.setSubject("SI 670 Team MAN final report")
    page = prose(pdf, data[0], figure_dir)
    reference_page(pdf, page)
    exhibits(pdf, figure_dir, page+1, bool(data[0]["subgroup_ap"]))
    result_tables(pdf, data, page+2)
    pdf.save()


def poster(data, figure_dir, output):
    s, _, _, comparison, _, _, _, _ = data
    w, h = 48*72, 36*72
    pdf = Canvas(str(output), pagesize=(w, h), pageCompression=1, invariant=1)
    pdf.setTitle(TITLE + " | SI 670 poster")
    pdf.setAuthor(AUTHORS)
    pdf.setFillColor(PAPER)
    pdf.rect(0, 0, w, h, fill=True, stroke=False)
    pdf.setFillColor(INK)
    pdf.rect(0, h-395, w, 395, fill=True, stroke=False)
    start, gutter = 128, 61
    body_w = w-2*start
    col = (body_w-gutter*2)/3
    text_at(pdf, "SI 670 APPLIED MACHINE LEARNING  /  UNIVERSITY OF MICHIGAN", start, h-64, body_w,
            34, 40, "Helvetica-Bold", colors.HexColor("#B7DFDC"))
    text_at(pdf, TITLE, start, h-140, body_w, 112, 120, "Helvetica-Bold", colors.white)
    text_at(pdf, AUTHORS + "   |   TEAM MAN   |   FALL 2026", start, h-290, body_w, 36, 42, "Helvetica", colors.white)

    summaries = [(s["ghidra_dev_auc"], "Ghidra development ROC-AUC", f"{s['ghidra_dev_n']:,} held-out Ghidra rows"),
                 (s["ghidra_final_auc"], "Ghidra final-test ROC-AUC", f"{s['final_n']:,} clean Ghidra rows"),
                 (s["router_delta"]+" pp", "Strict routing gain over fixed tool", f"{s['router_n']:,} development pairs")]
    for i, (number, label, supporting) in enumerate(summaries):
        x, y = start+i*(col+gutter), h-697
        pdf.setFillColor(colors.white)
        pdf.roundRect(x, y, col, 240, 19, fill=True, stroke=False)
        text_at(pdf, escape(number), x+38, y+212, col-76, 82, 88, "Helvetica-Bold", TEAL)
        text_at(pdf, escape(label), x+38, y+119, col-76, 37, 43, "Helvetica-Bold")
        text_at(pdf, escape(supporting), x+38, y+58, col-76, 29, 35, "Helvetica", MUTED)

    def paragraph(x, top, body):
        return text_at(pdf, escape(body), x, top, col, 33, 41, "Helvetica")-29

    def section(x, top, label):
        return text_at(pdf, escape(label), x, top, col, 52, 61, "Helvetica-Bold")-19

    left, center, right = (start+i*(col+gutter) for i in range(3))
    top = h-777
    y = section(left, top, "How we made the labels")
    y = paragraph(left, y, "Can we predict if recovered C will pass its tests as soon as the decompiler produces it?")
    y = paragraph(left, y, f"We drew {s['dev_records']+s['valid_records']:,} real C functions from ExeBench and ran Ghidra at -O0 and -O3 with and without symbols. RetDec covered {s['paired_requested']:,} paired development functions.")
    y = paragraph(left, y, "The original must pass all ten tests. A drop-in replacement compiles through the adapter for the original interface and matches all ten outputs.")
    y = image_at(pdf, figure_dir / "01_outcomes.png", left, y, col, 455)-19
    y = paragraph(left, y, "Reference failures and unsupported interfaces were tracked as exclusions. The stripped twin retained the same machine code.")

    y_mid = section(center, top, "Pooled model comparison")
    y_mid = paragraph(center, y_mid, f"The {s['feature_count']} features describe instructions, control flow, and recovered C. Ranking metrics use pre-calibration scores.")
    selection = comparison[(comparison.split == "function") & (comparison.target == "raw")].sort_values("pr_auc", ascending=False)
    for r in selection.itertuples():
        label = NAMES[r.model].replace("-only logistic regression", "-only logistic")
        pdf.setFillColor(colors.white)
        pdf.rect(center, y_mid-52, col, 49, stroke=False, fill=True)
        pdf.setFont("Helvetica", 28)
        pdf.setFillColor(INK)
        pdf.drawString(center+19, y_mid-34, label)
        pdf.drawRightString(center+col-19, y_mid-34, f"AP {value(r.pr_auc)}   ROC {value(r.roc_auc)}")
        y_mid -= 58
    y_mid -= 37
    y_mid = image_at(pdf, figure_dir / "03_coverage.png", center, y_mid, col, 449)-20
    y_mid = paragraph(center, y_mid, f"At 70% coverage, pass rate improved by {s['coverage_min']} to {s['coverage_max']} points over each setting's base rate. Ghidra's compilable-only ROC-AUC was {s['ghidra_sem_auc']}.")

    y_right = section(right, top, "Can we pick the tool?")
    y_right = paragraph(right, y_right, "The router switched to RetDec when its calibrated pass probability exceeded Ghidra's by a margin learned in training folds.")
    y_right = image_at(pdf, figure_dir / "05_routing.png", right, y_right, col, 422)-24
    y_right = paragraph(right, y_right, f"The fixed tool passed {s['fixed_rate']}. The router passed {s['router_rate']}. An oracle had {s['oracle_gap']} additional percentage points available. RetDec ran on development functions only, so these are within-development estimates.")
    if sensitivity := s["review"].get("return_sensitivity"):
        strict, relaxed = (sensitivity[key]["paired"] for key in ("strict", "relaxed"))
        y_right = paragraph(right, y_right,
                            "The strict protocol penalizes RetDec for inferring return values for void targets. "
                            f"We refit on the {strict['n']:,} pairs with a stable label under both rules "
                            f"({s['router_n']-strict['n']} fewer than above). Ignoring those returns raised RetDec from "
                            f"{strict['retdec']:.1%} to {relaxed['retdec']:.1%} and the routing gain from "
                            f"{100*strict['gain']:+.2f} to {100*relaxed['gain']:+.2f} points.")
    band_top = min(y, y_mid, y_right) - 45
    band_base = 205
    if band_top-band_base < 270:
        raise ValueError(f"poster columns overflow: {y:.1f}, {y_mid:.1f}, {y_right:.1f}")
    pdf.setFillColor(colors.HexColor("#E1EEEF"))
    pdf.roundRect(start, band_base, body_w, band_top-band_base, 18, fill=True, stroke=False)
    findings = [
        ("Where the signal came from", f"Permuting {s['best_block']} produced the largest loss in average precision. Refitting without that block changed ROC-AUC by {s['best_ablation']}."),
        ("How well it transferred", f"Training on -O0 and testing on -O3 gave ROC-AUC {s['transfer_level_auc']}. Training on Ghidra and testing on RetDec gave {s['transfer_tool_auc']}."),
        ("What a probability adds", f"Calibration changed Brier score from {s['brier_before']} to {s['brier_after']}. Reading reliability with coverage reveals the cost of accepting more outputs."),
    ]
    for x, (name, detail) in zip((left, center, right), findings):
        under = text_at(pdf, escape(name), x+37, band_top-45, col-65, 37, 45, "Helvetica-Bold")-15
        under = text_at(pdf, escape(detail), x+37, under, col-65, 33, 42, "Helvetica")
        if under < band_base+32:
            raise ValueError("poster finding overflow")
    pdf.setFillColor(INK)
    pdf.rect(0, 0, w, 142, fill=True, stroke=False)
    text_at(pdf, "ExeBench v1.01   •   Ghidra 12.2   •   RetDec 5.0   •   github.com/Lucktaken/decompiler",
            start, 99, body_w, 30, 39, "Helvetica", colors.white)
    pdf.showPage()
    pdf.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--out", type=Path, default=Path("output/pdf"))
    parser.add_argument("--only", choices=["report", "poster"])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    data = load(args.run_dir)
    figures = args.run_dir / "results" / "figures"
    if args.only != "poster":
        report(data, figures, args.out / "SI670F26_Final_Report_MAN.pdf")
    if args.only != "report":
        poster(data, figures, args.out / "SI670F26_Poster_MAN.pdf")


if __name__ == "__main__":
    main()
