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

from models.metrics import all_metrics
from .figures import BLOCK_NAMES, cell_label
from .report_content import NAMES, REFERENCES, pages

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
    sem_final = model_row("final", target="semantic")
    base = model_row("function", "level")
    deltas = pd.read_csv(result / "paired_differences.csv")
    difference = deltas[(deltas.target == "raw") & (deltas.split == "function") & (deltas.model == model)
                        & (deltas.baseline == "level")].iloc[0]
    perm = pd.read_csv(result / "permutation.csv").groupby("block").pr_auc_loss.mean().sort_values(ascending=False)
    largest = perm.index[0]
    dropped = ablation[ablation.analysis == "without_"+largest].iloc[0]
    predictions = pd.read_parquet(result / "predictions.parquet")
    p = predictions[(predictions.target == "raw") & (predictions.split == "function") & (predictions.model == model)]
    semantic_predictions = predictions[(predictions.target == "semantic") & (predictions.split == "function")
                                       & (predictions.model == model)]
    conditional = conditional_metrics(semantic_predictions)
    raw_p = p.raw_p.to_numpy()
    before = all_metrics(p.y.to_numpy(), raw_p, raw_p, (raw_p >= .5).astype(int), np.ones((1, len(p))))[0]
    labels = pd.read_parquet(run / "labels.parquet", columns=["tool", "split", "raw_detail", "raw_status"])
    return_mismatches = labels[(labels.tool == "retdec") & (labels.split == "test_real") & (labels.raw_status == "compile_fail")
                                & labels.raw_detail.str.contains("return presence", regex=False, na=False)]
    transfer_rows = transfer.set_index("analysis")
    sentence = "Transfer ROC-AUC was {} from -O0 to -O3 and {} from Ghidra to RetDec.".format(
        value(transfer_rows.at["O0_to_O3", "roc_auc"]), value(transfer_rows.at["Ghidra_to_RetDec", "roc_auc"]))
    if "O0_to_Os" in transfer_rows.index:
        sentence += (f" On the optional -Os cohort it was {value(transfer_rows.at['O0_to_Os', 'roc_auc'])} "
                     f"after training on -O0 and {value(transfer_rows.at['O3_to_Os', 'roc_auc'])} after training on -O3.")
    readability = read_json(result / "readability_design.json")
    ratings_path = result / "readability_results.json"
    if ratings_path.exists():
        ratings = read_json(ratings_path)
        human = (f"Three authors provided {ratings['received_ratings']} ratings. Spearman's rho across functions was "
                 f"{value(ratings['spearman_collapsed'])}. The interval from resampling whole functions for the "
                 f"rating-level check was {ci(ratings['function_cluster_ci'])}. Because the readers were also the "
                 "authors, this is exploratory and may reflect familiarity with the project.")
    else:
        human = (f"We sampled {readability['selected']} held-out Ghidra outputs across four score quartiles and prepared "
                 f"{readability['practice']} separate practice items. The three authors are the intended annotators. "
                 "The packets hide the outcomes and probabilities, and each author receives an independent order. "
                 "Human ratings were pending at report generation. Figure A6 describes the sampling frame. "
                 "readability agreement and correlation remain unmeasured.")
    cases = read_json(result / "case_studies.json")
    fp = next((case for case in cases if case["case"] == "false_positive"), None)
    fn = next((case for case in cases if case["case"] == "false_negative"), None)
    short_cases = (f"For example, {fp['record']} received a pass score of {value(fp['probability'])} and had outcome "
                   f"{fp['outcome'].replace('_', ' ')}. On the other side of the cutoff, {fn['record']} received "
                   f"{value(fn['probability'])} and passed all ten cases.") if fp and fn else ""
    stats = dict(dev_records=manifest["records"]["test_real"], valid_records=manifest["records"]["valid_real"],
                 paired_requested=manifest["planned_paired_functions"], model=NAMES[model], model_lower=NAMES[model].lower(),
                 dev_ap=value(dev.pr_auc), dev_auc=value(dev.roc_auc), dev_n=int(dev.n), final_auc=value(final.roc_auc),
                 final_ap=value(final.pr_auc), final_n=int(final.n), overlap=manifest["clean_valid_exclude"],
                 matrix=manifest["matrix_rows"], twins=audit["evidence"]["verified_twins"],
                 reference_bad=audit["evidence"]["reference"].get("reference_mismatch", 0),
                 feature_count=read_json(run / "feature_audit.json")["columns"], headline_cells=len(audit["headline_cells"]),
                 compile_fails=sum(c["compile_fail"] for c in base_cells), execution_fails=sum(c["semantic_fail"] for c in base_cells),
                 five_diff=sum(c["five_disagree"] for c in base_cells), shim_repairs=sum(c["shim_0_to_1"] for c in base_cells),
                 dev_ap_ci=metric_ci(dev, "pr_auc"), dev_auc_ci=metric_ci(dev, "roc_auc"),
                 base_ap=value(base.pr_auc), base_auc=value(base.roc_auc), roc_delta=value(difference.roc_auc),
                 roc_delta_ci=metric_ci(difference, "roc_auc"), auc_target="met" if dev.roc_auc >= .75 else "missed",
                 repo_auc=value(repo.roc_auc), sem_auc=value(sem.roc_auc), sem_n=int(sem.n),
                 sem_final_auc=value(sem_final.roc_auc), sem_final_ci=metric_ci(sem_final, "roc_auc"),
                 sem_cell_min=value(conditional.roc_auc.min()), sem_cell_max=value(conditional.roc_auc.max()),
                 best_block=BLOCK_NAMES[largest].lower(), best_ablation=signed(dropped.delta_roc_auc),
                 brier_before=value(before[4]), ece_before=value(before[5]), brier_after=value(dev.brier), ece_after=value(dev.ece),
                 coverage_min=value(100*cov.gain.min(), 1), coverage_max=value(100*cov.gain.max(), 1),
                 coverage_met=int((cov.gain >= .10).sum()), coverage_note=coverage_note,
                 router_n=router["n"], router_functions=router["functions"],
                 router_rate=pct(router["router"]), fixed_rate=pct(router["fixed"]), router_delta=f"{100*router['gain']:+.2f}",
                 router_delta_ci=ci(router["gain_ci"], 100, 2), oracle_gap=value(100*router["oracle_gap"], 2),
                 share_closed=pct(router["share_closed"]), switches=router["switches"], retdec_only=router["r_only"],
                 ghidra_only=router["g_only"], transfer_summary=sentence, return_mismatches=len(return_mismatches),
                 human_paragraph=human, case_summary=short_cases,
                 transfer_tool_auc=value(transfer_rows.at["Ghidra_to_RetDec", "roc_auc"]),
                 transfer_level_auc=value(transfer_rows.at["O0_to_O3", "roc_auc"]),
                 router_diagnostic=(f"On matched rows, mean predicted pass probabilities were {pct(router['g_mean_probability'])} "
                                    f"for Ghidra and {pct(router['r_mean_probability'])} for RetDec. "
                                    f"Within-tool ROC-AUCs were {value(router['g_auc'])} and {value(router['r_auc'])}."))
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


def prose(pdf, evidence):
    for i, (section, paragraphs) in enumerate(pages(evidence), 1):
        header(pdf, i, "Final report")
        top = 716
        if i == 1:
            top = text_at(pdf, TITLE, MARGIN, top, BODY, 27, 30, "Helvetica-Bold")-7
            top = text_at(pdf, escape(AUTHORS), MARGIN, top, BODY, 11, 13, "Helvetica")-4
            top = text_at(pdf, "SI 670 Applied Machine Learning &nbsp; • &nbsp; Fall 2026 &nbsp; • &nbsp; University of Michigan",
                          MARGIN, top, BODY, 9, 11, "Helvetica", MUTED)-18
        top = text_at(pdf, f"{i}. {escape(section)}", MARGIN, top, BODY, 16, 19, "Helvetica-Bold")-10
        for index, paragraph in enumerate(paragraphs):
            if i == 6 and index == 4:
                top = text_at(pdf, "Reflection", MARGIN, top-4, BODY, 13, 15, "Helvetica-Bold")-7
            top = text_at(pdf, escape(paragraph), MARGIN, top, BODY)-9
        if top < 57:
            raise ValueError(f"report section {section} overflows page {i} at y={top:.1f}")
        pdf.showPage()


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


def reference_page(pdf):
    header(pdf, 7, "References")
    top = title_at(pdf, "References")
    for n, (citation, url) in enumerate(REFERENCES, 1):
        item = f'<b>[{n}]</b> {escape(citation)} <link href="{escape(url)}" color="#157B72">Source</link>'
        top = text_at(pdf, item, MARGIN, top, BODY, 10.5, 13)-10
    if top < 58:
        raise ValueError("references overflow")
    pdf.showPage()


FIGURES = [
    ("01_outcomes", "Figure A1. Development label outcomes by build setting and tool. Exclusions include failed originals and unsupported interfaces."),
    ("02_calibration", "Figure A2. Reliability before and after calibration on the same grouped predictions. Symbol size reflects the count in each populated bin."),
    ("03_coverage", "Figure A3. Pass rate within the accepted fraction of outputs, ordered by calibrated probability. The vertical mark is 70% coverage."),
    ("04_permutation", "Figure A4. Mean average-precision loss after permuting one feature block at a time in held-out folds. Error bars show the standard deviation of fold means."),
    ("05_routing", "Figure A5. Paired policy performance and absolute differences from the best fixed tool. Error bars show 95% repository bootstrap intervals."),
    ("06_readability", "Figure A6. Readability study. The sampling ranges are shown until independent human ratings are available."),
]


def exhibits(pdf, figure_dir):
    for page, indices in [(8, range(3)), (9, range(3, 6))]:
        header(pdf, page, "Appendix figures")
        top = title_at(pdf, "Appendix figures" if page == 8 else "Feature, routing, and study analyses")
        for i in indices:
            filename, desc = FIGURES[i]
            top = image_at(pdf, figure_dir / f"{filename}.png", MARGIN, top, BODY, max_height=169)-6
            top = text_at(pdf, escape(desc), MARGIN, top, BODY, 9.3, 11.2, "Helvetica", MUTED)-9
        if top < 56:
            raise ValueError(f"figures overflow on page {page}")
        pdf.showPage()


def result_tables(pdf, data):
    s, audit, manifest, comparison, ablation, transfer, coverage, router = data
    header(pdf, 10, "Appendix tables")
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

    header(pdf, 11, "Appendix tables")
    top = title_at(pdf, "Validated model comparisons")
    for label, split in [("Function-grouped development", "function"), ("Repository-held-out development", "repository"), ("Clean final test", "final")]:
        group = comparison[(comparison.target == "raw") & (comparison.split == split)].sort_values("pr_auc", ascending=False)
        rows = [["Estimator", "ROC-AUC [95% CI]", "AP [95% CI]", "F1", "Bal. acc.", "Brier", "ECE"]]
        for r in group.to_dict("records"):
            name = NAMES[r["model"]].replace("Optimization-level logistic regression", "Level-only logistic")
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

    header(pdf, 12, "Appendix tables")
    top = title_at(pdf, "Ablations, transfer, and paired policy")
    rows = [["Features", "n", "Pass", "ROC-AUC", "ROC change", "AP", "AP change"]]
    for r in ablation.itertuples():
        rows.append([r.analysis.replace("_", " ").capitalize(), r.n, r.positive, value(r.roc_auc), signed(r.delta_roc_auc),
                     value(r.pr_auc), signed(r.delta_pr_auc)])
    top = table_at(pdf, "Table A5. Effect of changing the feature set", rows, top, [140, 55, 51, 64, 64, 42, BODY-416])
    rows = [["Train → held-out test", "Rows", "Pass", "ROC-AUC", "Average precision"]]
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
    prose(pdf, data[0])
    reference_page(pdf)
    exhibits(pdf, figure_dir)
    result_tables(pdf, data)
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

    summaries = [(s["dev_auc"], "Grouped ROC-AUC", f"{s['dev_n']:,} held-out development rows"),
                 (s["final_auc"], "ROC-AUC on the final split", f"{s['final_n']:,} repository-disjoint rows"),
                 (s["router_delta"]+" pp", "Routing gain over fixed tool", f"{s['router_n']:,} paired rows")]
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
    y = paragraph(left, y, "The original source had to pass the same ten tests. A recovered implementation then had to recompile and match every output.")
    y = image_at(pdf, figure_dir / "01_outcomes.png", left, y, col, 455)-19
    y = paragraph(left, y, "Reference failures and unsupported interfaces were tracked as exclusions. The stripped twin retained the same machine code.")

    y_mid = section(center, top, "What the model learned")
    y_mid = paragraph(center, y_mid, f"We used {s['feature_count']} static features covering instructions, control flow, and recovered C. Folds kept all settings of a function together.")
    selection = comparison[(comparison.split == "function") & (comparison.target == "raw")].sort_values("pr_auc", ascending=False)
    for r in selection.itertuples():
        label = NAMES[r.model].replace("Optimization-level logistic regression", "Level-only logistic")
        pdf.setFillColor(colors.white)
        pdf.rect(center, y_mid-52, col, 49, stroke=False, fill=True)
        pdf.setFont("Helvetica", 28)
        pdf.setFillColor(INK)
        pdf.drawString(center+19, y_mid-34, label)
        pdf.drawRightString(center+col-19, y_mid-34, f"AP {value(r.pr_auc)}   ROC {value(r.roc_auc)}")
        y_mid -= 58
    y_mid -= 37
    y_mid = image_at(pdf, figure_dir / "03_coverage.png", center, y_mid, col, 449)-20
    y_mid = paragraph(center, y_mid, f"At 70% coverage, pass rate improved by {s['coverage_min']} to {s['coverage_max']} points over the setting's base rate. Compilable-only ROC-AUC was {s['sem_auc']}.")

    y_right = section(right, top, "Can we pick the tool?")
    y_right = paragraph(right, y_right, "The router switched to RetDec when its calibrated pass probability exceeded Ghidra's by a margin learned in training folds.")
    y_right = image_at(pdf, figure_dir / "05_routing.png", right, y_right, col, 422)-24
    y_right = paragraph(right, y_right, f"The fixed tool passed {s['fixed_rate']}. The router passed {s['router_rate']}. An oracle had {s['oracle_gap']} additional percentage points available.")
    y_right = paragraph(right, y_right, "Each pass represents agreement on ten benchmark cases. The stricter result on already-compilable code helps separate execution behavior from problems with recovered types or signatures.")
    y_right = paragraph(right, y_right, "Readability is a separate question. The study prepares 120 blinded outputs, with three independent author ratings planned.")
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
