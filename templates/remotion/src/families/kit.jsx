// Building blocks of the V3 families. Everything visual comes from the resolved tokens S (lib/resolve): type roles, weights,
// sizes, spacing, safe areas, strokes, opacities, background treatment, depth, motion style and timing, shadows.
import React from 'react';
import {AbsoluteFill, staticFile} from 'remotion';
import {k, useT, Grain} from '../lib/core';
import {fitText} from '../lib/fit';
import {SH} from '../style';

export {k, useT};
export const W = 1920, H = 1080;

export const rgba = (hex, a) => {
  if (!hex) return `rgba(0,0,0,${a})`;
  const s = String(hex).trim();
  if (s.startsWith('rgb')) {
    const m = s.match(/\d+/g);
    return m && m.length >= 3 ? `rgba(${m[0]},${m[1]},${m[2]},${a})` : `rgba(0,0,0,${a})`;
  }
  const h = s.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
  return Number.isNaN(n) ? `rgba(0,0,0,${a})` : `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};

// ---- type roles: title | head | sub | body | label | caption | number
const ROLE = {
  title: ['title', 'title_weight', 'title_italic', 'title'], head: ['head', 'head_weight', 'head_italic', 'head'],
  sub: ['sub', 'body_weight', 'body_italic', 'body'], body: ['body', 'body_weight', null, 'body'],
  label: ['label', 'label_weight', null, 'label'], caption: ['caption', 'body_weight', null, 'label'], number: ['number', 'number_weight', null, 'number'],
};
// hierarchy: what separates the main line from the rest. size = the type scale as set; weight = sizes pulled together
// (title/head 0.86, secondary 1.05) and secondary text light, so weight carries the order; color = secondary text dimmed.
const PRIMARY = {title: 1, head: 1, number: 1};
export const role = (S, r, extra = {}) => {
  const t = S.type, [sz, w, it, f] = ROLE[r];
  const lab = r === 'label';                                  // only labels are set in caps with wide tracking; captions stay sentence case
  const h = S.hierarchy || 'size';
  let size = Math.max(S.px(sz), minFor(S, r)), weight = t[w], color;   // a size token under the readable minimum is raised to it
  if (h === 'weight') { size = Math.round(size * (PRIMARY[r] ? 0.86 : 1.05)); if (!PRIMARY[r] && !lab) weight = Math.min(weight, 400); }
  if (h === 'color' && !PRIMARY[r]) color = S.pal.dim;
  return {fontFamily: S.font[f], fontWeight: weight, fontStyle: it && t[it] ? 'italic' : 'normal', fontSize: size, lineHeight: t.line_height,
    letterSpacing: lab ? `${t.label_tracking}em` : r === 'caption' ? '0.03em' : r === 'title' ? `${t.title_tracking}em` : undefined,
    textTransform: lab && t.label_case === 'upper' ? 'uppercase' : undefined, color, ...extra};
};
// readable minimum per role at 1080p: titles/numbers title_min; labels and captions 0.86 x min (24 px by default); the rest min
function minFor(S, r) { return r === 'title' || r === 'number' ? S.title_min : r === 'caption' || r === 'label' ? Math.round(S.min * 0.86) : S.min; }

/** text in a role, fitted to maxWidth/maxLines (never cropped, never under the role's minimum), revealed with the style's motion */
export const Txt = ({S, r = 'body', at = 0, children, maxWidth = W - 2 * S.space.margin_x, maxLines, style = {}, color, len, align, upper, motion}) => {
  const st = role(S, r, style);
  const text = String(children ?? '');
  const tr = parseFloat(st.letterSpacing) || 0;
  const shown = upper || st.textTransform === 'uppercase' ? text.toUpperCase() : text;
  const lim = maxLines ?? S.space.max_lines;
  const minSz = Math.min(st.fontSize, minFor(S, r));
  let fit;
  if (shown.includes('\n')) {
    const rawSegs = shown.split('\n');
    const fits = rawSegs.map((seg) => fitText(seg, {family: st.fontFamily, weight: st.fontWeight, style: st.fontStyle, tracking: tr,
      maxWidth, maxLines: Math.max(1, lim), max: st.fontSize, min: minSz}));
    const sz = Math.min(...fits.map((f) => f.size));
    const lines = rawSegs.flatMap((seg) => fitText(seg, {family: st.fontFamily, weight: st.fontWeight, style: st.fontStyle, tracking: tr,
      maxWidth, maxLines: Math.max(1, lim), max: sz, min: Math.min(sz, minSz)}).lines);
    fit = {size: sz, lines};
  } else {
    fit = fitText(shown, {family: st.fontFamily, weight: st.fontWeight, style: st.fontStyle, tracking: tr, maxWidth, maxLines: lim,
      max: st.fontSize, min: minSz});
  }
  const content = fit.lines.length <= 1 ? shown : fit.lines.flatMap((l, i) => (i ? [<br key={i} />, l] : [l]));
  return <In S={S} at={at} len={len} motion={motion} style={{...st, fontSize: fit.size, color: color ?? st.color ?? S.pal.text, textAlign: align, whiteSpace: 'nowrap', textTransform: undefined}}>{content}</In>;
};

/** the style's entrance: rise (lift + blur), wipe (mask left to right), snap (quick scale), type (typewriter), draw (mask top-down) */
export const In = ({S, at = 0, len, children, style, motion}) => {
  const t = useT();
  const m = motion || S.motion.style;
  const L = len ?? S.motion.in;
  const u = k(t, at, at + L, 0, 1, S.ease.out);
  const sh = S.shadow.text ?? SH;
  const base = {textShadow: sh, ...style};
  if (m === 'wipe') return <div style={{...base, clipPath: `inset(-20% ${(1 - u) * 100}% -20% 0)`}}>{children}</div>;
  if (m === 'draw') return <div style={{...base, opacity: u > 0 ? 1 : 0, clipPath: `inset(-30% 0 ${(1 - u) * 100}% 0)`}}>{children}</div>;
  if (m === 'snap') { const v = k(t, at, at + L * 0.4, 0, 1, S.ease.out); return <div style={{...base, opacity: v, transform: `scale(${0.95 + 0.05 * v})`, transformOrigin: 'left center'}}>{children}</div>; }
  if (m === 'type' && (typeof children === 'string')) {
    const n = Math.floor(k(t, at, at + Math.max(L, children.length * 0.035), 0, children.length, (x) => x));
    // the cursor is a drawn bar, not a glyph (most display fonts have no ▍ and the browser would substitute one)
    return <div style={base}>{children.slice(0, n)}<span style={{display: 'inline-block', width: '0.45em', height: '0.9em', marginLeft: '0.08em',
      verticalAlign: '-0.1em', background: 'currentColor', opacity: n < children.length ? 1 : 0}} /></div>;
  }
  return <div style={{...base, opacity: u, transform: `translateY(${(1 - u) * 22}px)`, filter: `blur(${(1 - u) * 6}px)`}}>{children}</div>;
};

/** the whole graphic's fade in/out, timed by the motion tokens */
export const Env = ({S, dur, children, bg}) => {
  const t = useT();
  return <AbsoluteFill style={{background: bg, opacity: Math.min(k(t, 0, Math.min(0.6, S.motion.in * 0.5), 0, 1, S.ease.inout), 1 - k(t, dur - S.motion.out, dur, 0, 1, S.ease.inout))}}>{children}</AbsoluteFill>;
};

/** a line that grows: horizontal (w) or vertical (h) */
export const Line = ({S, at = 0, w, h, color, weight = 'line', style, len = 0.8}) => {
  const u = k(useT(), at, at + len, 0, 1, S.ease.out);
  const sw = S.stroke[weight] ?? weight;
  return <div style={{width: w ? w * u : sw, height: h ? h * u : sw, background: color ?? S.pal.accent, ...style}} />;
};

/** background treatment behind text on footage. side: left | right | top | bottom | center; box: {x, y, w, h} for panel/band */
export const Backdrop = ({S, side = 'left', box, kind}) => {
  const b = kind || S.background;
  const o = S.opacity.scrim;
  if (b === 'none') return null;
  if (b === 'plate') return <AbsoluteFill style={{background: S.pal.bg}}><Grain o={0.05} /></AbsoluteFill>;
  if (b === 'panel' && box) {
    return <div style={{position: 'absolute', left: box.x, top: box.y, width: box.w, height: box.h, background: rgba(S.pal.bg, S.opacity.panel),
      border: `${S.stroke.hair}px solid ${rgba(S.pal.dim, 0.28)}`, borderRadius: S.depth >= 1 ? 8 : 0, boxShadow: S.depth >= 1 ? S.shadow.panel : 'none',
      backdropFilter: S.depth >= 2 ? 'blur(14px)' : undefined}} />;
  }
  if (b === 'band' && box) {
    return <div style={{position: 'absolute', left: 0, top: box.y, width: W, height: box.h,
      background: `linear-gradient(90deg, ${rgba(S.pal.bg, o)} 0%, ${rgba(S.pal.bg, o * 0.92)} 55%, ${rgba(S.pal.bg, 0)} 100%)`}} />;
  }
  const dir = {left: '90deg', right: '270deg', top: '180deg', bottom: '0deg'}[side];
  if (!dir) return <AbsoluteFill style={{background: `radial-gradient(ellipse 70% 60% at 50% 50%, rgba(0,0,0,${o * 0.75}) 0%, rgba(0,0,0,${o * 0.4}) 55%, rgba(0,0,0,${o * 0.18}) 100%)`}} />;
  return <AbsoluteFill style={{background: `linear-gradient(${dir}, rgba(0,0,0,${o}) 0%, rgba(0,0,0,${o * 0.6}) 34%, rgba(0,0,0,0) 64%)`}} />;
};

/** crisp horizontal editorial dash before kicker labels (never a vertical `|` bar that misreads as capital `I`) */
export const KickerRule = ({S}) => (
  <div style={{width: 24, height: 2.5, background: S.pal.accent, borderRadius: 1, flexShrink: 0}} />
);

/** an asset from public/ (staticFile) that must exist: otherwise a visible placeholder and MISSING_ASSET, never a silent fallback */
export const assetUrl = (rel) => (rel ? (/^(https?:|data:)/.test(rel) ? rel : staticFile(rel)) : null);
export const Missing = ({S, what, x = W / 2 - 300, y = H / 2 - 120, w = 600, h = 240}) => {
  if (typeof console !== 'undefined') console.warn(`MISSING_ASSET ${what}`);
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, border: `3px dashed ${S.pal.danger}`, display: 'flex', alignItems: 'center',
      justifyContent: 'center', color: S.pal.danger, fontFamily: S.font.label, fontSize: 28, letterSpacing: '0.1em'}}>NEEDS ASSET · {what}</div>
  );
};
