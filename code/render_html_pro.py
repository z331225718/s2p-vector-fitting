"""Generate the offline 39-page Swiss editorial engineering deck."""
from __future__ import annotations

import base64
import html
import json
import math
import pathlib
import re
import sys
from html.parser import HTMLParser

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))

import pro_figures as figures  # noqa: E402
from slides_content_v2 import SLIDES  # noqa: E402

OUT = PROJ / "slides" / "s2p-vector-fitting-pro.html"
TOTAL = len(SLIDES)
FORBIDDEN = ["零基础", "基础", "入门", "教学", "培训", "课程", "同学", "避坑", "杀手锏", "黑箱", "记牢", "实战", "大考", "884.pdf"]
REQUIRED_FIGURES = {2:"svg_roadmap",4:"svg_lti_flow",8:"svg_vf_flow",13:"svg_pi_network",15:"svg_rl_rlc",18:"svg_diff4port",19:"svg_z_t_network",20:"svg_z_series",27:"svg_cap_circuit_compare",30:"svg_series_circuit_compare",35:"svg_idem_pipeline",37:"svg_ecosystem",39:"svg_pdn_cosim",40:"svg_rfm_statespace"}
REAL_IMAGES = {23:"v2_07_cap_data_y.png",24:"v2_08_cap_vf_fit.png",28:"v2_10_cap_ac_cmp.png",29:"v2_11_cap_tran_cmp.png",31:"v2_14_series_pos_match.png",36:"v2_13_idem_passivity_order.png",41:"demo_xtalk_sweep.png"}


def load_results():
    def read(name):
        return json.loads((PROJ / "out" / name).read_text(encoding="utf-8"))
    cap, series, part2 = read("cap884_results.json"), read("cap_series_pos_results.json"), read("part2_results.json")
    assert len(SLIDES) == 42
    assert cap["n_points"] == 401 and cap["fit_order"] == 16
    assert cap["n_real_poles"] == 8 and cap["n_cplx_pairs"] == 4
    assert cap["n_branches"] == 12 and cap["n_elements"] == 32
    assert math.isclose(cap["y_rel_rms"], 3.866202698398185e-10, rel_tol=1e-12)
    assert math.isclose(cap["tran_max_diff_v"], 1.955e-6, rel_tol=1e-9)
    assert cap["is_passive"] is True and cap["min_re_yb_1hz_20ghz"] > 0
    assert series["n_elements"] == 31 and series["all_positive"] is True
    assert math.isclose(series["w_rel_rms"], 1.7607625784359958e-13, rel_tol=1e-12)
    assert math.isclose(series["R_ser_ohm"], 0.015848931926975895, rel_tol=1e-12)
    assert math.isclose(part2["data_sigma_max"], 1.0312930170547698, rel_tol=1e-12)
    assert math.isclose(part2["passivity"]["violation_before"], 0.2963836728804916, rel_tol=1e-12)
    assert part2["passivity"]["violation_after"] == 0
    assert math.isclose(part2["delay"]["tau_s"], 3.34e-9, rel_tol=1e-12)
    assert cap.get("toy_vf_trace")
    return cap, series, part2

RES, SERIES_RES, PART2_RES = load_results()


def md(text: object) -> str:
    """Render all source bold/code markers, including multiline code samples."""
    source = str(text)
    token = re.compile(r"\*\*(.+?)\*\*|`([^`]+)`", re.S)
    out, pos = [], 0
    for match in token.finditer(source):
        out.append(html.escape(source[pos:match.start()]).replace("\n", "<br>"))
        if match.group(1) is not None:
            out.append("<strong>" + md(match.group(1)) + "</strong>")
        else:
            out.append("<code>" + html.escape(match.group(2)).replace("\n", "<br>") + "</code>")
        pos = match.end()
    out.append(html.escape(source[pos:]).replace("\n", "<br>"))
    return "".join(out)


def esc(text):
    return html.escape(str(text), quote=True)


def bullets(items, class_name="bullet-list"):
    lis = []
    for item in items:
        cls = " class=\"code-bullet\"" if "\n" in item else ""
        lis.append(f"<li{cls}>{md(item)}</li>")
    return f'<ul class="{class_name}">' + "".join(lis) + "</ul>"


def callout(data, class_name="callout"):
    label, body = data
    return f'<aside class="{class_name}"><div class="callout-label">{md(label)}</div><div class="callout-body">{md(body)}</div></aside>'


def frac(num, den):
    return f'<span class="frac"><span class="num">{num}</span><span class="den">{den}</span></span>'


def summation():
    return '<span class="sum"><span class="sum-up">N</span><span class="sum-glyph">Σ</span><span class="sum-low">k=1</span></span>'


def pole_formula(symbol="H", order="dse"):
    terms = {"sum":summation()+frac("c<sub>k</sub>", "s − a<sub>k</sub>"), "d":"<span>d</span>", "se":"<span>s·e</span>"}
    sequence = ["sum", "d", "se"] if order == "dse" else ["sum", "se", "d"]
    body = "<span class=\"plus\">+</span>".join(terms[key] for key in sequence)
    return f'<span class="math-var">{symbol}(s)</span><span class="equals">=</span>{body}'


def blueprint(page):
    return f'''<svg class="blueprint" viewBox="0 0 1600 900" aria-hidden="true">
<defs><pattern id="bp-{page}" width="40" height="40" patternUnits="userSpaceOnUse">
<path d="M40 0H0V40" fill="none" stroke="#8CA3BC" stroke-opacity=".10" stroke-width="1"/>
<path d="M20 0V5M0 20H5" fill="none" stroke="#B7C7D9" stroke-opacity=".16" stroke-width="1"/>
</pattern></defs><rect width="1600" height="900" fill="url(#bp-{page})"/>
<g fill="none" stroke="#9AB0C7" stroke-opacity=".22" stroke-width="1">
<path d="M72 82H290M72 82V174M1310 818H1528M1528 726V818"/>
<path d="M1120 90h330m-330 8v-16m55 16V82m55 16V82m55 16V82m55 16V82m55 16V82m55 16V82"/>
<path d="M88 700h270m-270-8v16m45-16v16m45-16v16m45-16v16m45-16v16m45-16v16"/>
</g></svg>'''


def footer(page, dark=False):
    cls = "slide-footer dark-footer" if dark else "slide-footer"
    return f'<footer class="{cls}"><span class="footer-rule"></span><span>从 LTI 系统到等效电路 · VECTOR FITTING / EQUIVALENT CIRCUIT</span><span class="folio">{page:02d}<i>/</i>{TOTAL}</span></footer>'


def header(slide):
    return f'<header class="slide-header"><div class="kicker">{md(slide.get("kicker", ""))}</div><h1>{md(slide["title"])}</h1></header>'


NETLIST_BUTTONS = {"admittance":("导纳综合网表","cap_vf884.sp"),"series":("全正串联网表","cap_vf_series_pos.sp"),"official":("官方模型网表","GRM155R71C104KA88.mod")}


def drawer_buttons(keys):
    if not keys: return ""
    parts = ['<div class="drawer-actions" data-no-nav>']
    for key in keys:
        label, _ = NETLIST_BUTTONS[key]
        parts.append(f'<button type="button" class="text-button" data-netlist="{key}" onclick="event.stopPropagation()">{esc(label)} ↗</button>')
    return "".join(parts) + "</div>"


def section_wrap(page, slide, body, classes="", actions=""):
    return f'<section id="slide-{page}" class="slide {classes}" data-slide="{page-1}" data-page="{page}" aria-label="{esc(slide["title"])}" aria-hidden="true">{header(slide)}<main class="slide-body">{body}</main>{actions}{footer(page)}</section>'


def image_uri(filename):
    return "data:image/png;base64," + base64.b64encode((PROJ/"figs_v2"/filename).read_bytes()).decode("ascii")


def svg_for(page):
    name = REQUIRED_FIGURES[page]
    value = getattr(figures, name)()
    if not isinstance(value, str) or "<svg" not in value: raise TypeError(f"{name}() must return inline SVG")
    return value


def metrics(items):
    cells = "".join(f'<div class="metric"><span>{esc(label)}</span><strong>{md(value)}</strong></div>' for label,value in items)
    return '<div class="metric-strip">' + cells + "</div>"


def table_html(data, class_name=""):
    head = "".join(f"<th>{md(cell)}</th>" for cell in data["headers"])
    rows = "".join("<tr>"+"".join(f"<td>{md(cell)}</td>" for cell in row)+"</tr>" for row in data["rows"])
    return f'<div class="table-wrap {class_name}"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def cover(page, slide):
    return f'<section id="slide-{page}" class="slide cover dark" data-slide="0" data-page="1" aria-hidden="true">{blueprint(page)}<div class="cover-top"><span>{md(slide["kicker"])}</span><span>SI / PI · ENGINEERING NOTES</span></div><div class="cover-index">01—{TOTAL:02d}</div><h1>{md(slide["title"])}</h1><div class="cover-rule"></div><p class="cover-sub">{md(slide["sub"])}</p><div class="cover-equation" aria-hidden="true">S <i>→</i> Y / Z <i>→</i> {{ a<sub>k</sub>, c<sub>k</sub> }} <i>→</i> RLC</div><div class="cover-foot">{md(slide.get("foot", ""))}</div>{footer(page,True)}</section>'


def chapter(page, slide):
    number = {3:"01",12:"02",22:"03",33:"04"}[page]
    return f'<section id="slide-{page}" class="slide chapter dark" data-slide="{page-1}" data-page="{page}" aria-hidden="true">{blueprint(page)}<div class="chapter-kicker">{md(slide["kicker"])}</div><div class="chapter-number">{number}</div><div class="chapter-cross">+</div><h1>{md(slide["title"])}</h1><p>{md(slide.get("sub", ""))}</p><div class="chapter-meta">ENGINEERING NOTES <span>·</span> {page:02d} / {TOTAL}</div>{footer(page,True)}</section>'


def widget_html(kind):
    stop = 'onclick="event.stopPropagation()"'
    if kind == "splane":
        return f'''<div class="lab-controls" data-no-nav>
<button type="button" class="ctl play" id="sp-play" {stop}>▶ 自动循环</button><button type="button" class="ctl active" data-sp="0" {stop}>负实极点</button><button type="button" class="ctl" data-sp="1" {stop}>轻阻尼共轭对</button><button type="button" class="ctl" data-sp="2" {stop}>重阻尼共轭对</button><button type="button" class="ctl" data-sp="3" {stop}>右半平面</button><span class="lab-badge" id="sp-badge">拖动左图极点，观察响应</span><output class="lab-readout" id="sp-readout">α / β</output></div><div class="canvas-frame" data-no-nav><canvas id="sp-canvas" width="1400" height="380"></canvas></div>'''
    if kind == "vf_iter":
        return f'''<div class="lab-controls" data-no-nav><button type="button" class="ctl icon" id="vf-prev" {stop}>←</button><button type="button" class="ctl play" id="vf-play" {stop}>▶ 播放迭代</button><button type="button" class="ctl icon" id="vf-next" {stop}>→</button><button type="button" class="ctl active" data-vf="0" {stop}>Iter 0</button><button type="button" class="ctl" data-vf="1" {stop}>Iter 1</button><button type="button" class="ctl" data-vf="2" {stop}>Iter 2</button><button type="button" class="ctl" data-vf="3" {stop}>Iter 3</button><span class="lab-badge" id="vf-badge">相对 RMS：96.4%</span><span class="lab-progress" id="vf-progress">0 / 3</span><span class="lab-note">真实迭代端点 · 平滑过渡</span></div><div class="canvas-frame" data-no-nav><canvas id="vf-canvas" width="1400" height="380"></canvas></div>'''
    if kind == "assembly_884":
        return f'''<div class="lab-controls assembly-controls" data-no-nav><button type="button" class="ctl icon" id="asm-prev" {stop}>←</button><button type="button" class="ctl play" id="asm-play" {stop}>▶ 自动拼装</button><button type="button" class="ctl icon" id="asm-next" {stop}>→</button><button type="button" class="ctl active" data-asm="0" {stop}>0 起点</button><button type="button" class="ctl" data-asm="1" {stop}>1 R₀</button><button type="button" class="ctl" data-asm="2" {stop}>2 C₀</button><button type="button" class="ctl" data-asm="3" {stop}>3 RL</button><button type="button" class="ctl" data-asm="4" {stop}>4 RLC</button><button type="button" class="ctl" data-asm="5" {stop}>5 完整并联</button><span class="lab-badge" id="asm-badge">逐条接入对应支路</span></div><div class="assembly-formula"><span class="asm-static">Y(s) =</span><span class="asm-term on" id="asm-t1">d</span><span class="asm-term" id="asm-t2">+ s·e</span><span class="asm-term" id="asm-t3">+ Σ cₘ/(s−aₘ)</span><span class="asm-term" id="asm-t4">+ Σ [c₁/(s−a₁) + c₂/(s−a₂)]</span></div><div class="canvas-frame" data-no-nav><canvas id="asm-canvas" width="1400" height="380"></canvas></div>'''
    raise ValueError(kind)

def build_slide(page, slide):
    if page == 27:
        slide = dict(slide)
        slide["bullets"] = [x.replace("等效电路拓扑并不唯一，但外端口特性等价", "等效电路拓扑并不唯一，外端口特性在测试频段与给定误差内近似一致") for x in slide.get("bullets", [])]
    if page == 30:
        slide = dict(slide)
        slide["title"] = slide["title"].replace("Z_B(s)", "Zₛₑᵣ(s)")
        slide["bullets"] = [x.replace("Z_B(s) = 1/Y_B(s)", "Zₛₑᵣ(s) = 1/Y_B(s)").replace("|Z_B|", "|Zₛₑᵣ|") for x in slide.get("bullets", [])]
    layout, notes = slide["layout"], slide.get("bullets", [])
    if layout == "title": return cover(page, slide)
    if layout == "section": return chapter(page, slide)

    if page == 2:
        body = f'<div class="hero-svg roadmap">{svg_for(page)}</div><div class="two-col-notes">{bullets(notes)}</div>'
        return section_wrap(page,slide,body,"roadmap-slide")

    if page == 4:
        body = f'<div class="hero-svg lti-hero">{svg_for(page)}</div><div class="two-col-notes">{bullets(notes)}</div>'
        return section_wrap(page,slide,body,"lti-slide lti-full")

    if page == 5:
        formula = f'<div class="formula-hero"><div class="formula-eyebrow">POLE–RESIDUE EXPANSION · 式 (7)</div><div class="formula-large">{pole_formula("H","dse")}</div></div>'
        selected = [notes[0]] + notes[2:]
        body = formula + '<div class="formula-lower">' + bullets(selected,"bullet-list compact-notes") + callout(slide["callout"],"callout formula-callout") + "</div>"
        return section_wrap(page,slide,body,"formula-slide")

    if layout == "anim":
        body = widget_html(slide["interactive"]) + bullets(notes,"bullet-list lab-bullets")
        return section_wrap(page,slide,body,"lab-slide")

    if page == 7:
        equation = '<div class="target-equation">' + summation() + frac("c<sub>k</sub>","s<sub>i</sub> − a<sub>k</sub>") + '<span> + d + s<sub>i</sub>e </span><b>≈</b><span> H(s<sub>i</sub>)</span></div>'
        body = equation + '<div class="difficulty-grid">' + bullets(notes,"bullet-list numbered-notes") + callout(slide["callout"],"callout difficulty-callout") + "</div>"
        return section_wrap(page,slide,body,"difficulty-slide")

    if page == 8:
        body = f'<div class="hero-svg vf-flow">{svg_for(page)}</div><div class="two-col-notes">{bullets(notes)}</div>'
        return section_wrap(page,slide,body,"flow-slide")

    if page == 9:
        product_eq = '<div class="derivation-equation"><span>H(s) =</span>' + frac("(σH)<sub>fit</sub>(s)","σ(s)") + '<span class="equals">=</span>' + frac("e·∏(s − z<sub>k</sub>)","∏(s − ã<sub>k</sub>)") + '<span class="times">×</span>' + frac("∏(s − ã<sub>k</sub>)","∏(s − z̃<sub>k</sub>)") + '<span class="equals">=</span>' + frac("e·∏(s − z<sub>k</sub>)","∏(s − z̃<sub>k</sub>)") + "</div>"
        kept = [notes[0],notes[1],notes[3],notes[4]]
        body = '<div class="sigma-definition"><span>σ(s) = 1 + Σ c̃<sub>k</sub>/(s − ã<sub>k</sub>)</span><span>(σH)<sub>fit</sub>(s) = d + se + Σ c<sub>k</sub>/(s − ã<sub>k</sub>)</span></div>' + product_eq + '<div class="derivation-bottom">' + bullets(kept,"bullet-list derivation-notes") + callout(slide["callout"],"callout derivation-callout") + "</div>"
        return section_wrap(page,slide,body,"derivation-slide")

    if page == 11:
        body = f'<div class="formula-hero closing-formula"><div class="formula-eyebrow">STABLE · CAUSAL · CONJUGATE PAIRED</div><div class="formula-large">{pole_formula("Y","sed")}</div></div><p class="formula-sub">{md(slide.get("sub",""))}</p><div class="logic-rail"><span>离散频域采样</span><i>→</i><span>稳定有理函数</span><i>→</i><span>等效 RLC 支路</span></div>'
        return section_wrap(page,slide,body,"formula-slide summary-formula")

    if page in (13,15,18,19,20):
        path = "z-path" if page in (19,20) else "y-path"
        extra = ""
        if page == 13: extra = '<div class="domain-equation">Y = Z₀⁻¹(I + S)⁻¹(I − S)</div>'
        if page == 19: extra = '<div class="domain-equation">Z<sub>A</sub> = Z₁₁ − Z₁₂ · Z<sub>B</sub> = Z₁₂ · Z<sub>C</sub> = Z₂₂ − Z₁₂</div>'
        domain_class = " has-domain" if extra else ""
        body = f'<div class="hero-svg schematic-hero {path}">{svg_for(page)}</div>{extra}<div class="two-col-notes schematic-notes">{bullets(notes)}</div>'
        return section_wrap(page,slide,body,f"schematic-slide schematic-full{domain_class}")

    if page == 14:
        taxonomy = '<div class="taxonomy"><div class="taxonomy-formula">' + pole_formula("Y","sed") + '</div><div class="branch-grid"><div><b>01</b><strong>常数项 d</strong><span>R₀ = 1/d</span></div><div><b>02</b><strong>一次项 s·e</strong><span>C₀ = e</span></div><div><b>03</b><strong>实极点</strong><span>串联 RL · M 条</span></div><div><b>04</b><strong>共轭复极点对</strong><span>四元件 RLC · (N−M)/2 条</span></div></div></div>'
        body = '<div class="taxonomy-layout">' + bullets(notes,"bullet-list taxonomy-notes") + '<div>' + taxonomy + callout(slide["callout"],"callout taxonomy-callout") + "</div></div>"
        return section_wrap(page,slide,body,"taxonomy-slide")

    if page == 16:
        ledger = "".join(f'<div class="errata-row"><span>0{i+1}</span><p>{md(item)}</p></div>' for i,item in enumerate(notes[:3]))
        body = '<div class="errata-layout"><div><div class="errata-ledger">' + ledger + '</div>' + f'<div class="validation-note">{md(notes[3])}</div></div>{callout(slide["callout"],"callout validation-callout")}</div>'
        return section_wrap(page,slide,body,"errata-slide")

    if layout == "table":
        table_class = {21:"comparison-table",26:"dense-table seven-col",32:"dense-table five-col",42:"summary-table"}.get(page,"")
        body = table_html(slide["table"],table_class)
        if notes: body += bullets(notes,"bullet-list table-notes")
        if page == 42: body += '<div class="closing-mark"><span>讨论</span><strong>Q &amp; A</strong></div>'
        actions = drawer_buttons(("series","official")) if page == 32 else ""
        return section_wrap(page,slide,body,f"table-slide table-{page}",actions)

    if page == 23:
        strip = metrics([("采样","401 点"),("频率范围","100 Hz — 6 GHz"),("结构判断","纯串联二端")])
        body = strip + f'<div class="real-plot tall"><img src="{image_uri(REAL_IMAGES[page])}" alt="{esc(slide["title"])}"></div>{bullets(notes,"bullet-list plot-notes two-col")}'
        return section_wrap(page,slide,body,"plot-slide data-slide")

    if page == 24:
        def code_block(item):
            match = re.fullmatch(r"\*\*(.+?)\*\*：\n(.+)", item, re.S)
            if match:
                code_lines = re.findall(r"`([^`]+)`", match.group(2), re.S)
                code_html = "<br>".join(esc(line) for line in code_lines)
                return f'<div class="code-sample"><strong>{md(match.group(1))}</strong><code>{code_html}</code></div>'
            return f'<div class="code-sample">{md(item)}</div>'
        code = '<div class="code-stack">' + "".join(code_block(item) for item in notes[:2]) + '</div>'
        body = f'<div class="fit-grid"><div class="real-plot"><img src="{image_uri(REAL_IMAGES[page])}" alt="16 阶导纳拟合曲线"></div>{code}</div>{bullets(notes[2:],"bullet-list fit-notes two-col")}'
        return section_wrap(page,slide,body,"fit-slide",drawer_buttons(("admittance",)))

    if page == 25:
        examples = '<div class="example-grid"><article><div class="example-no">A</div><div class="example-tag">实极点 · RL7</div>' + bullets(notes[:2]) + '<div class="value-line">L = 0.908 nH <span>/</span> R = 0.996 Ω</div></article><article><div class="example-no">B</div><div class="example-tag">共轭对 · RLC1</div>' + bullets(notes[2:]) + '<div class="value-line">L₁ 0.399 nH · R₁ 26.0 mΩ · C₁ 85.8 nF</div></article></div>'
        body = examples + callout(slide["callout"],"callout example-callout")
        return section_wrap(page,slide,body,"examples-slide")

    if page in (27,30):
        actions = drawer_buttons(("admittance","official")) if page == 27 else drawer_buttons(("series","official"))
        labels = '<div class="compare-labels"><span><i>Y</i> 导纳并联 · 32 元件</span><span><i>官方</i> 串联链 · 31 元件</span></div>' if page == 27 else '<div class="compare-labels"><span><i>Z</i> 阻抗反推 · 全正</span><span><i>官方</i> 串联链 · 1:1</span></div>'
        scope = '<div class="scope-note">外端口特性在测试频段与给定误差内近似一致。</div>' if page == 27 else ""
        body = labels + f'<div class="compare-stage">{svg_for(page)}</div>{bullets(notes,"bullet-list compare-notes two-col")}{scope}'
        return section_wrap(page,slide,body,"compare-slide",actions)

    if page in (28,29,31,36):
        strip = ""
        if page == 28: strip = metrics([("VF |ΔS₂₁|","0.0002 dB rms"),("最大偏差","0.0019 dB"),("自谐振","26.623 MHz")])
        if page == 31: strip = metrics([("元件","31 / 31 全正"),("动态范围","21 个数量级"),("相对偏差中位数","0.09%")])
        if page == 36: strip = metrics([("延迟","3.34 ns / 133 圈"),("无源加强前","σmax 1.296"),("加强后","≤ 1.000")])
        body = strip + f'<div class="real-plot main-result"><img src="{image_uri(REAL_IMAGES[page])}" alt="{esc(slide["title"])}"></div>{bullets(notes,"bullet-list plot-notes two-col")}'
        return section_wrap(page,slide,body,f"plot-slide result-{page}")

    if page == 34:
        cols = "".join(f'<article class="bottleneck"><span>0{i+1}</span><p>{md(item)}</p></article>' for i,item in enumerate(notes))
        body = f'<div class="bottleneck-grid">{cols}</div>{callout(slide["callout"],"callout scale-callout")}'
        return section_wrap(page,slide,body,"bottlenecks-slide")

    if page == 35:
        body = f'<div class="provenance-note">基于本地复现实验整理，非厂商官方架构说明</div><div class="hero-svg pipeline">{svg_for(page)}</div>{bullets(notes,"bullet-list flow-notes two-col")}'
        return section_wrap(page,slide,body,"pipeline-slide")

    if page == 37:
        body = f'<div class="hero-svg ecosystem">{svg_for(page)}</div><div class="two-col-notes">{bullets(notes)}</div>'
        return section_wrap(page,slide,body,"ecosystem-slide")

    if page == 38:
        apps = "".join(f'<article class="application"><span>0{i+1}</span><p>{md(item)}</p></article>' for i,item in enumerate(notes))
        body = f'<div class="application-grid">{apps}</div>{callout(slide["callout"],"callout application-callout")}'
        return section_wrap(page,slide,body,"applications-slide")

    if page in (39, 40):
        body = f'<div class="hero-svg ecosystem">{svg_for(page)}</div><div class="two-col-notes">{bullets(notes)}</div>'
        return section_wrap(page,slide,body,"ecosystem-slide")

    if page == 41:
        strip = metrics([("10 GHz 回波损耗 RL","−17.80 ~ −17.82 dB"),("NEXT / FEXT 扫参","+23.4 / +23.9 dB"),("4 份 .s4p 无源性","σmax ≤ 0.99991")])
        body = strip + f'<div class="real-plot main-result"><img src="{image_uri(REAL_IMAGES[page])}" alt="{esc(slide["title"])}"></div>{bullets(notes,"bullet-list plot-notes two-col")}'
        return section_wrap(page,slide,body,"plot-slide result-41")

    raise ValueError(f"No bespoke layout for slide {page}: {layout}")

CSS = r'''
:root{--paper:#FAFBFD;--white:#FFFFFF;--ink:#0F172A;--red:#C81E1E;--muted:#5E6876;--line:#DCE2E8;--soft:#F0F3F6;--blue:#176B87;--teal:#0E7490;--w:1600px;--h:900px}
*{box-sizing:border-box}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#E8ECEF;color:var(--ink);font-family:"Avenir Next","PingFang SC","Microsoft YaHei","Noto Sans SC",sans-serif}button,input,select,textarea{font:inherit}
#viewport{position:fixed;inset:0;display:flex;align-items:center;justify-content:center}#deck{position:relative;width:var(--w);height:var(--h);flex:0 0 auto;transform-origin:center center;box-shadow:0 26px 90px rgba(15,23,42,.20)}
.slide{position:absolute;inset:0;width:1600px;height:900px;overflow:hidden;background:var(--paper);opacity:0;visibility:hidden;pointer-events:none;transform:translateX(22px);transition:opacity .28s ease,transform .34s cubic-bezier(.22,.75,.25,1),visibility 0s linear .34s}.slide.active,.slide.on{opacity:1;visibility:visible;pointer-events:auto;transform:translateX(0);transition-delay:0s}.slide.previous{transform:translateX(-16px)}
.slide-header{position:absolute;left:72px;right:72px;top:38px;height:122px;border-top:1px solid var(--ink);padding-top:14px}.kicker{font-size:12px;line-height:1.2;font-weight:700;letter-spacing:.15em;color:var(--muted);text-transform:uppercase}h1{margin:13px 0 0;max-width:1420px;font-size:39px;line-height:1.18;letter-spacing:-.025em;font-weight:650}.slide-body{position:absolute;left:72px;right:72px;top:178px;bottom:78px;min-height:0}
.slide-footer{position:absolute;left:72px;right:72px;bottom:23px;height:24px;display:flex;align-items:center;gap:13px;font-size:11.5px;letter-spacing:.055em;color:#707A87}.footer-rule{width:32px;height:2px;background:var(--red)}.folio{margin-left:auto;font-family:"JetBrains Mono","Cascadia Code",Consolas,monospace;font-size:12px;font-weight:700;color:var(--ink)}.folio i{font-style:normal;color:#96A0AA;margin:0 8px}.dark{background:var(--ink);color:#F8FAFC}.blueprint{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.dark-footer{color:#93A2B4}.dark-footer .folio{color:#D7E0E8}.dark-footer .folio i{color:#64748B}
.cover-top{position:absolute;left:82px;right:82px;top:56px;display:flex;justify-content:space-between;font-size:12px;font-weight:650;letter-spacing:.15em;color:#B6C3D1}.cover-index{position:absolute;left:82px;top:180px;font:600 15px "JetBrains Mono","Cascadia Code",Consolas,monospace;letter-spacing:.16em;color:#D7E0E8}.cover h1{position:absolute;left:78px;top:225px;width:1120px;margin:0;font-size:76px;line-height:1.08;letter-spacing:-.045em;font-weight:580}.cover-rule{position:absolute;left:82px;top:405px;width:104px;height:6px;background:var(--red)}.cover-sub{position:absolute;left:82px;top:456px;width:1040px;margin:0;font-size:23px;line-height:1.65;color:#C7D2DE;letter-spacing:.01em}.cover-equation{position:absolute;left:82px;bottom:164px;font:400 24px "Cambria Math","Times New Roman",serif;color:#E7EDF3;letter-spacing:.02em}.cover-equation i{font-style:normal;color:#E36A6A;margin:0 18px}.cover-foot{position:absolute;left:82px;right:82px;bottom:86px;font-size:12px;line-height:1.5;color:#93A2B4}
.chapter-kicker{position:absolute;left:84px;top:80px;font-size:13px;font-weight:650;letter-spacing:.17em;color:#B4C1CF}.chapter-number{position:absolute;right:72px;top:120px;font:500 310px/1 "Avenir Next","PingFang SC",sans-serif;letter-spacing:-.08em;color:transparent;-webkit-text-stroke:1px rgba(179,196,214,.25)}.chapter-cross{position:absolute;left:82px;top:218px;font:200 54px/1 "Avenir Next",sans-serif;color:var(--red)}.chapter h1{position:absolute;left:82px;top:305px;width:1120px;margin:0;font-size:54px;line-height:1.2;font-weight:580;letter-spacing:-.035em}.chapter p{position:absolute;left:84px;top:452px;width:970px;margin:0;font-size:20px;line-height:1.75;color:#BCC9D6}.chapter-meta{position:absolute;left:84px;bottom:116px;font:600 11px "JetBrains Mono","Cascadia Code",Consolas,monospace;letter-spacing:.14em;color:#788CA2}.chapter-meta span{color:var(--red);margin:0 12px}
.bullet-list{list-style:none;margin:0;padding:0}.bullet-list li{position:relative;padding-left:22px;margin:0 0 15px;font-size:18px;line-height:1.55;letter-spacing:.002em}.bullet-list li:before{content:"";position:absolute;left:0;top:.67em;width:7px;height:7px;border-top:2px solid var(--red);border-right:2px solid var(--red);transform:rotate(45deg)}strong{font-weight:700;color:var(--ink)}.bullet-list strong{color:var(--ink);box-shadow:inset 0 -5px 0 rgba(200,30,30,.09)}code{font-family:"JetBrains Mono","Cascadia Code",Consolas,monospace;font-size:.88em;color:#243247;background:#EDF1F4;border:1px solid #DEE4E9;border-radius:2px;padding:1px 4px;white-space:normal}
.two-col-notes{margin-top:16px}.two-col-notes .bullet-list,.bullet-list.two-col{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:46px}.two-col-notes .bullet-list li,.bullet-list.two-col li{font-size:17px;line-height:1.48;margin-bottom:8px}.hero-svg{height:405px;width:100%;border-bottom:1px solid var(--line)}.hero-svg svg,.svg-stage svg,.compare-stage svg{display:block;width:100%;height:100%;max-width:100%;max-height:100%}.roadmap{height:414px}.flow-slide .hero-svg{height:420px}
.split-diagram,.schematic-grid,.ecosystem-grid{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(400px,.9fr);gap:48px;height:100%}.svg-stage{position:relative;min-width:0;height:100%;border-top:2px solid var(--ink);padding-top:16px}.text-column{padding-top:6px}.text-column .bullet-list li{font-size:18px;margin-bottom:20px}.mini-equation{position:absolute;left:0;right:0;bottom:0;min-height:66px;display:flex;align-items:center;justify-content:space-around;border-top:1px solid var(--line);font:20px "Cambria Math","Times New Roman",serif}.mini-equation .frac{font-size:18px}
.formula-hero{position:relative;height:244px;display:flex;align-items:center;justify-content:center;border-top:1px solid var(--ink);border-bottom:1px solid var(--line);background:#fff}.formula-hero:before{content:"";position:absolute;left:0;top:-1px;width:120px;height:4px;background:var(--red)}.formula-eyebrow{position:absolute;left:24px;top:20px;font:700 11px "JetBrains Mono","Cascadia Code",Consolas,monospace;letter-spacing:.13em;color:var(--red)}.formula-large{display:flex;align-items:center;justify-content:center;gap:20px;font:42px "Cambria Math","Times New Roman",serif;white-space:nowrap}.math-var{font-weight:600}.equals{margin:0 4px}.plus{margin:0 4px;color:#596474}.frac{display:inline-flex;flex-direction:column;align-items:stretch;vertical-align:middle;text-align:center;line-height:1.12;margin:0 4px}.frac .num{border-bottom:1.5px solid currentColor;padding:0 9px 7px}.frac .den{padding:7px 9px 0}.sum{position:relative;display:inline-block;width:76px;height:90px;font-size:77px;line-height:1;text-align:center;vertical-align:middle}.sum-glyph{display:block}.sum-up,.sum-low{position:absolute;left:0;right:0;font:17px "Cambria Math","Times New Roman",serif}.sum-up{top:-4px}.sum-low{bottom:-2px}
.formula-lower{display:grid;grid-template-columns:minmax(0,1fr) 342px;gap:44px;margin-top:25px}.compact-notes{columns:2;column-gap:40px}.compact-notes li{break-inside:avoid;font-size:17px;line-height:1.48;margin-bottom:12px}.callout{border-left:3px solid var(--red);padding:4px 0 4px 20px}.callout-label{font-size:14px;font-weight:750;letter-spacing:.06em;color:var(--red);margin-bottom:11px}.callout-body{font-size:16px;line-height:1.65;color:#465262}.formula-callout{align-self:start;margin-top:2px}
.lab-slide .slide-header{height:104px}.lab-slide h1{font-size:35px;margin-top:11px}.lab-slide .slide-body{top:151px;bottom:63px}.lab-controls{min-height:44px;display:flex;align-items:center;gap:7px;margin-bottom:10px;white-space:nowrap}.ctl{height:32px;padding:0 11px;border:1px solid #CFD6DD;border-radius:3px;background:#fff;color:#293548;font-size:12.5px;font-weight:650;cursor:pointer;transition:border-color .15s,color .15s,background .15s}.ctl:hover{border-color:var(--red);color:var(--red)}.ctl.active{border-color:var(--ink);background:var(--ink);color:#fff}.ctl.play{background:var(--red);border-color:var(--red);color:#fff;min-width:106px}.ctl.icon{width:32px;padding:0;font-size:16px}.lab-badge{margin-left:auto;max-width:365px;overflow:hidden;text-overflow:ellipsis;font-size:12px;color:#536071}.lab-readout,.lab-progress{font:700 12px "JetBrains Mono","Cascadia Code",Consolas,monospace;color:var(--red);padding-left:10px}.lab-note{font-size:11px;color:#6C7784;border-left:1px solid var(--line);padding-left:10px}.canvas-frame{width:1400px;max-width:100%;height:380px;margin:0 auto;background:#fff;border:1px solid var(--line);overflow:hidden}.canvas-frame canvas{display:block;width:100%;height:100%}.lab-bullets{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:25px;margin-top:15px}.lab-bullets li{font-size:16.5px;line-height:1.43;margin:0;padding-left:18px}.assembly-controls{gap:6px;margin-bottom:8px}.assembly-controls .ctl{padding:0 9px}.assembly-formula{height:40px;display:flex;justify-content:center;align-items:center;gap:8px;font:18px "Cambria Math","Times New Roman",serif}.asm-static{margin-right:8px;font-weight:700}.asm-term{padding:3px 12px;border:1px solid #D7DEE5;color:#8B95A1;background:#fff;transition:color .2s,border-color .2s,background .2s}.asm-term.on{color:var(--ink);border-color:#8593A3}.asm-term.now{color:var(--red);border-color:var(--red);background:#FFF7F7}.lab-slide:has(.assembly-formula) .lab-bullets{grid-template-columns:repeat(2,minmax(0,1fr));margin-top:10px}.lab-slide:has(.assembly-formula) .lab-bullets li{font-size:16px}
.target-equation{height:125px;display:flex;align-items:center;justify-content:center;gap:17px;background:#fff;border-top:2px solid var(--ink);border-bottom:1px solid var(--line);font:32px "Cambria Math","Times New Roman",serif}.target-equation .sum{height:80px;font-size:66px}.target-equation b{font-weight:400;color:var(--red);margin:0 8px}.difficulty-grid{display:grid;grid-template-columns:minmax(0,1fr) 350px;gap:40px;margin-top:23px}.numbered-notes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 36px}.numbered-notes li{font-size:17px;line-height:1.5;margin-bottom:16px}.difficulty-callout{margin-top:4px}
.derivation-slide h1{font-size:38px}.sigma-definition{height:58px;display:flex;justify-content:space-between;align-items:center;padding:0 22px;border-top:2px solid var(--ink);font:21px "Cambria Math","Times New Roman",serif;background:#fff}.derivation-equation{height:174px;display:flex;align-items:center;justify-content:center;gap:20px;border-bottom:1px solid var(--line);font:30px "Cambria Math","Times New Roman",serif;background:#fff}.derivation-equation .times{color:var(--red);font-size:34px}.derivation-bottom{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:38px;margin-top:18px}.derivation-notes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 32px}.derivation-notes li{font-size:16.5px;line-height:1.44;margin-bottom:10px}.derivation-callout .callout-body{font-size:15px}
.closing-formula{height:300px}.summary-formula .formula-large{font-size:48px}.formula-sub{text-align:center;margin:28px auto 0;max-width:1200px;font-size:19px;line-height:1.65;color:#465262}.logic-rail{display:flex;align-items:center;justify-content:center;gap:34px;margin-top:30px;font-size:16px;font-weight:650;letter-spacing:.04em}.logic-rail i{font-style:normal;color:var(--red);font-size:24px}
.schematic-grid{grid-template-columns:minmax(0,1.7fr) minmax(400px,.82fr)}.schematic-grid .svg-stage{height:calc(100% - 4px)}.schematic-grid.y-path .svg-stage{border-top-color:var(--blue)}.schematic-grid.z-path .svg-stage{border-top-color:var(--teal)}.schematic-grid .text-column{border-top:1px solid var(--line);padding-top:22px}.domain-equation{position:absolute;left:0;right:0;bottom:0;min-height:50px;padding:13px 10px;border-top:1px solid var(--line);text-align:center;font:21px "Cambria Math","Times New Roman",serif;color:var(--blue)}.z-path .domain-equation{color:var(--teal)}
.taxonomy-layout{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:46px;height:100%}.taxonomy-notes li{font-size:17px;line-height:1.46;margin-bottom:13px}.taxonomy-formula{height:152px;display:flex;align-items:center;justify-content:center;gap:11px;background:#fff;border-top:2px solid var(--blue);font:24px "Cambria Math","Times New Roman",serif}.taxonomy-formula .sum{width:60px;height:75px;font-size:60px}.branch-grid{display:grid;grid-template-columns:repeat(2,1fr);margin-top:18px;border-top:1px solid var(--line);border-left:1px solid var(--line)}.branch-grid>div{position:relative;min-height:108px;padding:17px 18px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);background:#fff}.branch-grid b{position:absolute;right:13px;top:10px;font:500 24px "JetBrains Mono",Consolas,monospace;color:#D1D8DE}.branch-grid strong{display:block;font-size:16px;box-shadow:none}.branch-grid span{display:block;margin-top:14px;font:18px "Cambria Math","Times New Roman",serif;color:var(--blue)}.taxonomy-callout{margin-top:20px}.taxonomy-callout .callout-body{font-size:14px;line-height:1.5}
.errata-layout{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:46px}.errata-ledger{border-top:2px solid var(--ink)}.errata-row{display:grid;grid-template-columns:58px 1fr;gap:16px;padding:15px 0;border-bottom:1px solid var(--line)}.errata-row>span{font:500 25px "JetBrains Mono",Consolas,monospace;color:var(--red)}.errata-row p{margin:0;font-size:17px;line-height:1.48}.validation-note{margin-top:18px;padding:16px 20px;background:#fff;border-left:3px solid var(--red);font-size:17px;line-height:1.5}.validation-callout{margin-top:4px;padding-top:12px;border-top:1px solid var(--line)}
.table-wrap{border-top:2px solid var(--ink)}table{width:100%;border-collapse:collapse;table-layout:fixed}th{padding:13px 14px;background:var(--ink);color:#fff;text-align:left;font-size:14px;line-height:1.3;font-weight:650;letter-spacing:.025em}td{padding:13px 14px;border-bottom:1px solid var(--line);vertical-align:top;font-size:16px;line-height:1.45;background:#fff}tr:nth-child(even) td{background:#F5F7F9}td strong{box-shadow:none;color:var(--red)}td code{font-size:.83em}.table-notes{margin-top:18px}.table-notes li{font-size:16.5px;line-height:1.45;margin-bottom:9px}.comparison-table th:nth-child(1){width:16%}.comparison-table th:nth-child(2),.comparison-table th:nth-child(3){width:42%}.dense-table th{padding:10px 9px;font-size:12px}.dense-table td{padding:10px 9px;font-size:14px;line-height:1.36}.seven-col th:nth-child(1){width:13%}.seven-col th:nth-child(2){width:12%}.seven-col th:nth-child(3){width:13%}.seven-col th:nth-child(4){width:15%}.seven-col th:nth-child(5){width:15%}.seven-col th:nth-child(6){width:13%}.seven-col th:nth-child(7){width:15%}.five-col th:nth-child(1){width:17%}.five-col th:nth-child(2){width:18%}.five-col th:nth-child(3){width:20%}.five-col th:nth-child(4){width:34%}.five-col th:nth-child(5){width:11%}.summary-table th:nth-child(1){width:20%}.summary-table th:nth-child(2){width:28%}.summary-table th:nth-child(3){width:25%}.summary-table th:nth-child(4){width:27%}.summary-table td{font-size:16px}.table-42 .table-notes{margin-top:18px}.table-42 .table-notes li{font-size:17px}.closing-mark{position:absolute;right:0;bottom:2px;display:flex;align-items:baseline;gap:12px;color:#8A95A1}.closing-mark span{font-size:12px;letter-spacing:.14em}.closing-mark strong{font:500 24px "Avenir Next",sans-serif;color:#C5CDD4}
.metric-strip{height:68px;display:grid;grid-auto-flow:column;grid-auto-columns:1fr;border-top:1px solid var(--ink);border-bottom:1px solid var(--line);background:#fff}.metric{display:flex;align-items:center;justify-content:center;gap:12px;border-right:1px solid var(--line)}.metric:last-child{border-right:0}.metric span{font-size:12px;color:var(--muted);letter-spacing:.04em}.metric strong{font:650 20px "Cambria Math","Times New Roman",serif;color:var(--red)}.real-plot{display:flex;align-items:center;justify-content:center;min-height:0;background:#fff;overflow:hidden}.real-plot img{display:block;width:100%;height:100%;object-fit:contain}.real-plot.tall{height:410px;margin-top:12px}.plot-notes{margin-top:13px}.plot-notes li{font-size:16.5px;line-height:1.43;margin-bottom:6px}.main-result{height:405px;margin-top:12px}.result-29 .main-result{height:465px;margin-top:0}.result-29 .plot-notes{margin-top:18px}.result-36 .main-result{height:395px}.result-41 .main-result{height:380px}
.fit-grid{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(440px,.85fr);gap:34px;height:405px}.fit-grid .real-plot{height:405px;border-top:2px solid var(--ink)}.code-stack{height:405px;overflow:hidden;border-top:2px solid var(--ink);padding-top:14px}.code-sample{padding:0 0 15px;margin-bottom:15px;border-bottom:1px solid var(--line);font-size:15px;line-height:1.5}.code-sample:last-child{border-bottom:0}.code-sample strong{display:block;margin-bottom:8px;box-shadow:none;color:var(--red)}.code-sample code{display:inline;padding:0;border:0;background:transparent;font-size:13px;line-height:1.55;color:#243247}.fit-notes{margin-top:18px}.fit-notes li{font-size:17px;line-height:1.45}
.example-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:60px}.example-grid article{position:relative;border-top:2px solid var(--ink);padding:24px 12px 0 78px;min-height:400px}.example-no{position:absolute;left:0;top:13px;font:500 64px/1 "Avenir Next",sans-serif;color:#D6DDE3}.example-tag{font-size:13px;font-weight:700;letter-spacing:.09em;color:var(--red);margin-bottom:20px}.example-grid .bullet-list li{font-size:17.5px;line-height:1.55;margin-bottom:16px}.value-line{margin-top:22px;padding:15px 0;border-top:1px solid var(--line);font:20px "Cambria Math","Times New Roman",serif;color:var(--red)}.value-line span{color:#98A2AD;margin:0 12px}.example-callout{margin-top:14px;display:grid;grid-template-columns:205px 1fr;gap:24px;align-items:start;border-left:0;border-top:1px solid var(--line);padding:15px 0 0}.example-callout .callout-label{margin:0}.example-callout .callout-body{font-size:15px;line-height:1.5;columns:2;column-gap:35px}
.compare-labels{height:38px;display:grid;grid-template-columns:repeat(2,1fr);border-top:2px solid var(--ink);padding-top:10px;font-size:13px;font-weight:700;letter-spacing:.05em}.compare-labels span:last-child{text-align:right}.compare-labels i{font-style:normal;color:var(--blue);margin-right:10px}.compare-labels span:last-child i{color:var(--teal)}.compare-stage{height:400px;background:#fff;border-bottom:1px solid var(--line)}.compare-notes{margin-top:15px}.compare-notes li{font-size:17px;line-height:1.48}.scope-note{margin-top:10px;text-align:right;font-size:12px;color:var(--muted);letter-spacing:.02em}
.bottleneck-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:42px}.bottleneck{position:relative;min-height:350px;border-top:2px solid var(--ink);padding:26px 4px 0}.bottleneck>span{position:absolute;right:4px;top:16px;font:500 52px "Avenir Next",sans-serif;color:#D5DCE2}.bottleneck p{position:relative;margin:0;padding-top:60px;font-size:18px;line-height:1.62}.bottleneck strong{box-shadow:none;color:var(--red)}.scale-callout{margin-top:25px;border-left:0;border-top:1px solid var(--line);padding:18px 0 0;display:grid;grid-template-columns:240px 1fr;gap:24px}.scale-callout .callout-label{margin:0}.scale-callout .callout-body{font-size:16px;line-height:1.55}
.provenance-note{height:28px;font-size:12px;color:var(--muted);letter-spacing:.035em}.pipeline{height:400px}.flow-notes{margin-top:18px}.flow-notes li{font-size:17px}.ecosystem-grid{grid-template-columns:minmax(0,1.55fr) minmax(400px,.75fr)}.ecosystem-grid .svg-stage{border-top-color:var(--red)}.ecosystem-grid .text-column{padding-top:60px}
.lti-full .lti-hero{height:400px;border-top:2px solid var(--ink);padding-top:10px}.lti-full .two-col-notes{margin-top:18px}.lti-full .two-col-notes li{font-size:16px;line-height:1.43;margin-bottom:9px}.schematic-full .schematic-hero{height:448px;border-top:2px solid var(--blue);padding-top:10px}.schematic-full .schematic-hero.z-path{border-top-color:var(--teal)}.schematic-full.has-domain .schematic-hero{height:390px}.schematic-full .domain-equation{position:static;min-height:48px;padding:12px 10px;border-top:0;border-bottom:1px solid var(--line);text-align:center;font:21px "Cambria Math","Times New Roman",serif}.schematic-notes{margin-top:14px}.schematic-notes li{font-size:16.5px;line-height:1.45}.ecosystem-slide .ecosystem{height:470px;border-top:2px solid var(--red);padding-top:10px}.ecosystem-slide .two-col-notes{margin-top:20px}.ecosystem-slide .two-col-notes li{font-size:17px;line-height:1.55}
.application-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 48px}.application{position:relative;min-height:187px;padding:14px 0 0 52px;border-top:1px solid var(--ink)}.application>span{position:absolute;left:0;top:15px;font:600 14px "JetBrains Mono",Consolas,monospace;color:var(--red)}.application p{margin:0;font-size:16.5px;line-height:1.48}.application strong{box-shadow:none;color:var(--red)}.application-callout{margin-top:18px;border-left:0;border-top:1px solid var(--line);padding:13px 0 0;display:grid;grid-template-columns:220px 1fr;gap:20px}.application-callout .callout-label{margin:0}.application-callout .callout-body{font-size:14.5px;line-height:1.45;columns:2;column-gap:34px}
.drawer-actions{position:absolute;right:145px;bottom:20px;display:flex;gap:7px;z-index:3}.text-button{height:27px;padding:0 9px;border:1px solid #CBD3DA;border-radius:2px;background:#FAFBFD;color:#3B4858;font-size:11px;cursor:pointer}.text-button:hover{color:var(--red);border-color:var(--red)}
#progress{position:fixed;left:0;top:0;height:3px;width:0;background:var(--red);z-index:70;transition:width .25s ease}.nav-chrome{position:fixed;right:18px;top:14px;display:flex;align-items:center;gap:5px;z-index:60;padding:5px;background:rgba(15,23,42,.90);border:1px solid #354256;border-radius:4px}.nav-chrome button{width:31px;height:28px;padding:0;border:1px solid transparent;background:transparent;color:#E2E8F0;cursor:pointer;border-radius:2px}.nav-chrome button:hover{border-color:#64748B;background:#1E293B}.nav-count{padding:0 9px;font:600 11px "JetBrains Mono",Consolas,monospace;color:#CBD5E1;font-variant-numeric:tabular-nums}
#overview{position:fixed;inset:0;z-index:80;background:#0B1320;color:#E5EBF1;display:none;overflow:auto;padding:28px 38px 48px}#overview.open{display:block}.overview-bar{position:sticky;top:0;z-index:2;display:flex;align-items:center;gap:18px;padding:8px 0 20px;background:#0B1320}.overview-bar h2{margin:0;font-size:19px;font-weight:600;letter-spacing:.06em}.overview-bar span{font-size:12px;color:#94A3B8}.overview-bar button{margin-left:auto;border:1px solid #475569;background:transparent;color:#E2E8F0;padding:7px 13px;cursor:pointer}.overview-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:22px 16px}.thumb{position:relative;padding:0;border:1px solid #344154;background:#111D2D;cursor:pointer;text-align:left;color:#D8E1EA;overflow:hidden}.thumb.current{border-color:var(--red)}.thumb-frame{display:block;position:relative;width:100%;aspect-ratio:16/9;overflow:hidden;background:#fff;pointer-events:none}.thumb .slide{display:block!important;opacity:1!important;visibility:visible!important;pointer-events:none!important;transform-origin:top left!important;transition:none!important;box-shadow:none!important}.thumb-caption{display:flex;gap:9px;padding:8px 10px;font-size:11px;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.thumb-caption b{font-family:"JetBrains Mono",Consolas,monospace;color:#E56B6B}.thumb-caption span{overflow:hidden;text-overflow:ellipsis}
.netlist-dialog{position:fixed;inset:0 0 0 auto;margin:0;width:min(760px,92vw);max-width:none;height:100vh;max-height:none;border:0;border-left:1px solid #334155;background:#0F172A;color:#E5EDF5;padding:0;box-shadow:-24px 0 80px rgba(15,23,42,.3)}.netlist-dialog::backdrop{background:rgba(15,23,42,.58)}.dialog-head{height:76px;display:flex;align-items:center;padding:0 28px;border-bottom:1px solid #334155}.dialog-head div{display:flex;flex-direction:column;gap:5px}.dialog-head strong{font-size:17px;color:#F8FAFC}.dialog-head span{font:11px "JetBrains Mono",Consolas,monospace;color:#94A3B8}.dialog-head button{margin-left:auto;width:34px;height:34px;border:1px solid #475569;background:transparent;color:#E2E8F0;cursor:pointer}.netlist-dialog pre{margin:0;padding:24px 28px 50px;height:calc(100vh - 76px);overflow:auto;font:13px/1.65 "JetBrains Mono","Cascadia Code",Consolas,monospace;white-space:pre;tab-size:4}.netlist-dialog code{color:#D9E4EE;background:none;border:0;padding:0}.netlist-dialog pre code{white-space:pre}
@media(max-width:900px){.overview-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(prefers-reduced-motion:reduce){.slide{transition:none}.ctl{transition:none}}
@page{size:1600px 900px;margin:0}@media print{html,body{width:1600px;height:auto;overflow:visible;background:#fff}#viewport{position:static;display:block}#deck{width:1600px;height:auto;transform:none!important;box-shadow:none}.slide{display:block!important;position:relative!important;inset:auto;width:1600px;height:900px;opacity:1!important;visibility:visible!important;transform:none!important;transition:none!important;page-break-after:always;break-after:page;pointer-events:none}.slide:last-child{page-break-after:auto}.nav-chrome,#progress,#overview,.drawer-actions,.lab-controls{display:none!important}.lab-slide .slide-body{top:160px}.netlist-dialog{display:none!important}}
'''

def clean_netlist(path):
    kept = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("*",";")) and any(w.casefold() in line.casefold() for w in FORBIDDEN): continue
        if ";" in line:
            code, comment = line.split(";",1)
            if any(w.casefold() in comment.casefold() for w in FORBIDDEN): line = code.rstrip()
        kept.append(line.rstrip())
    return "\n".join(kept).strip()+"\n"


def load_netlists():
    paths = {"admittance":PROJ/"netlists"/"cap_vf884.sp","series":PROJ/"netlists"/"cap_vf_series_pos.sp","official":PROJ/"data"/"GRM155R71C104KA88.mod"}
    result = {}
    for key,path in paths.items():
        text = clean_netlist(path)
        for word in FORBIDDEN: assert word.casefold() not in text.casefold(),(key,word)
        result[key] = {"label":NETLIST_BUTTONS[key][0],"file":NETLIST_BUTTONS[key][1],"code":text}
    return result


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.hidden = [], 0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"): self.hidden += 1
        for key,value in attrs:
            if key in ("alt","title","aria-label") and value: self.parts.append(value)
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.hidden: self.hidden -= 1
    def handle_data(self,data):
        if not self.hidden: self.parts.append(data)


def visible_text(document):
    parser = VisibleText(); parser.feed(document)
    return " ".join(parser.parts)


def safe_json(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":")).replace("</","<\\/")


def navigation_js():
    return (r'''
(function(){
  "use strict";
  const N=__TOTAL__,W=1600,H=900,deck=document.getElementById("deck");''').replace("__TOTAL__", str(TOTAL)) + r'''
  const slides=Array.from(deck.querySelectorAll(":scope > .slide")),overview=document.getElementById("overview"),grid=overview.querySelector(".overview-grid"),dialog=document.getElementById("netlist-dialog");
  const netlists=window.NETLISTS||{};
  window.deckState={current:0,total:N,overview:false,scale:1,ready:false};
  function labs(method){if(window.ProLabs&&typeof window.ProLabs[method]==="function")window.ProLabs[method]();}
  function fit(){const scale=Math.min(innerWidth/W,innerHeight/H);deck.style.transform=`scale(${scale})`;window.deckState.scale=scale;if(overview.classList.contains("open"))requestAnimationFrame(fitThumbs);}
  function show(n){
    n=Math.max(0,Math.min(N-1,Number.isFinite(+n)?Math.trunc(+n):0));const old=window.deckState.current;if(n!==old)labs("stopAll");
    slides.forEach((s,i)=>{const current=i===n;s.classList.toggle("active",current);s.classList.toggle("on",current);s.classList.toggle("previous",i<n);s.setAttribute("aria-hidden",current?"false":"true");});
    window.deckState.current=n;document.getElementById("progress").style.width=((n+1)/N*100)+"%";document.getElementById("nav-count").textContent=String(n+1).padStart(2,"0")+" / "+N;requestAnimationFrame(()=>labs("redrawAll"));
  }
  window.goToSlide=show;
  function fitThumbs(){grid.querySelectorAll(".thumb").forEach(t=>{const f=t.querySelector(".thumb-frame"),c=t.querySelector(".slide");if(f&&c)c.style.transform=`scale(${f.clientWidth/W})`;});}
  function buildOverview(){
    if(grid.children.length)return;
    slides.forEach((source,i)=>{
      const button=document.createElement("button");button.type="button";button.className="thumb";button.dataset.goto=String(i);button.setAttribute("data-no-nav","");
      const frame=document.createElement("span");frame.className="thumb-frame";const clone=source.cloneNode(true);clone.removeAttribute("id");clone.removeAttribute("data-page");clone.removeAttribute("data-slide");clone.classList.remove("on","active","previous");clone.querySelectorAll("[id]").forEach(el=>el.removeAttribute("id"));clone.setAttribute("aria-hidden","true");
      const originals=source.querySelectorAll("canvas");clone.querySelectorAll("canvas").forEach((c,k)=>{const replacement=document.createElement("canvas");replacement.width=c.width;replacement.height=c.height;c.replaceWith(replacement);if(originals[k])try{replacement.getContext("2d").drawImage(originals[k],0,0);}catch(e){}});
      frame.appendChild(clone);const caption=document.createElement("span");caption.className="thumb-caption";const number=document.createElement("b");number.textContent=String(i+1).padStart(2,"0");const title=document.createElement("span");title.textContent=window.SLIDE_TITLES[i]||"";caption.append(number,title);button.append(frame,caption);grid.appendChild(button);
      button.addEventListener("click",event=>{event.stopPropagation();show(i);toggleOverview(false);});
    });
  }
  function toggleOverview(force){
    const open=typeof force==="boolean"?force:!overview.classList.contains("open");
    if(open){labs("stopAll");buildOverview();overview.classList.add("open");overview.setAttribute("aria-hidden","false");}else{overview.classList.remove("open");overview.setAttribute("aria-hidden","true");requestAnimationFrame(()=>labs("redrawAll"));}
    window.deckState.overview=open;grid.querySelectorAll(".thumb").forEach((t,i)=>t.classList.toggle("current",i===window.deckState.current));requestAnimationFrame(fitThumbs);
  }
  async function toggleFullscreen(){try{if(!document.fullscreenElement)await document.documentElement.requestFullscreen();else await document.exitFullscreen();}catch(e){}setTimeout(fit,80);}
  document.getElementById("nav-prev").addEventListener("click",()=>show(window.deckState.current-1));document.getElementById("nav-next").addEventListener("click",()=>show(window.deckState.current+1));document.getElementById("nav-grid").addEventListener("click",()=>toggleOverview());document.getElementById("nav-fs").addEventListener("click",toggleFullscreen);document.getElementById("overview-close").addEventListener("click",()=>toggleOverview(false));
  document.querySelectorAll("[data-netlist]").forEach(button=>button.addEventListener("click",event=>{event.stopPropagation();const item=netlists[button.dataset.netlist];if(!item)return;document.getElementById("dialog-title").textContent=item.label;document.getElementById("dialog-file").textContent=item.file;document.getElementById("dialog-code").textContent=item.code;labs("stopAll");dialog.showModal();}));
  document.getElementById("dialog-close").addEventListener("click",()=>dialog.close());dialog.addEventListener("close",()=>labs("redrawAll"));
  document.addEventListener("keydown",event=>{
    if(event.ctrlKey||event.metaKey||event.altKey)return;const target=event.target;
    if(target instanceof Element&&target.closest("button,input,select,textarea,[contenteditable],[data-no-nav]"))return;if(dialog.open)return;const key=event.key.toLowerCase();
    if(key==="escape"&&overview.classList.contains("open")){event.preventDefault();toggleOverview(false);return;}if(key==="g"){event.preventDefault();toggleOverview();return;}if(overview.classList.contains("open"))return;
    if(key==="arrowright"||key===" "){event.preventDefault();show(window.deckState.current+1);}else if(key==="arrowleft"){event.preventDefault();show(window.deckState.current-1);}else if(key==="home"){event.preventDefault();show(0);}else if(key==="end"){event.preventDefault();show(N-1);}else if(key==="f"){event.preventDefault();toggleFullscreen();}
  });
  window.addEventListener("resize",fit);document.addEventListener("fullscreenchange",fit);fit();show(0);window.deckState.ready=true;
})();
'''

def build_document():
    assert len(SLIDES)==TOTAL,f"Expected {TOTAL} slides, got {len(SLIDES)}"
    slides="\n".join(build_slide(i,s) for i,s in enumerate(SLIDES,1))
    interactions=(HERE/"pro_interactions.js").read_text(encoding="utf-8")
    titles=[re.sub(r"\*\*|`","",s["title"]) for s in SLIDES]
    titles[29]=titles[29].replace("Z_B(s)","Zₛₑᵣ(s)")
    netlists=load_netlists()
    return ("<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><meta name=\"color-scheme\" content=\"light\"><title>从 LTI 系统到等效电路 · Vector Fitting</title>"
            f"<style>{CSS}</style></head><body><div id=\"progress\"></div><div id=\"viewport\"><div id=\"deck\">"+slides+"</div></div>"
            f'<nav class="nav-chrome" aria-label="演示导航" data-no-nav><button type="button" id="nav-prev" title="上一页" onclick="event.stopPropagation()">←</button><span class="nav-count" id="nav-count">01 / {TOTAL}</span><button type="button" id="nav-next" title="下一页" onclick="event.stopPropagation()">→</button><button type="button" id="nav-grid" title="总览 G" onclick="event.stopPropagation()">▦</button><button type="button" id="nav-fs" title="全屏 F" onclick="event.stopPropagation()">⛶</button></nav>'
            f'<div id="overview" aria-hidden="true"><div class="overview-bar"><h2>演示总览</h2><span>{TOTAL} 页 · 点击跳转 · G 关闭</span><button type="button" id="overview-close" onclick="event.stopPropagation()">关闭 ×</button></div><div class="overview-grid"></div></div>'
            '<dialog id="netlist-dialog" class="netlist-dialog" data-no-nav><div class="dialog-head"><div><strong id="dialog-title">网表</strong><span id="dialog-file"></span></div><button type="button" id="dialog-close" aria-label="关闭网表" onclick="event.stopPropagation()">×</button></div><pre><code id="dialog-code"></code></pre></dialog>'
            f"<script>window.VF_DATA={safe_json(RES['toy_vf_trace'])};window.NETLISTS={safe_json(netlists)};window.SLIDE_TITLES={safe_json(titles)};</script>"
            f"<script>{interactions}</script><script>{navigation_js()}</script></body></html>")


def main():
    document=build_document();text=visible_text(document)
    for word in FORBIDDEN: assert word.casefold() not in text.casefold(),f"Forbidden visible wording: {word}"
    assert "**" not in text and "`" not in text,"Unrendered Markdown in visible text"
    assert document.count("<section id=\"slide-")==TOTAL
    assert len(re.findall(r"data-page=\"\d+\"",document))==TOTAL
    assert document.count("data:image/png;base64,")==len(REAL_IMAGES)
    assert document.count("width=\"1400\" height=\"380\"")==3
    for element_id in ("sp-canvas","sp-play","sp-badge","sp-readout","vf-canvas","vf-prev","vf-next","vf-play","vf-badge","vf-progress","asm-canvas","asm-prev","asm-next","asm-play","asm-badge","asm-t1","asm-t2","asm-t3","asm-t4"):
        assert f"id=\"{element_id}\"" in document,element_id
    assert not re.search(r"<(?:script|img)[^>]+src=[^ >]+https?://",document,re.I)
    assert not re.search(r"@import|<link[^>]+href=",document,re.I)
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(document,encoding="utf-8")
    size=OUT.stat().st_size;assert size>100_000,f"Unexpectedly small output: {size} bytes"
    print(f"Wrote {OUT} | slides={TOTAL} | {size/1024/1024:.2f} MiB | wording=OK")


if __name__=="__main__": main()
