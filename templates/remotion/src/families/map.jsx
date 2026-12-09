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
import {Env, Txt, Line, Backdrop, Missing, assetUrl, rgba, k, useT, W, H} from './kit';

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
            {/* Subtle cartographic lat/lon graticule across the ocean */}
            {[80, 81].map((lon) => {
              const [gx] = P.f([lon, 8]);
              return <g key={`lon${lon}`} opacity={0.18}>
                <line x1={gx} y1={48} x2={gx} y2={1032} stroke={S.pal.text} strokeWidth={1} strokeDasharray="3 8" />
                <text x={gx + 6} y={76} fill={S.pal.dim} fontFamily={S.font.data} fontSize={18}>{`${lon}°E`}</text>
              </g>;
            })}
            {[6, 7, 8, 9, 10].map((lat) => {
              const [, gy] = P.f([80.5, lat]);
              return <g key={`lat${lat}`} opacity={0.18}>
                <line x1={760} y1={gy} x2={1760} y2={gy} stroke={S.pal.text} strokeWidth={1} strokeDasharray="3 8" />
                <text x={1756} y={gy - 6} textAnchor="end" fill={S.pal.dim} fontFamily={S.font.data} fontSize={18}>{`${lat}°N`}</text>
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
              <div style={{width: 4, height: 20, background: S.pal.accent, borderRadius: 2}} />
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

export const MAP = {'satellite-zoom': SatelliteZoom, terrain: Terrain, 'geographic-vector': GeoVector, 'scientific-data': ScientificData, 'footage-integrated': FootageIntegrated, 'geographic-footprint': GeographicFootprint};
