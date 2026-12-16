// LIST family (adaptive, level 2). Structured content where the STRUCTURE is the information: order, opposition, time,
// steps, cause and effect, parent/child. Each layout draws its structure (axis, arrows, tree), not only stacked lines.
//   standard      {title, items: [text | [label, text]], marker} numbered (or marker 'check') column, each item on its beat, earlier dim
//   comparison    {title, cols: [a, b], rows: [[label, a, b]]} two columns with a shared row label, winner per row optional (+)
//   timeline      {title, events: [{t, text}], cursor}        horizontal axis with dated ticks, a cursor travelling with the beats
//                                                             (cursor: event index at the start, then after each beat)
//   process       {title, steps: [...], active}               chevron chain, the active step lit (active: a fixed step, 0-based)
//   bars          {title, rows: [{label, value, shown, note}], unit, sub}  horizontal bars against the largest, values on their beats
//   causal-flow   {title, nodes: [...], loop}                 boxes joined by drawn arrows, optional loop arrow from last to first
//   hierarchical  {title, root, children: [{text, children}]} a tree drawn from the root, branches growing on the beats
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Env, Txt, Line, Backdrop, KickerRule, rgba, role, k, useT, W, H} from './kit';

const beat = (at, i, a0, step = 0.7) => at[i] ?? a0 + i * step;
const activeIdx = (t, at, n, a0) => { let j = -1; for (let i = 0; i < n; i++) if (t >= beat(at, i, a0)) j = i; return j; };

const Head = ({S, title, at}) => title ? (
  <div style={{position: 'absolute', left: S.space.margin_x, top: S.space.margin_y + 20, width: W - 2 * S.space.margin_x}}>
    <Txt S={S} r="label" at={at} color={S.pal.accent_text}>{title}</Txt>
    <Line S={S} at={at + 0.15} w={160} style={{marginTop: S.space.gap * 0.6}} />
  </div>) : null;

const Standard = ({S, dur, at, title, items, steps, marker, v3, side}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const rows = (Array.isArray(items) && items.length) ? items : (Array.isArray(steps) ? steps : []);
  const isPartial = v3?.presentation_mode === 'partial' || side === 'left';
  const boxW = isPartial ? 540 : 980;
  const maxTxtW = isPartial ? 430 : 860;
  const numW = isPartial ? 68 : 90;
  const act = activeIdx(t, at, rows.length, a);
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="left" box={{x: M.margin_x - M.pad, y: H * 0.2, w: boxW + 20, h: H * 0.62}} />
      <Head S={S} title={title} at={a} />
      <div style={{position: 'absolute', left: M.margin_x, top: H * 0.26, width: boxW}}>
        {rows.map((it, i) => (
          <div key={i} style={{display: 'flex', alignItems: 'baseline', gap: M.gap, marginBottom: M.gap,
            opacity: i < act ? 1 - (1 - S.opacity.dim_item) * k(t, beat(at, i + 1, a), beat(at, i + 1, a) + 0.4) : 1}}>
            {marker === 'check'   /* a drawn tick: display fonts rarely have the check glyph */
              ? <svg width={numW} height={S.px('head') * 0.6} viewBox="0 0 90 56" style={{flex: 'none', alignSelf: 'center'}}>
                  <path d="M10 30 L32 50 L78 6" fill="none" stroke={S.pal.accent_text} strokeWidth={S.stroke.bold * 1.6} strokeLinecap="round" strokeLinejoin="round"
                    strokeDasharray="110" strokeDashoffset={110 * (1 - k(t, beat(at, i, a), beat(at, i, a) + 0.5, 0, 1, S.ease.out))} /></svg>
              : <Txt S={S} r="number" at={beat(at, i, a)} style={{fontSize: S.px('head') * (isPartial ? 0.58 : 0.7), minWidth: numW, color: S.pal.accent_text}}>{String(i + 1).padStart(2, '0')}</Txt>}
            {Array.isArray(it)
              ? <div><Txt S={S} r="label" at={beat(at, i, a) + 0.05} color={S.pal.accent_text}>{it[0]}</Txt>
                  <Txt S={S} r="sub" at={beat(at, i, a) + 0.2} maxWidth={maxTxtW} maxLines={2} style={{marginTop: 6}}>{it[1]}</Txt></div>
              : <Txt S={S} r="body" at={beat(at, i, a) + 0.1} maxWidth={maxTxtW} maxLines={isPartial ? 3 : 2}>{it}</Txt>}
          </div>))}
      </div>
    </Env>
  );
};

const Comparison = ({S, dur, at, title, cols = ['', ''], rows = []}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const x0 = M.margin_x, lw = 520, cw = (W - 2 * M.margin_x - lw) / 2, rh = Math.min(120, (H * 0.56) / Math.max(rows.length, 1));
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="center" kind={S.background === 'scrim' ? 'scrim' : S.background} box={{x: x0 - M.pad, y: H * 0.16, w: W - 2 * (x0 - M.pad), h: H * 0.72}} />
      <Head S={S} title={title} at={a} />
      {cols.map((c, j) => (
        <div key={j} style={{position: 'absolute', left: x0 + lw + j * cw, top: H * 0.26, width: cw - M.gap}}>
          <Txt S={S} r="head" at={a + 0.2 + j * 0.2} maxWidth={cw - M.gap} maxLines={1} color={j ? S.pal.warm : S.pal.text} style={{fontSize: S.px('head') * 0.55}}>{c}</Txt>
        </div>))}
      {rows.map((r, i) => {
        const b = beat(at, i + 1, a + 0.6), y = H * 0.36 + i * rh;
        const win = r[3];   // '+a' | '+b'
        return (
          <React.Fragment key={i}>
            <div style={{position: 'absolute', left: x0, top: y - 10, width: (W - 2 * x0) * k(t, b, b + 0.6, 0, 1, S.ease.out), height: S.stroke.hair, background: rgba(S.pal.text, S.opacity.grid)}} />
            <div style={{position: 'absolute', left: x0, top: y, width: lw - M.gap}}><Txt S={S} r="label" at={b} color={S.pal.dim} maxWidth={lw - M.gap}>{r[0]}</Txt></div>
            {[r[1], r[2]].map((v, j) => (
              <div key={j} style={{position: 'absolute', left: x0 + lw + j * cw, top: y - 6, width: cw - M.gap}}>
                <Txt S={S} r="body" at={b + 0.15 + j * 0.12} maxWidth={cw - M.gap} maxLines={2}
                  color={win === (j ? '+b' : '+a') ? S.pal.accent_text : S.pal.text}>{v}</Txt></div>))}
          </React.Fragment>);
      })}
    </Env>
  );
};

const Timeline = ({S, dur, at, title, events = [], cursor}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const n = events.length, x0 = M.margin_x + 40, x1 = W - M.margin_x - 40, y = H * 0.56;
  const X = (i) => x0 + (n > 1 ? (i / (n - 1)) * (x1 - x0) : (x1 - x0) / 2);
  const grow = k(t, a, a + 1.0, 0, 1, S.ease.inout);
  // cursor: the event shown at the start, then one per beat (a chain that walks back and forth); else one event per beat
  const ci = cursor ? Math.max(-1, ...at.map((b, i) => (t >= b ? i : -1))) : null;
  const act = cursor ? cursor[ci + 1] ?? cursor[cursor.length - 1] : activeIdx(t, at, n, a + 0.6);
  // the progress bar travels from the previous event to the active one as each beat lands
  const prevX = act <= 0 ? x0 : X(act - 1);
  const cur = act < 0 ? x0 : cursor ? X(act) : prevX + (X(act) - prevX) * k(t, beat(at, act, a + 0.6), beat(at, act, a + 0.6) + 0.6, 0, 1, S.ease.inout);
  const colW = Math.min(400, (x1 - x0) / Math.max(n - 1, 1) - M.gap);
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="bottom" box={{x: 0, y: y - 220, w: W, h: 440}} kind={S.background === 'panel' ? 'band' : undefined} />
      <Head S={S} title={title} at={a} />
      <div style={{position: 'absolute', left: x0, top: y, width: (x1 - x0) * grow, height: S.stroke.line, background: rgba(S.pal.text, 0.7)}} />
      <div style={{position: 'absolute', left: x0, top: y - 1, width: Math.max(0, cur - x0), height: S.stroke.bold, background: S.pal.accent}} />
      {events.map((e, i) => {
        const b = cursor ? a : beat(at, i, a + 0.6), on = cursor ? i === act : t >= b, up = i % 2 === 0;
        const u = k(t, b, b + 0.5, 0, 1, S.ease.out);
        return (
          <React.Fragment key={i}>
            <div style={{position: 'absolute', left: X(i) - 9, top: y - 8, width: 18, height: 18, borderRadius: 9, background: on ? S.pal.warm : S.pal.bg,
              border: `${S.stroke.line}px solid ${S.pal.text}`, transform: `scale(${0.6 + 0.4 * u})`}} />
            {(() => {
              // the label box stays inside the margins: first/last labels align to the axis end instead of centring off-frame
              const lx = Math.max(M.margin_x, Math.min(W - M.margin_x - colW, X(i) - colW / 2));
              const al = lx > X(i) - colW / 2 + 1 ? 'left' : lx < X(i) - colW / 2 - 1 ? 'right' : 'center';
              return (
                <div style={{position: 'absolute', left: lx, width: colW, textAlign: al, ...(up ? {bottom: H - y + 34} : {top: y + 34})}}>
                  <Txt S={S} r="number" at={b} align={al} color={S.pal.accent_text} style={{fontSize: S.px('head') * 0.5}}>{e.t}</Txt>
                  <Txt S={S} r="caption" at={b + 0.15} align={al} maxWidth={colW} maxLines={3} style={{marginTop: 6}}>{e.text}</Txt>
                </div>);
            })()}
          </React.Fragment>);
      })}
    </Env>
  );
};

const Process = ({S, dur, at, title, steps = [], active}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const n = steps.length, gap = 36, w = (W - 2 * M.margin_x - gap * (n - 1)) / Math.max(n, 1), h = 200, y = H * 0.42;
  const act = active ?? activeIdx(t, at, n, a + 0.4);
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="center" />
      <Head S={S} title={title} at={a} />
      <svg width={W} height={H} style={{position: 'absolute'}}>
        {steps.map((_, i) => {
          const x = M.margin_x + i * (w + gap), b = beat(at, i, a + 0.4), u = k(t, b, b + 0.5, 0, 1, S.ease.out), tip = 34;
          const on = i === act, done = i < act;
          const d = `M${x},${y} L${x + w - tip},${y} L${x + w},${y + h / 2} L${x + w - tip},${y + h} L${x},${y + h} ${i ? `L${x + tip},${y + h / 2}` : ''} Z`;
          return <path key={i} d={d} fill={on ? rgba(S.pal.accent, 0.35) : rgba(S.pal.bg, done ? 0.55 : 0.75)} stroke={on ? S.pal.accent : rgba(S.pal.text, 0.5)}
            strokeWidth={on ? S.stroke.bold : S.stroke.line} opacity={u} transform={`translate(${(1 - u) * -30},0)`} />;
        })}
      </svg>
      {steps.map((s, i) => {
        const x = M.margin_x + i * (w + gap), b = beat(at, i, a + 0.4);
        return (
          <div key={i} style={{position: 'absolute', left: x + 44, top: y + 28, width: w - 88}}>
            <Txt S={S} r="label" at={b + 0.1} color={S.pal.accent_text}>{String(i + 1).padStart(2, '0')}</Txt>
            <Txt S={S} r="body" at={b + 0.2} maxWidth={w - 88} maxLines={3} style={{marginTop: 8, fontSize: Math.min(S.px('body'), 38)}}>{s}</Txt>
          </div>);
      })}
    </Env>
  );
};

const CausalFlow = ({S, dur, at, title, nodes = [], loop = false}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const n = nodes.length;
  // two rows when more than 4 nodes: a serpentine reads better than a long single line
  const perRow = n > 4 ? Math.ceil(n / 2) : n, rows = Math.ceil(n / perRow);
  const bw = Math.min(380, (W - 2 * M.margin_x - 90 * (perRow - 1)) / perRow), bh = 150;
  const pos = (i) => {
    const r = Math.floor(i / perRow), c = i % perRow, cc = r % 2 ? perRow - 1 - c : c;
    const span = perRow * bw + (perRow - 1) * 90;
    return {x: (W - span) / 2 + cc * (bw + 90), y: H * (rows > 1 ? 0.3 : 0.42) + r * (bh + 110)};
  };
  const arrow = (p, q, u, key) => {
    const horiz = Math.abs(p.y - q.y) < 1;
    const [x1, y1, x2, y2] = horiz ? (q.x > p.x ? [p.x + bw, p.y + bh / 2, q.x, q.y + bh / 2] : [p.x, p.y + bh / 2, q.x + bw, q.y + bh / 2])
      : [p.x + bw / 2, p.y + bh, q.x + bw / 2, q.y];
    const L = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / L, uy = (y2 - y1) / L;
    const ex = x1 + (x2 - x1) * u, ey = y1 + (y2 - y1) * u;
    return (<g key={key}><line x1={x1} y1={y1} x2={ex} y2={ey} stroke={S.pal.accent} strokeWidth={S.stroke.bold} />
      {u > 0.95 && <path d={`M${x2},${y2} L${x2 - 18 * ux + 9 * uy},${y2 - 18 * uy - 9 * ux} L${x2 - 18 * ux - 9 * uy},${y2 - 18 * uy + 9 * ux} Z`} fill={S.pal.accent} />}</g>);
  };
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="center" />
      <Head S={S} title={title} at={a} />
      <svg width={W} height={H} style={{position: 'absolute'}}>
        {nodes.slice(1).map((_, i) => arrow(pos(i), pos(i + 1), k(t, beat(at, i + 1, a + 0.4) - 0.5, beat(at, i + 1, a + 0.4), 0, 1, S.ease.inout), i))}
        {loop && n > 2 && (() => {
          const p = pos(n - 1), q = pos(0), u = k(t, beat(at, n, a + 0.4 + n * 0.7), beat(at, n, a + 0.4 + n * 0.7) + 1.0, 0, 1, S.ease.inout);
          const yb = Math.max(p.y, q.y) + bh + 70, d = `M${p.x + bw / 2},${p.y + bh} L${p.x + bw / 2},${yb} L${q.x + bw / 2},${yb} L${q.x + bw / 2},${q.y + bh}`;
          return <path d={d} fill="none" stroke={S.pal.warm} strokeWidth={S.stroke.line} strokeDasharray="10 8" pathLength={1} style={{strokeDasharray: 1, strokeDashoffset: 1 - u}} />;
        })()}
      </svg>
      {nodes.map((nd, i) => {
        const p = pos(i), b = beat(at, i, a + 0.4), u = k(t, b, b + 0.45, 0, 1, S.ease.out);
        return (
          <div key={i} style={{position: 'absolute', left: p.x, top: p.y, width: bw, height: bh, opacity: u, transform: `scale(${0.94 + 0.06 * u})`,
            background: rgba(S.pal.bg, S.opacity.panel), border: `${S.stroke.line}px solid ${i === n - 1 ? S.pal.warm : rgba(S.pal.text, 0.55)}`,
            borderRadius: S.depth ? 6 : 0, boxShadow: S.depth ? S.shadow.panel : 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 16, boxSizing: 'border-box'}}>
            <Txt S={S} r="body" at={b + 0.1} align="center" maxWidth={bw - 32} maxLines={3} style={{fontSize: Math.min(S.px('body'), 36)}}>{nd}</Txt>
          </div>);
      })}
    </Env>
  );
};

const Hierarchical = ({S, dur, at, title, root, children = []}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const n = children.length, rw = 520, rh = 120, cw = Math.min(400, (W - 2 * M.margin_x - 40 * (n - 1)) / Math.max(n, 1)), ch = 120;
  const rx = (W - rw) / 2, ry = H * 0.24, cy = H * 0.56;
  const cx = (i) => (W - (n * cw + (n - 1) * 40)) / 2 + i * (cw + 40);
  const box = (x, y, w, h, u, hot) => ({position: 'absolute', left: x, top: y, width: w, height: h, opacity: u, background: rgba(S.pal.bg, S.opacity.panel),
    border: `${S.stroke.line}px solid ${hot ? S.pal.accent : rgba(S.pal.text, 0.5)}`, borderRadius: S.depth ? 6 : 0, display: 'flex', alignItems: 'center',
    justifyContent: 'center', padding: 14, boxSizing: 'border-box'});
  const ru = k(t, a, a + 0.5, 0, 1, S.ease.out);
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="center" />
      <Head S={S} title={title} at={a} />
      <svg width={W} height={H} style={{position: 'absolute'}}>
        {children.map((_, i) => {
          const b = beat(at, i + 1, a + 0.6), u = k(t, b - 0.4, b, 0, 1, S.ease.inout);
          const x1 = W / 2, y1 = ry + rh, xm = cx(i) + cw / 2, ym = (y1 + cy) / 2;
          const d = `M${x1},${y1} L${x1},${ym} L${xm},${ym} L${xm},${cy}`;
          return <path key={i} d={d} fill="none" stroke={rgba(S.pal.text, 0.7)} strokeWidth={S.stroke.line} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - u} />;
        })}
      </svg>
      <div style={box(rx, ry, rw, rh, ru, true)}><Txt S={S} r="head" at={a} align="center" maxWidth={rw - 28} maxLines={2} style={{fontSize: S.px('head') * 0.5}}>{root}</Txt></div>
      {children.map((c, i) => {
        const b = beat(at, i + 1, a + 0.6), u = k(t, b, b + 0.4, 0, 1, S.ease.out), txt = typeof c === 'string' ? c : c.text;
        const sub = typeof c === 'string' ? [] : c.children || [];
        return (
          <React.Fragment key={i}>
            <div style={box(cx(i), cy, cw, ch, u)}><Txt S={S} r="body" at={b} align="center" maxWidth={cw - 28} maxLines={2} style={{fontSize: Math.min(S.px('body'), 34)}}>{txt}</Txt></div>
            <div style={{position: 'absolute', left: cx(i) + 16, top: cy + ch + 18, width: cw - 16}}>
              {sub.map((s, j) => <Txt key={j} S={S} r="caption" at={b + 0.3 + j * 0.2} color={S.pal.dim} maxWidth={cw - 16} maxLines={2} style={{marginBottom: 8}}>{`— ${s}`}</Txt>)}
            </div>
          </React.Fragment>);
      })}
    </Env>
  );
};

const Bars = ({S, dur, at, title, rows = [], unit = '', sub}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const mx = Math.max(...rows.map((r) => Math.abs(Number(r.value) || 0)), 1e-9);
  const n = rows.length, lw = 420, bw = W - 2 * M.margin_x - lw - 260, rh = Math.min(118, (H * 0.56) / Math.max(n, 1)), y0 = H * 0.27;
  return (
    <Env S={S} dur={dur}>
      <Backdrop S={S} side="left" box={{x: M.margin_x - M.pad, y: y0 - M.pad, w: W - 2 * M.margin_x + 2 * M.pad, h: rh * n + 2 * M.pad}} />
      <Head S={S} title={title} at={a} />
      {rows.map((r, i) => {
        const b = beat(at, i, a + 0.3, 0.45), u = k(t, b, b + 0.9, 0, 1, S.ease.out), y = y0 + i * rh;
        const f = Math.abs(Number(r.value) || 0) / mx;
        return (
          <div key={i} style={{position: 'absolute', left: M.margin_x, top: y, width: W - 2 * M.margin_x, height: rh, display: 'flex', alignItems: 'center'}}>
            <div style={{width: lw}}>
              <Txt S={S} r="body" at={b} maxWidth={lw - 30} maxLines={1}>{r.label}</Txt>
              {r.note && <Txt S={S} r="caption" at={b + 0.15} color={S.pal.dim} maxWidth={lw - 30} maxLines={1}>{r.note}</Txt>}
            </div>
            <div style={{width: bw, height: Math.max(14, rh * 0.26), background: rgba(S.pal.text, S.opacity.grid)}}>
              <div style={{width: `${f * u * 100}%`, height: '100%', background: i === 0 ? S.pal.warm : S.pal.accent}} />
            </div>
            <Txt S={S} r="number" at={b + 0.3} style={{fontSize: S.px('head') * 0.5, marginLeft: M.gap, fontVariantNumeric: 'tabular-nums'}}>{r.shown ?? `${r.value}${unit ? ' ' + unit : ''}`}</Txt>
          </div>);
      })}
      {sub && <div style={{position: 'absolute', left: M.margin_x, top: y0 + rh * n + M.gap * 1.6}}><Txt S={S} r="caption" at={a + 0.6} color={S.pal.dim} maxWidth={W - 2 * M.margin_x}>{sub}</Txt></div>}
    </Env>
  );
};

// --- duration-ticks: same-unit pictorial duration comparison (e.g. 1 tick = 10 years, NO invented calendar start year).
//     Integrates cleanly along lower dark footage bands with optional OpenCV-tracked target leader to a landmark in frame.
const DurationTicks = ({
  S, dur, at, title, scope, unit = 'năm', axisLabel, tickUnit = 10, majorEvery = 10,
  items = [], note, locale = 'vi-VN', track,
}) => {
  const t = useT(), a = at[0] ?? 0;
  const cl = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const sec = S.pal.second || S.pal.warm || S.pal.accent;
  const accT = S.pal.accent_text || S.pal.accent;
  const sh = `0 2px 14px ${rgba(S.pal.bg, 0.95)}, 0 1px 4px rgba(0,0,0,0.92), 0 0 24px ${rgba(S.pal.bg, 0.65)}`;
  const fmt = (v) => Number(v).toLocaleString(locale);

  const maxVal = Math.max(...items.map((it) => Number(it.value) || 0), tickUnit);
  const totalTicks = maxVal / tickUnit;
  const x0 = 136, x1 = 1784, axisW = x1 - x0;
  const pxPerUnit = axisW / maxVal;
  const pxPerTick = pxPerUnit * tickUnit;

  // Frame-exact OpenCV tracked landmark anchor (e.g. Sigiriya rock summit in sig_025)
  let pinX = null, pinY = null;
  if (track && Array.isArray(track.pts) && track.pts.length) {
    const fps = track.fps || 30;
    const fExact = cl(t * fps, 0, track.pts.length - 1);
    const i0 = Math.floor(fExact), i1 = Math.min(track.pts.length - 1, i0 + 1), fr = fExact - i0;
    pinX = track.pts[i0][0] + (track.pts[i1][0] - track.pts[i0][0]) * fr;
    pinY = track.pts[i0][1] + (track.pts[i1][1] - track.pts[i0][1]) * fr;
  }

  const fadeIn = k(t, a, a + 0.55, 0, 1, S.ease.out);
  const rowYs = [676, 818]; // sits cleanly across the dark lower plain, leaving sky & Sigiriya silhouette 100% clear

  return (
    <Env S={S} dur={dur}>
      {/* Soft top-and-bottom cinema scrim: middle sky + horizon + Sigiriya rock stay 100% bright & clear */}
      <AbsoluteFill style={{opacity: fadeIn,
        background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.64)} 0%, ${rgba(S.pal.bg, 0.14)} 22%, ${rgba(S.pal.bg, 0.0)} 36%, ${rgba(S.pal.bg, 0.0)} 52%, ${rgba(S.pal.bg, 0.62)} 68%, ${rgba(S.pal.bg, 0.88)} 100%)`}} />

      {/* Bare editorial header (top-left open sky) */}
      <div style={{position: 'absolute', left: 136, top: 68, width: 1180}}>
        {scope && (
          <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
            <KickerRule S={S} />
            <Txt S={S} r="label" at={a} color={accT} maxWidth={1120} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
          </div>
        )}
        {title && (
          <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 44, color: S.pal.text, lineHeight: 1.14,
            opacity: k(t, a + 0.1, a + 0.65, 0, 1, S.ease.out), textShadow: sh, whiteSpace: 'nowrap'}}>
            {title}
          </div>
        )}
      </div>

      {/* Main SVG: same-unit tick tracks + OpenCV-tracked leader to Sigiriya rock */}
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        <defs>
          <filter id="c2Shadow" x="-25%" y="-25%" width="150%" height="150%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor={S.pal.bg} floodOpacity="0.92" />
          </filter>
        </defs>

        {/* Shared zero-origin vertical guide connecting both duration rows */}
        <line x1={x0} y1={rowYs[0] - 28} x2={x0} y2={rowYs[1] + 58} stroke={rgba(S.pal.text, 0.55)} strokeWidth={1.8} opacity={fadeIn} />

        {items.map((it, idx) => {
          const y = rowYs[idx] ?? (rowYs[0] + idx * 140);
          const cue = at[idx + 1] ?? (a + 0.45 + idx * 1.35);
          const u = k(t, cue, cue + (it.accent ? 0.9 : 1.7), 0, 1, S.ease.inout);
          const nExact = Number(it.value) / tickUnit;
          const nFull = Math.floor(nExact);
          const frac = nExact - nFull;
          const shownTicks = nExact * u;
          const col = it.accent ? S.pal.accent : sec;
          const spanPx = nExact * pxPerTick;
          const isShort = nExact < 15;

          return (
            <g key={idx} opacity={u > 0.01 ? 1 : 0}>
              {/* Baseline track */}
              <line x1={x0} y1={y + 34} x2={x0 + (isShort ? Math.max(spanPx, 10) : axisW) * u} y2={y + 34}
                stroke={rgba(col, isShort ? 0.9 : 0.45)} strokeWidth={isShort ? 2.6 : 1.6} />

              {/* Full ticks (same exact pitch pxPerTick for EVERY item!) */}
              {Array.from({length: nFull}).map((_, ti) => {
                const tf = cl(shownTicks - ti, 0, 1);
                if (tf <= 0.01) return null;
                const isMajor = (ti + 1) % majorEvery === 0;
                const hTick = isShort ? 36 : (isMajor ? 34 : 20);
                const tx = x0 + ti * pxPerTick;
                return (
                  <rect key={ti} x={tx + 1} y={y + 34 - hTick * tf} width={Math.max(2.6, pxPerTick - 4.2)} height={hTick * tf}
                    rx={1.2} fill={isShort ? S.pal.accent : (isMajor ? S.pal.text : rgba(col, 0.88))} />
                );
              })}

              {/* Fractional final tick (e.g. 0.8 of a 10-year tick for 18 years = 1.8 ticks!) */}
              {frac > 0.01 && shownTicks > nFull && (() => {
                const ff = cl((shownTicks - nFull) / frac, 0, 1);
                const hTick = isShort ? 36 : 24;
                const tx = x0 + nFull * pxPerTick;
                const fullW = Math.max(2.6, pxPerTick - 4.2);
                return (
                  <g>
                    {/* Faint dashed outline of 1 full tick so the 0.8 fraction is unmistakable */}
                    <rect x={tx + 1} y={y + 34 - hTick} width={fullW} height={hTick} rx={1.2}
                      fill="none" stroke={rgba(col, 0.55)} strokeWidth={1.2} strokeDasharray="3 2" />
                    <rect x={tx + 1} y={y + 34 - hTick} width={fullW * frac * ff} height={hTick} rx={1.2}
                      fill={S.pal.accent} />
                  </g>
                );
              })()}

              {/* Highlight glow bracket around the short duration (18 năm = 1,8 vạch) */}
              {isShort && u > 0.5 && (
                <rect x={x0 - 4} y={y - 8} width={spanPx + 8} height={48} rx={3}
                  fill={rgba(S.pal.accent, 0.18)} stroke={S.pal.accent} strokeWidth={2} opacity={k(t, cue + 0.4, cue + 0.9)} />
              )}

              {/* Elapsed duration ticks under the long bar (strictly duration length, NEVER a calendar timeline!) */}
              {!isShort && [0, 200, 400, 600, 800, 1000, maxVal].map((mv, mi) => {
                const mx = x0 + mv * pxPerUnit;
                const mu = cl((shownTicks * tickUnit - mv + 80) / 140, 0, 1);
                return (
                  <g key={mi} opacity={mu}>
                    <line x1={mx} y1={y + 34} x2={mx} y2={y + 44} stroke={rgba(S.pal.text, 0.6)} strokeWidth={1.4} />
                    <text x={mx} y={y + 68} textAnchor={mi === 0 ? 'start' : (mv === maxVal ? 'end' : 'middle')}
                      fill={rgba(S.pal.text, 0.82)} fontFamily={S.font.data} fontWeight={600} fontSize={22} style={{filter: 'url(#c2Shadow)'}}>
                      {mv === 0 ? '0' : `${mv === maxVal && it.approx ? '~' : ''}${fmt(mv)}`}
                    </text>
                  </g>
                );
              })}
              {!isShort && axisLabel && (
                <text x={x1} y={y + 98} textAnchor="end" fill={accT} fontFamily={S.font.body} fontWeight={600} fontSize={21}
                  opacity={k(t, cue + 0.6, cue + 1.2, 0, 1, S.ease.out)} style={{filter: 'url(#c2Shadow)'}}>
                  {axisLabel}
                </text>
              )}

              {/* OpenCV-tracked hairline leader linking the short Sigiriya bar directly up to Sigiriya rock summit! */}
              {pinX != null && idx === (track.itemIdx ?? 0) && (() => {
                const lu = k(t, cue + 0.45, cue + 1.05, 0, 1, S.ease.out);
                const sx = x0 + spanPx * 0.5, sy = y - 10;
                const kneeY = sy - 92;
                return (
                  <g opacity={lu}>
                    <polyline points={`${sx},${sy} ${sx},${kneeY} ${pinX},${kneeY} ${pinX},${pinY + 18}`}
                      fill="none" stroke={S.pal.accent} strokeWidth={1.8} strokeDasharray="5 4"
                      pathLength={1} strokeDashoffset={1 - lu} />
                    <circle cx={pinX} cy={pinY} r={14} fill={rgba(S.pal.accent, 0.22)} stroke={S.pal.accent} strokeWidth={2.2} />
                    <circle cx={pinX} cy={pinY} r={4} fill={S.pal.text} />
                  </g>
                );
              })()}
            </g>
          );
        })}
      </svg>

      {/* Bare editorial row labels directly adjacent to their tick tracks */}
      {items.map((it, idx) => {
        const y = rowYs[idx] ?? (rowYs[0] + idx * 140);
        const cue = at[idx + 1] ?? (a + 0.45 + idx * 1.35);
        const u = k(t, cue + 0.15, cue + 0.7, 0, 1, S.ease.out);
        const nExact = Number(it.value) / tickUnit;
        const isShort = nExact < 15;
        const col = it.accent ? S.pal.accent : sec;
        const spanPx = nExact * pxPerTick;
        const valTxt = `${it.approx ? '~' : ''}${fmt(it.value)} ${unit}`;
        const tickTxt = `${nExact.toLocaleString(locale, {maximumFractionDigits: 1})} vạch`;
        return (
          <div key={idx} style={{
            position: 'absolute',
            left: isShort ? x0 + spanPx + 24 : x0,
            top: isShort ? y - 18 : y - 56,
            opacity: u, transform: `translateY(${(1 - u) * 8}px)`,
            display: 'flex', alignItems: 'baseline', gap: 16, whiteSpace: 'nowrap',
          }}>
            <span style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 30, color: S.pal.text, textShadow: sh}}>
              {it.label}
            </span>
            {it.period && (
              <span style={{fontFamily: S.font.data, fontWeight: 600, fontSize: 26, color: S.pal.dim, textShadow: sh}}>
                {it.period}
              </span>
            )}
            <span style={{fontFamily: S.font.data, fontWeight: 700, fontSize: isShort ? 38 : 34, color: col, fontVariantNumeric: 'tabular-nums', textShadow: sh}}>
              {valTxt}
            </span>
            <span style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 23, color: rgba(S.pal.text, 0.84), textShadow: sh}}>
              {`(${tickTxt}${it.ratioNote ? ` · ${it.ratioNote}` : ''})`}
            </span>
          </div>
        );
      })}

      {/* Bottom scale note (strictly inside 5% safe zone) */}
      {note && (
        <div style={{position: 'absolute', left: 136, top: 944, opacity: k(t, a + 0.8, a + 1.4, 0, 1, S.ease.out),
          fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 23, color: S.pal.dim, textShadow: sh, whiteSpace: 'nowrap'}}>
          {note}
        </div>
      )}
    </Env>
  );
};

export const LIST = {standard: Standard, comparison: Comparison, timeline: Timeline, process: Process, 'causal-flow': CausalFlow, hierarchical: Hierarchical, bars: Bars, 'duration-ticks': DurationTicks};
