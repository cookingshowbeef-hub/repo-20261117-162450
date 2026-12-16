"""Graphics engine adapter (V3): one job description, two renderers.

Remotion stays the main engine. HyperFrames (pinned in templates/hyperframes/package.json) is experimental: use it for a
graphic whose design is easier in HTML/CSS/GSAP, never as a silent replacement. Every output is verified (codec, alpha,
frame count, size) before it is reported as OK; nothing is overwritten.

GraphicsJob (JSON):
  {"id": "G06", "kind": "wall_v3", "engine": "remotion" | "hyperframes",
   "dur": 11.38, "fps": 30, "width": 1920, "height": 1080, "alpha": true,
   "p": {...},                       # remotion: the overlay props (overlays.json "p")
   "remotion_dir": ".../06_Graphics/remotion",   # remotion: the project holding render_ov.mjs
   "project": ".../C/G06",           # hyperframes: folder with index.html
   "out_dir": ".../render/ov", "version": 2}

  python -m docpipe.gfx_engines render <job.json>                  -> <out_dir>/<id>_<kind>[.vN].mov + verification
  python -m docpipe.gfx_engines verify <mov> <dur> [--fps 30] [--size 1920x1080] [--alpha]
  python -m docpipe.gfx_engines frames <mov> <out_dir> <id> <kind> [--at 0,25,50,75,100] [--peak SECONDS] [--like frames.json]
        QA frames (RGBA PNG, the names qa_frames.mjs uses) taken from a finished MOV: the way to QA a HyperFrames render.
"""
import glob, hashlib, json, os, shutil, subprocess, sys, tempfile

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE_REM = os.path.join(ENGINE, "templates", "remotion")
HF_BIN = os.path.join(ENGINE, "templates", "hyperframes", "node_modules", "hyperframes", "bin", "hyperframes.mjs")
# the npm .cmd shim breaks on non-ASCII folder names (Windows): the CLI is always started as `node <bin>`
HF_ENV = {"HYPERFRAMES_TELEMETRY": "0", "DO_NOT_TRACK": "1"}
BUNDLE_CACHE_ROOT = os.path.join(tempfile.gettempdir(), "docpipe_bundles")


def node_bin():
    """Find Node.js 20+ binary consistently across CLI, jobs, and adapter subprocesses."""
    from .ctx import setting
    cand = os.environ.get("REMOTION_NODE") or setting("REMOTION_NODE")
    if cand and os.path.isfile(cand):
        return cand
    pw = os.path.join(os.path.expanduser("~"), "AppData", "Local", "ms-playwright-go", "1.57.0", "node.exe")
    if os.path.isfile(pw):
        return pw
    return shutil.which("node") or "node"


def remotion_browser():
    """Shared Chrome headless shell bundled inside ENGINE/templates/remotion/node_modules/.remotion (or settings.env),
    so Remotion never re-downloads 131 MB or creates .remotion folders inside project directories."""
    from .ctx import setting
    for env_b in (os.environ.get("REMOTION_BROWSER"), setting("REMOTION_BROWSER")):
        if env_b and os.path.isfile(env_b):
            return env_b
    roots = [os.path.join(ENGINE_REM, "node_modules")]
    nm_cfg = setting("REMOTION_MODULES")
    if nm_cfg and os.path.isdir(nm_cfg):
        roots.append(nm_cfg)
    for nm in roots:
        direct = os.path.join(nm, ".remotion", "chrome-headless-shell", "win64",
                              "chrome-headless-shell-win64", "chrome-headless-shell.exe")
        if os.path.isfile(direct):
            return direct
        rem_dot = os.path.join(nm, ".remotion")
        if os.path.isdir(rem_dot):
            for pat in ("**/chrome-headless-shell.exe", "**/chrome-headless-shell", "**/chrome.exe"):
                for h in glob.glob(os.path.join(glob.escape(rem_dot), pat), recursive=True):
                    if os.path.isfile(h):
                        return h
    return None


def remotion_env(base=None, remotion_dir=None, serve_url=None):
    env = dict(os.environ if base is None else base)
    br = remotion_browser()
    if br and not env.get("REMOTION_BROWSER"):
        env["REMOTION_BROWSER"] = br
    if remotion_dir:
        env["REMOTION_DIR"] = os.path.abspath(remotion_dir)
    if serve_url:
        env["OV_SERVE_URL"] = os.path.abspath(serve_url)
    return env


def _job_mode(job):
    r = job.get("route") or {}
    mode = job.get("mode") or r.get("mode")
    if not mode and job.get("remotion_dir"):
        fj = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(job["remotion_dir"]))), "04_Scripts_Code", "film.json")
        if os.path.exists(fj):
            try:
                mode = json.load(open(fj, encoding="utf-8")).get("gfx_routing")
            except Exception:
                pass
    return str(mode or "").lower()


def bundle_remotion(remotion_dir, out_dir):
    """Pre-bundle a film's Remotion project once into out_dir (shared across a runjob batch)."""
    os.makedirs(out_dir, exist_ok=True)
    env = remotion_env(remotion_dir=remotion_dir)
    env["OV_BUNDLE_ONLY"] = os.path.abspath(out_dir)
    r = subprocess.run([node_bin(), os.path.join(ENGINE_REM, "render_ov.mjs")], cwd=remotion_dir, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"remotion bundle failed (exit {r.returncode}): {(r.stderr or r.stdout)[-400:]}")
    return os.path.abspath(out_dir)


def _remotion_src_hash(remotion_dir):
    h = hashlib.sha256()
    src = os.path.join(remotion_dir, "src")
    for root, dirs, files in os.walk(src):
        dirs.sort()
        for fn in sorted(files):
            if fn.endswith(".bak") or ".bak_" in fn:
                continue
            fp = os.path.join(root, fn)
            rel = os.path.relpath(fp, src).replace("\\", "/")
            h.update(rel.encode("utf-8") + b"\0")
            try:
                h.update(open(fp, "rb").read())
            except OSError:
                pass
            h.update(b"\0")
    for pkg in (os.path.join(remotion_dir, "package.json"), os.path.join(ENGINE_REM, "package.json")):
        if os.path.isfile(pkg):
            h.update(open(pkg, "rb").read() + b"\0")
    return h.hexdigest()[:14]


def _sync_public_dir(src_pub, dst_pub):
    """Incrementally sync remotion/public into a cached bundle's public/ folder in <10 ms (mtime + size)."""
    if not os.path.isdir(src_pub):
        return
    os.makedirs(dst_pub, exist_ok=True)
    live = set()
    for root, _, files in os.walk(src_pub):
        rel_root = os.path.relpath(root, src_pub)
        target_root = dst_pub if rel_root == "." else os.path.join(dst_pub, rel_root)
        for fn in files:
            s_fp = os.path.join(root, fn)
            d_fp = os.path.join(target_root, fn)
            live.add(os.path.normcase(os.path.abspath(d_fp)))
            try:
                ss = os.stat(s_fp)
                ds = os.stat(d_fp) if os.path.exists(d_fp) else None
                if ds is None or ds.st_size != ss.st_size or int(ds.st_mtime) != int(ss.st_mtime):
                    os.makedirs(target_root, exist_ok=True)
                    shutil.copy2(s_fp, d_fp)
            except OSError:
                pass
    for root, _, files in os.walk(dst_pub, topdown=False):
        for fn in files:
            d_fp = os.path.join(root, fn)
            if os.path.normcase(os.path.abspath(d_fp)) not in live:
                try:
                    os.remove(d_fp)
                except OSError:
                    pass


def ensure_bundle(remotion_dir):
    """Persistent incremental Remotion bundle cache keyed by project path + src/ hash.
    Hits return in ~0.01s (syncing public/ changes incrementally without re-running Webpack)."""
    rem_abs = os.path.abspath(remotion_dir)
    if not os.path.isdir(os.path.join(rem_abs, "src")):
        return None
    prj_key = hashlib.sha256(os.path.normcase(rem_abs).encode("utf-8")).hexdigest()[:10]
    src_key = _remotion_src_hash(rem_abs)
    os.makedirs(BUNDLE_CACHE_ROOT, exist_ok=True)
    target = os.path.join(BUNDLE_CACHE_ROOT, f"{prj_key}_{src_key}")
    if os.path.isfile(os.path.join(target, "index.html")):
        _sync_public_dir(os.path.join(rem_abs, "public"), os.path.join(target, "public"))
        try:
            os.utime(target, None)
        except OSError:
            pass
        return target
    tmp = f"{target}.tmp_{os.getpid()}"
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        bundle_remotion(rem_abs, tmp)
        if os.path.isfile(os.path.join(target, "index.html")):
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            try:
                os.replace(tmp, target)
            except OSError:
                if not os.path.isfile(os.path.join(target, "index.html")):
                    shutil.copytree(tmp, target, dirs_exist_ok=True)
                shutil.rmtree(tmp, ignore_errors=True)
    finally:
        if os.path.exists(tmp):
            shutil.rmtree(tmp, ignore_errors=True)
    # Prune older bundles for the same project (keep 2 newest)
    siblings = []
    for fn in os.listdir(BUNDLE_CACHE_ROOT):
        if fn.startswith(prj_key + "_") and ".tmp_" not in fn:
            full = os.path.join(BUNDLE_CACHE_ROOT, fn)
            try:
                siblings.append((os.path.getmtime(full), full))
            except OSError:
                pass
    for _, old_dir in sorted(siblings, reverse=True)[2:]:
        shutil.rmtree(old_dir, ignore_errors=True)
    return target


def render_draft(job, dst, serve_url=None):
    """Fast half-res H.264 MP4 preview into 06_Graphics/jobs/<id>_draft.mp4. Never writes .vN or touches render/ov."""
    tmp = tempfile.mkdtemp(prefix="gfxdraft_")
    try:
        if not serve_url and job.get("remotion_dir"):
            try:
                serve_url = ensure_bundle(job["remotion_dir"])
            except Exception:
                serve_url = None
        row = {"id": job["id"], "kind": job["kind"], "gfx": job.get("gfx", job["kind"]),
               "p": dict(job["p"], kind=job["kind"], dur=job["dur"])}
        if job.get("route"):
            row["route"] = job["route"]
        json.dump([row], open(os.path.join(tmp, "overlays.json"), "w", encoding="utf-8"), ensure_ascii=False)
        env = remotion_env(remotion_dir=job["remotion_dir"], serve_url=serve_url)
        env.update(DOC_OUT=tmp, OV_OUT=os.path.dirname(os.path.abspath(dst)), OV_DRAFT=os.path.abspath(dst))
        r = subprocess.run([node_bin(), os.path.join(ENGINE_REM, "render_ov.mjs"), job["id"]],
                           cwd=job["remotion_dir"], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return {"status": "DRAFT" if r.returncode == 0 and os.path.isfile(dst) else "FAIL",
                "file": dst, "rc": r.returncode, "stderr": (r.stderr or "")[-400:] if r.returncode else ""}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def out_path(job):
    v = f".v{job['version']}" if job.get("version") else ""
    return os.path.join(job["out_dir"], f"{job['id']}_{job['kind']}{v}.mov")


def probe(mov):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames", "-of", "json", mov],
                       capture_output=True, text=True)
    s = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
    return s


def alpha_used(mov, at=0.5, s=None):
    """Fraction of transparent pixels in the middle frame (None if it cannot be read). A yuva pix_fmt alone does not prove
    the alpha is used: an opaque full-screen graphic is yuva too."""
    try:
        import numpy as np
        s = s or probe(mov)
        w, h = int(s["width"]), int(s["height"])
        n = int(s.get("nb_frames") or 0)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mov, "-vf", f"select=eq(n\\,{max(0, int(n * at))})", "-frames:v", "1",
                              "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True).stdout
        a = np.frombuffer(raw, np.uint8).reshape(h, w, 4)[..., 3]
        return float((a < 8).mean())
    except Exception:
        return None


def verify(mov, dur, fps=30, size=(1920, 1080), alpha=True):
    """-> {status: OK | FAIL, checks...}. Frame count must equal round(dur*fps) (+-1 for rounding of the engine)."""
    if not os.path.exists(mov):
        return {"status": "FAIL", "why": "no file", "file": mov}
    s = probe(mov)
    want = round(dur * fps)
    got_raw = str(s.get("nb_frames") or "0")
    got = int(got_raw) if got_raw.isdigit() else 0
    parts = str(s.get("r_frame_rate") or "0/1").split("/")
    num = float(parts[0] or 0)
    den = float(parts[1] if len(parts) > 1 and float(parts[1] or 0) != 0 else 1)
    checks = {
        "codec": s.get("codec_name") == "prores" and "4444" in (s.get("profile") or ""),
        "alpha_channel": (not alpha) or (s.get("pix_fmt", "").startswith("yuva")),
        "size": (int(s.get("width") or 0), int(s.get("height") or 0)) == tuple(size),
        "fps": abs(num / den - fps) < 0.01,
        "frames": abs(got - want) <= 1,
    }
    rep = {"status": "OK" if all(checks.values()) else "FAIL", "file": mov, "checks": checks, "frames": got, "want_frames": want,
           "pix_fmt": s.get("pix_fmt"), "transparent_mid": alpha_used(mov, s=s)}
    return rep


def _gate_block(job):
    if os.environ.get("DOC_GATE") == "1":
        return None
    r = job.get("route") or {}
    v3 = (job.get("p") or {}).get("v3") or {}
    mode = job.get("mode") or r.get("mode")
    if not mode and job.get("remotion_dir"):
        fj = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(job["remotion_dir"]))), "04_Scripts_Code", "film.json")
        if os.path.exists(fj):
            try:
                mode = json.load(open(fj, encoding="utf-8")).get("gfx_routing")
            except Exception:
                pass
    if str(mode or "").lower() != "v3":
        return None
    lvl = r.get("level") or v3.get("design_level") or 0
    if r.get("state") == "NEEDS_DESIGN" or (isinstance(lvl, (int, float)) and lvl >= 3):
        gid = job.get("id", "<id>")
        return (f"V3 quality gate: {gid} (L{lvl}, state={r.get('state') or 'unknown'}) cannot be rendered directly via gfx_engines.\n"
                f"Run through the gate: python doc.py <prj> runjob {gid}  (or python doc.py <prj> gfx {gid})")
    return None


def render(job, log_fh=None):
    """job = {id, kind, engine, dur, fps, width, height, alpha, p, remotion_dir, out_dir, version, project?}.
    Writes <out_dir>/<id>_<kind>[.v<version>].mov and verifies it. Returns verify()'s dict (or status=FAIL)."""
    blk = _gate_block(job)
    if blk:
        if log_fh is not None:
            return {"status": "FAIL", "why": blk}
        sys.exit(blk)
    dst = out_path(job)
    if os.path.exists(dst):
        msg = f"{dst} exists: pick another version (files are never replaced)"
        if log_fh is not None:
            return {"status": "FAIL", "why": msg, "file": dst}
        sys.exit(msg)
    os.makedirs(job["out_dir"], exist_ok=True)
    eng = job.get("engine", "remotion")
    out_kw = {"stdout": log_fh, "stderr": subprocess.STDOUT} if log_fh is not None else {}
    if eng == "remotion":
        # render_ov.mjs reads overlays.json from $DOC_OUT and writes $OV_OUT/<id>_<kind>.v$OV_VERSION.mov
        tmp = tempfile.mkdtemp(prefix="gfxjob_")
        try:
            row = {"id": job["id"], "kind": job["kind"], "gfx": job.get("gfx", job["kind"]), "p": dict(job["p"], kind=job["kind"], dur=job["dur"])}
            if job.get("route"):
                row["route"] = job["route"]
            json.dump([row], open(os.path.join(tmp, "overlays.json"), "w", encoding="utf-8"), ensure_ascii=False)
            is_v3 = _job_mode(job) == "v3"
            env = remotion_env(remotion_dir=job["remotion_dir"] if is_v3 else None, serve_url=job.get("serve_url"))
            env.update(DOC_OUT=tmp, OV_OUT=job["out_dir"], DOC_GATE="1")
            if job.get("version"):
                env["OV_VERSION"] = str(job["version"])
            script = os.path.join(ENGINE_REM, "render_ov.mjs") if is_v3 else "render_ov.mjs"
            r = subprocess.run([node_bin(), script, job["id"]], cwd=job["remotion_dir"], env=env, **out_kw)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    elif eng == "hyperframes":
        if not os.path.exists(HF_BIN):
            sys.exit(f"HyperFrames is not installed: cd templates/hyperframes && npm install  ({HF_BIN})")
        args = [node_bin(), HF_BIN, "render", job["project"], "--format", "mov", "-o", dst, "--quiet"]
        if tuple(job.get("size", (job.get("width", 1920), job.get("height", 1080)))) == (3840, 2160):
            args[5:5] = ["--resolution", "landscape-4k"]
        r = subprocess.run(args, env=dict(os.environ, **HF_ENV), **out_kw)
    else:
        sys.exit(f"unknown engine {eng!r} (remotion | hyperframes)")
    if r.returncode:
        return {"status": "FAIL", "why": f"{eng} exit {r.returncode}", "file": dst}
    return verify(dst, job["dur"], job.get("fps", 30), (job.get("width", 1920), job.get("height", 1080)), job.get("alpha", True))


def frames(mov, out_dir, gid, kind, at=(0, 25, 50, 75, 100), peak=None, picks=None):
    """QA frames from a MOV: <id>_<kind>__p000.png ... (+ __peak.png at `peak` seconds), RGBA. `picks` ({tag: frame}, e.g. the
    frames.json qa_frames.mjs wrote for the Remotion version) takes the very same frames, for an A/B/C comparison."""
    os.makedirs(out_dir, exist_ok=True)
    s = probe(mov)
    n_raw = str(s.get("nb_frames") or "0")
    n = int(n_raw) if n_raw.isdigit() else 0
    if n <= 0:
        raise RuntimeError(f"cannot extract QA frames from {mov}: 0 frames")
    parts = str(s.get("r_frame_rate") or "30/1").split("/")
    fps = float(parts[0] or 30) / float(parts[1] if len(parts) > 1 and float(parts[1] or 0) != 0 else 1)
    if picks:
        picks = {t: max(0, min(n - 1, int(f))) for t, f in picks.items()}
    else:
        picks = {f"p{a:03d}": max(0, min(n - 1, round((n - 1) * a / 100))) for a in at}
    if peak is not None and "peak" not in picks:
        picks["peak"] = max(0, min(n - 1, round(peak * fps)))
    out = []
    for tag, f in picks.items():
        dst = os.path.join(out_dir, f"{gid}_{kind}__{tag}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mov, "-vf", f"select=eq(n\\,{f})", "-frames:v", "1", "-pix_fmt", "rgba", dst], check=True)
        out.append(dst)
    return out


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")
    if not a:
        sys.exit(__doc__)
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    if a[0] == "render":
        rep = render(json.load(open(a[1], encoding="utf-8")))
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        sys.exit(0 if rep.get("status") == "OK" else 1)
    elif a[0] == "verify":
        w, h = map(int, opt("--size", "1920x1080").split("x"))
        rep = verify(a[1], float(a[2]), int(opt("--fps", 30)), (w, h), "--alpha" in a)
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        sys.exit(0 if rep.get("status") == "OK" else 1)
    elif a[0] == "frames":
        at = tuple(int(x) for x in opt("--at", "0,25,50,75,100").split(","))
        pk, like = opt("--peak"), opt("--like")     # --like <frames.json>: the same frames as that Remotion QA run
        picks = json.load(open(like, encoding="utf-8"))[a[3]]["frames"] if like else None
        for f in frames(a[1], a[2], a[3], a[4], at, float(pk) if pk else None, picks):
            print(f)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
