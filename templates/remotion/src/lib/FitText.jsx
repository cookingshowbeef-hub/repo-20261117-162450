// Fitted text for React components: measures with the loaded font (lib/fit), wraps to maxWidth / maxLines, shrinks no further
// than min, never crops (overflow is reported as FIT_OVERFLOW). A text that already fits on one line at the full size renders
// exactly as before (same element, same style), so films whose titles fit look the same.
import React, {useMemo} from 'react';
import {fitText} from './fit';

export const W = 1920, H = 1080;
export const TITLE_SAFE = 0.10;                       // 10 % each side: title-safe width 1536 px at 1080p
export const TITLE_W = Math.round(W * (1 - 2 * TITLE_SAFE));

/** the fitted lines as children: the plain text when it is one line (same DOM as before), else lines split by <br/> */
export const brLines = (fit, text) => (fit.lines.length <= 1 ? text : fit.lines.flatMap((l, i) => (i ? [<br key={i} />, l] : [l])));

export const useFit = (text, o) => useMemo(() => fitText(String(text ?? ''), o),
  [text, o.family, o.weight, o.style, o.tracking, o.maxWidth, o.maxLines, o.max, o.min, o.prefer, o.sep, o.sepKeep, o.balance]);

/** a block of text fitted to a box; style must carry fontFamily/fontWeight/fontStyle; size range max..min (px). */
export const FitLines = ({text, style = {}, maxWidth = W * (1 - 2 * TITLE_SAFE), maxLines = 2, max, min, tracking = 0, prefer = 0.8, lineHeight = 1.15, align, as: As = 'div', wrapStyle}) => {
  const shown = style.textTransform === 'uppercase' ? String(text ?? '').toUpperCase() : String(text ?? '');
  const fit = useFit(shown, {family: style.fontFamily, weight: style.fontWeight ?? 400, style: style.fontStyle ?? 'normal', tracking, maxWidth, maxLines, max, min, prefer});
  const merged = {...style, fontSize: fit.size, lineHeight, textAlign: align ?? style.textAlign, ...wrapStyle};
  if (fit.lines.length === 1 && fit.size === Math.round(max)) return <As style={merged}>{text}</As>;
  return (
    <As style={merged}>
      {fit.lines.map((l, i) => <div key={i} style={{whiteSpace: 'nowrap'}}>{l}</div>)}
    </As>
  );
};

/** title fitting for per-character animations: returns {size, lines, extra} where extra (em) is the letter-spacing the
 *  animation may add on top of `tracking` without leaving the box. */
export const useFitTitle = (text, {family, weight, tracking, maxWidth = W * (1 - 2 * TITLE_SAFE), maxLines = 3, max, min, prefer = 0.8, extra = 0.3}) => {
  const fit = useFit(text, {family, weight, tracking, maxWidth, maxLines, max, min, prefer, sep: true});
  const longest = Math.max(1, ...fit.lines.map((l) => [...l].length));
  const slack = Math.max(0, maxWidth - fit.widest);
  return {...fit, extra: Math.min(extra, slack / (longest * fit.size))};
};
