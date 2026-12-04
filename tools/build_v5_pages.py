"""Build the v5 launch pages (homepage, China, Nepal, Sri Lanka) from the
approved canvas boards.

  python3 tools/expand_v5.py        # step 1: boards -> tools/v5-build/*.json
  python3 tools/build_v5_pages.py   # step 2: -> index.html, china/, nepal/, sri-lanka/

Each page carries the desktop board (1440px design) and the phone board
(390px design). CSS shows one or the other at BREAK px, and a few lines of
JS scale the chosen layout to the screen width with CSS zoom.
Board sources live in tools/v5-src (copied from the canvas, 3 Dec 2026).
"""
import json, os, re, html
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
B = os.path.join(HERE, 'v5-build')
IMGMAP = json.load(open(os.path.join(HERE, 'v5-src', 'imgmap.json')))
REWRITE = open(os.path.join(HERE, 'rewrite_v5.js')).read()
PLACEHOLDERS = ['amandayan-lijiang.jpg']  # photo to come from Aman's media kit
DESK_SCALE = 0.8   # desktop boards looked too large at 1:1 next to the old pages (Kristin, 4 Dec)
BREAK = 800          # px: below this the phone layout shows
SITE = 'https://outposttravel.co'

PAGES = [
    dict(out='tools/v5-build/home-v5-preview.html', desk='HomeV5', mob='MobileHomeV5', dest=None, url='/', keep_head=True),
    dict(out='china/index.html', desk='MainV5', mob='MobileV5', dest='China', url='/china/',
         title='Private Journeys in China | Outpost Travel',
         desc='Private, tailor-made journeys in China beyond the big cities: Yunnan, Sichuan, Guangxi, Ningxia and Beijing, planned from Singapore by Outpost Travel.'),
    dict(out='nepal/index.html', desk='NepalPossibilities', mob='MobileNepalPossibilities', dest='Nepal', url='/nepal/',
         title='Private Travel in Nepal | Outpost Travel',
         desc='Private, tailor-made travel in Nepal: the Kathmandu Valley, Pokhara and the Annapurnas, Chitwan and an Everest mountain flight, planned from Singapore by Outpost Travel.'),
    dict(out='sri-lanka/index.html', desk='SriLankaPossibilities', mob='MobileSriLankaPossibilities', dest='Sri Lanka', url='/sri-lanka/',
         title='Private Travel in Sri Lanka | Outpost Travel',
         desc='Private, tailor-made travel in Sri Lanka: Sigiriya and the ancient cities, Kandy, tea country around Ella, leopards in Yala and Galle Fort, planned from Singapore by Outpost Travel.'),
]


def blocks(css):
    """Split CSS into top-level (prelude, body) pairs, keeping nesting intact."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find('{', i)
        if j < 0: break
        depth, k = 1, j + 1
        while depth and k < n:
            depth += {'{': 1, '}': -1}.get(css[k], 0); k += 1
        out.append((css[i:j].strip(), css[j + 1:k - 1]))
        i = k
    return out


def scope(css, s, sfx):
    """Prefix every selector with scope s; rename keyframes with suffix sfx."""
    names = re.findall(r'@keyframes\s+([\w-]+)', css)
    for nm in names:
        css = re.sub(r'\b%s\b' % re.escape(nm), nm + sfx, css)
    res = []
    for pre, body in blocks(css):
        if pre.startswith('@media') or pre.startswith('@supports'):
            res.append('%s{%s}' % (pre, scope(body, s, '')))
        elif pre.startswith('@'):
            res.append('%s{%s}' % (pre, body))
        else:
            sels = []
            for sel in pre.split(','):
                sel = sel.strip()
                if sel in ('body', 'html', ':root'): sels.append(s)
                else: sels.append('%s %s' % (s, sel))
            res.append('%s{%s}' % (','.join(sels), body.strip()))
    return '\n'.join(res)


SHELL_CSS = """
*,*::before,*::after{box-sizing:border-box}
html,body{margin:0;background:#FFFFFF}
body{overflow-x:hidden;-webkit-text-size-adjust:100%}
.v-desk,.v-mob{width:100%}
.v-desk .frame,.v-mob .frame{margin:0 auto;overflow:hidden}
.v-desk img,.v-mob img{max-width:none}
.v-desk .col{max-width:1440px;margin-left:auto;margin-right:auto;box-sizing:border-box}
@media (max-width:%(m)spx){.v-desk{display:none}}
@media (min-width:%(b)spx){.v-mob{display:none}}
.js-menu{cursor:pointer}
#site-menu{position:fixed;inset:0;z-index:100;background:#2E2A28;color:#F1ECE4;display:none;flex-direction:column;padding:20px 24px 40px;font-family:'Libre Franklin',system-ui,sans-serif}
#site-menu.open{display:flex}
#site-menu .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:48px}
#site-menu .brand{font-family:Newsreader,Georgia,serif;font-size:22px;font-weight:500;color:#F1ECE4;text-decoration:none}
#site-menu button{background:none;border:0;color:#F1ECE4;min-width:44px;min-height:44px;padding:10px;cursor:pointer}
#site-menu nav a{display:block;font-family:Newsreader,Georgia,serif;font-size:40px;line-height:1.1;padding:10px 0;color:#F1ECE4;text-decoration:none}
#site-menu .ctas{margin-top:auto;display:flex;flex-direction:column;gap:12px}
#site-menu .ctas a{display:flex;align-items:center;justify-content:center;height:56px;font-size:14px;font-weight:500;letter-spacing:.14em;text-transform:uppercase;text-decoration:none;border-radius:2px}
""".replace('%(m)s', str(BREAK - 1)).replace('%(b)s', str(BREAK))

FIT_JS = """
(function(){
  function fit(){
    var w=document.documentElement.clientWidth, desk=w>=%d;
    var f=document.querySelector(desk?'.v-desk .frame':'.v-mob .frame');
    if(!f)return;
    // Desktop: design is 1440px wide shown at SCALE (0.8) of its canvas size, never bigger;
    // the frame widens to fill the window so photos and bands run edge to edge.
    if(desk){var z=Math.min(w/1440,1)*%s; f.style.zoom=z; f.style.width=Math.ceil(w/z)+'px';}
    else f.style.zoom=Math.min(w/390,1.6);
  }
  fit(); addEventListener('resize',fit); addEventListener('orientationchange',fit);
  var m=document.getElementById('site-menu');
  function set(o){m.classList.toggle('open',o);document.querySelectorAll('.js-menu').forEach(function(b){b.setAttribute('aria-expanded',o)});document.documentElement.style.overflow=o?'hidden':'';}
  document.querySelectorAll('.js-menu').forEach(function(b){b.addEventListener('click',function(){set(true)})});
  m.querySelector('.close').addEventListener('click',function(){set(false)});
  m.querySelectorAll('nav a').forEach(function(a){a.addEventListener('click',function(){set(false)})});
  addEventListener('keydown',function(e){if(e.key==='Escape')set(false)});
})();
""" % (BREAK, DESK_SCALE)


def menu(dest):
    sp = '/start-planning.html' + ('?type=trip&dest=' + dest.replace(' ', '%20') if dest else '')
    return f"""<div id="site-menu" role="dialog" aria-modal="true" aria-label="Menu">
  <div class="top"><a class="brand" href="/">Outpost Travel</a><button class="close" aria-label="Close menu"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button></div>
  <nav><a href="/#where-we-go">Destinations</a><a href="/china/">China</a><a href="/journal/">Journal</a><a href="/about.html">About</a><a href="/faq.html">FAQ</a></nav>
  <div class="ctas"><a href="{html.escape(sp)}" style="background:#B4532A;color:#FFFFFF">Start planning</a><a href="https://wa.me/6597514830" target="_blank" rel="noopener" style="border:1px solid rgba(241,236,228,.7);color:#F1ECE4">WhatsApp us</a></div>
</div>"""


FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400;1,6..72,500&amp;family=Libre+Franklin:wght@300;400;500&amp;display=swap">')


def old_home_head():
    """Meta, OG and JSON-LD from the previous homepage (saved before the first build)."""
    src = os.path.join(HERE, 'v5-src', 'old-index-head.html')
    if not os.path.exists(src):
        old = open(os.path.join(REPO, 'index.html')).read()
        head = old[old.find('<head>') + 6: old.find('</head>')]
        open(src, 'w').write(head)
    head = open(src).read()
    head = re.sub(r'<style>.*?</style>', '', head, flags=re.S)
    head = re.sub(r'\s*<link[^>]*fonts\.g[^>]*>', '', head)
    head = head.replace('href="favicon.svg"', 'href="/favicon.svg"')
    return '\n'.join(l for l in head.splitlines() if l.strip())


def page_head(p, hero):
    if p.get('keep_head'):
        return old_home_head()
    t, d, u = html.escape(p['title']), html.escape(p['desc']), SITE + p['url']
    img = SITE + hero
    ld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": u + "#webpage", "url": u, "name": p['title'], "description": p['desc'],
         "about": {"@type": "Country", "name": p['dest']}, "primaryImageOfPage": img,
         "isPartOf": {"@type": "WebSite", "url": SITE + "/", "name": "Outpost Travel"},
         "publisher": {"@id": SITE + "/#organization"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": p['dest'], "item": u}]}]}, indent=1).replace('<', '\\u003c')
    return f"""<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Outpost Travel">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{img}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script type="application/ld+json">{ld}</script>"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        for p in PAGES:
            parts = {}
            for key, w in (('desk', 1440), ('mob', 390)):
                d = json.load(open(os.path.join(B, p[key] + '.json')))
                pg.set_content('<div id="r">' + d['html'] + '</div>')
                r = pg.evaluate(REWRITE, {'dest': p['dest'], 'imgmap': IMGMAP, 'width': w, 'placeholders': PLACEHOLDERS})
                for line in r['log']: print(f"  [{p[key]}] {line}")
                parts[key] = (scope(d['css'], '.v-' + key, '-' + key), r['html'], r['hero'])
            head = page_head(p, parts['desk'][2])
            pre = (f'<link rel="preload" as="image" href="{parts["desk"][2]}" media="(min-width:{BREAK}px)">\n'
                   f'<link rel="preload" as="image" href="{parts["mob"][2]}" media="(max-width:{BREAK - 1}px)">')
            doc = f"""<!DOCTYPE html>
<!-- outposttravel.co v5. Built by tools/build_v5_pages.py from the approved canvas boards; edit the boards or the script, not this file. -->
<html lang="en">
<head>
{head}
{FONTS}
{pre}
<style>{SHELL_CSS}
{parts['desk'][0]}
{parts['mob'][0]}
</style>
</head>
<body>
<div class="v-desk">
{parts['desk'][1]}
</div>
<div class="v-mob">
{parts['mob'][1]}
</div>
{menu(p['dest'])}
<script>{FIT_JS}</script>
</body>
</html>
"""
            out = os.path.join(REPO, p['out'])
            os.makedirs(os.path.dirname(out) or REPO, exist_ok=True)
            open(out, 'w').write(doc)
            print(p['out'], f"{len(doc)//1024} KB")
        br.close()


if __name__ == '__main__':
    main()
