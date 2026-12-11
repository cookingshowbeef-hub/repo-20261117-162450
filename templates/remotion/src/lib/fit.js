// Text fitting for every graphic (V3): measure with the real, loaded font (canvas), wrap to a maximum width and line count,
// pick the largest size that fits, balance the lines. Policy for titles: use more lines before shrinking the type, never go
// under the minimum readable size, and never crop: text that cannot fit is reported (console.warn FIT_OVERFLOW ...,
// collected by qa_frames.mjs) and laid out at the minimum size on as many lines as it needs.
// Deterministic: a pure function of the text, the font metrics and the box.
let ctx = null;
const c2d = () => {
  if (!ctx && typeof document !== 'undefined') ctx = document.createElement('canvas').getContext('2d');
  return ctx;
};

// width of a run of text in px, letter-spacing (em) included
export const measure = (text, {family, weight = 400, style = 'normal', size, tracking = 0}) => {
  const c = c2d();
  if (!c) return text.length * size * 0.55;
  c.font = `${style} ${weight} ${size}px ${family}`;
  return c.measureText(text).width + tracking * size * [...text].length;
};

const tokens = (text) => {
  const t = String(text).trim();
  if (/\s/.test(t)) return t.split(/\s+/);
  return /[　-鿿가-힯]/.test(t) ? [...t] : [t];          // CJK without spaces: break between characters
};

const wrap = (words, f, size, maxWidth, joiner) => {
  const lines = [];
  let cur = '';
  for (const w of words) {
    const next = cur ? cur + joiner + w : w;
    if (!cur || measure(next, {...f, size}) <= maxWidth) cur = next;
    else { lines.push(cur); cur = w; }
  }
  if (cur) lines.push(cur);
  const widest = Math.max(0, ...lines.map((l) => measure(l, {...f, size})));
  return {lines, widest};
};

/**
 * fitText(text, {family, weight, style, tracking, maxWidth, maxLines, max, min, prefer, balance})
 *  -> {size, lines, overflow, widest}
 *  max/min: font size range in px; prefer (0-1): accept n lines as soon as the size reaches prefer*max (titles use more lines
 *  before they shrink); balance: even out the line lengths at the chosen size.
 */
export const fitText = (text, o) => {
  const f = {family: o.family, weight: o.weight ?? 400, style: o.style ?? 'normal', tracking: o.tracking ?? 0};
  const words = tokens(text);
  const joiner = /\s/.test(String(text).trim()) ? ' ' : '';
  const maxLines = o.maxLines ?? 2, max = Math.round(o.max), min = Math.round(o.min ?? Math.min(o.max, 28)), prefer = o.prefer ?? 0.8;
  const fits = (s, n) => { const r = wrap(words, f, s, o.maxWidth, joiner); return r.lines.length <= n && r.widest <= o.maxWidth + 0.5; };
  const best = [];
  for (let n = 1; n <= maxLines; n++) {
    if (!fits(min, n)) { best.push(0); continue; }
    let lo = min, hi = max;
    while (lo < hi) { const m = Math.ceil((lo + hi) / 2); if (fits(m, n)) lo = m; else hi = m - 1; }
    best.push(lo);
  }
  let n = best.findIndex((s) => s >= prefer * max) + 1;
  if (!n) { const top = Math.max(...best); n = top ? best.indexOf(top) + 1 : 0; }
  if (!n) {                                                                  // nothing fits: minimum size, as many lines as needed
    // last resort, never crop: hyphenate any word wider than the box at the minimum size
    const chop = [];
    for (const w of words) {
      if (measure(w, {...f, size: min}) <= o.maxWidth) { chop.push(w); continue; }
      let cur = '';
      for (const ch of [...w]) {
        if (cur && measure(cur + ch + '-', {...f, size: min}) > o.maxWidth) { chop.push(cur + '-'); cur = ''; }
        cur += ch;
      }
      if (cur) chop.push(cur);
    }
    const r = wrap(chop, f, min, o.maxWidth, joiner);
    if (typeof console !== 'undefined') console.warn(`FIT_OVERFLOW "${String(text).slice(0, 40)}" at ${min}px needs ${r.lines.length} lines (max ${maxLines})${chop.length > words.length ? ', long word hyphenated' : ''}`);
    return {size: min, lines: r.lines, overflow: true, widest: r.widest};
  }
  let size = best[n - 1];
  // a title with a separator ("JAKARTA – THE CITY...", "Part: subtitle") breaks after it when that costs little size.
  // Titles only (o.sep): in a caption "Floods documented: National Geographic, 2022" the colon is not a break.
  const sep = o.sep && String(text).match(/^(.+?\s[–—:|]|.+?:)\s+(.+)$/);
  if (sep && maxLines >= 2) {
    const head = sep[1].trim(), tw = tokens(sep[2]);
    const forced = (s, m) => measure(head, {...f, size: s}) <= o.maxWidth && (() => { const r = wrap(tw, f, s, o.maxWidth, joiner); return r.lines.length <= m - 1 && r.widest <= o.maxWidth + 0.5; })();
    for (let m = 2; m <= maxLines; m++) {
      if (!forced(min, m)) continue;
      let lo = min, hi = max;
      while (lo < hi) { const q = Math.ceil((lo + hi) / 2); if (forced(q, m)) lo = q; else hi = q - 1; }
      if (lo >= (o.sepKeep ?? 0.8) * size) {
        const r = wrap(tw, f, lo, o.maxWidth, joiner);
        let lines = [head, ...r.lines];
        if ((o.balance ?? true) && r.lines.length > 1) {
          let a = r.widest / r.lines.length, z = o.maxWidth;
          for (let i = 0; i < 14; i++) { const q = (a + z) / 2; if (wrap(tw, f, lo, q, joiner).lines.length <= r.lines.length) z = q; else a = q; }
          lines = [head, ...wrap(tw, f, lo, z, joiner).lines];
        }
        return {size: lo, lines, overflow: false, widest: Math.max(...lines.map((l) => measure(l, {...f, size: lo})))};
      }
      break;
    }
  }
  let r = wrap(words, f, size, o.maxWidth, joiner);
  if ((o.balance ?? true) && r.lines.length > 1) {                          // narrowest width that keeps the same line count
    let lo = r.widest / r.lines.length, hi = o.maxWidth;
    for (let i = 0; i < 14; i++) { const m = (lo + hi) / 2; if (wrap(words, f, size, m, joiner).lines.length <= r.lines.length) hi = m; else lo = m; }
    r = wrap(words, f, size, hi, joiner);
  }
  return {size, lines: r.lines, overflow: false, widest: r.widest};
};
