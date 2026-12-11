// LOWER family (identity, level 1). Who/where/what labels on footage. Props: name (main line), role (second line),
// place, coords [lon, lat], date, species / latin (scientific-label), side ("left" | "right").
//   minimal           a rule and two lines, no backing
//   editorial         a band behind the text, kicker label above, the main line in the head role, an accent tab
//   geographic        place + coordinates readout + small compass tick, mono numbers
//   scientific-label  specimen tag: common name, italic latin name, a measured scale tick, a code
//   stamp             {text, sub}  a time / place / file stamp typed on in the data role at the top left, a thin frame
import React from 'react';
import {Env, Txt, Line, Backdrop, rgba, k, useT, W, H} from './kit';

// the old lower row passed {text, sub}: accepted as name / role
const alias = (C) => ({text, sub, ...p}) => <C {...p} name={p.name ?? text} role={p.role ?? sub} />;
const pos = (S, side, w) => (side === 'right' ? {right: S.space.margin_x, width: w, textAlign: 'right'} : {left: S.space.margin_x, width: w});

const Minimal = ({S, dur, at, name, role, side}) => {
  const a = at[0] ?? 0;
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="bottom" kind={S.background === 'scrim' ? 'scrim' : 'none'} />
      <div style={{position: 'absolute', bottom: S.space.margin_y + 30, ...pos(S, side, W * 0.5)}}>
        <Line S={S} at={a} w={90} style={{marginBottom: S.space.gap * 0.6, ...(side === 'right' ? {marginLeft: 'auto'} : {})}} />
        <Txt S={S} r="sub" at={a + 0.15} maxWidth={W * 0.5} maxLines={2} align={side === 'right' ? 'right' : undefined} style={{fontStyle: 'normal'}}>{name}</Txt>
        {role && <Txt S={S} r="caption" at={a + 0.35} color={S.pal.dim} maxWidth={W * 0.5} align={side === 'right' ? 'right' : undefined}>{role}</Txt>}
      </div>
    </Env>
  );
};

const Editorial = ({S, dur, at, name, role, kicker, side}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const y = H - M.margin_y - 170;
  const u = k(t, a, a + 0.6, 0, 1, S.ease.out);
  return (
    <Env S={S} dur={dur}>
      <div style={{position: 'absolute', left: 0, top: y - M.pad, width: W * 0.62 * u, height: 170 + 2 * M.pad,
        background: `linear-gradient(90deg, ${rgba(S.pal.bg, S.opacity.panel)} 0%, ${rgba(S.pal.bg, S.opacity.panel * 0.85)} 70%, ${rgba(S.pal.bg, 0)} 100%)`}} />
      <div style={{position: 'absolute', left: M.margin_x - 28, top: y, width: S.stroke.bold * 2, height: 170 * u, background: S.pal.accent}} />
      <div style={{position: 'absolute', left: M.margin_x, top: y, width: W * 0.52}}>
        {kicker && <Txt S={S} r="label" at={a + 0.2} color={S.pal.accent_text}>{kicker}</Txt>}
        <Txt S={S} r="head" at={a + 0.3} maxWidth={W * 0.52} maxLines={1} style={{fontSize: S.px('head') * 0.62, marginTop: 6}}>{name}</Txt>
        {role && <Txt S={S} r="sub" at={a + 0.5} color={S.pal.dim} maxWidth={W * 0.52} maxLines={1}>{role}</Txt>}
      </div>
    </Env>
  );
};

const Geographic = ({S, dur, at, name, place, coords, date, side}) => {
  const t = useT(), a = at[0] ?? 0;
  const [lon, lat] = coords || [];
  const c = lat == null ? '' : `${Math.abs(lat).toFixed(4)}°${lat >= 0 ? 'N' : 'S'}  ${Math.abs(lon).toFixed(4)}°${lon >= 0 ? 'E' : 'W'}`;
  const rot = 40 * (1 - k(t, a, a + 1.2, 0, 1, S.ease.out));
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="bottom" />
      <div style={{position: 'absolute', bottom: S.space.margin_y + 20, ...pos(S, side, W * 0.55), display: 'flex', gap: 26, alignItems: 'flex-end'}}>
        <svg width={64} height={64} style={{flex: 'none', opacity: k(t, a, a + 0.5), transform: `rotate(${rot}deg)`}}>
          <circle cx={32} cy={32} r={28} fill="none" stroke={rgba(S.pal.text, 0.6)} strokeWidth={S.stroke.hair} />
          <path d="M32 6 L38 32 L32 28 L26 32 Z" fill={S.pal.warm} /><path d="M32 58 L38 32 L32 36 L26 32 Z" fill={rgba(S.pal.text, 0.5)} />
        </svg>
        <div>
          <Txt S={S} r="caption" at={a + 0.2} color={S.pal.accent_text} style={{fontFamily: S.font.mono, letterSpacing: '0.06em', textTransform: 'none'}}>{[c, date].filter(Boolean).join('   ')}</Txt>
          <Txt S={S} r="head" at={a + 0.35} maxWidth={W * 0.45} maxLines={1} style={{fontSize: S.px('head') * 0.55, marginTop: 4}}>{name || place}</Txt>
          {name && place && <Txt S={S} r="label" at={a + 0.55} color={S.pal.dim} maxWidth={W * 0.45}>{place}</Txt>}
        </div>
      </div>
    </Env>
  );
};

const ScientificLabel = ({S, dur, at, name, latin, code, scale, side}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const u = k(t, a + 0.4, a + 1.2, 0, 1, S.ease.out);
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="bottom" />
      <div style={{position: 'absolute', bottom: M.margin_y + 20, ...pos(S, side, 640), borderLeft: side === 'right' ? 'none' : `${S.stroke.line}px solid ${rgba(S.pal.text, 0.7)}`,
        borderRight: side === 'right' ? `${S.stroke.line}px solid ${rgba(S.pal.text, 0.7)}` : 'none', padding: '6px 22px'}}>
        {code && <Txt S={S} r="caption" at={a} color={S.pal.accent_text} style={{fontFamily: S.font.mono, textTransform: 'none'}}>{code}</Txt>}
        <Txt S={S} r="head" at={a + 0.15} maxWidth={600} maxLines={1} style={{fontSize: S.px('head') * 0.5}}>{name}</Txt>
        {latin && <Txt S={S} r="sub" at={a + 0.3} color={S.pal.dim} maxWidth={600} style={{fontStyle: 'italic'}}>{latin}</Txt>}
        {scale && (
          <div style={{marginTop: 12, display: 'flex', alignItems: 'center', gap: 12, justifyContent: side === 'right' ? 'flex-end' : 'flex-start'}}>
            <div style={{width: 160 * u, height: S.stroke.line, background: S.pal.text, position: 'relative'}}>
              <div style={{position: 'absolute', left: 0, top: -8, width: S.stroke.line, height: 18, background: S.pal.text}} />
              <div style={{position: 'absolute', right: 0, top: -8, width: S.stroke.line, height: 18, background: S.pal.text}} />
            </div>
            <Txt S={S} r="caption" at={a + 1.0} style={{fontFamily: S.font.mono, textTransform: 'none'}}>{scale}</Txt>
          </div>)}
      </div>
    </Env>
  );
};

const Stamp = ({S, dur, at, text = '', sub}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const f = k(t, a - 0.2, a + 0.3, 0, 1, S.ease.out);
  return (
    <Env S={S} dur={dur}>
      <div style={{position: 'absolute', left: M.margin_x, top: M.margin_y, padding: `${M.pad * 0.5}px ${M.pad * 0.8}px`, opacity: f,
        border: `${S.stroke.line}px solid ${rgba(S.pal.text, 0.6)}`, background: rgba(S.pal.bg, S.opacity.panel * 0.7)}}>
        <Txt S={S} r="label" at={a} motion="type" style={{fontFamily: S.font.data, textTransform: 'none', letterSpacing: '0.1em', fontSize: S.px('label') * 1.15}}>{text}</Txt>
        {sub && <Txt S={S} r="caption" at={a + Math.max(0.6, text.length * 0.035)} color={S.pal.dim} style={{fontFamily: S.font.data, marginTop: 6}}>{sub}</Txt>}
      </div>
    </Env>
  );
};

// C2 Lower Third (anchored-minimal): luxury minimalist world-label anchored to an OpenCV-tracked landmark point
// via an igniting hairline, placing bare editorial typography in dark negative space with zero card/box clutter.
const AnchoredMinimal = ({S, dur, at, name, role, kicker, track, anchor = [900, 540], side = 'left'}) => {
  const t = useT(), a = at[0] ?? 0;
  const cl = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const accT = S.pal.accent_text || S.pal.accent;
  const sh = `0 2px 16px ${rgba(S.pal.bg, 0.95)}, 0 1px 4px rgba(0,0,0,0.92), 0 0 28px ${rgba(S.pal.bg, 0.72)}`;

  let ax = anchor[0], ay = anchor[1];
  if (track && Array.isArray(track.pts) && track.pts.length) {
    const fps = track.fps || 30;
    const f = cl(t * fps, 0, track.pts.length - 1);
    const i0 = Math.floor(f), i1 = Math.min(track.pts.length - 1, i0 + 1), fr = f - i0;
    ax = track.pts[i0][0] + (track.pts[i1][0] - track.pts[i0][0]) * fr;
    ay = track.pts[i0][1] + (track.pts[i1][1] - track.pts[i0][1]) * fr;
  }

  const pinU = k(t, a, a + 0.45, 0, 1, S.ease.out);
  const lineU = k(t, a + 0.25, a + 1.05, 0, 1, S.ease.inout);
  const txtU = k(t, a + 0.75, a + 1.45, 0, 1, S.ease.out);

  // Place editorial text cleanly in left-lower negative space (clamped strictly inside 5% safe zone!)
  const lx = side === 'left' ? 148 : 1340;
  const ly = cl(ay + 156, 620, 790);
  const kneeX = side === 'left' ? 548 : 1310;
  const pulse = (t * 0.65) % 1;

  return (
    <Env S={S} dur={dur}>
      {/* Localized soft shadow pool behind left-lower bare text only — rock stays 100% crisp */}
      <div style={{
        position: 'absolute', left: 0, top: ly - 120, width: 820, height: 360, opacity: txtU,
        background: `radial-gradient(ellipse 74% 68% at 38% 54%, ${rgba(S.pal.bg, 0.66)} 0%, transparent 74%)`,
      }} />

      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        {/* Tracked architectural beacon on landmark */}
        <circle cx={ax} cy={ay} r={16 * pinU} fill={rgba(S.pal.accent, 0.16)} stroke={S.pal.accent} strokeWidth={2} opacity={pinU} />
        <circle cx={ax} cy={ay} r={16 + 22 * pulse} fill="none" stroke={S.pal.accent} strokeWidth={1.2} opacity={pinU * (1 - pulse) * 0.7} />
        <circle cx={ax} cy={ay} r={4.5} fill={S.pal.text} stroke={S.pal.bg} strokeWidth={1.6} opacity={pinU} />

        {/* Igniting elbow hairline from tracked landmark to negative-space typography */}
        <polyline
          points={`${ax - 16},${ay} ${kneeX + 70},${ay} ${kneeX},${ly + 24} ${lx},${ly + 24}`}
          fill="none" stroke={S.pal.text} strokeWidth={1.6} opacity={0.82}
          pathLength={1} strokeDasharray={1} strokeDashoffset={1 - lineU}
        />
        {/* Crisp short accent vertical tick beside title */}
        <line x1={lx} y1={ly + 24} x2={lx} y2={ly + 24 + 98 * txtU} stroke={S.pal.accent} strokeWidth={3} />
      </svg>

      {/* Bare purposeful editorial typography (no box/card!) */}
      <div style={{
        position: 'absolute', left: lx + 24, top: ly + 30, width: 560,
        opacity: txtU, transform: `translateY(${(1 - txtU) * 10}px)`,
      }}>
        {kicker && (
          <Txt S={S} r="label" at={a + 0.85} color={accT} maxWidth={540} maxLines={1} style={{fontSize: 20, textShadow: sh}}>{kicker}</Txt>
        )}
        <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 64, color: S.pal.text, lineHeight: 1.06,
          marginTop: 4, textShadow: sh, whiteSpace: 'nowrap'}}>
          {name}
        </div>
        {role && (
          <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 28, color: rgba(S.pal.text, 0.88),
            marginTop: 6, textShadow: sh, whiteSpace: 'nowrap'}}>
            {role}
          </div>
        )}
      </div>
    </Env>
  );
};

export const LOWER = {minimal: alias(Minimal), editorial: alias(Editorial), geographic: alias(Geographic), 'scientific-label': alias(ScientificLabel), stamp: Stamp, 'anchored-minimal': alias(AnchoredMinimal)};
