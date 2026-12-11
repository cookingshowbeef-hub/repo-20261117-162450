// WORDS family (adaptive, level 2). Text graphics that must add something the narration does not already say (see the
// necessity check in KE_HOACH_HINH.md): a keyword, a number with its scale, a label pinned to the picture, two ideas set
// against each other, a definition with a visual. Layouts:
//   keyword-reveal         {lines: [...], keyword: "word"}  (not `key`: React keeps that prop)  one word large behind a mask, the rest small around it
//   data-reveal            {value, to, unit, from, decimals, of, context, src, prefix, locale, scope, label, isotype}
//                          number counts up; when `isotype` ({per, cols, note}) is set, a proportional dot field fills in sync
//                          with the counter (including the fractional last dot); legacy props (to, of, context, src) stay intact
//   elevation-ruler        {title, scope, unit, max, step, items: [{label, sub, value, from, to, approx, prefix, accent}], note, locale}
//                          vertical elevation ruler with stylized terrain relief behind it; supports both point values and ranges
//   area-compare           {title, scope, unit, items: [{label, sub, value, approx, accent, magnify}], note, locale}
//                          nested proportional area squares (side proportional to sqrt(value)) with a magnifying inset for tiny values
//   tracked-annotation     {text, sub, target: [x, y], side}  ring on a point of the footage, an elbow leader, the label types on
//   conceptual-comparison  {left: {term, points}, right: {term, points}, relation: "vs" | "≠" | "→" | "="}
//   visual-definition      {term, pron, definition, visual: {image | path, viewBox, caption}}  needs its visual (MISSING_ASSET)
//   quote                  {lines: [...], by}  a spoken or written line in the editorial role, a tall mark, attribution after it
//   definition             {term, pron, senses: [...], lang}  dictionary entry without a picture: term large, senses numbered
import React from 'react';
import {AbsoluteFill, Img} from 'remotion';
import {Env, Txt, In, Line, Backdrop, Missing, KickerRule, assetUrl, rgba, role, k, useT, W, H} from './kit';
import {PaperDefs, Grain} from '../lib/texkit';

const pal2 = (S) => S.pal.second || S.pal.warm || S.pal.accent;
const accentTxt = (S) => S.pal.accent_text || S.pal.accent;
const landCol = (S) => S.pal.land || rgba(S.pal.text, 0.16);
const cl = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
const fmtV = (x, locale = 'vi-VN', decimals = 0) => Number(x).toLocaleString(locale, {minimumFractionDigits: decimals, maximumFractionDigits: decimals});
const haloShadow = (S) => `0 2px 14px ${rgba(S.pal.bg, 0.95)}, 0 1px 4px rgba(0,0,0,0.92), 0 0 28px ${rgba(S.pal.bg, 0.72)}`;

// SVG pie-sector path for fractional dot (0 < frac < 1), starting at 12 o'clock clockwise so the missing wedge is unmistakable
const sectorPath = (cx, cy, r, frac) => {
  const f = cl(frac, 0, 0.999);
  const a0 = -Math.PI / 2;
  const a1 = a0 + f * Math.PI * 2;
  const x0 = cx + r * Math.cos(a0), y0 = cy + r * Math.sin(a0);
  const x1 = cx + r * Math.cos(a1), y1 = cy + r * Math.sin(a1);
  const large = f > 0.5 ? 1 : 0;
  return `M${cx},${cy} L${x0.toFixed(2)},${y0.toFixed(2)} A${r},${r} 0 ${large} 1 ${x1.toFixed(2)},${y1.toFixed(2)} Z`;
};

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

// Sample per-frame OpenCV delta [dx, dy] smoothly (optional camera coupling for composite overlays)
const sampleTrackDelta = (track, t) => {
  if (!track || !Array.isArray(track.delta) || !track.delta.length) return [0, 0];
  const fps = track.fps || 30, str = track.strength ?? 1.0;
  const f = cl(t * fps, 0, track.delta.length - 1);
  const i0 = Math.floor(f), i1 = Math.min(track.delta.length - 1, i0 + 1), fr = f - i0;
  return [
    (track.delta[i0][0] + (track.delta[i1][0] - track.delta[i0][0]) * fr) * str,
    (track.delta[i0][1] + (track.delta[i1][1] - track.delta[i0][1]) * fr) * str,
  ];
};

const DataReveal = ({S, dur, at, value, to, unit, from = 0, decimals = 0, of, context, src, prefix = '', locale = 'en-US', scope, label, isotype, track}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const fmt = (x) => Number(x).toLocaleString(locale, {minimumFractionDigits: decimals, maximumFractionDigits: decimals});
  const nst = role(S, 'number');

  // Visual measurement mode (S1 v2): bare hero figure on footage + horizontal 10x10 isotype blocks (NO big dashboard box)
  if (isotype && Number(isotype.per) > 0) {
    const endT = at[1] ?? a + 2.7;
    const u = k(t, a + 0.25, endT, 0, 1, S.ease.inout);
    const totalExact = Math.max(0, Number(value) / Number(isotype.per));
    const fullCount = Math.floor(totalExact);
    const rem = totalExact - fullCount;
    const hasRem = rem > 0.001;
    const totalDots = fullCount + (hasRem ? 1 : 0);
    const blockSize = isotype.block || 100;             // 10x10 = 100 dots = 10 triệu
    const bCols = Math.round(Math.sqrt(blockSize)) || 10;
    const bRows = Math.ceil(blockSize / bCols);
    const numBlocks = Math.ceil(totalDots / blockSize); // 3 blocks: 100 + 100 + 18
    const exactNow = totalExact * u;
    const curVal = Math.round(from + (Number(value) - from) * u);
    const numStr = `${prefix}${fmt(u >= 0.999 ? Number(value) : curVal)}`;
    const scopeTxt = scope || label;
    const blockLabel = isotype.blockLabel || '10 triệu';
    const sec = pal2(S), accT = accentTxt(S);
    const fadeIn = k(t, a, a + 0.5, 0, 1, S.ease.out);
    const noteIn = k(t, endT - 0.2, endT + 0.45, 0, 1, S.ease.out);

    // Block geometry placed cleanly along the lower half (configurable via isotype.dotY/pitch/dotR/blockGap so skyline/subject stays 100% clear)
    const ox = isotype.dotX ?? 136, oy = isotype.dotY ?? 534;
    const pitch = isotype.pitch ?? 29, dotR = isotype.dotR ?? 9.4;
    const blockW = (bCols - 1) * pitch + dotR * 2, blockGap = isotype.blockGap ?? 76;
    const [tdx, tdy] = sampleTrackDelta(track, t);
    const blockX = (bi) => ox + bi * (blockW + blockGap);
    const dotPos = (idx) => {
      const bi = Math.floor(idx / blockSize);
      const local = idx % blockSize;
      const c = local % bCols, r = Math.floor(local / bCols);
      return {bi, cx: blockX(bi) + dotR + c * pitch, cy: oy + dotR + r * pitch};
    };
    const lastPos = dotPos(totalDots - 1);
    const blockBottom = oy + (bRows - 1) * pitch + dotR * 2;
    const sh = haloShadow(S);

    return (
      <Env S={S} dur={dur}>
        {/* Soft cinema top-and-bottom gradient scrim only: center skyline / subject stays crisp and unobscured */}
        <AbsoluteFill style={{opacity: fadeIn,
          background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.72)} 0%, ${rgba(S.pal.bg, 0.18)} 24%, ${rgba(S.pal.bg, 0.0)} 38%, ${rgba(S.pal.bg, 0.0)} 56%, ${rgba(S.pal.bg, 0.62)} 70%, ${rgba(S.pal.bg, 0.88)} 100%)`}} />
        {/* Localized radial softness behind top-left headline */}
        <AbsoluteFill style={{opacity: fadeIn,
          background: `radial-gradient(ellipse 840px 260px at 420px 150px, ${rgba(S.pal.bg, 0.56)} 0%, transparent 72%)`}} />

        {/* Bare hero typography directly on footage (top-left) */}
        <div style={{position: 'absolute', left: 136, top: isotype.heroTop ?? 86, width: 1120}}>
          {scopeTxt && (
            <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 10}}>
              <KickerRule S={S} />
              <Txt S={S} r="label" at={a + 0.05} color={accT} maxWidth={1060} maxLines={1} style={{textShadow: sh}}>{scopeTxt}</Txt>
            </div>
          )}
          <div style={{display: 'flex', alignItems: 'baseline', gap: 22, opacity: fadeIn, transform: `translateY(${(1 - fadeIn) * 14}px)`}}>
            <div style={{...nst, fontSize: Math.min(nst.fontSize, 134), color: S.pal.text, fontVariantNumeric: 'tabular-nums',
              lineHeight: 0.96, whiteSpace: 'nowrap', letterSpacing: '0.01em', textShadow: sh}}>
              {numStr}
            </div>
            {unit && (
              <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontWeight: 500, fontSize: 50, color: accT,
                whiteSpace: 'nowrap', lineHeight: 1, textShadow: sh}}>
                {unit}
              </div>
            )}
          </div>
          {/* Thin hairline accent rule */}
          <div style={{marginTop: 18, width: 640, height: 2, background: rgba(S.pal.text, 0.18)}}>
            <div style={{width: `${u * 100}%`, height: 2, background: `linear-gradient(90deg, ${S.pal.accent}, ${sec})`}} />
          </div>
        </div>

        {/* Floating 10x10 isotype blocks directly over bottom scrim (optionally camera-coupled via OpenCV track) */}
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
          <g transform={`translate(${tdx.toFixed(2)} ${tdy.toFixed(2)})`}>
          <defs>
            <radialGradient id="isoDotGrad" cx="35%" cy="30%" r="72%">
              <stop offset="0%" stopColor={accT} />
              <stop offset="72%" stopColor={S.pal.accent} />
              <stop offset="100%" stopColor={S.pal.accent} stopOpacity="0.92" />
            </radialGradient>
            <filter id="isoShadow" x="-30%" y="-30%" width="160%" height="160%">
              <feDropShadow dx="0" dy="2" stdDeviation="2.5" floodColor={S.pal.bg} floodOpacity="0.75" />
            </filter>
          </defs>

          {/* Subtle block framing + labeled brackets ("10 triệu") under each full 10x10 block */}
          {Array.from({length: numBlocks}).map((_, bi) => {
            const isFullBlock = (bi + 1) * blockSize <= fullCount;
            const bx = blockX(bi);
            const prog = cl((exactNow - bi * blockSize) / (isFullBlock ? blockSize : Math.max(1, totalDots - bi * blockSize)), 0, 1);
            if (!isFullBlock) return null;
            const bLabIn = cl((exactNow - (bi + 1) * blockSize + 8) / 14, 0, 1);
            const by = blockBottom + 16;
            return (
              <g key={bi}>
                {/* Whisper-light corner ticks around each 10x10 block */}
                <path d={`M${bx - 6},${oy + 6} L${bx - 6},${oy - 6} L${bx + 6},${oy - 6} M${bx + blockW - 6},${oy - 6} L${bx + blockW + 6},${oy - 6} L${bx + blockW + 6},${oy + 6}`}
                  fill="none" stroke={rgba(S.pal.text, 0.26 * (0.3 + 0.7 * prog))} strokeWidth={1.4} />
                {/* Bottom bracket + explicit "10 triệu" label */}
                <g opacity={bLabIn}>
                  <path d={`M${bx},${by - 6} L${bx},${by + 4} L${bx + blockW},${by + 4} L${bx + blockW},${by - 6}`}
                    fill="none" stroke={rgba(S.pal.text, 0.65)} strokeWidth={1.6} />
                  <line x1={bx + blockW / 2} y1={by + 4} x2={bx + blockW / 2} y2={by + 12} stroke={rgba(S.pal.text, 0.65)} strokeWidth={1.6} />
                  <text x={bx + blockW / 2} y={by + 38} textAnchor="middle" fill={S.pal.text} fontFamily={S.font.body} fontWeight={600} fontSize={24}
                    style={{filter: 'url(#isoShadow)'}}>
                    {blockLabel}
                  </text>
                </g>
              </g>
            );
          })}

          {/* All 218 dots */}
          <g filter="url(#isoShadow)">
            {Array.from({length: totalDots}).map((_, i) => {
              const {cx, cy} = dotPos(i);
              const isLast = hasRem && i === totalDots - 1;
              if (isLast) {
                const pLast = cl((exactNow - fullCount) / rem, 0, 1);
                const fracNow = rem * pLast;
                const rBig = dotR + 2.2; // slightly accentuated radius so the 81.8% pie wedge reads unmistakably
                const pulse = u >= 0.99 ? 0.45 + 0.35 * Math.sin((t - endT) * 3.5) : 0;
                return (
                  <g key={i}>
                    {/* Dashed full-circle reference outline showing the missing ~18.2% slice */}
                    <circle cx={cx} cy={cy} r={rBig} fill={rgba(S.pal.bg, 0.55)} stroke={rgba(sec, 0.9)} strokeWidth={1.6} strokeDasharray="3 2.5" />
                    {/* Exact 81.8% pie-sector fill */}
                    {fracNow > 0.01 && <path d={sectorPath(cx, cy, rBig - 0.8, fracNow)} fill={sec} stroke={S.pal.text} strokeWidth={1.1} />}
                    {pulse > 0 && <circle cx={cx} cy={cy} r={rBig + 5.5} fill="none" stroke={sec} strokeWidth={1.6} opacity={pulse} />}
                  </g>
                );
              }
              const f = cl(exactNow - i, 0, 1);
              const sc = 0.42 + 0.58 * f;
              return (
                <g key={i}>
                  <circle cx={cx} cy={cy} r={dotR} fill={rgba(S.pal.text, 0.14)} stroke={rgba(S.pal.text, 0.22)} strokeWidth={1} />
                  {f > 0.01 && <circle cx={cx} cy={cy} r={dotR * sc} fill="url(#isoDotGrad)" opacity={0.25 + 0.75 * f} />}
                </g>
              );
            })}
          </g>

          {/* Crisp callout for the 81.8% fractional pie-sector dot */}
          {hasRem && noteIn > 0.01 && (
            <g opacity={noteIn}>
              <polyline points={`${lastPos.cx + 16},${lastPos.cy} ${lastPos.cx + 46},${lastPos.cy} ${lastPos.cx + 66},${lastPos.cy + 24}`}
                fill="none" stroke={sec} strokeWidth={1.8} />
              <text x={lastPos.cx + 74} y={lastPos.cy + 30} fill={S.pal.text} fontFamily={S.font.editorial} fontStyle="italic" fontSize={24}
                style={{filter: 'url(#isoShadow)'}}>
                chấm lẻ (chưa đủ 100.000)
              </text>
            </g>
          )}
          </g>
        </svg>

        {/* Bare scale note at bottom-left directly over bottom scrim (no box) */}
        <div style={{position: 'absolute', left: 136, top: isotype.noteY ?? 936, display: 'flex', alignItems: 'center', gap: 14, opacity: noteIn}}>
          <svg width={24} height={24} style={{flexShrink: 0}}>
            <circle cx={12} cy={12} r={9.4} fill={S.pal.accent} stroke={accT} strokeWidth={1.4} />
          </svg>
          <div style={{fontFamily: S.font.body, fontWeight: 600, fontSize: 26, color: S.pal.text, textShadow: sh, whiteSpace: 'nowrap'}}>
            {isotype.note || `1 chấm = ${fmt(isotype.per)} ${unit || ''}`.trim()}
          </div>
          {(context || src) && (
            <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 22, color: S.pal.dim, marginLeft: 18, textShadow: sh, whiteSpace: 'nowrap'}}>
              {context || src}
            </div>
          )}
        </div>
      </Env>
    );
  }

  // Legacy data-reveal path (100% preserved for existing rows)
  const u = k(t, a + 0.2, a + 1.5, 0, 1, S.ease.out);
  const lo = from + (Number(value) - from) * u;
  const num = `${prefix}${fmt(lo)}${to != null ? ` – ${fmt(from + (Number(to) - from) * u)}` : ''}`;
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

// S2 v2: The Terrain ITSELF IS the Ruler — mountain peak at exact highest elevation (2.243 m), points ON the slope,
// textured forest band ON the lower slope (Sinharaja 300–1.170 m), thin 500 m reference axis, NO card table
const ElevationRuler = ({S, dur, at, title, scope, unit = 'm', max = 2500, step = 500, items = [], note = 'minh họa, không theo mặt cắt thật', locale = 'vi-VN'}) => {
  const t = useT(), a = at[0] ?? 0;
  const sec = pal2(S), accT = accentTxt(S), land = landCol(S);
  const sh = haloShadow(S);

  // Exact proportional vertical scale: 0 m -> y = 892, 2.500 m -> y = 217 (675 px total = 0.27 px/m = 135 px / 500 m)
  const rx = 214, yTop = 217, yBot = 892, axisH = yBot - yTop;
  const yOf = (v) => yBot - cl(Number(v) / Number(max), 0, 1) * axisH;
  const rulerU = k(t, a + 0.08, a + 1.0, 0, 1, S.ease.inout);
  const reliefU = k(t, a, a + 0.95, 0, 1, S.ease.out);
  const ticks = [];
  for (let v = 0; v <= max; v += step) ticks.push(v);

  // Build exact slope profile whose peak IS the highest elevation (2.243 m) and passes through every point/range ON the slope
  const indexed = items.map((it, i) => {
    const isRange = it.from != null && it.to != null;
    const elev = isRange ? (Number(it.from) + Number(it.to)) / 2 : Number(it.value || 0);
    return {...it, _i: i, _isRange: isRange, _elev: elev};
  });
  const points = indexed.filter((x) => !x._isRange).sort((x, y) => x._elev - y._elev);
  const ranges = indexed.filter((x) => x._isRange);
  const highest = Math.max(...indexed.map((x) => (x._isRange ? Number(x.to) : x._elev)), max * 0.85);

  // Key slope anchor points (x, elevation in meters) — monotonically rising left->peak then descending right
  const xBaseL = 260, xPeak = 1280, xBaseR = 1760;
  // Distribute slope anchors from 0 -> ranges -> intermediate points -> peak
  const anchors = [[xBaseL, 0]];
  const firstRange = ranges[0];
  if (firstRange) {
    anchors.push([365, Number(firstRange.from)]);
    anchors.push([655, Number(firstRange.to)]);
  } else {
    anchors.push([460, highest * 0.25]);
    anchors.push([680, highest * 0.55]);
  }
  // Intermediate points strictly below highest sit on the highland shoulder; highest sits at xPeak
  const subPts = points.filter((p) => p._elev < highest - 1);
  subPts.forEach((p, idx) => {
    const frac = (idx + 1) / (subPts.length + 1);
    const px = Math.round(740 + frac * (xPeak - 740 - 110));
    anchors.push([px, p._elev]);
  });
  anchors.push([xPeak, highest]);
  // Graceful eastern descent
  anchors.push([1420, highest * 0.66]);
  anchors.push([1560, highest * 0.34]);
  anchors.push([xBaseR, 0]);

  // Smooth Catmull-Rom -> cubic Bezier path passing EXACTLY through every anchor point (0 px elevation error!)
  const ptsXY = anchors.map(([x, h]) => [x, yOf(h)]);
  const smoothPath = (pts, closeBottom = false) => {
    let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[Math.max(0, i - 1)];
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const p3 = pts[Math.min(pts.length - 1, i + 2)];
      const tns = 0.22;
      const cp1x = p1[0] + (p2[0] - p0[0]) * tns;
      const cp1y = Math.min(yBot, Math.max(yOf(highest), p1[1] + (p2[1] - p0[1]) * tns));
      const cp2x = p2[0] - (p3[0] - p1[0]) * tns;
      const cp2y = Math.min(yBot, Math.max(yOf(highest), p2[1] - (p3[1] - p1[1]) * tns));
      d += ` C${cp1x.toFixed(1)},${cp1y.toFixed(1)} ${cp2x.toFixed(1)},${cp2y.toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
    }
    if (closeBottom) d += ` L${pts[pts.length - 1][0].toFixed(1)},${yBot} L${pts[0][0].toFixed(1)},${yBot} Z`;
    return d;
  };
  const ridgeLine = smoothPath(ptsXY, false);
  const ridgeFill = smoothPath(ptsXY, true);
  // Subtle secondary background ridge behind the main slope (never taller than highest!)
  const backPts = [[220, yBot], [520, yOf(highest * 0.42)], [880, yOf(highest * 0.72)], [1140, yOf(highest * 0.88)], [1480, yOf(highest * 0.56)], [1790, yBot]];
  const backFill = smoothPath(backPts, true);

  // Lookup X coordinate on the western slope for any elevation h (exact anchor match or linear interpolation)
  const westAnchors = anchors.slice(0, anchors.findIndex(([x]) => x === xPeak) + 1);
  const xOnSlope = (h) => {
    for (let i = 0; i < westAnchors.length; i++) {
      if (Math.abs(westAnchors[i][1] - h) < 0.5) return westAnchors[i][0];
      if (i + 1 < westAnchors.length && h >= westAnchors[i][1] && h <= westAnchors[i + 1][1]) {
        const u = (h - westAnchors[i][1]) / Math.max(1e-6, westAnchors[i + 1][1] - westAnchors[i][1]);
        return westAnchors[i][0] + (westAnchors[i + 1][0] - westAnchors[i][0]) * u;
      }
    }
    return xPeak;
  };

  // Explicit clean label placement around the slope (open sky & right space, zero cards, zero overlaps)
  const labelPlacement = (it) => {
    if (it._isRange) {
      const midH = (Number(it.from) + Number(it.to)) / 2;
      const mx = xOnSlope(midH), my = yOf(midH);
      return {ax: mx - 6, ay: my - 10, lx: 295, ly: my - 122, align: 'left'};
    }
    const px = xOnSlope(it._elev), py = yOf(it._elev);
    if (it._elev >= highest - 1) {
      // Summit peak (Sri Pada 2.243 m): label to upper-right in open sky
      return {ax: px, ay: py, lx: px + 115, ly: py - 24, align: 'left'};
    }
    const subIdx = subPts.findIndex((p) => p._i === it._i);
    if (subIdx === 0) {
      // Lower highland point (Nuwara Eliya town 1.868 m): label to upper-left in open sky
      return {ax: px, ay: py, lx: px - 92, ly: py - 74, align: 'right'};
    }
    // Upper highland point (Nuwara Eliya tea 2.000 m): label cleanly right above-left in open sky
    return {ax: px, ay: py, lx: px - 14, ly: py - 156, align: 'center'};
  };

  return (
    <Env S={S} dur={dur}>
      {/* Light atmospheric top/bottom gradient: leaves bright tea hills & blue sky vivid */}
      <AbsoluteFill style={{opacity: reliefU,
        background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.66)} 0%, ${rgba(S.pal.bg, 0.22)} 24%, ${rgba(S.pal.bg, 0.04)} 48%, ${rgba(S.pal.bg, 0.34)} 100%)`}} />

      {/* Header (top-left, bare editorial typography) */}
      <div style={{position: 'absolute', left: 120, top: 72, width: 920}}>
        {scope && (
          <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
            <KickerRule S={S} />
            <Txt S={S} r="label" at={a} color={accT} maxWidth={880} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
          </div>
        )}
        {title && (
          <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 44, color: S.pal.text, lineHeight: 1.15,
            opacity: k(t, a + 0.1, a + 0.7, 0, 1, S.ease.out), textShadow: sh, whiteSpace: 'nowrap'}}>
            {title}
          </div>
        )}
      </div>

      {/* Main SVG: panoramic mountain relief AS the elevation ruler + textured forest slope zone + thin 500 m axis */}
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        <defs>
          <PaperDefs ink={S.pal.text} />
          <linearGradient id="s2BackGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={land} stopOpacity="0.20" />
            <stop offset="100%" stopColor={land} stopOpacity="0" />
          </linearGradient>
          <linearGradient id="s2MainGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={land} stopOpacity="0.36" />
            <stop offset="55%" stopColor={land} stopOpacity="0.16" />
            <stop offset="100%" stopColor={land} stopOpacity="0" />
          </linearGradient>
          <linearGradient id="s2ForestGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor={sec} stopOpacity="0.68" />
            <stop offset="55%" stopColor={sec} stopOpacity="0.34" />
            <stop offset="100%" stopColor={sec} stopOpacity="0" />
          </linearGradient>
          <linearGradient id="s2ForestFade" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#fff" stopOpacity="1" />
            <stop offset="62%" stopColor="#fff" stopOpacity="0.65" />
            <stop offset="100%" stopColor="#fff" stopOpacity="0" />
          </linearGradient>
          <mask id="s2ForestMask">
            <rect x={240} y={yTop} width={760} height={yBot - yTop} fill="url(#s2ForestFade)" />
          </mask>
          <clipPath id="s2RidgeClip"><path d={ridgeFill} /></clipPath>
          <clipPath id="s2RiseClip">
            <rect x={180} y={yBot - (yBot - yTop + 40) * reliefU} width={1640} height={(yBot - yTop + 40) * reliefU + 20} />
          </clipPath>
          <filter id="s2TextShadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor={S.pal.bg} floodOpacity="0.95" />
          </filter>
        </defs>

        {/* Mountain terrain silhouette rising from 0 m to exact 2.243 m summit */}
        <g clipPath="url(#s2RiseClip)" opacity={reliefU}>
          <path d={backFill} fill="url(#s2BackGrad)" stroke={rgba(S.pal.text, 0.14)} strokeWidth={1.2} />
          <path d={ridgeFill} fill="url(#s2MainGrad)" />
          {/* Delicate internal contour lines & paper grain inside the mountain */}
          {[0.24, 0.48, 0.72].map((f, ci) => (
            <path key={ci} d={ridgeLine} fill="none" stroke={rgba(S.pal.text, 0.13)} strokeWidth={1}
              transform={`translate(0 ${(yBot - yOf(highest)) * f * 0.42})`} clipPath="url(#s2RidgeClip)" />
          ))}
          <g clipPath="url(#s2RidgeClip)" opacity={0.18}><Grain o={0.5} /></g>
          {/* Crisp ridge crest outline (raised one step so slope silhouette reads cleanly over bright green footage) */}
          <path d={ridgeLine} fill="none" stroke={rgba(S.pal.text, 0.90)} strokeWidth={2.8} style={{filter: 'url(#s2TextShadow)'}} />
          {/* Sea-level baseline (0 m) starting cleanly at ruler */}
          <line x1={rx} y1={yBot} x2={1765} y2={yBot} stroke={rgba(S.pal.text, 0.52)} strokeWidth={1.6} />
        </g>

        {/* Textured rainforest band ON THE LOWER SLOPE (Sinharaja 300–1.170 m) */}
        {ranges.map((rg) => {
          const tStart = at[rg._i + 1] ?? (a + 1.1);
          const u = k(t, tStart, tStart + 0.85, 0, 1, S.ease.inout);
          const yLo = yOf(rg.from), yHi = yOf(rg.to);
          const curHi = yLo - (yLo - yHi) * u;
          const xLo = xOnSlope(rg.from), xHi = xOnSlope(rg.to);
          const pl = labelPlacement(rg);
          const leadU = k(t, tStart + 0.5, tStart + 1.0, 0, 1, S.ease.out);
          return (
            <g key={rg._i} opacity={u > 0.01 ? 1 : 0}>
              {/* Clipped to the mountain polygon + exact elevation band [300 m .. 1.170 m], softly faded across the slope */}
              <g clipPath="url(#s2RidgeClip)" mask="url(#s2ForestMask)">
                <rect x={240} y={curHi} width={760} height={Math.max(0, yLo - curHi)} fill="url(#s2ForestGrad)" />
                <rect x={240} y={curHi} width={760} height={Math.max(0, yLo - curHi)} fill="url(#stip)" opacity={0.55} />
                <rect x={240} y={curHi} width={760} height={Math.max(0, yLo - curHi)} fill="url(#hatch)" opacity={0.28} />
                {/* Crisp top & bottom contour lines marking exact 300 m and 1.170 m on the slope */}
                <line x1={240} y1={yLo} x2={980} y2={yLo} stroke={sec} strokeWidth={2.2} strokeDasharray="6 4" />
                <line x1={240} y1={curHi} x2={980} y2={curHi} stroke={sec} strokeWidth={2.2} strokeDasharray="6 4" />
              </g>
              {/* Short bracket along the outer slope edge showing exact 300 m -> 1.170 m span */}
              <line x1={xLo - 10} y1={yLo} x2={xLo + 6} y2={yLo} stroke={sec} strokeWidth={2.4} />
              <line x1={xHi - 10} y1={curHi} x2={xHi + 6} y2={curHi} stroke={sec} strokeWidth={2.4} />
              {/* Short leader up to bare label */}
              <polyline points={`${pl.ax},${pl.ay} ${pl.ax - 30},${pl.ly + 40} ${pl.lx + 6},${pl.ly + 40}`} fill="none"
                stroke={sec} strokeWidth={1.8} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - leadU} />
              <circle cx={pl.ax} cy={pl.ay} r={4.5} fill={sec} stroke={S.pal.bg} strokeWidth={1.5} opacity={leadU} />
            </g>
          );
        })}

        {/* Thin reference axis every 500 m (left side, unobtrusive) */}
        {ticks.map((v, ti) => {
          const y = yOf(v);
          const tu = k(t, a + 0.12 + ti * 0.1, a + 0.45 + ti * 0.1, 0, 1, S.ease.out);
          return (
            <g key={v} opacity={tu}>
              <line x1={rx} y1={y} x2={1560} y2={y} stroke={rgba(S.pal.text, v === 0 ? 0.30 : 0.12)} strokeWidth={1} strokeDasharray={v === 0 ? undefined : '3 9'} />
              <line x1={rx - 10} y1={y} x2={rx} y2={y} stroke={rgba(S.pal.text, 0.65)} strokeWidth={1.6} />
              <text x={rx - 18} y={y + 7} textAnchor="end" fill={rgba(S.pal.text, 0.78)} fontFamily={S.font.data} fontWeight={600} fontSize={22}
                style={{filter: 'url(#s2TextShadow)'}}>
                {`${fmtV(v, locale)} ${unit}`}
              </text>
            </g>
          );
        })}
        <line x1={rx} y1={yBot} x2={rx} y2={yBot - axisH * rulerU} stroke={rgba(S.pal.text, 0.55)} strokeWidth={1.8} />

        {/* Point milestones ON THE MOUNTAIN SLOPE (climb up the slope to exact elevation) */}
        {points.map((pt) => {
          const tStart = at[pt._i + 1] ?? (a + 1.2 + pt._i * 0.7);
          const climbU = k(t, tStart, tStart + 0.7, 0, 1, S.ease.inout);
          const leadU = k(t, tStart + 0.5, tStart + 0.95, 0, 1, S.ease.out);
          const curH = pt._elev * climbU;
          const cx = xOnSlope(curH), cy = yOf(curH);
          const tx = xOnSlope(pt._elev), ty = yOf(pt._elev);
          const isHero = !!pt.accent;
          const col = isHero ? S.pal.accent : accT;
          const pl = labelPlacement(pt);
          const endX = pl.align === 'right' ? pl.lx + 10 : pl.align === 'center' ? pl.lx : pl.lx - 10;
          const endY = pl.align === 'center' ? pl.ly + 66 : pl.ly + 24;
          return (
            <g key={pt._i} opacity={climbU > 0.01 ? 1 : 0}>
              {/* Faint horizontal projection tick to the 500 m reference axis so scale is verifiable */}
              <line x1={rx} y1={ty} x2={tx} y2={ty} stroke={col} strokeWidth={1.2} strokeDasharray="3 5" opacity={0.42 * leadU} />
              {/* Short leader from exact point on mountain slope to bare label */}
              <polyline points={`${tx},${ty} ${endX},${endY}`} fill="none" stroke={col} strokeWidth={isHero ? 2.2 : 1.7}
                pathLength={1} strokeDasharray={1} strokeDashoffset={1 - leadU} />
              {/* Point beacon ON the slope */}
              {isHero && leadU > 0.15 && <circle cx={cx} cy={cy} r={16} fill={rgba(col, 0.24)} stroke={col} strokeWidth={1.6} opacity={leadU} />}
              <circle cx={cx} cy={cy} r={isHero ? 7.5 : 6} fill={col} stroke={S.pal.bg} strokeWidth={2.2} />
            </g>
          );
        })}
      </svg>

      {/* Bare editorial labels directly near each milestone on the slope (NO boxes/cards!) */}
      {indexed.map((it) => {
        const tStart = at[it._i + 1] ?? (a + 1.15 + it._i * 0.68);
        const u = k(t, tStart + 0.55, tStart + 1.0, 0, 1, S.ease.out);
        const pl = labelPlacement(it);
        const isHero = !!it.accent;
        const col = isHero ? S.pal.accent : (it._isRange ? sec : accT);
        const numText = it._isRange
          ? `${fmtV(it.from, locale)}–${fmtV(it.to, locale)} ${unit}`
          : `${it.approx ? '~' : ''}${fmtV(it.value, locale)} ${unit}`;
        const boxW = 390;
        const left = pl.align === 'right' ? pl.lx - boxW : pl.align === 'center' ? pl.lx - boxW / 2 : pl.lx;
        return (
          <div key={it._i} style={{position: 'absolute', left, top: pl.ly, width: boxW, opacity: u,
            transform: `translateY(${(1 - u) * 10}px)`, textAlign: pl.align,
            background: `radial-gradient(ellipse 68% 64% at ${pl.align === 'right' ? '72%' : pl.align === 'center' ? '50%' : '28%'} 50%, ${rgba(S.pal.bg, 0.56)} 0%, transparent 70%)`,
            padding: '10px 14px', boxSizing: 'border-box'}}>
            <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: isHero ? 32 : 27, color: S.pal.text,
              lineHeight: 1.18, textShadow: sh, whiteSpace: 'nowrap'}}>
              {it.label}
            </div>
            <div style={{display: 'inline-flex', alignItems: 'baseline', gap: 8, marginTop: 2,
              justifyContent: pl.align === 'right' ? 'flex-end' : pl.align === 'center' ? 'center' : 'flex-start'}}>
              {it.prefix && (
                <span style={{fontFamily: S.font.body, fontWeight: 400, fontSize: 22, color: S.pal.dim, textShadow: sh, whiteSpace: 'nowrap'}}>
                  {it.prefix.trim()}
                </span>
              )}
              <span style={{fontFamily: S.font.data, fontWeight: 700, fontSize: isHero ? 40 : 32, color: col,
                fontVariantNumeric: 'tabular-nums', textShadow: sh, whiteSpace: 'nowrap'}}>
                {numText}
              </span>
            </div>
          </div>
        );
      })}

      {/* Bare italic disclaimer at bottom-left */}
      {note && (
        <div style={{position: 'absolute', left: 214, top: 936, opacity: k(t, a + 0.8, a + 1.4, 0, 1, S.ease.out),
          fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 22, color: S.pal.dim, textShadow: sh, whiteSpace: 'nowrap'}}>
          {note}
        </div>
      )}
    </Env>
  );
};

// S3 v2: Proportional Area Squares Directly on Forest Footage — edge-pinned bare labels (NO card stack, NO dark box) +
// floating circular optical loupe showing BOTH Galle (~52 ha) AND Horton Plains (3.160 ha) borders + exact 500 m scale bar
const AreaCompare = ({S, dur, at, title, scope, unit = 'ha', items = [], note = 'diện tích ô vuông đúng tỷ lệ', locale = 'vi-VN', track}) => {
  const t = useT(), a = at[0] ?? 0;
  const sec = pal2(S), accT = accentTxt(S), land = landCol(S);
  const sh = haloShadow(S);
  const bgIn = k(t, a, a + 0.55, 0, 1, S.ease.out);
  const [tdx, tdy] = sampleTrackDelta(track, t);

  // Sort largest -> smallest; side proportional to sqrt(value)
  const sorted = [...items].sort((x, y) => Number(y.value) - Number(x.value));
  const maxVal = Math.max(...sorted.map((x) => Number(x.value) || 1), 1);
  const Lmax = 640, ox = 152, oy = 900;
  const squares = sorted.map((it, idx) => {
    const side = Lmax * Math.sqrt(Math.max(0, Number(it.value)) / maxVal);
    return {...it, _idx: idx, side, x: ox, y: oy - side};
  });
  const magItem = squares.find((s) => s.magnify) || squares.find((s) => s.side < 36) || null;
  const parentOfMag = squares.length >= 2 ? squares[squares.length - 2] : squares[0]; // Horton Plains (3.160 ha)
  const mainList = squares.filter((s) => s !== magItem);

  const layerStyle = (idx, isMag) => {
    if (isMag) return {fill: S.pal.accent, stroke: S.pal.text, tag: S.pal.accent};
    if (idx === 0) return {fill: rgba(land, 0.16), stroke: rgba(S.pal.text, 0.85), tag: S.pal.text};
    if (idx === 1) return {fill: rgba(sec, 0.24), stroke: sec, tag: sec};
    return {fill: rgba(S.pal.accent, 0.28), stroke: accT, tag: accT};
  };

  // Magnifying loupe opens LAST — floating circular lens in open right space, NO outer rectangular card!
  // Zoom = 2.05x so BOTH Galle (~40x40 px) AND Horton Plains (~310x310 px with visible top & right edges!) fit inside loupe (r = 196 px)
  const magCue = at[squares.length] ?? (a + 0.3 + squares.length * 0.78);
  const magU = k(t, magCue, magCue + 0.85, 0, 1, S.ease.out);
  const loupeCx = 1236, loupeCy = 556, loupeR = 196;
  const zoom = 2.05;
  // Exact real-world scale bar inside the loupe: 1 ha = 10,000 m² -> Lmax px = sqrt(maxVal * 10000) meters
  const metersPerPxMain = Math.sqrt(maxVal * 10000) / Lmax;
  const metersPerPxLoupe = metersPerPxMain / zoom;
  const scaleBarMeters = 500;
  const scaleBarPx = scaleBarMeters / metersPerPxLoupe;
  // Anchor bottom-left corner of magnified view inside the circular loupe so Horton Plains top & right borders show clearly
  const lx0 = loupeCx - 134, ly0 = loupeCy + 134;
  const magSideZ = magItem ? magItem.side * zoom : 40;
  const parentSideZ = parentOfMag ? parentOfMag.side * zoom : 300;

  return (
    <Env S={S} dur={dur}>
      {/* Very light vignette only — rainforest canopy stays richly visible right through the squares */}
      <AbsoluteFill style={{opacity: bgIn,
        background: `radial-gradient(ellipse 80% 78% at 54% 52%, ${rgba(S.pal.bg, 0.10)} 0%, ${rgba(S.pal.bg, 0.46)} 100%)`}} />
      {/* Soft localized gradient behind top-left title only */}
      <AbsoluteFill style={{opacity: bgIn,
        background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.70)} 0%, transparent 26%)`}} />

      {/* Header */}
      <div style={{position: 'absolute', left: 152, top: 72, width: 1400}}>
        {scope && (
          <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
            <KickerRule S={S} />
            <Txt S={S} r="label" at={a} color={accT} maxWidth={1360} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
          </div>
        )}
        {title && (
          <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 44, color: S.pal.text, lineHeight: 1.15,
            opacity: k(t, a + 0.1, a + 0.7, 0, 1, S.ease.out), textShadow: sh, whiteSpace: 'nowrap'}}>
            {title}
          </div>
        )}
      </div>

      {/* Main SVG: transparent nested squares on footage + floating circular loupe with Galle + Horton Plains edges + 500 m bar */}
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        <g transform={`translate(${tdx.toFixed(2)} ${tdy.toFixed(2)})`}>
        <defs>
          <PaperDefs ink={S.pal.text} />
          <clipPath id="s3V2OuterClip"><rect x={ox} y={oy - Lmax} width={Lmax} height={Lmax} /></clipPath>
          <clipPath id="s3V2LoupeClip"><circle cx={loupeCx} cy={loupeCy} r={loupeR - 4} /></clipPath>
          <radialGradient id="s3V2LoupeBg" cx="35%" cy="30%" r="75%">
            <stop offset="0%" stopColor={S.pal.bg} stopOpacity="0.80" />
            <stop offset="100%" stopColor={S.pal.bg} stopOpacity="0.94" />
          </radialGradient>
          <filter id="s3Drop" x="-25%" y="-25%" width="150%" height="150%">
            <feDropShadow dx="0" dy="6" stdDeviation="12" floodColor="#000" floodOpacity="0.58" />
          </filter>
        </defs>

        {/* Nested proportional squares drawn directly on the rainforest footage */}
        {squares.map((sq, idx) => {
          const isMag = sq === magItem;
          const cue = at[idx] ?? (a + 0.25 + idx * 0.78);
          const u = k(t, cue, cue + 0.75, 0, 1, S.ease.inout);
          const st = layerStyle(idx, isMag);
          const curS = sq.side * u;
          const curY = oy - curS;
          return (
            <g key={idx} opacity={u > 0.01 ? 1 : 0}>
              <rect x={ox} y={curY} width={curS} height={curS} fill={st.fill} stroke={st.stroke} strokeWidth={isMag ? 2.2 : 2.6} />
              {idx === 0 && (
                <g clipPath="url(#s3V2OuterClip)" opacity={0.09 * u}>
                  <rect x={ox} y={oy - Lmax} width={Lmax} height={Lmax} fill="url(#hatch)" />
                </g>
              )}
              {/* Drafting corner tick on top-right of each non-magnified square */}
              {!isMag && u > 0.85 && <circle cx={ox + sq.side} cy={oy - sq.side} r={4.5} fill={st.stroke} />}
            </g>
          );
        })}

        {/* Short edge ticks connecting Sinharaja & Horton Plains labels directly to their square edges */}
        {mainList.map((sq, mi) => {
          if (mi === 0) return null; // outer square label sits directly on its top edge
          const cue = at[sq._idx] ?? (a + 0.25 + sq._idx * 0.78);
          const lu = k(t, cue + 0.45, cue + 0.9, 0, 1, S.ease.out);
          const st = layerStyle(sq._idx, false);
          const sx = ox + sq.side, sy = oy - sq.side;
          const tx = sx + 26;
          return (
            <line key={mi} x1={sx} y1={sy} x2={sx + (tx - sx) * lu} y2={sy} stroke={st.stroke} strokeWidth={2} />
          );
        })}

        {/* Floating circular optical loupe (NO rectangular card!) + tangential projection rays from tiny Galle square */}
        {magItem && magU > 0.01 && (
          <g opacity={magU}>
            {/* Reticle around tiny ~20x20 px Galle square */}
            <rect x={ox - 5} y={oy - magItem.side - 5} width={magItem.side + 10} height={magItem.side + 10}
              fill="none" stroke={accT} strokeWidth={1.8} strokeDasharray="4 3" />
            {/* Two tangential rays connecting tiny corner square to circular loupe */}
            <line x1={ox + magItem.side + 5} y1={oy - magItem.side - 5} x2={loupeCx - loupeR * 0.72} y2={loupeCy - loupeR * 0.70}
              stroke={accT} strokeWidth={1.6} strokeDasharray="6 5" opacity={0.85} />
            <line x1={ox + magItem.side + 5} y1={oy + 5} x2={loupeCx - loupeR * 0.35} y2={loupeCy + loupeR * 0.93}
              stroke={accT} strokeWidth={1.6} strokeDasharray="6 5" opacity={0.85} />

            {/* Circular optical lens */}
            <g filter="url(#s3Drop)" transform={`translate(${loupeCx} ${loupeCy}) scale(${0.78 + 0.22 * magU}) translate(${-loupeCx} ${-loupeCy})`}>
              <circle cx={loupeCx} cy={loupeCy} r={loupeR} fill="url(#s3V2LoupeBg)" />
              <g clipPath="url(#s3V2LoupeClip)">
                {/* Magnified Sinharaja backdrop subtly visible beyond Horton Plains */}
                <rect x={lx0} y={ly0 - 540} width={540} height={540} fill={rgba(sec, 0.14)} />
                {/* Magnified Horton Plains square (3.160 ha) — BOTH top & right edges clearly visible inside loupe! */}
                <rect x={lx0} y={ly0 - parentSideZ} width={parentSideZ} height={parentSideZ}
                  fill={rgba(S.pal.accent, 0.22)} stroke={accT} strokeWidth={2.4} />
                <text x={lx0 + 18} y={ly0 - parentSideZ + 32} textAnchor="start" fill={accT}
                  fontFamily={S.font.body} fontWeight={600} fontSize={20} opacity={0.95}>
                  {parentOfMag.label}
                </text>
                {/* Magnified Galle Fort square (~52 ha) anchored at the exact same bottom-left corner */}
                <rect x={lx0} y={ly0 - magSideZ} width={magSideZ} height={magSideZ}
                  fill={S.pal.accent} stroke={S.pal.text} strokeWidth={2.2} />
                <rect x={lx0} y={ly0 - magSideZ} width={magSideZ} height={magSideZ} fill="url(#hatch)" opacity={0.22} />
                {/* Exact 500 m cartographic scale bar inside loupe right beside Galle square */}
                <g transform={`translate(${lx0 + magSideZ + 28} ${ly0 - 20})`}>
                  <line x1={0} y1={0} x2={scaleBarPx} y2={0} stroke={S.pal.text} strokeWidth={2.4} />
                  <line x1={0} y1={-6} x2={0} y2={6} stroke={S.pal.text} strokeWidth={2} />
                  <line x1={scaleBarPx} y1={-6} x2={scaleBarPx} y2={6} stroke={S.pal.text} strokeWidth={2} />
                  <text x={scaleBarPx / 2} y={-11} textAnchor="middle" fill={S.pal.text} fontFamily={S.font.data} fontWeight={600} fontSize={20}>
                    500 m
                  </text>
                </g>
              </g>
              {/* Glass rim + subtle specular highlight */}
              <circle cx={loupeCx} cy={loupeCy} r={loupeR} fill="none" stroke={accT} strokeWidth={3.2} />
              <circle cx={loupeCx} cy={loupeCy} r={loupeR - 6} fill="none" stroke={rgba(S.pal.text, 0.24)} strokeWidth={1} />
              <path d={`M${loupeCx - 110},${loupeCy - 128} A${loupeR - 18},${loupeR - 18} 0 0 1 ${loupeCx + 76},${loupeCy - 148}`}
                fill="none" stroke={rgba(S.pal.text, 0.34)} strokeWidth={2.5} strokeLinecap="round" />
            </g>
          </g>
        )}
        </g>
      </svg>

      {/* Edge-pinned bare labels directly on each square's edge (NO card stack!) */}
      <div style={{position: 'absolute', inset: 0, transform: `translate(${tdx.toFixed(2)}px, ${tdy.toFixed(2)}px)`}}>
      {mainList.map((sq, mi) => {
        const cue = at[sq._idx] ?? (a + 0.25 + sq._idx * 0.78);
        const cu = k(t, cue + 0.45, cue + 0.95, 0, 1, S.ease.out);
        const st = layerStyle(sq._idx, false);
        const valStr = `${sq.approx ? '~' : ''}${fmtV(sq.value, locale)} ${unit}`;
        if (mi === 0) {
          // Outer square (56.844 ha): pinned cleanly right along its TOP edge with breathing room for both AD-A & AD-B
          return (
            <div key={mi} style={{position: 'absolute', left: ox, top: oy - Lmax - 48, width: Lmax, opacity: cu,
              display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: 16,
              background: `linear-gradient(90deg, ${rgba(S.pal.bg, 0.64)} 0%, ${rgba(S.pal.bg, 0.56)} 85%, transparent 100%)`,
              padding: '4px 10px', borderRadius: 4, boxSizing: 'border-box'}}>
              <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 23, color: S.pal.text, textShadow: sh, whiteSpace: 'nowrap'}}>
                {sq.label}
              </div>
              <div style={{fontFamily: S.font.data, fontWeight: 700, fontSize: 28, color: st.tag, fontVariantNumeric: 'tabular-nums', textShadow: sh, whiteSpace: 'nowrap'}}>
                {valStr}
              </div>
            </div>
          );
        }
        // Inner squares (Sinharaja 8.864 ha, Horton Plains 3.160 ha): bare label pinned right off top-right edge!
        const sx = ox + sq.side + 34;
        const sy = oy - sq.side - 26;
        return (
          <div key={mi} style={{position: 'absolute', left: sx, top: sy, opacity: cu, transform: `translateX(${(1 - cu) * 12}px)`,
            padding: '4px 12px',
            background: `radial-gradient(ellipse 95% 90% at 35% 50%, ${rgba(S.pal.bg, 0.68)} 0%, transparent 78%)`}}>
            <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 26, color: S.pal.text, textShadow: sh, lineHeight: 1.15, whiteSpace: 'nowrap'}}>
              {sq.label}
            </div>
            <div style={{fontFamily: S.font.data, fontWeight: 700, fontSize: 32, color: st.tag, fontVariantNumeric: 'tabular-nums', textShadow: sh, lineHeight: 1.1, marginTop: 2, whiteSpace: 'nowrap'}}>
              {valStr}
            </div>
          </div>
        );
      })}

      {/* Bare magnifying inset label right beside the circular loupe (no card box) */}
      {magItem && (
        <div style={{position: 'absolute', left: loupeCx + loupeR + 30, top: loupeCy - 98, width: 340, opacity: magU,
          transform: `translateX(${(1 - magU) * 14}px)`,
          padding: '10px 14px',
          background: `radial-gradient(ellipse 95% 90% at 30% 50%, ${rgba(S.pal.bg, 0.72)} 0%, transparent 78%)`}}>
          <Txt S={S} r="label" at={magCue + 0.15} color={accT} maxWidth={320} maxLines={1} style={{fontSize: 22, textShadow: sh}}>KÍNH PHÓNG</Txt>
          <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 31, color: S.pal.text, marginTop: 8, lineHeight: 1.18, textShadow: sh}}>
            {magItem.label}
          </div>
          <div style={{fontFamily: S.font.data, fontWeight: 700, fontSize: 48, color: S.pal.accent, fontVariantNumeric: 'tabular-nums',
            marginTop: 6, lineHeight: 1, textShadow: sh, whiteSpace: 'nowrap'}}>
            {`${magItem.approx ? '~' : ''}${fmtV(magItem.value, locale)} ${unit}`}
          </div>
          <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 22, color: S.pal.dim, marginTop: 10, lineHeight: 1.3, textShadow: sh}}>
            {magItem.sub || 'gần như khuất ở góc dưới trái'}
          </div>
        </div>
      )}

      {/* Bare italic footer note */}
      </div>
      {note && (
        <div style={{position: 'absolute', left: ox, top: 936, opacity: k(t, a + 0.8, a + 1.4, 0, 1, S.ease.out),
          fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 22, color: S.pal.dim, textShadow: sh, whiteSpace: 'nowrap'}}>
          {note}
        </div>
      )}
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

// C3: Environmental Measurement & Spatial Annotation directly on moving real footage.
// Supports height ruler anchored to tracked rock base/top AND/OR OpenCV affine-tracked summit polygon +
// same-plane perspective-matched comparison footprints (e.g. FIFA football pitches 105x68 m = 0.714 ha).
const EnvMeasure = ({S, dur, at, scope, title, splitAt, height, area, locale = 'vi-VN'}) => {
  const t = useT(), a = at[0] ?? 0;
  const sec = pal2(S), accT = accentTxt(S);
  const sh = haloShadow(S);
  const hasH = !!height, hasA = !!area;
  const sp = (hasH && hasA) ? (splitAt ?? dur * 0.5) : (hasH ? dur + 1 : -1);
  const hVis = hasH ? (hasA ? (t < sp ? 1 - k(t, sp - 0.18, sp, 0, 1) : 0) : 1) : 0;
  const aVis = hasA ? (hasH ? (t >= sp ? k(t, sp, sp + 0.22, 0, 1) : 0) : 1) : 0;

  // Sample tracked point [x, y] at local phase time
  const samplePt = (pts, fallback, lt, fps = 30) => {
    if (!Array.isArray(pts) || !pts.length) return fallback;
    const f = cl(lt * fps, 0, pts.length - 1);
    const i0 = Math.floor(f), i1 = Math.min(pts.length - 1, i0 + 1), fr = f - i0;
    return [pts[i0][0] + (pts[i1][0] - pts[i0][0]) * fr, pts[i0][1] + (pts[i1][1] - pts[i0][1]) * fr];
  };

  // Sample 2x3 affine matrix [a, b, tx, c, d, ty] at local phase time
  const sampleAffine = (mats, lt, fps = 30) => {
    if (!Array.isArray(mats) || !mats.length) return [1, 0, 0, 0, 1, 0];
    const f = cl(lt * fps, 0, mats.length - 1);
    const i0 = Math.floor(f), i1 = Math.min(mats.length - 1, i0 + 1), fr = f - i0;
    return mats[i0].map((v, j) => v + (mats[i1][j] - v) * fr);
  };
  const xform = ([x, y], m) => [m[0] * x + m[1] * y + m[2], m[3] * x + m[4] * y + m[5]];

  // Render crisp architectural football pitch markings inside [x, y, w, h] on the tracked summit plane (ns or ew orientation)
  const FootballPitch = ({x, y, w, h, frac = 1, col, idx, op = 1, orient = 'ns'}) => {
    const drawH = h * frac;
    const midX = x + w / 2, midY = y + h / 2;
    const isEW = orient === 'ew';
    const cr = isEW ? h * 0.16 : w * 0.15;
    const clipId = `pitchClip_${idx}`;
    return (
      <g opacity={op}>
        <defs><clipPath id={clipId}><rect x={x - 2} y={y - 2} width={w + 4} height={drawH + 4} /></clipPath></defs>
        {frac < 0.99 && (
          <rect x={x} y={y} width={w} height={h} fill="none" stroke={rgba(col, 0.36)} strokeWidth={1.2} strokeDasharray="5 5" />
        )}
        <g clipPath={`url(#${clipId})`}>
          <rect x={x} y={y} width={w} height={h} fill={rgba(col, 0.24)} stroke={col} strokeWidth={2.2} />
          {isEW ? (
            <>
              <line x1={midX} y1={y} x2={midX} y2={y + h} stroke={rgba(S.pal.text, 0.78)} strokeWidth={1.4} />
              <circle cx={midX} cy={midY} r={cr} fill="none" stroke={rgba(S.pal.text, 0.78)} strokeWidth={1.4} />
              <rect x={x} y={midY - h * 0.29} width={w * 0.16} height={h * 0.58} fill="none" stroke={rgba(S.pal.text, 0.68)} strokeWidth={1.3} />
              <rect x={x + w * 0.84} y={midY - h * 0.29} width={w * 0.16} height={h * 0.58} fill="none" stroke={rgba(S.pal.text, 0.68)} strokeWidth={1.3} />
            </>
          ) : (
            <>
              <line x1={x} y1={midY} x2={x + w} y2={midY} stroke={rgba(S.pal.text, 0.78)} strokeWidth={1.4} />
              <circle cx={midX} cy={midY} r={cr} fill="none" stroke={rgba(S.pal.text, 0.78)} strokeWidth={1.4} />
              <rect x={midX - w * 0.29} y={y} width={w * 0.58} height={h * 0.16} fill="none" stroke={rgba(S.pal.text, 0.68)} strokeWidth={1.3} />
              <rect x={midX - w * 0.29} y={y + h * 0.84} width={w * 0.58} height={h * 0.16} fill="none" stroke={rgba(S.pal.text, 0.68)} strokeWidth={1.3} />
            </>
          )}
        </g>
        {frac < 0.99 && (
          <line x1={x} y1={y + drawH} x2={x + w} y2={y + drawH} stroke={col} strokeWidth={2.2} strokeDasharray="5 3" />
        )}
      </g>
    );
  };

  // Phase 1: Height ruler on real side-profile footage
  let heightEl = null;
  if (hasH && hVis > 0.01) {
    const Hcfg = height;
    const [bx, by] = samplePt(Hcfg.baseTrack, Hcfg.basePt || [975, 585], t, Hcfg.fps || 30);
    const [tx, ty] = samplePt(Hcfg.topTrack, Hcfg.topPt || [975, 250], t, Hcfg.fps || 30);
    const rx = Hcfg.rulerX ?? (Math.max(bx, tx) + 255);
    const sweep = k(t, a + 0.15, a + 1.45, 0, 1, S.ease.inout);
    const curTopY = by - (by - ty) * sweep;
    const val = Number(Hcfg.value || 180);
    const curVal = Math.round(val * sweep);
    const ticks = Hcfg.ticks || [0, 60, 120, val];
    const readIn = k(t, a + 1.0, a + 1.6, 0, 1, S.ease.out);

    heightEl = (
      <AbsoluteFill style={{opacity: hVis}}>
        {/* Light top-only atmospheric gradient so rock & jungle plain stay vivid */}
        <AbsoluteFill style={{background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.56)} 0%, transparent 26%, transparent 82%, ${rgba(S.pal.bg, 0.48)} 100%)`}} />
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
          <defs>
            <filter id="c3Sh" x="-25%" y="-25%" width="150%" height="150%">
              <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor={S.pal.bg} floodOpacity="0.95" />
            </filter>
          </defs>
          {/* Base plain horizontal datum line extending gently across plain level */}
          <line x1={bx - 280} y1={by} x2={rx + 36} y2={by} stroke={rgba(S.pal.text, 0.65)} strokeWidth={1.6} strokeDasharray="6 6" opacity={k(t, a, a + 0.5)} />
          {/* Summit horizontal witness line projecting straight from rock top rim to ruler */}
          <line x1={tx + 65} y1={ty} x2={rx + 28} y2={ty} stroke={S.pal.accent} strokeWidth={2.0} strokeDasharray="6 5"
            opacity={k(t, a + 1.15, a + 1.55)} />
          <circle cx={tx + 65} cy={ty} r={5.5} fill={S.pal.accent} stroke={S.pal.bg} strokeWidth={2} opacity={k(t, a + 1.2, a + 1.55)} />

          {/* Vertical elevation ruler shaft sweeping up from plain base to exact summit (rect avoids Chromium 0-bbox SVG line filter clip!) */}
          <rect x={rx - 3.5} y={curTopY - 2} width={7} height={Math.max(2, by - curTopY + 4)} rx={2} fill={rgba(S.pal.bg, 0.52)} />
          <rect x={rx - 1.5} y={curTopY} width={3} height={Math.max(2, by - curTopY)} fill={S.pal.text} />
          {/* Architectural end caps */}
          <rect x={rx - 15} y={by - 1.5} width={30} height={3} fill={S.pal.text} />
          <rect x={rx - 15} y={curTopY - 1.5} width={30} height={3} fill={S.pal.accent} />

          {/* Intermediate height ticks (0, 60, 120, ~180 m) */}
          {ticks.map((mv, ti) => {
            const frac = cl(mv / val, 0, 1);
            const yk = by - (by - ty) * frac;
            const on = sweep >= frac - 0.02;
            const isTop = mv === val;
            return on ? (
              <g key={ti}>
                <line x1={rx - 10} y1={yk} x2={rx + 10} y2={yk} stroke={isTop ? S.pal.accent : S.pal.text} strokeWidth={isTop ? 2.6 : 1.6} />
                {!isTop && (
                  <text x={rx + 20} y={yk + 7} fill={rgba(S.pal.text, 0.88)} fontFamily={S.font.data} fontWeight={600} fontSize={23} style={{filter: 'url(#c3Sh)'}}>
                    {`${fmtV(mv, locale)} ${Hcfg.unit || 'm'}`}
                  </text>
                )}
              </g>
            ) : null;
          })}
          {/* Base datum caption */}
          <text x={rx + 20} y={by + 34} fill={S.pal.dim} fontFamily={S.font.editorial} fontStyle="italic" fontSize={22} style={{filter: 'url(#c3Sh)'}}
            opacity={k(t, a + 0.3, a + 0.8)}>
            {Hcfg.baseLabel || 'mặt đồng bằng xung quanh'}
          </text>
        </svg>

        {/* Hero metric readout pinned cleanly beside summit top tick (unclipped halo via textShadow, zero box edges) */}
        <div style={{position: 'absolute', left: rx + 26, top: ty - 74, opacity: readIn, transform: `translateX(${(1 - readIn) * 14}px)`}}>
          <div style={{fontFamily: S.font.data, fontWeight: 700, fontSize: 64, color: S.pal.accent, fontVariantNumeric: 'tabular-nums',
            lineHeight: 1, textShadow: sh, whiteSpace: 'nowrap'}}>
            {`${Hcfg.approx ? '~' : ''}${fmtV(sweep >= 0.99 ? val : curVal, locale)} ${Hcfg.unit || 'm'}`}
          </div>
          {Hcfg.label && (
            <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 28, color: S.pal.text, marginTop: 6, textShadow: sh, whiteSpace: 'nowrap'}}>
              {Hcfg.label}
            </div>
          )}
          {Hcfg.sub && (
            <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 22, color: S.pal.dim, marginTop: 4, textShadow: sh, whiteSpace: 'nowrap'}}>
              {Hcfg.sub}
            </div>
          )}
        </div>
      </AbsoluteFill>
    );
  }

  // Phase 2: OpenCV affine-tracked summit plateau outline + same-plane football pitch comparison
  let areaEl = null;
  if (hasA && aVis > 0.01) {
    const Acfg = area;
    const lt = Math.max(0, t - (hasH ? sp : 0));
    const M = sampleAffine(Acfg.affine, lt, Acfg.fps || 30);
    const polyRef = Acfg.summitPoly || [];
    const polyD = polyRef.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ') + ' Z';
    const traceU = k(lt, 0.15, 1.35, 0, 1, S.ease.inout);
    const pitchU = k(lt, 1.15, 2.2, 0, 1, S.ease.out);
    const orient = Acfg.pitchOrientation || 'ew';
    const isOnSummit = orient === 'ew';
    const pitchW = Acfg.pitchW || (isOnSummit ? 275.4 : 178.4);
    const pitchH = Acfg.pitchH || (isOnSummit ? 142.7 : 220.3);
    // Place 2 full pitches + 0.24 dashed partial pitch DIRECTLY ON THE SUMMIT PLATEAU (never over the lower jungle!)
    const px0 = Acfg.pitchOrigin?.[0] ?? (isOnSummit ? 792 : 1148);
    const py0 = Acfg.pitchOrigin?.[1] ?? (isOnSummit ? 110 : 118);
    const pGap = isOnSummit ? 6 : 18;
    const matCss = `matrix(${M[0]}, ${M[3]}, ${M[1]}, ${M[4]}, ${M[2]}, ${M[5]})`;

    // Track label anchor points safely in screen coordinates (clamped inside 5% safe zone!)
    const [sumLx, sumLy] = xform([765, 240], M);
    const [pitAnchorX, pitAnchorY] = xform(isOnSummit ? [px0 + pitchW, py0 + pitchH * 1.1] : [px0 + pitchW * 2 + pGap, py0 + 36], M);

    areaEl = (
      <AbsoluteFill style={{opacity: aVis}}>
        <AbsoluteFill style={{background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.54)} 0%, transparent 22%, transparent 80%, ${rgba(S.pal.bg, 0.68)} 100%)`}} />
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
          <defs>
            <filter id="c3Glow" x="-25%" y="-25%" width="150%" height="150%">
              <feDropShadow dx="0" dy="2" stdDeviation="4" floodColor={S.pal.bg} floodOpacity="0.92" />
            </filter>
          </defs>
          {/* Entire spatial layer locked via exact per-frame OpenCV affine matrix M(t) to Sigiriya summit! */}
          <g transform={matCss}>
            {/* Semi-transparent FIFA football pitches (105x68 m = 0,714 ha) placed DIRECTLY ON THE SUMMIT PLATEAU */}
            {pitchU > 0.01 && isOnSummit && (
              <g style={{filter: 'url(#c3Glow)'}}>
                <FootballPitch x={px0} y={py0} w={pitchW} h={pitchH} frac={1} col={sec} idx={1} op={cl(pitchU * 1.5, 0, 0.88)} orient="ew" />
                <FootballPitch x={px0} y={py0 + pitchH + pGap} w={pitchW} h={pitchH} frac={1} col={sec} idx={2} op={cl((pitchU - 0.25) * 1.5, 0, 0.88)} orient="ew" />
                <FootballPitch x={px0} y={py0 + (pitchH + pGap) * 2} w={pitchW} h={pitchH} frac={0.241} col={S.pal.accent} idx={3} op={cl((pitchU - 0.5) * 1.8, 0, 0.92)} orient="ew" />
                <text x={px0 + pitchW / 2} y={py0 + pitchH - 12} textAnchor="middle" fill={S.pal.text} fontFamily={S.font.data} fontWeight={700} fontSize={19} opacity={cl((pitchU - 0.3) * 2, 0, 0.95)}>
                  105×68 m
                </text>
                <text x={px0 + pitchW / 2} y={py0 + (pitchH + pGap) * 2 + 25} textAnchor="middle" fill={S.pal.text} fontFamily={S.font.data} fontWeight={700} fontSize={19} opacity={cl((pitchU - 0.55) * 2.2, 0, 1)}>
                  +0,24 sân
                </text>
              </g>
            )}

            {/* Glowing perimeter outline around exact ~1,6 ha Sigiriya summit plateau (drawn cleanly on top!) */}
            <path d={polyD} fill={rgba(S.pal.accent, 0.10 * traceU)} stroke={S.pal.accent} strokeWidth={3.6}
              pathLength={1} strokeDasharray={1} strokeDashoffset={1 - traceU} style={{filter: 'url(#c3Glow)'}} />
          </g>

          {/* Clean leader line from on-summit pitches to right-side explanation readout */}
          {isOnSummit && pitchU > 0.25 && (
            <polyline points={`${pitAnchorX + 6},${pitAnchorY} ${cl(pitAnchorX + 78, 1140, 1210)},${pitAnchorY}`}
              fill="none" stroke={sec} strokeWidth={2} strokeDasharray="5 4" opacity={k(lt, 1.4, 2.0, 0, 0.9)} />
          )}
        </svg>

        {/* Left summit readout (clamped safely inside margin, bare typography) */}
        <div style={{position: 'absolute', left: cl(sumLx - 380, 120, 420), top: cl(sumLy, 220, 360), width: 350, textAlign: 'right',
          opacity: k(lt, 0.5, 1.1, 0, 1, S.ease.out)}}>
          <div style={{fontFamily: S.font.data, fontWeight: 700, fontSize: 56, color: S.pal.accent, lineHeight: 1, textShadow: sh, whiteSpace: 'nowrap'}}>
            {Acfg.valueLabel || '~1,6 ha'}
          </div>
          <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 28, color: S.pal.text, marginTop: 6, textShadow: sh, whiteSpace: 'nowrap'}}>
            {Acfg.label || 'Mặt bằng đỉnh Sigiriya'}
          </div>
          {Acfg.sub && (
            <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 21, color: S.pal.dim, marginTop: 4, textShadow: sh}}>
              {Acfg.sub}
            </div>
          )}
        </div>

        {/* Right football-pitch area-comparison readout (sits cleanly beside the summit, never claims pitches are on jungle!) */}
        <div style={{position: 'absolute', left: cl(pitAnchorX + 92, 1150, 1245), top: cl(pitAnchorY - 46, 190, 460), width: 470, textAlign: 'left',
          opacity: k(lt, 1.5, 2.1, 0, 1, S.ease.out), padding: '10px 14px',
          background: `radial-gradient(ellipse 92% 88% at 32% 50%, ${rgba(S.pal.bg, 0.62)} 0%, transparent 78%)`}}>
          <div style={{fontFamily: S.font.data, fontWeight: 700, fontSize: 44, color: sec, lineHeight: 1.05, textShadow: sh, whiteSpace: 'nowrap'}}>
            {Acfg.compareValue || '≈ 2,2 sân bóng'}
          </div>
          <div style={{fontFamily: S.font.body, fontWeight: 600, fontSize: 23, color: S.pal.text, marginTop: 6, textShadow: sh}}>
            {Acfg.compareLabel || 'sân bóng 105×68 m (0,714 ha/sân)'}
          </div>
          <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 20, color: S.pal.dim, marginTop: 4, textShadow: sh}}>
            {Acfg.planeNote || 'phép so diện tích đặt trực tiếp trên mặt đỉnh'}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  return (
    <Env S={S} dur={dur}>
      {heightEl}
      {areaEl}
      {/* Persistent minimal header (top-left) */}
      <div style={{position: 'absolute', left: 120, top: 64, width: 1020}}>
        {scope && (
          <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
            <KickerRule S={S} />
            <Txt S={S} r="label" at={a} color={accT} maxWidth={960} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
          </div>
        )}
        {title && (
          <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 40, color: S.pal.text, lineHeight: 1.15,
            opacity: k(t, a + 0.1, a + 0.6, 0, 1, S.ease.out), textShadow: sh, whiteSpace: 'nowrap'}}>
            {title}
          </div>
        )}
      </div>
    </Env>
  );
};

// P2 Cinematic Cutaway: real rainforest canopy stays LIVE above the cut seam while multi-layered natural botanical
// cross-section (built from real Sri Lanka foliage/bark/fern textures) opens vertically downward with 2.5D parallax,
// animated volumetric dappled sunbeams attenuating with depth, and progressive layer illumination.
const ForestCutaway = ({
  S, dur, at, scope, title, cutY = 278, openAt = 1.4,
  bgImage, midImage, fgImage, layers = [], note, lightLabel = 'Ánh sáng', track,
}) => {
  const t = useT(), a = at[0] ?? 0;
  const sec = pal2(S), accT = accentTxt(S);
  const sh = haloShadow(S);

  if (!bgImage || !midImage) return <Env S={S} dur={dur}><Missing S={S} what="forest-cutaway natural texture plates (assets/t010)" /></Env>;

  // Cutaway opens progressively downward from the tracked canopy line via ScanFront
  const seamIn = k(t, a + 0.35, openAt, 0, 1, S.ease.out);
  const openU = k(t, openAt, openAt + 1.45, 0, 1, S.ease.inout);
  const scanY = cutY + (H - cutY) * openU;

  // Subtle organic parallax synced gently to footage motion + slow 2.5D depth drift
  const [tdx, tdy] = sampleTrackDelta(track, t);
  const driftX = (t / Math.max(dur, 1)) * 28;
  const pxBg = -driftX * 0.35 + tdx * 0.12;
  const pxMid = -driftX * 0.85 + tdx * 0.25;
  const pxFg = -driftX * 1.45 + tdx * 0.38;

  // Determine which rainforest stratum is currently highlighted (0..3) for gentle light-led focus-context
  const layerCues = layers.map((l, i) => at[i + 1] ?? (openAt + 1.4 + i * 1.35));
  let actLayer = -1;
  for (let i = 0; i < layers.length; i++) if (t >= layerCues[i]) actLayer = i;

  // Slanted volumetric golden sunbeam shafts piercing directly through the canopy skylight gaps & visibly dying out with depth!
  const sunShafts = [
    {xTop: 430, wTop: 84, xBot: 635, wBot: 175, op: 0.56, reach: 0.84},
    {xTop: 685, wTop: 64, xBot: 865, wBot: 138, op: 0.46, reach: 0.72},
    {xTop: 775, wTop: 94, xBot: 1015, wBot: 205, op: 0.62, reach: 0.90},
    {xTop: 1085, wTop: 74, xBot: 1285, wBot: 162, op: 0.50, reach: 0.78},
  ];

  return (
    <Env S={S} dur={dur}>
      {/* Live rainforest footage (aut_001) stays 100% VISIBLE above cutY! Soft dark gradient at very top for header legibility */}
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.74)} 0%, ${rgba(S.pal.bg, 0.18)} 20%, transparent 34%)`}} />

      {/* Multi-layered 2.5D natural botanical cutaway revealed progressively below scan front */}
      {openU > 0.005 && (
        <AbsoluteFill style={{
          clipPath: `inset(0 0 ${(1 - openU) * ((H - cutY) / H) * 100}% 0)`,
          opacity: cl(openU / 0.35, 0, 1),
        }}>
          {/* Depth Layer 1: Distant misty rainforest hinterland (0.35x parallax) */}
          <div style={{position: 'absolute', inset: 0, transform: `translate3d(${pxBg.toFixed(1)}px, 0, 0) scale(1.04)`}}>
            <Img src={assetUrl(bgImage)} style={{width: '100%', height: '100%'}} />
          </div>

          {/* Pass 1 (Behind hero canopy): Broad misty volumetric god-rays scattering down through canopy skylight gaps */}
          <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
            <defs>
              <linearGradient id="p2SunRay" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={S.pal.text} stopOpacity="0.96" />
                <stop offset="28%" stopColor={accT} stopOpacity="0.62" />
                <stop offset="68%" stopColor={sec} stopOpacity="0.18" />
                <stop offset="100%" stopColor={S.pal.bg} stopOpacity="0" />
              </linearGradient>
              <filter id="p2RayBlur" x="-25%" y="-25%" width="150%" height="150%">
                <feGaussianBlur stdDeviation="16" />
              </filter>
            </defs>
            <g opacity={openU} filter="url(#p2RayBlur)">
              {sunShafts.map((shf, si) => {
                const sway = Math.sin(t * 0.72 + si * 1.4) * 12;
                const y0 = 150, y1 = 150 + (900 - 150) * shf.reach;
                const d = `M${shf.xTop + sway},${y0} L${shf.xTop + shf.wTop + sway},${y0} L${shf.xBot + shf.wBot + sway * 1.3},${y1} L${shf.xBot + sway * 1.3},${y1} Z`;
                return <path key={si} d={d} fill="url(#p2SunRay)" opacity={shf.op * (0.88 + 0.12 * Math.sin(t * 1.1 + si))} />;
              })}
            </g>
          </svg>

          {/* Depth Layer 2: Hero real-texture botanical emergent giants, continuous canopy, saplings, ferns & mossy boulders */}
          <div style={{position: 'absolute', inset: 0, transform: `translate3d(${pxMid.toFixed(1)}px, 0, 0) scale(1.03)`}}>
            <Img src={assetUrl(midImage)} style={{width: '100%', height: '100%'}} />
          </div>

          {/* Pass 2 (In front of hero canopy, pure alpha-safe warm sunlit shafts + floating mist motes — 100% ProRes 4444 safe!) */}
          <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
            <defs>
              <linearGradient id="p2SunFront" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={S.pal.text} stopOpacity="0.44" />
                <stop offset="36%" stopColor={accT} stopOpacity="0.26" />
                <stop offset="76%" stopColor={accT} stopOpacity="0.06" />
                <stop offset="100%" stopColor={accT} stopOpacity="0" />
              </linearGradient>
              <filter id="p2FrontBlur" x="-25%" y="-25%" width="150%" height="150%">
                <feGaussianBlur stdDeviation="12" />
              </filter>
            </defs>
            <g opacity={openU} filter="url(#p2FrontBlur)">
              {sunShafts.map((shf, si) => {
                const sway = Math.sin(t * 0.72 + si * 1.4) * 10;
                const y0 = 335, y1 = 335 + (890 - 335) * shf.reach;
                const xT = shf.xTop + (shf.xBot - shf.xTop) * 0.24 + sway;
                const wT = shf.wTop * 0.72;
                const d = `M${xT},${y0} L${xT + wT},${y0} L${shf.xBot + shf.wBot * 0.78 + sway * 1.2},${y1} L${shf.xBot + sway * 1.2},${y1} Z`;
                return <path key={si} d={d} fill="url(#p2SunFront)" opacity={shf.op * 0.95} />;
              })}
            </g>
            {/* Subtle illuminated humid mist motes drifting slowly inside the upper/mid sunbeams (fade out toward floor) */}
            <g opacity={openU * 0.78}>
              {Array.from({length: 36}).map((_, mi) => {
                const sIdx = mi % sunShafts.length;
                const shf = sunShafts[sIdx];
                const u = ((t * 0.055 + (mi * 0.618034) % 1.0) % 1.0);
                const y = 375 + u * 440;
                const frac = (y - 150) / 750;
                const x = shf.xTop + (shf.xBot - shf.xTop) * frac + ((mi * 29) % 100) / 100 * (shf.wTop + (shf.wBot - shf.wTop) * frac) + Math.sin(t * 0.9 + mi) * 14;
                const depthFade = cl(1 - u, 0, 1) ** 1.4;
                const r = 1.6 + (mi % 3) * 0.85;
                return <circle key={mi} cx={x.toFixed(1)} cy={y.toFixed(1)} r={r} fill={S.pal.text} opacity={(0.55 * depthFade).toFixed(3)} />;
              })}
            </g>
          </svg>

          {/* Depth Layer 3: Foreground dark mossy framing trunk & hanging vines (1.45x parallax) */}
          {fgImage && (
            <div style={{position: 'absolute', inset: 0, transform: `translate3d(${pxFg.toFixed(1)}px, 0, 0) scale(1.06)`}}>
              <Img src={assetUrl(fgImage)} style={{width: '100%', height: '100%'}} />
            </div>
          )}

          {/* Soft atmospheric darkening along right editorial margin & bottom humus edge */}
          <AbsoluteFill style={{background: `linear-gradient(90deg, transparent 62%, ${rgba(S.pal.bg, 0.74)} 80%, ${rgba(S.pal.bg, 0.92)} 100%)`}} />
          <AbsoluteFill style={{background: `linear-gradient(180deg, transparent 84%, ${rgba(S.pal.bg, 0.88)} 100%)`}} />
        </AbsoluteFill>
      )}

      {/* Glowing ScanFront opening seam & qualitative light-attenuation guide + layer anchor lines */}
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        <defs>
          <linearGradient id="p2LightBar" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={S.pal.text} stopOpacity="0.95" />
            <stop offset="32%" stopColor={accT} stopOpacity="0.80" />
            <stop offset="68%" stopColor={sec} stopOpacity="0.40" />
            <stop offset="100%" stopColor={S.pal.bg} stopOpacity="0.12" />
          </linearGradient>
          <filter id="p2Glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5" /></filter>
        </defs>

        {/* Initial horizontal cut line tracing along live canopy horizon before opening downward */}
        {openU < 0.96 && seamIn > 0.01 && (
          <g opacity={seamIn * (1 - cl((openU - 0.85) / 0.11))}>
            <line x1={120} y1={scanY} x2={120 + (W - 240) * seamIn} y2={scanY} stroke={accT} strokeWidth={8} opacity={0.35} filter="url(#p2Glow)" />
            <line x1={120} y1={scanY} x2={120 + (W - 240) * seamIn} y2={scanY} stroke={S.pal.text} strokeWidth={2} />
          </g>
        )}

        {/* Qualitative light attenuation vertical gradient bar (left margin — NO invented % numbers!) */}
        {openU > 0.4 && (
          <g opacity={cl((openU - 0.4) / 0.5)}>
            <rect x={126} y={336} width={8} height={560} rx={4} fill="url(#p2LightBar)" stroke={rgba(S.pal.text, 0.3)} strokeWidth={1} />
            <text x={144} y={354} fill={S.pal.text} fontFamily={S.font.body} fontWeight={600} fontSize={19}>{`${lightLabel}: mạnh`}</text>
            <text x={144} y={892} fill={S.pal.dim} fontFamily={S.font.body} fontWeight={500} fontSize={19}>yếu dần</text>
          </g>
        )}

        {/* Fine horizontal stratum pointers connecting each rainforest tier to its right-margin label */}
        {layers.map((ly, i) => {
          const cue = layerCues[i];
          const u = k(t, cue, cue + 0.65, 0, 1, S.ease.out);
          if (u <= 0.01) return null;
          const isAct = i === actLayer;
          const col = isAct ? S.pal.accent : rgba(S.pal.text, 0.62);
          const ax = ly.anchorX ?? 1160, ay = ly.y;
          return (
            <g key={i} opacity={u}>
              <line x1={ax} y1={ay} x2={1382} y2={ay} stroke={col} strokeWidth={isAct ? 2.2 : 1.3}
                strokeDasharray={isAct ? undefined : '5 5'} pathLength={1} />
              <circle cx={ax} cy={ay} r={isAct ? 6 : 4} fill={isAct ? S.pal.accent : S.pal.text} stroke={S.pal.bg} strokeWidth={1.8} />
            </g>
          );
        })}
      </svg>

      {/* Header (top-left over live aut_039 canopy sky) */}
      <div style={{position: 'absolute', left: 126, top: 58, width: 1460}}>
        {scope && (
          <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
            <KickerRule S={S} />
            <Txt S={S} r="label" at={a} color={accT} maxWidth={1400} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
          </div>
        )}
        {title && (
          <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 42, color: S.pal.text, lineHeight: 1.14,
            opacity: k(t, a + 0.1, a + 0.65), textShadow: sh, whiteSpace: 'nowrap'}}>
            {title}
          </div>
        )}
      </div>

      {/* Right-column progressive stratum labels (4 natural tiers from top to floor) */}
      {layers.map((ly, i) => {
        const cue = layerCues[i];
        const u = k(t, cue + 0.1, cue + 0.7, 0, 1, S.ease.out);
        const isAct = i === actLayer;
        return (
          <div key={i} style={{
            position: 'absolute', left: 1404, top: ly.y - 34, width: 410,
            opacity: u * (isAct || actLayer < 0 ? 1 : 0.76),
            transform: `translateX(${(1 - u) * 14}px)`,
          }}>
            <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: isAct ? 31 : 28,
              color: isAct ? S.pal.accent : S.pal.text, lineHeight: 1.14, textShadow: sh, whiteSpace: 'nowrap'}}>
              {ly.name}
            </div>
            <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 21,
              color: isAct ? S.pal.text : S.pal.dim, marginTop: 4, lineHeight: 1.28, textShadow: sh}}>
              {ly.desc}
            </div>
          </div>
        );
      })}

      {/* Honest general-structure + FACT_CHECK Sinharaja footer note */}
      {note && (
        <div style={{position: 'absolute', left: 126, bottom: 54, maxWidth: 1660, opacity: k(t, openAt + 0.8, openAt + 1.5),
          fontFamily: S.font.body, fontSize: 19, color: rgba(S.pal.text, 0.78), textShadow: sh, whiteSpace: 'nowrap'}}>
          {note}
        </div>
      )}
    </Env>
  );
};

export const WORDS = {quote: Quote, definition: Definition, 'keyword-reveal': KeywordReveal, 'data-reveal': DataReveal, 'elevation-ruler': ElevationRuler,
  'area-compare': AreaCompare, 'env-measure': EnvMeasure, 'forest-cutaway': ForestCutaway, 'tracked-annotation': TrackedAnnotation, 'conceptual-comparison': ConceptualComparison, 'visual-definition': VisualDefinition};
