// Graphic kit: the parts every graphic of ONE film shares, whatever its skill/style (claude/skills/documentary-graphics).
// Type, palette, labels, leaders/callouts, numbered badges, source note, scientific disclaimer. A skill changes materials,
// light, depth and layout, never these. Light mode (paper, diorama, map) and dark mode (cinematic, photo).
// The values below are a neutral start (Jakarta's approved set): a film calls configure({...}) once at the top of its
// custom file to set its own fonts/colours. Fonts must also be in film.json gfx.fonts (any slot name loads).
import React from 'react';
import {ROLE} from '../style';

// fonts: the film's roles (style.json, docpipe/style.py font_roles), not a fixed set; configure() can still override per film
export const G = {
  display: ROLE.display, text: ROLE.body, mono: ROLE.data, editorial: ROLE.editorial,
  paper: '#efe6d4', ink: '#1c2427',
  accent: {light: '#b4522a', dark: '#ffcf7a'},       // the key message, elevation, numbered badges
  water: {light: '#2f7d93', dark: '#bfe3ea'},        // a second semantic colour (water, a second series)
  fg: {light: '#1c2427', dark: '#f6efe2'},
  plate: {light: 'rgba(246,241,231,0.9)', dark: 'rgba(22,18,14,0.66)'},
  note: {light: '#4a5356', dark: 'rgba(246,239,226,0.86)'},
  size: {kicker: 24, headline: 84, label: 24, key: 32, callout: 26, note: 22, badge: 24, data: 72},
  weight: {kicker: 700, headline: 800, label: 700, key: 800, callout: 500, note: 400, data: 700},
  track: {kicker: '0.3em', label: '0.22em', key: '0.1em'},
  safe: {x: 132, top: 96, noteTop: 950, right: 1788},
  leader: 2, dot: 5,
};
// shallow per key, one level deep for {light, dark} / size / weight objects
export const configure = (o = {}) => {
  for (const [key, v] of Object.entries(o)) G[key] = v && typeof v === 'object' && !Array.isArray(v) && typeof G[key] === 'object' ? {...G[key], ...v} : v;
  return G;
};
const shadow = (mode) => (mode === 'dark' ? '0 2px 12px rgba(0,0,0,0.6)' : 'none');
export const estW = (s, size = G.size.label) => String(s).length * size * 0.82 + 20;   // rough plate width for clamping

export const Kicker = ({mode = 'light', o = 1, children, top = G.safe.top, left = G.safe.x}) => (
  <div style={{position: 'absolute', left, top, opacity: o, fontFamily: G.display, fontWeight: G.weight.kicker, fontSize: G.size.kicker, letterSpacing: G.track.kicker, color: G.accent[mode], textShadow: shadow(mode)}}>{children}</div>);

export const Headline = ({mode = 'light', o = 1, y = 0, children, top = G.safe.top + 40, left = G.safe.x, width = 1100, size = G.size.headline}) => (
  <div style={{position: 'absolute', left, top, width, opacity: o, transform: `translateY(${y}px)`, fontFamily: G.display, fontWeight: G.weight.headline, fontSize: size, lineHeight: 0.98, color: G.fg[mode], textShadow: mode === 'dark' ? '0 3px 18px rgba(0,0,0,0.55)' : 'none'}}>{children}</div>);

// label on a plate; k = the one message of the shot (accent colour, larger). align: where (x, y) sits on the plate
export const Label = ({mode = 'light', x, y, o = 1, k = false, align = 'left', children}) => (
  <div style={{position: 'absolute', left: x, top: y, opacity: o, transform: `translate(${align === 'right' ? '-100%' : align === 'center' ? '-50%' : '0'}, -50%)`,
    padding: k ? '6px 14px' : '5px 10px', background: G.plate[mode], whiteSpace: 'nowrap',
    fontFamily: G.display, fontWeight: k ? G.weight.key : G.weight.label, fontSize: k ? G.size.key : G.size.label, letterSpacing: k ? G.track.key : G.track.label,
    color: k ? G.accent[mode] : G.fg[mode]}}>{children}</div>);

// leader: anchor dot -> label edge; u draws it on (0..1). Goes inside an <svg>.
export const Leader = ({mode = 'light', x1, y1, x2, y2, o = 1, u = 1}) => (
  <g opacity={o}>
    <line x1={x1} y1={y1} x2={x1 + (x2 - x1) * u} y2={y1 + (y2 - y1) * u} stroke={G.fg[mode]} strokeWidth={G.leader} />
    <circle cx={x1} cy={y1} r={G.dot} fill={G.fg[mode]} />
  </g>);

export const Badge = ({mode = 'light', x, y, n, o = 1, s = 1}) => (
  <g opacity={o} transform={`translate(${x},${y}) scale(${s})`}>
    <circle r={19} fill={G.accent[mode]} />
    <text y={8} textAnchor="middle" fill={mode === 'dark' ? G.ink : G.paper} fontFamily={G.display} fontWeight={800} fontSize={G.size.badge}>{n}</text>
  </g>);

export const CalloutText = ({mode = 'light', x, y, w = 360, o = 1, children}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, opacity: o, fontFamily: G.text, fontWeight: G.weight.callout, fontSize: G.size.callout, lineHeight: 1.18, color: G.fg[mode], textShadow: shadow(mode)}}>{children}</div>);

// a big number with its unit; only sourced numbers (FACT_CHECK)
export const DataNumber = ({mode = 'light', x, y, o = 1, value, unit, align = 'left', size = G.size.data, k = true}) => (
  <div style={{position: 'absolute', left: x, top: y, opacity: o, transform: `translate(${align === 'right' ? '-100%' : align === 'center' ? '-50%' : '0'}, -50%)`, whiteSpace: 'nowrap',
    fontFamily: G.display, fontWeight: G.weight.data, fontSize: size, lineHeight: 1, color: k ? G.accent[mode] : G.fg[mode], textShadow: shadow(mode), fontVariantNumeric: 'tabular-nums'}}>
    {value}{unit && <span style={{fontSize: size * 0.4, marginLeft: size * 0.12, letterSpacing: '0.08em', fontWeight: G.weight.label}}>{unit}</span>}
  </div>);

// one line, bottom-left, title-safe: "<disclaimer> · <source>"
export const Note = ({mode = 'light', o = 1, children}) => (
  <div style={{position: 'absolute', left: G.safe.x, top: G.safe.noteTop, opacity: o, fontFamily: G.text, fontSize: G.size.note, color: G.note[mode], textShadow: shadow(mode), whiteSpace: 'nowrap'}}>{children}</div>);

export const DISCLAIMER = {schematic: 'Schematic · not to scale', diorama: 'Schematic diorama · not to scale · no measured heights',
  cutaway: 'Schematic cutaway · not to scale', illustration: 'Scientific illustration · not measured data', experiment: 'Schematic of the study design'};
