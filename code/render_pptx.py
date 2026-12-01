"""
render_pptx.py -- build the .pptx from slides_content.SLIDES.

Design rules: 16:9, one idea per slide, left-aligned, generous whitespace,
red/navy palette that matches the figures, Chinese text in Microsoft YaHei with
the Latin and East-Asian typefaces set separately (python-pptx only sets Latin
by default, which makes CJK fall back to a serif on some machines).
"""
from __future__ import annotations

import pathlib
import sys

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))

from slides_content import SLIDES  # noqa: E402

INK = RGBColor(0x1F, 0x29, 0x37)
SLATE = RGBColor(0x47, 0x55, 0x69)
MUTED = RGBColor(0x6B, 0x72, 0x80)
ACCENT = RGBColor(0xB9, 0x1C, 0x1C)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xF9, 0xFA, 0xFB)
RULE = RGBColor(0xE5, 0xE7, 0xEB)

SANS = "Microsoft YaHei"
MONO = "Consolas"

W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.8)


# ---------------------------------------------------------------------------
# text helpers
# ---------------------------------------------------------------------------
def _set_font(run, size, bold=False, color=INK, mono=False, italic=False):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    name = MONO if mono else SANS
    f.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", name)


def _rich(paragraph, text, size, color=INK, base_bold=False):
    """Render **bold** and `code` inside one paragraph."""
    import re
    parts = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    for part in parts:
        if not part:
            continue
        run = paragraph.add_run()
        if part.startswith("**") and part.endswith("**"):
            run.text = part[2:-2]
            _set_font(run, size, bold=True, color=ACCENT if color is INK else color)
        elif part.startswith("`") and part.endswith("`"):
            run.text = part[1:-1]
            _set_font(run, size - 0.5, bold=False, color=SLATE, mono=True)
        else:
            run.text = part
            _set_font(run, size, bold=base_bold, color=color)


def _bullet_para(tf, text, size, color=INK, first=False, space=10, bullet="▪"):
    """Add one bullet paragraph with a real hanging indent.

    The indent has to be written as a complete <a:pPr> in schema order
    (lnSpc, spcAft, buClr, buSzPct, buFont, buChar) -- building the bullet
    children one at a time with etree.SubElement silently produces an invalid
    order and PowerPoint then drops marL/indent, which is why the text used to
    wrap back to the left margin.
    """
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import nsdecls

    p = tf.paragraphs[0] if first else tf.add_paragraph()
    marL = int(Inches(0.34))
    pPr = parse_xml(
        f'<a:pPr {nsdecls("a")} marL="{marL}" indent="{-marL}">'
        f'<a:lnSpc><a:spcPct val="120000"/></a:lnSpc>'
        f'<a:spcAft><a:spcPts val="{int(space * 100)}"/></a:spcAft>'
        f'<a:buClr><a:srgbClr val="B91C1C"/></a:buClr>'
        f'<a:buSzPct val="85000"/>'
        f'<a:buFont typeface="Arial"/>'
        f'<a:buChar char="{bullet}"/>'
        f'</a:pPr>')
    old = p._p.find(qn("a:pPr"))
    if old is not None:
        p._p.remove(old)
    p._p.insert(0, pPr)
    _rich(p, text, size, color)
    return p


def add_textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    return tf


def add_rect(slide, x, y, w, h, color):
    from pptx.enum.shapes import MSO_SHAPE
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def image_fit(slide, path, box_x, box_y, box_w, box_h):
    """Place an image inside a box, preserving aspect ratio, centred."""
    iw, ih = Image.open(path).size
    ar = iw / ih
    bw, bh = box_w / 914400, box_h / 914400          # inches
    if bw / bh > ar:
        h_in = bh
        w_in = bh * ar
    else:
        w_in = bw
        h_in = bw / ar
    x = box_x + Emu(int((bw - w_in) / 2 * 914400))
    y = box_y + Emu(int((bh - h_in) / 2 * 914400))
    return slide.shapes.add_picture(str(path), x, y, Inches(w_in), Inches(h_in))


# ---------------------------------------------------------------------------
# chrome
# ---------------------------------------------------------------------------
def add_chrome(slide, kicker, page, total):
    if kicker:
        tf = add_textbox(slide, MARGIN, Inches(0.42), Inches(9), Inches(0.3))
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = kicker.upper()
        _set_font(run, 10.5, bold=True, color=MUTED)
    # thin rule
    add_rect(slide, MARGIN, Inches(7.02), Inches(13.333) - 2 * MARGIN, Pt(0.75), RULE)
    tf = add_textbox(slide, MARGIN, Inches(7.12), Inches(8), Inches(0.3))
    run = tf.paragraphs[0].add_run()
    run.text = "s2p → 等效电路 ｜ Vector Fitting 与 IdEM"
    _set_font(run, 9, color=MUTED)
    tf2 = add_textbox(slide, Inches(11.2), Inches(7.12), Inches(1.33), Inches(0.3))
    p = tf2.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    run = p.add_run()
    run.text = f"{page:02d} / {total}"
    _set_font(run, 9, color=MUTED)


def add_title(slide, title, sub=None, width=Inches(11.6), y=Inches(0.78), size=27):
    tf = add_textbox(slide, MARGIN, y, width, Inches(1.0))
    p = tf.paragraphs[0]
    p.line_spacing = 1.05
    run = p.add_run()
    run.text = title
    _set_font(run, size, bold=True, color=INK)
    if sub:
        tf2 = add_textbox(slide, MARGIN, y + Inches(0.72), width, Inches(0.6))
        p2 = tf2.paragraphs[0]
        run2 = p2.add_run()
        run2.text = sub
        _set_font(run2, 13, color=MUTED)


def add_callout(slide, text_tuple, x, y, w=Inches(3.5)):
    label, body = text_tuple
    lines = body.split("\n")
    h = Inches(0.52 + 0.30 * len(lines))
    from pptx.enum.shapes import MSO_SHAPE
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    bg.fill.solid()
    bg.fill.fore_color.rgb = PAPER
    bg.line.fill.background()
    bg.shadow.inherit = False
    slide.shapes._spTree.remove(bg._element)
    slide.shapes._spTree.insert(2, bg._element)
    add_rect(slide, x, y, Pt(3), h, ACCENT)

    tb = slide.shapes.add_textbox(x + Inches(0.22), y + Inches(0.14),
                                  w - Inches(0.34), h - Inches(0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = label
    _set_font(run, 10.5, bold=True, color=ACCENT)
    p.space_after = Pt(7)
    for line in lines:
        pp = tf.add_paragraph()
        pp.space_after = Pt(2)
        pp.line_spacing = 1.25
        run = pp.add_run()
        run.text = line
        _set_font(run, 12.5, color=INK)


# ---------------------------------------------------------------------------
# layouts
# ---------------------------------------------------------------------------
def slide_title(prs, s):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(slide, 0, 0, W, H, INK)
    add_rect(slide, MARGIN, Inches(1.55), Inches(1.1), Pt(4), ACCENT)

    tf = add_textbox(slide, MARGIN, Inches(1.9), Inches(10.5), Inches(0.4))
    run = tf.paragraphs[0].add_run()
    run.text = s.get("kicker", "")
    _set_font(run, 11, bold=True, color=RGBColor(0x9C, 0xA3, 0xAF))

    tf = add_textbox(slide, MARGIN, Inches(2.45), Inches(11.5), Inches(1.6))
    p = tf.paragraphs[0]
    p.line_spacing = 1.02
    run = p.add_run()
    run.text = s["title"]
    _set_font(run, 54, bold=True, color=WHITE)

    tf = add_textbox(slide, MARGIN, Inches(3.95), Inches(10.5), Inches(0.9))
    for i, line in enumerate(s["sub"].split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.2
        run = p.add_run()
        run.text = line
        _set_font(run, 19, color=RGBColor(0xD1, 0xD5, 0xDB))

    tf = add_textbox(slide, MARGIN, Inches(6.35), Inches(11.5), Inches(0.6))
    run = tf.paragraphs[0].add_run()
    run.text = s.get("foot", "")
    _set_font(run, 10.5, color=RGBColor(0x9C, 0xA3, 0xAF))
    return slide


def slide_section(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(slide, 0, 0, W, H, INK)
    add_rect(slide, MARGIN, Inches(2.55), Inches(0.9), Pt(4), ACCENT)

    tf = add_textbox(slide, MARGIN, Inches(1.95), Inches(9), Inches(0.4))
    run = tf.paragraphs[0].add_run()
    run.text = s.get("kicker", "")
    _set_font(run, 11, bold=True, color=RGBColor(0x9C, 0xA3, 0xAF))

    tf = add_textbox(slide, MARGIN, Inches(2.95), Inches(11), Inches(1.2))
    run = tf.paragraphs[0].add_run()
    run.text = s["title"]
    _set_font(run, 40, bold=True, color=WHITE)

    tf = add_textbox(slide, MARGIN, Inches(4.25), Inches(10), Inches(0.8))
    run = tf.paragraphs[0].add_run()
    run.text = s.get("sub", "")
    _set_font(run, 15, color=RGBColor(0xD1, 0xD5, 0xDB))

    tf = add_textbox(slide, Inches(11.4), Inches(7.12), Inches(1.13), Inches(0.3))
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    run = p.add_run()
    run.text = f"{page:02d} / {total}"
    _set_font(run, 9, color=RGBColor(0x6B, 0x72, 0x80))
    return slide


def slide_bullets(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"])
    callout = s.get("callout")
    text_w = Inches(8.25) if callout else Inches(11.9)
    tf = add_textbox(slide, MARGIN, Inches(2.02), text_w, Inches(4.6))
    for i, b in enumerate(s["bullets"]):
        _bullet_para(tf, b, 18, first=(i == 0), space=21)
    if callout:
        add_callout(slide, callout, Inches(9.3), Inches(2.10), w=Inches(3.25))
    return slide


def slide_image(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"])
    has_bullets = bool(s.get("bullets"))
    img_h = Inches(3.85) if has_bullets else Inches(4.15)
    image_fit(slide, PROJ / s["image"], MARGIN, Inches(1.88), Inches(11.7), img_h)
    y = Inches(1.88) + img_h + Inches(0.12)
    if s.get("caption"):
        tf = add_textbox(slide, MARGIN, y, Inches(11.7), Inches(0.62))
        p = tf.paragraphs[0]
        p.line_spacing = 1.2
        run = p.add_run()
        run.text = s["caption"]
        _set_font(run, 10.5, color=MUTED)
        y = y + Inches(0.55)
    if has_bullets:
        tf = add_textbox(slide, MARGIN, y, Inches(11.7), Inches(0.7))
        for i, b in enumerate(s["bullets"]):
            _bullet_para(tf, b, 12, first=(i == 0), space=3)
    return slide


def slide_image_text(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"])
    image_fit(slide, PROJ / s["image"], MARGIN, Inches(2.02), Inches(6.85), Inches(3.45))
    tf = add_textbox(slide, Inches(7.80), Inches(2.02), Inches(4.75), Inches(4.3))
    for i, b in enumerate(s["bullets"]):
        _bullet_para(tf, b, 15, first=(i == 0), space=15)
    if s.get("caption"):
        tf = add_textbox(slide, MARGIN, Inches(5.62), Inches(6.85), Inches(0.55))
        for i, line in enumerate(s["caption"].split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.line_spacing = 1.2
            run = p.add_run()
            run.text = line
            _set_font(run, 9.5, color=MUTED)
    return slide


def slide_table(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"])
    t = s["table"]
    rows, cols = len(t["rows"]) + 1, len(t["headers"])
    top = Inches(1.95)
    height = Inches(4.35)
    shape = slide.shapes.add_table(rows, cols, MARGIN, top, Inches(11.7), height)
    table = shape.table
    # column widths: first column narrower
    total_w = 11.7
    first = 2.6 if cols > 2 else 3.2
    rest = (total_w - first) / (cols - 1)
    table.columns[0].width = Inches(first)
    for i in range(1, cols):
        table.columns[i].width = Inches(rest)

    def fill_cell(cell, text, size, bold=False, color=INK, bg=None):
        cell.margin_left = Inches(0.10)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.045)
        cell.margin_bottom = Inches(0.045)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        _rich(p, text, size, color=color, base_bold=bold)
        if bg is not None:
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg

    for j, h in enumerate(t["headers"]):
        fill_cell(table.cell(0, j), h, 12.5, bold=True, color=WHITE, bg=INK)
    for i, row in enumerate(t["rows"], start=1):
        for j, cellv in enumerate(row):
            bg = PAPER if i % 2 == 0 else WHITE
            fill_cell(table.cell(i, j), cellv, 11.5, bg=bg)
    if s.get("bullets"):
        tf = add_textbox(slide, MARGIN, Inches(6.45), Inches(11.7), Inches(0.5))
        for i, b in enumerate(s["bullets"]):
            _bullet_para(tf, b, 10.5, first=(i == 0), space=2)
    return slide


def slide_quote(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"], size=25)
    tf = add_textbox(slide, MARGIN, Inches(2.35), Inches(11.7), Inches(1.3))
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = s["big"]
    _set_font(run, 27, bold=True, color=ACCENT, mono="s(" in s["big"])
    tf = add_textbox(slide, MARGIN, Inches(3.85), Inches(11.7), Inches(1.6))
    lines = s.get("sub", "").split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.line_spacing = 1.3
        run = p.add_run()
        run.text = line
        _set_font(run, 14, color=MUTED)
    return slide


# ---------------------------------------------------------------------------
BUILDERS = {
    "title": slide_title,
    "section": slide_section,
    "bullets": slide_bullets,
    "image": slide_image,
    "image_text": slide_image_text,
    "table": slide_table,
    "quote": slide_quote,
}


def main():
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    total = len(SLIDES)
    for i, s in enumerate(SLIDES, start=1):
        fn = BUILDERS[s["layout"]]
        if s["layout"] in ("title",):
            fn(prs, s)
        else:
            fn(prs, s, i, total)
    out = PROJ / "slides" / "s2p-vector-fitting.pptx"
    out.parent.mkdir(exist_ok=True)
    prs.save(out)
    print(f"wrote {out}  ({total} slides)")


if __name__ == "__main__":
    main()
