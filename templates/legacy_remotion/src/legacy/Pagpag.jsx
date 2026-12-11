// One-off graphics written for PAGPAG (film 10); kept registered under their kind names so a film that uses them still
// renders, but they are not part of the shared library (hard-coded text and layouts).
import React from 'react';
import {AbsoluteFill, Easing} from 'remotion';
import {PAL, SANS, SERIF, MONO, OUT, INOUT, em, SH} from '../style';
import {k, useT, Env as EnvBase, Rise, Kicker, RuleO as Rule, ScrimLeftO as ScrimLeft} from '../lib/core';

const BONE = PAL.text, DIM = PAL.dim, RUST = PAL.accent, RED = PAL.danger, ACC = PAL.accent_text, RED_T = PAL.danger_text;
const Env = (p) => <EnvBase fin={0.35} {...p} />;

// ---------------------------------------------------------------- hapilan -> HAPPYLAND
const Etym = ({dur, at, src, lang, gloss, dst}) => {
  const t = useT();
  const m = k(t, at[2], at[3] + 0.5, 0, 1, INOUT);
  return (
    <Env dur={dur}>
      <ScrimLeft w={64} />
      <div style={{position: 'absolute', left: 120, top: 330, width: 1100}}>
        <Kicker at={at[0] - 0.2}>{lang.toUpperCase()}</Kicker>
        <div style={{position: 'relative', height: 160, marginTop: 8}}>
          <div style={{position: 'absolute', opacity: 1 - m, filter: `blur(${m * 12}px)`, transform: `translateY(${-m * 20}px)`}}>
            <Rise at={at[0]} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 140, color: BONE, lineHeight: 1.1}}>{src}</Rise>
          </div>
          <div style={{position: 'absolute', display: 'flex', top: 18}}>
            {[...dst].map((c, i) => {
              const u = k(t, at[2] + 0.25 + i * 0.07, at[2] + 0.85 + i * 0.07);
              return <span key={i} style={{fontFamily: SANS, fontWeight: 300, fontSize: 124, color: ACC, letterSpacing: em(0.12), opacity: u, textShadow: SH,
                filter: `blur(${(1 - u) * 10}px)`, display: 'inline-block', transform: `translateY(${(1 - u) * 24}px)`}}>{c}</span>;
            })}
          </div>
        </div>
        <Rule at={at[0] + 0.4} w={90} style={{margin: '26px 0 22px'}} />
        <div style={{position: 'relative', height: 60}}>
          <div style={{position: 'absolute', opacity: 1 - m}}>
            <Rise at={at[1]} style={{fontFamily: SANS, fontSize: 44, color: BONE}}>“{gloss}”</Rise>
          </div>
          <div style={{position: 'absolute', opacity: k(t, at[3] + 0.3, at[3] + 1.0)}}>
            <Rise at={at[3] + 0.3} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 40, color: DIM}}>{src}  →  {gloss}  →  {dst.toLowerCase().replace(/^./, (c) => c.toUpperCase())}</Rise>
          </div>
        </div>
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- a good day / a bad day
const Daybook = ({dur, at, rows}) => {
  const t = useT();
  return (
    <Env dur={dur}>
      <ScrimLeft w={60} />
      <div style={{position: 'absolute', left: 120, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 40}}>
        {rows.map(([amt, lab, sub], i) => {
          const a = at[i];
          const bad = i === rows.length - 1 && rows.length > 1;
          const fade = i < rows.length - 1 ? 1 - 0.55 * k(t, at[i + 1], at[i + 1] + 0.6) : 1;
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 44, opacity: fade}}>
              <Rise at={a} dy={30} blur={10} style={{fontFamily: SANS, fontWeight: 300, fontSize: 168, color: bad ? RED_T : BONE, minWidth: 380, lineHeight: 1}}>{amt}</Rise>
              <div>
                <Rise at={a + 0.3} style={{fontFamily: SANS, fontWeight: 500, fontSize: 30, letterSpacing: em(0.38), color: bad ? RED_T : ACC}}>{lab}</Rise>
                <Rise at={a + 0.6} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 38, color: BONE, marginTop: 10}}>{sub}</Rise>
              </div>
            </div>
          );
        })}
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- a room smaller than a parking space
const Parking = ({dur, at}) => {
  const t = useT();
  const s = 92;                                         // px per metre
  const W = 2.5 * s, H = 5 * s, x = 190, y = 300;
  const d = k(t, at[0], at[0] + 1.2, 0, 1, INOUT);
  const per = 2 * (W + H);
  const r = k(t, at[1], at[1] + 1.2, 0, 1, INOUT);
  const rw = 1.9 * s, rh = 3.4 * s;
  return (
    <Env dur={dur}>
      <ScrimLeft w={68} o={0.84} />
      <svg width="1920" height="1080" style={{position: 'absolute', left: 0, top: 0}}>
        <rect x={x} y={y} width={W} height={H} fill="none" stroke={BONE} strokeWidth="4" strokeDasharray={`${per * d} ${per}`} />
        <g opacity={k(t, at[0] + 0.8, at[0] + 1.4)} fontFamily={SANS} fill={DIM} fontSize="26">
          <text x={x + W / 2} y={y - 22} textAnchor="middle">2.5 m</text>
          <text x={x - 22} y={y + H / 2} textAnchor="end" dominantBaseline="middle">5 m</text>
        </g>
        <rect x={x + (W - rw) / 2} y={y + H - rh - 30} width={rw} height={rh * r} fill={RUST} fillOpacity="0.5" stroke={RUST} strokeWidth="3" opacity={r > 0 ? 1 : 0} />
      </svg>
      <div style={{position: 'absolute', left: x + W + 60, top: y + 10, width: 560}}>
        <Rise at={at[0] + 0.5} style={{fontFamily: SANS, fontWeight: 500, fontSize: 26, letterSpacing: em(0.35), color: BONE}}>A PARKING SPACE</Rise>
        <Rise at={at[0] + 0.8} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 34, color: DIM, marginTop: 8}}>about 12.5 m²</Rise>
        <Rise at={at[1] + 0.6} style={{fontFamily: SANS, fontWeight: 500, fontSize: 26, letterSpacing: em(0.35), color: ACC, marginTop: 150}}>ONE ROOM</Rise>
        <Rise at={at[1] + 0.9} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 34, color: BONE, marginTop: 8}}>a whole family, smaller still</Rise>
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- 1 bag + 1 cup of rice = 1 child
const Equation = ({dur, at, rows}) => (
  <Env dur={dur}>
    <ScrimLeft w={66} />
    <div style={{position: 'absolute', left: 110, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 44, width: 540}}>
      {rows.map((r, i) => (
        <div key={i}>
          {r.map((c, j) => c && (
            <Rise key={j} at={at[i] + j * 0.55} style={{fontFamily: j === 2 ? SERIF : SANS, fontStyle: j === 2 ? 'italic' : 'normal', fontWeight: j === 0 ? 300 : 400,
              fontSize: j === 0 ? 96 : 46, lineHeight: 1.15, color: j === 2 ? ACC : BONE, whiteSpace: 'nowrap'}}>{c}</Rise>
          ))}
        </div>
      ))}
    </div>
  </Env>
);

// ---------------------------------------------------------------- hours out in the heat
const Clock = ({dur, at, items, big, sub}) => {
  const t = useT();
  const r = 92, cx = 240, cy = 360;
  const sweep = k(t, at[0], at[4] + 0.8, 0, 0.999, Easing.bezier(0.4, 0, 0.6, 1));
  const ang = sweep * 2 * Math.PI * 1.0;
  const ex = cx + r * Math.sin(ang), ey = cy - r * Math.cos(ang);
  const hand = k(t, at[0], at[4] + 0.8, 0, 6 * 360, Easing.bezier(0.4, 0, 0.6, 1));
  return (
    <Env dur={dur}>
      <ScrimLeft w={62} />
      <svg width="600" height="600" style={{position: 'absolute', left: 0, top: 0, opacity: k(t, 0.1, 0.6)}}>
        <circle cx={cx} cy={cy} r={r} fill="rgba(0,0,0,0.35)" stroke="rgba(238,231,219,0.6)" strokeWidth="3" />
        {sweep > 0.002 && <path d={`M${cx},${cy} L${cx},${cy - r} A${r},${r} 0 ${sweep > 0.5 ? 1 : 0} 1 ${ex},${ey} Z`} fill={RUST} opacity="0.75" />}
        {Array.from({length: 12}, (_, i) => { const a = (i / 12) * 2 * Math.PI; return <line key={i} x1={cx + (r - 12) * Math.sin(a)} y1={cy - (r - 12) * Math.cos(a)}
          x2={cx + r * Math.sin(a)} y2={cy - r * Math.cos(a)} stroke={BONE} strokeWidth="2" />; })}
        <line x1={cx} y1={cy} x2={cx + (r - 22) * Math.sin((hand * Math.PI) / 180)} y2={cy - (r - 22) * Math.cos((hand * Math.PI) / 180)} stroke={BONE} strokeWidth="4" strokeLinecap="round" />
        <circle cx={cx} cy={cy} r={6} fill={BONE} />
      </svg>
      <div style={{position: 'absolute', left: 400, top: 262}}>
        {items.map((it, i) => (
          <Rise key={i} at={at[i]} style={{fontFamily: SANS, fontSize: 40, color: i < items.length - 1 ? 'rgba(238,231,219,0.8)' : BONE, marginBottom: 6}}>
            <span style={{color: ACC, marginRight: 16}}>{i ? '→' : '·'}</span>{it}</Rise>
        ))}
      </div>
      <div style={{position: 'absolute', left: 120, top: 560}}>
        <Rise at={at[4]} dy={30} blur={10} style={{fontFamily: SANS, fontWeight: 300, fontSize: 150, color: ACC, letterSpacing: em(0.12)}}>{big}</Rise>
        <Rise at={at[4] + 0.4} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 44, color: BONE}}>{sub}</Rise>
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- food | hunger
const Split = ({dur, at, left, right, mid}) => {
  const t = useT();
  const g = k(t, at[1], at[1] + 1.2, 0, 1, INOUT);
  const L = (x) => ({position: 'absolute', top: 420, width: 700, textAlign: 'center', left: x});
  return (
    <Env dur={dur}>
      <AbsoluteFill style={{background: 'rgba(0,0,0,0.45)'}} />
      <div style={{...L(260 - g * 60)}}><Rise at={at[0]} style={{fontFamily: SANS, fontWeight: 300, fontSize: 130, letterSpacing: em(0.2), color: BONE}}>{left}</Rise></div>
      <div style={{...L(960 + g * 60)}}><Rise at={at[0] + 0.5} style={{fontFamily: SANS, fontWeight: 300, fontSize: 130, letterSpacing: em(0.2), color: ACC}}>{right}</Rise></div>
      <div style={{position: 'absolute', left: 959, top: 380 + 120 * (1 - k(t, at[0] + 0.3, at[0] + 1.1)), width: 2, height: 240 * k(t, at[0] + 0.3, at[0] + 1.1),
        background: 'rgba(238,231,219,0.7)'}} />
      <div style={{position: 'absolute', top: 660, width: 1920, textAlign: 'center'}}>
        <Rise at={at[1]} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 44, color: DIM}}>{mid}, and they don't meet</Rise>
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- relocation: out, too far, back
const Reloc = ({dur, at, a, a_sub, b, b_sub}) => {
  const t = useT();
  const ax = 420, bx = 1500, y = 470;
  const go = k(t, at[1], at[1] + 1.6, 0, 1, INOUT);
  const back = k(t, at[3], at[3] + 1.4, 0, 1, INOUT);
  const far = k(t, at[2], at[2] + 0.6);
  const Pin = ({x, o, col}) => (
    <g opacity={o}><circle cx={x} cy={y} r={14} fill={col} /><circle cx={x} cy={y} r={28} fill="none" stroke={col} strokeWidth="2" opacity="0.6" /></g>
  );
  return (
    <Env dur={dur}>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 22%, rgba(0,0,0,0.7) 36%, rgba(0,0,0,0.7) 68%, rgba(0,0,0,0) 82%)'}} />
      <svg width="1920" height="1080" style={{position: 'absolute', left: 0, top: 0}}>
        <line x1={ax} y1={y} x2={ax + (bx - ax) * go} y2={y} stroke={BONE} strokeWidth="3" strokeDasharray="14 12" opacity="0.8" />
        <Pin x={ax} o={k(t, at[0], at[0] + 0.6)} col={RUST} />
        <Pin x={bx} o={k(t, at[1] + 1.2, at[1] + 1.8)} col={BONE} />
        {back > 0 && back < 1 && <circle cx={bx - (bx - ax) * back} cy={y - 46} r={10} fill={RUST} />}
        {back > 0 && <path d={`M${bx},${y - 46} L${bx - (bx - ax) * back},${y - 46}`} stroke={RUST} strokeWidth="3" fill="none" />}
        {back > 0.98 && <path d={`M${ax + 22},${y - 58} L${ax},${y - 46} L${ax + 22},${y - 34}`} stroke={RUST} strokeWidth="3" fill="none" />}
      </svg>
      <div style={{position: 'absolute', left: ax - 250, top: y + 50, width: 500, textAlign: 'center'}}>
        <Rise at={at[0] + 0.2} style={{fontFamily: SANS, fontWeight: 500, fontSize: 34, letterSpacing: em(0.35), color: BONE}}>{a}</Rise>
        <Rise at={at[0] + 0.5} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 32, color: DIM, marginTop: 6}}>{a_sub}</Rise>
      </div>
      <div style={{position: 'absolute', left: bx - 250, top: y + 50, width: 500, textAlign: 'center'}}>
        <Rise at={at[1] + 1.3} style={{fontFamily: SANS, fontWeight: 500, fontSize: 34, letterSpacing: em(0.35), color: BONE}}>{b}</Rise>
        <Rise at={at[1] + 1.6} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 32, color: DIM, marginTop: 6}}>{b_sub}</Rise>
      </div>
      <div style={{position: 'absolute', left: 660, width: 600, top: y + 40, textAlign: 'center', opacity: far * (1 - k(t, at[3] - 0.2, at[3] + 0.3))}}>
        <Rise at={at[2]} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 40, color: RED_T}}>too far from any job</Rise>
      </div>
      <div style={{position: 'absolute', left: 660, width: 600, top: y - 130, textAlign: 'center'}}>
        <Rise at={at[3] + 0.6} style={{fontFamily: SANS, fontWeight: 500, fontSize: 30, letterSpacing: em(0.38), color: ACC}}>AND CAME BACK</Rise>
      </div>
    </Env>
  );
};

export const PAGPAG = {etym: Etym, daybook: Daybook, parking: Parking, equation: Equation, clock: Clock, split: Split, reloc: Reloc};
