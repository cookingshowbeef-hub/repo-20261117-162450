// PAGPAG overlays: transparent graphics laid over the footage, timed to the narration.
// Every component gets {dur, at:[s...]} (beat times relative to its start) plus its own text props.
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {PAL, SANS, SERIF, MONO, OUT, INOUT, RISE, em, SH, GRAIN_K, SCRIM} from './style';
import {k, useT, Env as EnvBase, Rise, Kicker, RuleO, ScrimLeftO, ScrimRightO, ScrimTopO, ScrimCenterO} from './lib/core';
import {useFit, brLines, TITLE_W} from './lib/FitText';

const BONE = PAL.text, DIM = PAL.dim, RUST = PAL.accent, RED = PAL.danger, ACC = PAL.accent_text, RED_T = PAL.danger_text;   // from the film's style (RUST = accent lines; ACC/RED_T = accent text on footage)
const Env = (p) => <EnvBase fin={0.35} {...p} />;
const Rule = RuleO, ScrimLeft = ScrimLeftO, ScrimRight = ScrimRightO, ScrimTop = ScrimTopO, ScrimCenter = ScrimCenterO;

// ---------------------------------------------------------------- dictionary entry
const Define = ({dur, at, word, pron, senses, lang = 'FILIPINO'}) => {
  const t = useT();
  return (
    <Env dur={dur}>
      <ScrimLeft w={66} />
      <div style={{position: 'absolute', left: 120, top: 300, width: 900}}>
        <Kicker at={at[0] - 0.15}>{lang}</Kicker>
        <Rise at={at[0]} style={{fontFamily: SERIF, fontSize: 132, color: BONE, lineHeight: 1.1, marginTop: 10}}>{word}</Rise>
        <Rise at={at[0] + 0.35} style={{fontFamily: SANS, fontSize: 30, color: DIM, letterSpacing: em(0.18)}}>/ {pron} /</Rise>
        <Rule at={at[0] + 0.5} w={90} style={{margin: '26px 0 26px'}} />
        {senses.map(([pos, txt], i) => {
          const a = (at[i] ?? at[0]) + (i === 0 ? 0.8 : 0.1);
          const dimmed = senses.length > 1 && i < senses.length - 1 ? 1 - 0.5 * k(t, at[i + 1], at[i + 1] + 0.6) : 1;
          return (
            <div key={i} style={{display: 'flex', gap: 22, marginBottom: 22, opacity: dimmed}}>
              <Rise at={a} style={{fontFamily: SANS, fontWeight: 500, fontSize: 30, color: ACC, minWidth: 26}}>{i + 1}</Rise>
              <div>
                <Rise at={a + 0.1} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 30, color: DIM}}>{pos}</Rise>
                <Rise at={a + 0.25} style={{fontFamily: SANS, fontSize: 40, color: BONE, lineHeight: 1.3, maxWidth: 780}}>{txt}</Rise>
              </div>
            </div>
          );
        })}
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- big number / phrase
const Stat = ({dur, at, big, sub, src, size = 150, red}) => (
  <Env dur={dur}>
    <ScrimLeft w={64} />
    <div style={{position: 'absolute', left: 120, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center', width: 1100}}>
      <Rule at={at[0]} w={70} color={red ? RED : RUST} style={{marginBottom: 22}} />
      <Rise at={at[0] + 0.05} dy={30} blur={10} len={1.0}
        style={{fontFamily: SANS, fontWeight: 300, fontSize: size, color: red ? RED_T : BONE, lineHeight: 1.02, letterSpacing: em(0.03)}}>{big}</Rise>
      <Rise at={at[0] + 0.45} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 44, color: BONE, marginTop: 18, maxWidth: 980, lineHeight: 1.3}}>{sub}</Rise>
      {src && <Rise at={at[0] + 0.9} style={{fontFamily: SANS, fontSize: 22, color: DIM, letterSpacing: em(0.2), marginTop: 18}}>SOURCE: {src}</Rise>}
    </div>
  </Env>
);

// ---------------------------------------------------------------- act title
const Chapter = ({dur, at, part, title, small}) => {
  const t = useT();
  const ft = useFit(title, small ? {family: SERIF, style: 'italic', maxWidth: 1200, maxLines: 2, max: 52, min: 34}
    : {family: SERIF, style: 'italic', maxWidth: TITLE_W, maxLines: 2, max: 92, min: 56});
  if (small) return (
    <Env dur={dur}>
      <ScrimTop h={330} o={0.5} />
      <div style={{position: 'absolute', left: 92, top: 70, padding: '22px 34px 26px 28px', background: 'rgba(13,12,11,0.8)', opacity: k(t, at[0], at[0] + 0.5)}}>
        <Kicker at={at[0]} size={24}>{part}</Kicker>
        <Rule at={at[0] + 0.25} w={60} style={{margin: '16px 0 14px'}} />
        <Rise at={at[0] + 0.4} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: ft.size, color: BONE}}>{brLines(ft, title)}</Rise>
      </div>
    </Env>
  );
  const sp = k(t, at[0], dur, 0.42, 0.5, Easing.linear);
  return (
    <Env dur={dur} fin={0.6} fout={0.7}>
      <AbsoluteFill style={{background: 'rgba(0,0,0,0.42)'}} />
      <ScrimCenter o={0.35} />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        <Rise at={at[0]} style={{fontFamily: SANS, fontWeight: 500, fontSize: 28, letterSpacing: `${sp}em`, color: ACC, paddingLeft: `${sp}em`}}>{part}</Rise>
        <Rule at={at[0] + 0.35} w={110} style={{margin: '26px 0 30px'}} />
        <Rise at={at[0] + 0.6} dy={26} blur={10} len={1.3} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: ft.size, color: BONE, textAlign: 'center'}}>{brLines(ft, title)}</Rise>
      </AbsoluteFill>
    </Env>
  );
};

// ---------------------------------------------------------------- history timeline along the top
// steps: [where the marker starts, where it is after beat 0, after beat 1, ...]
const Timeline = ({dur, at, marks, steps}) => {
  const t = useT();
  const x0 = 200, x1 = 1720, y = 128, n = marks.length;
  const X = (i) => x0 + ((x1 - x0) * i) / (n - 1);
  let pos = steps[0], cur = steps[0];
  at.forEach((a, i) => { const u = k(t, a, a + 1.1, 0, 1, INOUT); pos = pos + (steps[i + 1] - pos) * u; if (t >= a + 0.35) cur = steps[i + 1]; });
  const draw = k(t, 0, 0.9, 0, 1, INOUT);
  const lastChange = Math.max(0, ...at.filter((a) => t >= a + 0.35).map((a) => a + 0.35));
  const lab = k(t, lastChange, lastChange + 0.7);
  return (
    <Env dur={dur}>
      <ScrimTop h={330} />
      <svg width="1920" height="300" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        <line x1={x0} y1={y} x2={x0 + (x1 - x0) * draw} y2={y} stroke="rgba(238,231,219,0.55)" strokeWidth="2" />
        {marks.map(([yr], i) => {
          const o = k(t, 0.2 + i * 0.06, 0.6 + i * 0.06);
          const near = Math.max(0, 1 - Math.abs(pos - i));
          return (
            <g key={i} opacity={o}>
              <line x1={X(i)} y1={y - 9} x2={X(i)} y2={y + 9} stroke="rgba(238,231,219,0.7)" strokeWidth="2" />
              <text x={X(i)} y={y - 24} textAnchor="middle" fontFamily={SANS} fontSize={24 + 4 * near} fill={near > 0.5 ? BONE : 'rgba(238,231,219,0.6)'}
                letterSpacing="2" style={{filter: 'drop-shadow(0 1px 4px rgba(0,0,0,0.8))'}}>{yr}</text>
            </g>
          );
        })}
        <circle cx={X(pos)} cy={y} r={11} fill={RUST} opacity={k(t, 0.3, 0.7)} />
        <circle cx={X(pos)} cy={y} r={11 + 14 * ((t * 0.9) % 1)} fill="none" stroke={RUST} strokeWidth="2" opacity={k(t, 0.3, 0.7) * (1 - ((t * 0.9) % 1))} />
      </svg>
      <div style={{position: 'absolute', top: y + 34, left: Math.max(100, Math.min(1260, X(pos) - 280)), width: 560, textAlign: 'center', opacity: lab,
        transform: `translateY(${(1 - lab) * 10}px)`}}>
        <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 34, color: BONE, textShadow: SH}}>{marks[cur][1]}</div>
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- lines of type, centre
const Words = ({dur, at, lines, accent_last}) => (
  <Env dur={dur}>
    <ScrimCenter o={0.66} />
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      {lines.map((l, i) => (
        <Rise key={i} at={at[i] ?? at[0] + i * 1.0} dy={26} blur={9} len={1.0}
          style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 84, lineHeight: 1.3, color: accent_last && i === lines.length - 1 ? ACC : BONE, textAlign: 'center', maxWidth: TITLE_W}}>{l}</Rise>
      ))}
    </AbsoluteFill>
  </Env>
);

const Quote = ({dur, at, lines, by}) => (
  <Env dur={dur}>
    <ScrimCenter o={0.68} />
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', padding: '0 180px'}}>
      <Rule at={at[0]} w={70} style={{marginBottom: 34}} />
      {lines.map((l, i) => (
        <Rise key={i} at={at[i] ?? at[0] + 0.5 + i * 0.9} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 62, lineHeight: 1.35, color: BONE, textAlign: 'center'}}>{l}</Rise>
      ))}
      {by && <Rise at={at[0] + 1.6} style={{fontFamily: SANS, fontSize: 22, letterSpacing: em(0.3), color: DIM, marginTop: 30}}>{by}</Rise>}
    </AbsoluteFill>
  </Env>
);

// ---------------------------------------------------------------- list that builds on the words
const List = ({dur, at, head, items, accent_last, red}) => {
  const t = useT();
  const big = items.length <= 4 ? 54 : 48;
  return (
    <Env dur={dur}>
      <ScrimLeft w={60} />
      <div style={{position: 'absolute', left: 120, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        <Kicker at={at[0] - 0.2} color={red ? RED_T : ACC}>{head}</Kicker>
        <Rule at={at[0]} w={80} color={red ? RED : RUST} style={{margin: '18px 0 26px'}} />
        {items.map((it, i) => {
          const a = at[i] ?? at[at.length - 1] + 0.4 * (i - at.length + 1);
          const last = accent_last && i === items.length - 1;
          const settle = i < items.length - 1 && at[i + 1] !== undefined ? 1 - 0.35 * k(t, at[i + 1], at[i + 1] + 0.5) : 1;
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 24, marginBottom: 14, opacity: settle}}>
              <div style={{width: 22 * k(t, a, a + 0.5), height: 3, background: red ? RED : RUST, boxShadow: '0 1px 6px rgba(0,0,0,0.5)'}} />
              <Rise at={a} dy={0} style={{fontFamily: last ? SERIF : SANS, fontStyle: last ? 'italic' : 'normal', fontWeight: last ? 400 : 400, fontSize: last ? big + 4 : big,
                color: last ? ACC : red ? '#F1D5C9' : BONE, transform: `translateX(${(1 - k(t, a, a + 0.8)) * -24}px)`}}>{it}</Rise>
            </div>
          );
        })}
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- utilities checklist
const Checks = ({dur, at, rows}) => (
  <Env dur={dur}>
    <ScrimLeft w={60} />
    <div style={{position: 'absolute', left: 120, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 34}}>
      {rows.map(([lab, txt], i) => (
        <div key={i}>
          <Rise at={at[i]} style={{fontFamily: SANS, fontWeight: 500, fontSize: 30, letterSpacing: em(0.38), color: ACC}}>{lab}</Rise>
          <Rule at={at[i] + 0.15} w={60} color="rgba(238,231,219,0.5)" style={{margin: '10px 0 10px'}} />
          <Rise at={at[i] + 0.3} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 46, color: BONE}}>{txt}</Rise>
        </div>
      ))}
    </div>
  </Env>
);

// ---------------------------------------------------------------- the chain from bin to plate, along the top
const Process = ({dur, at, steps, at_step}) => {
  const t = useT();
  const x0 = 210, x1 = 1710, y = 120, n = steps.length;
  const X = (i) => x0 + ((x1 - x0) * i) / (n - 1);
  const p = at_step - 1 + k(t, at[0], at[0] + 0.9, 0, 1, INOUT);
  return (
    <Env dur={dur}>
      <ScrimTop h={300} />
      <svg width="1920" height="260" style={{position: 'absolute', left: 0, top: 0}}>
        <line x1={x0} y1={y} x2={x1} y2={y} stroke="rgba(238,231,219,0.28)" strokeWidth="2" />
        {p > 0 && <line x1={x0} y1={y} x2={X(Math.max(0, p))} y2={y} stroke={RUST} strokeWidth="3" />}
        {steps.map((s, i) => {
          const done = i <= p + 0.001;
          const cur = i === at_step;
          const on = cur ? k(t, at[0] + 0.5, at[0] + 1.0) : done ? 1 : 0;
          return (
            <g key={i}>
              <circle cx={X(i)} cy={y} r={cur ? 9 + 4 * on : 7} fill={on > 0.5 ? RUST : '#1a1816'} stroke={on > 0.5 ? RUST : 'rgba(238,231,219,0.55)'} strokeWidth="2" />
              {cur && <circle cx={X(i)} cy={y} r={13 + 16 * ((t * 0.9) % 1)} fill="none" stroke={RUST} strokeWidth="2" opacity={on * (1 - ((t * 0.9) % 1))} />}
              <text x={X(i)} y={y + 52} textAnchor="middle" fontFamily={SANS} fontWeight={cur ? 500 : 400} fontSize={cur ? 30 : 22} letterSpacing={cur ? 6 : 4}
                fill={cur ? BONE : done ? 'rgba(238,231,219,0.7)' : 'rgba(238,231,219,0.35)'} opacity={cur ? 0.35 + 0.65 * on : 1}
                style={{filter: 'drop-shadow(0 1px 4px rgba(0,0,0,0.85))'}}>{s}</text>
            </g>
          );
        })}
      </svg>
    </Env>
  );
};

export const OVERLAYS = {define: Define, stat: Stat, chapter: Chapter, timeline: Timeline, words: Words, quote: Quote, list: List, checks: Checks, process: Process};
// one-off components of PAGPAG (etym, daybook, parking, equation, clock, split, reloc) live in legacy/
