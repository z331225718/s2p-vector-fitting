from __future__ import annotations
import json
import pathlib
import re
import sys
from lxml import html

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'code'))
from slides_content_v2 import SLIDES

NUM = re.compile(r'(?<![A-Za-z_])\d+(?:,\d{3})*(?:\.\d+)?')
SKIP = {'image', 'interactive', 'layout'}

def strings(value, key=''):
    if key in SKIP:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        out = []
        for k, v in value.items(): out.extend(strings(v, k))
        return out
    if isinstance(value, (list, tuple)):
        out = []
        for v in value: out.extend(strings(v, key))
        return out
    return []

def main():
    target = ROOT / 'slides' / 's2p-vector-fitting-pro.html'
    doc = html.fromstring(target.read_text(encoding='utf-8'))
    sections = doc.xpath('//section[contains(concat(" ",normalize-space(@class)," ")," slide ")]')
    assert len(sections) == len(SLIDES), len(sections)
    rows = []
    for i, (source, section) in enumerate(zip(SLIDES, sections), 1):
        expected = ' '.join(strings(source))
        actual = section.text_content()
        tokens = NUM.findall(expected)
        missing = sorted({n for n in tokens if n not in actual})
        rows.append({'page':i,'expected_numbers':len(tokens),'missing':missing})
    images = doc.xpath('//img')
    bad_images = [im.get('src','')[:80] for im in images if not im.get('src','').startswith('data:image/')]
    urls = doc.xpath('//script[@src]/@src | //link[@href]/@href')
    external = [u for u in urls if u.startswith(('http:','https:','//'))]
    report = {'pages':rows,'missing_pages':[r['page'] for r in rows if r['missing']], 'images':len(images),'bad_images':bad_images,'external':external}
    out = ROOT / 'out' / 'html_pro_qa' / 'content_audit.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 2 if bad_images or external else 0

if __name__ == '__main__':
    sys.exit(main())