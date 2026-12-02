"""
render_html_v2.py -- Single self-contained interactive HTML presentation from
slides_content_v2.SLIDES.

Features:
- All images (PNG & GIF) embedded as base64 data URIs (works 100% offline).
- 3 live interactive animation widgets (Play/Pause/Step/Drag) on animation slides:
    1. s-plane pole <-> time-domain impulse response (drag pole or click presets!)
    2. Vector Fitting real pole-relocation iteration (step Iter 0 -> 1 -> 2 -> 3!)
    3. 884.pdf Fig. 5 parallel circuit step-by-step assembly!
- Keyboard navigation (Left/Right/Space/Home/End) + clean on-screen controls.
"""

from __future__ import annotations

import base64
import html
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))

from slides_content_v2 import SLIDES  # noqa: E402

RES = json.loads((PROJ / "out" / "cap884_results.json").read_text(encoding="utf-8"))

CSS = """
:root{
  --ink:#0f172a; --muted:#64748b; --accent:#dc2626; --paper:#f8fafc;
  --rule:#e2e8f0; --slate:#475569; --blue:#2563eb; --green:#059669; --amber:#d97706;
  --w:1280px; --h:720px;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#0b1120;font-family:"Microsoft YaHei","PingFang SC",
  "Hiragino Sans GB","Source Han Sans SC",system-ui,sans-serif;color:var(--ink);overflow:hidden}
#stage{position:fixed;inset:0;display:flex;align-items:center;justify-content:center}
#deck{width:var(--w);height:var(--h);position:relative;transform-origin:center center}
.slide{position:absolute;inset:0;background:#fff;display:none;overflow:hidden;
  padding:0 56px;box-shadow:0 24px 80px rgba(0,0,0,.6)}
.slide.on{display:block}
.kicker{position:absolute;top:26px;left:56px;font-size:12px;font-weight:700;
  letter-spacing:.12em;color:var(--muted);text-transform:uppercase}
h1{position:absolute;top:48px;left:56px;right:56px;font-size:31px;line-height:1.18;
  font-weight:800;letter-spacing:-.01em;color:var(--ink)}
h1.small{font-size:27px}
.bullets{position:absolute;top:132px;left:56px;right:56px}
.bullets.narrow{right:420px}
.bullets li{list-style:none;position:relative;padding-left:24px;margin-bottom:16px;
  font-size:17.5px;line-height:1.54}
.bullets li:before{content:"";position:absolute;left:0;top:11px;width:8px;height:8px;
  border-radius:2px;background:var(--accent)}
.bullets li b{color:var(--accent)}
code{font-family:Consolas,"Cascadia Mono",monospace;font-size:.9em;color:#1e293b;
  background:#f1f5f9;padding:1px 5px;border-radius:4px;border:1px solid #e2e8f0}
.callout{position:absolute;right:56px;top:138px;width:335px;background:var(--paper);
  border-left:4px solid var(--accent);border-radius:0 8px 8px 0;padding:18px 20px;
  box-shadow:0 4px 14px rgba(15,23,42,.06)}
.callout .lab{color:var(--accent);font-weight:800;font-size:13px;letter-spacing:.05em;
  margin-bottom:10px}
.callout p{font-size:14.5px;line-height:1.6;color:#334155}
.rule{position:absolute;left:56px;right:56px;bottom:42px;height:1px;background:var(--rule)}
.foot{position:absolute;left:56px;bottom:16px;font-size:11px;color:var(--muted)}
.pageno{position:absolute;right:56px;bottom:16px;font-size:11.5px;color:var(--muted);
  font-variant-numeric:tabular-nums;font-weight:600}

/* cover + section */
.dark{background:linear-gradient(135deg,#0f172a 0%,#1e293b 100%);color:#fff}
.dark .kicker{color:#94a3b8}
.dark h1{color:#fff}
.bar{position:absolute;left:56px;width:92px;height:5px;border-radius:3px;background:var(--accent)}
.cover h1{top:210px;font-size:56px;line-height:1.08;right:120px}
.cover .bar{top:168px}
.cover .sub{position:absolute;top:330px;left:56px;right:140px;font-size:21px;
  color:#cbd5e1;line-height:1.55}
.cover .foot{color:#94a3b8;bottom:44px;font-size:12px}
.section h1{top:268px;font-size:44px}
.section .bar{top:222px}
.section .sub{position:absolute;top:375px;left:56px;right:160px;font-size:18px;
  color:#cbd5e1;line-height:1.6}

/* media */
figure{position:absolute;left:56px;right:56px;text-align:center}
figure img{max-width:100%;max-height:100%;display:block;margin:0 auto;border-radius:6px}
.fig-full{top:114px;height:435px}
.fig-full.has-bullets{height:410px}
.fig-side{left:50px;right:auto;top:122px;width:655px;height:470px;display:flex;align-items:center}
.side-bullets{left:auto;right:52px;top:126px;width:495px}
.side-bullets li{font-size:15px;margin-bottom:14px;line-height:1.5;white-space:pre-line}
.img-bullets{position:absolute;left:56px;right:56px;top:534px}
.img-bullets li{list-style:none;position:relative;padding-left:20px;margin-bottom:8px;
  font-size:14.5px;line-height:1.45;color:#334155}
.img-bullets li:before{content:"";position:absolute;left:0;top:8px;width:7px;height:7px;
  border-radius:2px;background:var(--accent)}
.img-bullets li b{color:var(--accent)}

/* table */
table{position:absolute;left:56px;right:56px;top:126px;width:calc(100% - 112px);
  border-collapse:collapse;font-size:13.8px}
th{background:#0f172a;color:#fff;text-align:left;padding:10px 12px;font-weight:700;
  font-size:13.2px}
td{padding:9px 12px;border-bottom:1px solid var(--rule);vertical-align:top;line-height:1.42}
tr:nth-child(even) td{background:var(--paper)}
td b{color:var(--accent)}
.tbl-note{position:absolute;left:56px;right:56px;bottom:56px;font-size:13.5px;
  color:#334155;line-height:1.52}
.tbl-note li{list-style:none;padding-left:18px;position:relative;margin-top:6px}
.tbl-note li:before{content:"";position:absolute;left:0;top:8px;width:7px;height:7px;
  border-radius:2px;background:var(--accent)}
.tbl-note li b{color:var(--accent)}

/* quote */
.big{position:absolute;left:56px;right:56px;top:245px;text-align:center;font-size:36px;
  font-weight:800;color:var(--accent);letter-spacing:-.01em;line-height:1.35;
  font-family:Consolas,"Microsoft YaHei",monospace}
.qsub{position:absolute;left:90px;right:90px;top:375px;text-align:center;font-size:18px;
  color:var(--slate);line-height:1.75}

/* interactive animation stage */
.anim-box{position:absolute;left:56px;right:56px;top:108px;height:415px;
  background:#f8fafc;border:1.5px solid #cbd5e1;border-radius:10px;padding:12px 16px;
  display:flex;flex-direction:column}
.anim-bar{display:flex;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap}
.anim-btn{background:#fff;border:1.5px solid #cbd5e1;color:#0f172a;border-radius:6px;
  padding:5px 11px;font-size:12.5px;font-weight:700;cursor:pointer;font-family:inherit;
  transition:all .15s}
.anim-btn:hover{border-color:#2563eb;color:#2563eb}
.anim-btn.active{background:#2563eb;border-color:#2563eb;color:#fff}
.anim-btn.play{background:#dc2626;border-color:#dc2626;color:#fff}
.anim-btn.play:hover{background:#b91c1c}
.anim-badge{margin-left:auto;font-size:12.5px;font-weight:700;color:#475569;
  background:#e2e8f0;padding:4px 10px;border-radius:999px}
.anim-canvas-wrap{flex:1;position:relative;display:flex;align-items:center;justify-content:center;overflow:hidden}
.anim-canvas-wrap canvas{width:100%;height:100%;display:block;border-radius:6px;background:#fff}
.anim-bullets{position:absolute;left:56px;right:56px;top:534px}
.anim-bullets li{list-style:none;position:relative;padding-left:20px;margin-bottom:7px;
  font-size:13.8px;line-height:1.42;color:#334155}
.anim-bullets li:before{content:"";position:absolute;left:0;top:7px;width:7px;height:7px;
  border-radius:2px;background:var(--accent)}
.anim-bullets li b{color:var(--accent)}

/* assembly SVG stage */
.asm-formula{display:flex;gap:8px;justify-content:center;align-items:center;margin-bottom:10px;flex-wrap:wrap}
.asm-term{padding:6px 12px;border-radius:7px;border:1.5px solid #cbd5e1;background:#fff;
  font-family:Consolas,"Microsoft YaHei",monospace;font-size:15px;font-weight:700;color:#94a3b8;
  transition:all .25s}
.asm-term.on{color:#0f172a;border-color:#2563eb;background:#eff6ff}
.asm-term.now{transform:scale(1.06);border-color:#dc2626;background:#fef2f2;color:#dc2626;
  box-shadow:0 4px 12px rgba(220,38,38,.18)}

/* chrome */
#nav{position:fixed;right:18px;top:12px;display:flex;gap:6px;z-index:20;opacity:.65;transition:opacity .2s}
#nav:hover{opacity:1}
#nav button{background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:6px;
  padding:5px 10px;font-size:12px;cursor:pointer;font-family:inherit}
#nav button:hover{background:#334155}
#prog{position:fixed;left:0;top:0;height:3.5px;background:var(--accent);
  transition:width .25s ease;z-index:20}

@media print{
  html,body{background:#fff;overflow:visible}
  #stage{position:static}
  #deck{transform:none!important;width:297mm;height:167mm}
  .slide{display:block!important;position:relative;page-break-after:always;
    box-shadow:none;width:297mm;height:167mm}
  #nav,#prog{display:none}
}
"""


def md(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return text


def img_uri(path: pathlib.Path) -> str:
    b = path.read_bytes()
    mime = "image/gif" if path.suffix.lower() == ".gif" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(b).decode()


def chrome(page: int, total: int, kicker: str = "") -> str:
    k = f'<div class="kicker">{html.escape(kicker)}</div>' if kicker else ""
    return (
        f'{k}<div class="rule"></div>'
        f'<div class="foot">从 LTI 系统到等效电路 ｜ Vector Fitting × 导纳电路综合 × 算例与 IdEM 调研</div>'
        f'<div class="pageno">{page:02d} / {total}</div>'
    )


def widget_html(kind: str) -> str:
    if kind == "splane":
        return """
        <div class="anim-box" onclick="event.stopPropagation()">
          <div class="anim-bar">
            <button class="anim-btn play" id="sp-play">▶ 自动循环</button>
            <button class="anim-btn active" data-sp="0">① 负实极点</button>
            <button class="anim-btn" data-sp="1">② 轻阻尼共轭对</button>
            <button class="anim-btn" data-sp="2">③ 重阻尼共轭对</button>
            <button class="anim-btn" data-sp="3">④ 右半平面发散!</button>
            <span class="anim-badge" id="sp-badge">提示：也可在左侧 s 平面直接拖动红叉！</span>
          </div>
          <div class="anim-canvas-wrap">
            <canvas id="sp-canvas" width="1136" height="340"></canvas>
          </div>
        </div>
        """
    if kind == "vf_iter":
        return """
        <div class="anim-box" onclick="event.stopPropagation()">
          <div class="anim-bar">
            <button class="anim-btn play" id="vf-play">▶ 播放迭代动画</button>
            <button class="anim-btn active" data-vf="0">Iter 0 初始猜想</button>
            <button class="anim-btn" data-vf="1">Iter 1 首次搬家</button>
            <button class="anim-btn" data-vf="2">Iter 2 锁定极点</button>
            <button class="anim-btn" data-vf="3">Iter 3 收敛确认</button>
            <span class="anim-badge" id="vf-badge">相对 RMS 误差：96.4%</span>
          </div>
          <div class="anim-canvas-wrap">
            <canvas id="vf-canvas" width="1136" height="340"></canvas>
          </div>
        </div>
        """
    if kind == "assembly_884":
        return """
        <div class="anim-box" onclick="event.stopPropagation()">
          <div class="anim-bar">
            <button class="anim-btn play" id="asm-play">▶ 自动逐步拼装</button>
            <button class="anim-btn active" data-asm="0">0. 公式起点</button>
            <button class="anim-btn" data-asm="1">1. 常数 d → R₀</button>
            <button class="anim-btn" data-asm="2">2. 一次 se → C₀</button>
            <button class="anim-btn" data-asm="3">3. 实极点 → RL</button>
            <button class="anim-btn" data-asm="4">4. 共轭对 → RLC</button>
            <button class="anim-btn" data-asm="5">5. 图 5 完整并联</button>
            <span class="anim-badge" id="asm-badge">点击步骤按钮逐条拼装电路</span>
          </div>
          <div class="asm-formula">
            <div class="asm-term on">Y(s) =</div>
            <div class="asm-term" id="asm-t1">d</div>
            <div class="asm-term" id="asm-t2">+ s·e</div>
            <div class="asm-term" id="asm-t3">+ Σ cₘ/(s−aₘ)</div>
            <div class="asm-term" id="asm-t4">+ Σ [c₁/(s−a₁) + c₂/(s−a₂)]</div>
          </div>
          <div class="anim-canvas-wrap">
            <canvas id="asm-canvas" width="1136" height="290"></canvas>
          </div>
        </div>
        """
    return ""


def build_slide(s: dict, page: int, total: int) -> str:
    lay = s["layout"]
    k = s.get("kicker", "")
    if lay == "title":
        return (
            f'<section class="slide dark cover">'
            f'<div class="kicker">{html.escape(k)}</div><div class="bar"></div>'
            f'<h1>{html.escape(s["title"])}</h1>'
            f'<div class="sub">{html.escape(s["sub"])}</div>'
            f'<div class="foot">{html.escape(s.get("foot", ""))}</div></section>'
        )

    if lay == "section":
        return (
            f'<section class="slide dark section">'
            f'<div class="kicker">{html.escape(k)}</div><div class="bar"></div>'
            f'<h1>{html.escape(s["title"])}</h1>'
            f'<div class="sub">{html.escape(s.get("sub", ""))}</div>'
            f'<div class="pageno" style="color:#94a3b8">{page:02d} / {total}</div></section>'
        )

    if lay == "quote":
        sub = "<br>".join(html.escape(x) for x in s.get("sub", "").split("\n"))
        big = html.escape(s["big"]).replace("  ", "&nbsp;&nbsp;")
        return (
            f'<section class="slide">{chrome(page, total, k)}'
            f'<h1 class="small">{html.escape(s["title"])}</h1>'
            f'<div class="big">{big}</div><div class="qsub">{sub}</div></section>'
        )

    if lay == "table":
        t = s["table"]
        head = "".join(f"<th>{html.escape(h)}</th>" for h in t["headers"])
        rows = "".join(
            "<tr>" + "".join(f"<td>{md(c)}</td>" for c in r) + "</tr>"
            for r in t["rows"]
        )
        note = ""
        if s.get("bullets"):
            note = '<ul class="tbl-note">' + "".join(
                f"<li>{md(b)}</li>" for b in s["bullets"]
            ) + "</ul>"
        return (
            f'<section class="slide">{chrome(page, total, k)}'
            f'<h1 class="small">{html.escape(s["title"])}</h1>'
            f'<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'
            f'{note}</section>'
        )

    if lay == "bullets":
        cls = "bullets narrow" if s.get("callout") else "bullets"
        items = "".join(f"<li>{md(b)}</li>" for b in s["bullets"])
        call = ""
        if s.get("callout"):
            lab, body = s["callout"]
            body_html = "<br>".join(html.escape(x) for x in body.split("\n"))
            call = (
                f'<div class="callout"><div class="lab">{html.escape(lab)}</div>'
                f'<p>{body_html}</p></div>'
            )
        return (
            f'<section class="slide">{chrome(page, total, k)}'
            f'<h1 class="small">{html.escape(s["title"])}</h1>'
            f'<ul class="{cls}">{items}</ul>{call}</section>'
        )

    if lay == "image":
        has_b = bool(s.get("bullets"))
        cls = "fig-full has-bullets" if has_b else "fig-full"
        bullet_block = ""
        if has_b:
            items = "".join(f"<li>{md(b)}</li>" for b in s["bullets"])
            bullet_block = f'<ul class="img-bullets">{items}</ul>'
        return (
            f'<section class="slide">{chrome(page, total, k)}'
            f'<h1 class="small">{html.escape(s["title"])}</h1>'
            f'<figure class="{cls}"><img src="{img_uri(PROJ / s["image"])}"></figure>'
            f'{bullet_block}</section>'
        )

    if lay == "image_text":
        items = "".join(f"<li>{md(b)}</li>" for b in s["bullets"])
        return (
            f'<section class="slide">{chrome(page, total, k)}'
            f'<h1 class="small">{html.escape(s["title"])}</h1>'
            f'<figure class="fig-side"><img src="{img_uri(PROJ / s["image"])}"></figure>'
            f'<ul class="bullets side-bullets">{items}</ul></section>'
        )

    if lay == "anim":
        items = "".join(f"<li>{md(b)}</li>" for b in s["bullets"])
        w_html = widget_html(s.get("interactive", ""))
        return (
            f'<section class="slide">{chrome(page, total, k)}'
            f'<h1 class="small">{html.escape(s["title"])}</h1>'
            f'{w_html}'
            f'<ul class="anim-bullets">{items}</ul></section>'
        )

    return f'<section class="slide"><h1>{html.escape(s.get("title", ""))}</h1></section>'


def build_js() -> str:
    vf_json = json.dumps(RES["toy_vf_trace"])
    return f"""
const VF_DATA = {vf_json};
const slides = [...document.querySelectorAll('.slide')];
let cur = 0;

function fit() {{
  const s = Math.min(innerWidth / 1280, innerHeight / 720) * 0.97;
  document.getElementById('deck').style.transform = 'scale(' + s + ')';
}}
function show(n) {{
  cur = Math.max(0, Math.min(slides.length - 1, n));
  slides.forEach((el, k) => el.classList.toggle('on', k === cur));
  document.getElementById('prog').style.width = ((cur + 1) / slides.length * 100) + '%';
  document.getElementById('nav-idx').textContent = (cur + 1) + ' / ' + slides.length;
  // Redraw active canvas widgets
  if (window._drawSP) window._drawSP();
  if (window._drawVF) window._drawVF();
  if (window._drawASM) window._drawASM();
}}
addEventListener('keydown', e => {{
  if (['ArrowRight','ArrowDown',' ','PageDown','Enter'].includes(e.key)) {{ show(cur + 1); e.preventDefault(); }}
  if (['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(e.key)) {{ show(cur - 1); e.preventDefault(); }}
  if (e.key === 'Home') show(0);
  if (e.key === 'End') show(slides.length - 1);
}});
addEventListener('resize', fit);
document.getElementById('btn-prev').onclick = e => {{ e.stopPropagation(); show(cur - 1); }};
document.getElementById('btn-next').onclick = e => {{ e.stopPropagation(); show(cur + 1); }};
document.getElementById('btn-fs').onclick = e => {{
  e.stopPropagation();
  if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(()=>{{}});
  else document.exitFullscreen().catch(()=>{{}});
}};

// ================= WIDGET 1: s-PLANE <-> TIME DOMAIN =================
(function initSPlane() {{
  const cv = document.getElementById('sp-canvas');
  if (!cv) return;
  const ctx = cv.getContext('2d');
  const presets = [
    {{a: -1.6, b: 0.0, col: '#2563eb', msg: '负实极点：稳定 · 单调指数衰减 h(t)=e^(-1.6t)'}},
    {{a: -0.45, b: 5.5, col: '#059669', msg: '轻阻尼共轭对：稳定 · 阻尼振荡 h(t)=e^(-0.45t)cos(5.5t)'}},
    {{a: -1.8, b: 4.0, col: '#7c3aed', msg: '重阻尼共轭对：左移后衰减明显加快'}},
    {{a: 0.55, b: 4.8, col: '#dc2626', msg: '右半平面极点！指数发散爆炸 → 必须 Pole Flipping 翻回左半平面'}},
  ];
  let state = {{a: -1.6, b: 0.0}};
  let target = {{a: -1.6, b: 0.0}};
  let playing = false, presetIdx = 0, timer = null, dragging = false;

  // s-plane box: x in [55, 480], y in [32, 302] -> alpha in [-2.8, 1.5], beta in [-7.5, 7.5]
  const spX = a => 55 + (a - (-2.8)) / (1.5 - (-2.8)) * 425;
  const spY = b => 167 - (b / 7.5) * 130;
  const invX = px => -2.8 + (px - 55) / 425 * 4.3;
  const invY = py => ((167 - py) / 130) * 7.5;

  function draw() {{
    ctx.clearRect(0, 0, cv.width, cv.height);
    const a = state.a, b = state.b;
    const isUnstable = a > 0.02;
    const col = isUnstable ? '#dc2626' : (Math.abs(b) < 0.25 ? '#2563eb' : '#059669');

    // Left panel: s-plane
    const x0 = spX(0);
    ctx.fillStyle = '#ecfdf5'; ctx.fillRect(55, 32, x0 - 55, 270);
    ctx.fillStyle = '#fef2f2'; ctx.fillRect(x0, 32, 480 - x0, 270);
    ctx.strokeStyle = '#cbd5e1'; ctx.lineWidth = 1; ctx.strokeRect(55, 32, 425, 270);
    // Axes
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.moveTo(55, 167); ctx.lineTo(480, 167); ctx.moveTo(x0, 32); ctx.lineTo(x0, 302); ctx.stroke();

    ctx.font = 'bold 13px "Microsoft YaHei"';
    ctx.fillStyle = '#059669'; ctx.fillText('稳定区 Re(s) < 0', 72, 54);
    ctx.fillStyle = '#dc2626'; ctx.fillText('发散区 Re > 0', x0 + 12, 54);
    ctx.fillStyle = '#0f172a'; ctx.fillText('a) 复平面（s 平面，可鼠标拖动红叉）', 55, 22);
    ctx.font = '12px "Microsoft YaHei"'; ctx.fillStyle = '#475569';
    ctx.fillText('Re(s) = α', 425, 184); ctx.fillText('Im(s) = β', x0 + 6, 300);

    // Draw pole(s)
    const px = spX(a), py1 = spY(b), py2 = spY(-b);
    ctx.strokeStyle = col; ctx.lineWidth = 3.2;
    function drawX(x, y) {{
      ctx.beginPath(); ctx.moveTo(x - 9, y - 9); ctx.lineTo(x + 9, y + 9);
      ctx.moveTo(x + 9, y - 9); ctx.lineTo(x - 9, y + 9); ctx.stroke();
    }}
    if (Math.abs(b) < 0.25) {{
      drawX(px, spY(0));
    }} else {{
      ctx.save(); ctx.setLineDash([4,4]); ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.moveTo(px, py1); ctx.lineTo(px, py2); ctx.stroke();
      ctx.restore();
      drawX(px, py1); drawX(px, py2);
    }}
    ctx.font = 'bold 12.5px Consolas'; ctx.fillStyle = col;
    ctx.fillText(Math.abs(b) < 0.25 ? `a = ${{a.toFixed(2)}}` : `a = ${{a.toFixed(2)}} ± j${{Math.abs(b).toFixed(1)}}`, 68, 290);

    // Right panel: time domain x in [560, 1105], y in [32, 302]
    ctx.fillStyle = '#fff'; ctx.fillRect(560, 32, 545, 270);
    ctx.strokeStyle = '#cbd5e1'; ctx.lineWidth = 1; ctx.strokeRect(560, 32, 545, 270);
    ctx.strokeStyle = '#94a3b8'; ctx.beginPath(); ctx.moveTo(560, 167); ctx.lineTo(1105, 167); ctx.stroke();
    ctx.font = 'bold 13px "Microsoft YaHei"'; ctx.fillStyle = '#0f172a';
    ctx.fillText('b) 对应时域脉冲响应 h(t)', 560, 22);

    // Envelope & waveform
    const N = 260, T = 5.0, yScale = 48;
    ctx.save(); ctx.beginPath(); ctx.rect(560, 32, 545, 270); ctx.clip();
    // Envelope dashed
    ctx.strokeStyle = '#94a3b8'; ctx.lineWidth = 1.2; ctx.setLineDash([5, 4]);
    for (const sgn of (Math.abs(b) < 0.25 ? [1] : [1, -1])) {{
      ctx.beginPath();
      for (let i = 0; i <= N; i++) {{
        const t = i / N * T;
        const val = sgn * Math.exp(a * t);
        const x = 560 + i / N * 545, y = 167 - val * yScale;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }}
      ctx.stroke();
    }}
    ctx.setLineDash([]);
    // Waveform
    ctx.strokeStyle = col; ctx.lineWidth = 2.8;
    ctx.beginPath();
    for (let i = 0; i <= N; i++) {{
      const t = i / N * T;
      const val = Math.abs(b) < 0.25 ? Math.exp(a * t) : Math.exp(a * t) * Math.cos(b * t);
      const x = 560 + i / N * 545, y = 167 - val * yScale;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.stroke();
    ctx.restore();

    ctx.font = '12px "Microsoft YaHei"'; ctx.fillStyle = '#475569';
    ctx.fillText('时间 t [ns]', 1040, 322);
  }}
  window._drawSP = draw;

  function animTo(p, msg) {{
    target = {{a: p.a, b: p.b}};
    if (msg) document.getElementById('sp-badge').textContent = msg;
    const step = () => {{
      state.a += (target.a - state.a) * 0.22;
      state.b += (target.b - state.b) * 0.22;
      draw();
      if (Math.hypot(target.a - state.a, target.b - state.b) > 0.01) requestAnimationFrame(step);
      else {{ state.a = target.a; state.b = target.b; draw(); }}
    }};
    requestAnimationFrame(step);
  }}

  document.querySelectorAll('[data-sp]').forEach(btn => {{
    btn.onclick = () => {{
      stopPlay();
      presetIdx = +btn.dataset.sp;
      document.querySelectorAll('[data-sp]').forEach(b => b.classList.toggle('active', b === btn));
      animTo(presets[presetIdx], presets[presetIdx].msg);
    }};
  }});

  function stopPlay() {{
    playing = false; clearInterval(timer);
    const pb = document.getElementById('sp-play');
    if (pb) pb.textContent = '▶ 自动循环';
  }}
  document.getElementById('sp-play').onclick = () => {{
    if (playing) {{ stopPlay(); return; }}
    playing = true;
    document.getElementById('sp-play').textContent = '⏸ 暂停';
    const tick = () => {{
      presetIdx = (presetIdx + 1) % presets.length;
      document.querySelectorAll('[data-sp]').forEach(b => b.classList.toggle('active', +b.dataset.sp === presetIdx));
      animTo(presets[presetIdx], presets[presetIdx].msg);
    }};
    tick();
    timer = setInterval(tick, 2600);
  }};

  // Dragging pole on s-plane!
  function pointerPos(e) {{
    const r = cv.getBoundingClientRect();
    return [(e.clientX - r.left) * cv.width / r.width, (e.clientY - r.top) * cv.height / r.height];
  }}
  cv.addEventListener('pointerdown', e => {{
    const [x, y] = pointerPos(e);
    if (x >= 55 && x <= 480 && y >= 32 && y <= 302) {{
      stopPlay(); dragging = true; cv.setPointerCapture(e.pointerId);
      state.a = Math.max(-2.7, Math.min(1.4, invX(x)));
      state.b = Math.abs(invY(y)) < 0.35 ? 0 : Math.max(-7.2, Math.min(7.2, invY(y)));
      document.getElementById('sp-badge').textContent = state.a > 0 ? '越过虚轴进入右半平面 → 响应发散！' : '左半平面稳定区（拖动改变阻尼与频率）';
      draw();
    }}
  }});
  cv.addEventListener('pointermove', e => {{
    if (!dragging) return;
    const [x, y] = pointerPos(e);
    state.a = Math.max(-2.7, Math.min(1.4, invX(x)));
    state.b = Math.abs(invY(y)) < 0.35 ? 0 : Math.max(-7.2, Math.min(7.2, invY(y)));
    document.getElementById('sp-badge').textContent = state.a > 0 ? '越过虚轴进入右半平面 → 响应发散！' : '左半平面稳定区（拖动改变阻尼与频率）';
    draw();
  }});
  cv.addEventListener('pointerup', () => {{ dragging = false; }});
  draw();
}})();

// ================= WIDGET 2: VF POLE RELOCATION =================
(function initVFIter() {{
  const cv = document.getElementById('vf-canvas');
  if (!cv) return;
  const ctx = cv.getContext('2d');
  const hist = VF_DATA.history.slice(0, 4);
  const f = VF_DATA.f_ghz, trueDb = VF_DATA.true_mag_db;
  const trueRe = [], trueF = [];
  for (let i = 0; i < VF_DATA.true_poles_re.length; i++) {{
    if (VF_DATA.true_poles_im[i] > 0) {{
      trueRe.push(VF_DATA.true_poles_re[i]);
      trueF.push(VF_DATA.true_poles_im[i] / (2 * Math.PI));
    }}
  }}
  function getPoles(h) {{
    const re = [], fq = [];
    for (let i = 0; i < h.poles_re.length; i++) {{
      if (h.poles_im[i] > 0) {{ re.push(h.poles_re[i]); fq.push(h.poles_im[i] / (2 * Math.PI)); }}
    }}
    return {{re, fq}};
  }}

  let idx = 0, prog = 0, fromIdx = 0, playing = false, timer = null;

  function drawState(curRe, curF, curDb, rms, prevRe, prevF, col) {{
    ctx.clearRect(0, 0, cv.width, cv.height);
    // Left panel: s-plane x in [55, 455], y in [32, 300]
    const lx = a => 55 + (a - (-0.62)) / (0.08 - (-0.62)) * 400;
    const ly = fq => 300 - (fq / 4.9) * 268;
    ctx.fillStyle = '#fff'; ctx.fillRect(55, 32, 400, 268);
    ctx.strokeStyle = '#cbd5e1'; ctx.lineWidth = 1; ctx.strokeRect(55, 32, 400, 268);
    // jw axis
    ctx.strokeStyle = '#dc2626'; ctx.setLineDash([4,4]);
    ctx.beginPath(); ctx.moveTo(lx(0), 32); ctx.lineTo(lx(0), 300); ctx.stroke(); ctx.setLineDash([]);
    ctx.font = 'bold 13px "Microsoft YaHei"'; ctx.fillStyle = '#0f172a';
    ctx.fillText('a) s 平面：极点移动轨迹（＋真实 / ●当前）', 55, 22);

    // True poles (+)
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 2.6;
    for (let k = 0; k < trueRe.length; k++) {{
      const x = lx(trueRe[k]), y = ly(trueF[k]);
      ctx.beginPath(); ctx.moveTo(x - 8, y); ctx.lineTo(x + 8, y); ctx.moveTo(x, y - 8); ctx.lineTo(x, y + 8); ctx.stroke();
    }}
    // Arrows from prev
    if (prevRe) {{
      ctx.strokeStyle = '#d97706'; ctx.lineWidth = 1.6; ctx.setLineDash([4,3]);
      for (let k = 0; k < curRe.length; k++) {{
        ctx.beginPath(); ctx.moveTo(lx(prevRe[k]), ly(prevF[k])); ctx.lineTo(lx(curRe[k]), ly(curF[k])); ctx.stroke();
      }}
      ctx.setLineDash([]);
    }}
    // Current poles
    ctx.fillStyle = col;
    for (let k = 0; k < curRe.length; k++) {{
      const x = lx(curRe[k]), y = ly(curF[k]);
      ctx.beginPath(); ctx.arc(x, y, 7.5, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 2; ctx.stroke();
    }}
    ctx.font = '12px "Microsoft YaHei"'; ctx.fillStyle = '#475569';
    ctx.fillText('实部 α（阻尼）', 210, 322);
    ctx.fillText('频率 [GHz]', 62, 48);

    // Right panel: frequency response x in [525, 1105], y in [32, 300]
    const rx = fq => 525 + (fq - 0.05) / (5.0 - 0.05) * 580;
    const ry = db => 300 - ((db - (-38)) / (12 - (-38))) * 268;
    ctx.fillStyle = '#fff'; ctx.fillRect(525, 32, 580, 268);
    ctx.strokeStyle = '#cbd5e1'; ctx.lineWidth = 1; ctx.strokeRect(525, 32, 580, 268);
    ctx.font = 'bold 13px "Microsoft YaHei"'; ctx.fillStyle = '#0f172a';
    ctx.fillText('b) 频域幅度 |H(f)| [dB]：黑线=目标数据，彩线=当前拟合', 525, 22);

    ctx.save(); ctx.beginPath(); ctx.rect(525, 32, 580, 268); ctx.clip();
    // Pole frequency markers
    ctx.strokeStyle = col; ctx.globalAlpha = 0.28; ctx.setLineDash([4,4]); ctx.lineWidth = 1.4;
    for (const pf of curF) {{ ctx.beginPath(); ctx.moveTo(rx(pf), 32); ctx.lineTo(rx(pf), 300); ctx.stroke(); }}
    ctx.setLineDash([]); ctx.globalAlpha = 1;

    // True curve
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 2.2;
    ctx.beginPath();
    for (let i = 0; i < f.length; i++) {{
      if (i === 0) ctx.moveTo(rx(f[i]), ry(trueDb[i])); else ctx.lineTo(rx(f[i]), ry(trueDb[i]));
    }}
    ctx.stroke();

    // Fitted curve
    ctx.strokeStyle = col; ctx.lineWidth = 2.6; ctx.setLineDash([7, 4]);
    ctx.beginPath();
    for (let i = 0; i < f.length; i++) {{
      if (i === 0) ctx.moveTo(rx(f[i]), ry(curDb[i])); else ctx.lineTo(rx(f[i]), ry(curDb[i]));
    }}
    ctx.stroke(); ctx.setLineDash([]);
    ctx.restore();

    ctx.font = '12px "Microsoft YaHei"'; ctx.fillStyle = '#475569';
    ctx.fillText('频率 [GHz]  (0.05 → 5.0 GHz)', 740, 322);
    document.getElementById('vf-badge').textContent = `相对 RMS 误差：${{(rms * 100).toFixed(2)}}%`;
  }}

  const cols = ['#d97706', '#2563eb', '#059669', '#059669'];
  function renderNow() {{
    const p = getPoles(hist[idx]);
    const prev = idx > 0 ? getPoles(hist[idx - 1]) : null;
    drawState(p.re, p.fq, hist[idx].mag_db, hist[idx].rel_rms, prev ? prev.re : null, prev ? prev.fq : null, cols[idx]);
  }}
  window._drawVF = renderNow;

  function goTo(newIdx) {{
    const oldIdx = idx;
    idx = newIdx;
    document.querySelectorAll('[data-vf]').forEach(b => b.classList.toggle('active', +b.dataset.vf === idx));
    const p0 = getPoles(hist[oldIdx]), p1 = getPoles(hist[idx]);
    const db0 = hist[oldIdx].mag_db, db1 = hist[idx].mag_db;
    const r0 = hist[oldIdx].rel_rms, r1 = hist[idx].rel_rms;
    let t = 0;
    const step = () => {{
      t = Math.min(1, t + 0.08);
      const u = t * t * (3 - 2 * t);
      const cr = p0.re.map((v, k) => v + (p1.re[k] - v) * u);
      const cf = p0.fq.map((v, k) => v + (p1.fq[k] - v) * u);
      const cd = db0.map((v, k) => v + (db1[k] - v) * u);
      drawState(cr, cf, cd, r0 + (r1 - r0) * u, p0.re, p0.fq, cols[idx]);
      if (t < 1) requestAnimationFrame(step);
    }};
    requestAnimationFrame(step);
  }}

  document.querySelectorAll('[data-vf]').forEach(btn => {{
    btn.onclick = () => {{ stopPlay(); goTo(+btn.dataset.vf); }};
  }});
  function stopPlay() {{
    playing = false; clearInterval(timer);
    const pb = document.getElementById('vf-play');
    if (pb) pb.textContent = '▶ 播放迭代动画';
  }}
  document.getElementById('vf-play').onclick = () => {{
    if (playing) {{ stopPlay(); return; }}
    playing = true;
    document.getElementById('vf-play').textContent = '⏸ 暂停';
    goTo(0);
    let k = 0;
    timer = setInterval(() => {{
      k = (k + 1) % 4;
      goTo(k);
    }}, 2200);
  }};
  renderNow();
}})();

// ================= WIDGET 3: 884.pdf FIG.5 CIRCUIT ASSEMBLY =================
(function initAssembly() {{
  const cv = document.getElementById('asm-canvas');
  if (!cv) return;
  const ctx = cv.getContext('2d');
  let stage = 0, playing = false, timer = null;
  const msgs = [
    '起点：先搭好母线 A 与 B（导纳相加 = 支路并联）',
    '接入第 1 条支路：常数项 d → 电阻 R₀ = 1/d',
    '接入第 2 条支路：一次项 se → 电容 C₀ = e',
    '接入 M 条串联 RL 支路：实极点 → L = 1/cₖ, R = −aₖ/cₖ（式 10）',
    '接入 (N−M)/2 条四元件 RLC 支路：共轭对 → 式 (13)',
    '拼装完成：局部等效电路（文献图 5，全部支路直接并联）',
  ];

  function drawResV(x, y1, y2, col, lbl) {{
    const ym = (y1 + y2) / 2, h = Math.min((y2 - y1) * 0.5, 48);
    ctx.strokeStyle = col; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.moveTo(x, y1); ctx.lineTo(x, ym - h/2); ctx.moveTo(x, ym + h/2); ctx.lineTo(x, y2); ctx.stroke();
    ctx.fillStyle = '#fff'; ctx.fillRect(x - 11, ym - h/2, 22, h); ctx.strokeRect(x - 11, ym - h/2, 22, h);
    if (lbl) {{ ctx.font = 'bold 13px "Microsoft YaHei"'; ctx.fillStyle = col; ctx.fillText(lbl, x + 18, ym + 4); }}
  }}
  function drawCapV(x, y1, y2, col, lbl) {{
    const ym = (y1 + y2) / 2;
    ctx.strokeStyle = col; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.moveTo(x, y1); ctx.lineTo(x, ym - 6); ctx.moveTo(x, ym + 6); ctx.lineTo(x, y2); ctx.stroke();
    ctx.lineWidth = 3.0;
    ctx.beginPath(); ctx.moveTo(x - 18, ym - 6); ctx.lineTo(x + 18, ym - 6);
    ctx.moveTo(x - 18, ym + 6); ctx.lineTo(x + 18, ym + 6); ctx.stroke();
    if (lbl) {{ ctx.font = 'bold 13px "Microsoft YaHei"'; ctx.fillStyle = col; ctx.fillText(lbl, x + 24, ym + 4); }}
  }}
  function drawIndV(x, y1, y2, col) {{
    const ym = (y1 + y2) / 2, n = 4, r = 7, tot = 2 * r * n, ya = ym - tot/2;
    ctx.strokeStyle = col; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.moveTo(x, y1); ctx.lineTo(x, ya); ctx.moveTo(x, ya + tot); ctx.lineTo(x, y2); ctx.stroke();
    for (let k = 0; k < n; k++) {{
      ctx.beginPath(); ctx.arc(x, ya + (2*k + 1)*r, r, -Math.PI/2, Math.PI/2); ctx.stroke();
    }}
  }}
  function dot(x, y, col, open) {{
    ctx.beginPath(); ctx.arc(x, y, open ? 6 : 4.5, 0, Math.PI*2);
    ctx.fillStyle = open ? '#fff' : col; ctx.fill();
    ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.stroke();
  }}

  function draw() {{
    ctx.clearRect(0, 0, cv.width, cv.height);
    // Formula highlights
    for (let k = 1; k <= 4; k++) {{
      const el = document.getElementById('asm-t' + k);
      if (!el) continue;
      el.classList.toggle('on', stage >= k);
      el.classList.toggle('now', stage === k);
    }}
    document.getElementById('asm-badge').textContent = msgs[stage];

    const yT = 46, yB = 236;
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.moveTo(80, yT); ctx.lineTo(1060, yT); ctx.moveTo(80, yB); ctx.lineTo(1060, yB); ctx.stroke();
    dot(80, yT, '#0f172a', true); dot(80, yB, '#0f172a', true);
    ctx.font = 'bold 16px Consolas'; ctx.fillStyle = '#0f172a';
    ctx.fillText('A', 46, yT + 6); ctx.fillText('B', 46, yB + 6);

    if (stage >= 1) {{
      dot(190, yT, '#2563eb', false); dot(190, yB, '#2563eb', false);
      drawResV(190, yT, yB, '#2563eb', 'R₀ = 1/d');
    }}
    if (stage >= 2) {{
      dot(355, yT, '#059669', false); dot(355, yB, '#059669', false);
      drawCapV(355, yT, yB, '#059669', 'C₀ = e');
    }}
    if (stage >= 3) {{
      const col = '#d97706';
      for (const [bx, lbl] of [[520, 'RL₁'], [625, 'RL_M']]) {{
        dot(bx, yT, col, false); dot(bx, yB, col, false);
        drawResV(bx, yT, 140, col, '');
        drawIndV(bx, 140, yB, col);
        ctx.font = 'bold 13px "Microsoft YaHei"'; ctx.fillStyle = col;
        ctx.fillText(lbl, bx - 14, 262);
      }}
      ctx.font = 'bold 20px sans-serif'; ctx.fillStyle = col; ctx.fillText('···', 562, 146);
    }}
    if (stage >= 4) {{
      const col = '#dc2626';
      for (const [bx, lbl] of [[790, 'RLC₁'], [985, 'RLC_K']]) {{
        dot(bx, yT, col, false); dot(bx, yB, col, false);
        drawResV(bx, yT, 108, col, '');
        drawIndV(bx, 108, 166, col);
        ctx.strokeStyle = col; ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(bx - 34, 166); ctx.lineTo(bx + 34, 166);
        ctx.moveTo(bx - 34, 214); ctx.lineTo(bx + 34, 214);
        ctx.moveTo(bx, 214); ctx.lineTo(bx, yB);
        ctx.stroke();
        drawResV(bx - 34, 166, 214, col, '');
        drawCapV(bx + 34, 166, 214, col, '');
        ctx.font = 'bold 13px "Microsoft YaHei"'; ctx.fillStyle = col;
        ctx.fillText(lbl, bx - 18, 262);
      }}
      ctx.font = 'bold 20px sans-serif'; ctx.fillStyle = col; ctx.fillText('···', 876, 146);
    }}
    if (stage === 5) {{
      ctx.fillStyle = '#ecfdf5'; ctx.strokeStyle = '#059669'; ctx.lineWidth = 1.5;
      ctx.fillRect(280, 262, 580, 26); ctx.strokeRect(280, 262, 580, 26);
      ctx.font = 'bold 12.5px "Microsoft YaHei"'; ctx.fillStyle = '#059669';
      ctx.fillText('完成！把此局部电路填入图 1（3 支路）或图 2（10 支路）即得完整 SPICE 模型', 300, 279);
    }}
  }}
  window._drawASM = draw;

  function setStage(s) {{
    stage = s;
    document.querySelectorAll('[data-asm]').forEach(b => b.classList.toggle('active', +b.dataset.asm === stage));
    draw();
  }}
  document.querySelectorAll('[data-asm]').forEach(btn => {{
    btn.onclick = () => {{ stopPlay(); setStage(+btn.dataset.asm); }};
  }});
  function stopPlay() {{
    playing = false; clearInterval(timer);
    const pb = document.getElementById('asm-play');
    if (pb) pb.textContent = '▶ 自动逐步拼装';
  }}
  document.getElementById('asm-play').onclick = () => {{
    if (playing) {{ stopPlay(); return; }}
    playing = true;
    document.getElementById('asm-play').textContent = '⏸ 暂停';
    setStage(0);
    timer = setInterval(() => {{
      setStage((stage + 1) % 6);
    }}, 1700);
  }};
  draw();
}})();

addEventListener('load', () => {{ fit(); show(0); }});
"""


def main():
    total = len(SLIDES)
    body = "\n".join(build_slide(s, idx + 1, total) for idx, s in enumerate(SLIDES))
    doc = (
        "<!doctype html>\n<html lang='zh-CN'><head><meta charset='utf-8'>\n"
        "<title>从 LTI 系统到等效电路：Vector Fitting 原理、电路综合与算例分享</title>\n"
        f"<style>{CSS}</style></head>\n<body>\n"
        "<div id='prog'></div>\n"
        "<div id='stage'><div id='deck'>\n"
        f"{body}\n"
        "</div></div>\n"
        "<div id='nav'>"
        "<button id='btn-prev'>◀ 上一页</button>"
        "<button id='nav-idx' style='cursor:default'>1 / " + str(total) + "</button>"
        "<button id='btn-next'>下一页 ▶</button>"
        "<button id='btn-fs'>⛶ 全屏</button>"
        "</div>\n"
        f"<script>{build_js()}</script>\n</body></html>\n"
    )
    out = PROJ / "slides" / "s2p-vector-fitting.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size / 1e6:.2f} MB, {total} slides)")


if __name__ == "__main__":
    main()
