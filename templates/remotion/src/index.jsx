import React, {useEffect, useLayoutEffect, useState} from 'react';
import {AbsoluteFill, Composition, continueRender, delayRender, registerRoot, staticFile} from 'remotion';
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
    Promise.allSettled(FONT_FILES.map((x) => new FontFace(x.family, `url("${staticFile(x.file)}")`, {weight: String(x.weight || 'normal'), style: x.style || 'normal'})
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

// V3 Native: a V3 family (title, end, chapter, words, list, map, lower) when overlays.json routed the row to one, else the
// film's own composition (src/custom). There is no legacy component: an unrouted kind draws a visible NEEDS_DESIGN frame.
export const pick = (p) => {
  if (!p.v3?.family && FILM_EXTRA[p.kind]) return FILM_EXTRA[p.kind];
  const fam = FAMILIES[p.v3?.family || p.kind];
  if (fam) {
    const C = fam.render(p);
    if (C) return C;
  }
  return FILM_EXTRA[p.kind];
};

const NeedsDesign = ({kind}) => {
  console.warn(`NEEDS_DESIGN no V3 family or custom composition draws kind "${kind}"`);
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', border: '6px dashed #E0563F', color: '#E0563F', fontFamily: 'sans-serif', fontSize: 40}}>
      NEEDS DESIGN · {kind}</AbsoluteFill>
  );
};

const Gfx = (p) => {
  const ready = useFonts();
  if (!ready) return null;
  const C = pick(p);
  return (
    <>
      {C ? <C {...p} /> : <NeedsDesign kind={p.kind} />}
      <QaProbe on={!!p.qa} />
    </>
  );
};
const Root = () => (
  <Composition id="Gfx" component={Gfx} fps={30} width={1920} height={1080} durationInFrames={90} defaultProps={{kind: 'title', dur: 4, at: [0]}}
    calculateMetadata={({props}) => ({durationInFrames: Math.max(1, Math.round(props.dur * 30))})} />   // 4K: renderMedia scale 2
);
registerRoot(Root);
