// Shared primitives for every graphic (one copy; families/ and src/custom import them; the old Film.jsx / Overlays.jsx that
// also did are in templates/legacy_remotion).
// The two scrim/rule sets keep the exact look of the two original libraries (F = Film.jsx / POLE OF COLD, O = Overlays.jsx /
// PAGPAG), so films built on them render pixel-identical (checked by tools/gfx_qa.py diff against the V2 baseline).
import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {PAL, OUT, INOUT, RISE, em, SH, GRAIN_K, SCRIM, SANS} from '../style';

export const FPS = 30;
export const k = (t, a, b, from = 0, to = 1, e = OUT) => (
  b <= a ? (t >= b ? to : from) : interpolate(t, [a, b], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: e})
);
export const useT = () => useCurrentFrame() / FPS;
export const fadeOut = (t, dur, len = 0.6) => 1 - k(t, dur - len, dur, 0, 1, INOUT);

export const Env = ({dur, children, fin = 0.4, fout = 0.5, bg}) => {
  const t = useT();
  return <AbsoluteFill style={{background: bg, opacity: Math.min(k(t, 0, fin, 0, 1, INOUT), 1 - k(t, dur - fout, dur, 0, 1, INOUT))}}>{children}</AbsoluteFill>;
};
export const Rise = ({at = 0, children, style, dy = RISE.dy, blur = RISE.blur, len = RISE.len}) => {
  const u = k(useT(), at, at + len);
  return <div style={{opacity: u, transform: `translateY(${(1 - u) * dy}px)`, filter: `blur(${(1 - u) * blur}px)`, textShadow: SH, ...style}}>{children}</div>;
};
export const Kicker = ({at = 0, children, color = PAL.accent_text, size = 26}) => (
  <Rise at={at} style={{fontFamily: SANS, fontWeight: 500, fontSize: size, letterSpacing: em(0.42), color}}>{children}</Rise>
);
export const RuleF = ({at = 0, w = 80, color = PAL.accent, style}) => <div style={{width: w * k(useT(), at, at + 0.8), height: 2, background: color, ...style}} />;
export const RuleO = ({at = 0, w = 80, color = PAL.accent, style}) => {
  const t = useT();
  return <div style={{width: w * k(t, at, at + 0.8), height: 2, background: color, boxShadow: '0 1px 6px rgba(0,0,0,0.5)', ...style}} />;
};
export const Grain = ({o: o0 = 0.06}) => {
  const o = o0 * GRAIN_K;
  const seed = Math.floor(useCurrentFrame() / 2);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <svg width="1920" height="1080" style={{position: 'absolute', opacity: o, mixBlendMode: 'screen'}}>
        <filter id={`g${seed}`}><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={seed} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width="1920" height="1080" filter={`url(#g${seed})`} />
      </svg>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse 75% 70% at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%)'}} />
    </AbsoluteFill>
  );
};
// ---- scrims, F set (Film.jsx)
export const ScrimLeftF = ({w = 62, o = 0.78 * SCRIM}) => (
  <AbsoluteFill style={{background: `linear-gradient(90deg, rgba(0,0,0,${o}) 0%, rgba(0,0,0,${o * 0.6}) ${w * 0.55}%, rgba(0,0,0,0) ${w}%)`}} />
);
export const ScrimRightF = ({o = 0.78 * SCRIM}) => (
  <AbsoluteFill style={{background: `linear-gradient(270deg, rgba(0,0,0,${o}) 0%, rgba(0,0,0,${o * 0.6}) 32%, rgba(0,0,0,0) 60%)`}} />
);
export const ScrimTopF = ({o = 0.7 * SCRIM}) => (
  <AbsoluteFill style={{background: `linear-gradient(180deg, rgba(0,0,0,${o}) 0px, rgba(0,0,0,${o}) 160px, rgba(0,0,0,0) 330px)`}} />
);
// ---- scrims, O set (Overlays.jsx)
export const ScrimLeftO = ({w = 64, o = 0.78 * SCRIM}) => (
  <AbsoluteFill style={{background: `linear-gradient(90deg, rgba(0,0,0,${o}) 0%, rgba(0,0,0,${o * 0.6}) ${w * 0.55}%, rgba(0,0,0,0) ${w}%)`}} />
);
export const ScrimRightO = ({o = 0.75 * SCRIM}) => (
  <AbsoluteFill style={{background: `linear-gradient(270deg, rgba(0,0,0,${o}) 0%, rgba(0,0,0,${o * 0.6}) 30%, rgba(0,0,0,0) 58%)`}} />
);
export const ScrimTopO = ({h = 330, o = 0.74 * SCRIM}) => (
  <AbsoluteFill style={{background: `linear-gradient(180deg, rgba(0,0,0,${o}) 0px, rgba(0,0,0,${o}) ${h * 0.58}px, rgba(0,0,0,${o * 0.35}) ${h * 0.8}px, rgba(0,0,0,0) ${h}px)`}} />
);
export const ScrimCenterO = ({o = 0.55 * SCRIM}) => (
  <AbsoluteFill style={{background: `radial-gradient(ellipse 70% 60% at 50% 50%, rgba(0,0,0,${o}) 0%, rgba(0,0,0,${o * 0.55}) 55%, rgba(0,0,0,${o * 0.25}) 100%)`}} />
);
