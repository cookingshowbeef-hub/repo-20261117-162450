"""Check the whole plan in one pass before `build`, printing only the problems.

  doc.py <prj> lint

Runs timeline, overlays and edit into a scratch folder (05_Renders is not touched), keeps going after a stage fails
when the next stage still has its input, then checks that every picture and music file the plan names is on disk.
Prints the ERROR / warning lines and one summary line per stage; exits 1 when anything must be fixed.
Use it after each round of edits to the template or the specs, and run `build` once it is clean.
"""
import glob, io, json, os, re, shutil, sys, tempfile
from contextlib import redirect_stdout
from . import timeline, overlays, edit
from .ctx import BGM_VAULT, tc
from .gfxplan import routing_mode

KEEP = re.compile(r"ERROR|warning|^\s*!|unfilled|not in the transcript|missing|overlaps|NEEDS_DESIGN", re.I)
VAULT = BGM_VAULT                                     # DOCPIPE_BGM in ~/.docpipe/settings.env


class Buf(io.StringIO):
    def reconfigure(self, **kw):                 # the steps call sys.stdout.reconfigure(encoding=...)
        pass


def stage(P, name, fn, tail=1):
    buf = Buf()
    err = None
    try:
        with redirect_stdout(buf):
            fn(P, [])
    except SystemExit as e:
        err = e.code if isinstance(e.code, str) else None
        err = err or "failed"
    except Exception as e:                       # a crash in a spec module is a problem to report, not a traceback to read
        err = f"{type(e).__name__}: {e}"
    out = buf.getvalue().splitlines()
    probs = [l.strip() for l in out if KEEP.search(l)]
    summary = " | ".join([l.strip() for l in out if l.strip() and not KEEP.search(l)][-tail:])
    return err, probs, summary


def media(P):
    errs = []
    codes = {f"{m.group(1)}:{m.group(2)}" if m.group(1) else f"lk:{m.group(3)}"
             for m in re.finditer(r"\b(px|pb):(\d+)|\blk:([\w-]+)", P.template())}     # from the template: works even when edit failed
    try:
        codes |= {x["src"] for x in P.load_out("edit.json") if x["src"].startswith(("file:", "nasa:"))}
    except FileNotFoundError:
        pass
    for s in sorted(codes):
        kind, ref = s.split(":", 1)
        if kind in ("px", "pb"):
            bdir = P.p("02_B-Roll", {"px": "pexels", "pb": "pixabay"}[kind])
            if not glob.glob(os.path.join(glob.escape(bdir), f"{ref}_*.mp4")):
                errs.append(f"{s} not downloaded (doc.py <prj> fetch)")
        elif kind == "lk":
            try:
                if not os.path.exists(P.local(ref)):
                    errs.append(f"{s} missing: {P.local(ref)}")
            except SystemExit as e:
                errs.append(str(e.code))
        elif kind == "file" and not os.path.exists(P.p(ref)):
            errs.append(f"{s} missing")
        elif kind == "nasa" and not os.path.exists(P.p("03_Images", "nasa", ref)):
            errs.append(f"{s} missing")
    try:
        from . import cues
        cues.bind(P)                             # audio_spec times are written against the timeline
        spec = P.spec("audio_spec", required=False)
    except Exception as e:
        return errs + [f"audio_spec.py: {type(e).__name__}: {e}"]
    if spec is not None:
        from .audio import catalog
        lib_have = set(catalog(P.cfg.get("audio", {}).get("library")))
        have = lib_have | ({f for _, _, fs in os.walk(VAULT) for f in fs} if os.path.isdir(VAULT) else set()) | set(os.listdir(P.p("07_Audio", "music")) if os.path.isdir(P.p("07_Audio", "music")) else [])
        for m in getattr(spec, "MUSIC", []):
            if m[1] not in have:
                errs.append(f"music {m[0]}: {m[1]} is neither in 07_Audio/music nor in the BGM library")
        sfx_have = lib_have | set(os.listdir(P.p("07_Audio", "sfx")) if os.path.isdir(P.p("07_Audio", "sfx")) else [])
        for x in getattr(spec, "SFX", []):
            f = x[0]
            if str(f).startswith("fs:"):
                if not os.path.exists(P.p("07_Audio", "freesound", f"{f[3:]}.mp3")):
                    errs.append(f"sfx {f}: 07_Audio/freesound/{f[3:]}.mp3 missing")
            elif sfx_have and f not in sfx_have:
                errs.append(f"sfx {f}: neither in 07_Audio/sfx nor in SFX_Vault")
    return errs


def style_rules(P, tmp):
    """the film against its style's house rules (graphics per minute, music coverage): warnings, never errors."""
    from . import style
    f = os.path.join(tmp, "overlays.json")
    ovs = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None
    music = None
    try:
        from . import cues
        cues.bind(P)
        spec = P.spec("audio_spec", required=False)
        if spec is not None and getattr(spec, "MUSIC", None):
            music = [(m[2], m[3]) for m in spec.MUSIC]
    except Exception:
        pass
    real, P.renders = P.renders, tmp if os.path.exists(os.path.join(tmp, "timeline.json")) else P.renders
    try:
        summary, warn = style.check(P, ovs, music)
    finally:
        P.renders = real
    warn = list(warn) + [f"warning: {w}: {m}" for w, m in style.lock_state(P)]       # Film / Art Direction changed after the lock
    if style.is_direction(P):
        warn += [f"warning: FILM_DIRECTION_INCOMPLETE {x}" for x in style.direction_problems(style.load(P.cfg["style"], P.code))]
    for w in warn:
        print(f"  {w}")
    print(f"style     {'ok' if not warn else 'warn'}  {summary}")
    return len(warn)


def directing_review(P, tmp):
    """the film's graphics as a whole (gfxplan.film_review): points for Claude to look at, never errors, warnings or quotas."""
    from .gfxplan import film_review
    read = lambda n: json.load(open(os.path.join(tmp, n), encoding="utf-8")) if os.path.exists(os.path.join(tmp, n)) else None
    ovs = read("overlays.json")
    if ovs is None or not os.path.exists(os.path.join(tmp, "timeline.json")):
        return 0
    line, pts = film_review(P, ovs, (read("coverage.json") or {}).get("summary"))
    pts = list(pts)
    n_tot = len(ovs)
    n_l3 = sum(1 for o in ovs if ((o.get("route") or {}).get("level") or 1) >= 3)
    if n_tot > 24:
        pts.append(f"tổng số đồ họa = {n_tot} (ngưỡng khuyến nghị v4.5 là 12–22 đồ họa/phim để giữ nhịp footage trước & tránh cháy hạn mức 5h; cân nhắc gộp/bỏ các thẻ thừa)")
    if n_l3 > 10:
        pts.append(f"số custom hero L3/L4 = {n_l3} (ngưỡng khuyến nghị 6–10 hero/phim; chuyển bớt các cảnh số liệu/chữ đơn giản sang L1/L2 family hoặc để footage sạch)")
    print(f"directing {line}")
    for x in pts:
        print(f"  review: {x}")
    return len(pts)


def run(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    real, tmp = P.renders, tempfile.mkdtemp(prefix="doclint_")
    cov_src = os.path.join(real, "coverage.json")
    if os.path.exists(cov_src):
        shutil.copy2(cov_src, os.path.join(tmp, "coverage.json"))
    P.renders = tmp
    n_err = n_warn = n_rev = 0
    v3 = routing_mode(P) == "v3"
    try:
        for name, fn in (("timeline", timeline.run), ("overlays", lambda P, a: overlays.run(P, a, save_on_error=True)), ("edit", edit.run)):
            need = {"overlays": "timeline.json", "edit": "overlays.json"}.get(name)
            if need and not os.path.exists(os.path.join(tmp, need)):
                print(f"{name:9} skipped (no {need})"); continue
            err, probs, summary = stage(P, name, fn, 3 if name == "edit" else 1)
            for p in probs:
                print(f"  {p}")
            e = sum(1 for p in probs if not p.lower().startswith("warning")) + (1 if err and not probs else 0)
            w = len(probs) - sum(1 for p in probs if not p.lower().startswith("warning"))
            n_err += e if err else 0; n_warn += w
            print(f"{name:9} {'FAIL: ' + err if err else 'ok'}  {summary[:190]}")
            if name == "edit" and not err and os.path.exists(os.path.join(tmp, "coverage.json")):
                cs = (json.load(open(os.path.join(tmp, "coverage.json"), encoding="utf-8")).get("summary") or {})
                if v3:
                    continue                                    # film_review below reads the same numbers as a director would
                for ws, we, dur in cs.get("long_windows", []):
                    print(f"  warning: review: opaque window {tc(ws)}-{tc(we)} lasts {dur:.1f}s (> 30s)")
                    n_warn += 1
                if cs.get("pct", 0) > 40.0:
                    print(f"  warning: review: graphics cover {cs['pct']:.0f}% of the film")
                    n_warn += 1
        m = media(P)
        for x in m:
            print(f"  {x}")
        n_err += len(m)
        print(f"media     {'FAIL' if m else 'ok'}  {len(m)} missing file(s)")
        n_warn += style_rules(P, tmp)
        n_rev = directing_review(P, tmp) if v3 else 0
    finally:
        P.renders = real
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"lint: {n_err} problem(s) to fix, {n_warn} warning(s)" + (f", {n_rev} point(s) for the director to look at" if n_rev else "") + ("" if n_err else " - ready for build"))
    if n_err:
        sys.exit(1)
