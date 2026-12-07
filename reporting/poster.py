"""Render the 48 by 36 inch poster as a PDF and as an editable PowerPoint file.

The poster is written for visitors who may not know what a compiler is. It opens with an
everyday analogy next to real code, then shows how we built the test bed, how well the model
predicts success, and what a score is good for. Every number comes from the measured results
passed in by reporting.deliverables.

Both outputs are drawn from one list of shapes, so the PDF and the .pptx share a layout.
"""

import html
import re
from xml.sax.saxutils import escape

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Rect
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

W, H = 48*72, 36*72
EDGE, GAP, PAD = 100, 36, 40
REPO = "https://github.com/Lucktaken/decompiler"

INK = "#19334A"
NAVY = "#22425E"
TEAL = "#157B72"
TEAL_SOFT = "#D7ECEA"
AMBER_SOFT = "#FBE3BD"
ORANGE = "#E07B39"
PAPER = "#F2F7FA"
MUTED = "#4F6377"
GRID = "#D5DEE6"
BASE = "#A3B1BE"
PASS = "#008A17"
FAIL = "#C62F30"
WHITE = "#FFFFFF"
LIGHT = "#B7DFDC"
HERO = "#8ED3CB"

BODY, SMALL = 30, 26

MODEL_LABELS = {"forest": "Random forest", "hist": "Gradient boosting", "svm": "SVM (RBF kernel)",
                "logistic": "Logistic regression", "tool": "Baseline: decompiler name",
                "size": "Baseline: function size", "level": "Baseline: optimization level",
                "prior": "Baseline: always guess “pass”"}
BASELINES = {"tool", "size", "level", "prior"}
CLUES = {"asm": "Instruction mix", "c": "Shape of the decompiled C", "halstead": "Code complexity",
         "meta": "Build settings", "cfg": "Control flow and size", "ratio": "Ratios of the above"}


def style(size, leading, font, color, align=0, bullet=False):
    return ParagraphStyle("p", fontName=font, fontSize=size, leading=leading, textColor=colors.HexColor(color),
                          alignment=align, leftIndent=size*1.1 if bullet else 0, bulletIndent=0,
                          bulletFontName=font, bulletFontSize=size, bulletColor=colors.HexColor(color))


class Scene:
    """A flat list of shapes in points, with the origin at the bottom left as in PDF."""

    def __init__(self):
        self.items = []

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0, r=0, name=None):
        self.items.append(("rect", dict(x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, lw=lw, r=r, name=name)))

    def circle(self, cx, cy, r, fill=None, stroke=None, lw=0):
        self.items.append(("circle", dict(cx=cx, cy=cy, r=r, fill=fill, stroke=stroke, lw=lw)))

    def poly(self, points, fill=None, stroke=None, lw=0, closed=True):
        self.items.append(("poly", dict(points=points, fill=fill, stroke=stroke, lw=lw, closed=closed)))

    def boxes(self, rects, fill):
        self.items.append(("boxes", dict(rects=rects, fill=fill)))

    def text(self, markup, x, top, width, size=BODY, leading=None, font="Helvetica", color=INK, align=0,
             bullet=False):
        leading = leading or round(size*1.28)
        p = Paragraph(markup, style(size, leading, font, color, align, bullet), bulletText="•" if bullet else None)
        _, height = p.wrap(width, 10000)
        self.items.append(("text", dict(markup=markup, x=x, top=top, w=width, h=height, size=size, leading=leading,
                                        font=font, color=color, align=align, bullet=bullet)))
        return top-height

    def line(self, segments, x, baseline, size, anchor="left"):
        """One line of text in runs of (text, font, color, highlight)."""
        widths = [stringWidth(text, font, size) for text, font, *_ in segments]
        total = sum(widths)
        x0 = {"left": x, "center": x-total/2, "right": x-total}[anchor]
        offset = x0
        for (text, font, color, *rest), width in zip(segments, widths):
            if rest and rest[0]:
                self.rect(offset-2, baseline-size*.28, width+4, size*1.18, fill=rest[0], r=4)
            offset += width
        self.items.append(("line", dict(segments=[s[:3] for s in segments], x=x0, baseline=baseline, size=size,
                                        width=total)))
        return total

    def label(self, text, x, baseline, size=SMALL, font="Helvetica", color=INK, anchor="left"):
        return self.line([(text, font, color)], x, baseline, size, anchor)

    def arrow(self, x1, y, x2, color=MUTED, lw=6):
        self.poly([(x1, y), (x2-22, y)], stroke=color, lw=lw, closed=False)
        self.poly([(x2-26, y+17), (x2, y), (x2-26, y-17)], fill=color)

    def tick(self, cx, cy, ok, color, lw=7):
        if ok:
            self.poly([(cx-16, cy), (cx-4, cy-13), (cx+18, cy+14)], stroke=color, lw=lw, closed=False)
        else:
            self.poly([(cx-14, cy-14), (cx+14, cy+14)], stroke=color, lw=lw, closed=False)
            self.poly([(cx-14, cy+14), (cx+14, cy-14)], stroke=color, lw=lw, closed=False)


# ----------------------------------------------------------------------------------------------- PDF


def draw_pdf(scene, output, title, authors):
    pdf = Canvas(str(output), pagesize=(W, H), pageCompression=1, invariant=1)
    pdf.setTitle(title + " | SI 670 poster")
    pdf.setAuthor(authors)
    for kind, a in scene.items:
        if kind in ("rect", "circle", "poly"):
            if a.get("fill"):
                pdf.setFillColor(colors.HexColor(a["fill"]))
            if a.get("stroke"):
                pdf.setStrokeColor(colors.HexColor(a["stroke"]))
                pdf.setLineWidth(a["lw"])
                pdf.setLineCap(1)
                pdf.setLineJoin(1)
            fill, stroke = int(bool(a.get("fill"))), int(bool(a.get("stroke")))
        if kind == "rect":
            if a["r"]:
                pdf.roundRect(a["x"], a["y"], a["w"], a["h"], a["r"], stroke=stroke, fill=fill)
            else:
                pdf.rect(a["x"], a["y"], a["w"], a["h"], stroke=stroke, fill=fill)
        elif kind == "circle":
            pdf.circle(a["cx"], a["cy"], a["r"], stroke=stroke, fill=fill)
        elif kind == "poly":
            path = pdf.beginPath()
            path.moveTo(*a["points"][0])
            for point in a["points"][1:]:
                path.lineTo(*point)
            if a["closed"]:
                path.close()
            pdf.drawPath(path, stroke=stroke, fill=fill if a["closed"] else 0)
        elif kind == "boxes":
            pdf.setFillColor(colors.HexColor(a["fill"]))
            for x, y, w, h in a["rects"]:
                pdf.rect(x, y, w, h, stroke=0, fill=1)
        elif kind == "text":
            p = Paragraph(a["markup"], style(a["size"], a["leading"], a["font"], a["color"], a["align"], a["bullet"]),
                          bulletText="•" if a["bullet"] else None)
            p.wrap(a["w"], 10000)
            p.drawOn(pdf, a["x"], a["top"]-a["h"])
        elif kind == "line":
            x = a["x"]
            for text, font, color in a["segments"]:
                pdf.setFont(font, a["size"])
                pdf.setFillColor(colors.HexColor(color))
                pdf.drawString(x, a["baseline"], text)
                x += stringWidth(text, font, a["size"])
    pdf.showPage()
    pdf.save()


# ---------------------------------------------------------------------------------------------- PPTX


def font_parts(font):
    family = "Courier New" if font.startswith("Courier") else "Arial"
    return family, "Bold" in font, "Oblique" in font


def runs(markup):
    """Split simple Paragraph markup (<b>, <i>, <br/>) into paragraphs of (text, bold, italic) runs."""
    paragraphs, current, bold, italic = [], [], False, False
    for token in re.split(r"(<br\s*/>|</?b>|</?i>)", markup):
        if not token:
            continue
        if re.fullmatch(r"<br\s*/>", token):
            paragraphs.append(current)
            current = []
        elif token in ("<b>", "</b>"):
            bold = token == "<b>"
        elif token in ("<i>", "</i>"):
            italic = token == "<i>"
        else:
            current.append((html.unescape(token), bold, italic))
    paragraphs.append(current)
    return paragraphs


def draw_pptx(scene, output, title, authors, notes=None):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Pt(W), Pt(H)
    prs.core_properties.title = title + " | SI 670 poster"
    prs.core_properties.author = authors
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    shapes = slide.shapes
    rgb = lambda hexcolor: RGBColor.from_string(hexcolor.lstrip("#"))
    align = {0: PP_ALIGN.LEFT, 1: PP_ALIGN.CENTER, 2: PP_ALIGN.RIGHT}

    def plain(shape, fill, stroke, lw):
        style_element = shape._element.find(qn("p:style"))
        if style_element is not None:
            shape._element.remove(style_element)
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb(fill)
        else:
            shape.fill.background()
        if stroke:
            shape.line.color.rgb = rgb(stroke)
            shape.line.width = Pt(lw)
        else:
            shape.line.fill.background()
        shape.shadow.inherit = False
        return shape

    def freeform(points, closed):
        builder = shapes.build_freeform(Pt(points[0][0]), Pt(H-points[0][1]), scale=1.0)
        builder.add_line_segments([(Pt(x), Pt(H-y)) for x, y in points[1:]], close=closed)
        return builder.convert_to_shape()

    def frame(box, x, top, w, h):
        tf = box.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        return tf

    def add_run(paragraph, text, font, size, color, bold=None, italic=None):
        family, font_bold, font_italic = font_parts(font)
        run = paragraph.add_run()
        run.text = text
        run.font.name = family
        run.font.size = Pt(size)
        run.font.bold = font_bold if bold is None else (bold or font_bold)
        run.font.italic = font_italic if italic is None else (italic or font_italic)
        run.font.color.rgb = rgb(color)

    for kind, a in scene.items:
        if kind == "rect":
            shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if a["r"] else MSO_SHAPE.RECTANGLE
            shape = shapes.add_shape(shape_type, Pt(a["x"]), Pt(H-a["y"]-a["h"]), Pt(a["w"]), Pt(a["h"]))
            if a["r"]:
                shape.adjustments[0] = min(.5, a["r"]/min(a["w"], a["h"]))
            plain(shape, a["fill"], a["stroke"], a["lw"])
            if a.get("name"):
                shape.name = a["name"]
        elif kind == "circle":
            r = a["r"]
            shape = shapes.add_shape(MSO_SHAPE.OVAL, Pt(a["cx"]-r), Pt(H-a["cy"]-r), Pt(2*r), Pt(2*r))
            plain(shape, a["fill"], a["stroke"], a["lw"])
        elif kind == "poly":
            plain(freeform(a["points"], a["closed"]), a["fill"] if a["closed"] else None, a["stroke"], a["lw"])
        elif kind == "boxes":
            first = a["rects"][0]
            builder = shapes.build_freeform(Pt(first[0]), Pt(H-first[1]), scale=1.0)
            for i, (x, y, w, h) in enumerate(a["rects"]):
                if i:
                    builder.move_to(Pt(x), Pt(H-y))
                builder.add_line_segments([(Pt(x+w), Pt(H-y)), (Pt(x+w), Pt(H-y-h)), (Pt(x), Pt(H-y-h))], close=True)
            shape = plain(builder.convert_to_shape(), a["fill"], None, 0)
            shape.name = "QR code"
        elif kind == "text":
            box = shapes.add_textbox(Pt(a["x"]), Pt(a["top"]), Pt(a["w"]+4), Pt(a["h"]+8))
            box.top = Pt(H-a["top"])
            tf = frame(box, a["x"], a["top"], a["w"], a["h"])
            for i, paragraph_runs in enumerate(runs(a["markup"])):
                paragraph = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                paragraph.alignment = align[a["align"]]
                paragraph.line_spacing = Pt(a["leading"])
                paragraph.space_after = Pt(0)
                paragraph.space_before = Pt(0)
                if a["bullet"]:
                    p_pr = paragraph._p.get_or_add_pPr()
                    indent = Emu(Pt(a["size"]*1.1))
                    p_pr.set("marL", str(indent))
                    p_pr.set("indent", str(-indent))
                    bullet = p_pr.makeelement(qn("a:buChar"), {"char": "•"})
                    p_pr.append(bullet)
                for text, bold, italic in paragraph_runs:
                    add_run(paragraph, text, a["font"], a["size"], a["color"], bold, italic)
        elif kind == "line":
            size = a["size"]
            box = shapes.add_textbox(Pt(a["x"]), Pt(H-a["baseline"]-size*.92), Pt(a["width"]+size), Pt(size*1.3))
            tf = frame(box, 0, 0, 0, 0)
            tf.word_wrap = False
            paragraph = tf.paragraphs[0]
            paragraph.line_spacing = 1.0
            for text, font, color in a["segments"]:
                add_run(paragraph, text, font, size, color)
    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    prs.save(str(output))


# -------------------------------------------------------------------------------------------- layout


def card(scene, x, top, w, h, fill=WHITE, stroke=GRID, name=None):
    scene.rect(x, top-h, w, h, fill=fill, stroke=stroke, lw=2 if stroke else 0, r=22, name=name)


def heading(scene, number, title, x, top, width, color=INK, badge=TEAL):
    scene.circle(x+32, top-34, 32, fill=badge)
    scene.label(str(number), x+32, top-49, 40, "Helvetica-Bold", WHITE, "center")
    scene.text(escape(title), x+84, top-10, width-84, 46, 52, "Helvetica-Bold", color)
    return top-92


def pill(scene, x, top, w, ok, label, h=58):
    color = PASS if ok else FAIL
    scene.rect(x, top-h, w, h, fill=WHITE, stroke=color, lw=4, r=h/2)
    scene.tick(x+40, top-h/2, ok, color)
    scene.label(label, x+76, top-h/2-9, SMALL, "Helvetica-Bold")


def header(scene, s):
    top, height = H, 360
    scene.rect(0, H-height, W, height, fill=INK)
    scene.label("SI 670 APPLIED MACHINE LEARNING  •  UNIVERSITY OF MICHIGAN  •  FALL 2026", EDGE, H-58, 26,
                "Helvetica-Bold", LIGHT)
    y = scene.text("Predicting When Decompilers Fail", EDGE, H-80, 1900, 100, 108, "Helvetica-Bold", WHITE)
    y = scene.text("Yifei Xu, Chenxi Jiang, and Wentao He  •  Team MAN", EDGE, y-18, 1900, 34, 40,
                   color=WHITE)
    scene.text("Can we tell, before testing, which decompiled code to trust?", EDGE, y-14, 1900, 40, 46,
               "Helvetica-Bold", HERO)

    box_x, box_w, box_top, box_h = 2040, 1000, top-36, 288
    scene.rect(box_x, box_top-box_h, box_w, box_h, fill=NAVY, r=22)
    share = f"{round(100*float(s['ghidra_final_auc']))}%"
    number_w = scene.label(share, box_x+40, box_top-box_h/2-52, 150, "Helvetica-Bold", HERO)
    words = ("Shown one decompiled function that passes its tests and one that fails, our model picks the passing "
             "one this often, on functions it never saw.")
    text_x = box_x+40+number_w+40
    probe = Paragraph(words, style(30, 38, "Helvetica-Bold", WHITE))
    _, text_h = probe.wrap(box_x+box_w-40-text_x, 10000)
    scene.text(words, text_x, box_top-(box_h-text_h)/2, box_x+box_w-40-text_x, 30, 38, "Helvetica-Bold", WHITE)

    qr_size, qr_x = 236, W-EDGE-236
    scene.rect(qr_x-12, box_top-box_h+52, qr_size+24, qr_size+24, fill=WHITE, r=12)
    widget = QrCodeWidget(REPO)
    x0, y0, x1, y1 = widget.getBounds()
    scale = qr_size/(x1-x0)
    modules = [(qr_x+(r.x-x0)*scale, box_top-box_h+64+(r.y-y0)*scale, r.width*scale, r.height*scale)
               for r in widget.draw().contents if isinstance(r, Rect) and r.fillColor not in (None, colors.white)]
    scene.boxes(modules, INK)
    scene.label("Scan for code and report", qr_x+qr_size/2, box_top-box_h+16, 24, color=LIGHT, anchor="center")
    return H-height


def explainer(scene, x, top, w, h):
    card(scene, x, top, w, h, name="Explainer")
    inner, left = w-2*PAD, x+PAD
    y = heading(scene, 1, "What are compilers and decompilers?", left, top-PAD, inner)
    y = scene.text("A <b>compiler</b> translates code that people write into <b>machine code</b>, the numbers a "
                   "processor runs. A <b>decompiler</b> tries to translate machine code back. Names, notes and "
                   "structure are thrown away on the way there, so the decompiler has to guess them.",
                   left, y, inner, BODY, 38)-26
    columns = [("tag", 150), ("written", 500), ("compile", 120), ("machine", 420), ("decompile", 150),
               ("rebuilt", 500), ("test", 120), ("check", 380)]
    xs, offset = {}, left
    for key, width in columns:
        xs[key] = (offset, width)
        offset += width
    titles = {"written": "Written by a person", "machine": "Run by the computer",
              "rebuilt": "Rebuilt by the decompiler", "check": "Checked"}
    verbs = {"compile": "compile", "decompile": "decompile", "test": "test"}
    for key, text in titles.items():
        cx, cw = xs[key]
        scene.label(text, cx, y-28, SMALL, "Helvetica-Bold", TEAL)
    for key, text in verbs.items():
        cx, cw = xs[key]
        scene.label(text, cx+cw/2, y-28, SMALL, "Helvetica-Oblique", MUTED, "center")
    y -= 52

    def row(tag, height, cards, verdicts):
        nonlocal y
        tx, tw = xs["tag"]
        tag_lines = tag.split("\n")
        for i, part in enumerate(tag_lines):
            scene.label(part, tx, y-height/2+16-i*34+(len(tag_lines)-1)*17, SMALL, "Helvetica-Bold", MUTED)
        for key, draw in cards.items():
            cx, cw = xs[key]
            draw(cx, y, cw-14, height)
        for key in ("compile", "decompile", "test"):
            ax, aw = xs[key]
            scene.arrow(ax+4, y-height/2, ax+aw-22)
        cx, cw = xs["check"]
        pill(scene, cx, y-height/2+70, cw-10, True, verdicts[0])
        pill(scene, cx, y-height/2-12, cw-10, False, verdicts[1])
        y -= height

    def note_card(label, lines, fill=WHITE, mono=False, size=SMALL, step=34):
        def draw(cx, top, cw, height):
            scene.rect(cx, top-height, cw, height, fill=fill, stroke=GRID, lw=2, r=14)
            scene.label(label.upper(), cx+20, top-36, 24, "Helvetica-Bold", MUTED)
            body = len(lines)*step
            start = top-48-(height-48-body)/2-size*.85
            for i, segments in enumerate(lines):
                parts = [(text, ("Courier" if mono else "Helvetica"), INK, mark) for text, mark in segments]
                scene.line(parts, cx+20, start-i*step, size)
        return draw

    t, a = TEAL_SOFT, AMBER_SOFT
    row("Everyday\nanalogy", 168, {
        "written": note_card("Grandma's recipe", [[("Pancakes", t), (": whisk 2 eggs", None)],
                                                   [("into 1 cup of milk.", None)], [("Tip: don't overmix!", t)]]),
        "machine": note_card("Kitchen robot steps", [[("PUMP 1, 2", None)], [("PUMP 2, 240", None)],
                                                      [("MIX 30", None)]], mono=True),
        "rebuilt": note_card("Recipe rebuilt from steps", [[("Recipe_1", a), (": mix ", None), ("item_1", a),
                                                            (" (2)", None)],
                                                           [("with ", None), ("item_2", a), (" (240 ml).", None)],
                                                           [("Mix 30 s.", None)]], PAPER),
    }, ("Same dish", "Different dish"))
    y -= 22
    code = 25
    row("Real\ncode", 232, {
        "written": note_card("Source code (C)", [[("// cost of an order", t)],
                                                 [("int ", None), ("total_price", t), ("(int ", None), ("qty", t),
                                                  (",", None)],
                                                 [("    int ", None), ("unit", t), (") {", None)],
                                                 [("    return ", None), ("qty", t), (" * ", None), ("unit", t),
                                                  (";", None)], [("}", None)]], mono=True, size=code, step=32),
        "machine": note_card("Machine code (x86-64)", [[("89 f8     mov  eax, edi", None)],
                                                       [("0f af c6  imul eax, esi", None)],
                                                       [("c3        ret", None)]], mono=True, size=code, step=32),
        "rebuilt": note_card("Decompiled C (Ghidra)", [[("int ", None), ("FUN_00101139", a), ("(int ", None),
                                                        ("param_1", a), (",", None)],
                                                       [("    int ", None), ("param_2", a), (") {", None)],
                                                       [("    return ", None), ("param_1", a), (" * ", None),
                                                        ("param_2", a), (";", None)], [("}", None)]],
                             PAPER, mono=True, size=code, step=32),
    }, ("Passes all 10", "Fails a test"))
    y -= 20
    lx = xs["written"][0]
    scene.rect(lx, y-30, 26, 26, fill=TEAL_SOFT, stroke=TEAL, lw=2)
    width = scene.label("Names and notes the author chose", lx+38, y-26, 24, color=MUTED)
    scene.rect(lx+38+width+40, y-30, 26, 26, fill=AMBER_SOFT, stroke=ORANGE, lw=2)
    width2 = scene.label("Names the decompiler had to invent", lx+38+width+78, y-26, 24, color=MUTED)
    scene.label("Illustration. The test bed uses real functions.", lx+38+width+78+width2+60, y-26, 24,
                "Helvetica-Oblique", MUTED)
    return y-30


def icon(scene, kind, cx, cy):
    scene.circle(cx, cy, 38, fill=TEAL_SOFT)
    if kind == "bug":
        scene.circle(cx, cy-4, 15, fill=TEAL)
        scene.circle(cx, cy+16, 9, fill=TEAL)
        for dy in (-12, -2, 8):
            scene.poly([(cx-26, cy+dy-6), (cx+26, cy+dy-6)], stroke=TEAL, lw=4, closed=False)
    elif kind == "search":
        scene.circle(cx-5, cy+5, 15, stroke=TEAL, lw=6)
        scene.poly([(cx+6, cy-6), (cx+20, cy-20)], stroke=TEAL, lw=7, closed=False)
    elif kind == "file":
        scene.poly([(cx-16, cy+22), (cx+6, cy+22), (cx+16, cy+12), (cx+16, cy-22), (cx-16, cy-22)], fill=TEAL)
        scene.label("?", cx, cy-12, 30, "Helvetica-Bold", WHITE, "center")
    elif kind == "game":
        scene.rect(cx-26, cy-14, 52, 28, fill=TEAL, r=13)
        scene.poly([(cx-17, cy), (cx-7, cy)], stroke=WHITE, lw=4, closed=False)
        scene.poly([(cx-12, cy-5), (cx-12, cy+5)], stroke=WHITE, lw=4, closed=False)
        scene.circle(cx+10, cy+4, 4, fill=WHITE)
        scene.circle(cx+17, cy-4, 4, fill=WHITE)


def motivation(scene, x, top, w, h):
    card(scene, x, top, w, h, name="Why decompilers")
    inner, left = w-2*PAD, x+PAD
    y = heading(scene, 2, "Why study decompilers?", left, top-PAD, inner)-6
    uses = [("bug", "<b>Malware analysis.</b> See what a suspicious program really does."),
            ("search", "<b>Security audits.</b> Find flaws in programs shipped without source code."),
            ("file", "<b>Lost source code.</b> Keep old software running after its source is gone."),
            ("game", "<b>Curiosity.</b> Learn how software you love works, like the physics of a classic "
                     "game, within the limits of its license.")]
    for kind, words in uses:
        bottom = scene.text(words, left+100, y, inner-100, 28, 35)
        icon(scene, kind, left+38, y-(y-bottom)/2)
        y = min(bottom, y-76)-40
    y = scene.text("In every case, a decompilation that <b>looks right but behaves differently</b> quietly misleads "
                   "the reader.", left, y-4, inner, 28, 35, color=TEAL)
    return y


def test_bed(scene, x, top, w, h, s):
    card(scene, x, top, w, h, name="Test bed")
    inner, left = w-2*PAD, x+PAD
    y = heading(scene, 3, "How we built the test bed", left, top-PAD, inner)-4
    review = s["review"]["reference_review"]["population"]
    excluded = review["reference_mismatch"]["attempts"]
    share = excluded/(excluded+review["eligible"]["attempts"])
    steps = [
        ("Collect", f"{s['dev_records']+s['valid_records']:,} real C functions from ExeBench [3], each with 10 "
                    "input/output tests."),
        ("Compile", "GCC, plain (-O0) and optimized (-O3), each with and without symbol names."),
        ("Decompile", f"Ghidra on every binary. RetDec on {s['paired_requested']:,} functions for a head-to-head."),
        ("Check", f"The original must pass its own tests ({100*share:.0f}% did not and were set aside). Decompiled "
                  "C passes only if it compiles and matches all 10."),
        ("Learn", f"{s['feature_count']} clues read without running anything feed 4 classifier families. Whole "
                  "functions are held out for testing."),
        ("Score", f"{s['dev_n']:,} development outputs, plus {s['final_n']:,} final-test outputs from functions "
                  "never used before."),
    ]
    rail = left+22
    first = y
    nodes = []
    for name, words in steps:
        bottom = scene.text(f"<b>{name}.</b> {words}", left+64, y, inner-64, 28, 35)
        nodes.append(y-18)
        y = bottom-22
    scene.items.insert(len(scene.items)-len(steps), ("poly", dict(points=[(rail, nodes[0]), (rail, nodes[-1])],
                                                                  fill=None, stroke=BASE, lw=5, closed=False)))
    for ny in nodes:
        scene.circle(rail, ny, 15, fill=TEAL, stroke=WHITE, lw=4)
    return y


def prediction(scene, x, top, w, h, comparison, permutation):
    card(scene, x, top, w, h, name="Prediction")
    inner, left = w-2*PAD, x+PAD
    y = heading(scene, 4, "Can we predict success?", left, top-PAD, inner)
    y = scene.text("<b>How well each model ranks outputs</b>", left, y, inner, BODY)-14
    rows = comparison[(comparison.split == "function") & (comparison.target == "raw")]
    rows = rows.sort_values("roc_auc", ascending=False)
    label_w, row_h, bar_h = 420, 36, 24
    x0, x1 = left+label_w, left+inner-90
    scale = lambda v: x0+(x1-x0)*(v-.5)/.5
    bottom = y-len(rows)*row_h
    for t in (.5, .6, .7, .8, .9, 1.0):
        scene.poly([(scale(t), y), (scale(t), bottom)], stroke=GRID, lw=1.5, closed=False)
        scene.label(f"{t:.1f}", scale(t), bottom-28, 24, color=MUTED, anchor="center")
    for i, r in enumerate(rows.itertuples()):
        yy = y-i*row_h-(row_h+bar_h)/2
        base = r.model in BASELINES
        scene.label(MODEL_LABELS[r.model], x0-16, yy+3, 24, "Helvetica" if base else "Helvetica-Bold",
                    MUTED if base else INK, "right")
        width = scale(r.roc_auc)-x0
        if width > 1:
            scene.rect(x0, yy, width, bar_h, fill=BASE if base else TEAL, r=4)
        scene.label(f"{r.roc_auc:.2f}", x0+max(width, 0)+10, yy+3, 24, "Helvetica" if base else "Helvetica-Bold")
    y = bottom-42
    y = scene.text("ROC-AUC: chance a pass is ranked above a fail. 0.5 is a coin flip.", left, y, inner, 24, 30,
                   color=MUTED)-24
    y = scene.text("<b>Which clues matter most</b> (loss when one family is shuffled)", left, y, inner, BODY)-12
    loss = permutation.groupby("block").pr_auc_loss.mean().sort_values(ascending=False).head(4)
    x0, x1 = left+label_w, left+inner-90
    top_loss = loss.max()
    for i, (block, value) in enumerate(loss.items()):
        yy = y-i*row_h-(row_h+bar_h)/2
        scene.label(CLUES[block], x0-16, yy+3, 24, "Helvetica-Bold" if i == 0 else "Helvetica", INK, "right")
        width = (x1-x0)*value/top_loss
        scene.rect(x0, yy, width, bar_h, fill=TEAL if i == 0 else BASE, r=4)
        scene.label(f"−{value:.2f}", x0+width+10, yy+3, 24, "Helvetica-Bold" if i == 0 else "Helvetica")
    return y-len(loss)*row_h


def triage(scene, x, top, w, h, coverage, router):
    card(scene, x, top, w, h, name="What a score buys")
    inner, left = w-2*PAD, x+PAD
    y = heading(scene, 5, "What does a score buy you?", left, top-PAD, inner)
    left_w, gap = 610, 60
    right = left+left_w+gap
    right_w = left+inner-right
    scene.text("<b>Check the lowest-scored 30% first</b>", left, y, left_w, BODY)
    y = scene.text("<b>Switch decompilers?</b>", right, y, right_w, BODY)-12

    bars = [("All outputs", BASE), ("Top 70% by score", TEAL), ("Lowest 30%", ORANGE)]
    offset = left
    for name, color in bars:
        scene.rect(offset, y-24, 24, 24, fill=color)
        offset += 34+scene.label(name, offset+34, y-21, 22)+26
    y -= 70
    chart_h, axis_w = 380, 74
    base_y = y-chart_h
    x0 = left+axis_w
    for tick in (0, 50, 100):
        ty = base_y+chart_h*tick/100
        scene.poly([(x0, ty), (left+left_w, ty)], stroke=GRID if tick else MUTED, lw=1.5, closed=False)
        scene.label(f"{tick}%", x0-12, ty-8, 22, color=MUTED, anchor="right")
    groups = [("ghidra", "O0", "Ghidra", "plain"), ("ghidra", "O3", "Ghidra", "optimized"),
              ("retdec", "O0", "RetDec", "plain")]
    group_w = (left+left_w-x0)/len(groups)
    bar_w = 52
    for i, (tool, level, name, setting) in enumerate(groups):
        row = coverage[(coverage.tool == tool) & (coverage.level == level) & (~coverage.stripped.astype(bool))].iloc[0]
        rest = (row.base_rate*row.n-row.pass_rate*row.accepted)/(row.n-row.accepted)
        center = x0+group_w*(i+.5)
        for j, (value, (_, color)) in enumerate(zip((row.base_rate, row.pass_rate, rest), bars)):
            bx = center+(j-1.5)*(bar_w+4)+2
            height = chart_h*value
            if height > 0:
                scene.rect(bx, base_y, bar_w, height, fill=color, r=4)
            scene.label(f"{100*value:.0f}", bx+bar_w/2, base_y+height+8, 22, "Helvetica-Bold", anchor="center")
        scene.label(name, center, base_y-28, 24, "Helvetica-Bold", anchor="center")
        scene.label(setting, center, base_y-54, 22, color=MUTED, anchor="center")

    lo, hi = .66, .72
    scale = lambda v: base_y+chart_h*(v-lo)/(hi-lo)
    axis_x = right+64
    for tick in (.66, .68, .70, .72):
        scene.poly([(axis_x, scale(tick)), (right+right_w, scale(tick))], stroke=GRID if tick > lo else MUTED,
                   lw=1.5, closed=False)
        scene.label(f"{100*tick:.0f}%", axis_x-12, scale(tick)-8, 22, color=MUTED, anchor="right")
    dots = [("Always", "Ghidra", router["fixed"], BASE), ("Model", "picks", router["router"], TEAL),
            ("Best", "possible", router["oracle"], None)]
    slot = (right+right_w-axis_x)/len(dots)
    for i, (top_line, bottom_line, value, color) in enumerate(dots):
        cx = axis_x+slot*(i+.5)
        scene.circle(cx, scale(value), 15, fill=WHITE if color is None else color, stroke=TEAL if color is None else color,
                     lw=4)
        scene.label(f"{100*value:.1f}", cx, scale(value)+26, 22, "Helvetica-Bold", anchor="center")
        scene.label(top_line, cx, base_y-28, 22, "Helvetica-Bold" if color == TEAL else "Helvetica", anchor="center")
        scene.label(bottom_line, cx, base_y-54, 22, "Helvetica-Bold" if color == TEAL else "Helvetica", anchor="center")
    y = base_y-74
    n = router["n"]
    failures = n-round(router["ghidra"]*n)
    y = scene.text(f"Pass rate, %. Right: {n:,} development function settings; note the zoomed axis. RetDec rescues "
                   f"only {router['r_only']} of the {failures} functions Ghidra fails.", left, y, inner, 22, 28,
                   color=MUTED)
    return y


def closing(scene, x, top, w, h, s, coverage, router, comparison, signature_share):
    card(scene, x, top, w, h, fill=INK, stroke=None, name="Conclusions")
    inner, left = w-2*PAD-20, x+PAD+10
    y = scene.text("Conclusions", left, top-PAD, inner, 44, 50, "Helvetica-Bold", WHITE)-16
    ghidra = coverage[coverage.tool == "ghidra"]
    rest = (ghidra.base_rate*ghidra.n-ghidra.pass_rate*ghidra.accepted)/(ghidra.n-ghidra.accepted)
    raw = comparison[(comparison.split == "function") & (comparison.target == "raw")]
    best_baseline = raw[raw.model.isin(BASELINES)].roc_auc.max()
    points = [
        f"<b>Decompiler success is predictable before testing.</b> From static clues alone, the random forest reached "
        f"ROC-AUC {s['ghidra_final_auc']} on a clean final test of Ghidra outputs. No single-clue baseline passed "
        f"{best_baseline:.2f}.",
        f"<b>Scores focus human effort.</b> The 70% of Ghidra outputs the model trusts most pass "
        f"{100*ghidra.pass_rate.min():.0f}–{100*ghidra.pass_rate.max():.0f}% of the time; the rest pass only "
        f"{100*rest.min():.0f}–{100*rest.max():.0f}%.",
        f"<b>Switching decompilers adds little.</b> RetDec rarely succeeds where Ghidra fails, so choosing per "
        f"function can add at most {100*router['oracle_gap']:.1f} points.",
    ]
    for point in points:
        y = scene.text(point, left, y, inner, 32, 40, color=WHITE, bullet=True)-16
    return y


def challenges(scene, x, top, w, h, s, signature_share):
    card(scene, x, top, w, h, stroke=TEAL, name="Key challenges")
    inner, left = w-2*PAD, x+PAD
    y = scene.text("Key challenges", left, top-PAD, inner, 40, 46, "Helvetica-Bold")-14
    review = s["review"]["reference_review"]["population"]
    excluded = review["reference_mismatch"]["attempts"]
    share = excluded/(excluded+review["eligible"]["attempts"])
    points = [
        f"<b>Originals that fail.</b> {100*share:.0f}% of original functions failed their own tests in our "
        "harness, so we set them aside.",
        f"<b>Interface, not logic.</b> {100*signature_share:.0f}% of RetDec's compile failures were mismatched "
        "function signatures.",
        f"<b>Scale.</b> {s['matrix']:,} jobs needed batched, memory-capped Ghidra runs.",
    ]
    for point in points:
        y = scene.text(point, left, y, inner, 27, 34, bullet=True)-12
    return y


def build(data, permutation):
    s, _, _, comparison, _, _, coverage, router = data
    scene = Scene()
    scene.rect(0, 0, W, H, fill=PAPER, name="Background")
    y = header(scene, s)-GAP
    full = W-2*EDGE

    row_a = 800
    explainer_w = 2420
    ends = {"explainer": explainer(scene, EDGE, y, explainer_w, row_a),
            "motivation": motivation(scene, EDGE+explainer_w+GAP, y, full-explainer_w-GAP, row_a)}
    floor = {"explainer": y-row_a+PAD, "motivation": y-row_a+PAD}
    y -= row_a+GAP

    row_b = 800
    widths = [1000, 1090, full-1000-1090-2*GAP]
    xs = [EDGE, EDGE+widths[0]+GAP, EDGE+widths[0]+widths[1]+2*GAP]
    ends["test bed"] = test_bed(scene, xs[0], y, widths[0], row_b, s)
    ends["prediction"] = prediction(scene, xs[1], y, widths[1], row_b, comparison, permutation)
    ends["triage"] = triage(scene, xs[2], y, widths[2], row_b, coverage, router)
    for key in ("test bed", "prediction", "triage"):
        floor[key] = y-row_b+PAD-10
    y -= row_b+GAP

    rejections = s["review"]["adapter_rejections"]
    dev = rejections[rejections.split.eq("test_real")]
    signature = dev[dev.adapter_reason.isin(["argument_count", "return_presence"]) & dev.tool.eq("retdec")]
    signature_share = len(signature)/s["retdec_compile"]
    row_c = y-170
    left_w = widths[0]+widths[1]+GAP
    ends["conclusions"] = closing(scene, EDGE, y, left_w, row_c, s, coverage, router, comparison, signature_share)
    ends["challenges"] = challenges(scene, xs[2], y, widths[2], row_c, s, signature_share)
    floor["conclusions"] = floor["challenges"] = y-row_c+PAD-20

    scene.rect(0, 0, W, 130, fill=INK)
    scene.text("[1] Liu and Wang, ISSTA 2020.   [2] Dramko et al., USENIX Security 2024.   [3] Armengol-Esté et "
               "al., ExeBench, MAPS 2022.   Ghidra 12.2  •  RetDec 5.0  •  scikit-learn  •  "
               "github.com/Lucktaken/decompiler", EDGE, 84, full, 24, 30, color=WHITE)
    overflow = {key: round(floor[key]-end) for key, end in ends.items() if end < floor[key]}
    if overflow:
        raise ValueError(f"poster panels overflow by (pt): {overflow}")
    return scene


def render(data, permutation, output, title, authors, pptx_output=None, notes=None):
    scene = build(data, permutation)
    draw_pdf(scene, output, title, authors)
    if pptx_output is not None:
        draw_pptx(scene, pptx_output, title, authors, notes)
