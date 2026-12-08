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
import json, os, subprocess, sys, tempfile

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HF_BIN = os.path.join(ENGINE, "templates", "hyperframes", "node_modules", "hyperframes", "bin", "hyperframes.mjs")
# the npm .cmd shim breaks on non-ASCII folder names (Windows): the CLI is always started as `node <bin>`
HF_ENV = {"HYPERFRAMES_TELEMETRY": "0", "DO_NOT_TRACK": "1"}


def out_path(job):
    v = f".v{job['version']}" if job.get("version") else ""
    return os.path.join(job["out_dir"], f"{job['id']}_{job['kind']}{v}.mov")


def probe(mov):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames", "-of", "json", mov],
                       capture_output=True, text=True)
    s = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
    return s


def alpha_used(mov, at=0.5):
    """Fraction of transparent pixels in the middle frame (None if it cannot be read). A yuva pix_fmt alone does not prove
    the alpha is used: an opaque full-screen graphic is yuva too."""
    try:
        import numpy as np
        s = probe(mov)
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
    got = int(s.get("nb_frames") or 0)
    num, den = (s.get("r_frame_rate") or "0/1").split("/")
    checks = {
        "codec": s.get("codec_name") == "prores" and "4444" in (s.get("profile") or ""),
        "alpha_channel": (not alpha) or (s.get("pix_fmt", "").startswith("yuva")),
        "size": (int(s.get("width", 0)), int(s.get("height", 0))) == tuple(size),
        "fps": abs(float(num) / float(den or 1) - fps) < 0.01,
        "frames": abs(got - want) <= 1,
    }
    rep = {"status": "OK" if all(checks.values()) else "FAIL", "file": mov, "checks": checks, "frames": got, "want_frames": want,
           "pix_fmt": s.get("pix_fmt"), "transparent_mid": alpha_used(mov)}
    return rep


def render(job):
    dst = out_path(job)
    if os.path.exists(dst):
        sys.exit(f"{dst} exists: pick another version (files are never replaced)")
    os.makedirs(job["out_dir"], exist_ok=True)
    eng = job.get("engine", "remotion")
    if eng == "remotion":
        # render_ov.mjs reads overlays.json from $DOC_OUT and writes $OV_OUT/<id>_<kind>.v$OV_VERSION.mov
        tmp = tempfile.mkdtemp(prefix="gfxjob_")
        row = {"id": job["id"], "kind": job["kind"], "gfx": job.get("gfx", job["kind"]), "p": dict(job["p"], kind=job["kind"], dur=job["dur"])}
        json.dump([row], open(os.path.join(tmp, "overlays.json"), "w", encoding="utf-8"), ensure_ascii=False)
        env = dict(os.environ, DOC_OUT=tmp, OV_OUT=job["out_dir"])
        if job.get("version"):
            env["OV_VERSION"] = str(job["version"])
        r = subprocess.run(["node", "render_ov.mjs", job["id"]], cwd=job["remotion_dir"], env=env)
    elif eng == "hyperframes":
        if not os.path.exists(HF_BIN):
            sys.exit(f"HyperFrames is not installed: cd templates/hyperframes && npm install  ({HF_BIN})")
        args = ["node", HF_BIN, "render", job["project"], "--format", "mov", "-o", dst, "--quiet"]
        if tuple(job.get("size", (job.get("width", 1920), job.get("height", 1080)))) == (3840, 2160):
            args[5:5] = ["--resolution", "landscape-4k"]
        r = subprocess.run(args, env=dict(os.environ, **HF_ENV))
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
    n = int(s.get("nb_frames") or 0)
    num, den = (s.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den)
    if picks:
        picks = {t: min(n - 1, int(f)) for t, f in picks.items()}
    else:
        picks = {f"p{a:03d}": min(n - 1, round((n - 1) * a / 100)) for a in at}
    if peak is not None and "peak" not in picks:
        picks["peak"] = min(n - 1, round(peak * fps))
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
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[0] == "render":
        print(json.dumps(render(json.load(open(a[1], encoding="utf-8"))), ensure_ascii=False, indent=1))
    elif a[0] == "verify":
        w, h = map(int, opt("--size", "1920x1080").split("x"))
        print(json.dumps(verify(a[1], float(a[2]), int(opt("--fps", 30)), (w, h), "--alpha" in a), ensure_ascii=False, indent=1))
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
