"""Visual QA for the graphics (V3): contact sheets from many frames, pixel regression, safe-area and readability checks.

  python tools/gfx_qa.py sheet <frames_dir> [--bg checker|grey|<image>] [--cols 6]   one row per graphic (0/25/50/75/100 %, peak)
                                                                                     -> <frames_dir>/sheets/<id>.jpg + _all_N.jpg
  python tools/gfx_qa.py diff <frames_a> <frames_b> [--tol 2]                         pixel regression: same file names, max |a-b|
  python tools/gfx_qa.py check <frames_dir> [--safe 0.05] [--title-safe 0.10]         alpha outside the action-safe area,
                                                                                     ink touching the frame edge (clipped text),
                                                                                     contrast of the drawn pixels vs. a mid scene
  python tools/gfx_qa.py compare <out.jpg> <dirA> <dirB> [<dirC> ...] --ids G04,G06  A/B/C rows side by side per graphic
  python tools/gfx_qa.py proxy <mov> <out.mp4> [--bg checker|<clip>|<image>] [--at s] small H.264 review proxy of an alpha graphic, over
                                                                                     the moving footage it sits on (--at: clip in-point)

frames_dir holds <id>_<kind>__<tag>.png written by qa_frames.mjs (Remotion) or the HyperFrames adapter, plus frames.json.
Nothing here decides PASS on its own: it produces the evidence and the automatic blockers (clipping, safe area, overflow
warnings, missing fonts/assets). The design score is filled in by a person/Claude after looking at the sheets and the proxy.
"""
import glob, json, os, re, subprocess, sys

import cv2
import numpy as np

TAGS = ["p000", "p025", "p050", "p075", "p100", "peak"]


def imread(p, flags=cv2.IMREAD_UNCHANGED):
    return cv2.imdecode(np.fromfile(p, np.uint8), flags)


def imwrite(p, img, q=88):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    ext = os.path.splitext(p)[1]
    cv2.imencode(ext, img, [cv2.IMWRITE_JPEG_QUALITY, q] if ext == ".jpg" else [])[1].tofile(p)


_BG_CACHE = {}


def background(kind, w, h):
    key = (kind, w, h)
    if key in _BG_CACHE:
        return _BG_CACHE[key].copy()
    if kind == "grey":
        out = np.full((h, w, 3), 96, np.uint8)
    elif kind in ("checker", None):
        y, x = np.mgrid[0:h, 0:w]
        c = (((x // 40) + (y // 40)) % 2).astype(np.uint8)
        out = np.dstack([58 + 26 * c] * 3).astype(np.uint8)
    else:
        if not os.path.isfile(kind):
            sys.exit(f"background file not found: {kind}")
        ext = os.path.splitext(kind)[1].lower()
        if ext in (".mp4", ".mov", ".mkv", ".webm", ".avi"):
            cap = cv2.VideoCapture(kind)
            ok, img = cap.read()
            cap.release()
            if not ok or img is None:
                sys.exit(f"cannot read video frame from background: {kind}")
        else:
            img = imread(kind, cv2.IMREAD_COLOR)
            if img is None:
                sys.exit(f"cannot decode background image: {kind}")
        out = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    if len(_BG_CACHE) > 16:
        _BG_CACHE.clear()
    _BG_CACHE[key] = out
    return out.copy()


def over(rgba, bg):
    if rgba.shape[2] == 3:
        return rgba
    a = rgba[:, :, 3:4].astype(np.float32) / 255
    return (rgba[:, :, :3] * a + bg * (1 - a)).astype(np.uint8)


def groups(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(glob.escape(d), "*__*.png"))):
        m = re.match(r"(.+?)__(\w+)\.png$", os.path.basename(f))
        if m:
            out.setdefault(m.group(1), {})[m.group(2)] = f
    return out


def label(img, text, scale=0.52):
    """Add a padded header strip ABOVE the tile so labels never cover top-left kickers or safe-area typography."""
    bar_h = 26
    bar = np.full((bar_h, img.shape[1], 3), (22, 24, 28), np.uint8)
    cv2.putText(bar, text[:64], (10, 18), cv2.FONT_HERSHEY_SIMPLEX, scale, (60, 230, 255), 1, cv2.LINE_AA)
    bar[-1:, :] = (48, 52, 58)
    return np.vstack([bar, img])


def tag_order(files):
    """tile order: the classic 0/25/50/75/100 %/peak tags when the frames have them, else the QA_TIMES tags (t11_0 = 11.0 s) by time"""
    if any(t in files for t in TAGS):
        return list(TAGS)
    sec = lambda t: (lambda m: float(f"{m[1]}.{m[2]}") if m else 1e9)(re.match(r"t(\d+)_(\d+)$", t))
    return sorted(files, key=sec)


def row(files, bg, tw=480, th=270, name="", stats=None, per=6):
    """one graphic: tiles in tag_order, wrapped to lines of `per` tiles (padding is grey, not a frame). stats (dict) gets
    tiles / missing / unreadable / empty (fully transparent frames: normal before a fade-in, listed for the reader)."""
    tiles, st = [], {"tiles": 0, "missing": [], "unreadable": [], "empty": []}
    for i, t in enumerate(tag_order(files)):
        im = imread(files[t]) if t in files else None
        if t not in files:
            st["missing"].append(t)
            tile = np.zeros((th, tw, 3), np.uint8)
        elif im is None or im.ndim != 3:
            st["unreadable"].append(t)
            tile = np.zeros((th, tw, 3), np.uint8)
        else:
            if im.shape[2] == 4 and int(im[:, :, 3].max()) == 0:
                st["empty"].append(t)
            im = over(im, background(bg, im.shape[1], im.shape[0]))
            tile = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
            st["tiles"] += 1
        tt = re.sub(r"^t(\d+)_(\d+)$", r"\1.\2 s", t)  # QA_TIMES tag t11_0 -> "11.0 s"
        tiles.append(label(tile, f"{name} | {tt}" if i == 0 else tt, 0.52))
    pad_h = tiles[0].shape[0] if tiles else (th + 26)
    while len(tiles) % per:
        tiles.append(np.full((pad_h, tw, 3), 40, np.uint8))
    if stats is not None:
        stats.update(st)
    return np.vstack([np.hstack(tiles[i:i + per]) for i in range(0, len(tiles), per)])


def sheet(d, bg="checker", per=6):
    """contact sheets + sheets/sheet.json. Returns the number of graphics whose sheet is not usable (no readable frame,
    or a frame missing / unreadable): the runner reports the sheet as failed then, apart from the render."""
    g = groups(d)
    rows, report = [], {}
    for name, files in g.items():
        st = {}
        r = row(files, bg, name=name, stats=st, per=per)
        st["usable"] = st["tiles"] > 0 and not st["missing"] and not st["unreadable"]
        report[name] = st
        imwrite(os.path.join(d, "sheets", f"{name}.jpg"), r)
        rows.append(r)
    w = max((r.shape[1] for r in rows), default=0)
    rows = [r if r.shape[1] == w else np.hstack([r, np.full((r.shape[0], w - r.shape[1], 3), 40, np.uint8)]) for r in rows]
    for i in range(0, len(rows), per):
        imwrite(os.path.join(d, "sheets", f"_all_{i // per + 1}.jpg"), np.vstack(rows[i:i + per]))
    os.makedirs(os.path.join(d, "sheets"), exist_ok=True)
    bad = [n for n, st in report.items() if not st["usable"]]
    json.dump({"graphics": report, "usable": not bad and bool(report)}, open(os.path.join(d, "sheets", "sheet.json"), "w", encoding="utf-8"), indent=1)
    print(f"sheet: {len(rows)} graphics -> {os.path.join(d, 'sheets')}" + (f"; NOT USABLE: {', '.join(bad)}" if bad else ""))
    for n, st in report.items():
        if st["missing"] or st["unreadable"] or st["empty"]:
            print(f"  {n}: {st['tiles']} frames, missing {st['missing']}, unreadable {st['unreadable']}, empty (transparent) {st['empty']}")
    return len(bad) if report else 1


def diff(a, b, tol=2):
    fa = {os.path.basename(f): f for f in glob.glob(os.path.join(glob.escape(a), "*.png"))}
    fb = {os.path.basename(f): f for f in glob.glob(os.path.join(glob.escape(b), "*.png"))}
    same, changed, missing = 0, [], sorted(set(fa) ^ set(fb))
    for n in sorted(set(fa) & set(fb)):
        rx, ry = imread(fa[n]), imread(fb[n])
        if rx is None or ry is None:
            changed.append((n, "unreadable")); continue
        x, y = rx.astype(np.int16), ry.astype(np.int16)
        if x.shape != y.shape:
            changed.append((n, "shape")); continue
        if x.ndim == 3 and x.shape[2] == 4:
            # Premultiply / zero RGB where both alphas are 0 so invisible transparent RGB garbage never triggers false diffs
            both_zero = (x[..., 3] == 0) & (y[..., 3] == 0)
            if both_zero.any():
                x = x.copy(); y = y.copy()
                x[both_zero, :3] = 0; y[both_zero, :3] = 0
        d_arr = np.abs(x - y)
        m = int(d_arr.max())
        if m > tol:
            px = int(((d_arr.max(axis=2) if d_arr.ndim == 3 else d_arr) > tol).sum())
            changed.append((n, f"max {m}, {px} px"))
        else:
            same += 1
    print(f"diff: {same} identical (tol {tol}), {len(changed)} changed, {len(missing)} only in one side")
    for n, why in changed:
        print("  ~", n, why)
    for n in missing:
        print("  ?", n)
    return changed, missing


BLOCK = ("TEXT_CLIPPED", "FIT_OVERFLOW", "FONT_MISSING", "MISSING_ASSET", "IMAGE_LOAD_FAILED", "IMAGE_DECODE_FAILED", "UNKNOWN_VARIANT", "NEEDS_DESIGN")


def check(d, safe=0.05, title_safe=0.10):
    """Blockers come from the renderer's probe (qa_frames.mjs collects them in frames.json: TEXT_CLIPPED = a text box past the
    frame, FIT_OVERFLOW = text that did not fit its box even at the minimum size, FONT_MISSING, MISSING_ASSET; SAFE_AREA =
    text outside the title-safe area, a warning). Advisory from the pixels: hard edges in the outer 1 % of the frame on a
    graphic that is not full-bleed (smooth scrims do not count) - look at the sheet."""
    g, fj = groups(d), {}
    if os.path.exists(os.path.join(d, "frames.json")):
        fj = json.load(open(os.path.join(d, "frames.json"), encoding="utf-8"))
    report = {}
    for name, files in g.items():
        gid = name.split("_")[0]
        block, warn = [], []
        for msg in (fj.get(gid, {}) or {}).get("warn", []):
            (block if any(b in msg for b in BLOCK) else warn).append(msg)
        for t in ("peak", "p075"):
            if t not in files:
                continue
            im = imread(files[t])
            if im is None or im.ndim != 3 or im.shape[2] < 4 or (im[:, :, 3] > 250).mean() > 0.92:
                continue
            comp = over(im, background("grey", im.shape[1], im.shape[0]))
            e = cv2.Canny(cv2.cvtColor(comp, cv2.COLOR_BGR2GRAY), 60, 160)
            b = max(4, int(im.shape[1] * 0.01))
            if max(e[:, :b].mean(), e[:, -b:].mean(), e[:b, :].mean(), e[-b:, :].mean()) > 4:
                warn.append(f"{t}: hard edges at the frame border (look)")
        report[name] = {"block": block, "warn": warn}
        s = "BLOCK " + "; ".join(block[:2]) if block else ("warn " + "; ".join(warn[:2]) if warn else "OK")
        print(f"{name:28s} {s}")
    os.makedirs(d, exist_ok=True)
    json.dump(report, open(os.path.join(d, "qa_auto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return report


def compare(out, dirs, ids, bg="checker"):
    rows = []
    for gid in [x.strip() for x in ids if x.strip()]:
        for tag, d in zip("ABCDEFG", dirs):
            g = {k: v for k, v in groups(d).items() if k.split("_")[0] == gid}
            if not g:
                continue
            name, files = next(iter(g.items()))
            rows.append(row(files, bg, name=f"{tag} {name}"))
    if not rows:
        sys.exit(f"compare: no matching frames found for ids={ids} in {dirs}")
    imwrite(out, np.vstack(rows))
    print(f"compare: {len(rows)} rows -> {out}")


def _clip_duration(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                           capture_output=True, text=True)
        return float((r.stdout or "0").strip() or 0)
    except Exception:
        return 0.0


def proxy(mov, out, bg="checker", at=0.0):
    """H.264 review proxy, 960x540, over a checker or the real footage (review only; never the film's final render)."""
    ff = "ffmpeg"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if bg not in ("checker", "none") and not os.path.isfile(bg):
        sys.exit(f"proxy --bg: file not found: {bg}")
    if os.path.isfile(bg):                       # footage under the graphic: looped when shorter, cut at the graphic's length
        if bg.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            src = ["-loop", "1", "-i", bg]
        else:
            dur = _clip_duration(bg)
            safe_at = (max(0.0, float(at)) % max(0.1, dur - 0.1)) if dur > 0.2 else 0.0
            src = ["-stream_loop", "-1", "-ss", f"{safe_at:.2f}", "-i", bg]
        flt = ("[1:v]scale=960:540:force_original_aspect_ratio=increase,crop=960:540,setsar=1,fps=30,format=rgb24[b];"
               "[0:v]scale=960:540,setsar=1,fps=30,format=rgba[f];[b][f]overlay=shortest=1:format=rgb")
        subprocess.run([ff, "-y", "-v", "error", "-i", mov, *src, "-filter_complex", flt, "-an", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", out], check=True)
        print("proxy over footage ->", out)
        return
    flt = ("color=c=0x3a3a3a:s=960x540,geq=r='if(mod(floor(X/24)+floor(Y/24),2),76,54)':g='if(mod(floor(X/24)+floor(Y/24),2),76,54)':b='if(mod(floor(X/24)+floor(Y/24),2),76,54)',format=rgb24[b];"
           "[0:v]scale=960:540,format=rgba[f];[b][f]overlay=shortest=1:format=rgb"
           if bg == "checker" else "[0:v]scale=960:540")
    subprocess.run([ff, "-y", "-v", "error", "-i", mov, "-filter_complex", flt, "-an", "-c:v", "libx264", "-crf", "24", "-pix_fmt", "yuv420p", out], check=True)
    print("proxy ->", out)


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    if not a:
        sys.exit(__doc__)
    if a[0] == "sheet":
        sys.exit(2 if sheet(a[1], opt("--bg", "checker"), int(opt("--cols", 6))) else 0)
    elif a[0] == "diff":
        ch, mi = diff(a[1], a[2], int(opt("--tol", 2)))
        sys.exit(1 if ch or mi else 0)
    elif a[0] == "check":
        rep = check(a[1], float(opt("--safe", 0.05)), float(opt("--title-safe", 0.10)))
        sys.exit(1 if any(v.get("block") for v in rep.values()) else 0)
    elif a[0] == "compare":
        skip_vals = {opt("--ids"), opt("--bg")}
        dirs = [x for x in a[2:] if not x.startswith("--") and x not in skip_vals]
        compare(a[1], dirs, (opt("--ids", "") or "").split(","), opt("--bg", "checker"))
    elif a[0] == "proxy":
        proxy(a[1], a[2], opt("--bg", "checker"), float(opt("--at", 0)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
