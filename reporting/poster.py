"""Render the 48 by 36 inch poster for a general audience.

The layout leads with what a decompiler is and what we found. Method detail stays in the report.
Every number is read from the measured results passed in by reporting.deliverables.
"""

from xml.sax.saxutils import escape

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

W, H = 48*72, 36*72
EDGE, GUTTER = 110, 70
COL = (W-2*EDGE-2*GUTTER)/3
REPO = "https://github.com/Lucktaken/decompiler"

INK = colors.HexColor("#19334A")
TEAL = colors.HexColor("#157B72")
TEAL_SOFT = colors.HexColor("#E1EEEF")
PAPER = colors.HexColor("#F2F7FA")
MUTED = colors.HexColor("#4F6377")
GRID = colors.HexColor("#D5DEE6")
BASE = colors.HexColor("#A3B1BE")
PASS = colors.HexColor("#008A17")
FAIL = colors.HexColor("#C62F30")
WHITE = colors.white

BODY, SMALL = 32, 28

MODEL_LABELS = {"forest": "Random forest", "hist": "Gradient boosting", "svm": "SVM (RBF kernel)",
                "logistic": "Logistic regression", "tool": "Baseline: decompiler name",
                "size": "Baseline: function size", "level": "Baseline: optimization level",
                "prior": "Baseline: always guess “pass”"}
BASELINES = {"tool", "size", "level", "prior"}


class Poster:
    def __init__(self, pdf):
        self.pdf = pdf

    def text(self, markup, x, top, width, size=BODY, leading=None, font="Helvetica", color=INK,
             align=0, bullet=False):
        style = ParagraphStyle("p", fontName=font, fontSize=size, leading=leading or round(size*1.3),
                               textColor=color, alignment=align,
                               leftIndent=size*1.1 if bullet else 0, bulletIndent=0, bulletFontSize=size, bulletFontName=font,
                               bulletColor=color)
        p = Paragraph(markup, style, bulletText="•" if bullet else None)
        _, height = p.wrap(width, 10000)
        p.drawOn(self.pdf, x, top-height)
        return top-height

    def heading(self, number, title, x, top):
        pdf = self.pdf
        pdf.setFillColor(TEAL)
        pdf.circle(x+36, top-38, 36, stroke=0, fill=1)
        pdf.setFillColor(WHITE)
        pdf.setFont("Helvetica-Bold", 44)
        pdf.drawCentredString(x+36, top-53, str(number))
        self.text(escape(title), x+94, top-8, COL-94, 58, 64, "Helvetica-Bold")
        pdf.setStrokeColor(TEAL)
        pdf.setLineWidth(3)
        pdf.line(x, top-96, x+COL, top-96)
        return top-128

    def arrow(self, x, top, length, label, width=COL-120):
        pdf = self.pdf
        pdf.setStrokeColor(MUTED)
        pdf.setFillColor(MUTED)
        pdf.setLineWidth(5)
        pdf.line(x, top, x, top-length+16)
        path = pdf.beginPath()
        path.moveTo(x-16, top-length+20)
        path.lineTo(x+16, top-length+20)
        path.lineTo(x, top-length)
        path.close()
        pdf.drawPath(path, stroke=0, fill=1)
        lines = 1 if self.pdf.stringWidth(label, "Helvetica-Oblique", SMALL) <= width else 2
        self.text(escape(label), x+34, top-length/2+17*lines, width, SMALL, font="Helvetica-Oblique", color=MUTED)
        return top-length-8

    def side_arrow(self, x, y, length, label):
        pdf = self.pdf
        pdf.setStrokeColor(MUTED)
        pdf.setFillColor(MUTED)
        pdf.setLineWidth(5)
        pdf.line(x, y, x+length-16, y)
        path = pdf.beginPath()
        path.moveTo(x+length-20, y+16)
        path.lineTo(x+length-20, y-16)
        path.lineTo(x+length, y)
        path.close()
        pdf.drawPath(path, stroke=0, fill=1)
        self.text(escape(label), x-10, y+46, length+20, SMALL, font="Helvetica-Oblique", color=MUTED, align=1)

    def code_box(self, x, top, width, label, lines, fill=WHITE):
        pdf = self.pdf
        height = 60+len(lines)*36+20
        pdf.setFillColor(fill)
        pdf.setStrokeColor(GRID)
        pdf.setLineWidth(2)
        pdf.roundRect(x, top-height, width, height, 14, stroke=1, fill=1)
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica-Bold", 26)
        pdf.drawString(x+24, top-40, label.upper())
        pdf.setFillColor(INK)
        pdf.setFont("Courier", 29)
        for i, line in enumerate(lines):
            pdf.drawString(x+24, top-88-i*36, line)
        return top-height

    def verdict(self, x, top, ok, label):
        pdf = self.pdf
        color = PASS if ok else FAIL
        pdf.setFillColor(WHITE)
        pdf.setStrokeColor(color)
        pdf.setLineWidth(4)
        width = 420
        pdf.roundRect(x, top-74, width, 74, 37, stroke=1, fill=1)
        pdf.setStrokeColor(color)
        pdf.setLineWidth(7)
        cx, cy = x+48, top-37
        if ok:
            pdf.lines([(cx-16, cy, cx-4, cy-13), (cx-4, cy-13, cx+18, cy+14)])
        else:
            pdf.lines([(cx-14, cy-14, cx+14, cy+14), (cx-14, cy+14, cx+14, cy-14)])
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", SMALL)
        pdf.drawString(x+86, cy-10, label)

    def box(self, x, top, width, height, fill, stroke=None):
        self.pdf.setFillColor(fill)
        if stroke:
            self.pdf.setStrokeColor(stroke)
            self.pdf.setLineWidth(4)
        self.pdf.roundRect(x, top-height, width, height, 22, stroke=1 if stroke else 0, fill=1)


def background(p, x, top):
    top = p.heading(1, "What is a decompiler?", x, top)
    top = p.text("Software is shipped as <b>machine code</b>, not source. Compiling throws away names, "
                 "types and structure.", x, top, COL)-28
    w = COL-140
    source_w, gap = 470, 170
    row = top
    source_bottom = p.code_box(x, row, source_w, "Original C source", ["int add(int a, int b) {", "    return a + b;", "}"])
    machine_x = x+source_w+gap
    machine_bottom = p.code_box(machine_x, row, COL-source_w-gap, "Machine code", ["8d 04 37 c3"])
    p.side_arrow(x+source_w+16, row-94, gap-32, "compile")
    top = source_bottom-40
    p.arrow(machine_x+60, machine_bottom-6, machine_bottom-6-top, "decompile (Ghidra or RetDec)",
            COL-source_w-gap-110)
    top = p.code_box(x, top, w, "Recovered C", ["int FUN_00101139(int param_1,", "                 int param_2) {",
                                               "    return param_2 + param_1;", "}"], TEAL_SOFT)
    top = p.arrow(x+60, top-6, 84, "run the 10 original tests")
    p.verdict(x, top, True, "passes all 10")
    p.verdict(x+450, top, False, "fails")
    top -= 90
    top = p.text("Analysts use decompilers to study <b>malware</b>, audit programs for <b>vulnerabilities</b>, "
                 "and maintain software whose source is lost. The recovered C can <b>look right but behave "
                 "differently</b>.", x, top, COL)-34
    question = ("<b>Our question.</b> An analyst may face thousands of decompiled functions. Can we tell, "
                "<b>before testing</b>, which ones to trust? Earlier studies tested and classified decompiler "
                "errors across benchmarks [1, 2]. We predict, per function, whether the output works.")
    style_height = Paragraph(question, ParagraphStyle("q", fontName="Helvetica", fontSize=BODY,
                                                       leading=round(BODY*1.3))).wrap(COL-70, 10000)[1]
    p.box(x, top, COL, style_height+64, WHITE, TEAL)
    p.text(question, x+35, top-32, COL-70)
    return top-style_height-64


def approach(p, x, top, s, comparison):
    top = p.heading(2, "What we did", x, top)
    steps = [
        ("Ground truth.", f"{s['dev_records']+s['valid_records']:,} real C functions from ExeBench [3], compiled with "
         f"and without optimization and decompiled by Ghidra (and by RetDec for {s['paired_requested']:,}). An output "
         "<b>passes</b> if it compiles and matches the original on all 10 tests."),
        ("Clues, no execution.", f"{s['feature_count']} static features: instruction mix, control flow, size, and "
         "the shape of the recovered C."),
        ("Models.", "Four classifier families against one-clue baselines, always tested on functions held out "
         "of training."),
    ]
    for lead, body in steps:
        top = p.text(f"<b>{lead}</b> {body}", x, top, COL)-24
    top -= 18
    top = p.text("<b>How well does each model rank outputs?</b>", x, top, COL, 36)-24
    rows = comparison[(comparison.split == "function") & (comparison.target == "raw")]
    rows = rows.sort_values("roc_auc", ascending=False)
    label_w, value_w, row_h, bar_h = 470, 96, 62, 40
    x0, x1 = x+label_w, x+COL-value_w
    scale = lambda v: x0+(x1-x0)*(v-.5)/.5
    pdf = p.pdf
    chart_top = top
    bottom = chart_top-len(rows)*row_h
    pdf.setLineWidth(1.5)
    pdf.setStrokeColor(GRID)
    pdf.setFont("Helvetica", 24)
    pdf.setFillColor(MUTED)
    for tick in (.5, .6, .7, .8, .9, 1.0):
        pdf.line(scale(tick), chart_top, scale(tick), bottom)
        pdf.drawCentredString(scale(tick), bottom-32, f"{tick:.1f}")
    for i, r in enumerate(rows.itertuples()):
        y = chart_top-i*row_h-(row_h+bar_h)/2
        baseline = r.model in BASELINES
        pdf.setFillColor(MUTED if baseline else INK)
        pdf.setFont("Helvetica" if baseline else "Helvetica-Bold", SMALL)
        pdf.drawRightString(x0-18, y+bar_h/2-10, MODEL_LABELS[r.model])
        width = scale(r.roc_auc)-x0
        if width > 1:
            pdf.setFillColor(BASE if baseline else TEAL)
            pdf.roundRect(x0, y, width, bar_h, 4, stroke=0, fill=1)
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold" if not baseline else "Helvetica", SMALL)
        pdf.drawString(x0+max(width, 0)+12, y+bar_h/2-10, f"{r.roc_auc:.2f}")
    top = bottom-52
    top = p.text("Score = chance that a passing output is ranked above a failing one (ROC-AUC). "
                 "0.5 is a coin flip and 1.0 is perfect. Development functions, both decompilers.",
                 x, top, COL, 26, color=MUTED)
    return top


def findings(p, x, top, coverage, router):
    top = p.heading(3, "What we found", x, top)
    top = p.text("<b>Score first, then check the riskiest outputs</b>", x, top, COL, 36)-22
    pdf = p.pdf
    pdf.setFillColor(BASE)
    pdf.rect(x, top-26, 30, 30, stroke=0, fill=1)
    pdf.setFillColor(TEAL)
    pdf.rect(x+330, top-26, 30, 30, stroke=0, fill=1)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica", 26)
    pdf.drawString(x+42, top-22, "All outputs")
    pdf.drawString(x+372, top-22, "70% the model trusts most")
    top -= 60
    groups = [("ghidra", "O0", "Ghidra", "unoptimized"), ("ghidra", "O3", "Ghidra", "optimized (-O3)"),
              ("retdec", "O0", "RetDec", "unoptimized")]
    chart_h, axis_w = 420, 84
    x0, base_y = x+axis_w, top-chart_h
    span = COL-axis_w
    pdf.setLineWidth(1.5)
    pdf.setFont("Helvetica", 24)
    for tick in (0, 25, 50, 75, 100):
        y = base_y+chart_h*tick/100
        pdf.setStrokeColor(GRID if tick else MUTED)
        pdf.line(x0, y, x+COL, y)
        pdf.setFillColor(MUTED)
        pdf.drawRightString(x0-14, y-8, f"{tick}%")
    group_w = span/len(groups)
    bar_w = 116
    for i, (tool, level, name, setting) in enumerate(groups):
        row = coverage[(coverage.tool == tool) & (coverage.level == level) & (~coverage.stripped.astype(bool))].iloc[0]
        center = x0+group_w*(i+.5)
        for value, color, dx in ((row.base_rate, BASE, -bar_w-2), (row.pass_rate, TEAL, 2)):
            height = chart_h*value
            pdf.setFillColor(color)
            pdf.roundRect(center+dx, base_y, bar_w, height, 4, stroke=0, fill=1)
            pdf.rect(center+dx, base_y, bar_w, min(height, 4), stroke=0, fill=1)
            pdf.setFillColor(INK)
            pdf.setFont("Helvetica-Bold", SMALL)
            pdf.drawCentredString(center+dx+bar_w/2, base_y+height+12, f"{100*value:.0f}%")
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", 26)
        pdf.drawCentredString(center, base_y-36, name)
        pdf.setFont("Helvetica", 24)
        pdf.drawCentredString(center, base_y-64, setting)
    top = base_y-86
    top = p.text("Pass rate before and after setting aside the 30% of outputs with the lowest scores. "
                 "Binaries without symbol names look the same.", x, top, COL, 26, color=MUTED)-40

    top = p.text("<b>Choosing the decompiler per function helps a little</b>", x, top, COL, 36)-26
    rows = [("Always use Ghidra", router["fixed"], BASE), ("Model picks the tool", router["router"], TEAL),
            ("Best possible (oracle)", router["oracle"], None)]
    label_w = 400
    lo, hi = .66, .72
    x0, x1 = x+label_w, x+COL-30
    scale = lambda v: x0+(x1-x0)*(v-lo)/(hi-lo)
    row_h = 62
    bottom = top-len(rows)*row_h
    pdf.setLineWidth(1.5)
    pdf.setFont("Helvetica", 24)
    for tick in (.66, .68, .70, .72):
        pdf.setStrokeColor(GRID)
        pdf.line(scale(tick), top, scale(tick), bottom)
        pdf.setFillColor(MUTED)
        pdf.drawCentredString(scale(tick), bottom-32, f"{100*tick:.0f}%")
    for i, (label, value, color) in enumerate(rows):
        y = top-i*row_h-row_h/2
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica", SMALL)
        pdf.drawRightString(x0-24, y-10, label)
        pdf.setLineWidth(4)
        pdf.setStrokeColor(TEAL if color is None else color)
        pdf.setFillColor(WHITE if color is None else color)
        pdf.circle(scale(value), y, 16, stroke=1, fill=1)
        pdf.setFillColor(INK)
        pdf.setFont("Helvetica-Bold", SMALL)
        pdf.drawString(scale(value)+28 if value < .705 else scale(value)-128, y-10, f"{100*value:.1f}%")
    top = bottom-52
    top = p.text(f"Share of {router['n']:,} function settings that pass. RetDec ran on development functions "
                 "only, so this gain has no held-out test.", x, top, COL, 26, color=MUTED)
    return top


def bottom_band(p, top, s, router, rejection, retdec_signature, gains, best_baseline):
    height = top-180
    width = 2*COL+GUTTER
    p.box(EDGE, top, width, height, INK)
    p.text("Conclusions", EDGE+50, top-40, width-100, 46, font="Helvetica-Bold", color=WHITE)
    y = top-112
    gain_lo, gain_hi = (100*g for g in gains)
    points = [
        f"<b>Cheap static clues predict whether decompiled code works.</b> The random forest scored "
        f"{s['ghidra_final_auc']} on a clean final test of Ghidra outputs, far above any one-clue baseline "
        f"(at most {best_baseline:.2f}).",
        f"<b>Scores make triage cheaper.</b> Keeping the 70% most trusted outputs raised the pass rate by "
        f"{gain_lo:.0f} to {gain_hi:.0f} percentage points.",
        f"<b>Switching decompilers gains little.</b> RetDec rarely succeeds where Ghidra fails, so even a perfect "
        f"choice adds only {100*router['oracle_gap']:.1f} points.",
    ]
    for point in points:
        y = p.text(point, EDGE+50, y, width-100, 34, 44, color=WHITE, bullet=True)-18
    x = EDGE+width+GUTTER
    p.box(x, top, COL, height, WHITE, TEAL)
    p.text("Key challenges", x+40, top-40, COL-80, 46, font="Helvetica-Bold")
    y = top-112
    challenges = [
        f"<b>Even originals failed.</b> {100*rejection:.0f}% of original functions did not pass their own tests "
        "in our harness, so we excluded them.",
        f"<b>Interface, not logic.</b> {100*retdec_signature:.0f}% of RetDec's compile failures were mismatched "
        "function signatures.",
        f"<b>Scale.</b> {s['matrix']:,} build and decompile jobs needed batched, memory-capped Ghidra runs.",
    ]
    for point in challenges:
        y = p.text(point, x+40, y, COL-80, 30, 38, bullet=True)-14
    return min(y, top-height)


def render(data, output, title, authors):
    s, _, _, comparison, _, _, coverage, router = data
    pdf = Canvas(str(output), pagesize=(W, H), pageCompression=1, invariant=1)
    pdf.setTitle(title + " | SI 670 poster")
    pdf.setAuthor(authors)
    p = Poster(pdf)
    pdf.setFillColor(PAPER)
    pdf.rect(0, 0, W, H, fill=1, stroke=0)

    header = 340
    pdf.setFillColor(INK)
    pdf.rect(0, H-header, W, header, fill=1, stroke=0)
    qr_size = 250
    qr_x = W-EDGE-qr_size
    p.text("SI 670 APPLIED MACHINE LEARNING  •  UNIVERSITY OF MICHIGAN  •  FALL 2026", EDGE, H-46,
           qr_x-EDGE-60, 28, font="Helvetica-Bold", color=colors.HexColor("#B7DFDC"))
    p.text(escape(title), EDGE, H-100, qr_x-EDGE-60, 118, 124, "Helvetica-Bold", WHITE)
    p.text(escape(authors) + "  •  Team MAN", EDGE, H-250, qr_x-EDGE-60, 40, font="Helvetica", color=WHITE)
    pdf.setFillColor(WHITE)
    pdf.roundRect(qr_x-14, H-header+50-14, qr_size+28, qr_size+28, 12, stroke=0, fill=1)
    qr = QrCodeWidget(REPO)
    x0, y0, x1, y1 = qr.getBounds()
    drawing = Drawing(qr_size, qr_size, transform=[qr_size/(x1-x0), 0, 0, qr_size/(y1-y0), 0, 0])
    drawing.add(qr)
    renderPDF.draw(drawing, pdf, qr_x, H-header+50)
    p.text("Scan for the code<br/>and full report", qr_x-330, H-header+210, 290, 26,
           color=colors.HexColor("#B7DFDC"), align=2)

    banner_top = H-header-40
    banner_h = 230
    p.box(EDGE, banner_top, W-2*EDGE, banner_h, TEAL_SOFT)
    share = round(100*float(s["ghidra_final_auc"]))
    pdf.setFillColor(TEAL)
    pdf.setFont("Helvetica-Bold", 170)
    pdf.drawString(EDGE+60, banner_top-banner_h/2-60, f"{share}%")
    hero_w = pdf.stringWidth(f"{share}%", "Helvetica-Bold", 170)
    p.text("Shown one decompiled function that passes its tests and one that fails, our model picks the passing "
           "one this often, on functions it never saw during training.", EDGE+60+hero_w+60,
           banner_top-banner_h/2+62, W-2*EDGE-hero_w-200, 50, 62, "Helvetica-Bold")

    column_top = banner_top-banner_h-60
    band_top = 580
    xs = [EDGE+i*(COL+GUTTER) for i in range(3)]
    ends = [background(p, xs[0], column_top), approach(p, xs[1], column_top, s, comparison),
            findings(p, xs[2], column_top, coverage, router)]
    if min(ends) < band_top+40:
        raise ValueError(f"poster columns overflow into the bottom band: {[round(e) for e in ends]}")
    review = s["review"]
    reference = review["reference_review"]["population"]
    excluded = reference["reference_mismatch"]["attempts"]
    rejection = excluded/(excluded+reference["eligible"]["attempts"])
    rejections = review["adapter_rejections"]
    dev = rejections[rejections.split.eq("test_real")]
    signature = dev[dev.adapter_reason.isin(["argument_count", "return_presence"]) & dev.tool.eq("retdec")]
    raw = comparison[(comparison.split == "function") & (comparison.target == "raw")]
    best_baseline = raw[raw.model.isin(BASELINES)].roc_auc.max()
    end = bottom_band(p, band_top, s, router, rejection, len(signature)/s["retdec_compile"],
                      (coverage.gain.min(), coverage.gain.max()), best_baseline)
    if end < 180:
        raise ValueError(f"poster bottom band overflows: {end:.0f}")

    pdf.setFillColor(INK)
    pdf.rect(0, 0, W, 130, fill=1, stroke=0)
    p.text("[1] Liu and Wang, ISSTA 2020.   [2] Dramko et al., USENIX Security 2024.   [3] Armengol-Esté et al., "
           "ExeBench, MAPS 2022.   Ghidra 12.2  •  RetDec 5.0  •  scikit-learn  •  "
           "github.com/Lucktaken/decompiler", EDGE, 84, W-2*EDGE, 26, color=WHITE)
    pdf.showPage()
    pdf.save()
