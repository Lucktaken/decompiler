"""Render the SI 670 report and 48 by 36 inch poster from measured results."""

import argparse
import ast
import io
import json
import math
from pathlib import Path
from typing import NamedTuple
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
from .poster import render as render_poster
from .report_content import FIGURE, NAMES, POSTER_PITCH, REFERENCES, SUB, analysis_pages, appendix_notes, pages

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


class ReportData(NamedTuple):
    summary: dict
    audit: dict
    manifest: dict
    comparison: pd.DataFrame
    ablation: pd.DataFrame
    transfer: pd.DataFrame
    coverage: pd.DataFrame
    router: dict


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
    coverage_note = (f"In {len(capped)} settings, even keeping every pass could raise the rate by at most "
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
    sentence = "ROC-AUC was {} when we trained on -O0 and tested on -O3, and {} from Ghidra to RetDec.".format(
        value(transfer_rows.at["O0_to_O3", "roc_auc"]), value(transfer_rows.at["Ghidra_to_RetDec", "roc_auc"]))
    if "O0_to_Os" in transfer_rows.index:
        sentence += (f" On the optional -Os cohort, training on -O0 gave a ROC-AUC of "
                     f"{value(transfer_rows.at['O0_to_Os', 'roc_auc'])} and training on -O3 gave "
                     f"{value(transfer_rows.at['O3_to_Os', 'roc_auc'])}.")
    cases = read_json(result / "case_studies.json")
    review = review_artifacts(result)
    context = review.get("case_context")
    if context is not None:
        key = ["record", "tool", "level", "stripped"]
        cases = pd.DataFrame(cases).merge(context.drop(columns="case"), on=key, validate="one_to_one").to_dict("records")
    cases = [next((row for row in cases if row["case"] == kind), None) for kind in ("false_positive", "false_negative")]
    readings = [f"{NAMES[name].lower()} {value(model_row('function', name).roc_auc)}"
                for name in ("level", "size", "tool") if name in comparison.model.unique()]
    families = [name for name in ("forest", "hist", "svm", "logistic") if name in comparison.model.unique()]
    families.sort(key=lambda name: -model_row("function", name).pr_auc)
    family_scores = [dict(name=name, dev_ap=value(model_row("function", name).pr_auc),
                          final_auc=model_row("final", name).roc_auc) for name in families]
    selections = result / "selections.json"
    selected = next((row["parameters"] for row in read_json(selections) if row["target"] == "raw"
                     and row["split"] == "final" and row["model"] == model), {}) if selections.exists() else {}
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
                 final_functions=int(final.functions), final_pass=int(final.positive),
                 final_labeled_all=sum(c["labeled"] for c in audit["cells"] if c["split"] == "valid_real"),
                 family_scores=family_scores, model_key=model, selected_params=selected,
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
    return ReportData(stats, audit, manifest, comparison, ablation, transfer, cov, router)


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


FLOOR = 56


def check_floor(section, top):
    if top < FLOOR:
        raise ValueError(f"report section {section} overflows at y={top:.1f}")


class Flow:
    """Place text and drawings down the page, splitting paragraphs onto new pages as needed."""

    def __init__(self, pdf, page, section):
        self.pdf, self.page, self.section = pdf, page, section
        header(pdf, page, section)
        self.top = 716

    def new_page(self):
        self.pdf.showPage()
        self.page += 1
        header(self.pdf, self.page, self.section)
        self.top = 716

    def text(self, text, size=12, leading=13.5, font="Times-Roman", color=INK, gap=9, keep=0):
        if self.top-keep < FLOOR:
            self.new_page()
        style = ParagraphStyle("flow", fontName=font, fontSize=size, leading=leading,
                               textColor=color, splitLongWords=True)
        paragraph = Paragraph(text, style)
        while True:
            _, height = paragraph.wrap(BODY, 10000)
            if self.top-height >= FLOOR:
                paragraph.drawOn(self.pdf, MARGIN, self.top-height)
                self.top -= height+gap
                return
            parts = paragraph.split(BODY, self.top-FLOOR)
            if len(parts) == 2:
                first, paragraph = parts
                _, height = first.wrap(BODY, 10000)
                first.drawOn(self.pdf, MARGIN, self.top-height)
            self.new_page()

    def drawing(self, height, draw):
        if self.top-height < FLOOR:
            self.new_page()
        draw(self.pdf, self.top)
        self.top -= height

    def place(self, draw):
        """Draw a figure or table, starting a new page first when it does not fit."""
        def fits(top):
            try:
                return draw(Canvas(io.BytesIO(), pagesize=letter), top) >= FLOOR
            except ValueError:
                return False
        if not fits(self.top):
            if not fits(716):
                raise ValueError("report exhibit is taller than a page")
            self.new_page()
        self.top = draw(self.pdf, self.top)

    def heading_and_body(self, title, body):
        self.text(escape(title), 16, 19, "Helvetica-Bold", gap=10, keep=19+10+3*13.5)
        for block in body:
            if isinstance(block, str):
                self.text(escape(block))
            elif block[0] == SUB:
                self.text(escape(block[1]), 13, 16, "Helvetica-Bold", gap=6, keep=16+6+3*13.5)
            elif block[0] == FIGURE:
                self.drawing(PIPELINE_HEIGHT, pipeline_figure)


PIPELINE_HEIGHT = 150


def pipeline_figure(pdf, top):
    steps = [("C source", "ExeBench", "function"), ("Compiler", "GCC", "-O0 or -O3"),
             ("Binary", "symbols kept", "or stripped"), ("Decompiler", "Ghidra", "or RetDec"),
             ("Recovered C", "recompiled", "at -O0"), ("Tests", "10 cases give", "pass or fail")]
    gap, box_h = 14, 50
    box_w = (BODY-gap*(len(steps)-1))/len(steps)
    y = top-4-box_h
    pdf.setLineWidth(.8)
    for i, (name, *lines) in enumerate(steps):
        x = MARGIN+i*(box_w+gap)
        pdf.setFillColor(PAPER)
        pdf.setStrokeColor(INK)
        pdf.roundRect(x, y, box_w, box_h, 5, stroke=1, fill=1)
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", 8.6)
        pdf.drawCentredString(x+box_w/2, y+box_h-14, name)
        pdf.setFont("Helvetica", 7.4)
        for j, line in enumerate(lines):
            pdf.drawCentredString(x+box_w/2, y+box_h-27-j*9.5, line)
        if i:
            end = x-2
            pdf.line(end-gap+4, y+box_h/2, end, y+box_h/2)
            pdf.line(end-4, y+box_h/2+3, end, y+box_h/2)
            pdf.line(end-4, y+box_h/2-3, end, y+box_h/2)
    model_y, model_h = y-22-34, 34
    left = MARGIN+2*(box_w+gap)
    right = MARGIN+5*box_w+4*gap
    pdf.setStrokeColor(TEAL)
    pdf.setFillColor(colors.HexColor("#E3F2F0"))
    pdf.roundRect(left, model_y, right-left, model_h, 5, stroke=1, fill=1)
    for i in (2, 3, 4):
        cx = MARGIN+i*(box_w+gap)+box_w/2
        pdf.line(cx, y, cx, model_y+model_h)
    pdf.setFillColor(TEAL)
    pdf.setFont("Helvetica-Bold", 8.6)
    pdf.drawCentredString((left+right)/2, model_y+model_h-13, "Model: chance of passing, scored before any test runs")
    pdf.setFont("Helvetica", 7.4)
    pdf.drawCentredString((left+right)/2, model_y+8, "Features: machine instructions, recovered C, build settings")
    tests_x = MARGIN+5*(box_w+gap)+box_w/2
    pdf.setDash(3, 2)
    pdf.line(right, model_y+model_h/2, tests_x, model_y+model_h/2)
    pdf.line(tests_x, model_y+model_h/2, tests_x, y-2)
    pdf.setDash()
    pdf.line(tests_x-3, y-6, tests_x, y-2)
    pdf.line(tests_x+3, y-6, tests_x, y-2)
    pdf.setFont("Helvetica-Oblique", 7.4)
    pdf.drawString(tests_x+5, model_y+model_h/2+3, "predicts")
    text_at(pdf, "Figure 1. The tests determine the label. The model scores each output before the tests run, "
            "so reviewers can use the score to decide what to check first.",
            MARGIN, model_y-8, BODY, 9.3, 11.2, "Helvetica", MUTED)


def prose(pdf, evidence, figure_dir):
    sections = pages(evidence)
    flow = Flow(pdf, 1, "Final report")
    top = text_at(pdf, TITLE, MARGIN, flow.top, BODY, 27, 30, "Helvetica-Bold")-7
    top = text_at(pdf, escape(AUTHORS), MARGIN, top, BODY, 11, 13, "Helvetica")-4
    flow.top = text_at(pdf, "SI 670 Applied Machine Learning &nbsp; • &nbsp; Fall 2026 &nbsp; • &nbsp; University of Michigan",
                       MARGIN, top, BODY, 9, 11, "Helvetica", MUTED)-18
    for i, (section, body) in enumerate(sections[:4], 1):
        flow.heading_and_body(f"{i}. {section}", body)
    flow.section = "Evaluation and analysis"
    evaluation(flow, evidence, figure_dir)
    flow.section = "Final report"
    for i, (section, body) in enumerate(sections[4:], 6):
        flow.heading_and_body(f"{i}. {section}", body)
    pdf.showPage()
    return flow.page + 1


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
    if width > BODY+.001 or top-height < FLOOR:
        raise ValueError(f"report table overflow: {title}")
    table.drawOn(pdf, MARGIN, top-height)
    return top-height-17


def reference_pages(pdf, page):
    flow = Flow(pdf, page, "References")
    flow.top = title_at(pdf, "References")
    for n, (citation, url) in enumerate(REFERENCES, 1):
        flow.text(f'<b>[{n}]</b> {escape(citation)} <link href="{escape(url)}" color="#157B72">{escape(url)}</link>',
                  10.5, 13, gap=7)
    pdf.showPage()
    return flow.page + 1


def appendix_text(pdf, s, page):
    flow = Flow(pdf, page, "Appendix notes")
    flow.top = title_at(pdf, "Appendix B. Supporting analysis")
    for title, paragraphs in appendix_notes(s):
        flow.text(escape(title), 13, 16, "Helvetica-Bold", gap=6, keep=16+6+3*13.5)
        for paragraph in paragraphs:
            flow.text(escape(paragraph))
    pdf.showPage()


def exhibit(pdf, directory, filename, caption, top, max_height=164):
    top = image_at(pdf, directory / f"{filename}.png", MARGIN, top, BODY, max_height=max_height)-6
    return text_at(pdf, escape(caption), MARGIN, top, BODY, 9.3, 11.2, "Helvetica", MUTED)-9


def evaluation(flow, s, figure_dir):
    review = s["review"]
    flow.text("5. Evaluation and analysis", 16, 19, "Helvetica-Bold", gap=7, keep=19+7+16+9+3*13.5)
    for i, (section, paragraphs) in enumerate(analysis_pages(s), 1):
        flow.text(f"5.{i} {escape(section)}", 13, 16, "Helvetica-Bold", gap=9, keep=16+9+3*13.5)
        for paragraph in paragraphs:
            flow.text(escape(paragraph))
        if i == 1:
            flow.place(lambda pdf, top: exhibit(pdf, figure_dir, "01_outcomes", "Figure 2. Outcomes in all eight "
                       "development settings. We excluded failed reference runs and unsupported interfaces.", top, 185))
        if section == "Interface rejections":
            breakdown = review.get("compile_breakdown")
            if breakdown is not None:
                rows = [["Stage", "First blocking issue", "Ghidra", "RetDec", "Total"]]
                for r in breakdown.to_dict("records"):
                    rows.append([r.get("stage", ""), r["reason"], r["ghidra"], r["retdec"], r["total"]])
                flow.place(lambda pdf, top: table_at(pdf, "Table 1. Why the adapter or toolchain rejected each output",
                           rows, top, [80, 165, 74, 74, BODY-393]))
            exclusions = review.get("interface_exclusions")
            if exclusions is not None:
                indexed = exclusions.set_index(["cohort", "tool"])
                cohort = [["Development cohort", "Pooled", "Ghidra", "RetDec"]]
                for key, label in [("full", "Full strict cohort"),
                                   ("without_return_presence", "Exclude return-presence rejections"),
                                   ("without_argument_count", "Exclude argument-count rejections")]:
                    row = [label]
                    for tool in ("pooled", "ghidra", "retdec"):
                        result = indexed.loc[(key, tool)]
                        row.append(f"{value(result.roc_auc)} (n={int(result.n):,})")
                    cohort.append(row)

                def table_two(pdf, top):
                    top = table_at(pdf, "Table 2. ROC-AUC on raw scores after refitting in the development folds",
                                   cohort, top, [209, 91, 91, BODY-391])
                    return text_at(pdf, "The file interface_exclusions.csv gives bootstrap intervals from resampling repositories.",
                                   MARGIN, top+8, BODY, 9.3, 11.2, "Helvetica", MUTED)-9
                flow.place(table_two)
        if section == "Calibration and acceptance":
            flow.place(lambda pdf, top: exhibit(pdf, figure_dir, "03_coverage", "Figure 3. How the pass rate changes as "
                       "we accept more outputs in each main setting. The vertical line marks 70% coverage.", top, 225))
        if section == "Tool choice and return sensitivity":
            flow.place(lambda pdf, top: exhibit(pdf, figure_dir, "05_routing", "Figure 4. Paired comparisons with the "
                       "fixed tool under the strict rule. We resampled repositories to estimate the 95% intervals.", top, 147))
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
                flow.place(lambda pdf, top: table_at(pdf, f"Table {number}. Sensitivity analysis on the same "
                           f"{rules[0]['n']:,} function/setting pairs", rows, top, [184, 138, BODY-322]))


def exhibits(pdf, figure_dir, page, subgroups):
    header(pdf, page, "Appendix figures")
    top = title_at(pdf, "Appendix figures")
    top = exhibit(pdf, figure_dir, "02_calibration", "Figure A1. Reliability for the same grouped predictions "
                  "before and after calibration. Larger points represent bins with more observations.", top)
    top = exhibit(pdf, figure_dir, "04_permutation", "Figure A2. Drop in average precision when we shuffle "
                  "one feature block at a time. Error bars show the standard deviation of the fold means.", top)
    if subgroups:
        top = exhibit(pdf, figure_dir, "07_instruction_subgroups", "Figure A3. Drop in average precision when we "
                      "shuffle instruction groups within each setting. Error bars show the standard deviation "
                      "of the fold means.", top)
    check_floor("Appendix figures", top)
    pdf.showPage()


def result_tables(pdf, data, page):
    s, audit, manifest = data.summary, data.audit, data.manifest
    comparison, coverage, router = data.comparison, data.coverage, data.router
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
    top = table_at(pdf, "Table A2. Pass rates and causes of failure under the raw labeling rule. Final rows are counted "
                   "before removing records that overlap with development (Section 4.1).", labels, top,
                   [143, 36, 42, 34, 121, 53, BODY-429], 7.8)
    selected = [["Headline setting", "Accepted at 70%", "Base", "Pass rate", "Gain (pp)", "95% CI (pp)"]]
    for r in coverage.itertuples():
        selected.append([cell_label(r.tool, r.level, r.stripped), r.accepted, pct(r.base_rate), pct(r.pass_rate),
                         f"{100*r.gain:+.1f}", ci(ast.literal_eval(r.gain_ci), 100, 1)])
    table_at(pdf, "Table A3. Gain over each setting's baseline at 70% coverage", selected, top, [145, 91, 52, 55, 50, BODY-393])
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
    for r in data.ablation.itertuples():
        name = r.analysis.removeprefix("without_")
        label = f"Without {BLOCK_NAMES[name].lower()}" if name in BLOCK_NAMES else r.analysis.replace("_", " ").capitalize()
        rows.append([label, r.n, r.positive, value(r.roc_auc), signed(r.delta_roc_auc),
                     value(r.pr_auc), signed(r.delta_pr_auc)])
    top = table_at(pdf, "Table A5. Effect of changing the feature set", rows, top, [140, 55, 51, 64, 64, 42, BODY-416])
    rows = [["Training to held-out test", "Rows", "Pass", "ROC-AUC", "Average precision"]]
    for r in data.transfer.itertuples():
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
    page = prose(pdf, data.summary, figure_dir)
    page = reference_pages(pdf, page)
    exhibits(pdf, figure_dir, page, bool(data.summary["subgroup_ap"]))
    result_tables(pdf, data, page+1)
    appendix_text(pdf, data.summary, page+5)
    pdf.save()


def poster(data, figure_dir, output):
    permutation = pd.read_csv(figure_dir.parent / "permutation.csv")
    notes = POSTER_PITCH.read_text(encoding="utf-8").split("\n", 1)[-1].strip() if POSTER_PITCH.is_file() else None
    render_poster(data, permutation, output, TITLE, AUTHORS, output.with_suffix(".pptx"), notes)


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
