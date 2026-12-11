// The film's edit style for the graphics: src/style.json is written by the engine from styles/<film.json "style">.json
// (doc.py <prj> gfx / new). Change the look in the style or in film.json "gfx", not here.
import {Easing} from 'remotion';
import S from './style.json';

const P = S.palette || {};
const fam = (f, d) => (f ? `"${f.family}", ${f.fallback || d}` : d);
export const PAL = {text: '#EEF1F4', dim: '#AEB8C2', accent: '#6FAEDB', accent_text: '#A9D6F5', danger: '#E0563F', danger_text: '#EE6A50',
  warm: '#E8A15A', bg: '#0B0E12', land: '#1E252D', sea: '#0B0E12', ...P};
const F = S.fonts || {};
// V3.0-rc2: typography by role, one decision per film (docpipe/style.py font_roles writes them into style.json):
// display (titles, big numbers), body (labels, captions), editorial (quotes, italics), data (figures, codes). The old slot
// names are the same fonts (sans/text = body, serif = editorial, mono = data), so every component follows the art direction.
// V3 Native: no named fallback font (no Jost / Georgia / Courier New): a role the style.json lacks falls to the generic CSS family
// and the font gate reports it (FONT_MISSING / FONT_ROLE_MISSING). doc.py writes the roles (docpipe/style.py font_roles).
export const SANS = fam(F.body || F.sans, 'sans-serif'), SERIF = fam(F.editorial || F.serif, 'serif'), MONO = fam(F.data || F.mono, 'monospace');
export const ROLE = {display: F.display ? fam(F.display, SANS) : SANS, body: SANS, editorial: SERIF, data: MONO};
export const DISPLAY = ROLE.display;
export const FAMILY = {display: F.display ? fam(F.display, SANS) : null, text: F.text || F.body ? fam(F.text || F.body, SANS) : null};   // V3 slots (Style Resolver)
// one FontFace per file (roles and their alias slots share the same font: load it once)
export const FONT_FILES = [...new Map(Object.values(F).flatMap((f) => (f.files || []).map((x) => ({family: f.family, ...x})))
  .map((x) => [`${x.family}|${x.file}|${x.weight || ''}|${x.style || ''}`, x])).values()];
// every family the style names (files or installed in Windows): checked before rendering, no silent fallback (V3)
export const FONT_FAMILIES = Object.entries(F).map(([slot, f]) => ({slot, family: f.family, files: (f.files || []).length}));
const M = S.motion || {};
export const OUT = Easing.bezier(...(M.ease_out || [0.16, 1, 0.3, 1]));
export const INOUT = Easing.bezier(...(M.ease_inout || [0.65, 0, 0.35, 1]));
export const RISE = {dy: 22, blur: 7, len: 0.9, ...(M.rise || {})};
const TRACK = M.tracking ?? 1;
export const em = (x) => `${(x * TRACK).toFixed(3)}em`;            // letter-spacing scaled by the style's tracking
export const TRACKING = TRACK;
export const SH = S.text_shadow ?? '0 2px 22px rgba(0,0,0,0.75), 0 1px 3px rgba(0,0,0,0.6)';
export const GRAIN_K = (S.grain ?? 0.06) / 0.06;                    // film grain relative to the house default
export const SCRIM = S.scrim ?? 1;                                    // darkness of the scrims behind text on footage
export const ALLOW_FONT_FALLBACK = !!S.allow_font_fallback;           // only for a deliberate test: a missing font fails the render
