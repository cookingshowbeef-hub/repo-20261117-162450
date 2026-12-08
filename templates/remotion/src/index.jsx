import React, {useEffect, useLayoutEffect, useState} from 'react';
import {AbsoluteFill, Composition, continueRender, delayRender, registerRoot, staticFile} from 'remotion';
import {FILM} from './Film';
import {OVERLAYS} from './Overlays';
import {LEGACY} from './legacy';
import {FAMILIES} from './families';
import {FILM_EXTRA} from './custom';   // not ./film: Windows resolves it to Film.jsx
import {FONT_FILES, FONT_FAMILIES, ALLOW_FONT_FALLBACK} from './style';
import {fontPresent, probe} from './lib/qa';

// Fonts first: nothing is drawn until every font file of the style has loaded, so text measurement (lib/fit) uses the real
// font. A font file that fails to load, or an installed family that is not there, fails the render (no silent fallback),
// unless the style sets "allow_font_fallback": true for a deliberate test.
const useFonts = () => {
  const [h] = useState(() => delayRender('fonts'));
  const [ready, setReady] = useState(false);
  const [err, setErr] = useState(null);
  useEffect(() => {
    Promise.allSettled(FONT_FILES.map((x) => new FontFace(x.family, `url(${staticFile(x.file)})`, {weight: x.weight || 'normal', style: x.style || 'normal'})
      .load().then((f) => document.fonts.add(f)).catch((e) => { throw new Error(`${x.family} (${x.file}): ${e.message || e}`); })))
      .then((rs) => {
        const bad = rs.filter((r) => r.status === 'rejected').map((r) => r.reason.message);
        for (const f of FONT_FAMILIES) if (!f.files && !fontPresent(f.family)) bad.push(`${f.family} (slot ${f.slot}) is not installed`);
        if (bad.length) {
          console.warn(`FONT_MISSING ${bad.join(' | ')}`);
          if (!ALLOW_FONT_FALLBACK) setErr(bad.join(' | '));
        }
        setReady(true);
        continueRender(h);
      });
  }, [h]);
  if (err) throw new Error(`FONT_MISSING: ${err}  (put the file in public/fonts or fix the style's gfx.fonts)`);
  return ready;
};

const QaProbe = ({on}) => {
  useLayoutEffect(() => { if (on) probe(); });
  return null;
};

// registry: a V3 family (chapter, words, list, map, lower, title ...) when the graphic or the style names a layout variant,
// else the component of that kind (film-specific first, then the shared library, then the legacy one-offs)
export const pick = (p) => {
  const fam = FAMILIES[p.v3?.family || p.kind];
  if (fam) {
    const C = fam.render(p);
    if (C) return C;
  }
  return FILM_EXTRA[p.kind] || FILM[p.kind] || OVERLAYS[p.kind] || LEGACY[p.kind];
};

const Gfx = (p) => {
  const ready = useFonts();
  if (!ready) return null;
  const C = pick(p);
  return (
    <>
      {C ? <C {...p} /> : <AbsoluteFill style={{background: 'magenta'}} />}
      <QaProbe on={!!p.qa} />
    </>
  );
};
const Root = () => (
  <Composition id="Gfx" component={Gfx} fps={30} width={1920} height={1080} durationInFrames={90} defaultProps={{kind: 'title', dur: 4, at: [0]}}
    calculateMetadata={({props}) => ({durationInFrames: Math.max(1, Math.round(props.dur * 30))})} />   // 4K: renderMedia scale 2
);
registerRoot(Root);
