"""Step 1: expand the canvas .dc.html boards into static markup.
Writes tools/v5-build/<Board>.json = {css, html, links:[[text,href]]}."""
import sys, re, os, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, 'v5-src'), os.path.join(HERE, 'v5-build')
os.makedirs(OUT, exist_ok=True)
JS = open(os.path.join(HERE, 'expand_v5.js')).read()
boards = sys.argv[1:] or [f[:-8] for f in os.listdir(SRC) if f.endswith('.dc.html')]
with sync_playwright() as p:
    b = p.chromium.launch()
    for name in boards:
        html = open(os.path.join(SRC, name + '.dc.html')).read().replace('<script src="./support.js"></script>', '')
        tmp = os.path.join(OUT, name + '.tmp.html'); open(tmp, 'w').write(html)
        w = 390 if name.startswith('Mobile') else 1440
        pg = b.new_page(viewport={'width': w, 'height': 900})
        pg.goto('file://' + tmp); pg.wait_for_timeout(300)
        r = pg.evaluate(JS)
        json.dump(r, open(os.path.join(OUT, name + '.json'), 'w'), indent=1)
        os.remove(tmp); pg.close()
        print(name, len(r['html']), 'links', len(r['links']))
    b.close()
