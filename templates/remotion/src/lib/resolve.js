// Style Resolver (V3). One place where the film's style becomes design tokens for every graphic, shared or custom.
// Order (later wins): DEFAULT tokens <- style.json "design" (from styles/<name>.json gfx.design + film.json gfx.design)
//   <- design.families[overlay.style_family] <- design.references[overlay.reference_id] <- overlay.tokens.
// A component declares the token groups it reads (registry.json "supports"). Tokens the style sets in a group a component
// does not read are not reported anywhere yet (there is no report module): check registry.json "supports" when one seems ignored.
// Colours stay in style.json "palette" (PAL in ./style.js); this file adds layout, type scale, weights, spacing, safe areas,
// strokes, opacities, background treatment, hierarchy, depth, motion timing/easing, shadows and the layout variant.
import {Easing} from 'remotion';
import S from '../style.json';
import {PAL, SANS, SERIF, MONO, FAMILY, ROLE} from '../style';

export const W = 1920, H = 1080;

export const DEFAULT = {
  type: {
    // slots name the film's font roles (display | body | editorial | data); sans/serif/mono/text are the old names, kept as aliases
    title_slot: 'display', head_slot: 'display', body_slot: 'body', label_slot: 'body', number_slot: 'display',
    title_weight: 700, head_weight: 600, body_weight: 400, label_weight: 600, number_weight: 700,
    title_italic: false, head_italic: false, body_italic: false,
    scale: 1.0,                      // multiplies every size below
    title: 128, head: 92, sub: 46, body: 40, label: 26, caption: 22, number: 150,
    min: 28, title_min: 56,          // minimum readable sizes (px at 1080p)
    label_case: 'upper', label_tracking: 0.32, title_tracking: 0.04, line_height: 1.1,
  },
  space: {margin_x: 120, margin_y: 90, gap: 24, pad: 28, safe_action: 0.05, safe_title: 0.10, max_lines_title: 3, max_lines: 3},
  stroke: {hair: 1.5, line: 2, bold: 4},
  opacity: {scrim: 0.78, panel: 0.84, muted: 0.6, grid: 0.22, dim_item: 0.35},
  background: 'scrim',               // scrim | panel | band | plate | none
  hierarchy: 'size',                 // size | weight | color: what separates the main line from the rest
  depth: 1,                          // 0 flat · 1 soft shadow · 2 layered parallax · 3 layered + atmosphere
  density: 'balanced',               // airy | balanced | dense
  shadow: {text: null, panel: '0 12px 60px rgba(0,0,0,0.5)'},
  motion: {in: 0.9, out: 0.5, stagger: 0.35, style: 'rise', ease_out: null, ease_inout: null},   // rise | wipe | snap | type | draw
  variants: {},                      // default layout variant per family: {chapter: 'cinematic-editorial', list: 'causal-flow', ...}
  material: {water: '#3E7FB0', sand: '#B89A6A', clay: '#6E5A48', ground: '#2A2F35', concrete: '#9AA3AB', vegetation: '#3E6B4A'},
};

const isObj = (x) => x && typeof x === 'object' && !Array.isArray(x);
export const merge = (a, b) => {
  if (!isObj(b)) return b === undefined ? a : b;
  const o = {...a};
  for (const [k, v] of Object.entries(b)) o[k] = isObj(v) && isObj(a?.[k]) ? merge(a[k], v) : v;
  return o;
};

export const DESIGN = S.design ? merge(DEFAULT, S.design) : null;          // null: a film without a V3 design -> legacy look

// a slot names a font role; the old slot names are aliases of the same roles. A role the style does not define is an error,
// not a silent swap: the font gate reports it (FONT_MISSING) at render time
const ALIAS = {sans: 'body', text: 'body', serif: 'editorial', mono: 'data'};
const slot = (name) => {
  const r = ALIAS[name] || name;
  const f = r === 'display' ? FAMILY.display : r === 'body' ? (FAMILY.text || SANS) : ROLE[r];
  if (!f && typeof console !== 'undefined') console.warn(`FONT_MISSING type slot "${name}" is not defined in the style's font roles`);
  return f || SANS;
};

/** tokens for one graphic. v3 = overlay meta (style_family, reference_id, layout_variant, tokens, presentation_mode ...). */
export const resolve = (family, v3 = {}) => {
  let d = DESIGN || DEFAULT;
  if (v3.style_family && d.families?.[v3.style_family]) d = merge(d, d.families[v3.style_family]);
  if (v3.reference_id && d.references?.[v3.reference_id]) d = merge(d, d.references[v3.reference_id]);
  if (v3.tokens) d = merge(d, v3.tokens);
  // density: airy | balanced | dense scales the spacing tokens (gap, pad) so the same layout breathes or tightens
  const dk = {airy: 1.3, balanced: 1, dense: 0.75}[d.density] ?? 1;
  if (dk !== 1) d = merge(d, {space: {gap: Math.round(d.space.gap * dk), pad: Math.round(d.space.pad * dk)}});
  const t = d.type, sc = t.scale || 1;
  const M = d.motion;
  return {
    ...d,
    variant: v3.layout_variant || d.variants?.[family] || null,
    pal: PAL,
    font: {title: slot(t.title_slot), head: slot(t.head_slot), body: slot(t.body_slot), label: slot(t.label_slot), number: slot(t.number_slot),
      display: slot('display'), editorial: slot('editorial'), data: slot('data'),
      sans: SANS, serif: SERIF, mono: MONO, text: FAMILY.text || SANS},
    px: (name) => Math.round((t[name] ?? name) * sc),                       // a size token in px at the style's scale
    min: Math.round(t.min * sc), title_min: Math.round(t.title_min * sc),
    safe: {x: W * d.space.safe_title, y: H * d.space.safe_title, ax: W * d.space.safe_action, ay: H * d.space.safe_action},
    ease: {out: M.ease_out ? Easing.bezier(...M.ease_out) : Easing.bezier(0.16, 1, 0.3, 1), inout: M.ease_inout ? Easing.bezier(...M.ease_inout) : Easing.bezier(0.65, 0, 0.35, 1)},
    v3,
  };
};
