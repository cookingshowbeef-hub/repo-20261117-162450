// Mechanism kit: primitives for showing how something works (flows, water table, layers, study design, colour coding).
// Style-free: colours/fonts come from gkit G or props, materials from texkit. Pure functions of t (deterministic).
import React from 'react';
import {G} from './gkit';

const cl = (u) => Math.min(1, Math.max(0, u));
export const mix = (a, b, u) => {   // hex colour lerp
  const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), A = p(a), B = p(b);
  return '#' + A.map((x, i) => Math.round(x + (B[i] - x) * cl(u)).toString(16).padStart(2, '0')).join('');
};
// T.color-coded-mechanism: element i of a chain takes its colour after the one before (start s, gap g, each d long)
export const dye = (t, i, s, g = 0.35, d = 0.5) => cl((t - s - i * g) / d);

// polyline helpers
const segs = (pts) => { let L = 0; const out = []; for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); out.push([L, l]); L += l; } return {out, L}; };
export const along = (pts, f) => {   // point at fraction f (0..1) of the polyline length
  const {out, L} = segs(pts), d = cl(f) * L;
  for (let i = 0; i < out.length; i++) { const [s, l] = out[i]; if (d <= s + l || i === out.length - 1) { const u = l ? (d - s) / l : 0; return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u]; } }
  return pts[0];
};
const ptsD = (pts) => pts.map((p, i) => `${i ? 'L' : 'M'}${p[0]},${p[1]}`).join(' ');

// T.flow: a path that draws on (u) and then carries moving dashes (water, sap, force, signal)
export const FlowPath = ({id, pts, u = 1, t, color = G.water.light, width = 4, dash = '14 12', speed = 60, o = 1}) => {
  if (u <= 0) return null;
  const d = ptsD(pts);
  return (
    <g opacity={o}>
      <mask id={id} maskUnits="userSpaceOnUse" x="0" y="0" width="1920" height="1080">
        <path d={d} pathLength={1000} stroke="#fff" strokeWidth={width + 8} fill="none" strokeDasharray={`${u * 1000} 1000`} strokeLinecap="round" />
      </mask>
      <path d={d} stroke={color} strokeWidth={width} fill="none" opacity={0.25} mask={`url(#${id})`} strokeLinecap="round" />
      <path d={d} stroke={color} strokeWidth={width} fill="none" strokeDasharray={dash} strokeDashoffset={-t * speed} mask={`url(#${id})`} strokeLinecap="round" />
    </g>);
};

// T.flow (beads): n particles travelling along a polyline, evenly spaced, looping
export const Beads = ({pts, n = 8, t, period = 3, r = 4, color = G.water.light, o = 1}) => (
  <g opacity={o}>{[...Array(n)].map((_, i) => { const f = ((t / period) + i / n) % 1, [x, y] = along(pts, f), e = Math.sin(Math.PI * f); return <circle key={i} cx={x} cy={y} r={r * (0.6 + 0.4 * e)} fill={color} opacity={0.35 + 0.65 * e} />; })}</g>);

// water table: wavy dashed line with the hydrogeology symbol (inverted triangle over two short lines) at x1
export const WaterTable = ({x1, x2, y, u = 1, t = 0, color = G.water.light, width = 2.5, amp = 3, o = 1}) => {
  if (u <= 0) return null;
  const xe = x1 + (x2 - x1) * u, n = Math.max(2, Math.round((xe - x1) / 16));
  const d = [...Array(n + 1)].map((_, j) => { const x = x1 + (xe - x1) * j / n; return `${j ? 'L' : 'M'}${x},${y + Math.sin(x * 0.045 + t * 1.6) * amp}`; }).join(' ');
  return (
    <g opacity={o} stroke={color} fill="none" strokeWidth={width}>
      <path d={d} strokeDasharray="10 7" />
      <path d={`M${x1 + 18},${y - 26} L${x1 + 38},${y - 26} L${x1 + 28},${y - 9} Z`} fill={color} stroke="none" />
      <line x1={x1 + 21} x2={x1 + 35} y1={y + 6} y2={y + 6} /><line x1={x1 + 24} x2={x1 + 32} y1={y + 11} y2={y + 11} />
    </g>);
};

// layered ground / tissue / structure: layers [{h, fill, filter, pattern}] stacked from y down; reveal 0..1 sweeps them in order
export const Strata = ({x, y, w, layers, reveal = 1, edge = G.ink}) => {
  let yy = y;
  return (
    <g>{layers.map((L, i) => {
      const r = cl(reveal * layers.length - i), top = yy; yy += L.h;
      if (r <= 0) return null;
      return (
        <g key={i} opacity={r}>
          <rect x={x} y={top} width={w} height={L.h} fill={L.fill} filter={L.filter ? `url(#${L.filter})` : undefined} />
          {L.pattern && <rect x={x} y={top} width={w} height={L.h} fill={`url(#${L.pattern})`} />}
          <line x1={x} x2={x + w * r} y1={top} y2={top} stroke={edge} strokeWidth={1.4} opacity={0.6} />
        </g>);
    })}</g>);
};

// study design / comparison grid (e.g. 2x2 experiment). reveal[r][c] 0..1 per cell; cell(r, c, box) draws the content.
// Headers are plain text here; use gkit Label/Kicker around it for the film's type.
export const StudyGrid = ({x, y, w, h, rows, cols, reveal, cell, mode = 'light', gap = 18, head = 54}) => {
  const cw = (w - head - gap * (cols.length - 1)) / cols.length, rh = (h - head - gap * (rows.length - 1)) / rows.length;
  const fg = G.fg[mode], hdr = {fontFamily: G.display, fontWeight: G.weight.label, fontSize: G.size.label, letterSpacing: G.track.label, fill: fg};
  return (
    <g>
      {cols.map((c, j) => <text key={'c' + j} x={x + head + j * (cw + gap) + cw / 2} y={y + head * 0.62} textAnchor="middle" style={hdr} opacity={cl(Math.max(...rows.map((_, i) => reveal[i][j])) * 3)}>{c}</text>)}
      {rows.map((r, i) => <text key={'r' + i} transform={`translate(${x + head * 0.62},${y + head + i * (rh + gap) + rh / 2}) rotate(-90)`} textAnchor="middle" style={hdr} opacity={cl(Math.max(...reveal[i]) * 3)}>{r}</text>)}
      {rows.map((_, i) => cols.map((__, j) => {
        const u = reveal[i][j], bx = x + head + j * (cw + gap), by = y + head + i * (rh + gap);
        if (u <= 0) return null;
        return (
          <g key={i + '-' + j} opacity={cl(u * 2)} transform={`translate(${bx + cw / 2},${by + rh / 2}) scale(${0.94 + 0.06 * cl(u)}) translate(${-cw / 2},${-rh / 2})`}>
            <rect x={0} y={0} width={cw} height={rh} fill="none" stroke={fg} strokeWidth={2} />
            {cell && cell(i, j, {w: cw, h: rh, u})}
          </g>);
      }))}
    </g>);
};

// legend: one meaning per colour, for the whole film
export const ColorKey = ({x, y, items, o = 1, mode = 'light', gap = 40}) => (
  <g opacity={o}>{items.map((it, i) => (
    <g key={i} transform={`translate(${x},${y + i * gap})`}>
      <rect x={0} y={-9} width={28} height={18} fill={it.color} />
      <text x={40} y={7} style={{fontFamily: G.text, fontWeight: 500, fontSize: G.size.callout * 0.85, fill: G.fg[mode]}}>{it.text}</text>
    </g>))}</g>);
