"""
render_html.py -- the same deck as one self-contained HTML file.

Everything (CSS, JS, images as base64 data URIs) lives in the single .html so it
opens by double-click on any machine, offline, and prints to PDF one slide per
page.  Navigation: <- -> space, Home/End, click.
"""
from __future__ import annotations

import base64
import html
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))

from slides_content import SLIDES  # noqa: E402

CSS = """
:root{
  --ink:#1f2937; --muted:#6b7280; --accent:#b91c1c; --paper:#f9fafb;
  --rule:#e5e7eb; --slate:#475569; --blue:#1d4ed8;
  --w:1280px; --h:720px;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#0d1117;font-family:"Microsoft YaHei","PingFang SC",
  "Hiragino Sans GB","Source Han Sans SC",system-ui,sans-serif;color:var(--ink)}
#stage{position:fixed;inset:0;display:flex;align-items:center;justify-content:center}
#deck{width:var(--w);height:var(--h);position:relative;transform-origin:center center}
.slide{position:absolute;inset:0;background:#fff;display:none;overflow:hidden;
  padding:0 60px;box-shadow:0 24px 80px rgba(0,0,0,.55)}
.slide.on{display:block}
.kicker{position:absolute;top:30px;left:60px;font-size:11px;font-weight:700;
  letter-spacing:.14em;color:var(--muted);text-transform:uppercase}
h1{position:absolute;top:52px;left:60px;right:60px;font-size:34px;line-height:1.16;
  font-weight:800;letter-spacing:-.01em}
h1.small{font-size:29px}
.bullets{position:absolute;top:146px;left:60px;right:60px}
.bullets.narrow{right:430px}
.bullets li{list-style:none;position:relative;padding-left:26px;margin-bottom:20px;
  font-size:19px;line-height:1.52}
.bullets li:before{content:"";position:absolute;left:0;top:12px;width:9px;height:9px;
  background:var(--accent)}
.bullets li b{color:var(--accent)}
code{font-family:Consolas,"Cascadia Mono",monospace;font-size:.92em;color:var(--slate);
  background:#f1f5f9;padding:1px 4px;border-radius:3px}
.callout{position:absolute;right:60px;top:150px;width:330px;background:var(--paper);
  border-left:3px solid var(--accent);padding:16px 18px}
.callout .lab{color:var(--accent);font-weight:700;font-size:12px;letter-spacing:.06em;
  margin-bottom:9px}
.callout p{font-size:14px;line-height:1.5;color:#374151}
.rule{position:absolute;left:60px;right:60px;bottom:44px;height:1px;background:var(--rule)}
.foot{position:absolute;left:60px;bottom:22px;font-size:10.5px;color:var(--muted)}
.pageno{position:absolute;right:60px;bottom:22px;font-size:10.5px;color:var(--muted);
  font-variant-numeric:tabular-nums}

/* cover + section */
.dark{background:#111827;color:#fff}
.dark .kicker{color:#9ca3af}
.dark h1{color:#fff}
.bar{position:absolute;left:60px;width:88px;height:4px;background:var(--accent)}
.cover h1{top:250px;font-size:58px;line-height:1.06;right:160px}
.cover .bar{top:206px}
.cover .sub{position:absolute;top:380px;left:60px;right:160px;font-size:20px;
  color:#d1d5db;line-height:1.5}
.cover .foot{color:#9ca3af;bottom:48px}
.section h1{top:300px;font-size:44px}
.section .bar{top:255px}
.section .sub{position:absolute;top:410px;left:60px;right:200px;font-size:16px;
  color:#d1d5db;line-height:1.6}

/* media */
figure{position:absolute;left:60px;right:60px;text-align:center}
figure img{max-width:100%;max-height:100%;display:block;margin:0 auto}
.fig-full{top:128px;height:400px}
.fig-full.has-bullets{height:352px}
.fig-side{left:56px;right:auto;top:138px;width:650px;height:380px}
.caption{position:absolute;left:60px;right:60px;font-size:12px;color:var(--muted);
  line-height:1.55}
.side-caption{position:absolute;left:56px;width:650px;font-size:11px;color:var(--muted);
  line-height:1.55}
.side-bullets{left:auto;right:56px;top:142px;width:470px}
.side-bullets li{font-size:15.5px;margin-bottom:15px;line-height:1.5}

/* table */
table{position:absolute;left:60px;right:60px;top:150px;border-collapse:collapse;
  font-size:14px}
th{background:#111827;color:#fff;text-align:left;padding:11px 13px;font-weight:700;
  font-size:13.5px}
td{padding:10px 13px;border-bottom:1px solid var(--rule);vertical-align:top}
tr:nth-child(odd) td{background:var(--paper)}
td b{color:var(--accent)}
.tbl-note{position:absolute;left:60px;right:60px;bottom:70px;font-size:12px;
  color:var(--muted);line-height:1.6}
.tbl-note li{list-style:none;padding-left:20px;position:relative;margin-top:4px}
.tbl-note li:before{content:"";position:absolute;left:0;top:8px;width:7px;height:7px;
  background:var(--accent)}

/* quote */
.big{position:absolute;left:60px;right:60px;top:250px;text-align:center;font-size:34px;
  font-weight:800;color:var(--accent);letter-spacing:-.01em;line-height:1.3}
.qsub{position:absolute;left:80px;right:80px;top:390px;text-align:center;font-size:16px;
  color:var(--muted);line-height:1.7}

/* chrome */
#hint{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);color:#6b7280;
  font-size:12px;letter-spacing:.06em;transition:opacity .4s}
#prog{position:fixed;left:0;top:0;height:3px;background:var(--accent);
  transition:width .25s ease;z-index:9}

@media print{
  html,body{background:#fff}
  #stage{position:static}
  #deck{transform:none!important;width:297mm;height:167mm}
  .slide{display:block!important;position:relative;page-break-after:always;
    box-shadow:none;width:297mm;height:167mm}
  #hint,#prog{display:none}
}
"""

JS = """
const slides=[...document.querySelectorAll('.slide')];
let i=0;
function fit(){
  const s=Math.min(innerWidth/1280, innerHeight/720)*0.96;
  document.getElementById('deck').style.transform='scale('+s+')';
}
function show(n){
  i=Math.max(0,Math.min(slides.length-1,n));
  slides.forEach((s,k)=>s.classList.toggle('on',k===i));
  document.getElementById('prog').style.width=((i+1)/slides.length*100)+'%';
}
addEventListener('keydown',e=>{
  if(['ArrowRight','ArrowDown',' ','PageDown','Enter'].includes(e.key)){show(i+1);e.preventDefault();}
  if(['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(e.key)){show(i-1);e.preventDefault();}
  if(e.key==='Home')show(0);
  if(e.key==='End')show(slides.length-1);
});
addEventListener('resize',fit);
addEventListener('click',e=>{show(e.clientX<innerWidth*0.25?i-1:i+1);});
addEventListener('load',()=>{fit();show(0);
  setTimeout(()=>{const h=document.getElementById('hint');if(h)h.style.opacity=0;},2600);});
"""


def md(text: str) -> str:
    """**bold** -> <b>, `code` -> <code>."""
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return text


def img_uri(path: pathlib.Path) -> str:
    b = path.read_bytes()
    return "data:image/png;base64," + base64.b64encode(b).decode()


def chrome(page, total, kicker=""):
    k = f'<div class="kicker">{html.escape(kicker)}</div>' if kicker else ""
    return (f'{k}<div class="rule"></div>'
            f'<div class="foot">s2p → 等效电路 ｜ Vector Fitting 与 IdEM</div>'
            f'<div class="pageno">{page:02d} / {total}</div>')


def build_slide(s, page, total):
    lay = s["layout"]
    k = s.get("kicker", "")
    if lay == "title":
        return (f'<section class="slide dark cover">'
                f'<div class="kicker">{html.escape(k)}</div><div class="bar"></div>'
                f'<h1>{html.escape(s["title"])}</h1>'
                f'<div class="sub">{html.escape(s["sub"])}</div>'
                f'<div class="foot">{html.escape(s.get("foot",""))}</div></section>')

    if lay == "section":
        return (f'<section class="slide dark section">'
                f'<div class="kicker">{html.escape(k)}</div><div class="bar"></div>'
                f'<h1>{html.escape(s["title"])}</h1>'
                f'<div class="sub">{html.escape(s.get("sub",""))}</div>'
                f'<div class="pageno" style="color:#6b7280">{page:02d} / {total}</div></section>')

    if lay == "quote":
        sub = "<br>".join(html.escape(x) for x in s.get("sub", "").split("\n"))
        big = html.escape(s["big"]).replace("  ", "&nbsp;&nbsp;")
        return (f'<section class="slide">{chrome(page,total,k)}'
                f'<h1 class="small">{html.escape(s["title"])}</h1>'
                f'<div class="big">{big}</div><div class="qsub">{sub}</div></section>')

    if lay == "table":
        t = s["table"]
        head = "".join(f"<th>{html.escape(h)}</th>" for h in t["headers"])
        rows = "".join("<tr>" + "".join(f"<td>{md(c)}</td>" for c in r) + "</tr>"
                       for r in t["rows"])
        note = ""
        if s.get("bullets"):
            note = '<ul class="tbl-note">' + "".join(
                f"<li>{md(b)}</li>" for b in s["bullets"]) + "</ul>"
        return (f'<section class="slide">{chrome(page,total,k)}'
                f'<h1 class="small">{html.escape(s["title"])}</h1>'
                f'<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'
                f'{note}</section>')

    if lay == "bullets":
        cls = "bullets narrow" if s.get("callout") else "bullets"
        items = "".join(f"<li>{md(b)}</li>" for b in s["bullets"])
        call = ""
        if s.get("callout"):
            lab, body = s["callout"]
            body = "<br>".join(html.escape(x) for x in body.split("\n"))
            call = (f'<div class="callout"><div class="lab">{html.escape(lab)}</div>'
                    f'<p>{body}</p></div>')
        return (f'<section class="slide">{chrome(page,total,k)}'
                f'<h1>{html.escape(s["title"])}</h1>'
                f'<ul class="{cls}">{items}</ul>{call}</section>')

    if lay == "image":
        has_b = bool(s.get("bullets"))
        cls = "fig-full has-bullets" if has_b else "fig-full"
        caption = ""
        if s.get("caption"):
            top = "506px" if has_b else "536px"
            caption = (f'<div class="caption" style="top:{top}">'
                       f'{html.escape(s["caption"])}</div>')
        bullet_block = ""
        if has_b:
            items = "".join(f"<li>{md(b)}</li>" for b in s["bullets"])
            bullet_block = (f'<ul class="bullets" style="top:582px;font-size:13px">'
                            f'{items}</ul>')
        return (f'<section class="slide">{chrome(page,total,k)}'
                f'<h1 class="small">{html.escape(s["title"])}</h1>'
                f'<figure class="{cls}"><img src="{img_uri(PROJ / s["image"])}"></figure>'
                f'{caption}{bullet_block}</section>')

    if lay == "image_text":
        items = "".join(f"<li>{md(b)}</li>" for b in s["bullets"])
        cap = ""
        if s.get("caption"):
            cap = (f'<div class="side-caption" style="top:492px">'
                   f'{html.escape(s["caption"])}</div>')
        return (f'<section class="slide">{chrome(page,total,k)}'
                f'<h1 class="small">{html.escape(s["title"])}</h1>'
                f'<figure class="fig-side"><img src="{img_uri(PROJ / s["image"])}"></figure>'
                f'{cap}'
                f'<ul class="bullets side-bullets">{items}</ul></section>')

    return f'<section class="slide"><h1>{html.escape(s.get("title",""))}</h1></section>'


def main():
    total = len(SLIDES)
    body = "\n".join(build_slide(s, i, total) for i, s in enumerate(SLIDES, start=1))
    doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>把一个 s2p 变成电路 · Vector Fitting 与 IdEM</title>
<style>{CSS}</style></head>
<body>
<div id="prog"></div>
<div id="stage"><div id="deck">{body}</div></div>
<div id="hint">← → 翻页 ｜ 点击左右半屏 ｜ Home / End</div>
<script>{JS}</script>
</body></html>"""
    out = PROJ / "slides" / "s2p-vector-fitting.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    print(f"wrote {out}  ({out.stat().st_size/1e6:.1f} MB, {total} slides)")


if __name__ == "__main__":
    main()
