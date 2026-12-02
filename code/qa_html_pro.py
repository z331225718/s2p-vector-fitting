from __future__ import annotations

import json
import pathlib
import sys
import time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = ROOT / 'slides' / 's2p-vector-fitting-pro.html'
OUT = ROOT / 'out' / 'html_pro_qa'
OUT.mkdir(parents=True, exist_ok=True)
FORBIDDEN = ['零基础', '基础', '入门', '教学', '培训', '课程', '同学', '避坑', '杀手锏', '黑箱', '记牢', '实战', '大考', '884.pdf']
CRITICAL = [1, 3, 5, 6, 9, 10, 11, 17, 27, 30, 32, 37, 38, 39, 40, 41, 42]

OVERFLOW_JS = r'''
() => {
  const slide = document.querySelector('.slide.on');
  if (!slide) return {error:'no active slide'};
  const sr = slide.getBoundingClientRect();
  const bad = [];
  for (const el of slide.querySelectorAll('*')) {
    if (el.closest('svg') || el.closest('.decor') || el.closest('.blueprint')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const out = r.left < sr.left - 3 || r.right > sr.right + 3 || r.top < sr.top - 3 || r.bottom > sr.bottom + 3;
    const clipped = (el.scrollHeight > el.clientHeight + 4 || el.scrollWidth > el.clientWidth + 4) && !['visible','clip'].includes(cs.overflow);
    if (out || clipped) bad.push({tag:el.tagName, cls:el.className, id:el.id, out, clipped, rect:[r.left-sr.left,r.top-sr.top,r.width,r.height], text:(el.innerText||'').slice(0,140)});
  }
  return {bad, scroll:[slide.scrollWidth,slide.scrollHeight], client:[slide.clientWidth,slide.clientHeight]};
}
'''

def active_text(page):
    return page.locator('.slide.on').inner_text()

def goto(page, index):
    page.evaluate('(i) => window.goToSlide(i)', index)
    page.wait_for_timeout(520)

def main():
    report = {'html': str(HTML), 'size': HTML.stat().st_size, 'slides': [], 'errors': [], 'interactions': {}, 'requests': []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1600, 'height': 900}, device_scale_factor=1)
        page.on('pageerror', lambda exc: report['errors'].append(str(exc)))
        page.on('console', lambda msg: report['errors'].append('console '+msg.type+': '+msg.text) if msg.type == 'error' else None)
        page.on('request', lambda req: report['requests'].append(req.url) if req.url.startswith(('http://','https://')) else None)
        page.goto(HTML.as_uri(), wait_until='networkidle')
        page.wait_for_timeout(700)
        count = page.locator('.slide').count()
        report['slide_count'] = count
        assert count == 42, f'expected 42 slides, got {count}'
        report['title'] = page.title()
        report['image_sources'] = page.eval_on_selector_all('img', '(els)=>els.map(e=>e.src.slice(0,30))')
        for i in range(count):
            goto(page, i)
            text = active_text(page)
            overflow = page.evaluate(OVERFLOW_JS)
            hits = [w for w in FORBIDDEN if w in text]
            markdown = []
            if '`' in text: markdown.append('backtick')
            if '**' in text: markdown.append('double-star')
            row = {'page':i+1,'forbidden':hits,'markdown':markdown,'overflow':overflow}
            report['slides'].append(row)
            page.screenshot(path=str(OUT / f'slide{i+1:02d}.png'))
        goto(page, 5)
        page.locator('[data-sp="3"]').click()
        page.wait_for_timeout(800)
        report['interactions']['sp_unstable'] = page.locator('#sp-badge').inner_text()
        page.locator('[data-sp="1"]').click()
        page.wait_for_timeout(400)
        before = page.locator('#sp-readout').inner_text()
        box = page.locator('#sp-canvas').bounding_box()
        page.mouse.move(box['x']+box['width']*0.26, box['y']+box['height']*0.38)
        page.mouse.down()
        page.mouse.move(box['x']+box['width']*0.19, box['y']+box['height']*0.24, steps=12)
        page.mouse.up()
        page.wait_for_timeout(250)
        report['interactions']['sp_drag_changed'] = before != page.locator('#sp-readout').inner_text()
        page.locator('#sp-play').click()
        page.wait_for_timeout(400)
        page.locator('#sp-play').click()
        page.screenshot(path=str(OUT / 'interaction_06_splane.png'))
        goto(page, 9)
        vf_badges = []
        for k in [0,1,2,3]:
            page.locator(f'[data-vf="{k}"]').click()
            page.wait_for_timeout(1150)
            vf_badges.append(page.locator('#vf-badge').inner_text())
            if k in [0,2]: page.screenshot(path=str(OUT / f'interaction_10_iter{k}.png'))
        report['interactions']['vf_badges'] = vf_badges
        page.locator('#vf-prev').click()
        page.wait_for_timeout(150)
        page.locator('#vf-next').click()
        page.locator('#vf-play').click()
        page.wait_for_timeout(350)
        page.locator('#vf-play').click()
        goto(page, 16)
        for k in [1,2,3,4]:
            page.locator(f'[data-asm="{k}"]').click()
            page.wait_for_timeout(1000)
        report['interactions']['asm_badge'] = page.locator('#asm-badge').inner_text()
        report['interactions']['asm_formula_classes'] = page.eval_on_selector_all('#asm-t1,#asm-t2,#asm-t3,#asm-t4','(els)=>els.map(e=>e.className)')
        page.screenshot(path=str(OUT / 'interaction_17_assembly.png'))
        page.evaluate('document.activeElement && document.activeElement.blur()')
        page.keyboard.press('End')
        page.wait_for_timeout(450)
        report['interactions']['end_page'] = page.locator('.slide.on').get_attribute('data-page')
        page.keyboard.press('Home')
        page.wait_for_timeout(450)
        page.keyboard.press('ArrowRight')
        page.wait_for_timeout(350)
        page.keyboard.press('Space')
        page.wait_for_timeout(350)
        report['interactions']['keyboard_page'] = page.locator('.slide.on').get_attribute('data-page')
        page.keyboard.press('g')
        page.wait_for_timeout(450)
        report['interactions']['overview_visible'] = page.locator('#overview').is_visible() if page.locator('#overview').count() else False
        page.screenshot(path=str(OUT / 'overview.png'))
        page.locator('.thumb[data-goto="16"]').click()
        page.wait_for_timeout(450)
        report['interactions']['overview_jump'] = page.evaluate('window.deckState.current')
        report['interactions']['overview_closed_after_jump'] = not page.locator('#overview').is_visible()
        page.evaluate('document.activeElement && document.activeElement.blur()')
        page.keyboard.press('f')
        page.wait_for_timeout(350)
        report['interactions']['fullscreen_enter'] = page.evaluate('Boolean(document.fullscreenElement)')
        page.keyboard.press('f')
        page.wait_for_timeout(250)
        goto(page, 23)
        page.locator('#slide-24 [data-netlist="admittance"]').click()
        page.wait_for_timeout(250)
        report['interactions']['dialog_open'] = page.locator('#netlist-dialog').is_visible()
        report['interactions']['dialog_code_ok'] = '.subckt cap_vf884' in page.locator('#dialog-code').inner_text()
        page.screenshot(path=str(OUT / 'netlist_dialog.png'))
        page.locator('#dialog-close').click()
        page.emulate_media(media='print')
        report['interactions']['print_visible_slides'] = page.eval_on_selector_all('#deck > .slide', '(els)=>els.filter(e=>getComputedStyle(e).visibility==="visible").length')
        page.pdf(path=str(OUT / 'print_test.pdf'), print_background=True, prefer_css_page_size=True)
        page.emulate_media(media='screen')
        report['external_requests'] = sorted(set(report['requests']))
        report['forbidden_total'] = sum(len(s['forbidden']) for s in report['slides'])
        report['markdown_total'] = sum(len(s['markdown']) for s in report['slides'])
        report['overflow_pages'] = [s['page'] for s in report['slides'] if s['overflow'].get('bad')]
        report['critical'] = CRITICAL
        browser.close()
    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['slide_count','size','forbidden_total','markdown_total','overflow_pages','errors','external_requests','interactions']}, ensure_ascii=False, indent=2))
    if report['forbidden_total'] or report['markdown_total'] or report['errors'] or report['external_requests'] or report['overflow_pages']:
        return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())