// CHAPTER family (identity, level 1). Props: part ("PART FOUR"), title, index (4 or "04"), sub (one line), place, coords ([lon, lat], GeoJSON order as in every family).
// Five layouts that differ in structure and motion, not only in type and colour:
//   minimal              bottom-left index + title over the footage, a rule, almost no darkening
//   cinematic-editorial  centred card, the frame darkened, the part label opening its tracking, title in the title role
//   geographic           coordinates readout + place on the left, a graticule and range rings closing on a point on the right
//   layered              a giant outlined numeral behind the title, the two layers drifting at different speeds (depth)
//   scientific           a plate with a ruled grid, section code, title and a one-line abstract, a scale bar
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Env, Txt, In, Line, Backdrop, rgba, k, useT, W, H} from './kit';

const idx = (p) => (p.index != null ? String(p.index).padStart(2, '0') : (String(p.part || '').match(/\d+/)?.[0] || '').padStart(2, '0'));

const Minimal = ({S, dur, at, part, title, sub}) => {
  const a = at[0] ?? 0, M = S.space;
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="bottom" />
      <div style={{position: 'absolute', left: M.margin_x, bottom: M.margin_y + 10, width: W - 2 * M.margin_x}}>
        <Txt S={S} r="label" at={a} color={S.pal.accent_text}>{part}</Txt>
        <Line S={S} at={a + 0.15} w={140} style={{margin: `${M.gap * 0.6}px 0 ${M.gap}px`}} />
        <Txt S={S} r="head" at={a + 0.3} maxLines={2} maxWidth={W * 0.62}>{title}</Txt>
        {sub && <Txt S={S} r="sub" at={a + 0.7} color={S.pal.dim} maxWidth={W * 0.55}>{sub}</Txt>}
      </div>
    </Env>
  );
};

const Cinematic = ({S, dur, at, part, title, sub}) => {
  const t = useT(), a = at[0] ?? 0;
  const sp = k(t, a, dur, S.type.label_tracking, S.type.label_tracking * 1.25, (x) => x);
  return (
    <Env S={S} dur={dur}>
      <AbsoluteFill style={{background: `rgba(0,0,0,${0.42 * S.opacity.scrim / 0.78})`}} />
      <Backdrop S={S} side="center" />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', textAlign: 'center'}}>
        <Txt S={S} r="label" at={a} color={S.pal.accent_text} style={{letterSpacing: `${sp}em`, paddingLeft: `${sp}em`}}>{part}</Txt>
        <Line S={S} at={a + 0.35} w={110} style={{margin: `${S.space.gap}px auto ${S.space.gap * 1.2}px`}} />
        <Txt S={S} r="title" at={a + 0.6} len={S.motion.in * 1.4} maxWidth={W - 2 * S.safe.x} maxLines={S.space.max_lines_title} align="center">{title}</Txt>
        {sub && <Txt S={S} r="sub" at={a + 1.2} color={S.pal.dim} align="center" maxWidth={W * 0.6}>{sub}</Txt>}
      </AbsoluteFill>
    </Env>
  );
};

const Geographic = ({S, dur, at, part, title, place, coords = [], target = [1380, 520]}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const [lon, lat] = coords;
  const fmt = (v, p, n) => (v == null ? '' : `${Math.abs(v).toFixed(3)}° ${v >= 0 ? p : n}`);
  const g = k(t, a, a + 1.6, 0, 1, S.ease.inout);
  const [tx, ty] = target;
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="left" />
      <svg width={W} height={H} style={{position: 'absolute'}}>
        {[...Array(9)].map((_, i) => <line key={'v' + i} x1={960 + i * 120} x2={960 + i * 120} y1={0} y2={H * g} stroke={rgba(S.pal.text, S.opacity.grid)} strokeWidth={S.stroke.hair} />)}
        {[...Array(8)].map((_, i) => <line key={'h' + i} y1={120 + i * 120} y2={120 + i * 120} x1={W} x2={W - (W - 960) * g} stroke={rgba(S.pal.text, S.opacity.grid)} strokeWidth={S.stroke.hair} />)}
        {[0, 1, 2].map((i) => {
          const u = k(t, a + 0.8 + i * 0.25, a + 2.0 + i * 0.25, 0, 1, S.ease.out);
          return <circle key={i} cx={tx} cy={ty} r={(320 - i * 100) * (1.6 - 0.6 * u)} fill="none" stroke={S.pal.accent} strokeWidth={S.stroke.line} opacity={u * (0.9 - i * 0.2)} />;
        })}
        <g opacity={k(t, a + 1.6, a + 2.0)}>
          <line x1={tx - 34} x2={tx + 34} y1={ty} y2={ty} stroke={S.pal.text} strokeWidth={S.stroke.line} />
          <line y1={ty - 34} y2={ty + 34} x1={tx} x2={tx} stroke={S.pal.text} strokeWidth={S.stroke.line} />
          <circle cx={tx} cy={ty} r={7} fill={S.pal.warm} />
        </g>
      </svg>
      <div style={{position: 'absolute', left: M.margin_x, top: H * 0.3, width: 820}}>
        <Txt S={S} r="caption" at={a + 0.2} color={S.pal.accent_text} style={{fontFamily: S.font.mono}}>{[fmt(lat, 'N', 'S'), fmt(lon, 'E', 'W')].filter(Boolean).join('   ')}</Txt>
        <Txt S={S} r="label" at={a + 0.4} color={S.pal.dim} style={{marginTop: M.gap * 0.5}}>{[part, place].filter(Boolean).join(' · ')}</Txt>
        <Line S={S} at={a + 0.5} w={200} style={{margin: `${M.gap}px 0`}} />
        <Txt S={S} r="title" at={a + 0.7} maxWidth={800} maxLines={3}>{title}</Txt>
      </div>
    </Env>
  );
};

const Layered = ({S, dur, at, part, title, sub, index}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const n = idx({part, index});
  const drift = (sp) => (t / Math.max(dur, 1)) * sp;
  const big = Math.round(760 * S.type.scale);
  return (
    <Env S={S} dur={dur}>
      <AbsoluteFill style={{background: `linear-gradient(0deg, ${rgba(S.pal.bg, S.opacity.scrim)} 0%, ${rgba(S.pal.bg, S.opacity.scrim * 0.5)} 55%, ${rgba(S.pal.bg, 0.15)} 100%)`}} />
      {S.depth >= 2 && <div data-bleed style={{position: 'absolute', right: 40 - drift(30), top: -80, fontFamily: S.font.display, fontWeight: 900, fontSize: big, lineHeight: 1,
        color: rgba(S.pal.accent, 0.10), filter: 'blur(10px)', opacity: k(t, a, a + 1.2)}}>{n}</div>}
      <div data-bleed style={{position: 'absolute', right: 120 - drift(90), top: -40, fontFamily: S.font.display, fontWeight: 900, fontSize: big, lineHeight: 1,
        color: 'transparent', WebkitTextStroke: `${S.stroke.line}px ${rgba(S.pal.text, 0.55)}`, opacity: k(t, a, a + 1.0), transform: `translateY(${(1 - k(t, a, a + 1.4, 0, 1, S.ease.out)) * 60}px)`}}>{n}</div>
      <div style={{position: 'absolute', left: M.margin_x + drift(40), bottom: M.margin_y * 1.4, width: W * 0.62}}>
        <Txt S={S} r="label" at={a + 0.3} color={S.pal.accent_text}>{part}</Txt>
        <Txt S={S} r="title" at={a + 0.5} maxWidth={W * 0.6} maxLines={3} style={{marginTop: M.gap * 0.5}}>{title}</Txt>
        {sub && <Txt S={S} r="sub" at={a + 1.0} color={S.pal.dim} maxWidth={W * 0.5}>{sub}</Txt>}
      </div>
    </Env>
  );
};

const Scientific = ({S, dur, at, part, title, sub, code}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const g = k(t, a, a + 1.4, 0, 1, S.ease.inout);
  const n = idx({part});
  return (
    <Env S={S} dur={dur} bg={S.pal.bg}>
      <svg width={W} height={H} style={{position: 'absolute'}}>
        {[...Array(33)].map((_, i) => <line key={'x' + i} x1={i * 60} x2={i * 60} y1={0} y2={H * g} stroke={rgba(S.pal.text, i % 4 ? S.opacity.grid * 0.35 : S.opacity.grid)} strokeWidth={S.stroke.hair} />)}
        {[...Array(19)].map((_, i) => <line key={'y' + i} y1={i * 60} y2={i * 60} x1={0} x2={W * g} stroke={rgba(S.pal.text, i % 4 ? S.opacity.grid * 0.35 : S.opacity.grid)} strokeWidth={S.stroke.hair} />)}
        <g opacity={k(t, a + 1.0, a + 1.6)}>
          {[...Array(11)].map((_, i) => <line key={i} x1={W - M.margin_x - 400 + i * 40} x2={W - M.margin_x - 400 + i * 40} y1={H - M.margin_y} y2={H - M.margin_y - (i % 5 ? 12 : 26)} stroke={S.pal.text} strokeWidth={S.stroke.line} />)}
          <line x1={W - M.margin_x - 400} x2={W - M.margin_x} y1={H - M.margin_y} y2={H - M.margin_y} stroke={S.pal.text} strokeWidth={S.stroke.line} />
        </g>
      </svg>
      <div style={{position: 'absolute', left: M.margin_x, top: M.margin_y + 40, width: W * 0.7}}>
        <Txt S={S} r="caption" at={a + 0.2} color={S.pal.accent_text} style={{fontFamily: S.font.mono}}>{code || `§ ${n}`}</Txt>
        <Txt S={S} r="label" at={a + 0.35} color={S.pal.dim} style={{marginTop: 6}}>{part}</Txt>
        <Line S={S} at={a + 0.45} w={W * 0.7} weight="hair" color={rgba(S.pal.text, 0.6)} style={{margin: `${M.gap}px 0 ${M.gap * 1.4}px`}} len={1.2} />
        <Txt S={S} r="title" at={a + 0.6} maxWidth={W * 0.68} maxLines={2}>{title}</Txt>
        {sub && <Txt S={S} r="sub" at={a + 1.1} color={S.pal.dim} maxWidth={W * 0.55} maxLines={2} style={{marginTop: M.gap}}>{sub}</Txt>}
      </div>
    </Env>
  );
};

// C3 Chapter (tonal-veil): live footage transitions smoothly into a warm translucent archival veil on the right
// editorial column (never plain black!), keeping moving landscape geometry visible across the entire canvas.
const TonalVeil = ({S, dur, at, part, title, sub, index}) => {
  const t = useT(), a = at[0] ?? 0;
  const n = idx({part, index});
  const accT = S.pal.accent_text || S.pal.accent;
  const sh = `0 4px 24px ${rgba(S.pal.bg, 0.92)}, 0 1px 6px rgba(0,0,0,0.85)`;

  // Smooth veil washes in and lifts cleanly before end -> scales timing proportionally when dur < 5.2s so short chapters never crash!
  const sc = Math.min(1, Math.max(0.35, (dur - a) / 5.2));
  const veilIn = k(t, a + 0.5 * sc, a + 1.55 * sc, 0, 1, S.ease.inout);
  const outStart = Math.min(Math.max(a + 1.6 * sc, dur - 1.15 * sc), Math.max(0.05, dur - 0.25));
  const veilOut = 1 - k(t, outStart, Math.max(outStart + 0.1, dur - 0.12), 0, 1, S.ease.inout);
  const v = veilIn * veilOut;
  const ruleU = k(t, a + 1.0 * sc, a + 1.9 * sc, 0, 1, S.ease.inout) * veilOut;
  const numU = k(t, a + 0.95 * sc, a + 1.85 * sc, 0, 1, S.ease.out) * veilOut;
  const titU = k(t, a + 1.35 * sc, a + 2.25 * sc, 0, 1, S.ease.out) * veilOut;
  const subU = k(t, a + 1.85 * sc, a + 2.65 * sc, 0, 1, S.ease.out) * veilOut;
  const drift = (t / Math.max(dur, 1)) * 26;

  return (
    <Env S={S} dur={dur}>
      {/* Warm translucent editorial veil (stronger on right column, leaving live tea-terrace footage glowing through left & center!) */}
      <AbsoluteFill style={{
        opacity: v,
        background: `linear-gradient(108deg, ${rgba(S.pal.bg, 0.18)} 0%, ${rgba(S.pal.bg, 0.42)} 42%, ${rgba(S.pal.bg, 0.80)} 62%, ${rgba(S.pal.bg, 0.88)} 100%)`,
      }} />

      {/* Delicate architectural vertical accent rule splitting living footage (left) from chapter typography (right) */}
      <div style={{
        position: 'absolute', left: 930, top: 245, width: 2.4, height: 590 * ruleU,
        background: `linear-gradient(180deg, transparent 0%, ${S.pal.accent} 18%, ${S.pal.accent} 82%, transparent 100%)`,
      }} />

      {/* Tall outlined archival chapter numeral drifting gently beside the rule */}
      <div data-bleed style={{
        position: 'absolute', left: 610, top: 245 - drift, opacity: numU * 0.46,
        fontFamily: S.font.data, fontWeight: 700, fontSize: 340, lineHeight: 0.9,
        color: 'transparent', WebkitTextStroke: `2px ${rgba(S.pal.text, 0.72)}`,
        transform: `translateY(${(1 - numU) * 32}px)`,
      }}>
        {n}
      </div>

      {/* Right-column asymmetric editorial chapter stack */}
      <div style={{position: 'absolute', left: 980, top: 315, width: 800}}>
        {part && (
          <div style={{opacity: titU}}>
            <Txt S={S} r="label" at={a + 1.15} color={accT} maxWidth={780} maxLines={1} style={{textShadow: sh}}>{part}</Txt>
          </div>
        )}
        <div style={{opacity: titU, transform: `translateX(${(1 - titU) * 28}px)`, marginTop: 18}}>
          <Txt S={S} r="title" at={a + 1.35 * sc} maxWidth={780} maxLines={3} style={{fontSize: 102, fontWeight: 800, lineHeight: 1.04, textShadow: sh}}>{title}</Txt>
        </div>
        <div style={{width: 160 * subU, height: 2, background: S.pal.accent, margin: '28px 0 24px'}} />
        {sub && (
          <div style={{
            fontFamily: S.font.editorial, fontStyle: 'italic', fontWeight: 400, fontSize: 42,
            color: rgba(S.pal.text, 0.90), lineHeight: 1.24, opacity: subU,
            transform: `translateX(${(1 - subU) * 18}px)`, textShadow: sh,
          }}>
            {sub}
          </div>
        )}
      </div>
    </Env>
  );
};

export const CHAPTER = {minimal: Minimal, 'cinematic-editorial': Cinematic, geographic: Geographic, layered: Layered, scientific: Scientific, 'tonal-veil': TonalVeil};
