// Contrast (WCAG 1.4.3, 1.4.11 placeholders) and target size (2.5.8, plus 44px where the build spec asks) for the page as shown.
// Run in the page: returns {contrast:[...fails], targets:[...fails], checked:{text,targets}, skipped}
(() => {
  const parse = c => { const m = String(c).match(/rgba?\(([^)]+)\)/); if (!m) return null; const v = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return [v[0], v[1], v[2], v.length > 3 ? v[3] : 1]; };
  const lin = x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
  const L = c => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const ratio = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const blend = (top, bot) => { const a = top[3]; return [0, 1, 2].map(i => top[i] * a + bot[i] * (1 - a)).concat(1); };
  const shown = e => e.checkVisibility ? e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) : !!e.getClientRects().length;
  let skipped = 0;
  function bgOf(el) {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e), c = parse(cs.backgroundColor);
      if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
      else if (cs.backgroundImage !== 'none' && !/url\("?data:image\/svg/.test(cs.backgroundImage) && !/repeating-linear/.test(cs.backgroundImage)) return null;
    }
    let out = [255, 255, 255, 1]; for (const l of layers.reverse()) out = blend(l, out); return out;
  }
  const name = e => (e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).join('.') : '')) + ' "' + (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().slice(0, 40) + '"';
  const contrast = []; let nText = 0;
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('svg,script,style,[hidden],[inert]') || !shown(el)) continue;
    if (el.closest('button[disabled],input[disabled]')) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const cs = getComputedStyle(el), fg = parse(cs.color), bg = bgOf(el);
    if (!bg) { skipped++; continue; }
    nText++;
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700, large = size >= 24 || (bold && size >= 18.66);
    const r = ratio(blend(fg, bg), bg), need = large ? 3 : 4.5;
    if (r < need - 0.01) contrast.push({ el: name(el), ratio: +r.toFixed(2), need });
  }
  for (const el of document.querySelectorAll('input[placeholder],textarea[placeholder]')) {
    if (!shown(el) || el.value || el.closest('[inert]')) continue;
    const fg = parse(getComputedStyle(el, '::placeholder').color), bg = bgOf(el); if (!bg || !fg) continue; nText++;
    const r = ratio(blend(fg, bg), bg); if (r < 4.49) contrast.push({ el: name(el) + ' placeholder', ratio: +r.toFixed(2), need: 4.5 });
  }
  const targets = []; let nT = 0;
  const BIG = '.move .x, .item .act, .chip, .rate .pips button';
  for (const el of document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button]')) {
    if (el.closest('[inert],svg') || !shown(el)) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el);
    if (el.tagName === 'A' && cs.display === 'inline' && el.parentElement && (el.parentElement.innerText || '').trim().length > (el.innerText || '').trim().length + 2) continue; // inline link in a sentence
    nT++;
    const min = el.matches(BIG) ? 44 : 24;
    if (r.width < min - 0.5 || r.height < min - 0.5) targets.push({ el: name(el), w: Math.round(r.width), h: Math.round(r.height), need: min });
  }
  for (const g of document.querySelectorAll('#galaxy [data-area]')) { const r = g.getBoundingClientRect(); if (!r.width && !r.height) continue; nT++; if (r.width < 24 || r.height < 24) targets.push({ el: 'planet ' + g.getAttribute('aria-label'), w: Math.round(r.width), h: Math.round(r.height), need: 24 }); }
  return { contrast, targets, checked: { text: nText, targets: nT }, skipped };
})()
