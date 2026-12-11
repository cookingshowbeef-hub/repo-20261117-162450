// MAP family (adaptive, level 2). Every layout draws REAL geodata from public/ (the asset library: assets/geo/<set>/ with
// a meta.json holding source, licence, acquisition date and bbox). No asset -> a visible NEEDS ASSET box + MISSING_ASSET,
// never a drawn-by-hand stand-in. The source line is always on screen.
//   satellite-zoom      {image, bbox:[w,s,e,n], to:[lon,lat], zoom:[1, 4], label, place, source, date}
//   terrain             {image (hillshade/DEM render), bbox, to, label, legend:{min, max, unit}, source}
//   geographic-vector   {geojson, bbox, highlight:[names], labels:[{at:[lon,lat], text}], source}
//   scientific-data     {image, bbox, legend:{min, max, unit, ramp:[hex...]}, data_kind:"measured"|"illustration", source, date}
//                       data_kind other than "measured" (or no source) -> "SCIENTIFIC ILLUSTRATION" on screen + NEEDS_REVIEW
//   footage-integrated  {target:[x, y] in frame, label, place, coords, inset:{image, bbox, to}}  over the footage, a locator inset
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Img, delayRender, continueRender} from 'remotion';
import {Env, Txt, Line, Backdrop, Missing, KickerRule, assetUrl, rgba, k, useT, W, H} from './kit';

// equirectangular projection of a bbox onto a box, with cos(lat) aspect: right for city/region scale
const proj = (bbox, box) => {
  const [w, s, e, n] = bbox, lat0 = ((s + n) / 2) * Math.PI / 180;
  const gx = (e - w) * Math.cos(lat0), gy = n - s;
  const sc = Math.min(box.w / gx, box.h / gy);
  const ox = box.x + (box.w - gx * sc) / 2, oy = box.y + (box.h - gy * sc) / 2;
  const f = ([lon, lat]) => [ox + (lon - w) * Math.cos(lat0) * sc, oy + (n - lat) * sc];
  return {f, w: gx * sc, h: gy * sc, x: ox, y: oy};
};
// cover-fit (fills the frame, crops the long side): the zoom layouts never show the image edge
const projCover = (bbox, box) => {
  const [w, s, e, n] = bbox, lat0 = ((s + n) / 2) * Math.PI / 180;
  const gx = (e - w) * Math.cos(lat0), gy = n - s;
  const sc = Math.max(box.w / gx, box.h / gy);
  const ox = box.x + (box.w - gx * sc) / 2, oy = box.y + (box.h - gy * sc) / 2;
  return {f: ([lon, lat]) => [ox + (lon - w) * Math.cos(lat0) * sc, oy + (n - lat) * sc], w: gx * sc, h: gy * sc, x: ox, y: oy};
};

const useJson = (rel) => {
  const [data, set] = useState(null);
  const [h] = useState(() => (rel ? delayRender(`load ${rel}`) : null));
  useEffect(() => {
    if (!rel) return;
    fetch(assetUrl(rel)).then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((j) => { set(j); continueRender(h); })
      .catch(() => { console.warn(`MISSING_ASSET ${rel}`); set(false); continueRender(h); });
  }, [rel]);
  return data;
};

const Source = ({S, at, children}) => children ? (
  <div style={{position: 'absolute', right: S.space.margin_x, bottom: S.space.margin_y * 0.6, maxWidth: W * 0.5, textAlign: 'right'}}>
    <Txt S={S} r="caption" at={at} color={rgba(S.pal.text, 0.75)} maxWidth={W * 0.5} maxLines={3} style={{fontSize: Math.round(S.min * 0.86), letterSpacing: '0.12em'}}>{children}</Txt>
  </div>) : null;

const Badge = ({S, at, text}) => (
  <div style={{position: 'absolute', left: S.space.margin_x, top: S.space.margin_y * 0.7, padding: '8px 16px', border: `${S.stroke.line}px solid ${S.pal.warm}`,
    background: rgba(S.pal.bg, 0.7)}}>
    <Txt S={S} r="label" at={at} color={S.pal.warm} style={{fontSize: Math.round(S.min * 0.86)}}>{text}</Txt>
  </div>);

const Target = ({S, x, y, u, pulse}) => (
  <svg width={W} height={H} style={{position: 'absolute'}}>
    <circle cx={x} cy={y} r={60 * (1.8 - 0.8 * u)} fill="none" stroke={S.pal.accent} strokeWidth={S.stroke.line} opacity={u} />
    <circle cx={x} cy={y} r={60 + 50 * pulse} fill="none" stroke={S.pal.accent} strokeWidth={S.stroke.hair} opacity={u * (1 - pulse)} />
    <circle cx={x} cy={y} r={7} fill={S.pal.warm} opacity={u} />
  </svg>);

const coordTxt = ([lon, lat] = []) => (lat == null ? '' : `${Math.abs(lat).toFixed(3)}° ${lat >= 0 ? 'N' : 'S'}   ${Math.abs(lon).toFixed(3)}° ${lon >= 0 ? 'E' : 'W'}`);

// --- satellite-zoom: the raster fills the frame, the camera pushes in on the target, the readout counts the scale
const SatelliteZoom = ({S, dur, at, image, bbox, to, zoom = [1, 3.5], label, place, source, date}) => {
  const t = useT(), a = at[0] ?? 0;
  if (!image || !bbox) return <Env S={S} dur={dur}><Missing S={S} what="satellite-zoom image + bbox (assets/geo)" /></Env>;
  const P = projCover(bbox, {x: 0, y: 0, w: W, h: H});
  const [tx, ty] = to ? P.f(to) : [W / 2, H / 2];
  const u = k(t, a, Math.max(a + 2, dur - 1.2), 0, 1, S.ease.inout);
  const z = zoom[0] * Math.pow(zoom[1] / zoom[0], u);
  // camera: scale z around the target, then move the target toward the frame centre
  const cx = W / 2 + (tx - W / 2) * (1 - u), cy = H / 2 + (ty - H / 2) * (1 - u);
  const tr = `translate(${cx}px, ${cy}px) scale(${z}) translate(${-tx}px, ${-ty}px)`;
  const ring = k(t, Math.max(a + 2, dur - 1.6), Math.max(a + 2.6, dur - 1.0), 0, 1, S.ease.out);
  return (
    <Env S={S} dur={dur} bg={S.pal.bg}>
      <AbsoluteFill style={{transform: tr, transformOrigin: '0 0'}}>
        <Img src={assetUrl(image)} style={{position: 'absolute', left: P.x, top: P.y, width: P.w, height: P.h}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: `radial-gradient(ellipse 80% 70% at 50% 50%, rgba(0,0,0,0) 40%, rgba(0,0,0,${0.55 * S.opacity.scrim}) 100%)`}} />
      <Target S={S} x={cx} y={cy} u={ring} pulse={(t * 0.7) % 1} />   {/* the camera puts the target at (cx, cy) */}
      <div style={{position: 'absolute', left: S.space.margin_x, bottom: S.space.margin_y + 20, width: W * 0.5}}>
        <Txt S={S} r="caption" at={a + 0.3} color={S.pal.accent_text} style={{fontFamily: S.font.mono}}>{coordTxt(to)}</Txt>
        {place && <Txt S={S} r="label" at={a + 0.5} color={S.pal.dim} style={{marginTop: 8}}>{place}</Txt>}
        {label && <Txt S={S} r="head" at={Math.max(a + 1, dur - 1.6)} maxWidth={W * 0.5} maxLines={2} style={{marginTop: S.space.gap * 0.6, fontSize: S.px('head') * 0.7}}>{label}</Txt>}
      </div>
      <Source S={S} at={a + 0.6}>{[source, date].filter(Boolean).join(' · ')}</Source>
    </Env>
  );
};

// --- terrain: a hillshade/DEM render with a slow raking push, an elevation legend
const Terrain = ({S, dur, at, image, bbox, to, label, legend, source}) => {
  const t = useT(), a = at[0] ?? 0;
  if (!image || !bbox) return <Env S={S} dur={dur}><Missing S={S} what="terrain render + bbox (assets/geo)" /></Env>;
  const P = projCover(bbox, {x: 0, y: 0, w: W, h: H});
  const [tx, ty] = to ? P.f(to) : [W / 2, H / 2];
  const z = 1.04 + 0.12 * k(t, 0, dur, 0, 1, (x) => x);
  const L = legend || {};
  return (
    <Env S={S} dur={dur} bg={S.pal.bg}>
      <AbsoluteFill style={{transform: `scale(${z}) rotate(${-0.6 + 1.2 * k(t, 0, dur)}deg)`, transformOrigin: `${tx}px ${ty}px`}}>
        <Img src={assetUrl(image)} style={{position: 'absolute', left: P.x, top: P.y, width: P.w, height: P.h}} />
      </AbsoluteFill>
      <Backdrop S={S} side="left" />
      {to && <Target S={S} x={tx} y={ty} u={k(t, a + 0.6, a + 1.4, 0, 1, S.ease.out)} pulse={(t * 0.7) % 1} />}
      <div style={{position: 'absolute', left: S.space.margin_x, top: H * 0.3, width: W * 0.4}}>
        {label && <Txt S={S} r="head" at={a + 0.4} maxWidth={W * 0.4} maxLines={3} style={{fontSize: S.px('head') * 0.7}}>{label}</Txt>}
        {L.max != null && (
          <div style={{marginTop: S.space.gap * 1.4, display: 'flex', alignItems: 'center', gap: 14, opacity: k(t, a + 0.8, a + 1.3)}}>
            <Txt S={S} r="caption" at={a + 0.8}>{`${L.min}`}</Txt>
            <div style={{width: 300, height: 14, background: `linear-gradient(90deg, ${(L.ramp || ['#1d2b1f', '#6b7a4a', '#c8b88a', '#f4efe6']).join(',')})`}} />
            <Txt S={S} r="caption" at={a + 0.8}>{`${L.max} ${L.unit || ''}`}</Txt>
          </div>)}
      </div>
      <Source S={S} at={a + 0.6}>{source}</Source>
    </Env>
  );
};

// --- geographic-vector: GeoJSON drawn on a plate; highlighted features fill on their beat; leader labels
const GeoVector = ({S, dur, at, geojson, bbox, highlight = [], labels = [], source, name_key = 'name'}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const gj = useJson(geojson);
  if (!geojson || gj === false) return <Env S={S} dur={dur}><Missing S={S} what={`geojson ${geojson || '(none)'}`} /></Env>;
  if (!gj) return null;
  const feats = gj.features || [];
  const bb = bbox || gj.bbox;
  if (!bb) return <Env S={S} dur={dur}><Missing S={S} what="geojson bbox" /></Env>;
  const P = proj(bb, {x: M.margin_x, y: M.margin_y, w: W - 2 * M.margin_x, h: H - 2 * M.margin_y});
  const ring = (cs) => cs.map((c, i) => `${i ? 'L' : 'M'}${P.f(c).map((v) => v.toFixed(1)).join(',')}`).join('') + 'Z';
  const pathOf = (g) => {
    if (!g) return '';
    if (g.type === 'Polygon') return g.coordinates.map(ring).join('');
    if (g.type === 'MultiPolygon') return g.coordinates.flatMap((p) => p.map(ring)).join('');
    if (g.type === 'LineString') return g.coordinates.map((c, i) => `${i ? 'L' : 'M'}${P.f(c).join(',')}`).join('');
    if (g.type === 'MultiLineString') return g.coordinates.map((l) => l.map((c, i) => `${i ? 'L' : 'M'}${P.f(c).join(',')}`).join('')).join('');
    return '';
  };
  const draw = k(t, 0, Math.min(2, dur * 0.3), 0, 1, S.ease.inout);
  return (
    <Env S={S} dur={dur} bg={S.pal.sea}>
      <svg width={W} height={H} style={{position: 'absolute'}}>
        {feats.map((f, i) => {
          const nm = f.properties?.[name_key], hi = highlight.indexOf(nm);
          const line = /Line/.test(f.geometry?.type || '');
          const hu = hi < 0 ? 0 : k(t, at[hi + 1] ?? a + 0.8 + hi * 0.6, (at[hi + 1] ?? a + 0.8 + hi * 0.6) + 0.6, 0, 1, S.ease.out);
          return <path key={i} d={pathOf(f.geometry)} fill={line ? 'none' : hi < 0 ? S.pal.land : `rgba(0,0,0,0)`}
            stroke={hi < 0 ? rgba(S.pal.text, line ? 0.55 : 0.3) : S.pal.accent} strokeWidth={hi < 0 ? S.stroke.hair : S.stroke.bold}
            pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} style={hi >= 0 && !line ? {fill: rgba(S.pal.accent, 0.35 * hu)} : undefined} />;
        })}
      </svg>
      {labels.map((l, i) => {
        const [x, y] = P.f(l.at), b = at[i + 1] ?? a + 1 + i * 0.5;
        return (
          <div key={i} style={{position: 'absolute', left: x + 14, top: y - 18}}>
            <div style={{position: 'absolute', left: -20, top: 12, width: 12, height: 12, borderRadius: 6, background: S.pal.warm, opacity: k(t, b, b + 0.3)}} />
            <Txt S={S} r="label" at={b} maxWidth={420} style={{fontSize: 24}}>{l.text}</Txt>
          </div>);
      })}
      <Source S={S} at={a + 0.6}>{source}</Source>
    </Env>
  );
};

// --- scientific-data: a measured raster (e.g. InSAR velocity) with its colour ramp; anything not measured is labelled
const ScientificData = ({S, dur, at, image, bbox, legend = {}, data_kind, source, date, title}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const measured = data_kind === 'measured' && !!source;
  if (!measured) console.warn(`NEEDS_REVIEW scientific-data shown as illustration (data_kind=${data_kind || 'unset'}, source=${source ? 'yes' : 'no'})`);
  if (!image || !bbox) return <Env S={S} dur={dur}><Missing S={S} what="scientific raster + bbox (assets/geo)" /></Env>;
  const P = proj(bbox, {x: M.margin_x, y: M.margin_y + 40, w: W * 0.66, h: H - 2 * M.margin_y - 40});
  // the colour ramp must be the one the raster was rendered with (meta.json legend.ramp): no default ramp, a wrong legend misreads data
  const ramp = legend.ramp;
  if (!ramp) console.warn('NEEDS_REVIEW scientific-data has no legend.ramp from its asset: legend not drawn');
  const rev = k(t, a, a + 1.6, 0, 1, S.ease.inout);
  return (
    <Env S={S} dur={dur} bg={S.pal.bg}>
      <Img src={assetUrl(image)} style={{position: 'absolute', left: P.x, top: P.y, width: P.w, height: P.h, clipPath: `inset(0 ${(1 - rev) * 100}% 0 0)`}} />
      <div style={{position: 'absolute', left: P.x, top: P.y, width: P.w, height: P.h, border: `${S.stroke.hair}px solid ${rgba(S.pal.text, 0.4)}`}} />
      <div style={{position: 'absolute', left: P.x + P.w + 60, top: P.y + 20, width: W - (P.x + P.w + 60) - M.margin_x}}>
        {title && <Txt S={S} r="head" at={a + 0.3} maxWidth={W - (P.x + P.w + 60) - M.margin_x} maxLines={3} style={{fontSize: S.px('head') * 0.5}}>{title}</Txt>}
        <Line S={S} at={a + 0.5} w={120} style={{margin: `${M.gap}px 0`}} />
        {ramp && <div style={{display: 'flex', gap: 16, alignItems: 'stretch', opacity: k(t, a + 0.8, a + 1.3)}}>
          <div style={{width: 22, height: 300, background: `linear-gradient(0deg, ${ramp.join(',')})`}} />
          <div style={{display: 'flex', flexDirection: 'column', justifyContent: 'space-between'}}>
            <Txt S={S} r="caption" at={a + 0.8}>{`${legend.max ?? ''} ${legend.unit || ''}`}</Txt>
            <Txt S={S} r="caption" at={a + 0.8}>{`${legend.min ?? ''} ${legend.unit || ''}`}</Txt>
          </div>
        </div>}
      </div>
      {!measured && <Badge S={S} at={a} text="SCIENTIFIC ILLUSTRATION" />}
      <Source S={S} at={a + 0.6}>{[source || 'schematic, not measured data', date].filter(Boolean).join(' · ')}</Source>
    </Env>
  );
};

// --- footage-integrated: transparent, pinned to a point of the footage, a small locator inset with the real map
const FootageIntegrated = ({S, dur, at, target = [1160, 520], label, place, coords, inset}) => {
  const t = useT(), a = at[0] ?? 0, M = S.space;
  const [x, y] = target;
  const u = k(t, a, a + 0.6, 0, 1, S.ease.out);
  const iw = 380, ih = 260, ix = W - M.margin_x - iw, iy = M.margin_y;
  let insetEl = null;
  if (inset) {
    if (!inset.image || !inset.bbox) insetEl = <Missing S={S} what="footage-integrated inset image + bbox" x={ix} y={iy} w={iw} h={ih} />;
    else {
      const P = projCover(inset.bbox, {x: 0, y: 0, w: iw, h: ih});
      const [px, py] = inset.to ? P.f(inset.to) : [iw / 2, ih / 2];
      insetEl = (
        <div style={{position: 'absolute', left: ix, top: iy, width: iw, height: ih, overflow: 'hidden', border: `${S.stroke.line}px solid ${rgba(S.pal.text, 0.8)}`,
          boxShadow: S.depth ? S.shadow.panel : 'none', opacity: k(t, a + 0.3, a + 0.9)}}>
          <Img src={assetUrl(inset.image)} style={{position: 'absolute', left: P.x, top: P.y, width: P.w, height: P.h}} />
          <div style={{position: 'absolute', left: px - 8, top: py - 8, width: 16, height: 16, borderRadius: 8, background: S.pal.warm, boxShadow: `0 0 0 6px ${rgba(S.pal.warm, 0.3)}`}} />
        </div>);
    }
  }
  return (
    <Env S={S} dur={dur}>
      <svg width={W} height={H} style={{position: 'absolute'}}>
        <circle cx={x} cy={y} r={34 * u} fill="none" stroke={S.pal.text} strokeWidth={S.stroke.line} />
        <line x1={x} y1={y + 34} x2={x} y2={y + 34 + 150 * k(t, a + 0.3, a + 0.9, 0, 1, S.ease.out)} stroke={S.pal.text} strokeWidth={S.stroke.line} />
      </svg>
      <div style={{position: 'absolute', left: x - 300, top: y + 200, width: 600, textAlign: 'center'}}>
        <Txt S={S} r="head" at={a + 0.8} align="center" maxWidth={600} maxLines={2} style={{fontSize: S.px('head') * 0.55}}>{label}</Txt>
        {place && <Txt S={S} r="label" at={a + 1.0} align="center" color={S.pal.dim} maxWidth={600}>{place}</Txt>}
        {coords && <Txt S={S} r="caption" at={a + 1.2} align="center" color={S.pal.accent_text} style={{fontFamily: S.font.mono}}>{coordTxt(coords)}</Txt>}
      </div>
      {insetEl}
    </Env>
  );
};

// --- geographic-footprint: area-proportional circles (area ∝ value, radius ∝ sqrt(value)) on a real DEM/satellite map
//     with optional OSM coastline/district boundaries and optional footage-to-graphic transparent opening (introDur).
const GeographicFootprint = ({
  S, dur, at, image, bbox, coastGeojson, adminGeojson, name_key = 'name',
  title, scope, unit = 'người', note, source, locale = 'vi-VN',
  items = [], maxR = 76, introDur = 0, introLabel, introCoords, focusAt,
  legendValues = [],
}) => {
  const t = useT(), a = at[0] ?? 0;
  const coast = useJson(coastGeojson);
  const admin = useJson(adminGeojson);
  if (!image || !bbox) return <Env S={S} dur={dur}><Missing S={S} what="geographic-footprint image + bbox (assets/geo)" /></Env>;
  if ((coastGeojson && coast === null) || (adminGeojson && admin === null)) return null;

  const sec = S.pal.second || S.pal.warm || S.pal.accent;
  const accT = S.pal.accent_text || S.pal.accent;
  const sh = `0 2px 14px ${rgba(S.pal.bg, 0.95)}, 0 1px 4px rgba(0,0,0,0.92)`;

  // Place island cleanly on the right-center with true cos(lat) equirectangular aspect, leaving open left ocean for title & legend
  const mapBox = {x: 820, y: 46, w: 690, h: 988};
  const P = proj(bbox, mapBox);
  const maxVal = Math.max(...items.map((x) => Number(x.value) || 0), 1);

  // Footage-to-graphic transition: frames [0 .. introDur] show live footage underneath with locator reticle,
  // then map smoothly blooms in & pulls back slightly around focusAt (e.g. Colombo)
  const mapIn = introDur > 0 ? k(t, Math.max(0.1, introDur - 0.55), introDur + 0.25, 0, 1, S.ease.inout) : k(t, 0, 0.5, 0, 1, S.ease.out);
  const introOut = introDur > 0 ? 1 - k(t, Math.max(0.1, introDur - 0.45), introDur + 0.1, 0, 1, S.ease.inout) : 0;
  const introIn = introDur > 0 ? k(t, 0.1, 0.45, 0, 1, S.ease.out) : 0;
  const [fx, fy] = focusAt ? P.f(focusAt) : [P.x + P.w * 0.5, P.y + P.h * 0.5];
  const camScale = introDur > 0 ? 1 + 0.16 * (1 - mapIn) : 1;

  const pathOf = (g) => {
    if (!g) return '';
    const lineStr = (cs) => cs.map((c, i) => `${i ? 'L' : 'M'}${P.f(c).map((v) => v.toFixed(1)).join(',')}`).join('');
    if (g.type === 'LineString') return lineStr(g.coordinates);
    if (g.type === 'MultiLineString') return g.coordinates.map(lineStr).join(' ');
    if (g.type === 'Polygon') return g.coordinates.map((cs) => lineStr(cs) + 'Z').join(' ');
    if (g.type === 'MultiPolygon') return g.coordinates.flatMap((p) => p.map((cs) => lineStr(cs) + 'Z')).join(' ');
    return '';
  };

  const highlightNames = new Set(items.map((it) => it.adminName).filter(Boolean));
  const adminFeats = (admin && admin.features) ? admin.features.filter((f) => highlightNames.has(f.properties?.[name_key])) : [];
  const coastFeats = (coast && coast.features) ? coast.features : [];
  const fmt = (v) => Number(v).toLocaleString(locale);
  const legVals = legendValues.length ? legendValues : [maxVal, Math.round(maxVal * 0.25)];
  const legMaxR = maxR * 0.72;
  const legCx = 212, legBotY = 892;
  const [bW, bS, bE, bN] = bbox;
  const gridStep = (span) => (span <= 0.6 ? 0.2 : span <= 1.8 ? 0.5 : span <= 6 ? 1 : span <= 16 ? 2 : 5);
  const makeTicks = (lo, hi) => {
    const st = gridStep(Math.abs(hi - lo));
    const out = [];
    for (let v = Math.ceil((lo + st * 0.15) / st) * st; v <= hi - st * 0.1; v = Math.round((v + st) * 1000) / 1000) out.push(v);
    return out.slice(0, 6);
  };
  const lonTicks = makeTicks(bW, bE);
  const latTicks = makeTicks(bS, bN);
  const fmtLon = (v) => `${Math.abs(v)}${v >= 0 ? '°E' : '°W'}`;
  const fmtLat = (v) => `${Math.abs(v)}${v >= 0 ? '°N' : '°S'}`;

  return (
    <Env S={S} dur={dur}>
      {/* Optional opening aerial footage locator (transparent background so real Colombo footage plays live!) */}
      {introDur > 0 && introOut > 0.01 && (
        <AbsoluteFill style={{opacity: introIn * introOut}}>
          <AbsoluteFill style={{background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.45)} 0%, transparent 32%, transparent 72%, ${rgba(S.pal.bg, 0.58)} 100%)`}} />
          <svg width={W} height={H} style={{position: 'absolute'}}>
            <circle cx={W * 0.5} cy={H * 0.48} r={44} fill="none" stroke={S.pal.accent} strokeWidth={2.2} strokeDasharray="8 6" />
            <circle cx={W * 0.5} cy={H * 0.48} r={6} fill={S.pal.accent} />
            <line x1={W * 0.5 - 64} y1={H * 0.48} x2={W * 0.5 - 48} y2={H * 0.48} stroke={S.pal.text} strokeWidth={1.6} />
            <line x1={W * 0.5 + 48} y1={H * 0.48} x2={W * 0.5 + 64} y2={H * 0.48} stroke={S.pal.text} strokeWidth={1.6} />
          </svg>
          {introLabel && (
            <div style={{position: 'absolute', left: 120, bottom: 92}}>
              <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 42, color: S.pal.text, textShadow: sh}}>{introLabel}</div>
              {introCoords && <div style={{fontFamily: S.font.data, fontWeight: 600, fontSize: 24, color: accT, letterSpacing: '0.08em', textShadow: sh}}>{coordTxt(introCoords)}</div>}
            </div>
          )}
        </AbsoluteFill>
      )}

      {/* Map canvas (fades smoothly over footage at introDur -> becomes full cartographic plate) */}
      <AbsoluteFill style={{opacity: mapIn, background: S.pal.bg}}>
        {/* Subtle cartographic ocean vignette + coordinate graticule */}
        <AbsoluteFill style={{background: `radial-gradient(ellipse 64% 78% at 62% 50%, ${rgba(sec, 0.12)} 0%, ${rgba(S.pal.bg, 0)} 70%)`}} />

        <div style={{position: 'absolute', inset: 0, transform: `scale(${camScale})`, transformOrigin: `${fx}px ${fy}px`}}>
          {/* Real Copernicus DEM relief raster blended seamlessly into deep AD-A ocean (no hard box edges!) */}
          <div style={{
            position: 'absolute', left: P.x, top: P.y, width: P.w, height: P.h,
            WebkitMaskImage: 'radial-gradient(ellipse 48% 49% at 50% 50%, #000 72%, transparent 99%)',
            maskImage: 'radial-gradient(ellipse 48% 49% at 50% 50%, #000 72%, transparent 99%)',
          }}>
            <Img src={assetUrl(image)} style={{width: '100%', height: '100%', filter: 'contrast(1.12) brightness(1.06) sepia(0.14)'}} />
          </div>

          <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
            {/* Subtle cartographic lat/lon graticule dynamically derived from bbox */}
            {lonTicks.map((lon) => {
              const [gx] = P.f([lon, (bS + bN) * 0.5]);
              return <g key={`lon${lon}`} opacity={0.18}>
                <line x1={gx} y1={48} x2={gx} y2={1032} stroke={S.pal.text} strokeWidth={1} strokeDasharray="3 8" />
                <text x={gx + 6} y={76} fill={S.pal.dim} fontFamily={S.font.data} fontSize={18}>{fmtLon(lon)}</text>
              </g>;
            })}
            {latTicks.map((lat) => {
              const [, gy] = P.f([(bW + bE) * 0.5, lat]);
              return <g key={`lat${lat}`} opacity={0.18}>
                <line x1={760} y1={gy} x2={1760} y2={gy} stroke={S.pal.text} strokeWidth={1} strokeDasharray="3 8" />
                <text x={1756} y={gy - 6} textAnchor="end" fill={S.pal.dim} fontFamily={S.font.data} fontSize={18}>{fmtLat(lat)}</text>
              </g>;
            })}

            {/* Crisp OSM coastline outline */}
            {coastFeats.map((f, i) => (
              <path key={`c${i}`} d={pathOf(f.geometry)} fill="none" stroke={rgba(S.pal.text, 0.28)} strokeWidth={1.1} />
            ))}

            {/* Highlighted OSM district administrative boundaries */}
            {adminFeats.map((f, i) => {
              const nm = f.properties?.[name_key];
              const idxItem = items.findIndex((it) => it.adminName === nm);
              const cue = at[idxItem + 1] ?? (a + introDur + 0.4 + Math.max(0, idxItem) * 0.75);
              const u = k(t, cue, cue + 0.55, 0, 1, S.ease.out);
              const col = items[idxItem]?.accent ? S.pal.accent : sec;
              return (
                <path key={`a${i}`} d={pathOf(f.geometry)} fill="none" stroke={col} strokeWidth={1.6} opacity={0.55 * u} />
              );
            })}

            {/* Area-proportional circles (area ∝ value => r = maxR * sqrt(value / maxVal)) + clean leader lines */}
            {items.map((it, i) => {
              const cue = at[i + 1] ?? (a + introDur + 0.55 + i * 0.8);
              const u = k(t, cue, cue + 0.75, 0, 1, S.ease.out);
              const [cx, cy] = P.f(it.at);
              const r = maxR * Math.sqrt(Math.max(0, Number(it.value)) / maxVal);
              const col = it.accent ? S.pal.accent : sec;
              const side = it.side || (cx < P.x + P.w * 0.52 ? 'left' : 'right');
              const lx = it.labelX ?? (side === 'left' ? 680 : 1490);
              const ly = it.labelY ?? cy;
              const ex = side === 'left' ? cx - r - 6 : cx + r + 6;
              return (
                <g key={i} opacity={u > 0.01 ? 1 : 0}>
                  {/* Outer halo ring + proportional filled disk */}
                  <circle cx={cx} cy={cy} r={r * u} fill={rgba(col, it.accent ? 0.36 : 0.30)} stroke={col} strokeWidth={2.6} />
                  <circle cx={cx} cy={cy} r={r * u + 7} fill="none" stroke={col} strokeWidth={1.2} strokeDasharray="4 4" opacity={0.55 * u} />
                  <circle cx={cx} cy={cy} r={4.5} fill={S.pal.text} stroke={S.pal.bg} strokeWidth={1.8} opacity={u} />
                  {/* Elbow leader cleanly into open ocean */}
                  <polyline
                    points={`${ex},${cy} ${side === 'left' ? lx + 24 : lx - 24},${ly} ${lx},${ly}`}
                    fill="none" stroke={col} strokeWidth={1.8} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - u}
                  />
                </g>
              );
            })}

            {/* Proportional-area scale legend (nested circles, bottom-left) */}
            <g opacity={k(t, a + introDur + 0.5, a + introDur + 1.1, 0, 1, S.ease.out)}>
              {legVals.map((lv, li) => {
                const lr = legMaxR * Math.sqrt(lv / maxVal);
                const cy = legBotY - lr;
                return (
                  <g key={li}>
                    <circle cx={legCx} cy={cy} r={lr} fill="none" stroke={rgba(S.pal.text, li === 0 ? 0.65 : 0.45)} strokeWidth={1.6} strokeDasharray={li === 0 ? undefined : '4 3'} />
                    <line x1={legCx} y1={cy - lr} x2={legCx + legMaxR + 26} y2={cy - lr} stroke={rgba(S.pal.text, 0.4)} strokeWidth={1.2} />
                    <text x={legCx + legMaxR + 34} y={cy - lr + 7} fill={S.pal.text} fontFamily={S.font.data} fontWeight={600} fontSize={22}>
                      {fmt(lv)}
                    </text>
                  </g>
                );
              })}
              <text x={120} y={legBotY + 34} fill={S.pal.dim} fontFamily={S.font.editorial} fontStyle="italic" fontSize={21}>
                {note || 'Diện tích hình tròn tỷ lệ thuận với dân số huyện'}
              </text>
            </g>
          </svg>
        </div>

        {/* Bare editorial header (top-left, open ocean) */}
        <div style={{position: 'absolute', left: 120, top: 76, width: 640}}>
          {scope && (
            <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8}}>
              <KickerRule S={S} />
              <Txt S={S} r="label" at={a + introDur} color={accT} maxWidth={610} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
            </div>
          )}
          {title && (
            <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 46, color: S.pal.text, lineHeight: 1.15,
              opacity: k(t, a + introDur + 0.1, a + introDur + 0.65, 0, 1, S.ease.out), textShadow: sh}}>
              {title}
            </div>
          )}
        </div>

        {/* District data callout labels positioned cleanly in open ocean (never overlapping map or circles) */}
        {items.map((it, i) => {
          const cue = at[i + 1] ?? (a + introDur + 0.55 + i * 0.8);
          const u = k(t, cue + 0.25, cue + 0.75, 0, 1, S.ease.out);
          const [cx, cy] = P.f(it.at);
          const side = it.side || (cx < P.x + P.w * 0.52 ? 'left' : 'right');
          const lx = it.labelX ?? (side === 'left' ? 680 : 1490);
          const ly = it.labelY ?? cy;
          const col = it.accent ? S.pal.accent : sec;
          const boxW = 350;
          const left = side === 'left' ? lx - boxW - 14 : lx + 14;
          return (
            <div key={i} style={{position: 'absolute', left, top: ly - 44, width: boxW, opacity: u,
              transform: `translateY(${(1 - u) * 10}px)`, textAlign: side === 'left' ? 'right' : 'left'}}>
              <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 30, color: S.pal.text, lineHeight: 1.15, textShadow: sh, whiteSpace: 'nowrap'}}>
                {it.label}
              </div>
              <div style={{fontFamily: S.font.data, fontWeight: 700, fontSize: it.accent ? 44 : 38, color: col, fontVariantNumeric: 'tabular-nums',
                lineHeight: 1.08, marginTop: 2, textShadow: sh, whiteSpace: 'nowrap'}}>
                {`${fmt(it.value)} ${unit}`}
              </div>
              {it.sub && (
                <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: 21, color: S.pal.dim, marginTop: 4, textShadow: sh, whiteSpace: 'nowrap'}}>
                  {it.sub}
                </div>
              )}
            </div>
          );
        })}

        {/* Mandatory map & data source attribution (bottom-right, strictly inside 5% safe zone) */}
        {source && (
          <div style={{position: 'absolute', right: 120, bottom: 60, maxWidth: 1020, textAlign: 'right',
            opacity: k(t, a + introDur + 0.4, a + introDur + 0.9, 0, 1, S.ease.out),
            fontFamily: S.font.body, fontSize: 20, color: rgba(S.pal.text, 0.72), textShadow: sh}}>
            {source}
          </div>
        )}
      </AbsoluteFill>
    </Env>
  );
};

// --- orographic-process (P1 Scientific Process): footage-to-graphic match-cut from real misty slope into a REAL
//     Copernicus DEM swath profile filled with real DEM hillshade/relief texture, showing TRUE matter-based causality:
//     ~160 deterministic moisture particles stream from sea -> bunch/lift on SW slope -> cool & SWELL into coalesced
//     living clouds right at the lift zone (NO clip-art cloud!) -> rain falls from cloud underside & wets SW slope ->
//     ~75% rained out so only ~25% sparse warm dry amber particles cross crest & descend NE leeward flank.
const OrographicProcess = ({
  S, dur, at, scope, title, source, introDur = 3.1, introLabel,
  dem = {}, stages = [], legend = [],
  terrainImage, skyImage, spatialLabels, particleField = false,
  leftSeaLabel = 'Ấn Độ Dương (Tây Nam)', rightSeaLabel = 'Vịnh Bengal (Đông Bắc)', peakPrefix = 'Đỉnh mặt cắt',
}) => {
  const t = useT(), a = at[0] ?? 0;
  const cl = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const lerpHex = (c1, c2, u) => {
    const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    const A = p(c1), B = p(c2), f = cl(u);
    return '#' + A.map((x, i) => Math.round(x + (B[i] - x) * f).toString(16).padStart(2, '0')).join('');
  };

  const sec = S.pal.second || S.pal.warm || S.pal.accent;   // moist air & windward rain (#5FA39A)
  const dryCol = S.pal.accent;                              // warm dry descending leeward air (#D9822B)
  const accT = S.pal.accent_text || S.pal.accent;
  const landCol = S.pal.land || '#5C4A32';
  const sh = `0 2px 14px ${rgba(S.pal.bg, 0.95)}, 0 1px 4px rgba(0,0,0,0.92)`;

  const samples = dem.samples || [];
  const distKm = dem.dist_km || 248.5;
  const exag = dem.exaggeration || (particleField ? 15 : 25);
  const peakM = dem.peak_m || 2177.9;
  const peakFrac = dem.peak_frac || 0.4724;

  // Profile geometry: x0=196..x1=1784 (1588px = 248.5km -> 0.006390 px/m), ySea=852 (v2) or 868 (v1)
  const x0 = 196, x1 = 1784, spanW = x1 - x0, ySea = particleField ? 852 : 868;
  const pxPerMeterH = spanW / (distKm * 1000);
  const pxPerMeterV = pxPerMeterH * exag;
  const yOfM = (m) => ySea - m * pxPerMeterV;
  const xOfF = (f) => x0 + f * spanW;

  const elevAt = (f) => {
    if (!samples.length) return 0;
    const idx = cl(f, 0, 1) * (samples.length - 1);
    const i0 = Math.floor(idx), i1 = Math.min(samples.length - 1, i0 + 1), fr = idx - i0;
    return samples[i0][1] + (samples[i1][1] - samples[i0][1]) * fr;
  };

  const ptsTerrain = samples.map(([f, m]) => [xOfF(f), yOfM(m)]);
  const ridgeD = ptsTerrain.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  const fillD = ptsTerrain.length ? `${ridgeD} L${x1},${ySea} L${x0},${ySea} Z` : '';
  const peakX = xOfF(peakFrac), peakY = yOfM(peakM);

  // Smooth CSS polygon clipPath for pixel-exact Remotion <Img> DEM hillshade relief fill (ZERO ghost lines below 0 m!)
  const clipPolyCss = ptsTerrain.length
    ? `polygon(${ptsTerrain.map((p) => `${(p[0] / W * 100).toFixed(2)}% ${(p[1] / H * 100).toFixed(2)}%`).join(', ')}, ${(x1 / W * 100).toFixed(2)}% ${(ySea / H * 100).toFixed(2)}%, ${(x0 / W * 100).toFixed(2)}% ${(ySea / H * 100).toFixed(2)}%)`
    : 'none';

  // Footage-to-graphic match-cut timings (NO black fade!)
  const introIn = k(t, 0.1, 0.55, 0, 1, S.ease.out);
  const introOut = 1 - k(t, introDur - 0.45, introDur + 0.25, 0, 1, S.ease.inout);
  const diagIn = k(t, introDur - 0.45, introDur + 0.35, 0, 1, S.ease.inout);
  const terrainRise = k(t, introDur - 0.25, introDur + 0.65, 0, 1, S.ease.out);

  // 4 Causal Stage progress curves
  const s1 = k(t, at[1] ?? 3.3, (at[1] ?? 3.3) + 1.8, 0, 1, S.ease.inout);
  const s2 = k(t, at[2] ?? 5.1, (at[2] ?? 5.1) + 2.1, 0, 1, S.ease.inout);
  const s3 = k(t, at[3] ?? 7.2, (at[3] ?? 7.2) + 1.9, 0, 1, S.ease.inout);
  const s4 = k(t, at[4] ?? 9.2, (at[4] ?? 9.2) + 2.0, 0, 1, S.ease.inout);

  const smoothElev = (f) => {
    let sum = 0, wsum = 0;
    for (let j = -6; j <= 6; j++) {
      const w = Math.exp(-(j * j) / 10);
      sum += elevAt(cl(f + j * 0.012, 0, 1)) * w;
      wsum += w;
    }
    return sum / wsum;
  };

  // =========================================================================
  // V2 MATTER-BASED CAUSALITY MODE (T011): ~160 deterministic particles,
  // living particle-coalesced clouds, real DEM relief texture, minimal labels
  // =========================================================================
  if (particleField) {
    // Causal propagation front across SW -> crest -> NE
    const maxAirFrac = cl(0.06 + s1 * (peakFrac - 0.01) + s2 * 0.05 + s4 * (1.0 - peakFrac - 0.04), 0, 1.02);

    // Build ~220 deterministic moisture particles: each particle's position, altitude, condensation & cloud-puff size
    const N_PARTICLES = 220;
    const vaporPuffsBack = [];
    const vaporPuffsFront = [];
    const crispDots = [];
    const crestLiftCurve = (f) => Math.exp(-Math.pow((f - (peakFrac - 0.055)) / 0.14, 2));

    for (let i = 0; i < N_PARTICLES; i++) {
      const lane = ((i * 0.6180339887) % 1.0); // quasi-random even vertical distribution [0..1]
      const jitter = Math.sin(i * 12.9898) * 0.5;
      const spd = 0.068 + ((i * 7) % 13) * 0.0013;
      const rawF = ((t * spd + i / N_PARTICLES + ((i * 3) % 7) * 0.011) % 1.02) - 0.01;
      if (rawF < 0.0 || rawF > maxAirFrac) continue;

      const survives = (i % 4 === 0); // 75% precipitate out on windward slope; only 25% cross crest!
      let lifeOp = 1.0;
      if (!survives && rawF > peakFrac - 0.03) {
        lifeOp = cl(1.0 - (rawF - (peakFrac - 0.03)) / 0.08, 0, 1);
        if (lifeOp <= 0.02) continue;
      }

      const eLocal = smoothElev(rawF);
      const isClimb = rawF >= 0.20 && rawF <= peakFrac + 0.03;
      const isLee = rawF > peakFrac + 0.01;
      const bunchFactor = isClimb ? (0.56 + 0.44 * (1 - cl((rawF - 0.22) / 0.22))) : 0.92;
      // On windward side: lift & bunch up SW slope. Past peak: hug & cascade DOWN the leeward NE flank, then disperse gently!
      let baseClear;
      if (isLee) {
        const leeDown = cl((rawF - peakFrac) / 0.16, 0, 1);        // 0..1 descending steep leeward mountain flank
        const plainSpread = cl((rawF - (peakFrac + 0.18)) / 0.28, 0, 1); // 0..1 fanning softly across dry eastern plain
        const leeBand = 42 + 64 * plainSpread;
        baseClear = 15 + 10 * plainSpread + lane * leeBand + jitter * (5 + 9 * plainSpread);
        // Subtle extra downward hug along the steepest leeward descent
        baseClear -= 8 * Math.sin(leeDown * Math.PI) * (1 - lane * 0.5);
      } else {
        baseClear = 26 + lane * (132 * bunchFactor) + jitter * 12;
      }
      // Convective vertical buoyancy where condensation lifts vapor into a wide billowing orographic cloud bank
      const inCondZone = cl((rawF - 0.24) / 0.11, 0, 1) * cl((peakFrac + 0.055 - rawF) / 0.075, 0, 1);
      const condStrength = s2 * inCondZone * cl((eLocal - 360) / 920, 0.22, 1.0);
      const buoyancy = condStrength * (24 + lane * 98) * (0.65 + 0.35 * crestLiftCurve(rawF));
      const x = xOfF(rawF) + Math.sin(t * 0.9 + i * 1.7) * (3 + 8 * condStrength);
      const yBase = isLee
        ? Math.min(ySea - 14 - lane * 26, yOfM(eLocal) - baseClear)
        : Math.min(ySea - 18 - lane * 86, yOfM(eLocal) - baseClear);
      const y = yBase - buoyancy + Math.cos(t * 0.8 + i * 2.3) * (2.2 + 5 * condStrength);

      const coolU = cl((rawF - 0.16) / (peakFrac - 0.16), 0, 1);
      const dryU = cl((rawF - peakFrac) / 0.16, 0, 1);
      const plainFade = isLee ? (1.0 - 0.42 * cl((rawF - (peakFrac + 0.24)) / 0.28, 0, 1)) : 1.0;
      const edgeOp = cl(rawF / 0.04, 0, 1) * cl((1.0 - rawF) / 0.05, 0, 1) * lifeOp * plainFade;

      // 1) WHEN CONDENSING: THIS EXACT PARTICLE SWELLS INTO AN ELLIPTICAL VAPOR BILLOW;
      //    inside <g filter="url(#p1CloudMerge)"> 90+ overlapping puffs fuse into ONE seamless living cloud bank!
      if (condStrength > 0.06) {
        const puffRx = (18 + condStrength * (44 + (i % 5) * 8 + 8 * s3)) * 1.38;
        const puffRy = (14 + condStrength * (30 + (i % 4) * 6 + 6 * s3)) * 0.88;
        const isLowerBelly = lane < 0.44;
        const fillCol = isLowerBelly && s3 > 0.25 ? lerpHex(S.pal.bg, sec, 0.62) : (lane > 0.58 ? S.pal.text : lerpHex(S.pal.text, sec, 0.34));
        const puffOp = edgeOp * cl(condStrength * 0.72, 0, 0.38) * (0.82 + 0.18 * s3);
        const el = <ellipse key={`p${i}`} cx={x.toFixed(1)} cy={y.toFixed(1)} rx={puffRx.toFixed(1)} ry={puffRy.toFixed(1)} fill={fillCol} opacity={puffOp.toFixed(3)} />;
        if (isLowerBelly) vaporPuffsBack.push(el);
        else vaporPuffsFront.push(el);
      }

      // 2) Crisp core moisture / dry air particle
      const dotCol = isLee
        ? lerpHex(S.pal.text, dryCol, 0.35 + 0.65 * dryU)
        : lerpHex(sec, S.pal.text, 0.68 * coolU * (0.35 + 0.65 * s2));
      const dotR = isLee ? (3.4 + (i % 3) * 0.5) : (4.3 - lane * 1.0) * (1 - 0.35 * condStrength);
      const dotOp = edgeOp * (isLee ? 0.90 : (0.88 - 0.55 * condStrength));
      if (dotOp > 0.04) {
        crispDots.push(
          <circle key={`d${i}`} cx={x.toFixed(1)} cy={y.toFixed(1)} r={dotR.toFixed(1)} fill={dotCol} opacity={dotOp.toFixed(3)} />
        );
      }
    }

    // Windward rain curtains falling STRICTLY from the coalesced particle-cloud underside onto the SW slope
    const rainCols = [0.285, 0.31, 0.335, 0.36, 0.385, 0.41, 0.435, 0.458];
    const spLabels = spatialLabels || [
      {text: 'Bị ép lên', x: 525, y: 745, align: 'right', col: sec, u: s1},
      {text: 'Lạnh đi · ngưng tụ', x: 790, y: 405, align: 'center', col: S.pal.text, u: s2},
      {text: 'Mưa sườn đón gió', x: 645, y: 632, align: 'right', col: sec, u: s3},
      {text: 'Khô sườn khuất gió', x: 1365, y: 635, align: 'left', col: dryCol, u: s4},
    ];

    return (
      <Env S={S} dur={dur}>
        {/* PHASE 0 (0..3.1s): Live nuw_010 misty tea hills with physical moisture particle field streaming up real slope! */}
        {introOut > 0.01 && (
          <AbsoluteFill style={{opacity: introIn * introOut}}>
            <AbsoluteFill style={{background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.56)} 0%, transparent 26%, transparent 74%, ${rgba(S.pal.bg, 0.58)} 100%)`}} />
            <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
              <defs>
                <radialGradient id="p1IntroPuff" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor={S.pal.text} stopOpacity="0.65" />
                  <stop offset="55%" stopColor={sec} stopOpacity="0.32" />
                  <stop offset="100%" stopColor={sec} stopOpacity="0" />
                </radialGradient>
              </defs>
              {Array.from({length: 84}).map((_, i) => {
                const lane = (i * 0.6180339887) % 1.0;
                const u = ((t * 0.24 + i / 84) % 1.0);
                // Sweep organically from bottom-left green tea slopes upward-right into real hillside fog!
                const x = 140 + u * 1620;
                const slopeY = 930 - Math.pow(u, 0.88) * 510 + Math.sin(u * 4.5 + i) * 14;
                const y = slopeY + (lane - 0.5) * (170 * (1 - 0.32 * u));
                const mistGrow = cl((u - 0.45) / 0.45, 0, 1);
                const op = cl(u / 0.12, 0, 1) * cl((1 - u) / 0.14, 0, 1) * 0.78;
                return (
                  <g key={i} opacity={op}>
                    {mistGrow > 0.08 && <circle cx={x} cy={y} r={10 + mistGrow * 26} fill="url(#p1IntroPuff)" opacity={0.48 * mistGrow} />}
                    <circle cx={x} cy={y} r={3.6 - 1.0 * mistGrow} fill={lerpHex(sec, S.pal.text, 0.25 + 0.65 * mistGrow)} />
                  </g>
                );
              })}
            </svg>
            <div style={{position: 'absolute', left: 120, top: 62, width: 1240}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
                <KickerRule S={S} />
                <Txt S={S} r="label" at={0.12} color={accT} maxWidth={1180} maxLines={1} style={{textShadow: sh}}>{scope || 'Cơ chế khoa học · Mưa địa hình'}</Txt>
              </div>
              <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 44, color: S.pal.text, textShadow: sh, opacity: k(t, 0.18, 0.75)}}>
                {introLabel || 'Không khí ẩm leo sườn núi và ngưng tụ thành mây'}
              </div>
            </div>
          </AbsoluteFill>
        )}

        {/* PHASE 1..4 (3.1..13.0s): Match-cut into warm atmospheric mist + REAL Copernicus DEM 10km swath (x15) */}
        {diagIn > 0.005 && (
          <AbsoluteFill style={{opacity: diagIn}}>
            {/* Warm atmospheric sky mist plate (from nuw_010 — NEVER plain black!) */}
            {skyImage && (
              <AbsoluteFill>
                <Img src={assetUrl(skyImage)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
              </AbsoluteFill>
            )}
            {/* Subtle wet-cool windward vs warm-dry leeward atmospheric horizon grading */}
            <AbsoluteFill style={{
              background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.56)} 0%, ${rgba(S.pal.bg, 0.12)} 28%, transparent 62%, ${rgba(S.pal.bg, 0.72)} 100%), radial-gradient(ellipse 46% 52% at 34% 46%, ${rgba(sec, 0.18 * Math.max(s1, s2))} 0%, transparent 72%), radial-gradient(ellipse 46% 52% at 76% 56%, ${rgba(dryCol, 0.20 * s4)} 0%, transparent 72%)`
            }} />

            {/* REAL Copernicus DEM shaded relief & hillshade texture clipped EXACTLY to the 10 km swath curve (0 m floor!) */}
            <div style={{
              position: 'absolute', inset: 0,
              clipPath: clipPolyCss,
              transform: `translateY(${((1 - terrainRise) * 60).toFixed(1)}px)`,
              opacity: terrainRise,
            }}>
              {terrainImage ? (
                <Img src={assetUrl(terrainImage)} style={{
                  position: 'absolute', left: x0, top: peakY - 24, width: spanW, height: ySea - peakY + 42,
                  objectFit: 'cover', filter: 'contrast(1.12) brightness(0.95)',
                }} />
              ) : (
                <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, ${landCol}, ${S.pal.bg})`}} />
              )}
              {/* Natural geological vertical earth-depth shading above 0 m */}
              <div style={{
                position: 'absolute', left: x0, top: peakY, width: spanW, height: ySea - peakY,
                background: `linear-gradient(180deg, rgba(242,232,213,0.10) 0%, rgba(21,17,12,0.18) 55%, rgba(21,17,12,0.68) 100%)`,
              }} />
              {/* Windward SW slope visibly darkens & hydrates ONLY as Stage 3 rain hits it! */}
              {s3 > 0.02 && (
                <div style={{
                  position: 'absolute', left: x0, top: peakY - 12, width: peakX - x0 + 22, height: ySea - peakY + 24,
                  opacity: s3 * 0.62,
                  background: `linear-gradient(90deg, transparent 14%, ${rgba(sec, 0.45)} 56%, rgba(16,44,40,0.58) 92%, transparent 100%)`,
                }} />
              )}
            </div>

            {/* Main SVG: Elevation scale + Swath ridge crest + Matter particles + Coalesced particle clouds + Rain */}
            <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
              <defs>
                <radialGradient id="p1PuffTop" cx="42%" cy="34%" r="60%">
                  <stop offset="0%" stopColor={S.pal.text} stopOpacity="0.92" />
                  <stop offset="48%" stopColor={lerpHex(S.pal.text, sec, 0.22)} stopOpacity="0.54" />
                  <stop offset="100%" stopColor={sec} stopOpacity="0" />
                </radialGradient>
                <radialGradient id="p1PuffMid" cx="46%" cy="42%" r="58%">
                  <stop offset="0%" stopColor={lerpHex(S.pal.text, sec, 0.28)} stopOpacity="0.78" />
                  <stop offset="52%" stopColor={lerpHex(S.pal.bg, sec, 0.62)} stopOpacity="0.42" />
                  <stop offset="100%" stopColor={sec} stopOpacity="0" />
                </radialGradient>
                <radialGradient id="p1PuffRain" cx="50%" cy="46%" r="58%">
                  <stop offset="0%" stopColor={lerpHex(S.pal.bg, sec, 0.68)} stopOpacity="0.84" />
                  <stop offset="56%" stopColor={lerpHex(S.pal.bg, sec, 0.36)} stopOpacity="0.46" />
                  <stop offset="100%" stopColor={S.pal.bg} stopOpacity="0" />
                </radialGradient>
                <filter id="p1CloudMerge" x="-15%" y="-15%" width="130%" height="130%">
                  <feGaussianBlur stdDeviation="16" />
                </filter>
                <filter id="p1Sh2" x="-20%" y="-20%" width="140%" height="140%">
                  <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor={S.pal.bg} floodOpacity="0.92" />
                </filter>
              </defs>

              {/* Subtle elevation reference grid (0 m, 1.000 m, 2.000 m — strictly inside 5% safe zone!) */}
              {[0, 1000, 2000].map((m) => {
                const yy = yOfM(m);
                return (
                  <g key={m} opacity={m === 0 ? 0.52 : 0.28}>
                    <line x1={x0} y1={yy} x2={x1} y2={yy} stroke={S.pal.text} strokeWidth={m === 0 ? 1.5 : 1} strokeDasharray={m === 0 ? undefined : '4 10'} />
                    <text x={x0 - 14} y={yy + 6} textAnchor="end" fill={S.pal.text} fontFamily={S.font.data} fontWeight={600} fontSize={19} style={{filter: 'url(#p1Sh2)'}}>
                      {m === 0 ? '0 m' : `${m.toLocaleString('vi-VN')} m`}
                    </text>
                  </g>
                );
              })}

              {/* Sea level bands strictly at SW & NE coasts (NO ghost lines below 0 m!) */}
              <rect x={x0} y={ySea} width={165} height={16} fill={rgba(sec, 0.38)} />
              <rect x={x1 - 130} y={ySea} width={130} height={16} fill={rgba(sec, 0.24)} />
              <text x={x0 + 8} y={ySea + 42} fill={sec} fontFamily={S.font.body} fontWeight={600} fontSize={21} style={{filter: 'url(#p1Sh2)'}}>{leftSeaLabel}</text>
              <text x={x1 - 8} y={ySea + 42} textAnchor="end" fill={S.pal.dim} fontFamily={S.font.body} fontWeight={600} fontSize={21} style={{filter: 'url(#p1Sh2)'}}>{rightSeaLabel}</text>

              {/* Crisp swath DEM ridge crest (rises smoothly with terrainRise) */}
              <g transform={`translate(0 ${((1 - terrainRise) * 60).toFixed(1)})`} opacity={terrainRise}>
                <path d={ridgeD} fill="none" stroke={rgba(S.pal.text, 0.88)} strokeWidth={2.4} style={{filter: 'url(#p1Sh2)'}} />
                {/* Peak pin from real swath DEM (explicitly labeled as cross-section peak, never highest summit of island) */}
                <g opacity={k(t, introDur + 0.4, introDur + 1.0)}>
                  <line x1={peakX} y1={peakY} x2={peakX} y2={peakY - 22} stroke={accT} strokeWidth={1.6} />
                  <circle cx={peakX} cy={peakY} r={4.5} fill={accT} stroke={S.pal.bg} strokeWidth={1.5} />
                  <text x={peakX + 10} y={peakY - 8} fill={S.pal.text} fontFamily={S.font.data} fontWeight={700} fontSize={20} style={{filter: 'url(#p1Sh2)'}}>
                    {`${peakPrefix} · ${Math.round(peakM).toLocaleString('vi-VN')} m`}
                  </text>
                </g>
              </g>

              {/* Whisper-faint hairline flow wave cue ONLY (hugs leeward descent past crest!) */}
              {s1 > 0.05 && [0, 1].map((li) => {
                const pts = [];
                for (let j = 0; j <= 52; j++) {
                  const f = (j / 52) * cl(maxAirFrac, 0, 0.98);
                  const e = smoothElev(f);
                  const leeU = cl((f - peakFrac) / 0.12, 0, 1);
                  const spreadU = cl((f - (peakFrac + 0.18)) / 0.28, 0, 1);
                  const clr = (58 + li * 52) * (1 - leeU) + (24 + li * (28 + 30 * spreadU)) * leeU;
                  const yy = Math.min(ySea - 22 - li * 28, yOfM(e) - clr);
                  pts.push(`${j ? 'L' : 'M'}${xOfF(f).toFixed(1)},${yy.toFixed(1)}`);
                }
                return (
                  <path key={li} d={pts.join(' ')} fill="none" stroke={rgba(S.pal.text, 0.15)} strokeWidth={1.2}
                    strokeDasharray="6 14" strokeDashoffset={-t * 44} />
                );
              })}

              {/* STAGE 3: Slanted windward rain curtains falling STRICTLY from the underside of the coalesced particle cloud */}
              {s3 > 0.02 && (
                <g opacity={s3}>
                  {rainCols.map((rf, ri) => {
                    const rxTop = xOfF(rf);
                    const yGround = yOfM(elevAt(rf));
                    const yCloudBot = Math.min(yGround - 55, peakY - 46 + Math.abs(rf - 0.39) * 190);
                    const fallH = Math.max(24, yGround - yCloudBot);
                    const colU = cl((s3 - ri * 0.05) / 0.55, 0, 1);
                    return colU > 0.01 ? (
                      <g key={ri}>
                        {[0, 1, 2, 3, 4, 5].map((drop) => {
                          const phase = ((t * 1.55 + ri * 0.19 + drop * 0.167) % 1);
                          const y1 = yCloudBot + phase * fallH * colU;
                          const y2 = Math.min(yGround, y1 + 32);
                          const x1d = rxTop + (y1 - yCloudBot) * 0.16;
                          const x2d = rxTop + (y2 - yCloudBot) * 0.16;
                          return (
                            <line key={drop} x1={x1d} y1={y1} x2={x2d} y2={y2}
                              stroke={drop % 2 === 0 ? sec : S.pal.text} strokeWidth={drop % 2 === 0 ? 2.2 : 1.5}
                              strokeLinecap="round" opacity={0.86 * Math.sin(phase * Math.PI)} />
                          );
                        })}
                      </g>
                    ) : null;
                  })}
                </g>
              )}

              {/* STAGE 1 -> 2 -> 4: LIVING PARTICLE FIELD & PARTICLE-COALESCED CLOUDS (fused seamlessly via p1CloudMerge!) */}
              <g filter="url(#p1CloudMerge)">{vaporPuffsBack}</g>
              <g>{crispDots}</g>
              <g filter="url(#p1CloudMerge)">{vaporPuffsFront}</g>
            </svg>

            {/* Minimal 1-line Header (top-left — ZERO 4-card header row!) */}
            <div style={{position: 'absolute', left: 120, top: 62, width: 1320}}>
              {scope && (
                <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
                  <KickerRule S={S} />
                  <Txt S={S} r="label" at={introDur} color={accT} maxWidth={1260} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
                </div>
              )}
              {title && (
                <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 46, color: S.pal.text, lineHeight: 1.12,
                  opacity: k(t, introDur + 0.1, introDur + 0.65), textShadow: sh, whiteSpace: 'nowrap'}}>
                  {title}
                </div>
              )}
            </div>

            {/* 4 Ultra-short Spatial Labels (2-4 words each) placed RIGHT at the event on the terrain (bare typography, zero sticky boxes!) */}
            {spLabels.map((lb, li) => {
              const prog = lb.u != null ? lb.u : [s1, s2, s3, s4][li];
              const lu = cl((prog - 0.18) / 0.55, 0, 1);
              if (lu <= 0.01) return null;
              const col = lb.col || (li === 3 ? dryCol : (li === 1 ? S.pal.text : sec));
              const align = lb.align || 'center';
              const boxW = 320;
              const left = align === 'right' ? lb.x - boxW : align === 'left' ? lb.x : lb.x - boxW / 2;
              return (
                <div key={li} style={{
                  position: 'absolute', left, top: lb.y, width: boxW, textAlign: align,
                  opacity: lu, transform: `translateY(${((1 - lu) * 8).toFixed(1)}px)`,
                }}>
                  <div style={{display: 'inline-flex', alignItems: 'center', gap: 9}}>
                    <span style={{width: 8, height: 8, borderRadius: 4, background: col, flexShrink: 0, boxShadow: `0 0 8px ${rgba(S.pal.bg, 0.9)}`}} />
                    <span style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 27, color: col, textShadow: `${sh}, 0 0 22px ${rgba(S.pal.bg, 0.95)}`, whiteSpace: 'nowrap'}}>
                      {lb.text}
                    </span>
                  </div>
                </div>
              );
            })}

            {/* Minimal bottom-left particle key + bottom-right DEM swath & x15 caption */}
            <div style={{position: 'absolute', left: 120, bottom: 54, display: 'flex', alignItems: 'center', gap: 22, opacity: k(t, introDur + 0.6, introDur + 1.1)}}>
              {(legend.length ? legend : [
                {color: sec, text: 'Hạt khí ẩm · mưa'},
                {color: S.pal.text, text: 'Hạt ngưng tụ thành mây'},
                {color: dryCol, text: 'Khí khô vượt đỉnh'},
              ]).map((it, i) => (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 8}}>
                  <div style={{width: 11, height: 11, borderRadius: 6, background: it.color}} />
                  <span style={{fontFamily: S.font.body, fontWeight: 500, fontSize: 19, color: S.pal.text, textShadow: sh}}>{it.text}</span>
                </div>
              ))}
            </div>
            {source && (
              <div style={{position: 'absolute', right: 120, bottom: 54, maxWidth: 1020, textAlign: 'right',
                opacity: k(t, introDur + 0.6, introDur + 1.1), fontFamily: S.font.body, fontSize: 19, color: rgba(S.pal.text, 0.78), textShadow: sh}}>
                {source}
              </div>
            )}
          </AbsoluteFill>
        )}
      </Env>
    );
  }

  // Legacy v1 path preserved below for backwards compatibility
  const activeStep = s4 > 0.12 ? 3 : s3 > 0.12 ? 2 : s2 > 0.12 ? 1 : 0;
  const flowPos = (f, lane) => {
    const x = xOfF(f);
    const eSmooth = smoothElev(f);
    const clearance = (52 + lane * 42) + 26 * Math.exp(-Math.pow((f - peakFrac) / 0.14, 2));
    const y = Math.min(ySea - 42 - lane * 36, yOfM(eSmooth) - clearance);
    return [x, y];
  };
  const maxAirFrac = s1 * (peakFrac * 0.92) + s2 * (peakFrac * 0.14) + s4 * (1.0 - peakFrac * 1.06);
  const cloudPuffs = [
    {cx: peakX - 245, cy: peakY - 46, rx: 84, ry: 44, delay: 0.0},
    {cx: peakX - 175, cy: peakY - 78, rx: 108, ry: 54, delay: 0.12},
    {cx: peakX - 92,  cy: peakY - 96, rx: 124, ry: 62, delay: 0.24},
    {cx: peakX - 18,  cy: peakY - 82, rx: 105, ry: 52, delay: 0.36},
    {cx: peakX - 140, cy: peakY - 42, rx: 118, ry: 42, delay: 0.18},
    {cx: peakX - 58,  cy: peakY - 48, rx: 98,  ry: 40, delay: 0.30},
  ];
  const rainCols = [0.27, 0.30, 0.33, 0.36, 0.39, 0.415, 0.44];
  const defaultStages = stages.length ? stages : [
    {num: '01', title: 'Ép nâng khí ẩm', text: 'Gió mùa Tây Nam mang hơi ẩm gặp sườn núi bị đẩy lên cao'},
    {num: '02', title: 'Lạnh đi & ngưng tụ', text: 'Lên cao nhiệt độ giảm, hơi nước ngưng tụ thành mây dày'},
    {num: '03', title: 'Mưa sườn đón gió', text: 'Mây đủ nặng trút mưa dọc sườn Tây Nam'},
    {num: '04', title: 'Sườn khuất gió khô', text: 'Khí đã mất ẩm vượt đỉnh, đổ xuống sườn Đông Bắc khô hơn'},
  ];

  return (
    <Env S={S} dur={dur}>
      {/* Phase 0 (0..2.8s): Live nuw_010 misty tea hills with lifting airflow streamlines anchored to real rising mist! */}
      {introOut > 0.01 && (
        <AbsoluteFill style={{opacity: introIn * introOut}}>
          <AbsoluteFill style={{background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.52)} 0%, transparent 28%, transparent 72%, ${rgba(S.pal.bg, 0.62)} 100%)`}} />
          <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
            {[0, 1, 2].map((li) => {
              const yOff = li * 52;
              const d = `M 240,${890 + yOff} C 560,${820 + yOff} 860,${690 + yOff} 1160,${520 + yOff} C 1340,${425 + yOff} 1520,${390 + yOff} 1680,${375 + yOff}`;
              const uLine = k(t, 0.25 + li * 0.2, 1.9 + li * 0.2, 0, 1, S.ease.inout);
              return (
                <g key={li}>
                  <path d={d} fill="none" stroke={sec} strokeWidth={3.2 - li * 0.5} opacity={0.68 * uLine}
                    strokeDasharray="16 12" strokeDashoffset={-t * 140} />
                  <path d={d} fill="none" stroke={S.pal.text} strokeWidth={1.4} opacity={0.45 * uLine}
                    pathLength={1} strokeDasharray={1} strokeDashoffset={1 - uLine} />
                </g>
              );
            })}
          </svg>
          <div style={{position: 'absolute', left: 136, top: 72, width: 1120}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8}}>
              <KickerRule S={S} />
              <Txt S={S} r="label" at={0.15} color={accT} maxWidth={1060} maxLines={1} style={{textShadow: sh}}>{scope || 'Cơ chế khoa học · Mưa địa hình'}</Txt>
            </div>
            <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 44, color: S.pal.text, textShadow: sh, opacity: k(t, 0.2, 0.8)}}>
              {introLabel || 'Không khí ẩm leo sườn núi và ngưng tụ thành mây'}
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* Phase 1..4: Real Copernicus DEM GLO-30 SW -> NE cross-section with causal rain-shadow mechanism */}
      <AbsoluteFill style={{opacity: diagIn, background: S.pal.bg}}>
        {/* Subtle atmospheric sky glow over windward vs warm-dry leeward tint */}
        <AbsoluteFill style={{
          background: `radial-gradient(ellipse 52% 58% at 32% 42%, ${rgba(sec, 0.14 * Math.max(s1, s2))} 0%, transparent 70%), radial-gradient(ellipse 48% 55% at 76% 52%, ${rgba(dryCol, 0.11 * s4)} 0%, transparent 70%)`
        }} />

        {/* Header (top-left) */}
        <div style={{position: 'absolute', left: 136, top: 62, width: 1180}}>
          {scope && (
            <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6}}>
              <KickerRule S={S} />
              <Txt S={S} r="label" at={introDur} color={accT} maxWidth={1120} maxLines={1} style={{textShadow: sh}}>{scope}</Txt>
            </div>
          )}
          {title && (
            <div style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 44, color: S.pal.text, lineHeight: 1.14,
              opacity: k(t, introDur + 0.1, introDur + 0.7), textShadow: sh, whiteSpace: 'nowrap'}}>
              {title}
            </div>
          )}
        </div>

        {/* Main SVG: real DEM terrain + causal airflow -> cloud formation -> windward rain -> dry leeward descent */}
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
          <defs>
            <linearGradient id="p1TerrainGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={landCol} stopOpacity="0.88" />
              <stop offset="55%" stopColor={landCol} stopOpacity="0.45" />
              <stop offset="100%" stopColor={S.pal.bg} stopOpacity="0.96" />
            </linearGradient>
            <linearGradient id="p1WetSlope" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor={sec} stopOpacity="0.72" />
              <stop offset="100%" stopColor={sec} stopOpacity="0" />
            </linearGradient>
            <linearGradient id="p1CloudGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={S.pal.text} stopOpacity="0.92" />
              <stop offset="65%" stopColor={lerpHex(S.pal.text, sec, 0.35)} stopOpacity="0.82" />
              <stop offset="100%" stopColor={lerpHex(S.pal.bg, sec, 0.45)} stopOpacity="0.86" />
            </linearGradient>
            <clipPath id="p1TerrainClip"><path d={fillD} /></clipPath>
            <clipPath id="p1WetClip"><rect x={x0} y={400} width={peakX - x0 + 10} height={520} /></clipPath>
            <filter id="p1Blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8" /></filter>
            <filter id="p1Sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="2" stdDeviation="3" floodColor={S.pal.bg} floodOpacity="0.9" /></filter>
          </defs>

          {/* Subtle elevation reference ticks (0 m, 1.000 m, 2.000 m) */}
          {[0, 1000, 2000].map((m) => {
            const yy = yOfM(m);
            return (
              <g key={m} opacity={0.35}>
                <line x1={x0} y1={yy} x2={x1} y2={yy} stroke={S.pal.text} strokeWidth={1} strokeDasharray={m === 0 ? undefined : '4 10'} />
                <text x={x0 - 14} y={yy + 6} textAnchor="end" fill={S.pal.dim} fontFamily={S.font.data} fontWeight={600} fontSize={19}>
                  {m === 0 ? '0 m' : `${m.toLocaleString('vi-VN')} m`}
                </text>
              </g>
            );
          })}

          {/* Ocean level water bands at SW (Indian Ocean) and NE (Bay of Bengal) */}
          <rect x={x0} y={ySea} width={155} height={24} fill={rgba(sec, 0.32)} />
          <rect x={x1 - 125} y={ySea} width={125} height={24} fill={rgba(sec, 0.20)} />
          <text x={x0 + 10} y={ySea + 48} fill={sec} fontFamily={S.font.body} fontWeight={600} fontSize={21}>Ấn Độ Dương (Tây Nam)</text>
          <text x={x1 - 10} y={ySea + 48} textAnchor="end" fill={S.pal.dim} fontFamily={S.font.body} fontWeight={600} fontSize={21}>Vịnh Bengal (Đông Bắc)</text>

          {/* Real Copernicus DEM GLO-30 mountain terrain silhouette + geological cross-hatching */}
          <path d={fillD} fill="url(#p1TerrainGrad)" />
          {/* Internal subtle strata contour lines inside terrain for tactile geological depth */}
          {[28, 62, 102].map((dy, ci) => (
            <path key={ci} d={ridgeD} fill="none" stroke={rgba(S.pal.text, 0.12)} strokeWidth={1.1}
              transform={`translate(0 ${dy})`} clipPath="url(#p1TerrainClip)" />
          ))}
          {/* Windward slope hydrates (dyes lush teal-green) ONLY as Stage 3 rain lands on it! */}
          {s3 > 0.02 && (
            <g clipPath="url(#p1TerrainClip)" opacity={s3 * 0.52}>
              <g clipPath="url(#p1WetClip)">
                <path d={ridgeD} fill="none" stroke={sec} strokeWidth={24} filter="url(#p1Blur)" />
              </g>
            </g>
          )}
          {/* Crisp DEM ridge profile crest */}
          <path d={ridgeD} fill="none" stroke={rgba(S.pal.text, 0.85)} strokeWidth={2.4} />

          {/* Exact DEM peak annotation (derived directly from dem.tif, never hand-invented!) */}
          <g opacity={k(t, introDur + 0.5, introDur + 1.1)}>
            <line x1={peakX} y1={peakY} x2={peakX} y2={peakY - 26} stroke={accT} strokeWidth={1.6} />
            <circle cx={peakX} cy={peakY} r={4.5} fill={accT} />
            <text x={peakX + 10} y={peakY - 12} fill={S.pal.text} fontFamily={S.font.data} fontWeight={700} fontSize={21} style={{filter: 'url(#p1Sh)'}}>
              {`${Math.round(peakM).toLocaleString('vi-VN')} m (theo DEM)`}
            </text>
          </g>

          {/* STAGE 3: Windward rain streaks falling ONLY from the newly condensed cloud onto SW slope! */}
          {s3 > 0.02 && (
            <g opacity={s3}>
              {rainCols.map((rf, ri) => {
                const rxTop = xOfF(rf);
                const yCloudBot = peakY - 24;
                const yGround = yOfM(elevAt(rf));
                const fallH = Math.max(20, yGround - yCloudBot);
                const colU = cl((s3 - ri * 0.06) / 0.55, 0, 1);
                return colU > 0.01 ? (
                  <g key={ri}>
                    {[0, 1, 2, 3, 4].map((drop) => {
                      const phase = ((t * 1.45 + ri * 0.23 + drop * 0.2) % 1);
                      const y1 = yCloudBot + phase * fallH * colU;
                      const y2 = Math.min(yGround, y1 + 34);
                      const x1d = rxTop + (y1 - yCloudBot) * 0.14;
                      const x2d = rxTop + (y2 - yCloudBot) * 0.14;
                      return (
                        <line key={drop} x1={x1d} y1={y1} x2={x2d} y2={y2}
                          stroke={drop % 2 === 0 ? sec : S.pal.text} strokeWidth={drop % 2 === 0 ? 2.4 : 1.7}
                          strokeLinecap="round" opacity={0.88 * Math.sin(phase * Math.PI)} />
                      );
                    })}
                  </g>
                ) : null;
              })}
            </g>
          )}

          {/* STAGE 1 -> 2 -> 4: Causal airflow streamlines + moisture parcels (color & density change physically!) */}
          {s1 > 0.01 && [0, 1, 2].map((lane) => {
            const nSteps = 60;
            const pts = [];
            for (let i = 0; i <= nSteps; i++) {
              const f = (i / nSteps) * maxAirFrac;
              pts.push(flowPos(f, lane));
            }
            const dWindward = pts.filter((_, i) => (i / nSteps) * maxAirFrac <= peakFrac + 0.02)
              .map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
            const dLeeward = pts.filter((_, i) => (i / nSteps) * maxAirFrac >= peakFrac - 0.01)
              .map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');

            // Travelling moisture parcels: DENSE on windward SW side (10 parcels), SPARSE dry warm amber on NE leeward (only 3!)
            const parcels = [];
            for (let pi = 0; pi < 11; pi++) {
              const rawF = ((t * 0.14 + pi / 11.0 + lane * 0.17) % 1.0);
              if (rawF > maxAirFrac) continue;
              // Moisture physically drops out past the crest -> only ~27% of parcels continue as dry leeward air!
              const isLee = rawF > peakFrac + 0.02;
              if (isLee && (pi % 3 !== 0)) continue;
              const [px, py] = flowPos(rawF, lane);
              // Color shifts organically with altitude & moisture loss (strictly AD-A palette tokens!)
              const coolFactor = cl((rawF - 0.18) / (peakFrac - 0.18), 0, 1);
              const dryFactor = cl((rawF - peakFrac) / 0.16, 0, 1);
              const pCol = isLee ? lerpHex(S.pal.text, dryCol, 0.35 + 0.65 * dryFactor) : lerpHex(sec, S.pal.text, 0.55 * coolFactor * s2);
              const pR = isLee ? 3.4 : (5.2 - 0.9 * lane);
              parcels.push(<circle key={pi} cx={px} cy={py} r={pR} fill={pCol} opacity={isLee ? 0.72 : 0.90} />);
            }

            return (
              <g key={lane}>
                {dWindward && <path d={dWindward} fill="none" stroke={sec} strokeWidth={2.4 - lane * 0.4} opacity={0.48} strokeDasharray="10 10" strokeDashoffset={-t * 58} />}
                {dLeeward && s4 > 0.02 && <path d={dLeeward} fill="none" stroke={dryCol} strokeWidth={2.0 - lane * 0.35} opacity={0.55 * s4} strokeDasharray="8 14" strokeDashoffset={-t * 52} />}
                {parcels}
              </g>
            );
          })}

          {/* STAGE 2: Organic layered clouds condensing & thickening RIGHT where moist air lifts! */}
          {s2 > 0.01 && (
            <g>
              {cloudPuffs.map((cp, ci) => {
                const cu = cl((s2 - cp.delay) / 0.58, 0, 1);
                if (cu <= 0.01) return null;
                // Gentle living drift + swelling thickness as rain approaches
                const driftX = Math.sin(t * 0.9 + ci) * 6;
                const sc = 0.25 + 0.75 * cu + 0.10 * s3;
                return (
                  <g key={ci} opacity={cu * 0.90} transform={`translate(${cp.cx + driftX} ${cp.cy}) scale(${sc})`}>
                    <ellipse cx={0} cy={0} rx={cp.rx} ry={cp.ry} fill="url(#p1CloudGrad)" filter="url(#p1Blur)" />
                    <ellipse cx={-cp.rx * 0.22} cy={-cp.ry * 0.18} rx={cp.rx * 0.68} ry={cp.ry * 0.62} fill={rgba(S.pal.text, 0.52)} />
                  </g>
                );
              })}
            </g>
          )}

          {/* Subtle directional slope captions cleanly anchored below the crest/plain without touching the white ridge line */}
          <text x={peakX - 245} y={ySea - 118} textAnchor="end" fill={sec} fontFamily={S.font.body} fontWeight={700} fontSize={23}
            opacity={k(t, introDur + 0.8, introDur + 1.4)} style={{filter: 'url(#p1Sh)'}}>
            Sườn đón gió (ẩm · mưa)
          </text>
          <text x={peakX + 255} y={ySea - 118} textAnchor="start" fill={dryCol} fontFamily={S.font.body} fontWeight={700} fontSize={23}
            opacity={s4} style={{filter: 'url(#p1Sh)'}}>
            Sườn khuất gió (khô hơn)
          </text>
        </svg>

        {/* Causal 4-step editorial strip (top-right / upper band, highlights the active step in sequence!) */}
        <div style={{position: 'absolute', left: 136, top: 190, width: 1648, display: 'flex', gap: 22}}>
          {defaultStages.map((st, i) => {
            const stProg = [s1, s2, s3, s4][i];
            const isAct = i === activeStep;
            const col = i === 3 ? dryCol : (i === 1 ? S.pal.text : sec);
            return (
              <div key={i} style={{
                flex: 1, opacity: 0.18 + 0.82 * cl(stProg * 2.2),
                borderTop: `2.5px solid ${isAct ? col : rgba(S.pal.text, 0.28)}`,
                paddingTop: 10, transition: 'none',
              }}>
                <div style={{display: 'flex', alignItems: 'baseline', gap: 10}}>
                  <span style={{fontFamily: S.font.data, fontWeight: 700, fontSize: 22, color: col}}>{st.num}</span>
                  <span style={{fontFamily: S.font.display, fontWeight: 700, fontSize: 24, color: S.pal.text, whiteSpace: 'nowrap'}}>{st.title}</span>
                </div>
                <div style={{fontFamily: S.font.body, fontWeight: 400, fontSize: 19, color: S.pal.dim, marginTop: 4, lineHeight: 1.32}}>
                  {st.text}
                </div>
              </div>
            );
          })}
        </div>

        {/* ColorKey legend (bottom-left) + mandatory DEM source & vertical exaggeration caption (bottom-right) */}
        <div style={{position: 'absolute', left: 136, bottom: 56, display: 'flex', alignItems: 'center', gap: 24, opacity: k(t, introDur + 0.6, introDur + 1.2)}}>
          {(legend.length ? legend : [
            {color: sec, text: 'Khí ẩm / mưa'},
            {color: S.pal.text, text: 'Mây ngưng tụ'},
            {color: dryCol, text: 'Khí khô vượt đỉnh'},
          ]).map((it, i) => (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 8}}>
              <div style={{width: 16, height: 10, borderRadius: 2, background: it.color}} />
              <span style={{fontFamily: S.font.body, fontWeight: 500, fontSize: 19, color: S.pal.text}}>{it.text}</span>
            </div>
          ))}
        </div>
        {source && (
          <div style={{position: 'absolute', right: 136, bottom: 56, maxWidth: 1020, textAlign: 'right',
            opacity: k(t, introDur + 0.6, introDur + 1.2), fontFamily: S.font.body, fontSize: 19, color: rgba(S.pal.text, 0.74)}}>
            {source}
          </div>
        )}
      </AbsoluteFill>
    </Env>
  );
};

export const MAP = {'satellite-zoom': SatelliteZoom, terrain: Terrain, 'geographic-vector': GeoVector, 'scientific-data': ScientificData, 'footage-integrated': FootageIntegrated, 'geographic-footprint': GeographicFootprint, 'orographic-process': OrographicProcess};
