// Render the graphics in 05_Renders/overlays.json (or $DOC_OUT/overlays.json) -> ../render/ov/<id>_<kind>.mov (ProRes 4444, alpha)
//   node render_ov.mjs              all
//   node render_ov.mjs stills       one test frame each (after its last beat), over a grey checker -> ../render/ov/stills/
//   node render_ov.mjs O03 O14 ...  only these
// Environment (all optional):
//   REMOTION_DIR=<dir> run against this film's 06_Graphics/remotion folder (so V3 films use ENGINE's render_ov.mjs)
//   REMOTION_BROWSER=  path to chrome-headless-shell.exe (defaults to ENGINE's cached .remotion binary)
//   OV_SERVE_URL=<dir> reuse an already-bundled Remotion directory (batch runjob)
//   OV_BUNDLE_ONLY=    bundle into this directory and exit (helper for batch runjob)
//   OV_OUT=<dir>       write there instead of ../render/ov (pilots, tests)
//   OV_VERSION=N       write <id>_<kind>.vN.mov and never replace an existing file (Premiere/Resolve pick the newest .vN)
//   OV_SCALE=2         render at 2x (3840x2160) from the same 1920x1080 composition
//   OV_PNG=1           force full PNG path (skip opaque JPEG fast-path; still uses -qscale:v 4)
//   OV_DRAFT=<path|1>  render half-res H.264 MP4 preview (960x540) to <path> (or OV_OUT/<id>_draft.mp4); skips .vN and gate
//   OV_LOG=<file>      append one JSON line per graphic: {id, kind, frames, seconds, scale}
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import os from 'node:os';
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
const {renderMedia, renderStill, renderFrames, selectComposition, openBrowser} = rq('@remotion/renderer');

function findBrowser() {
  if (process.env.REMOTION_BROWSER && fs.existsSync(process.env.REMOTION_BROWSER)) {
    return process.env.REMOTION_BROWSER;
  }
  const roots = [SCRIPT_DIR, HERE];
  for (const r of roots) {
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

const entryPoint = path.join(HERE, 'src', 'index.jsx');
if (process.env.OV_BUNDLE_ONLY) {
  const outDir = path.resolve(process.env.OV_BUNDLE_ONLY);
  fs.mkdirSync(outDir, {recursive: true});
  await bundle({entryPoint, outDir});
  process.exit(0);
}

const OUT = process.env.OV_OUT || path.join(HERE, '..', 'render', 'ov');
const VER = process.env.OV_VERSION ? `.v${process.env.OV_VERSION}` : '';
const SCALE = Number(process.env.OV_SCALE || 1);
const DRAFT = process.env.OV_DRAFT || '';
const FORCE_PNG = process.env.OV_PNG === '1';

if (!DRAFT) fs.mkdirSync(path.join(OUT, 'stills'), {recursive: true});
const ovs = JSON.parse(fs.readFileSync(path.join(process.env.DOC_OUT || path.join(PRJ, '05_Renders'), 'overlays.json'), 'utf8'));
const args = process.argv.slice(2);
const stills = args[0] === 'stills';
const pick = ovs.filter((o) => !args.length || stills ? (args.length < 2 || args.includes(o.id)) : args.includes(o.id));
if (!stills && !DRAFT && process.env.DOC_GATE !== '1') {
  const fj = path.join(PRJ, '04_Scripts_Code', 'film.json');
  let routing = '';
  try { routing = String(JSON.parse(fs.readFileSync(fj, 'utf8')).gfx_routing || '').toLowerCase(); } catch {}
  const blocked = pick.filter((o) => {
    const isV3 = routing === 'v3' || String(o.route?.mode || '').toLowerCase() === 'v3';
    if (!isV3) return false;
    const lvl = o.route?.level ?? o.p?.v3?.design_level ?? 0;
    return lvl >= 3 || o.route?.state === 'NEEDS_DESIGN';
  });
  if (blocked.length) {
    const ids = blocked.map((o) => `${o.id}(L${o.route?.level ?? o.p?.v3?.design_level ?? '?'},${o.route?.state || 'v3'})`).join(', ');
    console.error(`V3 quality gate: refusing direct render_ov.mjs for ${ids}.`);
    console.error(`Use: python doc.py <prj> runjob ${blocked[0].id}   (or python doc.py <prj> gfx ${blocked.map((o) => o.id).join(' ')})`);
    process.exit(1);
  }
}

const serveUrl = (process.env.OV_SERVE_URL && fs.existsSync(process.env.OV_SERVE_URL))
  ? process.env.OV_SERVE_URL
  : await bundle({entryPoint});
const browserExecutable = findBrowser();

const pngFfmpegOverride = ({args: ffArgs}) => {
  if (!ffArgs.includes('prores_ks')) return ffArgs;
  const a = [...ffArgs];
  a.splice(a.length - 1, 0, '-qscale:v', '4');
  return a;
};

const jpgFfmpegOverride = ({args: ffArgs}) => {
  if (!ffArgs.includes('prores_ks')) return ffArgs;
  const a = ffArgs.map((v) => (v === 'yuv444p10le' ? 'yuva444p10le' : v));
  a.splice(a.length - 1, 0, '-qscale:v', '4');
  return a;
};

function probeNbFrames(movPath) {
  const out = execFileSync('ffprobe', [
    '-v', 'error', '-select_streams', 'v:0',
    '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', movPath,
  ], {encoding: 'utf8'}).trim();
  return Number.parseInt(out, 10);
}

async function detectSegments(comp, props, puppeteerInstance) {
  const N = comp.durationInFrames;
  const step = Math.max(1, Math.round(comp.fps * 0.5));
  const minOpaque = Math.round(comp.fps * 2);
  if (N < minOpaque + 2 * step) return null;

  const frames = [];
  for (let f = 0; f < N; f += step) frames.push(f);
  if (frames[frames.length - 1] !== N - 1) frames.push(N - 1);

  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ovscan_'));
  try {
    await renderFrames({
      serveUrl,
      puppeteerInstance,
      browserExecutable,
      composition: comp,
      inputProps: props,
      imageFormat: 'png',
      scale: 0.1,
      concurrency: 10,
      outputDir: tmp,
      frames,
      onStart() {},
      onFrameUpdate() {},
    });
    const pngs = fs.readdirSync(tmp)
      .filter((f) => f.endsWith('.png'))
      .sort((a, b) => {
        const na = Number((a.match(/(\d+)\.png$/) || [0, 0])[1]);
        const nb = Number((b.match(/(\d+)\.png$/) || [0, 0])[1]);
        return na - nb;
      });
    if (pngs.length !== frames.length) return null;
    pngs.forEach((f, idx) => fs.renameSync(path.join(tmp, f), path.join(tmp, `s_${String(idx).padStart(5, '0')}.png`)));
    const w = Math.max(1, Math.round(comp.width * 0.1));
    const h = Math.max(1, Math.round(comp.height * 0.1));
    const raw = execFileSync('ffmpeg', [
      '-v', 'error',
      '-i', path.join(tmp, 's_%05d.png'),
      '-vf', 'format=rgba,alphaextract',
      '-f', 'rawvideo', '-pix_fmt', 'gray', '-',
    ], {maxBuffer: Math.max(4 * 1024 * 1024, pngs.length * w * h * 2)});
    if (!raw.length || raw.length % pngs.length !== 0) return null;
    const frameBytes = raw.length / pngs.length;

    const opaque = new Array(frames.length);
    for (let i = 0; i < frames.length; i++) {
      const off = i * frameBytes;
      let all255 = true;
      for (let j = off; j < off + frameBytes; j++) {
        if (raw[j] !== 255) { all255 = false; break; }
      }
      opaque[i] = all255;
    }

    const jpgRanges = [];
    let runStart = -1;
    for (let i = 0; i <= frames.length; i++) {
      if (i < frames.length && opaque[i]) {
        if (runStart < 0) runStart = i;
      } else if (runStart >= 0) {
        const a = frames[runStart] + step;
        const b = frames[i - 1] - step;
        if (b - a + 1 >= minOpaque) jpgRanges.push([a, b]);
        runStart = -1;
      }
    }
    if (!jpgRanges.length) return null;

    const segs = [];
    let cur = 0;
    for (const [a, b] of jpgRanges) {
      if (a > cur) segs.push({type: 'png', start: cur, end: a - 1});
      segs.push({type: 'jpeg', start: a, end: b});
      cur = b + 1;
    }
    if (cur <= N - 1) segs.push({type: 'png', start: cur, end: N - 1});
    return segs;
  } finally {
    fs.rmSync(tmp, {recursive: true, force: true});
  }
}

async function renderFullPng(comp, props, dst, puppeteerInstance) {
  await renderMedia({
    serveUrl,
    puppeteerInstance,
    browserExecutable,
    composition: comp,
    inputProps: props,
    outputLocation: dst,
    concurrency: 6,
    scale: SCALE,
    codec: 'prores',
    proResProfile: '4444',
    imageFormat: 'png',
    pixelFormat: 'yuva444p10le',
    overwrite: true,
    ffmpegOverride: pngFfmpegOverride,
  });
}

async function renderHybrid(comp, props, dst, segs, puppeteerInstance) {
  const segDir = fs.mkdtempSync(path.join(os.tmpdir(), 'ovseg_'));
  try {
    const segFiles = [];
    for (let i = 0; i < segs.length; i++) {
      const seg = segs[i];
      const segPath = path.join(segDir, `seg_${String(i).padStart(3, '0')}_${seg.type}.mov`);
      if (seg.type === 'jpeg') {
        await renderMedia({
          serveUrl,
          puppeteerInstance,
          browserExecutable,
          composition: comp,
          inputProps: props,
          outputLocation: segPath,
          concurrency: 10,
          scale: SCALE,
          codec: 'prores',
          proResProfile: '4444',
          imageFormat: 'jpeg',
          jpegQuality: 100,
          pixelFormat: 'yuv444p10le',
          frameRange: [seg.start, seg.end],
          overwrite: true,
          ffmpegOverride: jpgFfmpegOverride,
        });
      } else {
        await renderMedia({
          serveUrl,
          puppeteerInstance,
          browserExecutable,
          composition: comp,
          inputProps: props,
          outputLocation: segPath,
          concurrency: 6,
          scale: SCALE,
          codec: 'prores',
          proResProfile: '4444',
          imageFormat: 'png',
          pixelFormat: 'yuva444p10le',
          frameRange: [seg.start, seg.end],
          overwrite: true,
          ffmpegOverride: pngFfmpegOverride,
        });
      }
      segFiles.push(segPath);
    }
    const listFile = path.join(segDir, 'concat.txt');
    const lines = segFiles.map((f) => `file '${f.replace(/\\/g, '/').replace(/'/g, "'\\''")}'`);
    fs.writeFileSync(listFile, lines.join('\n') + '\n', 'utf8');
    execFileSync('ffmpeg', [
      '-v', 'error', '-y',
      '-f', 'concat', '-safe', '0', '-i', listFile,
      '-c', 'copy', '-bsf:v', 'prores_metadata=colorspace=smpte170m', dst,
    ]);
    const got = probeNbFrames(dst);
    if (got !== comp.durationInFrames) {
      try { fs.unlinkSync(dst); } catch {}
      throw new Error(`concat frame count mismatch: got ${got}, want ${comp.durationInFrames}`);
    }
  } finally {
    fs.rmSync(segDir, {recursive: true, force: true});
  }
}

let browser = null;
try {
  browser = await openBrowser('chrome', {browserExecutable});
} catch {
  browser = null;
}

let done = 0;
try {
  for (const o of pick) {
    const comp = await selectComposition({serveUrl, id: 'Gfx', inputProps: o.p, puppeteerInstance: browser || undefined, browserExecutable});
    const name = `${o.id}_${o.kind}`;
    if (stills) {
      const atArr = Array.isArray(o.p.at) && o.p.at.length ? o.p.at : [0];
      const f = Math.min(comp.durationInFrames - 1, Math.max(0, Math.min(comp.durationInFrames - 20, Math.round((Math.max(...atArr) + 1.6) * comp.fps))));
      await renderStill({serveUrl, puppeteerInstance: browser || undefined, browserExecutable, composition: comp, inputProps: o.p, frame: f, imageFormat: 'png', output: path.join(OUT, 'stills', `${name}.png`)});
      continue;
    }
    if (DRAFT) {
      const dst = DRAFT === '1' ? path.join(OUT, `${o.id}_draft.mp4`) : DRAFT;
      fs.mkdirSync(path.dirname(path.resolve(dst)), {recursive: true});
      const t0 = Date.now();
      await renderMedia({
        serveUrl,
        puppeteerInstance: browser || undefined,
        browserExecutable,
        composition: comp,
        inputProps: o.p,
        outputLocation: dst,
        concurrency: 6,
        scale: 0.5,
        codec: 'h264',
        imageFormat: 'jpeg',
        jpegQuality: 85,
        pixelFormat: 'yuv420p',
        crf: 23,
        overwrite: true,
      });
      const sec = (Date.now() - t0) / 1000;
      console.log(`${o.id}_draft ${comp.durationInFrames}f ${sec.toFixed(1)}s -> ${dst}`);
      continue;
    }
    const dst = path.join(OUT, name + VER + '.mov');
    if (VER && fs.existsSync(dst)) { console.error(`${dst} exists: pick another OV_VERSION (files are never replaced)`); process.exit(1); }
    const t0 = Date.now();
    let mode = 'png';
    let segs = null;
    const pmode = String(o.p?.v3?.presentation_mode || '').toLowerCase();
    const skipHybridScan = ['lower', 'stat', 'quote', 'callout', 'words'].includes(o.kind)
      || ['overlay', 'footage-integrated', 'clean'].includes(pmode);
    if (!FORCE_PNG && !skipHybridScan) {
      try {
        segs = await detectSegments(comp, o.p, browser || undefined);
      } catch (err) {
        console.warn(`${name}: alpha scan failed (${err?.message || err}), falling back to full PNG`);
        segs = null;
      }
    }
    if (segs && segs.some((s) => s.type === 'jpeg')) {
      try {
        await renderHybrid(comp, o.p, dst, segs, browser || undefined);
        const jf = segs.filter((s) => s.type === 'jpeg').reduce((s, x) => s + (x.end - x.start + 1), 0);
        const jr = segs.filter((s) => s.type === 'jpeg').map((x) => `${x.start}-${x.end}`).join(',');
        mode = `hybrid(${Math.round((jf * 100) / comp.durationInFrames)}%jpg,${jr})`;
      } catch (err) {
        console.warn(`${name}: hybrid render failed (${err?.message || err}), falling back to full PNG`);
        await renderFullPng(comp, o.p, dst, browser || undefined);
        mode = 'png-fallback';
      }
    } else {
      await renderFullPng(comp, o.p, dst, browser || undefined);
    }
    const sec = (Date.now() - t0) / 1000;
    if (process.env.OV_LOG) fs.appendFileSync(process.env.OV_LOG, JSON.stringify({id: o.id, kind: o.kind, frames: comp.durationInFrames, seconds: sec, scale: SCALE, mode, file: dst}) + '\n');
    console.log(`${name}${VER} ${comp.durationInFrames}f ${sec.toFixed(0)}s [${mode}]  (${++done}/${pick.length})`);
  }
  console.log(`${pick.length} overlays done`);
} finally {
  if (browser) {
    try { await browser.close({silent: true}); } catch {}
  }
}
