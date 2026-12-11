"""Edit styles: one JSON preset per look in ENGINE/styles/<name>.json, chosen per film with film.json "style": "<name>".

Settings are layered:  ctx.DEFAULTS  <-  styles/<name>.json (after its "extends" chain)  <-  film.json.
So a style sets the film-wide look (grade, letterbox, cut length, card timing, ducking, graphics palette/fonts/motion,
house rules such as graphics per minute and music coverage), and film.json can still override any single key.
A film.json without "style" gets ctx.DEFAULTS alone (films made before styles existed are unchanged).

"style" is either a preset name in styles/ ("warm-vintage") or the film's own style file: a path ending in .json, relative
to 04_Scripts_Code ("style.json", what `doc.py new ... --style <file>` and `style set <file>` write) or absolute. A file's
"extends" may name a preset or another .json next to it. styles/_template.json is the fill-in example for users.

Preset keys (all optional; see docs/STYLES.md):
  name, label, description, extends   meta ("extends": another preset to start from)
  timing / edit / overlay / render / audio   same keys as film.json (merged into the film's settings)
  gfx     palette, fonts, fonts_vi, motion, text_shadow, grain -> 06_Graphics/remotion/src/style.json for the Remotion graphics
  rules   gfx_per_min [lo, hi], music_coverage (0-1), music_under_voice_db, suno_cues [lo, hi]  (lint/audio report against these)
  notes   free text for Claude per stage: narration, broll, graphics, music (Suno prompt character), sound

ADAPTIVE FILM DIRECTION (new films, V3 Native): the film's own 04_Scripts_Code/style.json, written by Claude from the
script (docs/NHAN_KICH_BAN.md), is the Film Direction. It is a style file like any other (same keys, same layering, film.json
still overrides) plus "status": "proposal" | "locked" and "history". No preset is needed and nothing extends netflix-cold by
default; "extends" may still name a preset as a starting point. The engine numbers it must state itself are AESTHETIC
below (otherwise they would silently come from ctx.DEFAULTS, which carry the old house look for films made before styles);
the creative direction lives in notes (NOTES_REQUIRED, notes.chapters = per-chapter treatment: written guidance only, the
engine still applies one grade, one cut length and one music level to the whole film). The four presets stay for reference,
for films whose user asks for one, and for old films.
Lock: doc.py <prj> style lock [--note why]  -> "status": "locked" + a fingerprint of the direction (style file + film.json
overrides of the AESTHETIC keys). A later change shows as FILM_DIRECTION_CHANGED_AFTER_LOCK until it is locked again with a note.

GRAPHICS ART DIRECTION is separate: 04_Scripts_Code/gfx_skills.json (intake format, has "status"). For such films its
palette, design tokens and fonts win over the film style's gfx (resolve order below, write_gfx), there is no netflix-cold
fallback, and missing required tokens are a DESIGN_REQUEST, not a silent old look. doc.py <prj> style lock gfx [--note why]
locks it the same way (GFX_CHANGED_AFTER_LOCK blocks graphics renders until it is locked again).
"""
import hashlib, json, os, sys, time

import numpy as np

STYLES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "styles")
META = ("name", "label", "description", "extends", "status", "history", "locked")
BASE = "netflix-cold"          # the gfx block a style-less film falls back to (old films only: never for a Film Direction / Art Direction film)

# ctx.DEFAULTS split: these keys are LOOK decisions (their default values are the old netflix-cold house numbers, kept for films
# made before styles); everything else in DEFAULTS is technical and neutral (1920x1080, 30 fps, crf, -14 LUFS, voice level,
# whisper, clip caps, credits text...). A Film Direction must state every AESTHETIC key itself.
AESTHETIC = ("render.grade.contrast", "render.grade.lift", "render.grade.cool", "render.grade.saturation", "render.grade.vignette", "edit.target", "edit.min", "edit.max", "edit.fade", "edit.plate", "timing.gap_line",
             "timing.gap_block", "timing.act_card", "audio.duck_db", "rules.gfx_per_min", "rules.music_coverage",
             "rules.music_under_voice_db", "rules.suno_cues")
NOTES_REQUIRED = {"concept": "Creative concept", "visual_identity": "Visual identity", "color": "Color direction (contrast, saturation)",
                  "pacing": "Editing pacing (shot duration)", "broll": "Shot selection", "music": "Music direction",
                  "sound": "Sound design", "transition": "Transition direction", "emotional_arc": "Emotional arc",
                  "climax_silence": "Climax and silence", "chapters": "Chapter treatment"}
DIRECTION_STATUS = ("proposal", "locked")


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


is_file = lambda name: str(name).lower().endswith(".json") or os.sep in str(name) or "/" in str(name)
KNOWN = set(META) | {"timing", "edit", "overlay", "render", "audio", "gfx", "rules", "notes", "voice"}
GRADE = {"contrast", "lift", "cool", "warm", "saturation", "vignette", "letterbox"}


def path(name, base=None):
    """preset name -> styles/<name>.json; a .json path -> itself (relative to base, the film's 04_Scripts_Code)."""
    if is_file(name):
        return os.path.normpath(name if os.path.isabs(name) else os.path.join(base or os.getcwd(), name))
    return os.path.join(STYLES_DIR, f"{name}.json")


def _read(p, name):
    try:
        return json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"style {name!r}: not valid JSON ({p}: line {e.lineno}, col {e.colno}: {e.msg})")


def problems(s):
    """unknown keys and bad values in a style file: a typo would otherwise be ignored without a word."""
    out = [f"unknown key {k!r}" for k in s if k not in KNOWN and not k.startswith("_")]
    g = s.get("render", {}).get("grade", {})
    out += [f"render.grade: unknown key {k!r} (have {', '.join(sorted(GRADE))})" for k in g if k not in GRADE]
    for k, v in (s.get("gfx", {}).get("palette") or {}).items():
        if not (isinstance(v, str) and v.startswith("#") and len(v) in (4, 7)):
            out.append(f"gfx.palette.{k}: {v!r} is not a #RRGGBB colour")
    if "status" in s and s["status"] not in DIRECTION_STATUS:
        out.append(f"status {s['status']!r}: a Film Direction is \"proposal\" or \"locked\"")
    ch = (s.get("notes") or {}).get("chapters")
    if ch is not None and not isinstance(ch, dict):
        out.append("notes.chapters: {chapter: treatment}")
    return out


def dig(d, dotted):
    for k in dotted.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def direction_problems(s):
    """what a Film Direction (a style file with "status") still lacks: AESTHETIC engine keys it does not state (they would
    silently be the old house numbers of ctx.DEFAULTS) and creative notes left empty. s = the file with its extends chain."""
    out = [f"{k}: not set (would fall back to the engine default, the old netflix-cold number)" for k in AESTHETIC if dig(s, k) in (None, {}, [])]
    n = s.get("notes") or {}
    out += [f"notes.{k}: empty ({label})" for k, label in NOTES_REQUIRED.items()
            if not (n.get(k) if k != "chapters" else isinstance(n.get(k), dict) and any(n[k].values()))]
    return out


def own_file(P):
    """(path, raw dict) of the film's own style file (Film Direction or a style.json), or (None, None) for a preset / no style."""
    name = P.cfg.get("style")
    if not name or not is_file(name):
        return None, None
    p = path(name, P.code)
    return (p, _read(p, name)) if os.path.exists(p) else (None, None)


def is_direction(P):
    """True when the film's style is a Film Direction (its own style file with "status")."""
    return bool((own_file(P)[1] or {}).get("status"))


def art_direction(P):
    """gfx_skills.json in the intake / V3 Native format (it has "status"), or None (no file, or the older format whose
    palette the engine never applied: Strokkur, Yellowstone test - those films keep their behaviour)."""
    try:
        g = json.load(open(os.path.join(P.code, "gfx_skills.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return g if isinstance(g, dict) and g.get("status") else None


def _film_json(P):
    try:
        return json.load(open(os.path.join(P.code, "film.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _sha(obj):
    return hashlib.sha1(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def direction_fingerprint(P):
    """what a locked Film Direction fixes: the style file (without status/history/lock) + the AESTHETIC keys as the film gets them."""
    p, raw = own_file(P)
    body = {k: v for k, v in (raw or {}).items() if k not in ("status", "history", "locked")}
    return _sha({"file": body, "applied": {k: dig(P.cfg, k) for k in AESTHETIC + ("render.grade",)}})


def gfx_fingerprint(P, ad=None):
    """what a locked Art Direction fixes: its palette, design tokens and fonts + any film.json gfx override of them."""
    ad = ad if ad is not None else (art_direction(P) or {})
    fj = (_film_json(P).get("gfx") or {})
    return _sha({"ad": {k: ad.get(k) for k in ("palette", "design", "fonts")},
                 "film_json": {k: fj.get(k) for k in ("palette", "design", "fonts")}})


def lock_state(P):
    """[(what, message)] for a Film Direction / Art Direction changed after its lock."""
    out = []
    p, raw = own_file(P)
    if raw and raw.get("status") == "locked" and (raw.get("locked") or {}).get("sha") != direction_fingerprint(P):
        out.append(("FILM_DIRECTION_CHANGED_AFTER_LOCK", "style.json or a film.json look key changed after the lock: "
                    "say why with  doc.py <prj> style lock --note \"...\"  (or put it back)"))
    ad = art_direction(P)
    if ad and ad.get("status") == "locked" and ad.get("locked_sha") and ad["locked_sha"] != gfx_fingerprint(P, ad):
        out.append(("GFX_CHANGED_AFTER_LOCK", "palette / design / fonts changed after the Art Direction lock (gfx_skills.json or "
                    "film.json gfx): record it with  doc.py <prj> style lock gfx --note \"...\"  (re-runs the checks; design QA of "
                    "rendered graphics goes stale by itself)"))
    return out


def lock(P, what, note):
    """doc.py <prj> style lock [gfx] [--note ...]: check, then status locked + fingerprint + a history line."""
    day = time.strftime("%Y-%m-%d %H:%M")
    if what == "gfx":
        gp = os.path.join(P.code, "gfx_skills.json")
        ad = art_direction(P) or sys.exit("no Art Direction to lock: 04_Scripts_Code/gfx_skills.json (intake format, with \"status\") is missing")
        g, req = gfx(P, roles=True, report=True)
        if req:
            sys.exit("Art Direction not complete (DESIGN_REQUEST):\n  " + "\n  ".join(req))
        if ad.get("status") == "locked" and ad.get("locked_sha") not in (None, gfx_fingerprint(P, ad)) and not note:
            sys.exit("it changed since the lock: say why with --note \"...\"")
        if ad.get("status") == "locked" or note:
            ad.setdefault("changes", []).append({"when": day, "what": "lock" if ad.get("status") != "locked" else "relock", "why": note or ""})
        ad["status"], ad["locked_sha"], ad["locked_at"] = "locked", gfx_fingerprint(P, ad), day
        json.dump(ad, open(gp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for w in g.get("font_warnings") or []:
            print("  ! " + w)
        write_gfx(P)
        print(f"Art Direction locked ({ad['locked_sha']}): gfx_skills.json -> src/style.json synced")
        return
    p, raw = own_file(P)
    if not raw or "status" not in raw:
        sys.exit("no Film Direction to lock: film.json \"style\" is a preset or a style file without \"status\"")
    bad = direction_problems(load(P.cfg["style"], P.code))
    if bad:
        sys.exit("Film Direction not complete:\n  " + "\n  ".join(bad))
    was = raw.get("status") == "locked"
    if was and (raw.get("locked") or {}).get("sha") != direction_fingerprint(P) and not note:
        sys.exit("it changed since the lock: say why with --note \"...\"")
    raw.setdefault("history", []).append({"when": day, "what": "relock" if was else "lock", "why": note or ""})
    raw["status"] = "locked"
    raw["locked"] = {"at": day, "sha": direction_fingerprint(P)}
    json.dump(raw, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Film Direction locked ({raw['locked']['sha']}): {os.path.relpath(p, P.root)}")


_WARNED = set()


def load(name, base=None, _seen=()):
    """the preset or style file with its "extends" chain resolved (meta keys kept from the file itself)."""
    p = path(name, base)
    if not os.path.exists(p):
        where = p if is_file(name) else STYLES_DIR
        sys.exit(f"style {name!r} not found ({where}); presets: {', '.join(n for n, *_ in available()) or 'none'}")
    if p in _seen:
        sys.exit(f"style {name!r}: extends loop")
    s = _read(p, name)
    bad = problems(s)
    if bad and p not in _WARNED:                     # once per file per run
        _WARNED.add(p)
        print(f"  ! style {name}: " + "; ".join(bad))
    for f in font_files(s.get("gfx", {})):           # a font file next to the style file: remember where it is
        if not os.path.isabs(f["file"]) and os.path.isfile(os.path.join(os.path.dirname(p), f["file"])):
            f["src"] = os.path.join(os.path.dirname(p), f["file"])
    if s.get("extends"):
        base_s = {k: v for k, v in load(s["extends"], os.path.dirname(p), _seen + (p,)).items() if k not in META}
        if "gfx" in base_s:
            base_s["gfx"] = drop_vi(base_s["gfx"], s.get("gfx", {}))
        s = _merge(base_s, s)
    s["name"] = name
    return s


def font_files(g):
    """every {"file": ...} entry under gfx.fonts and gfx.fonts_vi (the dicts themselves, so they can be annotated)."""
    return [x for blk in ("fonts", "fonts_vi") for f in (g.get(blk) or {}).values() if isinstance(f, dict)
            for x in (f.get("files") or []) if isinstance(x, dict) and x.get("file")]


def drop_vi(base, top):
    """base gfx without the Vietnamese substitutes of the font slots that `top` replaces with another family and gives
    no Vietnamese version of: a fonts_vi entry belongs to the font it was made for (otherwise every style's own font,
    e.g. noir's Courier New, turned back into Lora/Be Vietnam Pro in a Vietnamese film)."""
    fv = dict(base.get("fonts_vi") or {})
    tv = top.get("fonts_vi") or {}
    for k, f in (top.get("fonts") or {}).items():
        old = (base.get("fonts") or {}).get(k) or {}
        if k in fv and k not in tv and isinstance(f, dict) and f.get("family") != old.get("family"):
            fv.pop(k)
    return dict(base, fonts_vi=fv) if "fonts_vi" in base else base


def layer(name, base=None):
    """the part of a preset or style file that merges into the film's settings."""
    return {k: v for k, v in load(name, base).items() if k not in META} if name else {}


BRIEF_EXT = (".md", ".txt", ".docx", ".pdf", ".png", ".jpg", ".jpeg", ".webp")


def adopt(src, code):
    """a style the user brought for this film -> (value for film.json "style", note).
    .json: checked, copied to 04_Scripts_Code/style.json. A brief (.md/.txt/.docx/.pdf/image): copied as STYLE_BRIEF.<ext>
    for Claude to turn into style.json; the film keeps the default style until then. Anything else: a preset name."""
    if not os.path.isfile(src):
        load(src)                                       # preset name (fails with the list of presets)
        return src, f"preset {src}"
    ext = os.path.splitext(src)[1].lower()
    if ext == ".json":
        import shutil
        s = _read(src, src)
        bad = problems(s)
        here = os.path.dirname(os.path.abspath(src))
        if s.get("extends") and is_file(s["extends"]) and not os.path.isabs(s["extends"]):
            s["extends"] = os.path.normpath(os.path.join(here, s["extends"]))
        copied = []
        for f in font_files(s.get("gfx", {})):          # font files the user put next to the style (or gave by full path)
            p = f["file"] if os.path.isabs(f["file"]) else os.path.join(here, f["file"])
            if os.path.isfile(p):                       # -> 04_Scripts_Code/fonts/, so the film keeps them with its style.json
                os.makedirs(os.path.join(code, "fonts"), exist_ok=True)
                if os.path.normcase(os.path.abspath(p)) != os.path.normcase(os.path.join(code, "fonts", os.path.basename(p))):
                    shutil.copy2(p, os.path.join(code, "fonts", os.path.basename(p)))
                f["file"] = "fonts/" + os.path.basename(p)
                copied.append(os.path.basename(p))
            elif os.path.isabs(f["file"]) or not any(os.path.isfile(os.path.join(d, f["file"])) for d in PUBLIC_DIRS()):
                bad.append(f"font file {f['file']!r} not found (next to the style file or in templates/remotion/public)")
        json.dump(s, open(os.path.join(code, "style.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        load("style.json", code)                        # its extends chain must resolve
        return "style.json", (f"style file {os.path.basename(src)} -> 04_Scripts_Code/style.json"
                              + (f", fonts -> 04_Scripts_Code/fonts: {', '.join(copied)}" if copied else "")
                              + (f" (check: {'; '.join(bad)})" if bad else ""))
    if ext in BRIEF_EXT:
        import shutil
        shutil.copy2(src, os.path.join(code, "STYLE_BRIEF" + ext))
        return None, (f"style brief -> 04_Scripts_Code/STYLE_BRIEF{ext}: Claude turns it into 04_Scripts_Code/style.json"
                      f" (extends the nearest preset), then  doc.py <prj> style set style.json")
    sys.exit(f"style {src!r}: give a preset name, a .json style file, or a brief ({', '.join(BRIEF_EXT)})")


def available():
    out = []
    if os.path.isdir(STYLES_DIR):
        for f in sorted(os.listdir(STYLES_DIR)):
            if f.endswith(".json") and not f.startswith("_"):
                s = json.load(open(os.path.join(STYLES_DIR, f), encoding="utf-8"))
                out.append((f[:-5], s.get("label", ""), s.get("description", ""), s.get("extends")))
    return out


def gfx(P, roles=False, report=False):
    """the graphics block for Remotion: the film's gfx (style + film.json), on top of the base style's; Vietnamese
    narration (voice.language "vi") swaps in gfx.fonts_vi so diacritics render. roles=True (V3 copies): fonts by role
    (font_roles below) instead of the blind fonts_vi swap."""
    import copy
    ad = art_direction(P)
    if ad is not None or is_direction(P):
        return _gfx_v3native(P, ad, roles, report)
    base = load(BASE).get("gfx", {}) if os.path.exists(path(BASE)) else {}
    top = copy.deepcopy(P.cfg.get("gfx", {}))
    g = _merge(drop_vi(base, top), top)
    vi = str(P.cfg.get("voice", {}).get("language", "")).lower().startswith("vi")
    if roles:
        g["fonts"], g["font_roles"], g["font_warnings"] = font_roles(P, g, vi)
    elif vi and g.get("fonts_vi"):
        g["fonts"] = _merge(g.get("fonts", {}), g["fonts_vi"])
    g.pop("fonts_vi", None)
    g["style"] = P.cfg.get("style") or "(none)"
    return (g, []) if report else g


# Art Direction palette names (intake card: bg, ink, accent, second + any extra) -> the palette keys the components read
AD_PALETTE = {"ink": "text"}
PALETTE_NEED = ("text", "dim", "accent", "accent_text", "bg", "warm", "danger", "danger_text", "land", "sea")
DESIGN_NEED = ("background", "motion.style")


def _hex(c):
    c = c.lstrip("#")
    c = "".join(x * 2 for x in c) if len(c) == 3 else c
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def _mix(a, b, t):
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(_hex(a), _hex(b)))


def _gfx_v3native(P, ad, roles, report):
    """graphics block of a new film (Film Direction and/or Art Direction): no netflix-cold base.
    Order (later wins): film style gfx (preset or Film Direction) < Art Direction gfx_skills.json (palette, design, fonts)
    < film.json gfx. The Art Direction is never overridden in silence: a film-style value it replaces is reported, and a
    film.json override after the lock changes the fingerprint (GFX_CHANGED_AFTER_LOCK). Missing palette keys the components
    read are derived from the Art Direction's own colours (recorded in palette_derived), never taken from an old style;
    missing required design tokens / fonts are a DESIGN_REQUEST."""
    import copy
    notes, req = [], []
    raw_style = (load(P.cfg["style"], P.code).get("gfx") if P.cfg.get("style") else None) or {}
    fj = copy.deepcopy(_film_json(P).get("gfx") or {})
    g = copy.deepcopy(raw_style)
    if ad:
        pal = {AD_PALETTE.get(k, k): v for k, v in (ad.get("palette") or {}).items() if v}
        for k, v in pal.items():
            if (g.get("palette") or {}).get(k) not in (None, v):
                notes.append(f"FILM_STYLE_GFX_REPLACED: palette.{k} {g['palette'][k]} of the film style -> {v} (Art Direction)")
        if pal:                                           # the Art Direction's colours win; a key it leaves out keeps the chosen film
            g["palette"] = {**(g.get("palette") or {}), **pal}   # style's own (preset / Film Direction), else derived below: never netflix-cold
        if ad.get("design"):
            if g.get("design") and g["design"] != ad["design"]:
                notes.append("FILM_STYLE_GFX_REPLACED: design tokens of the film style -> the Art Direction's (gfx_skills.json design)")
            g["design"] = copy.deepcopy(ad["design"])
        for k in ("motion", "text_shadow", "grain", "scrim"):           # optional finer tokens the Art Direction may set
            if isinstance(ad.get("tokens"), dict) and k in ad["tokens"]:
                g[k] = ad["tokens"][k]
    g = _merge(g, fj)
    if ad and ad.get("status") == "locked" and any(fj.get(k) for k in ("palette", "design", "fonts")) and ad.get("locked_sha") != gfx_fingerprint(P, ad):
        notes.append("film.json gfx overrides the locked Art Direction (" + ", ".join(k for k in ("palette", "design", "fonts") if fj.get(k))
                     + "): allowed only once recorded with  doc.py <prj> style lock gfx --note \"...\"")
    pal = g.setdefault("palette", {})
    derived = []
    if pal.get("text") and pal.get("bg") and pal.get("accent"):
        rule = {"dim": lambda: _mix(pal["text"], pal["bg"], 0.35), "accent_text": lambda: _mix(pal["accent"], pal["text"], 0.4),
                "warm": lambda: pal.get("second") or pal["accent"], "danger": lambda: pal["accent"],
                "danger_text": lambda: _mix(pal.get("danger") or pal["accent"], pal["text"], 0.25),
                "land": lambda: _mix(pal["bg"], pal["text"], 0.12), "sea": lambda: pal["bg"]}
        for k in PALETTE_NEED:
            if not pal.get(k) and k in rule:
                pal[k] = rule[k]()
                derived.append(k)
    else:
        req.append("palette: bg, ink (text) and accent are needed (Art Direction gfx_skills.json palette)")
    if derived:
        g["palette_derived"] = derived
    d = g.get("design")
    if not isinstance(d, dict) or not d:
        req.append("design tokens: gfx_skills.json \"design\" (type slots and weights, background, depth, motion style, variants: "
                   "same keys as the Style Resolver, templates/remotion/src/lib/resolve.js DEFAULT)")
    else:
        req += [f"design.{k}: not set" for k in DESIGN_NEED if dig(d, k) in (None, "")]
    vi = str(P.cfg.get("voice", {}).get("language", "")).lower().startswith("vi")
    if roles:
        g["fonts"], g["font_roles"], fw = font_roles(P, g, vi)
        g["font_warnings"] = notes + fw
        req += [w for w in fw if w.startswith("FONT_ROLE_MISSING")]
    else:
        if vi and g.get("fonts_vi"):
            g["fonts"] = _merge(g.get("fonts", {}), g["fonts_vi"])
        g["font_warnings"] = notes
        if not g.get("fonts"):
            req.append("fonts: none chosen (Art Direction gfx_skills.json fonts)")
    g.pop("fonts_vi", None)
    g["style"] = P.cfg.get("style") or "(none)"
    if not roles:
        g.pop("font_warnings", None)
    return (g, req) if report else g


# ---------------------------------------------------------------- typography by role (V3.0-rc2)
# One decision per film, read by every component: display (titles, big numbers), body (labels, captions, running text),
# editorial (quotes, italics, a second voice), data (figures, codes, tables). The old slot names stay as aliases of the
# roles (text/sans -> body, serif -> editorial, mono -> data), so Film.jsx, Overlays.jsx, the families, the Style Resolver,
# the kits and custom compositions all draw with the fonts the art direction chose - never Jost/Georgia/Courier by default.
# Source order (later wins): base style < film style < art direction (04_Scripts_Code/gfx_skills.json "fonts") < film.json gfx.fonts.
ROLES = ("display", "body", "editorial", "data")
ROLE_OF = {"display": "display", "body": "body", "text": "body", "sans": "body", "editorial": "editorial", "serif": "editorial",
           "data": "data", "mono": "data"}
ALIASES = {"text": "body", "sans": "body", "serif": "editorial", "mono": "data"}
VI_PROBE = "ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹĐƯƠ"


def font_index():
    """{family: {"files": [...], "vietnamese": bool, "license": ...}} from the FONTS.json of the font libraries."""
    out = {}
    for d in PUBLIC_DIRS():
        f = os.path.join(d, "fonts", "FONTS.json")
        if os.path.isfile(f):
            for k, v in (json.load(open(f, encoding="utf-8")).get("families") or {}).items():
                out.setdefault(k, v)
    return out


def font_entry(x):
    """a family name (art direction, film.json "fonts get") -> {family, fallback, files} from the font library."""
    if isinstance(x, dict):
        return x
    v = font_index().get(x)
    if not v:
        return {"family": x, "fallback": "sans-serif", "files": []}
    return {"family": x, "fallback": "sans-serif", "files": [{k: f[k] for k in ("file", "weight") if k in f} | ({"style": "italic"} if f.get("italic") else {})
                                                            for f in v["files"]]}


def _font_path(P, rel):
    for d in [P.p("06_Graphics", "remotion", "public")] + PUBLIC_DIRS() + [P.code]:
        p = os.path.join(d, *rel.replace("\\", "/").split("/"))
        if os.path.isfile(p):
            return p
    return None


def has_vi(P, f):
    """True / False: the font's files carry the Vietnamese letters; None: cannot tell (installed font, no file)."""
    files = [x for x in f.get("files") or [] if x.get("style") != "italic"] or f.get("files") or []
    if not files:
        fam = font_index().get(f.get("family"), {})
        return fam.get("vietnamese")
    p = _font_path(P, files[0]["file"])
    if not p:
        return None
    try:
        from fontTools.ttLib import TTFont
        cmap = TTFont(p, lazy=True, fontNumber=0).getBestCmap() or {}
        return all(ord(c) in cmap for c in VI_PROBE)
    except Exception:
        return None


def _weights(f):
    """set of weights the font's files give (a variable "100 900" gives all)."""
    out = set()
    for x in f.get("files") or []:
        w = str(x.get("weight", "400")).split()
        lo, hi = int(w[0]), int(w[-1])
        out |= ({lo} if len(w) == 1 else {k for k in range(100, 1000, 100) if lo <= k <= hi} | {lo, hi})
    return out


def font_roles(P, g, vi):
    """(fonts for style.json: the four roles + their alias slots, report {role: {...}}, warnings)."""
    import copy
    src = {}
    PREF = {"display": ("display",), "body": ("body", "text", "sans"), "editorial": ("editorial", "serif"), "data": ("data", "mono")}
    # the style itself counts by role name only: its old slots (sans Jost, serif Georgia, mono Courier New) stay for compat
    # films and are never taken as a V3 role by default. The art direction and film.json may still use the old names.
    STYLE_PREF = {"display": ("display",), "body": ("body", "text"), "editorial": ("editorial",), "data": ("data",)}
    def take(fonts, where, pref=PREF):               # within one source the role name beats its old alias; later sources win
        for role, keys in pref.items():
            k = next((k for k in keys if (fonts or {}).get(k)), None)
            if k:
                src[role] = (copy.deepcopy(font_entry(fonts[k])), where + (f" ({k})" if k != role else ""))
    take(g.get("fonts"), "style", STYLE_PREF)
    ad = {}
    try:
        ad = (json.load(open(os.path.join(P.code, "gfx_skills.json"), encoding="utf-8")).get("fonts") or {})
    except (OSError, ValueError):
        pass
    take(ad, "art direction (gfx_skills.json)")
    try:
        film = json.load(open(os.path.join(P.code, "film.json"), encoding="utf-8")).get("gfx", {}).get("fonts")
    except (OSError, ValueError):
        film = None
    take(film, "film.json gfx.fonts")
    warn, rep = [], {}
    if "body" not in src and "display" in src:
        src["body"] = (src["display"][0], src["display"][1] + " (display, no body font chosen)")
    if "display" not in src and "body" in src:
        src["display"] = (src["body"][0], src["body"][1] + " (body, no display font chosen)")
    if "body" not in src:
        warn.append("FONT_ROLE_MISSING: the style and the art direction name no display or body font")
        return {}, {}, warn
    for role, base in (("editorial", "body"), ("data", "body")):
        if role not in src:
            src[role] = (src[base][0], f"= {base} (no {role} font chosen)")
    vi_sub = {ROLE_OF[k]: v for k, v in (g.get("fonts_vi") or {}).items() if k in ROLE_OF and v}
    t = (g.get("design") or {}).get("type") or {}
    slot_role = lambda sl: ROLE_OF.get(sl, "body")
    need_w = {}
    for part in ("title", "head", "body", "label", "number"):
        if t.get(f"{part}_slot") and t.get(f"{part}_weight"):
            need_w.setdefault(slot_role(t[f"{part}_slot"]), set()).add(int(t[f"{part}_weight"]))
    fonts = {}
    for role in ROLES:
        f, where = src[role][0], src[role][1]
        vi_ok = has_vi(P, f) if vi else None
        if vi and vi_ok is False:
            sub = vi_sub.get(role)
            if sub and has_vi(P, sub) is not False:
                warn.append(f"FONT_NO_VI: {f['family']} ({role}) has no Vietnamese letters: using {sub['family']} (fonts_vi) for this film")
                f, where, vi_ok = copy.deepcopy(sub), where + " -> fonts_vi", True
            else:
                warn.append(f"FONT_NO_VI: {f['family']} ({role}) has no Vietnamese letters and no fonts_vi substitute: diacritics will break")
        have = _weights(f)
        miss = sorted(w for w in need_w.get(role, ()) if have and w not in have)
        if miss:
            warn.append(f"FONT_WEIGHT_MISSING: {f['family']} ({role}) has no weight {miss} the design asks for (the browser would fake it)")
        fonts[role] = f
        rep[role] = {"family": f["family"], "from": where, "vietnamese": vi_ok, "weights": sorted(have) or "installed"}
    for a, role in ALIASES.items():
        fonts[a] = fonts[role]
    return fonts, rep, warn


ENGINE_PUBLIC = os.path.join(os.path.dirname(STYLES_DIR), "templates", "remotion", "public")
# private font library of this machine (fonts not cleared for the public repo, e.g. UVN): ~/.docpipe/public/fonts + FONTS.json
LOCAL_PUBLIC = os.path.join(os.path.expanduser("~"), ".docpipe", "public")
PUBLIC_DIRS = lambda: [ENGINE_PUBLIC] + ([LOCAL_PUBLIC] if os.path.isdir(LOCAL_PUBLIC) else [])


def system_fonts():
    """family names of the fonts installed in Windows (machine + this user), lower case; empty off Windows."""
    if not hasattr(system_fonts, "cache"):
        names = set()
        try:
            import winreg
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                try:
                    k = winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts")
                except OSError:
                    continue
                for i in range(winreg.QueryInfoKey(k)[1]):
                    n = winreg.EnumValue(k, i)[0].split(" (")[0]            # "Georgia Bold Italic (TrueType)"
                    for part in n.split(" & "):                             # "Cambria & Cambria Math (TrueType)"
                        names.add(part.strip().lower())
        except ImportError:
            pass
        system_fonts.cache = names
    return system_fonts.cache


def installed(family):
    """True if a Windows font of this family is installed (or the machine is not Windows: cannot tell)."""
    names = system_fonts()
    fam = family.lower()
    return not names or any(n == fam or n.startswith(fam + " ") for n in names)


def sync_fonts(P, g):
    """make every font file the graphics name servable by Remotion (staticFile = the project's public/ folder):
    a file missing there is copied from the engine's templates/remotion/public, from next to the style file that named
    it, or from its full path. Returns (g for src/style.json, [warnings]); unfound files are left out (the family then
    falls back to an installed font of that name, else the fallback) and named in the warnings."""
    import copy, shutil
    pub = P.p("06_Graphics", "remotion", "public")
    g, warn = copy.deepcopy(g), []
    for name, f in (g.get("fonts") or {}).items():
        keep = []
        for x in f.get("files") or []:
            rel = x["file"].replace("\\", "/")
            if os.path.isabs(rel):
                rel = "fonts/" + os.path.basename(rel)
            dst = os.path.join(pub, *rel.split("/"))
            if not os.path.isfile(dst):
                cand = [x.get("src"), x["file"] if os.path.isabs(x["file"]) else None]
                cand += [os.path.join(d, *rel.split("/")) for d in PUBLIC_DIRS()] + [os.path.join(P.code, *rel.split("/"))]
                got = next((c for c in cand if c and os.path.isfile(c)), None)
                if got:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(got, dst)
                    print(f"gfx: font {rel} -> 06_Graphics/remotion/public/{rel}")
            x.pop("src", None)
            if os.path.isfile(dst):
                keep.append(dict(x, file=rel))
            else:
                warn.append(f"font file {x['file']} ({name}: {f.get('family')}) not found: put it in templates/remotion/public/fonts"
                            f" or next to the style file; until then the graphics use "
                            + (f"the installed {f.get('family')}" if installed(f.get("family", "")) else f"the fallback ({f.get('fallback')})"))
        f["files"] = keep
        if not keep and f.get("family") and not installed(f["family"]):
            warn.append(f"font {f['family']} ({name}) has no file and is not installed in Windows: the graphics fall back to {f.get('fallback')}")
    return g, warn


def write_gfx(P, strict=False):
    """06_Graphics/remotion/src/style.json from the film's style; only for Remotion copies that read it (src/style.js).
    Copies the style's font files into the project's public/ first (sync_fonts). Rewritten only when it changed, so the
    stills hash does not move for nothing. Returns True when written.
    New films (Film Direction / Art Direction): missing required tokens -> DESIGN_REQUEST printed and style.json left as it
    is; strict=True (graphics renders) stops instead, and so does an Art Direction changed after its lock."""
    src = P.p("06_Graphics", "remotion", "src")
    if not os.path.exists(os.path.join(src, "style.js")):
        return False                          # films made before styles: their JSX keeps its own constants
    v3 = os.path.exists(os.path.join(src, "lib", "resolve.js"))
    g, req = gfx(P, roles=v3, report=True)
    locked = [m for w, m in lock_state(P) if w == "GFX_CHANGED_AFTER_LOCK"]
    if req or locked:
        msg = "\n  ".join([f"DESIGN_REQUEST: {r}" for r in req] + [f"GFX_CHANGED_AFTER_LOCK: {m}" for m in locked])
        if strict:
            sys.exit("graphics style not ready (the Art Direction decides these; no old style is used in their place):\n  " + msg)
        print("  ! gfx: " + msg.replace("\n  ", "\n  ! gfx: "))
        if req:
            return False
    if not v3:
        # a pre-V3 Remotion copy has no Style Resolver: keep its style.json exactly as before (no design tokens, no display font)
        g.pop("design", None)
        for slot in ("display", "text", "body", "editorial", "data"):     # V3 role slots: the old JSX never reads them
            (g.get("fonts") or {}).pop(slot, None)
    fw = g.pop("font_warnings", [])
    g, warn = sync_fonts(P, g)
    warn = fw + warn
    for w in dict.fromkeys(warn):
        print(f"  ! gfx: {w}")
    dst = os.path.join(src, "style.json")
    new = json.dumps(g, ensure_ascii=False, indent=1)
    if os.path.exists(dst) and open(dst, encoding="utf-8").read() == new:
        return False
    open(dst, "w", encoding="utf-8").write(new)
    return True


# ---------------------------------------------------------------- picture: grade curve, vignette + letterbox
def curve(g):
    """per-channel 256-entry curves (b, g, r) for render.grade: S-curve of strength `contrast`, blacks lifted by `lift`,
    `cool` tints blue (negative = warm), `warm` is the same tint the other way."""
    x = np.arange(256) / 255.0
    c, lift = g.get("contrast", 0.2), g.get("lift", 3)
    lut = np.clip(((1 - c) * x + c * x * x * (3 - 2 * x)) * 255 + lift, 0, 255)
    t = g.get("cool", 0.0) - g.get("warm", 0.0)
    return np.clip(lut * (1 + t), 0, 255), lut, np.clip(lut * (1 - t * 2 / 3), 0, 255)


def vignette(g, W, H):
    """multiplier (H, W) float32: 1 = untouched; the vignette darkens the corners, a letterbox (e.g. 2.39) blacks the bars."""
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - g.get("vignette", 0.22) * np.clip(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2 - 0.25, 0, 1.5) / 1.5
    lb = g.get("letterbox") or 0
    if lb and W / lb < H:
        bar = int(round((H - W / lb) / 2))
        v[:bar] = 0
        v[H - bar:] = 0
    return v.astype(np.float32)


# ---------------------------------------------------------------- house rules (lint, audio)
def check(P, overlays=None, music=None):
    """(summary, [warnings]) of the film against its style's rules. overlays: the overlays.json list; music: [(t_in, t_out)]."""
    R, warn, bits = P.cfg.get("rules", {}), [], []
    try:
        TL = P.timeline()
    except FileNotFoundError:
        return "no timeline yet", []
    minutes = TL["end"] / 60
    if overlays is not None:
        # V3 (user decision 07/12/2026): content graphics vs identity graphics, count + on-screen time, echo text cards
        from .gfxplan import stats
        b, w = stats(P, overlays, R)
        bits += b
        warn += w
    if music is not None and R.get("music_coverage") is not None:
        speech = sum(l["end"] - l["start"] for l in TL["lines"]) or 1
        on = 0.0
        for l in TL["lines"]:
            t = l["start"]
            for a, b in sorted((max(l["start"], a), min(l["end"], b)) for a, b in music):
                if b > max(a, t):
                    on += b - max(a, t); t = b
        cov, want = on / speech, R["music_coverage"]
        bits.append(f"music {cov * 100:.0f}% (>= {want * 100:.0f}%)")
        if cov < want - 0.02:
            warn.append(f"warning: music under {cov * 100:.0f}% of the narration, style wants >= {want * 100:.0f}%")
    return f"{P.cfg.get('style') or '(no style)'}: " + (", ".join(bits) or "nothing to check yet"), warn


def show(P):
    """doc.py <prj> style: the film's style and the settings it ends up with."""
    name = P.cfg.get("style")
    print(f"style: {name or '(none: engine defaults)'}")
    if name:
        s = load(name, P.code)
        print(f"  {s.get('label', '')} - {s.get('description', '')}")
        if s.get("extends"):
            print(f"  extends {s['extends']}")
        if s.get("status"):                              # a Film Direction (docs/NHAN_KICH_BAN.md): every session reads this
            raw = own_file(P)[1] or {}
            print(f"  FILM DIRECTION  status {raw.get('status')}" + (f", locked {raw['locked'].get('at')}" if raw.get("locked") else "")
                  + "  (keep the overall look; adapt per chapter within notes.chapters; chapter notes are guidance, not engine settings)")
            for x in direction_problems(s):
                print(f"  ! FILM_DIRECTION_INCOMPLETE {x}")
    ad = art_direction(P)
    if ad:
        print(f"  ART DIRECTION   gfx_skills.json status {ad.get('status')}" + (f", locked {ad.get('locked_at')}" if ad.get("locked_at") else "")
              + "  (palette, design tokens and fonts of the graphics: not the film style's)")
    for w, m in lock_state(P):
        print(f"  ! {w}: {m}")
    C = P.cfg
    g = C["render"]["grade"]
    print(f"  grade     contrast {g.get('contrast', 0.2)}, lift {g.get('lift', 3)}, cool {g.get('cool', 0)}, warm {g.get('warm', 0)},"
          f" saturation {g.get('saturation')}, vignette {g.get('vignette')}, letterbox {g.get('letterbox') or 'off'}")
    e = C["edit"]
    print(f"  cuts      target {e['target']} s ({e['min']}-{e['max']}), fade {e.get('fade')}")
    t = C["timing"]
    print(f"  timing    gap_line {t['gap_line']}, gap_block {t['gap_block']}, act_card {t['act_card']}, end_text {t['end_text']}")
    print(f"  audio     lufs {C['audio']['lufs']}, duck {C['audio']['duck_db']} dB")
    print(f"  rules     {json.dumps(C.get('rules', {}), ensure_ascii=False)}")
    v3 = os.path.exists(P.p("06_Graphics", "remotion", "src", "lib", "resolve.js"))
    gf, req = gfx(P, roles=v3, report=True)
    for r in req:
        print(f"  ! DESIGN_REQUEST {r}")
    print(f"  palette   {json.dumps(gf.get('palette', {}))}")
    print(f"  fonts     " + ", ".join(f"{k}={v.get('family')}" for k, v in gf.get("fonts", {}).items() if not v3 or k in ROLES))
    verbose = getattr(P, "_style_verbose", False)
    for k, v in (C.get("notes") or {}).items():
        if k == "chapters" and isinstance(v, dict) and not verbose:
            print(f"  notes.chapters: {len(v)} chapters ({', '.join(list(v)[:8])})  (-v to expand)")
        else:
            print(f"  notes.{k}: {v}")


def run(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    if args[:1] == ["sync"]:                             # doc.py <prj> style sync [--force]: write src/style.json + copy fonts
        ok = write_gfx(P, strict="--force" not in args)
        if ok:
            print(f"style sync: {P.cfg.get('style') or '(none)'} -> 06_Graphics/remotion/src/style.json")
        else:
            print("style sync: nothing written (no style.js in project, or Art Direction still incomplete)")
        return
    if args[:1] == ["lock"]:                             # doc.py <prj> style lock [gfx] [--note "why"]
        note = args[args.index("--note") + 1] if "--note" in args and args.index("--note") + 1 < len(args) else ""
        return lock(P, "gfx" if "gfx" in args[1:2] else "film", note)
    if args[:1] == ["set"] and len(args) > 1:            # doc.py <prj> style set <preset | file.json | brief>
        src = args[1]
        if not os.path.isfile(src) and is_file(src):    # a file already in 04_Scripts_Code, e.g. style.json
            load(src, P.code)
            value, note = src, f"style file 04_Scripts_Code/{src}"
        else:
            value, note = adopt(src, P.code)
        print(note)
        if value is None:
            return
        args = ["set", value]
        cfg_p = os.path.join(P.code, "film.json")
        raw = json.load(open(cfg_p, encoding="utf-8"))
        raw["style"] = args[1]
        json.dump(raw, open(cfg_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        from .ctx import Project
        write_gfx(Project(P.root), strict=False)
        print(f"film.json: style = {args[1]}  (film.json keys still override the style; then: build, gfx stills --all, premiere)")
        return
    P._style_verbose = "-v" in args or "--notes" in args
    show(P)


def list_styles():
    sys.stdout.reconfigure(encoding="utf-8")
    for n, label, desc, ext in available():
        print(f"  {n:18} {label}{'  (extends ' + ext + ')' if ext else ''}\n  {'':18} {desc}")
