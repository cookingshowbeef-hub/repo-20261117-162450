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

export const MAP = {'satellite-zoom': SatelliteZoom, terrain: Terrain, 'geographic-vector': GeoVector, 'scientific-data': ScientificData, 'footage-integrated': FootageIntegrated};
