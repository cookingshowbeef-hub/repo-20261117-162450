"""Fast graphics iteration & low-token directing/review packets (Claude <-> Antigravity).

Commands (via doc.py <prj> ...):
  gfxbrief [ids...] [--blocked|--stale|--l3|--json]
      Compact 1-pass packet (~12 lines/graphic + 1 shared Art Direction header) replacing
      reading 470-line JOB_*.json + 1,400-line edit.json + overlays.json + narration words.
  checkgfx <id[,id2...]> [--draft] [--bg <file>] [--no-styleframe]
      Antigravity's fast design loop (~3-5s warm): syncs src/style.json, validates staticFile
      + assetUrl across local imports, renders 6 QA frames with persistent bundle cache & 1
      Chrome session, writes 06_Graphics/styleframes/<id>_<kind>.png, composites peak + 3x2
      sheet over the actual V1 B-roll frame from edit.json, runs DOM/contrast/plate/number
      pre-checks, and optionally renders --draft MP4.
  reviewpack [ids...] [--pending] [--out <dir>]
      Builds 1568px-wide Claude-Vision-optimal review boards (6 graphics/board, 4 columns:
      [Raw V1 B-roll | 25% | Peak | 100%] with padded top header bars that never cover kickers)
      plus a compact pre-review audit table (~85-90% fewer vision & text tokens).
  gfxpack [ids...] [--blocked|--stale|--l3] [--workers 4] [--sync]
      Splits graphics coding work into conflict-free parallel subagent shards (1 isolated
      `src/custom/<GID>_<kind>.jsx` per graphic + self-contained `shard_NN.md` brief with Art
      Direction, Kit API, V1 B-roll, and inline word timings) and auto-syncs `src/custom/index.js`.
"""
import glob, json, os, re, shutil, subprocess, sys, time
import cv2, numpy as np

from . import gfx_engines, jobs

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FRAME_CACHE = {}


def _read(p, default=None):
    return json.load(open(p, encoding="utf-8")) if p and os.path.exists(p) else default


def _rel(path, start):
    try:
        return os.path.relpath(path, start)
    except ValueError:
        return os.path.abspath(path)


def _expand_ids(P, raw_ids):
    out = []
    for a in raw_ids:
        for part in a.split(","):
            part = part.strip()
            if part:
                out.append(part)
    if out:
        return list(dict.fromkeys(out))
    return [o["id"] for o in (_read(P.out("overlays.json")) or []) if o.get("id")]


def _lv_set(P):
    """Set of shot codes / basenames marked [LV] (Location Verified) in usable.md or picks.json."""
    lv = set()
    um = P.p("02_B-Roll", "usable.md")
    if os.path.isfile(um):
        for ln in open(um, encoding="utf-8", errors="ignore"):
            if "[LV]" in ln:
                for m in re.findall(r"\b(?:px|pb|lk|cm|muse):[\w.#\-/]+", ln):
                    lv.add(m)
                for m in re.findall(r"\b[\w\-]+\.(?:mp4|mov|mkv|webm|jpg|jpeg|png)\b", ln, re.I):
                    lv.add(m)
    return lv


def resolve_shot_code(P, code, lv=None):
    """Resolve an edit.json `file` code (px:.., pb:.., lk:.., muse:.., cm:.., img:..) to disk path + location info."""
    if not code:
        return {"code": code, "file": None, "where": None, "lv": False, "is_image": False}
    lv = lv if lv is not None else _lv_set(P)
    picks = _read(P.p("02_B-Roll", "candidates", "picks.json"), {}) or {}
    where = None
    path = None
    is_img = False
    if ":" in code:
        k, v = code.split(":", 1)
        if k in ("px", "pb"):
            folder = "pexels" if k == "px" else "pixabay"
            man = _read(P.p("02_B-Roll", folder, "manifest.json"), {}) or {}
            rec = man.get(v) or {}
            where = rec.get("where") or (picks.get(folder, {}).get(v) or [None, None])[1]
            if rec.get("file"):
                cand = P.p("02_B-Roll", folder, rec["file"])
                if os.path.isfile(cand):
                    path = cand
            if not path:
                try:
                    path = P.broll(code)
                except Exception:
                    path = None
        elif k == "lk":
            ent = (picks.get("local") or {}).get(v)
            if isinstance(ent, list) and len(ent) > 1:
                where = ent[1]
            elif isinstance(ent, str):
                where = ent
            try:
                cand_lk = P.local(v)
                path = cand_lk if cand_lk and os.path.isfile(cand_lk) else None
            except BaseException:
                path = None
            if not path:
                cand = P.p("02_B-Roll", "local", v)
                path = cand if os.path.isfile(cand) else None
        elif k == "muse":
            try:
                path = P.broll(code)
            except Exception:
                cand = P.p("02_B-Roll", "muse", v if v.endswith(".mp4") else v + ".mp4")
                path = cand if os.path.isfile(cand) else None
            where = "muse"
        elif k in ("cm", "photo"):
            idx = _read(P.p("03_Images", "commons", "sheets", "index.json"), {}) or {}
            man = _read(P.p("03_Images", "commons", "manifest.json"), {}) or {}
            title = idx.get(v, v)
            rec = man.get(title) or {}
            if rec.get("file"):
                cand = P.p("03_Images", "commons", *rec["file"].split("/"))
                if os.path.isfile(cand):
                    path = cand
            where = rec.get("topic") or "commons"
            is_img = True
        elif k == "plate":
            return {"code": code, "file": None, "where": "plate", "lv": False, "is_image": True}
        elif k in ("file", "img"):
            cand = v if os.path.isabs(v) else P.p(*v.replace("\\", "/").split("/"))
            if os.path.isfile(cand):
                path = cand
            where = "muse" if "/muse/" in v.replace("\\", "/") else "local"
    if not path:
        cand = code if os.path.isabs(code) else P.p(code)
        if os.path.isfile(cand):
            path = cand
    if path:
        is_img = is_img or os.path.splitext(path)[1].lower() in (".jpg", ".jpeg", ".png", ".webp")
    is_lv = (code in lv) or (os.path.basename(path) in lv if path else False) or bool(
        where and where not in ("generic", "stock", "muse", "?")
    )
    return {"code": code, "file": path, "where": where or "generic", "lv": is_lv, "is_image": is_img}


def under_shots(P, start, end):
    """All V1 shots from 05_Renders/edit.json overlapping [start, end], sorted by overlap duration."""
    if start is None or end is None:
        return []
    ed = _read(P.out("edit.json"), {}) or {}
    shots = ed.get("shots") if isinstance(ed, dict) else (ed if isinstance(ed, list) else [])
    if not shots:
        return []
    from .resolve import clip_timing
    lv = _lv_set(P)
    peak_film_t = min(end, start + min(2.2, max(0.4, (end - start) * 0.45)))
    out = []
    for sh in shots:
        s0, s1 = float(sh.get("start", 0)), float(sh.get("end", 0))
        if s1 <= start or s0 >= end:
            continue
        ov = min(end, s1) - max(start, s0)
        info = resolve_shot_code(P, sh.get("file") or sh.get("src"), lv=lv)
        in_s = sh.get("in_s")
        if info["file"] and not info["is_image"]:
            try:
                in_s, _, _ = clip_timing(info["file"], max(1, round((s1 - s0) * 30)), 30, {})
            except Exception:
                in_s = float(in_s or 0.0)
        else:
            in_s = 0.0
        rel_t = max(0.0, min(s1 - s0 - 0.04, peak_film_t - s0))
        sample_s = round(float(in_s or 0.0) + rel_t, 2)
        out.append({
            "code": info["code"],
            "file": info["file"],
            "rel_file": os.path.relpath(info["file"], P.root) if info["file"] else None,
            "where": info["where"],
            "lv": info["lv"],
            "is_image": info["is_image"],
            "shot_start": round(s0, 2),
            "shot_end": round(s1, 2),
            "overlap_s": round(ov, 2),
            "in_s": round(float(in_s or 0.0), 2),
            "sample_s": sample_s,
        })
    return sorted(out, key=lambda x: (-x["overlap_s"], x["shot_start"]))


def _fallback_pick_shot(P, start, end):
    """When 05_Renders/edit.json does not exist yet (fresh Stage 3a before Stage 3b), pick the best matching
    vetted B-roll clip/thumbnail from picks.json against overlapping narration words so checkgfx/reviewpack composite on real footage."""
    picks = _read(P.p("02_B-Roll", "candidates", "picks.json"), {}) or {}
    tl = _read(P.out("timeline.json"), {}) or {}
    vo_words = set()
    for ln in tl.get("lines") or []:
        if float(ln.get("end", 0)) > (start or 0) and float(ln.get("start", 0)) < (end or 0):
            vo_words |= {w for w in re.findall(r"[a-z0-9]{3,}", ln.get("text", "").lower())}
    best_score, best_code = -1, None
    for bucket, prefix in (("local", "lk"), ("pexels", "px"), ("pixabay", "pb")):
        for vid, meta in (picks.get(bucket) or {}).items():
            desc = (meta[0] if isinstance(meta, list) and meta else str(meta or "")).lower()
            toks = set(re.findall(r"[a-z0-9]{3,}", desc))
            sc = len(toks & vo_words) * 3 + (1 if bucket == "local" else 0)
            code = f"{prefix}:{vid}"
            if sc > best_score:
                info = resolve_shot_code(P, code)
                if info.get("file"):
                    best_score, best_code, best_info = sc, code, info
                else:
                    thumbs = glob.glob(os.path.join(glob.escape(P.p("02_B-Roll", "candidates")), "*", f"{prefix}_{vid}.jpg"))
                    if thumbs:
                        best_score, best_code = sc, code
                        best_info = {"code": code, "file": thumbs[0], "where": (meta[1] if isinstance(meta, list) and len(meta) > 1 else "generic"), "lv": False, "is_image": True}
    if not best_code:
        return None
    return {
        "code": best_info["code"], "file": best_info["file"],
        "rel_file": os.path.relpath(best_info["file"], P.root) if best_info.get("file") else None,
        "where": best_info["where"], "lv": best_info["lv"], "is_image": best_info["is_image"],
        "shot_start": round(float(start or 0), 2), "shot_end": round(float(end or 0), 2),
        "overlap_s": round(max(0.1, float((end or 0) - (start or 0))), 2), "in_s": 0.5, "sample_s": 1.2,
    }


def primary_shot(P, start, end):
    """The dominant V1 B-roll shot underneath [start, end], falling back to picks.json before edit.json exists."""
    hits = under_shots(P, start, end)
    found = next((h for h in hits if h.get("file")), hits[0] if hits else None)
    return found if (found and found.get("file")) else (_fallback_pick_shot(P, start, end) or found)


def _fit_cover_bgr(im, w=1920, h=1080):
    ih, iw = im.shape[:2]
    if iw == w and ih == h:
        return im
    sc = max(w / max(1, iw), h / max(1, ih))
    nw, nh = max(w, int(round(iw * sc))), max(h, int(round(ih * sc)))
    rs = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return rs[y0:y0 + h, x0:x0 + w]


def _checker_bgr(w=1920, h=1080, cell=32):
    yy, xx = np.indices((h, w))
    c = (((xx // cell) + (yy // cell)) % 2).astype(np.uint8)
    bg = np.empty((h, w, 3), np.uint8)
    bg[:] = np.where(c[..., None] == 0, 54, 78)
    return bg


def extract_plate_bgr(shot_or_path, w=1920, h=1080, at_s=None):
    """Extract a w x h BGR background plate from a resolved shot dict or explicit image/video path."""
    if isinstance(shot_or_path, dict):
        fp = shot_or_path.get("file")
        at_s = shot_or_path.get("sample_s", 0.0) if at_s is None else at_s
    else:
        fp = shot_or_path
        at_s = 0.0 if at_s is None else at_s
    if not fp or not os.path.isfile(fp):
        return _checker_bgr(w, h)
    key = (os.path.abspath(fp), round(float(at_s or 0.0), 1), w, h)
    if key in _FRAME_CACHE:
        return _FRAME_CACHE[key].copy()
    ext = os.path.splitext(fp)[1].lower()
    im = None
    if ext in (".jpg", ".jpeg", ".png", ".webp", ".bmp"):
        raw = cv2.imdecode(np.fromfile(fp, np.uint8), cv2.IMREAD_COLOR)
        if raw is not None:
            im = _fit_cover_bgr(raw, w, h)
    else:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, float(at_s or 0.0)):.2f}", "-i", fp,
             "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
            capture_output=True
        ).stdout
        if not raw:
            raw = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", fp, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                capture_output=True
            ).stdout
        if raw:
            s = gfx_engines.probe(fp)
            vw, vh = int(s.get("width") or 0), int(s.get("height") or 0)
            if vw > 0 and vh > 0 and len(raw) >= vw * vh * 3:
                arr = np.frombuffer(raw[:vw * vh * 3], np.uint8).reshape(vh, vw, 3)
                im = _fit_cover_bgr(arr, w, h)
    if im is None:
        im = _checker_bgr(w, h)
    if len(_FRAME_CACHE) > 64:
        _FRAME_CACHE.clear()
    _FRAME_CACHE[key] = im
    return im.copy()


def composite_rgba_over_bgr(png_path, bg_bgr, w=None, h=None):
    """Alpha-composite an RGBA PNG over a BGR background plate -> (bgr_out, alpha_stats)."""
    bh, bw = bg_bgr.shape[:2]
    tw, th = w or bw, h or bh
    plate = bg_bgr if (bw == tw and bh == th) else cv2.resize(bg_bgr, (tw, th), interpolation=cv2.INTER_AREA)
    if not png_path or not os.path.isfile(png_path):
        return plate.copy(), {"missing": True, "see_through_pct": 100.0, "ink_pct": 0.0}
    im = cv2.imdecode(np.fromfile(png_path, np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None:
        return plate.copy(), {"unreadable": True, "see_through_pct": 100.0, "ink_pct": 0.0}
    if im.shape[1] != tw or im.shape[0] != th:
        im = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
    elif im.shape[2] == 3:
        out = im.copy()
        return out, {"see_through_pct": 0.0, "ink_pct": 100.0}
    a = im[..., 3:4].astype(np.float32) / 255.0
    out = np.clip(im[..., :3].astype(np.float32) * a + plate.astype(np.float32) * (1.0 - a), 0, 255).astype(np.uint8)
    alpha_ch = im[..., 3]
    see_pct = round(float((alpha_ch < 200).mean()) * 100.0, 1)
    ink_pct = round(float((alpha_ch > 16).mean()) * 100.0, 1)
    return out, {"see_through_pct": see_pct, "ink_pct": ink_pct}


def _header_tile(img_bgr, title, bar_h=24, bg=(20, 22, 26), fg=(235, 238, 242), accent=None):
    """Add a padded header strip ABOVE img_bgr so labels never cover top-left kickers or safe-area content."""
    h, w = img_bgr.shape[:2]
    bar = np.full((bar_h, w, 3), bg, np.uint8)
    if accent:
        bar[:, :4] = accent
    scale = 0.42 if bar_h <= 24 else 0.48
    cv2.putText(bar, title[:max(20, int(w / 7.5))], (9, int(bar_h * 0.72)),
                cv2.FONT_HERSHEY_SIMPLEX, scale, fg, 1, cv2.LINE_AA)
    bar[-1:, :] = (45, 48, 55)
    return np.vstack([bar, img_bgr])


def scan_extended_assets(rem, entry, gid):
    """Validate both staticFile(...) and V3 assetUrl(...) across entry + all transitive local_deps."""
    pub = os.path.join(rem, "public")
    deps = jobs.local_deps(entry) if entry and os.path.isfile(entry) else []
    found, missing = set(), set()
    for f in deps:
        s = open(f, encoding="utf-8", errors="ignore").read()
        for lit in re.findall(r"(?:staticFile|assetUrl)\(\s*['\"]([^'\"]+)['\"]", s):
            rel = lit.lstrip("/")
            full = os.path.join(pub, *rel.split("/"))
            (found if os.path.isfile(full) else missing).add(rel)
        for d in re.findall(r"(?:staticFile|assetUrl)\(\s*`([^`$]*)/\$\{", s):
            rel_d = d.lstrip("/")
            full_d = os.path.join(pub, *rel_d.split("/"))
            if not os.path.isdir(full_d):
                missing.add(rel_d + "/")
            else:
                for fn in os.listdir(full_d):
                    if os.path.isfile(os.path.join(full_d, fn)):
                        found.add(f"{rel_d}/{fn}")
    gdir = os.path.join(pub, "assets", gid.lower())
    if os.path.isdir(gdir):
        for fn in os.listdir(gdir):
            if os.path.isfile(os.path.join(gdir, fn)):
                found.add(f"assets/{gid.lower()}/{fn}")
    return sorted(found), sorted(missing)


def _fact_text(P):
    chunks = []
    for cand in [
        P.p("00_Notes", "FACT_CHECK.md"),
        *glob.glob(os.path.join(glob.escape(P.p("00_Notes")), "*FACT*.md")),
        *glob.glob(os.path.join(glob.escape(P.code), "*FACT*.md")),
    ]:
        if os.path.isfile(cand):
            chunks.append(open(cand, encoding="utf-8", errors="ignore").read())
    return "\n".join(chunks)


def _extract_numbers(text):
    """Normalized significant numeric tokens (ignoring 0/1/2/3/4/100/1080/1920 layout/CSS constants)."""
    SKIP = {"0", "1", "2", "3", "4", "5", "6", "8", "10", "12", "16", "20", "24", "30", "50", "60", "100",
            "180", "255", "360", "400", "500", "600", "700", "800", "900", "1080", "1920", "2160", "3840"}
    nums = set()
    for m in re.findall(r"(?<![A-Za-z0-9_#])(\d{1,4}(?:[.,]\d{1,3})+|\d{2,6})(?![A-Za-z0-9_])", text or ""):
        clean = m.replace(",", ".")
        if clean not in SKIP:
            nums.add(clean)
            nums.add(m.replace(",", "").replace(".", ""))
    return nums


_GEOM_KEYS = {
    "at", "dur", "v3", "kind", "qa", "bbox", "center", "zoom", "coords", "introCoords", "focusAt",
    "target", "cam", "dem", "samples", "path", " paths", "d", "points", "poly", "svg",
    "image", "maskImage", "terrainImage", "skyImage", "coastGeojson", "adminGeojson", "file", "src_file",
}


def _compact_val(v, depth=0):
    """Summarize giant inline SVG paths, DEM sample arrays, and GeoJSON blobs in gfxbrief (use --full to disable)."""
    if isinstance(v, str):
        return (v[:110] + f"... ({len(v)} chars)") if len(v) > 160 else v
    if isinstance(v, list):
        if len(v) > 10:
            return [_compact_val(v[0], depth + 1), _compact_val(v[1], depth + 1), f"... ({len(v)} items)"]
        return [_compact_val(x, depth + 1) for x in v]
    if isinstance(v, dict):
        return {k: _compact_val(val, depth + 1) for k, val in v.items()}
    return v


def _iter_human_strings(obj, key=""):
    """Yield only human-visible text/number strings from props (never SVG path `d`, file paths, or coordinate arrays)."""
    if key in _GEOM_KEYS or key in ("marks", "ticks", "axis", "scale_marks") or key.endswith(("Path", "Geojson", "Image", "Coords", "_path", "_coords")):
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _iter_human_strings(v, str(k))
    elif isinstance(obj, list):
        # Skip pure numeric coordinate pairs/arrays like [80.12, 7.45] or DEM elevation samples
        if obj and all(isinstance(x, (int, float)) for x in obj):
            return
        for x in obj:
            yield from _iter_human_strings(x, key)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if key in ("value", "to", "big", "count", "total", "year"):
            yield str(obj)
    elif isinstance(obj, str):
        s = obj.strip()
        if not s or re.match(r"^[Mm]\s*-?\d", s) or re.search(r"\.(?:png|jpe?g|webp|svg|geojson|json|mp4|mov)$", s, re.I):
            return
        if sum(c.isdigit() for c in s) > 45 and ("L" in s or "," in s):  # inline SVG polyline/path data
            return
        yield s


def audit_numbers(P, job, fact_corpus=""):
    """Compare human-displayed numbers in props against numbers in overlapping narration + FACT_CHECK.md."""
    e = job["engine"]
    vo_text = " ".join(ln.get("text", "") for ln in (e.get("narration") or []))
    allowed = _extract_numbers(vo_text) | _extract_numbers(fact_corpus)
    vi_map = {"một": "1", "hai": "2", "ba": "3", "bốn": "4", "tư": "4", "năm": "5", "lăm": "5",
              "sáu": "6", "bảy": "7", "tám": "8", "chín": "9", "mười": "10", "trăm": "100", "nghìn": "1000", "ngàn": "1000"}
    vo_low = vo_text.lower()
    for w, d in vi_map.items():
        if w in vo_low:
            allowed.add(d)
    human_txt = " | ".join(_iter_human_strings(e.get("props") or {}))
    shown = []
    for m in re.findall(r"(?<![A-Za-z0-9_#])(\d{1,4}(?:[.,]\d{1,3})+|\d{2,6})(?![A-Za-z0-9_])", human_txt):
        norm_dot = m.replace(",", ".")
        norm_plain = m.replace(",", "").replace(".", "")
        if norm_dot in {"100", "1920", "1080", "2024", "2025", "2026"}:
            continue
        if norm_dot not in allowed and norm_plain not in allowed:
            shown.append(m)
    return sorted(set(shown))[:12]


# ==============================================================================
# 1. gfxbrief — Ultra-compact packet for Claude & Antigravity (~88-96% less tokens)
# ==============================================================================
def gfxbrief(P, args):
    """doc.py <prj> gfxbrief [ids...] [--blocked] [--stale] [--l3] [--json]"""
    from .style import gfx as style_gfx, lock_state, art_direction, is_direction
    opts = {a for a in args if a.startswith("--")}
    raw_ids = [a for a in args if not a.startswith("--")]
    gids = _expand_ids(P, raw_ids)

    new_film = is_direction(P) or art_direction(P) is not None
    g, design_req = style_gfx(P, roles=new_film, report=True)
    locks = lock_state(P)
    ad = art_direction(P) or {}
    skills = _read(os.path.join(P.code, "gfx_skills.json"), {}) or {}
    rem = P.p("06_Graphics", "remotion")
    sync_custom_index(rem)
    fact_txt = _fact_text(P)

    header = {
        "project": os.path.basename(P.root),
        "style": P.cfg.get("style"),
        "gfx_routing": P.cfg.get("gfx_routing", "compat"),
        "art_direction_status": ad.get("status") or ("locked" if not design_req else "incomplete"),
        "palette": g.get("palette"),
        "design": g.get("design"),
        "fonts": {k: v.get("family") for k, v in (g.get("fonts") or {}).items() if k in ("display", "body", "editorial", "data", "sans", "serif", "mono")},
        "primary_skill": skills.get("primary"),
        "style_warnings": design_req + [f"{w}: {m}" for w, m in locks],
    }

    packets = []
    for gid in gids:
        job, probs = jobs.build(P, gid)
        e = job["engine"]
        q = job.get("quality") or {}
        st = _read(jobs.jdir(P, f"{gid}.state.json"), {}) or {}
        fp = jobs.fingerprint(P, job) if not probs else None
        same_render = bool(fp and st.get("fingerprint") == fp and st.get("technical") == "TECHNICAL_PASS")
        dq = q.get("design_qa") or {}
        lvl = q.get("level") or e.get("level") or 1
        gate = q.get("gate")
        gaps = (e.get("directing") or {}).get("to_decide") or []

        if "--l3" in opts and lvl < 3:
            continue
        if "--blocked" in opts and not (probs or gate == "BLOCKED" or gaps or st.get("technical") == "TECHNICAL_FAIL"):
            continue
        if "--stale" in opts and same_render and gate == "OPEN":
            continue

        shots = under_shots(P, e.get("start"), e.get("end"))
        _, entry = jobs.component(rem, job["kind"], family=(q.get("route") or {}).get("family"))
        ext_found, ext_missing = scan_extended_assets(rem, entry, gid) if entry else ([], [])
        p_raw = {k: v for k, v in (e.get("props") or {}).items() if k not in ("v3", "at", "dur", "kind", "qa")}
        p_compact = p_raw if ("--full" in opts or "-v" in opts) else _compact_val(p_raw)
        dir_brief = (e.get("directing") or {}).get("brief") or {}
        unverified = audit_numbers(P, job, fact_txt)
        include_words = ("--words" in opts or "--full" in opts or "-v" in opts or len(gids) <= 12)

        packets.append({
            "id": gid,
            "kind": job["kind"],
            "level": lvl,
            "level_name": q.get("level_name"),
            "route": q.get("route"),
            "component": e.get("component"),
            "start": e.get("start"),
            "end": e.get("end"),
            "dur": e.get("duration_s"),
            "beats_s": e.get("beats_s"),
            "cues_s": e.get("cues_s"),
            "gate": gate,
            "design_qa": dq.get("status") if isinstance(dq, dict) else None,
            "styleframes": (q.get("style_frame") or {}).get("files") or [],
            "render_state": f"DONE v{st.get('version')}" if same_render else ("STALE" if st.get("version") else "PENDING"),
            "next_version": (e.get("output") or {}).get("next_version"),
            "shots_under": shots[:3],
            "narration": e.get("narration") or [],
            "words_inline": " ".join(f"{w}@{t:.2f}" for w, t, _ in (e.get("words") or [])) if include_words else "",
            "props": p_compact,
            "brief": {k: v for k, v in dir_brief.items() if v not in (None, "", [], {})},
            "per_graphic_skill": (e.get("skill") or {}).get("this_graphic"),
            "creative": job.get("creative"),
            "assets_found": ext_found,
            "assets_missing": ext_missing,
            "unverified_numbers": unverified,
            "brief_gaps": gaps,
            "blocking": (q.get("blocking") or []) + probs,
        })

    if "--json" in opts:
        print(json.dumps({"film": header, "count": len(packets), "graphics": packets}, ensure_ascii=False, indent=1))
        return

    pal = header["palette"] or {}
    pal_s = " ".join(f"{k}={pal[k]}" for k in ("bg", "fg", "accent", "accent2", "muted") if pal.get(k))
    des = header["design"] or {}
    des_s = " ".join(f"{k}={des[k]}" for k in ("surface_treatment", "type_scale", "stroke_weight", "corner_radius", "scrim") if des.get(k) is not None)
    fnt_s = " | ".join(f"{k}:{v}" for k, v in (header["fonts"] or {}).items() if v)
    print(f"# FILM: {header['project']}  [routing={header['gfx_routing']} | style={header['style']} | AD={header['art_direction_status']}]")
    print(f"  palette: {pal_s or '(none)'}")
    if des_s:
        print(f"  tokens : {des_s}")
    print(f"  fonts  : {fnt_s or '(none)'}")
    for w in header["style_warnings"]:
        print(f"  ! STYLE: {w}")
    print(f"# GRAPHICS ({len(packets)}/{len(gids)} shown)")

    explicit_ids = bool(raw_ids)
    collapse_done = not explicit_ids and "--all" not in opts and "--full" not in opts and "-v" not in opts
    collapsed_n = 0
    for pk in packets:
        rt = pk["route"] or {}
        rt_s = f"{rt.get('state')}:{rt.get('family') or pk['kind']}" + (f"/{rt['layout_variant']}" if rt.get("layout_variant") else "")
        is_clean_done = (pk["render_state"].startswith("DONE") and pk["design_qa"] in ("PASS", None)
                         and pk["gate"] == "OPEN" and not pk["brief_gaps"] and not pk["blocking"] and not pk["assets_missing"])
        if collapse_done and is_clean_done:
            collapsed_n += 1
            print(f"  ✓ {pk['id']:<4} [L{pk['level']} {pk['kind']:<20}] {pk['start']}..{pk['end']}s ({pk['dur']}s) | {pk['render_state']} | dqa={pk['design_qa'] or 'FAMILY'} | gate=OPEN")
            continue
        print(f"\n--- {pk['id']} [L{pk['level']} {pk['level_name']} | {rt_s}] kind={pk['kind']}  t={pk['start']}..{pk['end']}s ({pk['dur']}s)  gate={pk['gate']} ---")
        print(f"  state : render={pk['render_state']} (next v{pk['next_version']}) | design_qa={pk['design_qa'] or 'NONE'} | sf={len(pk['styleframes'])}"
              + (f" | src={pk['component']}" if pk["component"] else " | src=MISSING"))
        if pk["shots_under"]:
            sh_parts = []
            for s in pk["shots_under"]:
                lv_tag = "[LV]" if s["lv"] else "[generic]"
                sh_parts.append(f"{s['code']} ({s['overlap_s']}s @{s['sample_s']}s {s['where']}{lv_tag} -> {s['rel_file'] or s['where']})")
            print("  under : " + " ; ".join(sh_parts))
        for ln in pk["narration"]:
            print(f"  vo[{ln['id']} {ln['t']:+.2f}s]: {ln['text']}")
        if pk["words_inline"]:
            print(f"  words : {pk['words_inline']}")
        if pk["beats_s"] or pk["cues_s"]:
            print(f"  timing: at={pk['beats_s']}" + (f" | cues={json.dumps(pk['cues_s'], ensure_ascii=False)}" if pk["cues_s"] else ""))
        print(f"  props : {json.dumps(pk['props'], ensure_ascii=False)}")
        if pk["brief"] or pk["per_graphic_skill"]:
            b_obj = dict(pk["brief"], **({"skill_note": pk["per_graphic_skill"]} if pk["per_graphic_skill"] else {}))
            print(f"  brief : {json.dumps(b_obj, ensure_ascii=False)}")
        if pk["creative"]:
            print(f"  creat : {json.dumps(pk['creative'], ensure_ascii=False)}")
        if pk["assets_found"] or pk["assets_missing"]:
            print(f"  assets: found={len(pk['assets_found'])}"
                  + (f" ({', '.join(pk['assets_found'][:5])}{'...' if len(pk['assets_found']) > 5 else ''})" if pk["assets_found"] else "")
                  + (f" | MISSING={pk['assets_missing']}" if pk["assets_missing"] else ""))
        if pk["unverified_numbers"]:
            print(f"  ? NUMS: {pk['unverified_numbers']} not literal in VO/FACT_CHECK (verify units/spelling)")
        for g_gap in pk["brief_gaps"]:
            print(f"  ! BRIEF_GAP: {g_gap}")
        for blk in pk["blocking"]:
            print(f"  ! BLOCK: {blk}")


# ==============================================================================
# 2. checkgfx — Antigravity's ~4s warm design/QA/footage-composite loop
# ==============================================================================
def _render_qa_batch(P, rows, out_dir, serve_url=None):
    """Run qa_frames.mjs once (single Chrome session) for `rows` into `out_dir`."""
    from .gfxplan import routing_mode
    rem = P.p("06_Graphics", "remotion")
    is_v3 = routing_mode(P) == "v3"
    os.makedirs(out_dir, exist_ok=True)
    ov_dir = os.path.join(out_dir, "_ovdir")
    os.makedirs(ov_dir, exist_ok=True)
    json.dump(rows, open(os.path.join(ov_dir, "overlays.json"), "w", encoding="utf-8"), ensure_ascii=False)
    env = gfx_engines.remotion_env(remotion_dir=rem if is_v3 else None, serve_url=serve_url)
    env["DOC_OUT"] = ov_dir
    qa_script = os.path.join(gfx_engines.ENGINE_REM, "qa_frames.mjs") if is_v3 else "qa_frames.mjs"
    gids = [r["id"] for r in rows]
    r = subprocess.run([gfx_engines.node_bin(), qa_script, out_dir, *gids],
                       cwd=rem, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r


def checkgfx(P, args):
    """doc.py <prj> checkgfx <id[,id2...]> [--draft] [--bg <file>] [--no-styleframe]"""
    from .style import write_gfx
    t0 = time.time()
    bg_override = None
    clean_args = []
    i = 0
    while i < len(args):
        if args[i] == "--bg":
            if i + 1 >= len(args):
                sys.exit("--bg needs an image or video path")
            bg_override = args[i + 1]
            i += 2
        else:
            clean_args.append(args[i])
            i += 1
    opts = {a for a in clean_args if a.startswith("--")}
    raw_ids = [a for a in clean_args if not a.startswith("--")]
    if not raw_ids:
        sys.exit("usage: doc.py <prj> checkgfx <id[,id2...]> [--draft] [--bg <file>] [--no-styleframe]")
    gids = _expand_ids(P, raw_ids)

    try:
        write_gfx(P, strict=False)
    except Exception:
        pass

    rem = P.p("06_Graphics", "remotion")
    sync_custom_index(rem)
    t_b0 = time.time()
    serve_url = gfx_engines.ensure_bundle(rem)
    t_bundle = round(time.time() - t_b0, 2)

    fact_txt = _fact_text(P)
    built, rows = {}, []
    for gid in gids:
        job, probs = jobs.build(P, gid)
        e = job["engine"]
        q = job.get("quality") or {}
        _, entry = jobs.component(rem, job["kind"], family=(q.get("route") or {}).get("family"))
        _, ext_missing = scan_extended_assets(rem, entry, gid) if entry else ([], [])
        built[gid] = (job, probs, ext_missing)
        if entry:
            rows.append({"id": gid, "kind": job["kind"], "gfx": job["kind"], "start": e["start"], "end": e["end"],
                         "p": dict(e["props"], kind=job["kind"], dur=e["duration_s"])})

    batch_dir = jobs.jdir(P, "_check_batch" if len(gids) > 1 else f"{gids[0]}_check")
    if os.path.isdir(batch_dir) and len(gids) == 1:
        for old_png in glob.glob(os.path.join(glob.escape(batch_dir), "*.png")):
            try:
                os.remove(old_png)
            except OSError:
                pass
    rc_qa = 0
    qa_err = ""
    if rows:
        r = _render_qa_batch(P, rows, batch_dir, serve_url=serve_url)
        rc_qa = r.returncode
        qa_err = (r.stderr or r.stdout)[-400:] if rc_qa else ""

    chk = subprocess.run([sys.executable, os.path.join(ENGINE, "tools", "gfx_qa.py"), "check", batch_dir],
                         capture_output=True, text=True, encoding="utf-8") if rows and rc_qa == 0 else None
    chk_lines = (chk.stdout.splitlines() if chk else [])

    sf_dir = P.p("06_Graphics", "styleframes")
    os.makedirs(sf_dir, exist_ok=True)
    any_fail = rc_qa != 0

    print(f"bundle: {t_bundle:.2f}s ({'cache hit' if t_bundle < 0.5 else 'rebuilt'}) | graphics: {len(gids)}")
    if rc_qa != 0:
        print(f"  ! qa_frames.mjs failed (exit {rc_qa}): {qa_err}")

    batch_frames_meta = _read(os.path.join(batch_dir, "frames.json"), {}) if os.path.isdir(batch_dir) else {}

    for gid in gids:
        job, probs, ext_missing = built[gid]
        e = job["engine"]
        q = job.get("quality") or {}
        kind = job["kind"]
        g_dir = jobs.jdir(P, f"{gid}_check")
        os.makedirs(g_dir, exist_ok=True)
        if batch_dir != g_dir and os.path.isdir(batch_dir):
            for tag in ("p000", "p025", "p050", "p075", "p100", "peak"):
                src_p = os.path.join(batch_dir, f"{gid}_{kind}__{tag}.png")
                if os.path.isfile(src_p):
                    shutil.copy2(src_p, os.path.join(g_dir, os.path.basename(src_p)))
            if isinstance(batch_frames_meta, dict) and isinstance(batch_frames_meta.get("frames"), list):
                sub_frames = [fr_m for fr_m in batch_frames_meta["frames"] if fr_m.get("graphic") == f"{gid}_{kind}"]
                json.dump(dict(batch_frames_meta, frames=sub_frames), open(os.path.join(g_dir, "frames.json"), "w", encoding="utf-8"), ensure_ascii=False)

        sh = primary_shot(P, e.get("start"), e.get("end"))
        plate = extract_plate_bgr(bg_override or sh, 1920, 1080)
        shot_lbl = os.path.basename(bg_override) if bg_override else (f"{sh['code']} ({sh['where']}{'[LV]' if sh['lv'] else ''})" if sh else "checker")

        peak_png = os.path.join(g_dir, f"{gid}_{kind}__peak.png")
        comp_peak, pstats = composite_rgba_over_bgr(peak_png, plate, 1920, 1080)
        on_footage = os.path.join(g_dir, f"{gid}_on_footage.jpg")
        cv2.imencode(".jpg", comp_peak, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tofile(on_footage)

        # 3x2 Vision-optimal 1536x624 contact sheet over real B-roll (<= 1568px -> 0 server downscale, never covers kickers)
        tiles = []
        plate_small = cv2.resize(plate, (512, 288), interpolation=cv2.INTER_AREA)
        for tag in ("p000", "p025", "p050", "p075", "p100", "peak"):
            tp = os.path.join(g_dir, f"{gid}_{kind}__{tag}.png")
            c_tile, ts = composite_rgba_over_bgr(tp, plate_small, 512, 288)
            tiles.append(_header_tile(c_tile, f"{gid} {kind} | {tag} | see {ts.get('see_through_pct', 0):.0f}% | bg={shot_lbl}", bar_h=24))
        sheet_img = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:6])])
        sheet_path = os.path.join(g_dir, f"{gid}_sheet.jpg")
        cv2.imencode(".jpg", sheet_img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tofile(sheet_path)

        sf_written = None
        if "--no-styleframe" not in opts and os.path.isfile(peak_png):
            dq = _read(jobs.jdir(P, f"{gid}.design_qa.json"))
            row, _ = jobs.overlay_row(P, gid)
            keep_existing = bool(dq and dq.get("status") == "PASS" and not jobs.qa_stale(P, gid, row, dq) and "--styleframe" not in opts)
            if not keep_existing:
                sf_dst = os.path.join(sf_dir, f"{gid}_{kind}.png")
                shutil.copy2(peak_png, sf_dst)
                sf_written = os.path.relpath(sf_dst, P.root)

        prefix = f"{gid}_{kind}"
        my_blocks = [l.strip() for l in chk_lines if l.strip().startswith(prefix) and " BLOCK " in f" {l} "]
        my_warns = [l.strip() for l in chk_lines if l.strip().startswith(prefix) and " warn " in f" {l} "]
        if ext_missing:
            my_blocks.append(f"MISSING_EXT_ASSET: {', '.join(ext_missing)}")
        if probs:
            my_blocks.extend(probs)
        try:
            fp_now = jobs.fingerprint(P, job) if not probs else None
            if fp_now:
                json.dump({"fingerprint": fp_now, "ok": rc_qa == 0 and not my_blocks, "blockers": my_blocks,
                           "warnings": my_warns, "time": time.time()},
                          open(os.path.join(g_dir, "check_stamp.json"), "w", encoding="utf-8"), ensure_ascii=False)
        except Exception:
            pass

        brief = ((e.get("directing") or {}).get("brief") or {})
        pmode = str(brief.get("presentation_mode") or brief.get("background_plate") or "").lower()
        see_pct = pstats.get("see_through_pct", 0.0)
        if any(w in pmode for w in ("overlay", "footage", "live", "see_through", "transparent")) and see_pct < 15.0:
            my_warns.append(f"OPAQUE_OVER_FOOTAGE: brief wants footage plate ({pmode}), but peak is {100 - see_pct:.0f}% opaque")
        unv = audit_numbers(P, job, fact_txt)
        if unv:
            my_warns.append(f"CHECK_NUMBERS: {unv} not literal in VO/FACT_CHECK")

        draft_out = None
        if "--draft" in opts:
            dr = jobs._run_draft_one(P, gid, serve_url=serve_url, quiet=True)
            draft_out = dr.get("output")
            if dr.get("status") == "DRAFT" and sh and sh.get("file") and see_pct >= 15.0:
                mp4_src = os.path.join(g_dir, f"{gid}_draft_on_footage.mp4")
                # ProRes alpha isn't in draft MP4 (H.264 yuv420p), so draft MP4 itself shows composition motion quickly
                _ = mp4_src

        status = "BLOCK" if (my_blocks or rc_qa != 0) else ("WARN" if my_warns else "OK")
        if status == "BLOCK":
            any_fail = True
        print(f"[{status}] {gid} ({kind}, L{q.get('level')}) see-through={see_pct:.0f}% bg={shot_lbl}")
        print(f"  peak : {os.path.relpath(on_footage, P.root)}  |  sheet: {os.path.relpath(sheet_path, P.root)}"
              + (f"  |  sf: {sf_written}" if sf_written else "")
              + (f"  |  draft: {draft_out}" if draft_out else ""))
        for b in my_blocks:
            print(f"  ! BLOCK: {b}")
        for w in my_warns:
            print(f"  ~ warn : {w}")

    print(f"checkgfx done in {time.time() - t0:.1f}s")
    if any_fail:
        sys.exit(1)


# ==============================================================================
# 3. reviewpack — 1568px Claude-Vision boards (6 graphics/board) + pre-audit
# ==============================================================================
def _find_existing_qa_frames(P, gid, kind):
    """Return dir holding <gid>_<kind>__peak.png if recent checkgfx or runjob QA frames already exist."""
    cands = [jobs.jdir(P, f"{gid}_check")] + sorted(
        glob.glob(os.path.join(glob.escape(jobs.jdir(P)), f"{gid}_v*_qa")),
        key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0,
        reverse=True,
    )
    for d in cands:
        if os.path.isfile(os.path.join(d, f"{gid}_{kind}__peak.png")):
            return d
    return None


def reviewpack(P, args):
    """doc.py <prj> reviewpack [ids...] [--pending] [--fresh] [--out <dir>]"""
    t0 = time.time()
    out_dir = None
    clean = []
    i = 0
    while i < len(args):
        if args[i] == "--out":
            if i + 1 >= len(args):
                sys.exit("--out needs a directory")
            out_dir = args[i + 1]
            i += 2
        else:
            clean.append(args[i])
            i += 1
    opts = {a for a in clean if a.startswith("--")}
    raw_ids = [a for a in clean if not a.startswith("--")]
    gids = _expand_ids(P, raw_ids)
    out_dir = os.path.abspath(out_dir) if out_dir else jobs.jdir(P, "reviewpack")
    os.makedirs(out_dir, exist_ok=True)
    for old_b in glob.glob(os.path.join(glob.escape(out_dir), "board_*.jpg")):
        try:
            os.remove(old_b)
        except OSError:
            pass

    rem = P.p("06_Graphics", "remotion")
    sync_custom_index(rem)
    fact_txt = _fact_text(P)
    selected = []
    need_render = []

    for gid in gids:
        job, probs = jobs.build(P, gid)
        q = job.get("quality") or {}
        dq = q.get("design_qa") or {}
        if "--pending" in opts and q.get("gate") == "OPEN" and (q.get("level", 1) < 3 or dq.get("status") == "PASS"):
            continue
        e = job["engine"]
        kind = job["kind"]
        fdir = None if "--fresh" in opts else _find_existing_qa_frames(P, gid, kind)
        _, entry = jobs.component(rem, kind, family=(q.get("route") or {}).get("family"))
        if not fdir and entry:
            need_render.append({"id": gid, "kind": kind, "gfx": kind, "start": e["start"], "end": e["end"],
                                "p": dict(e["props"], kind=kind, dur=e["duration_s"])})
        selected.append((gid, job, probs, fdir, entry))

    tmp_qa = os.path.join(out_dir, "_frames")
    if need_render:
        serve_url = gfx_engines.ensure_bundle(rem)
        _render_qa_batch(P, need_render, tmp_qa, serve_url=serve_url)

    # Check DOM warnings across any rendered frames folders
    dom_map = {}
    checked_dirs = set()
    for gid, job, _, fdir, _ in selected:
        d = fdir or tmp_qa
        if d and os.path.isdir(d) and d not in checked_dirs:
            checked_dirs.add(d)
            chk = subprocess.run([sys.executable, os.path.join(ENGINE, "tools", "gfx_qa.py"), "check", d],
                                 capture_output=True, text=True, encoding="utf-8")
            for ln in chk.stdout.splitlines():
                s = ln.strip()
                if s:
                    g_key = s.split()[0]
                    dom_map.setdefault(g_key, []).append(s)

    # Build 1568px-wide review boards (4 cols x 392px = 1568px; 6 rows x 254px = 1524px <= 1568x1568 -> zero Claude Vision downscaling!)
    TW, TH = 392, 216
    rows_img = []
    audit_rows = []

    for gid, job, probs, fdir, entry in selected:
        e = job["engine"]
        q = job.get("quality") or {}
        kind = job["kind"]
        d = fdir or tmp_qa
        sh = primary_shot(P, e.get("start"), e.get("end"))
        plate = extract_plate_bgr(sh, TW, TH)
        shot_lbl = f"{sh['code']} ({sh['where']}{'[LV]' if sh['lv'] else ''})" if sh else "no-shot"

        c_raw = _header_tile(plate, f"V1: {shot_lbl}", bar_h=16, bg=(28, 30, 35), fg=(190, 200, 210))
        tag_tiles = [c_raw]
        peak_see = 0.0
        for tag, lbl in (("p025", "25%"), ("peak", "PEAK"), ("p100", "end")):
            png = os.path.join(d, f"{gid}_{kind}__{tag}.png") if d else None
            comp, st_a = composite_rgba_over_bgr(png, plate, TW, TH)
            if tag == "peak":
                peak_see = st_a.get("see_through_pct", 0.0)
            tag_tiles.append(_header_tile(comp, f"{lbl} (see {st_a.get('see_through_pct', 0):.0f}%)", bar_h=16, bg=(28, 30, 35), fg=(210, 215, 222)))

        strip = np.hstack(tag_tiles)  # 1568 x 232
        dom_lines = dom_map.get(f"{gid}_{kind}", [])
        dom_blk = [l for l in dom_lines if " BLOCK " in f" {l} "]
        _, ext_miss = scan_extended_assets(rem, entry, gid) if entry else ([], [])
        if ext_miss:
            dom_blk.append(f"MISSING_ASSET:{','.join(ext_miss)}")
        unv = audit_numbers(P, job, fact_txt)
        dq = (q.get("design_qa") or {}).get("status") or "NONE"
        gate = q.get("gate")
        ok_flag = not (dom_blk or probs)
        accent = (60, 190, 95) if (ok_flag and gate == "OPEN") else ((50, 175, 240) if ok_flag else (60, 70, 225))
        row_title = (f"{gid} [L{q.get('level')} {kind}] {e.get('duration_s')}s | gate={gate} dqa={dq} | "
                     f"DOM={'OK' if not dom_blk else 'BLOCK'} | see={peak_see:.0f}%"
                     + (f" | ?num={','.join(unv[:3])}" if unv else ""))
        rows_img.append(_header_tile(strip, row_title, bar_h=22, bg=(16, 18, 22), fg=(245, 246, 248), accent=accent))
        audit_rows.append({
            "id": gid, "kind": kind, "level": q.get("level"), "gate": gate, "design_qa": dq,
            "shot": shot_lbl, "see_through_pct": peak_see,
            "dom": "OK" if not dom_blk else "; ".join(dom_blk),
            "unverified_numbers": unv,
            "brief_gaps": (e.get("directing") or {}).get("to_decide") or [],
            "probs": probs,
        })

    boards = []
    PER_BOARD = 6
    for bi in range(0, len(rows_img), PER_BOARD):
        chunk = rows_img[bi:bi + PER_BOARD]
        board = np.vstack(chunk)
        bp = os.path.join(out_dir, f"board_{bi // PER_BOARD + 1:02d}.jpg")
        cv2.imencode(".jpg", board, [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tofile(bp)
        boards.append(_rel(bp, P.root))

    rep = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "boards": boards, "count": len(audit_rows), "graphics": audit_rows}
    json.dump(rep, open(os.path.join(out_dir, "reviewpack.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"reviewpack: {len(audit_rows)} graphics on {len(boards)} board(s) (1568px wide, 0 kicker overlap) in {time.time() - t0:.1f}s")
    for b in boards:
        print(f"  board: {b}")
    print(f"{'ID':<6} {'LVL':<4} {'KIND':<24} {'GATE':<8} {'DQA':<7} {'SEE%':>5}  {'DOM':<6}  SHOT / NOTES")
    for a in audit_rows:
        notes = [a["shot"]]
        if a["unverified_numbers"]:
            notes.append(f"?num={a['unverified_numbers']}")
        if a["brief_gaps"]:
            notes.append(f"gaps={len(a['brief_gaps'])}")
        if a["dom"] != "OK":
            notes.append(a["dom"])
        print(f"{a['id']:<6} L{a['level']:<3} {a['kind'][:24]:<24} {a['gate']:<8} {a['design_qa']:<7} {a['see_through_pct']:>4.0f}%  "
              f"{('OK' if a['dom'] == 'OK' else 'BLOCK'):<6}  {' | '.join(notes)}")


# ==============================================================================
# 4. sync_custom_index & gfxpack — Conflict-free parallel subagent graphics coding
# ==============================================================================
_AUTO_CUSTOM_TAG = "// @docpipe-auto-custom"
_COMP_DICT_RE = re.compile(r"export\s+const\s+(\w+)\s*=\s*\{([^}]*)\}", re.S)
_COMP_ENTRY_RE = re.compile(r"['\"]?([\w-]+)['\"]?\s*:\s*(?:[A-Z]\w*(?!\s*\.)|(?:\([^)]*\)|[A-Za-z_]\w*)\s*=>|function\b)")


def _strip_js_comments(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def _discover_custom_modules(rem):
    """Return [(stem, full_path, [export_names], [kinds])] for sibling modules in src/custom/ exporting component maps."""
    cdir = os.path.join(rem, "src", "custom")
    if not os.path.isdir(cdir):
        return []
    mods = []
    for f in sorted(glob.glob(os.path.join(glob.escape(cdir), "*.js*"))):
        bn = os.path.basename(f)
        if bn.lower() in ("index.js", "index.jsx") or bn.startswith("_") or bn.endswith(".bak") or ".bak_" in bn or ".orig" in bn:
            continue
        s = _strip_js_comments(open(f, encoding="utf-8", errors="ignore").read())
        exp_names, kinds = [], []
        for ename, blk in _COMP_DICT_RE.findall(s):
            kh = [m.group(1) for m in _COMP_ENTRY_RE.finditer(blk)]
            if kh:
                exp_names.append(ename)
                kinds.extend(kh)
        if not exp_names:
            continue
        stem = os.path.splitext(bn)[0]
        mods.append((stem, f, exp_names, kinds))
    return mods


def sync_custom_index(rem):
    """Auto-wire sibling src/custom/*.jsx modules into src/custom/index.js so parallel subagents never edit index.js.
    Leaves existing projects untouched when all sibling component modules are already imported in index.js."""
    cdir = os.path.join(rem, "src", "custom")
    idx_p = os.path.join(cdir, "index.js")
    if not os.path.isdir(cdir):
        return False
    mods = _discover_custom_modules(rem)
    if not mods:
        return False
    cur = open(idx_p, encoding="utf-8", errors="ignore").read() if os.path.isfile(idx_p) else ""
    cur_nc = _strip_js_comments(cur)
    is_auto = _AUTO_CUSTOM_TAG in cur
    all_imported = all(re.search(rf"""['"]\./{re.escape(stem)}(?:\.jsx?)?['"]""", cur_nc) for stem, _, _, _ in mods)
    if all_imported and not is_auto:
        return False
    if cur_nc and not is_auto and any(_COMP_ENTRY_RE.search(blk) for _, blk in _COMP_DICT_RE.findall(cur_nc)):
        print("  ! custom/index.js has inline components; move them to a sibling file to enable auto-sync")
        return False
    existing_order = {re.sub(r"\.jsx?$", "", m.group(1)): idx
                      for idx, m in enumerate(re.finditer(r"""from\s+['"]\./([^'"]+?)['"]""", cur_nc))}
    ordered_mods = sorted(mods, key=lambda x: (0, existing_order[x[0]]) if x[0] in existing_order else (1, x[0]))
    lines = [
        f"{_AUTO_CUSTOM_TAG} — auto-synced by doc.py; parallel subagents write sibling files (e.g. G12_kind.jsx), never edit this file by hand.",
    ]
    for i, (stem, _, _, _) in enumerate(ordered_mods):
        lines.append(f"import * as _c{i} from './{stem}';")
    lines.append("")
    lines.append("export const FILM_EXTRA = {")
    for i, (_, _, exp_names, _) in enumerate(ordered_mods):
        for en in exp_names:
            lines.append(f"  ...(_c{i}.{en} || {{}}),")
    lines.append("};")
    new_txt = "\n".join(lines) + "\n"
    if new_txt != cur:
        open(idx_p, "w", encoding="utf-8", newline="\n").write(new_txt)
        return True
    return False


_KIT_CHEATSHEET = """## Shared Remotion V3 Imports & Rules (do NOT cat `src/lib/*.jsx`)
- From `'remotion'`: `AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig`
- From `'../style'`: `PAL, ROLE, DISPLAY, SANS, SERIF, MONO, OUT, INOUT, SH, SCRIM` (ALWAYS use `ROLE.display` / `ROLE.body` / `ROLE.editorial` / `ROLE.data` — NEVER hardcode font family names or override locked palette!)
- From `'../lib/core'`: `FPS, useT, k(t, a, b, from, to, ease), Env, Rise, Kicker, Grain`
- From `'../lib/FitText'`: `FitLines, useFit, useFitTitle, TITLE_W` (prevents `TEXT_CLIPPED` / `FIT_OVERFLOW`)
- From `'../lib/imgready'`: `useImagesReady([url1, url2])` (REQUIRED for any SVG `<image>` / `<pattern>` or HTML `<img>` so multi-tab render captures decoded pixels!)
- From `'../lib/gkit'`: `G, Kicker, Headline, Label, Leader, Badge, CalloutText, DataNumber, Note`
- From `'../lib/tkit'`: `cl, eio, eo, ei, lin, win(t, a, b, fi, fo), camAt(t, keys), w2s, svgT, cssT, Spotlight, IgniteLine, Dimension, ScanFront, TDefs, clampLabel`
- From `'../lib/texkit'`: `CinematicDefs, PaperDefs` | From `'../lib/mkit'`: `FlowPath, Beads, WaterTable, Strata, StudyGrid, ColorKey`
- Safe area: keep all non-bleed text strictly inside `[96..1824] x [54..1026]` (title-safe `[192..1728]`). Decorative oversized background numerals must have `data-bleed` attribute.
- Export contract at bottom of your file: `export const EXTRA = { '<kind>': YourComponent };`"""


def gfxpack(P, args):
    """doc.py <prj> gfxpack [ids...] [--blocked|--stale|--l3] [--workers 4] [--sync]"""
    from .style import gfx as style_gfx, art_direction, is_direction
    rem = P.p("06_Graphics", "remotion")
    synced = sync_custom_index(rem)
    if "--sync" in args:
        mods = _discover_custom_modules(rem)
        print(f"custom/index.js {'updated' if synced else 'up-to-date'}: {len(mods)} module(s)")
        for stem, fp, exp_names, kinds in mods:
            print(f"  {stem:<28} [{','.join(exp_names)}] -> {', '.join(kinds) or '(no kinds)'}  ({_rel(fp, P.root)})")
        return

    max_w = 4
    clean = []
    i = 0
    while i < len(args):
        if args[i] == "--workers":
            if i + 1 >= len(args):
                sys.exit("--workers needs an integer >= 1")
            max_w = max(1, int(args[i + 1]))
            i += 2
        else:
            clean.append(args[i])
            i += 1
    opts = {a for a in clean if a.startswith("--")}
    raw_ids = [a for a in clean if not a.startswith("--")]
    gids = _expand_ids(P, raw_ids)

    new_film = is_direction(P) or art_direction(P) is not None
    g, _ = style_gfx(P, roles=new_film, report=True)
    fact_txt = _fact_text(P)

    items = []
    kind_target = {}
    for gid in gids:
        job, probs = jobs.build(P, gid)
        e = job["engine"]
        q = job.get("quality") or {}
        rt = q.get("route") or {}
        lvl = q.get("level") or e.get("level") or 1
        st = _read(jobs.jdir(P, f"{gid}.state.json"), {}) or {}
        fp = jobs.fingerprint(P, job) if not probs else None
        same_render = bool(fp and st.get("fingerprint") == fp and st.get("technical") == "TECHNICAL_PASS")
        gaps = (e.get("directing") or {}).get("to_decide") or []

        if "--l3" in opts and lvl < 3:
            continue
        if "--blocked" in opts and not (probs or q.get("gate") == "BLOCKED" or gaps or st.get("technical") == "TECHNICAL_FAIL"):
            continue
        if "--stale" in opts and same_render and q.get("gate") == "OPEN":
            continue
        if not raw_ids and not (opts & {"--l3", "--blocked", "--stale"}):
            is_family_ready = rt.get("family") and rt.get("state") != "NEEDS_DESIGN" and lvl < 3
            if is_family_ready or (same_render and q.get("gate") == "OPEN"):
                continue

        _, entry = jobs.component(rem, job["kind"], family=rt.get("family"))
        is_shared_family = bool(entry and os.path.basename(os.path.dirname(entry)) == "families")
        if entry and not is_shared_family:
            target_file = entry
        else:
            safe_k = re.sub(r"[^A-Za-z0-9_]+", "_", job["kind"]).strip("_")
            target_file = kind_target.setdefault(
                job["kind"], os.path.join(rem, "src", "custom", f"{gid}_{safe_k}.jsx")
            )

        items.append({
            "id": gid,
            "kind": job["kind"],
            "level": lvl,
            "weight": 3 if lvl >= 4 else (2 if lvl == 3 else 1),
            "target_file": target_file,
            "rel_target": _rel(target_file, P.root).replace("\\", "/"),
            "exists": os.path.isfile(target_file) and not is_shared_family,
            "job": job,
            "probs": probs,
            "shots": under_shots(P, e.get("start"), e.get("end"))[:3],
            "unverified": audit_numbers(P, job, fact_txt),
        })

    if not items:
        print("gfxpack: 0 graphics need parallel coding for the given filter")
        return

    by_file = {}
    for it in items:
        by_file.setdefault(os.path.normcase(it["target_file"]), []).append(it)
    units = sorted(by_file.values(), key=lambda u: (-sum(x["weight"] for x in u), u[0]["id"]))

    n_shards = min(max_w, len(units))
    shards = [[] for _ in range(n_shards)]
    loads = [0] * n_shards
    for u in units:
        idx_min = min(range(n_shards), key=lambda k: (loads[k], len(shards[k])))
        shards[idx_min].extend(u)
        loads[idx_min] += sum(x["weight"] for x in u)

    for sh in shards:
        sh.sort(key=lambda x: x["id"])

    pack_dir = jobs.jdir(P, "_packs")
    os.makedirs(pack_dir, exist_ok=True)
    for old_f in glob.glob(os.path.join(glob.escape(pack_dir), "shard_*.md")):
        try:
            os.remove(old_f)
        except OSError:
            pass

    pal = g.get("palette") or {}
    des = g.get("design") or {}
    fnts = {k: v.get("family") for k, v in (g.get("fonts") or {}).items() if k in ("display", "body", "editorial", "data")}

    manifest_shards = []
    for si, sh in enumerate(shards, 1):
        s_ids = [x["id"] for x in sh]
        s_files = list(dict.fromkeys(x["rel_target"] for x in sh))
        fn = f"shard_{si:02d}_{'_'.join(s_ids[:4])}{'_more' if len(s_ids) > 4 else ''}.md"
        fp_md = os.path.join(pack_dir, fn)

        md = [
            f"# Parallel Graphics Coding Shard {si}/{n_shards}: {', '.join(s_ids)}",
            f"Project: `{P.root}`",
            "",
            "## 1. Strict Parallel File Ownership (ZERO collision / ZERO RAM thrash)",
            "- **ONLY create or edit these code/creative files:**",
        ]
        for rf in s_files:
            md.append(f"  - `{rf}`")
        for x in sh:
            md.append(f"  - `06_Graphics/jobs/{x['id']}.creative.json` (optional: cues/animation notes)")
        md += [
            "- **FORBIDDEN in this parallel worker:**",
            "  - DO NOT edit `06_Graphics/remotion/src/custom/index.js` (parent auto-syncs it!).",
            "  - DO NOT edit `04_Scripts_Code/overlay_spec.py`, `src/style.json`, or any other shard's `.jsx` files.",
            "  - DO NOT run `checkgfx`, `runjob`, `gfx`, or `render_ov.mjs` inside this subagent (running multiple Webpack/Chrome instances in parallel thrashes 16 GB RAM; the parent coordinator runs ONE unified `checkgfx` batch right after all parallel coders finish!).",
            "",
            "## 2. Locked Film Art Direction",
            f"- Palette: `{json.dumps(pal, ensure_ascii=False)}`",
            f"- Surface summary (import `PAL`, `ROLE`, `DESIGN` from `'../style'` — never hardcode): `surface={des.get('surface_treatment')}, stroke={des.get('stroke_weight')}, radius={des.get('corner_radius')}`",
            f"- Typography roles (`ROLE` / `DISPLAY` / `SANS` / `SERIF` / `MONO` from `'../style'`): `{json.dumps(fnts, ensure_ascii=False)}`",
            "",
            _KIT_CHEATSHEET,
            "",
            "## 3. Assigned Graphics Specifications",
        ]

        for x in sh:
            jb = x["job"]
            e = jb["engine"]
            q = jb.get("quality") or {}
            p_clean = _compact_val({k: v for k, v in (e.get("props") or {}).items() if k not in ("v3", "at", "dur", "kind", "qa")})
            raw_dir = e.get("directing") or {}
            dir_b = raw_dir.get("brief") if isinstance(raw_dir.get("brief"), dict) else {k: v for k, v in raw_dir.items() if k != "to_decide" and v is not None}
            gaps = raw_dir.get("to_decide") or []
            hero_md = ""
            for hdir in (os.path.join(P.code, "heroes"), P.p("06_Graphics", "heroes")):
                hp = os.path.join(hdir, f"{x['id']}.md")
                if os.path.isfile(hp):
                    hero_md = open(hp, encoding="utf-8", errors="ignore").read().strip()
                    break
            words_s = " ".join(f"{w}@{t:.2f}" for w, t, _ in (e.get("words") or []))
            md += [
                f"\n### {x['id']} — kind `{x['kind']}` (L{x['level']} {q.get('level_name')}) | `{e.get('start')}..{e.get('end')}s` (`dur={e.get('duration_s')}s`)",
                f"- Target file: `{x['rel_target']}` ({'edit existing' if x['exists'] else 'create new'}) -> must export `export const EXTRA = {{ '{x['kind']}': Component }};`",
            ]
            if x["shots"]:
                sh_s = " ; ".join(f"{s['code']} ({s['overlap_s']}s @{s['sample_s']}s {s['where']}{'[LV]' if s['lv'] else '[generic]'} -> {s['rel_file']})" for s in x["shots"])
                md.append(f"- Underlying V1 B-roll: {sh_s}")
            for ln in e.get("narration") or []:
                md.append(f"- VO `[{ln['id']} {ln['t']:+.2f}s]`: \"{ln['text']}\"")
            if words_s:
                md.append(f"- Word timings (s from graphic start): `{words_s}`")
            md.append(f"- Beats `at`: `{e.get('beats_s')}`" + (f" | Cues: `{json.dumps(e.get('cues_s'), ensure_ascii=False)}`" if e.get("cues_s") else ""))
            md.append(f"- Props: `{json.dumps(p_clean, ensure_ascii=False)}`")
            md.append(f"- Directing brief: `{json.dumps(dir_b, ensure_ascii=False)}`")
            if hero_md:
                md.append(f"- Hero storyboard (`heroes/{x['id']}.md`):\n```markdown\n{hero_md}\n```")
            if gaps:
                md.append(f"- **STOP / ASK DIRECTOR (`to_decide` open):** `{gaps}`")

        open(fp_md, "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
        manifest_shards.append({
            "shard": si,
            "ids": s_ids,
            "owned_files": s_files,
            "brief_file": _rel(fp_md, P.root).replace("\\", "/"),
            "weight": loads[si - 1],
        })

    all_assigned_ids = [x["id"] for sh in shards for x in sh]
    json.dump({"project": P.root, "shards": manifest_shards, "all_ids": all_assigned_ids},
              open(os.path.join(pack_dir, "packs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"gfxpack: {len(all_assigned_ids)} graphic(s) partitioned into {len(manifest_shards)} conflict-free parallel shard(s):")
    for ms in manifest_shards:
        print(f"  [Shard {ms['shard']}] IDs={','.join(ms['ids']):<18} files={', '.join(ms['owned_files'])}")
        print(f"            brief -> {ms['brief_file']}")
    print("next (parallel coding -> single-Chrome batch verify -> Director visual QA):")
    print(f"  1. Spawn {len(manifest_shards)} parallel Agent subagents (1 per shard_*.md; JSX coding ONLY, 0 Chrome RAM)")
    print(f"  2. Verify & composite all at once:  python doc.py \"{os.path.basename(P.root)}\" checkgfx {','.join(all_assigned_ids)}")
    print(f"  3. Build 1568px review board(s):    python doc.py \"{os.path.basename(P.root)}\" reviewpack {','.join(all_assigned_ids)}")


# ==============================================================================
# 5. lines & pool — Compact 1-call CLI views replacing 150+ KB JSON file reads
# ==============================================================================
def lines_cmd(P, args):
    """doc.py <prj> lines [sections_or_ids...] [--words]
    Compact 1-line-per-sentence timeline/narration view (+ inline Whisper word@0.24 timings & overlay occupancy)."""
    from .ctx import tc
    show_words = "--words" in args
    filters = []
    for a in args:
        if a.startswith("--"):
            continue
        for part in a.split(","):
            p = part.strip()
            if p:
                filters.append(p)
    tl = _read(P.out("timeline.json"))
    ovs = _read(P.out("overlays.json"), []) or []
    cov = (_read(P.out("coverage.json"), {}) or {}).get("windows") or []
    if tl and tl.get("lines"):
        rows = tl["lines"]
        print(f"# LINES: {len(rows)} lines, {len(tl.get('blocks') or [])} blocks, film {tc(tl.get('end', 0))} ({tl.get('end', 0):.1f}s)")
        for ln in rows:
            lid = ln["id"]
            sec = lid.split("_", 1)[0]
            blk = ln.get("block", "")
            if filters and not any(lid == f or sec == f or blk == f or lid.startswith(f) for f in filters):
                continue
            s0, s1 = float(ln.get("start", 0)), float(ln.get("end", 0))
            ov_tags = []
            for o in ovs:
                os0, os1 = float(o.get("start", 0)), float(o.get("end", 0))
                if os1 > s0 and os0 < s1:
                    is_op = any(float(w.get("start", 0)) < min(s1, os1) and float(w.get("end", 0)) > max(s0, os0) for w in cov)
                    ov_tags.append(f"{o['id']}:{o['kind']}{'[OPAQUE]' if is_op else ''}")
            ov_s = f" | OV={','.join(ov_tags)}" if ov_tags else ""
            print(f"{lid:<7} [{blk:<3}] {tc(s0)}..{tc(s1)} ({s1 - s0:4.1f}s){ov_s} | {ln['text']}")
            if show_words or (filters and len(filters) <= 6 and any("_" in f for f in filters)):
                try:
                    ws = P.words(lid)
                    print("   words: " + " ".join(f"{w}@{t0:.2f}" for w, t0, _ in ws))
                except Exception:
                    pass
        return
    nar = _read(P.p("01_Voice", "narration.json"), []) or []
    print(f"# LINES (pre-timeline): {len(nar)} lines")
    for ln in nar:
        lid = ln["id"]
        sec = ln.get("section") or lid.split("_", 1)[0]
        if filters and not any(lid == f or sec == f or lid.startswith(f) for f in filters):
            continue
        print(f"{lid:<7} ({ln.get('duration', 0):4.1f}s) | {ln['text']}")


def pool_cmd(P, args):
    """doc.py <prj> pool [--where <Place>] [--only local|stock|commons|muse]
    Compact 1-line-per-asset visual inventory (NAS lk:*, Pexels px:*, Pixabay pb:*, Commons photo:*, Muse file:*)."""
    where_f = None
    only_f = None
    i = 0
    while i < len(args):
        if args[i] == "--where" and i + 1 < len(args):
            where_f = args[i + 1].lower(); i += 2
        elif args[i] == "--only" and i + 1 < len(args):
            only_f = args[i + 1].lower(); i += 2
        else:
            i += 1
    picks = _read(P.p("02_B-Roll", "candidates", "picks.json"), {}) or {}
    loc_idx = _read(P.p("02_B-Roll", "local", "index.json"), {}) or {}
    counts = {}

    if not only_f or only_f in ("local", "nas", "lk"):
        loc = picks.get("local") or {}
        if loc:
            print(f"# NAS / LOCAL CLIPS ({len(loc)})")
            for vid, meta in sorted(loc.items()):
                desc, wh = (meta[0], meta[1]) if isinstance(meta, list) and len(meta) >= 2 else (str(meta), "generic")
                if where_f and where_f not in wh.lower() and where_f not in desc.lower():
                    continue
                dur = (loc_idx.get(vid) or {}).get("dur") if isinstance(loc_idx.get(vid), dict) else None
                ds = f" ({dur:.1f}s)" if dur else ""
                print(f"  lk:{vid:<22}{ds} [{wh}] {desc}")
                counts["lk"] = counts.get("lk", 0) + 1

    if not only_f or only_f in ("stock", "px", "pb", "pexels", "pixabay"):
        for bucket, pref in (("pexels", "px"), ("pixabay", "pb")):
            items = picks.get(bucket) or {}
            if not items:
                continue
            man = _read(P.p("02_B-Roll", bucket, "manifest.json"), {}) or {}
            print(f"# {bucket.upper()} CLIPS ({len(items)})")
            for vid, meta in sorted(items.items()):
                desc, wh = (meta[0], meta[1]) if isinstance(meta, list) and len(meta) >= 2 else (str(meta), "generic")
                if where_f and where_f not in wh.lower() and where_f not in desc.lower():
                    continue
                ok = "✓" if (vid in man and os.path.isfile(P.p("02_B-Roll", bucket, man[vid].get("file", "")))) else "unfetched"
                print(f"  {pref}:{vid:<14} ({ok}) [{wh}] {desc}")
                counts[pref] = counts.get(pref, 0) + 1

    if not only_f or only_f in ("commons", "photo", "photos"):
        usable_p = P.p("03_Images", "commons", "sheets", "usable.md")
        tsv_p = P.p("03_Images", "commons", "sheets", "photos.tsv")
        if os.path.isfile(usable_p):
            txt = open(usable_p, encoding="utf-8").read().strip()
            lines_u = [l for l in txt.splitlines() if l.strip()]
            if where_f:
                lines_u = [l for l in lines_u if where_f in l.lower()]
            print(f"# COMMONS USABLE PHOTOS ({len(lines_u)} lines from usable.md)")
            for l in lines_u:
                print("  " + l)
            counts["photo"] = len(lines_u)
        elif os.path.isfile(tsv_p):
            rows_t = open(tsv_p, encoding="utf-8").read().splitlines()[1:]
            if where_f:
                rows_t = [l for l in rows_t if where_f in l.lower()]
            print(f"# COMMONS PHOTOS ({len(rows_t)} indexed in photos.tsv)")
            for l in rows_t:
                parts = l.split("\t")
                print(f"  photo:{parts[0]:<20} ({parts[1]}) {parts[2]}" + (f" — {parts[3]}" if len(parts) > 3 and parts[3] else ""))
            counts["photo"] = len(rows_t)

    if not only_f or only_f == "muse":
        mman = _read(P.p("02_B-Roll", "muse", "manifest.json"), {}) or {}
        kept = {k: v for k, v in mman.items() if isinstance(v, dict) and v.get("status") in ("kept", "ready", None)}
        if kept:
            print(f"# MUSE FALLBACK CLIPS ({len(kept)})")
            for k, v in sorted(kept.items()):
                fn = v.get("file") or (k if k.endswith(".mp4") else f"{k}.mp4")
                print(f"  file:02_B-Roll/muse/{fn:<26} [blocks={v.get('blocks', '?')}] {str(v.get('prompt', ''))[:80]}")
                counts["muse"] = counts.get("muse", 0) + 1
    print(f"# TOTAL POOL: {counts}")
