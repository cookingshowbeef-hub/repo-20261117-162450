// Film graphics (library from POLE OF COLD; palette, fonts and motion come from the film's style via ./style), 1920x1080 @30. Bone-white type, ice-blue accent, red for danger, film grain on full-frame cards.
// Every component gets {dur, at:[s...]} (beat times from its start, pinned to the narration) plus its own props.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Easing, Img, Sequence, continueRender, delayRender, interpolate, random, staticFile, useCurrentFrame} from 'remotion';
import {PAL, SANS, SERIF, MONO, DISPLAY, OUT, INOUT, RISE, em, SH, GRAIN_K, SCRIM} from './style';
import {FPS, k, useT, fadeOut, Env, Rise, Kicker, RuleF, Grain, ScrimLeftF, ScrimRightF, ScrimTopF} from './lib/core';
import {useFit, useFitTitle, brLines, TITLE_W} from './lib/FitText';

export const BONE = PAL.text, DIM = PAL.dim, ICE = PAL.accent, ICE_T = PAL.accent_text, RED = PAL.danger, WARM = PAL.warm, BG = PAL.bg, LAND = PAL.land, SEA = PAL.sea;   // from the film's style
const Rule = RuleF, ScrimLeft = ScrimLeftF, ScrimRight = ScrimRightF, ScrimTop = ScrimTopF;

// ---------------------------------------------------------------- title card + end text
// The title is measured with the real font and fitted to the title-safe width (1536 px): more lines before smaller type,
// never under 56 px, never cropped (the JAKARTA G01 bug: one 43-character line at 128 px ran off both sides).
const Title = ({dur, bg = BG, title = 'FILM TITLE', subtitle = ''}) => {
  const t = useT();
  const f = useFitTitle(title, {family: SANS, weight: 300, tracking: 0.45, maxLines: 3, max: 128, min: 56});
  const sub = useFit(subtitle, {family: SERIF, style: 'italic', maxWidth: TITLE_W, maxLines: 2, max: 46, min: 32});
  let i0 = 0;
  const nch = [...title].length;
  const st = Math.min(0.09, Math.max(0.02, (dur - 3.2) / Math.max(1, nch)));   // the last letter lands before the fade-out
  return (
    <AbsoluteFill style={{background: bg, opacity: fadeOut(t, dur, 0.8), justifyContent: 'center', alignItems: 'center'}}>
      {f.lines.map((word, li) => {
        const base = i0; i0 += [...word].length;
        return (
          <div key={li} style={{display: 'flex', paddingLeft: '0.45em', marginTop: li ? Math.round(f.size * 0.18) : 0}}>
            {[...word].map((c, j) => {
              const i = base + j;
              const u = k(t, 0.3 + i * st, 1.6 + i * st);
              return <span key={j} style={{fontFamily: DISPLAY, fontWeight: 300, fontSize: f.size, color: BONE, letterSpacing: `${0.45 + (1 - u) * f.extra}em`, opacity: u,
                filter: `blur(${(1 - u) * 12}px)`, whiteSpace: 'pre'}}>{c}</span>;
            })}
          </div>
        );
      })}
      <Rule at={1.4} w={100} style={{margin: '28px 0 30px'}} />
      <Rise at={1.8} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: sub.size, color: DIM, textAlign: 'center'}}>{brLines(sub, subtitle)}</Rise>
      <Grain />
    </AbsoluteFill>
  );
};
const EndText = ({dur, lines, title, subtitle}) => {
  const t = useT();
  const tt = dur - 5.0;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', opacity: 1 - k(t, tt - 1.0, tt - 0.2, 0, 1, INOUT)}}>
        {lines.map((l, i) => <Rise key={i} at={0.8 + i * 3.6} style={{fontFamily: SANS, fontSize: 44, color: BONE, marginBottom: 46, textAlign: 'center', maxWidth: TITLE_W}}>{l}</Rise>)}
      </AbsoluteFill>
      <Sequence from={Math.round(tt * FPS)} layout="none"><Title dur={dur - tt} bg="#000" title={title} subtitle={subtitle} /></Sequence>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- lower third (with an optional second line)
const Lower = ({dur, at, text, sub, side = 'right'}) => {                                   // right: the counter owns the bottom-left
  const ft = useFit(text, {family: SANS, maxWidth: 1100, maxLines: 2, max: 42, min: 30});
  const fs = useFit(sub || '', {family: SERIF, style: 'italic', maxWidth: 1100, maxLines: 2, max: 34, min: 26});
  return (
  <Env dur={dur}>
    <AbsoluteFill style={{background: `radial-gradient(ellipse 58% 36% at ${side === 'left' ? '10%' : '90%'} 100%, rgba(0,0,0,0.78) 0%, rgba(0,0,0,0.45) 50%, rgba(0,0,0,0) 100%)`}} />
    <div style={{position: 'absolute', [side]: 110, bottom: 100, textAlign: side}}>
      <Rule at={at[0]} w={56} style={{marginBottom: 14, marginLeft: side === 'right' ? 'auto' : 0}} />
      <Rise at={at[0] + 0.15} style={{fontFamily: SANS, fontSize: ft.size, color: BONE, whiteSpace: 'nowrap'}}>{brLines(ft, text)}</Rise>
      {sub && <Rise at={at[0] + 0.45} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: fs.size, color: '#D6DEE6', marginTop: 6, whiteSpace: 'nowrap'}}>{brLines(fs, sub)}</Rise>}
    </div>
  </Env>
  );
};

// archival date stamp, top left, typewriter
const Stamp = ({dur, at, text}) => {
  const t = useT();
  const n = Math.floor(k(t, at[0], at[0] + 1.2, 0, text.length, Easing.linear));
  return (
    <Env dur={dur}>
      <div style={{position: 'absolute', left: 96, top: 82, padding: '12px 22px', border: `2px solid rgba(238,241,244,0.7)`, background: 'rgba(0,0,0,0.55)',
        fontFamily: MONO, fontSize: 30, letterSpacing: em(0.12), color: BONE, opacity: k(t, at[0] - 0.2, at[0] + 0.2)}}>
        {text.slice(0, n)}<span style={{opacity: (t * 2) % 1 < 0.5 ? 1 : 0}}>▍</span>
      </div>
    </Env>
  );
};

// ---------------------------------------------------------------- maps
const useJson = (file) => {
  const [data, setData] = useState(null);
  const [h] = useState(() => delayRender(file));
  useEffect(() => { fetch(staticFile(file)).then((r) => r.json()).then((j) => { setData(j); continueRender(h); }); }, [file, h]);
  return data;
};
const keyed = (t, keys) => {                 // keys: [[t, a, b, c], ...] -> interpolated [a, b, c]
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const u = k(t, keys[i - 1][0], keys[i][0], 0, 1, INOUT);
      return keys[i].slice(1).map((v, j) => keys[i - 1][j + 1] + (v - keys[i - 1][j + 1]) * u);
    }
  }
  return keys[keys.length - 1].slice(1);
};
const plen = (pts) => pts.reduce((s, p, i) => (i ? s + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0), 0);
const MapView = ({dur, at, map, cam, region, overlay, lines = [], pts = [], caption, counter, isobars, fullframe = true}) => {
  const t = useT();
  const g = useJson(`geo/${map}.json`);
  if (!g) return null;
  const A = (i) => at[i] ?? at[at.length - 1];
  const [cx, cy, z0] = keyed(t, cam.map((c) => [typeof c[0] === 'string' ? A(+c[0].slice(1)) + (c[4] || 0) : c[0], c[1], c[2], c[3]]));
  const z = z0 * (1 + 0.07 * Math.min(1, t / Math.max(dur, 1)));     // slow continuous push: a map is never a still frame
  const tf = `translate(${960 - cx * z},${540 - cy * z}) scale(${z})`;
  const sw = (w) => w / z;
  return (
    <Env dur={dur} bg={fullframe ? SEA : undefined} fin={0.6}>
      <svg width="1920" height="1080" style={{position: 'absolute'}}>
        <g transform={tf}>
          {g.land.map((d, i) => <path key={i} d={d} fill={LAND} stroke="rgba(174,184,194,0.28)" strokeWidth={sw(1)} />)}
          {region && g.region && <path d={g.region} fill="rgba(111,174,219,0.16)" stroke={ICE} strokeWidth={sw(2.5)} opacity={k(t, A(region.at ?? 0), A(region.at ?? 0) + 1)} />}
          {g.rivers.map((d, i) => <path key={i} d={d} fill="none" stroke="rgba(111,174,219,0.55)" strokeWidth={sw(1.4)} />)}
          {isobars && [0, 1, 2, 3, 4].map((i) => {
            const [x, y] = g.pts[isobars.center];
            return <ellipse key={i} cx={x} cy={y} rx={(120 + i * 95) * k(t, A(isobars.at) + i * 0.25, A(isobars.at) + i * 0.25 + 1.2)} ry={(80 + i * 66) * k(t, A(isobars.at) + i * 0.25, A(isobars.at) + i * 0.25 + 1.2)}
              fill="none" stroke={ICE_T} strokeWidth={sw(2)} opacity={0.75 - i * 0.12} />;
          })}
          {isobars && <text x={g.pts[isobars.center][0]} y={g.pts[isobars.center][1] + 30 / z} textAnchor="middle" fontFamily={SANS} fontWeight="500"
            fontSize={84 / z} fill={ICE_T} opacity={k(t, A(isobars.at), A(isobars.at) + 0.8)}>H</text>}
          {overlay && g.overlay && (() => {                          // slide: the outline travels in from the east and settles
            const u = overlay.slide ? k(t, A(overlay.at), A(overlay.at) + 2.0, 0, 1, Easing.bezier(0.2, 0, 0.1, 1)) : 1;
            return <path d={g.overlay} transform={`translate(${(1 - u) * 1100},${(1 - u) * -120})`} fill={`rgba(111,174,219,${0.22 * (overlay.slide ? u : 1)})`}
              stroke={ICE_T} strokeWidth={sw(3)} strokeDasharray="20000"
              strokeDashoffset={overlay.slide ? 0 : 20000 * (1 - k(t, A(overlay.at), A(overlay.at) + 2.2, 0, 1, INOUT))} opacity={overlay.slide ? k(t, A(overlay.at), A(overlay.at) + 0.5) : 1} />;
          })()}
          {lines.map((l, i) => {
            const P = g.lines[l.name]; if (!P) return null;
            const L = plen(P); const u = k(t, A(l.at), A(l.at) + (l.len || 2.5), 0, 1, INOUT);
            return <polyline key={i} points={P.map((p) => p.join(',')).join(' ')} fill="none" stroke={l.color || WARM} strokeWidth={sw(l.w || 4)}
              strokeLinecap="round" strokeLinejoin="round" strokeDasharray={l.dash ? `${sw(10)} ${sw(9)}` : `${L} ${L}`} strokeDashoffset={l.dash ? 0 : L * (1 - u)}
              opacity={l.dash ? u : 1} />;
          })}
          {pts.map((p, i) => {
            const [x, y] = g.pts[p.name]; const u = k(t, A(p.at), A(p.at) + 0.6);
            return <g key={i} opacity={u}><circle cx={x} cy={y} r={sw(p.big ? 11 : 7)} fill={p.color || BONE} />
              {p.big && <circle cx={x} cy={y} r={sw(11 + 18 * ((t * 0.8) % 1))} fill="none" stroke={p.color || BONE} strokeWidth={sw(2)} opacity={1 - ((t * 0.8) % 1)} />}</g>;
          })}
        </g>
      </svg>
      {pts.map((p, i) => {
        const [x, y] = g.pts[p.name]; const sx = 960 + (x - cx) * z, sy = 540 + (y - cy) * z;
        const [dx, dy] = p.off || [18, -40];
        return <div key={i} style={{position: 'absolute', left: sx + dx, top: sy + dy, opacity: k(t, A(p.at) + 0.2, A(p.at) + 0.8), whiteSpace: 'nowrap',
          fontFamily: SANS, fontWeight: p.big ? 500 : 400, fontSize: p.big ? 36 : 28, letterSpacing: p.big ? '0.2em' : '0.06em', color: BONE, textShadow: SH,
          transform: p.right === false ? 'translateX(-100%)' : undefined}}>{p.label || p.name}</div>;
      })}
      {counter && (() => {
        const u = k(t, A(counter.at), A(counter.at) + (counter.len || 2.5), 0, 1, INOUT);
        return <div style={{position: 'absolute', right: 120, bottom: 110, textAlign: 'right', opacity: k(t, A(counter.at) - 0.2, A(counter.at) + 0.3)}}>
          <div style={{fontFamily: SANS, fontWeight: 300, fontSize: 110, color: BONE, textShadow: SH, fontVariantNumeric: 'tabular-nums'}}>
            {counter.prefix || ''}{Math.round(counter.to * u).toLocaleString('en-US')} {counter.unit}</div>
          <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 36, color: DIM, textShadow: SH}}>{counter.sub}</div></div>;
      })()}
      {caption && <div style={{position: 'absolute', left: 110, ...(caption.pos === 'bottom' ? {bottom: 110} : {top: 90})}}>
        {caption.kicker && <Kicker at={A(caption.at ?? 0)}>{caption.kicker}</Kicker>}
        <Rule at={A(caption.at ?? 0) + 0.2} w={70} style={{margin: '16px 0 16px'}} />
        <Rise at={A(caption.at ?? 0) + 0.35} style={{fontFamily: SANS, fontSize: 52, color: BONE}}>{caption.title}</Rise>
        {caption.sub && <Rise at={A(caption.sub_at ?? caption.at ?? 0) + 0.6} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 36, color: DIM, marginTop: 8, maxWidth: 900}}>{caption.sub}</Rise>}
      </div>}
      {fullframe && <Grain o={0.05} />}
    </Env>
  );
};

// two labels on a split screen
const SplitLabels = ({dur, at, left, right}) => (
  <Env dur={dur}>
    <ScrimTop o={0.55} />
    <div style={{position: 'absolute', left: 0, width: 958, top: 70, textAlign: 'center'}}><Kicker at={at[0]} color={WARM}>{left[0]}</Kicker>
      <Rise at={at[0] + 0.3} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 38, color: BONE, marginTop: 10}}>{left[1]}</Rise></div>
    <div style={{position: 'absolute', left: 962, width: 958, top: 70, textAlign: 'center'}}><Kicker at={at[1] ?? at[0] + 0.6}>{right[0]}</Kicker>
      <Rise at={(at[1] ?? at[0] + 0.6) + 0.3} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 38, color: BONE, marginTop: 10}}>{right[1]}</Rise></div>
    <div style={{position: 'absolute', left: 958, top: 0, width: 4, height: 1080 * k(useT(), 0, 0.8), background: BONE, opacity: 0.85}} />
  </Env>
);

// record boards: rows that build on the words
const Records = ({dur, at, rows, note}) => (
  <Env dur={dur}>
    <ScrimRight o={0.85} />
    <div style={{position: 'absolute', right: 120, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 34, width: 760}}>
      {rows.map(([place, temp, date, color], i) => (
        <div key={i} style={{display: 'flex', alignItems: 'baseline', justifyContent: 'flex-end', gap: 30}}>
          <div style={{textAlign: 'right'}}>
            <Rise at={at[i]} style={{fontFamily: SANS, fontWeight: 500, fontSize: 30, letterSpacing: em(0.32), color: color || ICE_T}}>{place}</Rise>
            <Rise at={at[i] + 0.2} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 28, color: DIM}}>{date}</Rise></div>
          <Rise at={at[i] + 0.1} dy={30} blur={10} style={{fontFamily: SANS, fontWeight: 300, fontSize: 104, color: BONE, minWidth: 330, textAlign: 'right'}}>{temp}</Rise>
        </div>))}
      {note && <Rise at={at[rows.length] ?? at[rows.length - 1] + 1.5} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 32, color: BONE, textAlign: 'right'}}>{note}</Rise>}
    </div>
  </Env>
);

// two bars: Arctic vs the whole globe
const Bars = ({dur, at, rows, sub}) => {
  const t = useT();
  const mx = Math.max(...rows.map((r) => r[1]));
  return (
    <Env dur={dur}>
      <ScrimLeft w={66} o={0.85} />
      <div style={{position: 'absolute', left: 120, top: 330, width: 900}}>
        {rows.map(([lab, v, txt], i) => (
          <div key={i} style={{marginBottom: 44}}>
            <Rise at={at[i]} style={{fontFamily: SANS, fontWeight: 500, fontSize: 28, letterSpacing: em(0.3), color: i ? RED : DIM}}>{lab}</Rise>
            <div style={{height: 46, marginTop: 12, width: 760 * (v / mx) * k(t, at[i] + 0.2, at[i] + 1.6, 0, 1, INOUT), background: i ? RED : DIM}} />
            <Rise at={at[i] + 1.2} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 32, color: BONE, marginTop: 8}}>{txt}</Rise>
          </div>))}
        <Rise at={at[rows.length] ?? at[0] + 3} style={{fontFamily: SANS, fontSize: 22, letterSpacing: em(0.2), color: DIM}}>{sub}</Rise>
      </div>
    </Env>
  );
};

export const FILM = {title: Title, end_text: EndText, lower: Lower, stamp: Stamp, map: MapView, split_labels: SplitLabels, records: Records, bars: Bars};
// one-off components of POLE OF COLD (loop, daylight, bowl, thermo, tod, engine, permafrost, threshold, body, range) live in legacy/
