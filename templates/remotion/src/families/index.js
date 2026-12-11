// V3 adaptive families. A graphic uses a family layout when it names one (overlay meta layout_variant) or when it is a V3
// row (has meta, p.v3) and the film's style sets a default variant for that family (design.variants) and the film has no
// component of its own for the kind. Rows written before V3 carry the old props, so they keep the old component.
// V3.0-rc2: in a "gfx_routing": "v3" film doc.py overlays writes family + layout_variant (or legacy) into p.v3 for every row.
// Otherwise render() returns null and the legacy component of that kind is used (old films and old specs look the same).
// An unknown variant is never swapped for another layout: it renders a visible error and warns UNKNOWN_VARIANT (a QA blocker).
import React from 'react';
import {resolve, DESIGN} from '../lib/resolve';
import {FILM_EXTRA} from '../custom';
import {CHAPTER} from './chapter';
import {WORDS} from './words';
import {LIST} from './list';
import {MAP} from './map';
import {LOWER} from './lower';
import {TITLE} from './title';
import {END} from './end';
import REGISTRY from './registry.json';

const LAYOUTS = {title: TITLE, end: END, chapter: CHAPTER, words: WORDS, list: LIST, map: MAP, lower: LOWER};

const Unknown = ({family, variant}) => {
  console.warn(`UNKNOWN_VARIANT ${family}/${variant} (known: ${Object.keys(LAYOUTS[family]).join(', ')})`);
  return (
    <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', border: '6px dashed #E0563F',
      color: '#E0563F', fontFamily: 'sans-serif', fontSize: 40}}>UNKNOWN LAYOUT {family}/{variant}</div>
  );
};

// one wrapper per family/variant (stable across frames: a new component type each frame would remount every frame)
const CACHE = {};
const wrapper = (name, variant) => {
  const key = `${name}/${variant}`;
  if (CACHE[key]) return CACHE[key];
  const C = LAYOUTS[name][variant];
  CACHE[key] = C
    ? (props) => {
      const v3 = props.v3 || {};
      const S = React.useMemo(() => resolve(name, {...v3, layout_variant: variant}), [JSON.stringify(v3)]);
      return <C {...props} at={props.at || []} S={S} />;
    }
    : () => <Unknown family={name} variant={variant} />;
  return CACHE[key];
};

const family = (name) => ({
  render(p) {
    const v3 = p.v3 || {};
    if (v3.legacy) return null;                          // the engine routed this row to the old component on purpose
    const explicit = v3.layout_variant;
    const fromStyle = DESIGN?.variants?.[name];
    if (!explicit && (!fromStyle || !p.v3 || FILM_EXTRA[p.kind])) return null;
    return wrapper(name, explicit || fromStyle);
  },
});

export const FAMILIES = Object.fromEntries(Object.keys(LAYOUTS).map((n) => [n, family(n)]));
export {REGISTRY, LAYOUTS};
