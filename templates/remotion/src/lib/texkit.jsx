// Material kit: SVG filters and patterns that give a graphic texture and depth instead of flat fills.
// Put <CinematicDefs/> or <PaperDefs/> once inside an <svg>, then fill="..." filter="url(#concrete)" etc.
// Procedural (feTurbulence + lighting): no image assets, deterministic, any resolution. Noise enlarges with zoom.
import React from 'react';

// lit relief: concrete, soil, clay, ripple (cinematic cutaway, diorama in 2D). Approved in Jakarta style frame B.
const RELIEF = [
  ['concrete', '0.55', 4, 11, 2.2, '#fff4e2', 210, 38, 1.15, 0],
  ['soil', '0.9 0.35', 4, 5, 3, '#ffe8c8', 235, 45, 1.2, 0],
  ['clay', '0.02 0.55', 3, 8, 1.6, '#f3e6d6', 235, 50, 1.2, 0],
  ['ripple', '0.006 0.09', 3, 4, 4, '#ffd9a0', 80, 12, 0.55, 0.6],
  ['bark', '0.02 0.4', 3, 13, 2.4, '#ffe9cc', 200, 40, 1.15, 0],
  ['leaf', '0.08', 3, 17, 1.8, '#f2ffd8', 220, 50, 1.1, 0.1],
];
export const CinematicDefs = ({light = '#fff2cc'}) => (
  <defs>
    {RELIEF.map(([id, bf, oc, sd, ss, lc, az, el, k1, k2]) => (
      <filter key={id} id={id} x="0" y="0" width="100%" height="100%">
        <feTurbulence type="fractalNoise" baseFrequency={bf} numOctaves={oc} seed={sd} result="n" />
        <feDiffuseLighting in="n" surfaceScale={ss} lightingColor={lc} result="l"><feDistantLight azimuth={az} elevation={el} /></feDiffuseLighting>
        <feComposite in="l" in2="SourceGraphic" operator="arithmetic" k1={k1} k2={k2} k3="0" k4="0" result="c" />
        <feComposite in="c" in2="SourceGraphic" operator="in" />
      </filter>))}
    <filter id="haze"><feGaussianBlur stdDeviation="1.2" /></filter>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6" /></filter>
    <linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#4f7f86" stopOpacity="0.92" /><stop offset="1" stopColor="#0f2d33" stopOpacity="0.97" /></linearGradient>
    <linearGradient id="rays" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={light} stopOpacity="0.28" /><stop offset="1" stopColor={light} stopOpacity="0" /></linearGradient>
    <linearGradient id="fog" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#e9cf9f" stopOpacity="0.85" /><stop offset="1" stopColor="#e9cf9f" stopOpacity="0" /></linearGradient>
    <radialGradient id="vig" cx="50%" cy="45%" r="75%"><stop offset="0.55" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity="0.55" /></radialGradient>
  </defs>);

// paper and ink: hand-drawn wobble, watercolour wash, grain, hatching (editorial, scientific atlas). Approved style frame A.
export const PaperDefs = ({ink = '#1c2427'}) => (
  <defs>
    <filter id="wc" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="3" seed="7" result="n" /><feDisplacementMap in="SourceGraphic" in2="n" scale="5" xChannelSelector="R" yChannelSelector="G" /></filter>
    <filter id="wash" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="4" seed="3" result="n" />
      <feDisplacementMap in="SourceGraphic" in2="n" scale="14" xChannelSelector="R" yChannelSelector="G" result="d" />
      <feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="9" result="m" />
      <feColorMatrix in="m" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.1 1.35" result="ma" />
      <feComposite in="d" in2="ma" operator="in" />
    </filter>
    <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3" seed="2" /><feColorMatrix type="matrix" values="0 0 0 0 0.25  0 0 0 0 0.2  0 0 0 0 0.12  0 0 0 0.09 0" /></filter>
    <pattern id="clayl" width="40" height="9" patternUnits="userSpaceOnUse"><path d="M0,4 Q10,2 20,4 T40,4" fill="none" stroke={ink} strokeWidth="0.9" opacity="0.45" /></pattern>
    <pattern id="stip" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="0.9" fill={ink} opacity="0.55" /><circle cx="5.5" cy="5" r="0.6" fill={ink} opacity="0.4" /></pattern>
    <pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="10" stroke={ink} strokeWidth="1" opacity="0.5" /></pattern>
  </defs>);

// full-frame grain over anything (paper or photo): <Grain o={0.6}/> as the last child of an <svg>
export const Grain = ({o = 1}) => <rect x={0} y={0} width={1920} height={1080} filter="url(#grain)" opacity={o} />;
