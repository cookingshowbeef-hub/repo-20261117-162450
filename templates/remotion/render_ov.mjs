// Render the graphics in 05_Renders/overlays.json (or $DOC_OUT/overlays.json) -> ../render/ov/<id>_<kind>.mov (ProRes 4444, alpha)
//   node render_ov.mjs              all
//   node render_ov.mjs stills       one test frame each (after its last beat), over a grey checker -> ../render/ov/stills/
//   node render_ov.mjs O03 O14 ...  only these
// Environment (all optional):
//   OV_OUT=<dir>       write there instead of ../render/ov (pilots, tests)
//   OV_VERSION=N       write <id>_<kind>.vN.mov and never replace an existing file (Premiere/Resolve pick the newest .vN)
//   OV_SCALE=2         render at 2x (3840x2160) from the same 1920x1080 composition
//   OV_LOG=<file>      append one JSON line per graphic: {id, kind, frames, seconds, scale}
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PRJ = path.join(HERE, '..', '..');
const OUT = process.env.OV_OUT || path.join(HERE, '..', 'render', 'ov');
const VER = process.env.OV_VERSION ? `.v${process.env.OV_VERSION}` : '';
const SCALE = Number(process.env.OV_SCALE || 1);
fs.mkdirSync(path.join(OUT, 'stills'), {recursive: true});
const ovs = JSON.parse(fs.readFileSync(path.join(process.env.DOC_OUT || path.join(PRJ, '05_Renders'), 'overlays.json'), 'utf8'));
const args = process.argv.slice(2);
const stills = args[0] === 'stills';
const pick = ovs.filter((o) => !args.length || stills ? (args.length < 2 || args.includes(o.id)) : args.includes(o.id));
const serveUrl = await bundle({entryPoint: path.join(HERE, 'src', 'index.jsx')});
// REMOTION_BROWSER: a chrome-headless-shell.exe elsewhere (deep project folders pass Windows' 260-character path limit)
const browserExecutable = process.env.REMOTION_BROWSER || null;
let done = 0;
for (const o of pick) {
  const comp = await selectComposition({serveUrl, id: 'Gfx', inputProps: o.p, browserExecutable});
  const name = `${o.id}_${o.kind}`;
  if (stills) {
    const f = Math.min(comp.durationInFrames - 20, Math.round((Math.max(...o.p.at) + 1.6) * 30));
    await renderStill({serveUrl, browserExecutable, composition: comp, inputProps: o.p, frame: Math.max(0, f), imageFormat: 'png', output: path.join(OUT, 'stills', `${name}.png`)});
    continue;
  }
  const dst = path.join(OUT, name + VER + '.mov');
  if (VER && fs.existsSync(dst)) { console.error(`${dst} exists: pick another OV_VERSION (files are never replaced)`); process.exit(1); }
  const t0 = Date.now();
  await renderMedia({serveUrl, browserExecutable, composition: comp, inputProps: o.p, outputLocation: dst, concurrency: 6, scale: SCALE,
    codec: 'prores', proResProfile: '4444', imageFormat: 'png', pixelFormat: 'yuva444p10le'});
  const sec = (Date.now() - t0) / 1000;
  if (process.env.OV_LOG) fs.appendFileSync(process.env.OV_LOG, JSON.stringify({id: o.id, kind: o.kind, frames: comp.durationInFrames, seconds: sec, scale: SCALE, file: dst}) + '\n');
  console.log(`${name}${VER} ${comp.durationInFrames}f ${sec.toFixed(0)}s  (${++done}/${pick.length})`);
}
console.log(`${pick.length} overlays done`);
