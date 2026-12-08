// WORDS family (adaptive, level 2). Text graphics that must add something the narration does not already say (see the
// necessity check in KE_HOACH_HINH.md): a keyword, a number with its scale, a label pinned to the picture, two ideas set
// against each other, a definition with a visual. Layouts:
//   keyword-reveal         {lines: [...], keyword: "word"}  (not `key`: React keeps that prop)  one word large behind a mask, the rest small around it
//   data-reveal            {value, to, unit, from, decimals, of, context, src, prefix, locale}  the number counts up (a range when
//                          `to` is set: both ends count), a bar shows it against `of`; locale formats it (vi-VN: 1.234,5)
//   tracked-annotation     {text, sub, target: [x, y], side}  ring on a point of the footage, an elbow leader, the label types on
//   conceptual-comparison  {left: {term, points}, right: {term, points}, relation: "vs" | "≠" | "→" | "="}
//   visual-definition      {term, pron, definition, visual: {image | path, viewBox, caption}}  needs its visual (MISSING_ASSET)
//   quote                  {lines: [...], by}  a spoken or written line in the editorial role, a tall mark, attribution after it
//   definition             {term, pron, senses: [...], lang}  dictionary entry without a picture: term large, senses numbered
import React from 'react';
import {AbsoluteFill, Img} from 'remotion';
import {Env, Txt, In, Line, Backdrop, Missing, assetUrl, rgba, role, k, useT, W, H} from './kit';

const KeywordReveal = ({S, dur, at, lines = [], keyword}) => {
  const t = useT(), a = at[0] ?? 0, word = keyword || lines[0];
  const rest = lines.filter((l) => l !== word);
  const u = k(t, a + 0.2, a + 0.2 + S.motion.in * 1.2, 0, 1, S.ease.out);
  const st = role(S, 'title');
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="center" />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        {rest[0] && <Txt S={S} r="label" at={a} color={S.pal.accent_text} align="center">{rest[0]}</Txt>}
        <div style={{position: 'relative', margin: `${S.space.gap}px 0`}}>
          <Txt S={S} r="title" at={a + 0.15} maxWidth={W - 2 * S.safe.x} maxLines={2} align="center" style={{fontSize: st.fontSize * 1.25, letterSpacing: '0.02em'}} motion="wipe">{word}</Txt>
          <div style={{position: 'absolute', left: 0, bottom: -10, height: S.stroke.bold, width: `${u * 100}%`, background: S.pal.accent}} />
        </div>
        {rest.slice(1).map((l, i) => <Txt key={i} S={S} r="sub" at={(at[i + 1] ?? a + 0.8 + i * 0.6)} color={S.pal.dim} align="center" maxWidth={W * 0.6}>{l}</Txt>)}
      </AbsoluteFill>
    </Env>
  );
};

const DataReveal = ({S, dur, at, value, to, unit, from = 0, decimals = 0, of, context, src, prefix = '', locale = 'en-US'}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const u = k(t, a + 0.2, a + 1.5, 0, 1, S.ease.out);   // settled well before the peak frame
  const fmt = (x) => x.toLocaleString(locale, {minimumFractionDigits: decimals, maximumFractionDigits: decimals});
  const lo = from + (Number(value) - from) * u;
  const num = `${prefix}${fmt(lo)}${to != null ? ` – ${fmt(from + (Number(to) - from) * u)}` : ''}`;
  const nst = role(S, 'number');
  const share = of ? Math.max(0, Math.min(1, Number(value) / Number(of))) : null;
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="left" box={{x: M.margin_x - M.pad, y: H * 0.28 - M.pad, w: 980, h: H * 0.46}} />
      {(S.background === 'scrim') && <AbsoluteFill style={{opacity: k(t, a - 0.3, a + 0.4, 0, 1, S.ease.out),
        background: `radial-gradient(ellipse 760px 380px at ${M.margin_x + 330}px ${H * 0.28 + 150}px, rgba(0,0,0,${S.opacity.scrim * 0.6}) 0%, rgba(0,0,0,0) 100%)`}} />}
      <div style={{position: 'absolute', left: M.margin_x, top: H * 0.28, width: 940}}>
        <Line S={S} at={a} w={120} weight="bold" style={{marginBottom: M.gap}} />
        <In S={S} at={a}><div style={{...nst, color: S.pal.text, fontVariantNumeric: 'tabular-nums', lineHeight: 1, whiteSpace: 'nowrap'}}>
          {num}{unit && <span style={{...nst, fontSize: Math.round(nst.fontSize * 0.42), fontWeight: Math.min(nst.fontWeight, 600), color: S.pal.accent_text, marginLeft: '0.3em'}}>{unit}</span>}</div></In>
        {share != null && (
          <div style={{marginTop: M.gap * 1.4, width: 860, height: 14, background: rgba(S.pal.text, S.opacity.grid)}}>
            <div style={{width: `${share * 100 * u}%`, height: '100%', background: S.pal.warm}} />
          </div>)}
        {share != null && <Txt S={S} r="caption" at={a + 1.4} color={S.pal.dim} style={{marginTop: 10}}>{`/ ${Number(of).toLocaleString(locale)} ${unit || ''}`}</Txt>}
        {context && <Txt S={S} r="body" at={(at[1] ?? a + 1.0)} maxWidth={900} maxLines={3} style={{marginTop: M.gap}}>{context}</Txt>}
        {src && <Txt S={S} r="caption" at={a + 1.6} color={S.pal.dim} maxWidth={900} style={{marginTop: M.gap}}>{src}</Txt>}
      </div>
    </Env>
  );
};

const TrackedAnnotation = ({S, dur, at, text, sub, target = [1100, 560], side = 'right'}) => {
  const t = useT(), a = at[0] ?? 0;
  const [x, y] = target;
  const dx = side === 'right' ? 1 : -1;
  const ex = x + dx * 140, ey = y - 120, lx = ex + dx * 320;
  const r1 = k(t, a, a + 0.6, 0, 1, S.ease.out), r2 = k(t, a + 0.3, a + 1.0, 0, 1, S.ease.inout);
  const pulse = (t * 0.8) % 1;
  const seg1 = Math.hypot(ex - x, ey - y), seg2 = Math.abs(lx - ex);
  return (
    <Env S={S} dur={dur}>
      <svg width={W} height={H} style={{position: 'absolute'}}>
        <circle cx={x} cy={y} r={22 * r1} fill="none" stroke={S.pal.text} strokeWidth={S.stroke.line} />
        <circle cx={x} cy={y} r={22 + 30 * pulse} fill="none" stroke={S.pal.accent} strokeWidth={S.stroke.hair} opacity={r1 * (1 - pulse)} />
        <circle cx={x} cy={y} r={5} fill={S.pal.warm} opacity={r1} />
        <polyline points={`${x + dx * 16},${y - 16} ${ex},${ey} ${lx},${ey}`} fill="none" stroke={S.pal.text} strokeWidth={S.stroke.line}
          strokeDasharray={seg1 + seg2} strokeDashoffset={(seg1 + seg2) * (1 - r2)} />
      </svg>
      <div style={{position: 'absolute', top: ey - 70, ...(side === 'right' ? {left: ex + 12} : {right: W - ex + 12}), width: 560, textAlign: side === 'right' ? 'left' : 'right'}}>
        <Txt S={S} r="head" at={a + 0.9} maxWidth={560} maxLines={2} motion="type" style={{fontSize: S.px('head') * 0.6}}>{text}</Txt>
        {sub && <Txt S={S} r="caption" at={a + 1.4} color={S.pal.dim} maxWidth={560} style={{marginTop: 34}}>{sub}</Txt>}
      </div>
    </Env>
  );
};

const ConceptualComparison = ({S, dur, at, left = {}, right = {}, relation = 'vs'}) => {
  const t = useT(), a = at[0] ?? 0, b = at[1] ?? a + 0.8, M = S.space;
  const colW = (W - 2 * M.margin_x - 220) / 2;
  const Col = ({c, x, start, color}) => (
    <div style={{position: 'absolute', left: x, top: H * 0.3, width: colW}}>
      <Txt S={S} r="head" at={start} maxWidth={colW} maxLines={2} color={color}>{c.term}</Txt>
      <Line S={S} at={start + 0.2} w={colW * 0.5} color={color} style={{margin: `${M.gap}px 0`}} />
      {(c.points || []).map((p, i) => <Txt key={i} S={S} r="body" at={start + 0.5 + i * S.motion.stagger} maxWidth={colW} maxLines={2} style={{marginBottom: M.gap * 0.6}}>{p}</Txt>)}
    </div>
  );
  const g = k(t, b - 0.2, b + 0.6, 0, 1, S.ease.out);
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="center" kind={S.background === 'scrim' ? 'scrim' : S.background} box={{x: M.margin_x - M.pad, y: H * 0.24, w: W - 2 * (M.margin_x - M.pad), h: H * 0.54}} />
      <Col c={left} x={M.margin_x} start={a} color={S.pal.text} />
      <div style={{position: 'absolute', left: W / 2 - 110, width: 220, top: H * 0.3, textAlign: 'center', opacity: g, transform: `scale(${0.8 + 0.2 * g})`,
        fontFamily: S.font.display, fontWeight: 800, fontSize: S.px('head') * 1.1, color: S.pal.accent_text}}>{relation}</div>
      <Col c={right} x={W / 2 + 110} start={b} color={S.pal.warm} />
    </Env>
  );
};

const VisualDefinition = ({S, dur, at, term, pron, definition, visual = {}, label = 'DEFINITION'}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const vx = W * 0.56, vy = H * 0.2, vw = W * 0.36, vh = H * 0.6;
  const img = assetUrl(visual.image);
  const draw = k(t, a + 0.6, a + 2.4, 0, 1, S.ease.inout);
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="left" box={{x: M.margin_x - M.pad, y: vy - M.pad, w: W * 0.42, h: vh + 2 * M.pad}} />
      <div style={{position: 'absolute', left: M.margin_x, top: vy, width: W * 0.4}}>
        <Txt S={S} r="label" at={a} color={S.pal.accent_text}>{label}</Txt>
        <Txt S={S} r="title" at={a + 0.15} maxWidth={W * 0.4} maxLines={2} style={{marginTop: M.gap * 0.5}}>{term}</Txt>
        {pron && <Txt S={S} r="caption" at={a + 0.4} color={S.pal.dim}>{`/ ${pron} /`}</Txt>}
        <Line S={S} at={a + 0.5} w={140} style={{margin: `${M.gap}px 0`}} />
        <Txt S={S} r="body" at={a + 0.7} maxWidth={W * 0.38} maxLines={4}>{definition}</Txt>
      </div>
      {img ? (
        <div style={{position: 'absolute', left: vx, top: vy, width: vw, height: vh, overflow: 'hidden', borderRadius: S.depth ? 6 : 0,
          boxShadow: S.depth ? S.shadow.panel : 'none', clipPath: `inset(0 ${(1 - draw) * 100}% 0 0)`}}>
          <Img src={img} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${1.06 - 0.06 * k(t, 0, dur)})`}} />
        </div>
      ) : visual.path ? (
        <svg width={vw} height={vh} viewBox={visual.viewBox || '0 0 100 100'} style={{position: 'absolute', left: vx, top: vy, overflow: 'visible'}}>
          {[].concat(visual.path).map((d, i) => <path key={i} d={d} fill="none" stroke={i ? S.pal.warm : S.pal.text} strokeWidth={Math.max(3, S.stroke.bold)} pathLength={1}
            strokeDasharray={1} strokeDashoffset={1 - draw} vectorEffect="non-scaling-stroke" />)}
        </svg>
      ) : <Missing S={S} what="visual-definition visual (image or path)" x={vx} y={vy} w={vw} h={vh} />}
      {visual.caption && <div style={{position: 'absolute', left: vx, top: vy + vh + 12, width: vw}}><Txt S={S} r="caption" at={a + 1.6} color={S.pal.dim} maxWidth={vw}>{visual.caption}</Txt></div>}
    </Env>
  );
};

const Quote = ({S, dur, at, lines = [], by}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const size = Math.min(S.px('head') * 0.7, 66);
  const last = at[lines.length - 1] ?? a + 0.5 + (lines.length - 1) * 0.9;
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="left" box={{x: M.margin_x - M.pad, y: H * 0.24, w: W * 0.66, h: H * 0.52}} />
      <div style={{position: 'absolute', left: M.margin_x, top: H * 0.22, fontFamily: S.font.editorial, fontSize: 260, lineHeight: 1, color: S.pal.accent,
        opacity: 0.55 * k(t, a, a + 0.8, 0, 1, S.ease.out)}}>“</div>
      <div style={{position: 'absolute', left: M.margin_x + 150, top: H * 0.32, width: W * 0.58}}>
        {lines.map((l, i) => <In key={i} S={S} at={at[i] ?? a + 0.3 + i * 0.9} len={1.0}>
          <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: size, lineHeight: 1.25, color: S.pal.text, marginBottom: M.gap * 0.5}}>{l}</div></In>)}
        {by && <div style={{display: 'flex', alignItems: 'center', gap: M.gap, marginTop: M.gap}}>
          <Line S={S} at={last + 0.6} w={60} />
          <Txt S={S} r="label" at={last + 0.8} color={S.pal.dim}>{by}</Txt></div>}
      </div>
    </Env>
  );
};

const Definition = ({S, dur, at, term, pron, senses = [], lang}) => {
  const a = at[0] ?? 0, M = S.space;
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="left" box={{x: M.margin_x - M.pad, y: H * 0.22, w: W * 0.6, h: H * 0.56}} />
      <div style={{position: 'absolute', left: M.margin_x, top: H * 0.26, width: W * 0.56}}>
        {lang && <Txt S={S} r="label" at={a} color={S.pal.accent_text}>{lang}</Txt>}
        <Txt S={S} r="title" at={a + 0.15} maxWidth={W * 0.56} maxLines={1} style={{marginTop: M.gap * 0.5}}>{term}</Txt>
        {pron && <Txt S={S} r="sub" at={a + 0.45} color={S.pal.dim} style={{fontStyle: 'normal'}}>{pron}</Txt>}
        <Line S={S} at={a + 0.6} w={220} style={{margin: `${M.gap}px 0`}} />
        {senses.map((x, i) => <div key={i} style={{display: 'flex', gap: M.gap, marginBottom: M.gap * 0.6}}>
          <Txt S={S} r="label" at={(at[i + 1] ?? a + 0.9 + i * 0.7)} color={S.pal.accent_text} style={{fontFamily: S.font.data, minWidth: 40}}>{String(i + 1)}</Txt>
          <Txt S={S} r="body" at={(at[i + 1] ?? a + 0.9 + i * 0.7) + 0.1} maxWidth={W * 0.5} maxLines={2} style={{fontFamily: S.font.editorial, fontStyle: 'italic'}}>{x}</Txt></div>)}
      </div>
    </Env>
  );
};

export const WORDS = {quote: Quote, definition: Definition, 'keyword-reveal': KeywordReveal, 'data-reveal': DataReveal, 'tracked-annotation': TrackedAnnotation,
  'conceptual-comparison': ConceptualComparison, 'visual-definition': VisualDefinition};
