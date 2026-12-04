// Step 2 (runs in the browser on one expanded board): real links, no dead ends.
// cfg = {dest: "China"|null, home: bool, imgmap: {id: path}}
(cfg) => {
  const r = document.querySelector('#r').firstElementChild;
  const log = [];
  const SP = '/start-planning.html';
  const trip = (d) => `${SP}?type=trip&dest=${encodeURIComponent(d)}`;
  const WA = 'https://wa.me/6597514830';
  const IG = 'https://www.instagram.com/outposttravelco/';
  const PAGES = { 'China': '/china/', 'Nepal': '/nepal/', 'Sri Lanka': '/sri-lanka/' };
  const toTag = (el, tag) => {
    const n = document.createElement(tag);
    for (const a of el.attributes) if (!['href', 'target', 'rel'].includes(a.name)) n.setAttribute(a.name, a.value);
    while (el.firstChild) n.appendChild(el.firstChild);
    el.replaceWith(n); return n;
  };
  const txt = (el) => el.textContent.replace(/\s+/g, ' ').trim();

  // Home: "Where we go" gets an anchor id, plus Nepal and Sri Lanka rows after China.
  const wwg = [...r.querySelectorAll('h2')].find((h) => txt(h) === 'Where we go');
  if (wwg) {
    wwg.closest('section').id = 'where-we-go';
    const rows = [...wwg.closest('section').querySelectorAll('a')];
    const china = rows.find((a) => txt(a).startsWith('China'));
    const tpl = rows.find((a) => txt(a) === 'Japan');
    let after = china;
    ['Nepal', 'Sri Lanka'].forEach((name, i) => {
      const n = tpl.cloneNode(true);
      (n.querySelector('h3') || n.querySelector('span')).textContent = name;
      if (n.classList.contains('dn')) { n.classList.remove('d1'); n.classList.add('d' + (8 + i)); }
      after.after(n); after = n;
    });
  }

  // Brand name in the header links home.
  r.querySelectorAll('header span.serif').forEach((s) => {
    if (txt(s) === 'Outpost Travel') { const a = toTag(s, 'a'); a.setAttribute('href', '/'); a.setAttribute('aria-label', 'Outpost Travel, home'); }
  });
  // Phone menu button opens the shared overlay.
  r.querySelectorAll('button[aria-label="Open menu"]').forEach((b) => { b.classList.add('js-menu'); b.setAttribute('aria-controls', 'site-menu'); b.setAttribute('aria-expanded', 'false'); });

  for (const a of [...r.querySelectorAll('a')]) {
    if (a.getAttribute('href') === '/') continue;
    const t = txt(a);
    const set = (h, ext) => { a.setAttribute('href', h); if (ext) { a.setAttribute('target', '_blank'); a.setAttribute('rel', 'noopener'); } };
    if (a.getAttribute('aria-label') === 'Next story' || /old tea road/.test(t)) { log.push('removed: ' + (t || a.getAttribute('aria-label'))); a.remove(); continue; }
    if (t === 'Journeys' && a.closest('nav')) { a.remove(); continue; }
    if (t === 'Destinations') set('/#where-we-go');
    else if (t === 'Journal') set('/journal/');
    else if (t === 'About' || t === 'Read the story') set('/about.html');
    else if (t === 'FAQ' || t === 'See all questions') set('/faq.html');
    else if (t === 'Privacy') set('/privacy.html');
    else if (t === 'Instagram') set(IG, true);
    else if (t === 'WhatsApp us') set(WA, true);
    else if (t === 'Start planning' || t === 'Start from this idea') set(cfg.dest ? trip(cfg.dest) : SP);
    else if (t.startsWith('For the trips worth planning')) set(`${SP}?type=trip`);
    else if (t.startsWith('More from the hotels')) set(`${SP}?type=hotel`);
    else if (a.closest('#where-we-go')) {
      const name = txt(a.querySelector('h3') || a.querySelector('span'));
      set(PAGES[name] || trip(name));
    } else {
      // Cards (regions, journeys, hotels, stories): not links until their pages exist.
      a.querySelectorAll('span,p').forEach((s) => { if (/^See the journey/.test(txt(s))) { s.remove(); log.push('dropped "See the journey"'); } });
      toTag(a, 'div'); log.push('unlinked card: ' + t.slice(0, 50));
    }
  }

  // Cards whose photo is still a "photo to come" placeholder stay off the live page.
  r.querySelectorAll('img').forEach((im) => {
    const m = (im.getAttribute('src') || '').match(/\/_blob\/([0-9a-f]{32})/);
    if (m && (cfg.placeholders || []).some((p) => (cfg.imgmap[m[1]] || '').endsWith(p))) {
      const card = im.closest('.htl') || im.parentElement;
      log.push('hid placeholder card: ' + txt(card).slice(0, 40)); card.remove();
    }
  });

  // Images: canvas blobs -> site files; lazy everywhere (the hero is preloaded per layout).
  r.querySelectorAll('img').forEach((im) => {
    const m = (im.getAttribute('src') || '').match(/\/_blob\/([0-9a-f]{32})/);
    if (m) { if (!cfg.imgmap[m[1]]) log.push('MISSING IMAGE ' + m[1]); im.setAttribute('src', cfg.imgmap[m[1]] || ''); }
    im.setAttribute('loading', 'lazy'); im.setAttribute('decoding', 'async');
  });
  r.querySelectorAll('[style*="_blob/"]').forEach((el) => log.push('MISSING bg blob in style'));

  // Wide screens: sections without their own full-bleed background or photo stay
  // in a centred 1440px column, so absolutely placed layouts keep their shape.
  [...r.children].forEach((c) => {
    const st = c.getAttribute('style') || '';
    const bleed = /background/.test(st) || [...c.querySelectorAll('img')].some((im) => /inset:\s*0|width:\s*100%/.test(im.getAttribute('style') || '') && im.closest('section,header,a,div') && im.parentElement === c);
    if (!bleed) c.classList.add('col');
  });

  // Root: let the page take its natural height at a fixed design width.
  r.style.height = ''; r.style.minWidth = '';
  r.style.width = cfg.width + 'px';
  r.classList.add('frame');
  const left = [...r.querySelectorAll('a[href="#"]')].length;
  if (left) log.push('LEFTOVER href=# : ' + left);
  return { html: r.outerHTML, log, hero: (r.querySelector('img') || {}).getAttribute?.('src') };
}
