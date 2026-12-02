"""
render_pptx_v2.py -- Build the 32-slide PPTX from slides_content_v2.SLIDES.

- Embeds all high-DPI PNG diagrams and animated GIFs (PowerPoint natively plays
  animated GIFs in Slideshow mode!).
- Uses Microsoft YaHei explicitly for Latin + East-Asian runs so Chinese renders
  cleanly on Windows/Mac.
"""
from __future__ import annotations

import pathlib
import re
import sys

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu, Inches, Pt

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))

from slides_content_v2 import SLIDES  # noqa: E402

INK = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x47, 0x55, 0x69)
MUTED = RGBColor(0x64, 0x74, 0x8B)
ACCENT = RGBColor(0xDC, 0x26, 0x26)
BLUE = RGBColor(0x25, 0x63, 0xEB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xF8, 0xFA, 0xFC)
RULE = RGBColor(0xE2, 0xE8, 0xF0)

SANS = "Microsoft YaHei"
MONO = "Consolas"

W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.62)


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
    parts = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            inner = part[2:-2]
            # Handle optional `code` nested inside **bold** cleanly without literal backticks
            subparts = re.split(r"(`.+?`)", inner)
            for sp in subparts:
                if not sp:
                    continue
                run = paragraph.add_run()
                if sp.startswith("`") and sp.endswith("`"):
                    run.text = sp[1:-1]
                    _set_font(run, size - 0.5, bold=True, color=ACCENT if color is INK else color, mono=True)
                else:
                    run.text = sp
                    _set_font(run, size, bold=True, color=ACCENT if color is INK else color)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run()
            run.text = part[1:-1]
            _set_font(run, size - 0.5, bold=False, color=SLATE, mono=True)
        else:
            run = paragraph.add_run()
            run.text = part
            _set_font(run, size, bold=base_bold, color=color)


def _bullet_para(tf, text, size, color=INK, first=False, space=10, bullet="▪"):
    lines = text.split("\n")
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    marL = int(Inches(0.28))
    pPr = parse_xml(
        f'<a:pPr {nsdecls("a")} marL="{marL}" indent="{-marL}">'
        f'<a:lnSpc><a:spcPct val="118000"/></a:lnSpc>'
        f'<a:spcAft><a:spcPts val="{int(space * 100)}"/></a:spcAft>'
        f'<a:buClr><a:srgbClr val="DC2626"/></a:buClr>'
        f'<a:buSzPct val="82000"/>'
        f'<a:buFont typeface="Arial"/>'
        f'<a:buChar char="{bullet}"/>'
        f'</a:pPr>'
    )
    old = p._p.find(qn("a:pPr"))
    if old is not None:
        p._p.remove(old)
    p._p.insert(0, pPr)
    _rich(p, lines[0], size, color)
    for extra in lines[1:]:
        p2 = tf.add_paragraph()
        pPr2 = parse_xml(
            f'<a:pPr {nsdecls("a")} marL="{marL}" indent="0">'
            f'<a:lnSpc><a:spcPct val="112000"/></a:lnSpc>'
            f'<a:spcAft><a:spcPts val="300"/></a:spcAft>'
            f'<a:buNone/>'
            f'</a:pPr>'
        )
        old2 = p2._p.find(qn("a:pPr"))
        if old2 is not None:
            p2._p.remove(old2)
        p2._p.insert(0, pPr2)
        _rich(p2, extra, size - 1.5, color=SLATE)
    return p


def add_textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def add_rect(slide, x, y, w, h, color):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def image_fit(slide, path, box_x, box_y, box_w, box_h):
    iw, ih = Image.open(path).size
    ar = iw / ih
    bw, bh = box_w / 914400, box_h / 914400
    if bw / bh > ar:
        h_in = bh
        w_in = bh * ar
    else:
        w_in = bw
        h_in = bw / ar
    x = box_x + Emu(int((bw - w_in) / 2 * 914400))
    y = box_y + Emu(int((bh - h_in) / 2 * 914400))
    return slide.shapes.add_picture(str(path), x, y, Inches(w_in), Inches(h_in))


def add_chrome(slide, kicker, page, total):
    if kicker:
        tf = add_textbox(slide, MARGIN, Inches(0.30), Inches(9.5), Inches(0.28))
        run = tf.paragraphs[0].add_run()
        run.text = kicker.upper()
        _set_font(run, 10, bold=True, color=MUTED)
    add_rect(slide, MARGIN, Inches(7.05), Inches(13.333) - 2 * MARGIN, Pt(0.75), RULE)
    tf = add_textbox(slide, MARGIN, Inches(7.13), Inches(9.0), Inches(0.28))
    run = tf.paragraphs[0].add_run()
    run.text = "从 LTI 系统到等效电路 ｜ Vector Fitting × 导纳电路综合 × 算例与 IdEM 调研"
    _set_font(run, 9, color=MUTED)
    tf2 = add_textbox(slide, Inches(11.3), Inches(7.13), Inches(1.4), Inches(0.28))
    p = tf2.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    run = p.add_run()
    run.text = f"{page:02d} / {total}"
    _set_font(run, 9.5, bold=True, color=MUTED)


def add_title(slide, title, size=24):
    tf = add_textbox(slide, MARGIN, Inches(0.58), Inches(12.1), Inches(0.72))
    p = tf.paragraphs[0]
    p.line_spacing = 1.08
    run = p.add_run()
    run.text = title
    _set_font(run, size, bold=True, color=INK)


def add_callout(slide, text_tuple, x, y, w=Inches(3.4)):
    label, body = text_tuple
    lines = body.split("\n")
    h = Inches(0.55 + 0.28 * len(lines))
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    bg.fill.solid()
    bg.fill.fore_color.rgb = PAPER
    bg.line.fill.background()
    bg.shadow.inherit = False
    slide.shapes._spTree.remove(bg._element)
    slide.shapes._spTree.insert(2, bg._element)
    add_rect(slide, x, y, Pt(3.5), h, ACCENT)

    tf = add_textbox(slide, x + Inches(0.20), y + Inches(0.14), w - Inches(0.32), h - Inches(0.20))
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = label
    _set_font(run, 11, bold=True, color=ACCENT)
    p.space_after = Pt(6)
    for line in lines:
        pp = tf.add_paragraph()
        pp.space_after = Pt(2)
        pp.line_spacing = 1.25
        run = pp.add_run()
        run.text = line
        _set_font(run, 12, color=INK)


def slide_title(prs, s):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(slide, 0, 0, W, H, INK)
    add_rect(slide, MARGIN, Inches(1.65), Inches(1.1), Pt(4.5), ACCENT)

    tf = add_textbox(slide, MARGIN, Inches(2.0), Inches(11.5), Inches(0.38))
    run = tf.paragraphs[0].add_run()
    run.text = s.get("kicker", "")
    _set_font(run, 11, bold=True, color=RGBColor(0x94, 0xA3, 0xB8))

    tf = add_textbox(slide, MARGIN, Inches(2.50), Inches(11.8), Inches(1.3))
    run = tf.paragraphs[0].add_run()
    run.text = s["title"]
    _set_font(run, 52, bold=True, color=WHITE)

    tf = add_textbox(slide, MARGIN, Inches(3.85), Inches(11.4), Inches(1.1))
    p = tf.paragraphs[0]
    p.line_spacing = 1.35
    run = p.add_run()
    run.text = s["sub"]
    _set_font(run, 19, color=RGBColor(0xCB, 0xD5, 0xE1))

    tf = add_textbox(slide, MARGIN, Inches(6.40), Inches(12.0), Inches(0.5))
    run = tf.paragraphs[0].add_run()
    run.text = s.get("foot", "")
    _set_font(run, 10.5, color=RGBColor(0x94, 0xA3, 0xB8))
    return slide


def slide_section(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(slide, 0, 0, W, H, INK)
    add_rect(slide, MARGIN, Inches(2.35), Inches(0.95), Pt(4.5), ACCENT)

    tf = add_textbox(slide, MARGIN, Inches(1.80), Inches(10), Inches(0.38))
    run = tf.paragraphs[0].add_run()
    run.text = s.get("kicker", "")
    _set_font(run, 11.5, bold=True, color=RGBColor(0x94, 0xA3, 0xB8))

    tf = add_textbox(slide, MARGIN, Inches(2.75), Inches(11.8), Inches(1.2))
    run = tf.paragraphs[0].add_run()
    run.text = s["title"]
    _set_font(run, 38, bold=True, color=WHITE)

    tf = add_textbox(slide, MARGIN, Inches(4.05), Inches(11.2), Inches(1.1))
    p = tf.paragraphs[0]
    p.line_spacing = 1.35
    run = p.add_run()
    run.text = s.get("sub", "")
    _set_font(run, 16, color=RGBColor(0xCB, 0xD5, 0xE1))

    tf2 = add_textbox(slide, Inches(11.3), Inches(7.13), Inches(1.4), Inches(0.28))
    p2 = tf2.paragraphs[0]
    p2.alignment = PP_ALIGN.RIGHT
    run = p2.add_run()
    run.text = f"{page:02d} / {total}"
    _set_font(run, 9.5, bold=True, color=MUTED)
    return slide


def slide_bullets(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"], size=24)
    callout = s.get("callout")
    text_w = Inches(8.35) if callout else Inches(12.0)
    n_b = len(s["bullets"])
    fs = 15.5 if n_b >= 5 else 17
    sp = 13 if n_b >= 5 else 18
    tf = add_textbox(slide, MARGIN, Inches(1.50), text_w, Inches(5.3))
    for i, b in enumerate(s["bullets"]):
        _bullet_para(tf, b, fs, first=(i == 0), space=sp)
    if callout:
        add_callout(slide, callout, Inches(9.28), Inches(1.55), w=Inches(3.45))
    return slide


def slide_image(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"], size=23)
    has_b = bool(s.get("bullets"))
    img_h = Inches(4.25) if has_b else Inches(5.2)
    image_fit(slide, PROJ / s["image"], MARGIN, Inches(1.28), Inches(12.1), img_h)
    if has_b:
        tf = add_textbox(slide, MARGIN, Inches(5.65), Inches(12.1), Inches(1.3))
        for i, b in enumerate(s["bullets"]):
            _bullet_para(tf, b, 12.5, first=(i == 0), space=5)
    return slide


def slide_anim(prs, s, page, total):
    """Embed the animated GIF cleanly (plays automatically in PowerPoint Slideshow!)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"], size=23)
    # Subtle animated badge on top-right
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.55), Inches(0.26), Inches(2.15), Inches(0.30))
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(0xFE, 0xF2, 0xF2)
    badge.line.color.rgb = ACCENT
    badge.line.width = Pt(1.0)
    tfb = badge.text_frame
    tfb.vertical_anchor = MSO_ANCHOR.MIDDLE
    pb = tfb.paragraphs[0]
    pb.alignment = PP_ALIGN.CENTER
    rb = pb.add_run()
    rb.text = "▶ 放映模式自动播放动画"
    _set_font(rb, 9.5, bold=True, color=ACCENT)

    image_fit(slide, PROJ / s["image"], MARGIN, Inches(1.26), Inches(12.1), Inches(4.15))
    if s.get("bullets"):
        tf = add_textbox(slide, MARGIN, Inches(5.52), Inches(12.1), Inches(1.45))
        for i, b in enumerate(s["bullets"]):
            _bullet_para(tf, b, 12.0, first=(i == 0), space=4)
    return slide


def slide_image_text(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"], size=23)
    image_fit(slide, PROJ / s["image"], MARGIN, Inches(1.38), Inches(6.95), Inches(5.2))
    tf = add_textbox(slide, Inches(7.75), Inches(1.42), Inches(4.95), Inches(5.4))
    for i, b in enumerate(s["bullets"]):
        _bullet_para(tf, b, 13.5, first=(i == 0), space=11)
    return slide


def slide_table(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"], size=23)
    t = s["table"]
    rows, cols = len(t["rows"]) + 1, len(t["headers"])
    top = Inches(1.38)
    has_b = bool(s.get("bullets"))
    height = Inches(4.15 if has_b else 5.25)
    shape = slide.shapes.add_table(rows, cols, MARGIN, top, Inches(12.1), height)
    table = shape.table

    total_w = 12.1
    if cols == 7:
        widths = [1.85, 1.35, 1.55, 1.75, 1.85, 1.75, 2.00]
    elif cols == 5:
        widths = [2.05, 2.15, 3.05, 3.65, 1.20]
    elif cols == 4:
        widths = [2.2, 2.8, 4.1, 3.0]
    elif cols == 3:
        widths = [2.2, 4.95, 4.95]
    else:
        widths = [total_w / cols] * cols
    for j, cw in enumerate(widths):
        table.columns[j].width = Inches(cw)

    def fill_cell(cell, text, size, bold=False, color=INK, bg=None):
        cell.margin_left = Inches(0.09)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        _rich(p, text, size, color=color, base_bold=bold)
        if bg is not None:
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg

    for j, h in enumerate(t["headers"]):
        fill_cell(table.cell(0, j), h, 11.5, bold=True, color=WHITE, bg=INK)
    for i, row in enumerate(t["rows"], start=1):
        for j, cellv in enumerate(row):
            bg = PAPER if i % 2 == 0 else WHITE
            fill_cell(table.cell(i, j), cellv, 11.0, bg=bg)

    if has_b:
        tf = add_textbox(slide, MARGIN, Inches(5.72), Inches(12.1), Inches(1.25))
        for i, b in enumerate(s["bullets"]):
            _bullet_para(tf, b, 12.0, first=(i == 0), space=5)
    return slide


def slide_quote(prs, s, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s.get("kicker"), page, total)
    add_title(slide, s["title"], size=24)
    tf = add_textbox(slide, MARGIN, Inches(2.45), Inches(12.1), Inches(1.2))
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = s["big"]
    _set_font(run, 28, bold=True, color=ACCENT, mono=True)

    tf = add_textbox(slide, MARGIN, Inches(3.95), Inches(12.1), Inches(1.8))
    for i, line in enumerate(s.get("sub", "").split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.line_spacing = 1.4
        run = p.add_run()
        run.text = line
        _set_font(run, 15, color=SLATE)
    return slide


BUILDERS = {
    "title": slide_title,
    "section": slide_section,
    "bullets": slide_bullets,
    "image": slide_image,
    "image_text": slide_image_text,
    "table": slide_table,
    "quote": slide_quote,
    "anim": slide_anim,
}


def main():
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    total = len(SLIDES)
    for i, s in enumerate(SLIDES, start=1):
        fn = BUILDERS[s["layout"]]
        if s["layout"] == "title":
            fn(prs, s)
        else:
            fn(prs, s, i, total)
    out = PROJ / "slides" / "s2p-vector-fitting.pptx"
    out.parent.mkdir(exist_ok=True)
    prs.save(out)
    print(f"Wrote {out} ({out.stat().st_size / 1e6:.2f} MB, {total} slides)")


if __name__ == "__main__":
    main()
