// END family (closing card, identity, level 1). Props: lines (closing sentences), title, subtitle.
//   epigraph  the closing lines one after another in the editorial role, each stepping back as the next arrives, then the
//             film title in the display role; the frame darkens slowly to black
//   credit    split: the closing statement large on the left (display), the film title block on the right behind a rule
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Env, Txt, In, Line, rgba, k, useT, W, H} from './kit';

const beats = (at, n, a, dur) => Array.from({length: n}, (_, i) => at[i + 1] ?? a + 0.4 + i * Math.min(2.6, (dur * 0.55) / Math.max(n, 1)));

const Epigraph = ({S, dur, at, lines = [], title, subtitle}) => {
  const t = useT(), a = at[0] ?? 0;
  const b = beats(at, lines.length, a, dur);
  const tt = Math.max((b[b.length - 1] ?? a) + 3.0, dur * 0.55);   // the last line holds, the title takes the closing half
  const dark = k(t, a, dur, 0.55, 0.92, S.ease.inout);
  return (
    <Env S={S} dur={dur}>
      <AbsoluteFill style={{background: `rgba(0,0,0,${dark})`}} />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', textAlign: 'center'}}>
        {lines.map((l, i) => {
          const back = i < lines.length - 1 ? k(t, b[i + 1], b[i + 1] + 0.8, 1, 0.42, S.ease.inout) : 1;
          const fade = 1 - k(t, tt - 0.6, tt + 0.4, 0, 1, S.ease.inout);
          return <div key={i} style={{opacity: back * fade, maxWidth: W - 2 * S.safe.x}}><In S={S} at={b[i]} len={1.2}>
            <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: S.px('head') * 0.72, lineHeight: 1.3, color: S.pal.text, margin: `${S.space.gap * 0.4}px 0`}}>{l}</div></In></div>;
        })}
      </AbsoluteFill>
      {title && <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', textAlign: 'center', opacity: k(t, tt, tt + 1.2, 0, 1, S.ease.out)}}>
        <div style={{fontFamily: S.font.display, fontWeight: 800, fontSize: Math.min(S.px('title'), 150), letterSpacing: `${0.22 - 0.1 * k(t, tt, tt + 3, 0, 1, S.ease.out)}em`, color: S.pal.text}}>{title}</div>
        <Line S={S} at={tt + 0.6} w={260} style={{margin: `${S.space.gap}px auto`}} />
        {subtitle && <Txt S={S} r="caption" at={tt + 1.0} color={S.pal.dim} align="center" style={{fontFamily: S.font.data, fontSize: S.px('label') * 1.15, letterSpacing: '0.16em'}}>{subtitle}</Txt>}
      </AbsoluteFill>}
    </Env>
  );
};

const Credit = ({S, dur, at, lines = [], title, subtitle}) => {
  const t = useT(), a = at[0] ?? 0;
  const b = beats(at, lines.length, a, dur);
  const split = W * 0.6;
  return (
    <Env S={S} dur={dur}>
      <AbsoluteFill style={{background: `linear-gradient(90deg, ${rgba(S.pal.bg, 0.9)} 0%, ${rgba(S.pal.bg, 0.75)} 60%, ${rgba(S.pal.bg, 0.92)} 100%)`}} />
      <div style={{position: 'absolute', left: S.safe.x, top: H * 0.3, width: split - S.safe.x - 80}}>
        {lines.map((l, i) => <Txt key={i} S={S} r="head" at={b[i]} maxWidth={split - S.safe.x - 80} maxLines={2}
          style={{marginBottom: S.space.gap * 0.8, fontWeight: 700}} color={i === lines.length - 1 ? S.pal.text : S.pal.dim}>{l}</Txt>)}
      </div>
      <div style={{position: 'absolute', left: split, top: H * 0.28}}><Line S={S} at={a + 0.6} h={H * 0.44} len={1.2} /></div>
      <div style={{position: 'absolute', left: split + 60, top: H * 0.42}}>
        {title && <Txt S={S} r="title" at={(b[b.length - 1] ?? a) + 1.2} maxWidth={W - split - 60 - S.safe.x} style={{fontWeight: 800, letterSpacing: '0.06em'}}>{title}</Txt>}
        {subtitle && <Txt S={S} r="caption" at={(b[b.length - 1] ?? a) + 1.8} color={S.pal.dim} style={{fontFamily: S.font.data, letterSpacing: '0.14em', marginTop: S.space.gap}}>{subtitle}</Txt>}
      </div>
    </Env>
  );
};

export const END = {epigraph: Epigraph, credit: Credit};
