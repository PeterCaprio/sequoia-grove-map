// Label QA for web maps (Leaflet, MapLibre HTML markers, D3/SVG). Run in the page with Playwright:
//
//   const qa = await page.evaluate(fs.readFileSync(SKILL + '/scripts/label_qa.js', 'utf8') +
//                                  `; labelQA({selector: '.plabel,.glabel,.slabel,.tlabel', frame: '#map'})`);
//   console.log(qa.summary); if (!qa.ok) process.exitCode = 1;
//
// Run it at every zoom level the map offers (map.setZoom(z), wait for 'zoomend' and a frame) and at
// a phone and a desktop viewport. Collision code that is right at one zoom is often wrong at another.
function labelQA({ selector, frame = null, minPx = 10, maxPx = 18, maxCover = 0.08, shrink = 1 } = {}) {
  const fr = frame ? document.querySelector(frame).getBoundingClientRect()
                   : { left: 0, top: 0, right: innerWidth, bottom: innerHeight, width: innerWidth, height: innerHeight };
  const els = [...document.querySelectorAll(selector)].filter(e => {
    const cs = getComputedStyle(e);
    return cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.05 && e.textContent.trim();
  });
  const items = els.map(e => {
    const r = e.getBoundingClientRect();
    return { e, t: e.textContent.trim().slice(0, 40), px: parseFloat(getComputedStyle(e).fontSize),
             b: [r.left + shrink, r.top + shrink, r.right - shrink, r.bottom - shrink] };
  }).filter(i => i.b[2] > fr.left && i.b[0] < fr.right && i.b[3] > fr.top && i.b[1] < fr.bottom); // in view only
  const inter = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
  const overlaps = [], outside = [], small = [], large = [];
  for (let i = 0; i < items.length; i++) {
    for (let j = i + 1; j < items.length; j++) {
      if (items[i].e.contains(items[j].e) || items[j].e.contains(items[i].e)) continue; // nested spans of one label
      const a = inter(items[i].b, items[j].b);
      if (a > 0) overlaps.push([items[i].t, items[j].t, a.toFixed(0) + ' px²']);
    }
    const b = items[i].b;
    if (b[0] < fr.left || b[1] < fr.top || b[2] > fr.right || b[3] > fr.bottom) outside.push(items[i].t);
    if (items[i].px < minPx) small.push([items[i].t, items[i].px]);
    if (items[i].px > maxPx && !items[i].e.matches('[data-qa=area]')) large.push([items[i].t, items[i].px]);
  }
  // coverage on a 4 px grid
  const k = 4, W = Math.ceil(fr.width / k), H = Math.ceil(fr.height / k), g = new Uint8Array(W * H);
  for (const it of items) {
    if (it.e.matches('[data-qa=area]')) continue;
    const x0 = Math.max(0, Math.floor((it.b[0] - fr.left) / k)), x1 = Math.min(W, Math.ceil((it.b[2] - fr.left) / k));
    const y0 = Math.max(0, Math.floor((it.b[1] - fr.top) / k)), y1 = Math.min(H, Math.ceil((it.b[3] - fr.top) / k));
    for (let y = y0; y < y1; y++) g.fill(1, y * W + x0, y * W + x1);
  }
  const cover = g.reduce((s, v) => s + v, 0) / g.length;
  const ok = !overlaps.length && !small.length && !large.length && cover <= maxCover;
  const lines = [`label_qa: ${ok ? 'PASS' : 'FAIL'}  (${items.length} labels in view)`];
  const sec = (n, rows) => { if (rows.length) { lines.push(`  ${n}: ${rows.length}`); rows.slice(0, 25).forEach(r => lines.push('    - ' + [].concat(r).join(' | '))); } };
  sec('TEXT OVERLAPS', overlaps); sec('CUT BY VIEW EDGE (ok if panning)', outside.map(t => [t]));
  sec('TOO SMALL (px)', small); sec('TOO LARGE (px)', large);
  lines.push(`  label coverage: ${(cover * 100).toFixed(1)}% (limit ${(maxCover * 100).toFixed(0)}%)`);
  return { ok, overlaps, outside, small, large, cover, summary: lines.join('\n') };
}
