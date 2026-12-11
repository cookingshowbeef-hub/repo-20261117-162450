// Technique kit: motion techniques that do not depend on a style (docs/TECHNIQUES.md, docs/TECHNIQUE_REGISTRY.json).
// Style (materials, palette, type) comes from the film's art and gkit; these only move, reveal and point.
// Everything is a pure function of t: any frame renders alone (no state between frames).
import React from 'react';

export const cl = (u) => Math.min(1, Math.max(0, u));
export const eio = (u) => { u = cl(u); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
export const eo = (u) => 1 - Math.pow(1 - cl(u), 3);
export const ei = (u) => Math.pow(cl(u), 3);
export const lin = (u) => cl(u);
export const k = (t, a, b, e = eio) => (b <= a ? (t >= b ? 1 : 0) : e((t - a) / (b - a)));
// on between a and b, with fade times fi / fo
export const win = (t, a, b, fi = 0.3, fo = 0.3) => k(t, a, a + fi, eo) * (1 - k(t, b - fo, b));

// T.continuous-zoom: camera keys [{t, x, y, z, e}] in world px (1920x1080 design frame at z 1).
// Zoom moves in log space; the centre moves so the screen speed stays even across the zoom (no drift at high zoom).
export function camAt(t, keys) {
  if (!keys || !keys.length) return {x: 960, y: 540, z: 1};
  if (t <= keys[0].t) return keys[0];
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i], b = keys[i + 1];
    if (t > b.t) continue;
    if (b.t <= a.t) return b;
    const u = (b.e || eio)((t - a.t) / (b.t - a.t));
    const az = Math.max(1e-4, a.z || 1), bz = Math.max(1e-4, b.z || 1);
    const z = Math.exp(Math.log(az) + (Math.log(bz) - Math.log(az)) * u);
    const w = Math.abs(bz - az) < 1e-6 ? u : (1 / z - 1 / az) / (1 / bz - 1 / az);
    return {x: a.x + (b.x - a.x) * w, y: a.y + (b.y - a.y) * w, z};
  }
  return keys[keys.length - 1];
}

// T.parallax: a layer at depth factor f (1 = the subject plane, < 1 farther, > 1 nearer) follows the camera by f
const lay = (c, f) => ({z: 1 + (c.z - 1) * f, x: 960 + (c.x - 960) * f, y: 540 + (c.y - 540) * f});
// T.world-labels: the one world -> screen function; labels, spotlights and leaders all go through it
export const w2s = (c, x, y, f = 1) => { const l = lay(c, f); return [960 + (x - l.x) * l.z, 540 + (y - l.y) * l.z]; };
export const svgT = (c, f = 1) => { const l = lay(c, f); return `translate(960 540) scale(${l.z}) translate(${-l.x} ${-l.y})`; };
export const cssT = (c, f = 1) => { const l = lay(c, f); return {transformOrigin: '0 0', transform: `translate(960px,540px) scale(${l.z}) translate(${-l.x}px,${-l.y}px)`}; };

// T.focus-context: darken the frame except a soft pool around a screen point (light leads the eye)
export const Spotlight = ({id = 'spot', x, y, r, dim, color = '8,6,4'}) => (
  <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0}}>
    <defs>
      <radialGradient id={id} gradientUnits="userSpaceOnUse" cx={x} cy={y} r={r}>
        <stop offset="0.35" stopColor={`rgb(${color})`} stopOpacity={0} />
        <stop offset="1" stopColor={`rgb(${color})`} stopOpacity={dim} />
      </radialGradient>
    </defs>
    <rect width={1920} height={1080} fill={`url(#${id})`} />
  </svg>);

// T.ignite-line: a line drawn along its true course with a bright head while it travels (world units, inside a world <g>)
export const IgniteLine = ({x1, y1, x2, y2, u, color, width = 3, dash, glow = 0, head = 10}) => {
  if (u <= 0) return null;
  const x = x1 + (x2 - x1) * u, y = y1 + (y2 - y1) * u;
  return (
    <g>
      {glow > 0 && <line x1={x1} y1={y1} x2={x} y2={y} stroke={color} strokeWidth={width * 4} opacity={glow} filter="url(#tglow)" />}
      <line x1={x1} y1={y1} x2={x} y2={y} stroke={color} strokeWidth={width} strokeDasharray={dash} />
      {u < 1 && <circle cx={x} cy={y} r={head} fill={color} opacity={0.9} filter="url(#tglow)" />}
    </g>);
};

// T.dimension: a measurement drawn on the object itself (top to bottom); no number unless the film has a sourced one
export const Dimension = ({x, y1, y2, u, color, width = 3, a = 9}) => {
  if (u <= 0) return null;
  const y = y1 + (y2 - y1) * u;
  return (
    <g fill={color} stroke={color} strokeWidth={width}>
      <line x1={x - a} x2={x + a} y1={y1} y2={y1} />
      <line x1={x} x2={x} y1={y1 + 2} y2={y} />
      <path d={`M${x - a * 0.8},${y1 + a * 1.4} L${x},${y1 + 1} L${x + a * 0.8},${y1 + a * 1.4} Z`} stroke="none" />
      {u >= 1 && <><line x1={x - a} x2={x + a} y1={y2} y2={y2} /><path d={`M${x - a * 0.8},${y2 - a * 1.4} L${x},${y2 - 1} L${x + a * 0.8},${y2 - a * 1.4} Z`} stroke="none" /></>}
    </g>);
};

// T.scan-reveal: a lit front sweeps across (dir 'down' | 'right'); returns the clip edge and draws the front
export const ScanFront = ({dir = 'down', at, from, to, color = '#ffe2a8', o = 1}) => (
  dir === 'down'
    ? <g opacity={o}><line x1={from} x2={to} y1={at} y2={at} stroke={color} strokeWidth={10} opacity={0.35} filter="url(#tglow)" /><line x1={from} x2={to} y1={at} y2={at} stroke={color} strokeWidth={2} /></g>
    : <g opacity={o}><line y1={from} y2={to} x1={at} x2={at} stroke={color} strokeWidth={10} opacity={0.35} filter="url(#tglow)" /><line y1={from} y2={to} x1={at} x2={at} stroke={color} strokeWidth={2} /></g>);

export const TDefs = () => (
  <defs>
    <filter id="tglow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5" /></filter>
  </defs>);

// keep a label (estimated width w) inside title safe
export const clampLabel = (x, y, w, align = 'left', safe = {x: 132, right: 1788, top: 96, bottom: 940}) => {
  const left = align === 'right' ? x - w : align === 'center' ? x - w / 2 : x;
  const dx = Math.max(safe.x - left, Math.min(0, safe.right - (left + w)));
  return [x + dx, Math.max(safe.top + 20, Math.min(safe.bottom, y))];
};
