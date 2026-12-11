// QA frames: several transparent PNG frames per graphic (not one still), for contact sheets and the visual QA.
//   node qa_frames.mjs <outDir> [ids...]          overlays from $DOC_OUT/overlays.json (or ../../05_Renders/overlays.json)
// Frames: 0 %, 25 %, 50 %, 75 %, ~100 % (just before the fade-out) and "peak" (after the last beat has fully risen, where the
// type is at its largest). Writes <outDir>/<id>_<kind>__<tag>.png and <outDir>/frames.json {id: {tag: frame}}.
// Renders with qa: true, so lib/qa.js probes every frame (TEXT_CLIPPED, SAFE_AREA, FONT_MISSING) and lib/fit reports FIT_OVERFLOW;
// components report MISSING_ASSET / NEEDS_REVIEW. All collected per frame in frames.json -> tools/gfx_qa.py check.
import fs from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const HERE = process.env.REMOTION_DIR ? path.resolve(process.env.REMOTION_DIR) : SCRIPT_DIR;
const PRJ = path.resolve(HERE, '..', '..');
const reqBase = fs.existsSync(path.join(HERE, 'node_modules', '@remotion', 'renderer'))
  ? path.join(HERE, 'package.json')
  : path.join(SCRIPT_DIR, 'package.json');
const rq = createRequire(reqBase);
const {bundle} = rq('@remotion/bundler');
const {renderStill, selectComposition, openBrowser} = rq('@remotion/renderer');

function findBrowser() {
  if (process.env.REMOTION_BROWSER && fs.existsSync(process.env.REMOTION_BROWSER)) {
    return process.env.REMOTION_BROWSER;
  }
  for (const r of [SCRIPT_DIR, HERE]) {
    const direct = path.join(r, 'node_modules', '.remotion', 'chrome-headless-shell', 'win64', 'chrome-headless-shell-win64', 'chrome-headless-shell.exe');
    if (fs.existsSync(direct)) return direct;
    const remDot = path.join(r, 'node_modules', '.remotion');
    if (fs.existsSync(remDot)) {
      const stack = [remDot];
      while (stack.length) {
        const cur = stack.pop();
        let entries = [];
        try { entries = fs.readdirSync(cur, {withFileTypes: true}); } catch { continue; }
        for (const e of entries) {
          const full = path.join(cur, e.name);
          if (e.isDirectory()) stack.push(full);
          else if (/^(chrome-headless-shell|chrome)(\.exe)?$/i.test(e.name)) return full;
        }
      }
    }
  }
  return null;
}

const [outDir, ...ids] = process.argv.slice(2);
if (!outDir) { console.error('usage: node qa_frames.mjs <outDir> [ids...]'); process.exit(2); }
fs.mkdirSync(outDir, {recursive: true});
const ovs = JSON.parse(fs.readFileSync(path.join(process.env.DOC_OUT || path.join(PRJ, '05_Renders'), 'overlays.json'), 'utf8'));
const pick = ovs.filter((o) => !ids.length || ids.includes(o.id));
const serveUrl = (process.env.OV_SERVE_URL && fs.existsSync(process.env.OV_SERVE_URL))
  ? process.env.OV_SERVE_URL
  : await bundle({entryPoint: path.join(HERE, 'src', 'index.jsx')});
// REMOTION_BROWSER: a chrome-headless-shell.exe elsewhere (deep project folders pass Windows' 260-character path limit)
const browserExecutable = findBrowser();
let browser = null;
try {
  browser = await openBrowser('chrome', {browserExecutable});
} catch {
  browser = null;
}
const log = {};
try {
  for (const o of pick) {
    const props = {...o.p, qa: true};
    const comp = await selectComposition({serveUrl, id: 'Gfx', inputProps: props, puppeteerInstance: browser || undefined, browserExecutable});
    const N = Math.max(1, comp.durationInFrames), fps = comp.fps;
    const atArr = Array.isArray(o.p.at) && o.p.at.length ? o.p.at : [0];
    const last = Math.max(...atArr);
    const p100 = Math.max(0, N - 1 - Math.round(0.75 * fps));
    const fr = {
      p000: 0,
      p025: Math.min(N - 1, Math.round(N * 0.25)),
      p050: Math.min(N - 1, Math.round(N * 0.5)),
      p075: Math.min(N - 1, Math.round(N * 0.75)),
      p100,
      peak: Math.max(0, Math.min(p100, Math.round((last + 1.6) * fps))),
    };
    // QA_TIMES=0.6,1.3,...: frames at these seconds instead (beat check of a hero)
    if (process.env.QA_TIMES) {
      for (const k of Object.keys(fr)) delete fr[k];
      for (const s of process.env.QA_TIMES.split(',')) {
        const sec = parseFloat(s);
        if (!Number.isNaN(sec)) fr['t' + s.trim().replace('.', '_')] = Math.max(0, Math.min(N - 1, Math.round(sec * fps)));
      }
    }
    const warn = [];
    const renderedByFrame = new Map();
    for (const [tag, rawF] of Object.entries(fr)) {
      const f = Math.max(0, Math.min(N - 1, rawF));
      const dst = path.join(outDir, `${o.id}_${o.kind}__${tag}.png`);
      if (renderedByFrame.has(f)) {
        const prev = renderedByFrame.get(f);
        fs.copyFileSync(prev.dst, dst);
        for (const msg of prev.msgs) warn.push(`${tag}: ${msg}`);
        continue;
      }
      const msgs = [];
      await renderStill({
        serveUrl,
        puppeteerInstance: browser || undefined,
        browserExecutable,
        composition: comp,
        inputProps: props,
        frame: f,
        imageFormat: 'png',
        output: dst,
        onBrowserLog: (l) => {
          const tx = String(l.text);
          if (/^(TEXT_CLIPPED|FIT_OVERFLOW|FONT_MISSING|MISSING_ASSET|IMAGE_LOAD_FAILED|IMAGE_DECODE_FAILED|UNKNOWN_VARIANT|SAFE_AREA|NEEDS_)/.test(tx)) {
            msgs.push(tx);
            warn.push(`${tag}: ${tx}`);
          }
        },
      });
      renderedByFrame.set(f, {dst, msgs});
    }
    log[o.id] = {kind: o.kind, frames: fr, fps, dur: o.p.dur, warn};
    console.log(`${o.id} ${o.kind} ${Object.keys(fr).length} frames${warn.length ? '  ! ' + warn.length + ' warnings' : ''}`);
  }
} finally {
  if (browser) {
    try { await browser.close({silent: true}); } catch {}
  }
}
fs.writeFileSync(path.join(outDir, 'frames.json'), JSON.stringify(log, null, 1));
