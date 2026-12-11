// Renderer-side QA (V3), active only when the graphic is rendered with qa: true (qa_frames.mjs). Draws nothing.
// Reports through console.warn, which qa_frames.mjs collects into frames.json:
//   TEXT_CLIPPED  a visible text box reaches past the frame (cropped type: the G01 Jakarta bug)
//   SAFE_AREA     visible text outside the action-safe area (5 % of each side)
//   FONT_MISSING  a family used by visible text is neither loaded nor installed (the browser fell back silently)
export const W = 1920, H = 1080;

const probeCanvas = () => document.createElement('canvas').getContext('2d');
const SAMPLE = 'mmmmmmmmmmlliWWQ@#ẤỆỮ 0123456789';
export const fontPresent = (family) => {
  const c = probeCanvas();
  const w = (f) => { c.font = `48px ${f}`; return c.measureText(SAMPLE).width; };
  const fam = `"${family.replace(/"/g, '')}"`;
  return w(`${fam}, monospace`) !== w('monospace') || w(`${fam}, serif`) !== w('serif');
};

const glyphCache = new Map();
// a glyph is missing from a family when the text measures the same through two different fallbacks as through the fallbacks alone
export const glyphPresent = (family, ch) => {
  const key = family + '|' + ch;
  if (glyphCache.has(key)) return glyphCache.get(key);
  const c = probeCanvas();
  const fam = `"${family.replace(/"/g, '')}"`;
  const w = (f) => { c.font = `64px ${f}`; return c.measureText(ch.repeat(4)).width; };
  const ok = w(`${fam}, monospace`) !== w('monospace') || w(`${fam}, serif`) !== w('serif');
  glyphCache.set(key, ok);
  return ok;
};

const opacityChain = (el) => {
  let o = 1;
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    const cs = getComputedStyle(e);
    o *= parseFloat(cs.opacity || '1');
    if (cs.visibility === 'hidden' || cs.display === 'none') return 0;
    if (e.namespaceURI === 'http://www.w3.org/2000/svg') {
      const fill = cs.fill || e.getAttribute('fill') || '';
      const fo = parseFloat(cs.fillOpacity || e.getAttribute('fill-opacity') || '1');
      if ((fill === 'none' || fill === 'transparent' || fo < 0.05) && (!cs.stroke || cs.stroke === 'none')) return 0;
    }
    if (o < 0.05) return o;
  }
  return o;
};

const clippedByAncestor = (el, b) => {
  for (let p = el.parentElement; p && p !== document.body && p.nodeType === 1; p = p.parentElement) {
    const cs = getComputedStyle(p);
    if (/(hidden|clip)/.test(`${cs.overflow} ${cs.overflowX} ${cs.overflowY}`)) {
      const pr = p.getBoundingClientRect();
      if (pr.width > 0 && pr.height > 0 && (b.left < pr.left - 2 || b.right > pr.right + 2 || b.top < pr.top - 2 || b.bottom > pr.bottom + 2)) {
        return pr;
      }
    }
  }
  return null;
};

const ZERO_WIDTH_OR_MARK = /^[\u00AD\u0300-\u036F\u200B-\u200D\uFEFF]$/;
const GENERIC = new Set(['serif', 'sans-serif', 'monospace', 'cursive', 'fantasy', 'system-ui']);
export const probe = (safe = 0.05) => {
  const seen = new Set();
  const say = (m) => { if (!seen.has(m)) { seen.add(m); console.warn(m); } };
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const fams = new Map();
  for (let n = tw.nextNode(); n; n = tw.nextNode()) {
    const txt = n.textContent.trim();
    if (!txt) continue;
    const el = n.parentElement;
    if (!el || opacityChain(el) < 0.08) continue;
    if (el.closest('[data-bleed]')) continue;           // decorative type that bleeds off the frame on purpose (a giant numeral)
    const r = document.createRange();
    r.selectNodeContents(n);
    for (const b of r.getClientRects()) {
      if (b.width < 1) continue;
      const anc = clippedByAncestor(el, b);
      if (b.left < -1 || b.right > W + 1 || b.top < -1 || b.bottom > H + 1) say(`TEXT_CLIPPED "${txt.slice(0, 40)}" box ${Math.round(b.left)}..${Math.round(b.right)} x ${Math.round(b.top)}..${Math.round(b.bottom)}`);
      else if (anc) say(`TEXT_CLIPPED "${txt.slice(0, 40)}" clipped by overflow container ${Math.round(anc.left)}..${Math.round(anc.right)}`);
      else if (b.left < W * safe || b.right > W * (1 - safe) || b.top < H * safe || b.bottom > H * (1 - safe)) say(`SAFE_AREA "${txt.slice(0, 40)}"`);
    }
    const first = getComputedStyle(el).fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
    if (first && !GENERIC.has(first)) {
      if (!fams.has(first)) fams.set(first, new Set());
      for (const ch of txt) if (ch.charCodeAt(0) > 127 && !/\s/.test(ch) && !ZERO_WIDTH_OR_MARK.test(ch)) fams.get(first).add(ch);
    }
  }
  for (const [f, chars] of fams) {
    if (!fontPresent(f)) { say(`FONT_MISSING ${f} (used by visible text)`); continue; }
    const miss = [...chars].filter((ch) => !glyphPresent(f, ch));
    if (miss.length) say(`FONT_MISSING ${f} has no glyph for ${miss.slice(0, 12).join(' ')} (the browser drew them in a fallback font)`);
  }
};
