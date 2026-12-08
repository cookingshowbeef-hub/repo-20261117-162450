// QA frames: several transparent PNG frames per graphic (not one still), for contact sheets and the visual QA.
//   node qa_frames.mjs <outDir> [ids...]          overlays from $DOC_OUT/overlays.json (or ../../05_Renders/overlays.json)
// Frames: 0 %, 25 %, 50 %, 75 %, ~100 % (just before the fade-out) and "peak" (after the last beat has fully risen, where the
// type is at its largest). Writes <outDir>/<id>_<kind>__<tag>.png and <outDir>/frames.json {id: {tag: frame}}.
// Renders with qa: true, so lib/qa.js probes every frame (TEXT_CLIPPED, SAFE_AREA, FONT_MISSING) and lib/fit reports FIT_OVERFLOW;
// components report MISSING_ASSET / NEEDS_REVIEW. All collected per frame in frames.json -> tools/gfx_qa.py check.
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PRJ = path.join(HERE, '..', '..');
const [outDir, ...ids] = process.argv.slice(2);
if (!outDir) { console.error('usage: node qa_frames.mjs <outDir> [ids...]'); process.exit(2); }
fs.mkdirSync(outDir, {recursive: true});
const ovs = JSON.parse(fs.readFileSync(path.join(process.env.DOC_OUT || path.join(PRJ, '05_Renders'), 'overlays.json'), 'utf8'));
const pick = ovs.filter((o) => !ids.length || ids.includes(o.id));
const serveUrl = await bundle({entryPoint: path.join(HERE, 'src', 'index.jsx')});
// REMOTION_BROWSER: a chrome-headless-shell.exe elsewhere (deep project folders pass Windows' 260-character path limit)
const browserExecutable = process.env.REMOTION_BROWSER || null;
const log = {};
for (const o of pick) {
  const props = {...o.p, qa: true};
  const comp = await selectComposition({serveUrl, id: 'Gfx', inputProps: props, browserExecutable});
  const N = comp.durationInFrames, fps = comp.fps;
  const last = Math.max(...(o.p.at || [0]));
  const fr = {p000: 0, p025: Math.round(N * 0.25), p050: Math.round(N * 0.5), p075: Math.round(N * 0.75),
    p100: Math.max(0, N - 1 - Math.round(0.75 * fps)), peak: Math.min(N - 1 - Math.round(0.75 * fps), Math.round((last + 1.6) * fps))};
  // QA_TIMES=0.6,1.3,...: frames at these seconds instead (beat check of a hero)
  if (process.env.QA_TIMES) { for (const k of Object.keys(fr)) delete fr[k]; for (const s of process.env.QA_TIMES.split(',')) fr['t' + s.replace('.', '_')] = Math.min(N - 1, Math.round(parseFloat(s) * fps)); }
  const warn = [];
  for (const [tag, f] of Object.entries(fr)) {
    await renderStill({serveUrl, browserExecutable, composition: comp, inputProps: props, frame: Math.max(0, f), imageFormat: 'png',
      output: path.join(outDir, `${o.id}_${o.kind}__${tag}.png`),
      onBrowserLog: (l) => { if (/^(TEXT_CLIPPED|FIT_OVERFLOW|FONT_MISSING|MISSING_ASSET|UNKNOWN_VARIANT|SAFE_AREA|NEEDS_)/.test(String(l.text))) warn.push(`${tag}: ${l.text}`); }});
  }
  log[o.id] = {kind: o.kind, frames: fr, fps, dur: o.p.dur, warn};
  console.log(`${o.id} ${o.kind} ${Object.keys(fr).length} frames${warn.length ? '  ! ' + warn.length + ' warnings' : ''}`);
}
fs.writeFileSync(path.join(outDir, 'frames.json'), JSON.stringify(log, null, 1));
