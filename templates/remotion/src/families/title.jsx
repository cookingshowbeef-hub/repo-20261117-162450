// TITLE family (identity, level 1). Props: title, subtitle, kicker, place, coords ([lon, lat]). Type comes from the film's
// roles (display for the title, editorial for asides, data for figures): no font is fixed here.
//   cinematic   centred; the title's tracking closes in while it sharpens, a slow light pass behind, editorial subtitle
//   geographic  left-weighted title over a coordinates readout, a graticule ring closing on the place at the right
//   editorial   asymmetric: a vertical rule, a small display kicker, the title set large in the editorial role
import React from 'react';
import {AbsoluteFill, Img} from 'remotion';
import {Env, Txt, In, Line, assetUrl, rgba, k, useT, W, H} from './kit';

const deg = (v, p, n) => (v == null ? '' : `${Math.abs(v).toFixed(2).replace('.', ',')}° ${v >= 0 ? p : n}`);

const Cinematic = ({S, dur, at, title, subtitle, kicker, place}) => {
  const t = useT(), a = at[0] ?? 0;
  const u = k(t, a + 0.2, a + 2.6, 0, 1, S.ease.out);
  const sweep = k(t, a + 0.4, a + 3.4, -0.3, 1.3, S.ease.inout);
  const size = Math.min(S.px('title') * 1.35, 190);
  return (
    <Env S={S} dur={dur}>
      <AbsoluteFill style={{background: `radial-gradient(ellipse 80% 70% at 50% 50%, ${rgba(S.pal.bg, 0.35)} 0%, ${rgba(S.pal.bg, 0.82)} 100%)`}} />
      <AbsoluteFill style={{background: `linear-gradient(100deg, rgba(255,255,255,0) ${(sweep - 0.18) * 100}%, ${rgba(S.pal.accent_text, 0.1)} ${sweep * 100}%, rgba(255,255,255,0) ${(sweep + 0.18) * 100}%)`}} />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', textAlign: 'center'}}>
        {kicker && <Txt S={S} r="label" at={a} color={S.pal.accent_text} align="center">{kicker}</Txt>}
        <div style={{fontFamily: S.font.display, fontWeight: 800, fontSize: size, lineHeight: 1, color: S.pal.text,
          letterSpacing: `${0.34 - 0.27 * u}em`, paddingLeft: `${0.34 - 0.27 * u}em`, opacity: k(t, a, a + 0.9, 0, 1, S.ease.out),
          filter: `blur(${(1 - u) * 10}px)`, textShadow: '0 6px 40px rgba(0,0,0,0.55)', margin: `${S.space.gap}px 0`,
          whiteSpace: String(title ?? '').includes('\n') ? 'pre-line' : undefined}}>{title}</div>
        <Line S={S} at={a + 1.4} w={Math.min(520, size * 3)} len={1.4} style={{margin: '0 auto'}} />
        {subtitle && <In S={S} at={a + 1.9} len={1.1}><div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontSize: S.px('sub'),
          color: S.pal.dim, marginTop: S.space.gap * 1.1}}>{subtitle}</div></In>}
      </AbsoluteFill>
      {place && <div style={{position: 'absolute', left: S.safe.x, bottom: S.safe.y * 0.7}}>
        <Txt S={S} r="caption" at={a + 2.4} color={S.pal.dim} style={{fontFamily: S.font.data}}>{place}</Txt></div>}
    </Env>
  );
};

const Geographic = ({S, dur, at, title, subtitle, kicker, place, coords = [], cardinals = ['B', 'N', 'Đ', 'T']}) => {
  const t = useT(), a = at[0] ?? 0;
  const [lon, lat] = coords;
  const cx = W * 0.74, cy = H * 0.5, R = 300;
  const g = k(t, a + 0.3, a + 2.2, 0, 1, S.ease.inout);
  const ring = (i) => k(t, a + 0.6 + i * 0.25, a + 2.2 + i * 0.25, 0, 1, S.ease.out);
  return (
    <Env S={S} dur={dur}>
      <AbsoluteFill style={{background: `linear-gradient(90deg, ${rgba(S.pal.bg, 0.86)} 0%, ${rgba(S.pal.bg, 0.55)} 55%, ${rgba(S.pal.bg, 0.25)} 100%)`}} />
      <svg width={W} height={H} style={{position: 'absolute'}}>
        {[-3, -2, -1, 0, 1, 2, 3].map((i) => <ellipse key={'m' + i} cx={cx} cy={cy} rx={Math.abs(i) * R / 3.2 || 1} ry={R} fill="none"
          stroke={rgba(S.pal.text, S.opacity.grid)} strokeWidth={S.stroke.hair} opacity={g} transform={`rotate(${-12 + 10 * g} ${cx} ${cy})`} />)}
        {[-2, -1, 0, 1, 2].map((i) => { const y = cy + i * R / 2.6, w = Math.sqrt(Math.max(0, R * R - (y - cy) ** 2));
          return <line key={'p' + i} x1={cx - w * g} x2={cx + w * g} y1={y} y2={y} stroke={rgba(S.pal.text, S.opacity.grid)} strokeWidth={S.stroke.hair} />; })}
        <circle cx={cx} cy={cy} r={R} fill="none" stroke={rgba(S.pal.text, 0.35)} strokeWidth={S.stroke.line} opacity={g} />
        {[0, 1, 2].map((i) => <circle key={i} cx={cx} cy={cy} r={(150 - i * 50) * (1.8 - 0.8 * ring(i))} fill="none" stroke={S.pal.accent} strokeWidth={S.stroke.line} opacity={ring(i) * (0.95 - i * 0.25)} />)}
        <circle cx={cx} cy={cy} r={7} fill={S.pal.accent_text} opacity={ring(2)} />
      </svg>
      <div style={{position: 'absolute', left: S.safe.x, top: H * 0.3, width: W * 0.5}}>
        {kicker && <Txt S={S} r="label" at={a} color={S.pal.accent_text}>{kicker}</Txt>}
        <Txt S={S} r="title" at={a + 0.3} maxWidth={W * 0.5} maxLines={2} style={{fontWeight: 800, letterSpacing: '0.04em', marginTop: S.space.gap * 0.6}}>{title}</Txt>
        <Line S={S} at={a + 0.9} w={180} style={{margin: `${S.space.gap}px 0`}} />
        {subtitle && <Txt S={S} r="sub" at={a + 1.2} color={S.pal.dim} maxWidth={W * 0.46} maxLines={2}>{subtitle}</Txt>}
        {(lon != null || place) && <Txt S={S} r="caption" at={a + 1.6} color={S.pal.accent_text} style={{fontFamily: S.font.data, marginTop: S.space.gap * 1.4, letterSpacing: '0.08em'}}>
          {[place, lat != null ? `${deg(lat, cardinals[0], cardinals[1])} · ${deg(lon, cardinals[2], cardinals[3])}` : null].filter(Boolean).join('   ')}</Txt>}
      </div>
    </Env>
  );
};

const Editorial = ({S, dur, at, title, subtitle, kicker}) => {
  const t = useT(), a = at[0] ?? 0;
  const x = S.safe.x + 40, y = H * 0.58;
  return (
    <Env S={S} dur={dur}>
      <AbsoluteFill style={{background: `linear-gradient(0deg, ${rgba(S.pal.bg, 0.88)} 0%, ${rgba(S.pal.bg, 0.5)} 45%, ${rgba(S.pal.bg, 0.1)} 100%)`}} />
      <div style={{position: 'absolute', left: S.safe.x, top: y - 150}}><Line S={S} at={a} h={380} len={1.2} /></div>
      <div style={{position: 'absolute', left: x, top: y - 150, width: W * 0.7}}>
        {kicker && <Txt S={S} r="label" at={a + 0.2} color={S.pal.accent_text}>{kicker}</Txt>}
        <In S={S} at={a + 0.5} len={1.4}><div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontWeight: 400, fontSize: Math.min(S.px('title') * 1.2, 170),
          lineHeight: 1.02, color: S.pal.text, marginTop: S.space.gap,
          whiteSpace: String(title ?? '').includes('\n') ? 'pre-line' : undefined}}>{title}</div></In>
        {subtitle && <Txt S={S} r="sub" at={a + 1.3} color={S.pal.dim} maxWidth={W * 0.6} style={{marginTop: S.space.gap * 1.2, fontFamily: S.font.body}}>{subtitle}</Txt>}
      </div>
    </Env>
  );
};

// C1 Title (depth-masked): monumental serif title rises physically BEHIND a real OpenCV sky-keyed foreground
// landmark cutout (maskImage), while editorial subtitle settles cleanly in lower landscape negative space.
const DepthMasked = ({S, dur, at, title, subtitle, kicker, maskImage, titleY = 178, offsetX = 0}) => {
  const t = useT(), a = at[0] ?? 0;
  const rise = k(t, a + 0.15, a + 2.3, 0, 1, S.ease.out);
  const trackEm = 0.04 + 0.07 * k(t, a + 0.2, dur - 0.6, 0, 1, S.ease.out);
  const subIn = k(t, a + 1.5, a + 2.5, 0, 1, S.ease.out);
  const sh = `0 6px 34px ${rgba(S.pal.bg, 0.72)}, 0 2px 10px rgba(0,0,0,0.55)`;
  const rawSize = Math.min(S.px('title') * 1.68, 186);
  const hasNl = String(title ?? '').includes('\n');
  const maxLineChars = Math.max(1, ...String(title || '').split('\n').map((s) => [...s].length));
  const charEst = maxLineChars * (0.62 + trackEm);
  const size = Math.max(54, Math.min(rawSize, Math.floor((W - 2 * S.safe.x) / charEst)));

  return (
    <Env S={S} dur={dur}>
      {/* Whisper-light sky & forest-floor cinematic framing (leaves rock & mist untouched) */}
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${rgba(S.pal.bg, 0.34)} 0%, transparent 32%, transparent 68%, ${rgba(S.pal.bg, 0.72)} 100%)`}} />

      {/* Monumental title BEHIND the rock silhouette (offsetX tunes horizontal alignment so no key glyph is ambiguous) */}
      <div style={{
        position: 'absolute', left: offsetX, right: -offsetX, top: titleY + (1 - rise) * 115,
        textAlign: 'center', opacity: k(t, a + 0.1, a + 1.2, 0, 1, S.ease.out),
      }}>
        {kicker && (
          <div style={{marginBottom: 10}}>
            <Txt S={S} r="label" at={a + 0.3} color={S.pal.accent_text} align="center" style={{textShadow: sh}}>{kicker}</Txt>
          </div>
        )}
        <div style={{
          fontFamily: S.font.display, fontWeight: 800, fontSize: size, lineHeight: 0.98,
          color: S.pal.text, letterSpacing: `${trackEm.toFixed(3)}em`, paddingLeft: `${trackEm.toFixed(3)}em`,
          textShadow: sh, whiteSpace: hasNl ? 'pre-line' : 'nowrap',
        }}>
          {title}
        </div>
      </div>

      {/* Real OpenCV sky-keyed foreground rock silhouette composited IN FRONT of the title! */}
      {maskImage && (
        <AbsoluteFill style={{pointerEvents: 'none'}}>
          <Img src={assetUrl(maskImage)} style={{width: '100%', height: '100%'}} />
        </AbsoluteFill>
      )}

      {/* Quiet editorial subtitle in lower jungle negative space */}
      {subtitle && (
        <div style={{
          position: 'absolute', left: 0, right: 0, bottom: 96, textAlign: 'center',
          opacity: subIn, transform: `translateY(${(1 - subIn) * 14}px)`,
        }}>
          <div style={{width: 140 * subIn, height: 1.6, background: S.pal.accent, margin: '0 auto 18px'}} />
          <div style={{fontFamily: S.font.editorial, fontStyle: 'italic', fontWeight: 400, fontSize: 44,
            color: S.pal.text, letterSpacing: '0.02em', textShadow: sh}}>
            {subtitle}
          </div>
        </div>
      )}
    </Env>
  );
};

export const TITLE = {cinematic: Cinematic, geographic: Geographic, editorial: Editorial, 'depth-masked': DepthMasked};
