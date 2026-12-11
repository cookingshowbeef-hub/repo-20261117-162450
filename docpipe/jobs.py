"""Graphics jobs (V3): manifest generator + one-command runner. Deterministic: no LLM, no aesthetic judgement.

  doc.py <prj> job <id>                 -> 06_Graphics/jobs/JOB_<id>.json
  doc.py <prj> runjob <id> [--dry-run] [--force] [--preview] [--no-sheet] [--from verify|qa|sheet|preview]
  doc.py <prj> job <id> --design-qa PASS|FAIL --checks layout=pass,typography=pass,... [--note "..."]
                                        -> 06_Graphics/jobs/<id>.design_qa.json (Claude's design check of the style frame)

Quality contract (V3.0-rc2, in the manifest as "quality"): the graphic's level L1-L4 (overlays.json "route"), what that
level must show, and the gate. An L3/L4 graphic needs, before any animation is rendered: a style frame (creative.style_frame
or 06_Graphics/styleframes/<id>*.png|jpg) and a design QA PASS bound to the composition by fingerprint (design_fp), every check of DESIGN_CHECKS
pass (or na). In a "gfx_routing": "v3" film a missing one blocks job/runjob; in an old ("compat") film it is a warning.
A NEEDS_DESIGN route always blocks. Visual approval stays the person's (approvals.json); nothing here sets it.

JOB_<id>.json = "engine" (everything the engine can read: timing, narration, word cues, locked style, skill, component
source, assets, render settings, outputs, QA) + "creative" (only what Claude decided, copied from 06_Graphics/jobs/<id>.creative.json:
animation, cue phrases, fixes, style frame, notes, limits). The generator never writes animation or design: a custom hero
(level 3) without a creative file is reported as missing input. Cue phrases are resolved to seconds here, so nobody copies
timestamps, fonts or colours by hand.

Runner steps: validate -> render (gfx_engines adapter) -> verify (codec, alpha, size, fps, frames) -> qa (qa_frames.mjs +
tools/gfx_qa.py check) -> sheet (gfx_qa.py sheet) -> preview (gfx_qa.py proxy, only with --preview). State and fingerprint in
06_Graphics/jobs/<id>.state.json: a step already done for the same fingerprint is skipped (resume after a failure, cache hit);
a changed input (composition source and its local imports, assets, fonts, style, word cues, duration, props, render settings,
engine version) renders a new .vN (the old files stay). Logs go to 06_Graphics/jobs/logs/, never to the console.
"""
import fnmatch, glob, hashlib, json, os, re, subprocess, sys, time

from .ctx import DOC_ROOT, setting
from . import gfx_engines

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET_REGISTRY = setting("DOCPIPE_GFX_ASSETS") or os.path.join(
    DOC_ROOT, "03. Hình ảnh, Đồ họa & Font chữ - Images, Overlays & Fonts", "05. Thư viện Asset đồ họa - GFX Asset Library", "ASSET_REGISTRY.json")
META = ("skill", "techniques", "style_family", "reference_id", "layout_variant", "presentation_mode", "engine", "level", "necessity")
CREATIVE = ("animation", "cues", "fixes", "style_frame", "notes", "limits", "qa_times")
STEPS = ("render", "verify", "qa", "sheet", "preview")
DESIGN_CHECKS = ("layout", "typography", "depth", "detail", "explains", "cinematic", "narration_fit", "footage_integration", "rhythm", "science")
MINIMUM = {
    1: "functional: clear, legible, on-style; a minimal layout is fine",
    2: "adaptive: a V3 family layout with the film's type roles and tokens; real data/structure, not a text echo of the narration",
    3: "scientific: a composition that explains (section, map, mechanism, data) with real data/assets, depth and motion where they"
       " carry meaning; a schematic or minimal picture only where it is the clearest one (necessity says why), never as a fallback;"
       " recolouring/re-fonting an old component is not an upgrade",
    4: "hero: a designed scene at the film's top level - assets, texture, light, depth and motion pinned to the words;"
       " restraint on purpose is fine, a wireframe fallback is not; 3D or texture only where the content calls for it",
}
EXT = (".png", ".jpg", ".jpeg", ".webp", ".svg", ".json", ".geojson", ".tif", ".tiff", ".mp4", ".mov", ".webm")


class JobError(SystemExit):
    pass


def jdir(P, *parts):
    return P.p("06_Graphics", "jobs", *parts)


def _read(p, default=None):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


# ---------------------------------------------------------------- engine facts
def overlay_row(P, gid):
    p = P.out("overlays.json")
    rows = _read(p) or []
    row = next((o for o in rows if o.get("id") == gid), None)
    if not row:
        raise JobError(f"{gid}: not in {p} (run doc.py <prj> overlays, or set DOC_OUT to the folder holding it)")
    return row, p


def narration(P, start, end):
    """lines that overlap [start, end] and their words, with times relative to the graphic's start."""
    lines, words = [], []
    for ln in P.timeline()["lines"]:
        if ln["end"] <= start or ln["start"] >= end:
            continue
        lines.append({"id": ln["id"], "t": round(ln["start"] - start, 2), "text": ln["text"]})
        try:
            ws = P.words(ln["id"])
        except (FileNotFoundError, OSError):
            raise JobError(f"{ln['id']}: no .words.json in 01_Voice/lines (run doc.py <prj> voice)")
        for w, a, b in ws:
            t = round(ln["start"] + a - start, 2)
            if -0.05 <= t <= end - start:
                words.append([w, t, round(ln["start"] + b - start, 2)])
    return lines, words


norm = lambda s: re.sub(r"[^\w']+", " ", s.lower()).split()


def find(words, phrase, nth=1):
    """index range (i, j) of the nth occurrence of `phrase` in the narration words, or None."""
    want = norm(phrase)
    toks = [norm(w)[0] if norm(w) else "" for w, _, _ in words]
    hits = [i for i in range(len(toks) - len(want) + 1) if want and toks[i:i + len(want)] == want]
    return (hits[nth - 1], hits[nth - 1] + len(want) - 1) if len(hits) >= nth else None


def cue(words, phrase):
    """time (s, relative) of the first word of `phrase`, or None (a plain cue = the start of the phrase)."""
    r = find(words, phrase)
    return words[r[0]][1] if r else None


def resolve_cue(words, c):
    """one creative cue -> (label, seconds or None, detail). A cue is a phrase string (its first word's start) or
    {"phrase": "...", "anchor": "start" | "end" | "word", "word": "...", "nth": 1, "offset": 0.0, "t": <locked seconds>, "label": "..."}:
      start = onset of the phrase's first word, end = end of its last word, word = onset of `word` inside the phrase;
      offset (s) is added on purpose; "t" locks the time: it is kept as written (never moved when the manifest is made
      again) and only checked against the words (drift reported, not corrected)."""
    if isinstance(c, str):
        c = {"phrase": c}
    ph, anchor, nth, off = c.get("phrase", ""), c.get("anchor", "word" if c.get("word") else "start"), int(c.get("nth", 1)), float(c.get("offset", 0))
    label = c.get("label") or (ph if anchor == "start" and not off else f"{ph} @{c.get('word') or anchor}{f'{off:+g}' if off else ''}")
    r = find(words, ph, nth)
    det = {"phrase": ph, "anchor": anchor, "offset": off}
    t = None
    if r:
        i, j = r
        if anchor == "end":
            t = words[j][2]
        elif anchor == "word":
            k = next((k for k in range(i, j + 1) if norm(words[k][0])[:1] == norm(c.get("word", ""))[:1]), None)
            t = words[k][1] if k is not None else None
            if k is None:
                det["error"] = f"word {c.get('word')!r} is not in the phrase"
        else:
            t = words[i][1]
        t = round(t + off, 2) if t is not None else None
    else:
        det["error"] = f"phrase {ph!r} is not in the narration (occurrence {nth})"
    if "t" in c:                                     # locked by Claude: kept, only checked
        det["locked"] = True
        det["drift_s"] = round(c["t"] - t, 2) if t is not None else None
        t = c["t"]
    return label, t, det


def component(rem, kind):
    """(level, entry source file) of the component that draws `kind`: the film's src/custom first (they win), then the
    V3 families registry (directly or through gfxplan.KIND_FAMILY), then, for old films only, the legacy Film.jsx map."""
    src = os.path.join(rem, "src")
    for f in sorted(glob.glob(os.path.join(src, "custom", "*.js*"))):
        if f.endswith(".bak") or ".bak_" in f:
            continue
        s = open(f, encoding="utf-8").read()
        m = re.search(rf"\b{re.escape(kind)}\s*:\s*(\w+)", s)
        if m:
            name = m.group(1)
            imp = re.search(rf"import\s*\{{[^}}]*\b{name}\b[^}}]*\}}\s*from\s*'(\.[^']+)'|import\s+{name}\s+from\s*'(\.[^']+)'", s)
            if imp:
                return 3, resolve_import(os.path.dirname(f), imp.group(1) or imp.group(2))
            return 3, f
    reg = _read(os.path.join(src, "families", "registry.json"), {})
    from .gfxplan import KIND_FAMILY                   # an old kind drawn by a family (stat -> words, end_text -> end ...)
    fam = kind if kind in (reg.get("families") or {}) else KIND_FAMILY.get(kind, (None,))[0]
    if fam in (reg.get("families") or {}):
        f = os.path.join(src, "families", f"{fam}.jsx")
        return reg["families"][fam].get("level", 2), f if os.path.exists(f) else os.path.join(src, "families", "index.js")
    film = os.path.join(src, "Film.jsx")               # films made before V3 Native (compat) only: the V3 template has none
    if os.path.exists(film) and re.search(rf"\b{re.escape(kind)}\s*:", open(film, encoding="utf-8").read()):
        return 1, film
    return None, None


def resolve_import(base, rel):
    p = os.path.normpath(os.path.join(base, rel))
    for c in (p, p + ".jsx", p + ".js", os.path.join(p, "index.js"), os.path.join(p, "index.jsx")):
        if os.path.isfile(c):
            return c
    return p


def local_deps(entry):
    """the entry file and every relative import it pulls in, recursively (not node_modules, not the whole src/)."""
    seen, todo = [], [entry]
    while todo:
        f = todo.pop()
        if f in seen or not os.path.isfile(f):
            continue
        seen.append(f)
        for rel in re.findall(r"""(?:import|from)\s*['"](\.[^'"]+)['"]""", open(f, encoding="utf-8").read()):
            todo.append(resolve_import(os.path.dirname(f), rel))
    return seen


def assets(rem, entry, gid):
    """files the composition reads from public/: staticFile('x') literals and the folder of staticFile(`dir/${...}`).
    -> (found [rel], missing [rel])."""
    pub = os.path.join(rem, "public")
    s = open(entry, encoding="utf-8").read() if entry and os.path.isfile(entry) else ""
    dirs = set(re.findall(r"staticFile\(\s*`([^`$]*)/\$\{", s))
    lits = set(re.findall(r"staticFile\(\s*['\"]([^'\"]+)['\"]", s))
    found, missing = set(), []
    for d in dirs:
        full = os.path.join(pub, *d.split("/"))
        if not os.path.isdir(full):
            missing.append(d + "/")
            continue
        found |= {f"{d}/{f}" for f in os.listdir(full) if os.path.isfile(os.path.join(full, f))}
        # names written as plain strings next to the dynamic folder must exist there
        for n in set(re.findall(r"""['"]([\w.\-]+\.(?:png|jpe?g|webp|svg))['"]""", s)):
            if not os.path.isfile(os.path.join(full, n)) and not any(os.path.isfile(os.path.join(pub, *x.split("/"), n)) for x in dirs):
                missing.append(f"{d}/{n}")
    for l in lits:
        (found.add(l) if os.path.isfile(os.path.join(pub, *l.split("/"))) else missing.append(l))
    if not dirs and not lits and os.path.isdir(os.path.join(pub, "assets", gid.lower())):
        d = f"assets/{gid.lower()}"
        found |= {f"{d}/{f}" for f in os.listdir(os.path.join(pub, *d.split("/")))}
    return sorted(found), sorted(set(missing))


def registry_info(files):
    reg = _read(ASSET_REGISTRY, {})
    items = reg.get("assets") or []
    items = list(items.values()) if isinstance(items, dict) else items
    out = {}
    for f in files:
        b = os.path.basename(f)
        hit = next((a for a in items if any(fnmatch.fnmatch(b, os.path.basename(g.strip())) for g in str(a.get("files", "")).split(","))), None)
        out[f] = {"registry_id": hit.get("id"), "licence": hit.get("licence"), "src": hit.get("src")} if hit else None
    return out


def next_version(out_dir, gid, kind):
    vs = [int(m.group(1)) for f in (os.listdir(out_dir) if os.path.isdir(out_dir) else [])
          for m in [re.match(rf"{re.escape(gid)}_{re.escape(kind)}\.v(\d+)\.mov$", f)] if m]
    plain = os.path.exists(os.path.join(out_dir, f"{gid}_{kind}.mov"))
    return max(vs + [1 if plain else 0]) + 1


def engine_version(rem):
    nm = os.path.join(rem, "node_modules")
    v = (_read(os.path.join(nm, "remotion", "package.json"), {}) or {}).get("version")
    ch = os.path.join(nm, ".remotion", "chrome-headless-shell", "VERSION")
    return {"remotion": v, "chrome": open(ch).read().strip() if os.path.exists(ch) else None}


def build(P, gid):
    """-> (job dict, [problems]). Problems = missing required data (the job cannot run)."""
    from .style import gfx as style_gfx, lock_state, is_direction, own_file, art_direction
    from .gfxplan import directing
    row, ov_path = overlay_row(P, gid)
    probs = []
    kind, p = row["kind"], row.get("p", {})
    dur = p.get("dur") or ((row["end"] - row["start"]) if "end" in row and "start" in row else None)
    if dur is None:
        probs.append("no duration (p.dur or start/end) in the overlay row")
    if "start" not in row or "end" not in row:
        probs.append("no start/end on the film clock in the overlay row: run doc.py <prj> overlays (overlay_spec.py) so narration and word cues can be read")
        lines, words = [], []
    else:
        lines, words = narration(P, row["start"], row["end"])
    rem = P.p("06_Graphics", "remotion")
    level, entry = component(rem, kind)
    if not entry:
        probs.append(f"no component draws kind {kind!r} (src/custom, families/registry.json): a design task (NEEDS_DESIGN)")
    deps = local_deps(entry) if entry else []
    found, missing = assets(rem, entry, gid) if entry else ([], [])
    if missing:
        probs.append("MISSING_ASSET " + ", ".join(missing))
    plan = dict(p.get("v3") or {}, **(row.get("meta") or {}))          # the overlay row's 6th element (overlays.py)
    meta = {k: row.get(k, p.get(k, plan.get(k))) for k in META}
    meta = {k: v for k, v in meta.items() if v is not None}
    level = meta.get("level", level)
    skills = _read(os.path.join(P.code, "gfx_skills.json"), {}) or {}
    per = (skills.get("per_graphic") or {}).get(gid, {})
    new_film = is_direction(P) or art_direction(P) is not None          # V3 Native: fonts by role from the Art Direction
    g, design_req = style_gfx(P, roles=new_film, report=True)
    # missing Art Direction tokens / an unrecorded change: a DESIGN task (the manifest and the worker brief are still made,
    # the style frame may be designed), never missing data; only the production render waits (design_gate below)
    style_gate = [f"DESIGN_REQUEST: {r} (the Art Direction decides it, in gfx_skills.json: no old style is used in its place)" for r in design_req]
    style_gate += [f"{w}: {m}" for w, m in lock_state(P) if w == "GFX_CHANGED_AFTER_LOCK"]
    film_dir = None                                  # only what a graphics worker needs of the Film Direction: the look + this chapter
    if is_direction(P):
        fd_notes = P.cfg.get("notes") or {}
        sec = {ln["id"].split("_")[0] for ln in lines if "_" in str(ln.get("id"))}
        film_dir = {"status": (own_file(P)[1] or {}).get("status"),
                    **{k: fd_notes.get(k) for k in ("concept", "visual_identity", "color") if fd_notes.get(k)},
                    "chapter": {s: v for s, v in (fd_notes.get("chapters") or {}).items() if s in sec} or None,
                    "note": "harmony only: the Art Direction (gfx_skills.json, src/style.json) decides palette, tokens and fonts"}
    cre_p = jdir(P, f"{gid}.creative.json")
    cre = _read(cre_p, {}) or {}
    unknown = sorted(set(cre) - set(CREATIVE) - {"_doc"})
    if unknown:
        probs.append(f"creative file has unknown keys {unknown} (allowed: {', '.join(CREATIVE)})")
    cues, cue_detail = {}, {}
    for c in cre.get("cues") or []:
        label, t, det = resolve_cue(words, c)
        if t is None:
            probs.append(f"cue {label!r}: {det.get('error')}")
        elif det.get("error") and not det.get("locked"):
            probs.append(f"cue {label!r}: {det['error']}")
        if det.get("locked") and det.get("drift_s") not in (None, 0, 0.0) and abs(det["drift_s"]) > 0.05:
            det["warning"] = f"locked at {t} s, the words now put it at {round(t - det['drift_s'], 2)} s (kept; change it in the creative file if meant)"
        cues[label], cue_detail[label] = t, det
    design_gate = list(style_gate)                   # blocks the production render only, never the manifest or the style frame
    if level == 3 and not cre.get("animation"):
        design_gate.append(f"custom hero (level 3) without creative.animation: Claude writes {os.path.relpath(cre_p, P.root)} (animation, cues, fixes); the engine does not invent it")
    q, qblock, qwarn = quality(P, gid, row, cre)
    design_gate += qblock
    if design_gate:                                  # NEEDS_DESIGN / no style frame / no design QA -> a design task, not a dead end
        q["blocking"] = design_gate
        q["design_task"] = (("first complete the Art Direction in 04_Scripts_Code/gfx_skills.json (palette, \"design\" tokens, fonts; a change after"
                             " its lock: doc.py <prj> style lock gfx --note ...), then write src/style.json (doc.py <prj> style shows what is missing); "
                             if style_gate else "") +
                            f"design {gid} (L{q['level']}): write/fix the composition ({os.path.relpath(entry, P.root) if entry else 'src/custom/<Film>.jsx'}),"
                            f" render ONE still as the style frame -> 06_Graphics/styleframes/{gid}_<name>.png"
                            f" (OV_OUT=<dir> node render_ov.mjs stills {gid}, or qa_frames.mjs), look at it, then"
                            f" doc.py <prj> job {gid} --design-qa PASS|FAIL --checks ...; no MOV until the design QA passes")
    out_dir = P.p("06_Graphics", "render", "ov")
    scale = int(setting("OV_SCALE") or 1)
    job = {
        "_doc": "generated by doc.py <prj> job; do not edit: change the overlay row, the style, gfx_skills.json or the creative file, then run it again",
        "graphic_id": gid, "kind": kind,
        "engine": {
            "narration": lines,
            "start": row.get("start"), "end": row.get("end"), "duration_s": dur, "beats_s": p.get("at"),
            "words": words, "cues_s": cues, "cue_detail": cue_detail,
            "locked_style": {"style": P.cfg.get("style"), "palette": g.get("palette"),
                             "fonts": {k: {"family": v.get("family"), "files": [x.get("file") for x in v.get("files") or []]} for k, v in (g.get("fonts") or {}).items()},
                             "style_json": os.path.relpath(os.path.join(rem, "src", "style.json"), P.root),
                             **({"film_direction": film_dir} if film_dir else {})},
            "skill": {"primary": skills.get("primary"), "secondary": skills.get("secondary"), "this_graphic": per or None,
                      "film_fonts_note": skills.get("fonts"), "style_note": skills.get("style")},
            "meta": meta, "level": level,
            "directing": directing(P, row) if "start" in row and "end" in row else None,
            "component": os.path.relpath(entry, P.root) if entry else None,
            "sources": [os.path.relpath(f, P.root) for f in deps],
            "assets": found, "assets_registry": registry_info(found),
            "props": p,
            "render": {"engine": meta.get("engine", "remotion"), "fps": 30, "width": 1920 * scale, "height": 1080 * scale,
                       "codec": "prores 4444", "alpha": True, "versions": engine_version(rem)},
            "output": {"dir": os.path.relpath(out_dir, P.root), "name": f"{gid}_{kind}.v<N>.mov", "next_version": next_version(out_dir, gid, kind)},
            "qa": {"checks": ["codec", "alpha_channel", "size", "fps", "frames"], "probes": ["TEXT_CLIPPED", "SAFE_AREA", "FONT_MISSING", "FIT_OVERFLOW", "MISSING_ASSET"],
                   "qa_times": cre.get("qa_times") or sorted({round(t, 2) for t in [0.8] + list(cues.values() or []) + [max(0.5, (dur or 1) - 1.1)] if t is not None}),
                   "visual_approval": "PENDING (person only; the runner never sets it)"},
            "overlays_json": ov_path,
        },
        "creative": {k: cre[k] for k in CREATIVE if k in cre} or None,
        "quality": dict(q, warnings=qwarn),
        "missing": probs,
    }
    return job, probs


TIMING_PROPS = {"at", "dur", "start", "end", "t0", "t1"}   # timing only: retiming does not change the approved design


def _component_source(entry, kind):
    """the component's own source: its file without the blocks of the other components that file registers
    (several heroes can share one file; editing one must not make the others stale)."""
    s = open(entry, encoding="utf-8").read()
    exports = re.findall(r"export const \w+\s*=\s*\{([^}]*)\}", s)
    names = dict(re.findall(r"['\"]?([\w-]+)['\"]?\s*:\s*(\w+)", ",".join(exports)))
    mine = names.get(kind)
    for k, name in names.items():
        if name == mine:
            continue
        m = re.search(rf"^const {name}\s*=.*?(?=^const [A-Z]\w*\s*=|^// =+|^export const|\Z)", s, re.M | re.S)
        if m:
            s = s.replace(m.group(0), "")
    return s


def design_fp(P, gid, row, kind=None):
    """fingerprint of what the design QA judged: composition kind + route, the component source, the props that shape it
    (timing excluded), the locked style, its font files, the assets and the style frame files. -> {part: hash, "all": hash}."""
    kind = kind or row["kind"]
    rem = P.p("06_Graphics", "remotion")
    sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else str(b).encode()).hexdigest()[:16]
    _, entry = component(rem, kind)
    comp = b""
    if entry and os.path.isfile(entry):
        comp = _component_source(entry, kind).encode()
        for f in local_deps(entry)[1:]:
            comp += b"\0" + open(f, "rb").read()
    r = row.get("route") or {}
    parts = {"kind": sha(json.dumps([kind] + ([r.get("family"), r.get("layout_variant")] if kind == row["kind"] else []))),
             "component": sha(comp)}
    p = {k: v for k, v in (row.get("p") or {}).items() if k not in TIMING_PROPS and k not in ("kind", "v3", "qa")}
    parts["props"] = sha(json.dumps(p, sort_keys=True, ensure_ascii=False))
    sj = _read(os.path.join(rem, "src", "style.json"), {}) or {}
    parts["style"] = sha(json.dumps({k: sj.get(k) for k in ("palette", "design", "fonts", "text_shadow", "grain", "scrim")}, sort_keys=True))
    fonts = b""
    for v in (sj.get("fonts") or {}).values():
        for x in v.get("files") or []:
            fp = os.path.join(rem, "public", *(x.get("file") or "").split("/"))
            fonts += (x.get("file") or "").encode() + (open(fp, "rb").read() if os.path.isfile(fp) else b"MISSING")
    parts["fonts"] = sha(fonts)
    found, _ = assets(rem, entry, gid) if entry else ([], [])
    parts["assets"] = sha(b"".join(a.encode() + open(os.path.join(rem, "public", *a.split("/")), "rb").read() for a in found))
    parts["style_frame"] = sha(b"".join(open(f, "rb").read() for f in style_frames(P, gid)))
    parts["all"] = sha(json.dumps(parts, sort_keys=True))
    return dict(parts, kind_name=kind)


def qa_stale(P, gid, row, dq):
    """[] when the design QA still describes what would render now, else the parts that changed."""
    old = dq.get("fingerprint") or {}
    if not old:
        return ["unbound (design QA recorded before fingerprints: record it again)"]
    now = design_fp(P, gid, row)
    out = []
    if old.get("kind_name") != row["kind"]:
        out.append(f"kind: the QA judged composition {old.get('kind_name')!r}, the row draws {row['kind']!r}")
    out += [k for k in ("component", "props", "style", "fonts", "assets", "style_frame") if old.get(k) != now.get(k)]
    if old.get("kind_name") == row["kind"] and old.get("kind") != now.get("kind"):
        out.append("route (family / layout variant)")
    return out


def style_frames(P, gid, cre=None):
    """the graphic's style frame files: creative.style_frame, else 06_Graphics/styleframes/<id>*.png|jpg (or a folder <id>/)."""
    cre = cre if cre is not None else (_read(jdir(P, f"{gid}.creative.json"), {}) or {})
    out = []
    sf = cre.get("style_frame")
    for x in ([sf] if isinstance(sf, str) else sf or []):
        p = x if os.path.isabs(x) else P.p(x)
        if os.path.isfile(p):
            out.append(p)
    d = P.p("06_Graphics", "styleframes")
    out += sorted(glob.glob(os.path.join(d, f"{gid}*.png")) + glob.glob(os.path.join(d, f"{gid}*.jpg"))
                  + glob.glob(os.path.join(d, gid, "*.png")) + glob.glob(os.path.join(d, gid, "*.jpg")))
    return list(dict.fromkeys(out))


def quality(P, gid, row, cre=None):
    """(quality contract for the manifest, blocking problems, warnings) of one graphic."""
    from .gfxplan import route, routing_mode
    r = row.get("route") or {k: v for k, v in route(P, row.get("gfx", 0), row["kind"], row.get("meta"), row.get("p", {})).items() if k != "props"}
    lvl, mode = r["level"], routing_mode(P)
    frames = style_frames(P, gid, cre)
    dq = _read(jdir(P, f"{gid}.design_qa.json"))
    block, warn = [], []
    if mode == "v3" and r.get("engine") == "legacy":     # overlays.json written before V3 Native: the stored route is out of date
        r = {k: v for k, v in route(P, row.get("gfx", 0), row["kind"], row.get("meta"), {k: v for k, v in row.get("p", {}).items() if k != "v3"}).items() if k != "props"}
        warn.append(f"overlays.json route is from before V3 Native (old component); now: {r.get('state')} {r.get('family') or ''}/{r.get('layout_variant') or ''} - run doc.py <prj> overlays")
    if r.get("state") == "NEEDS_DESIGN":
        block.append(f"NEEDS_DESIGN: {r.get('note')}")
    if lvl >= 3 and r.get("engine") == "legacy" and r.get("state") != "LEGACY_ALLOWED":
        block.append(f"L{lvl} graphic routed to a legacy component without a reason (meta legacy=\"why\")")
    if lvl >= 3 and r.get("engine") == "legacy" and mode == "compat":
        warn.append(f"L{lvl} graphic still drawn by the legacy component {row['kind']!r} (old film: upgrade on purpose, not by default)")
    gate = []
    if lvl >= 3:
        if not frames:
            gate.append("STYLE_FRAME_MISSING: an L3/L4 graphic needs a style frame before animation "
                        f"(06_Graphics/styleframes/{gid}_*.png or creative.style_frame)")
        if not dq:
            gate.append(f"DESIGN_QA_MISSING: look at the style frame, then doc.py <prj> job {gid} --design-qa PASS|FAIL --checks "
                        + ",".join(f"{c}=pass" for c in DESIGN_CHECKS))
        elif dq.get("status") != "PASS":
            gate.append(f"DESIGN_QA_FAILED: {dq.get('note') or dq.get('checks')}")
        else:
            stale = qa_stale(P, gid, row, dq)
            if stale:
                gate.append(f"STALE_DESIGN_QA: changed since the QA: {', '.join(stale)} (new style frame + QA; animation-only edits:"
                            f" doc.py <prj> job {gid} --animation-only \"note\")")
    (block if mode == "v3" else warn).extend(gate)
    contract = {
        "level": lvl, "level_name": r.get("level_name"), "why": r.get("why"),
        "route": {k: r.get(k) for k in ("engine", "family", "layout_variant", "state", "note")},
        "minimum": MINIMUM[lvl],
        "forbidden": (["minimal / wireframe as a fallback (on purpose, with the reason in necessity, is allowed)", "token-only upgrade (colour, font, design token) of an old component",
                       "lowering the level to skip the design requirements"] if lvl >= 3 else []),
        "design_checks": list(DESIGN_CHECKS) if lvl >= 3 else [],
        "style_frame": {"required": lvl >= 3, "files": [os.path.relpath(f, P.root) for f in frames]},
        "design_qa": dq or ({"status": "MISSING"} if lvl >= 3 else None),
        "gate": "BLOCKED" if (lvl >= 3 and gate and mode == "v3") or r.get("state") == "NEEDS_DESIGN" else ("WARN" if gate else "OPEN"),
        "visual_approval": "PENDING (person only, approvals.json)",
    }
    return contract, block, warn


def design_qa(P, gid, args):
    """record Claude's design QA of the style frame: --design-qa PASS|FAIL --checks k=pass|fail|na,... [--note "..."]"""
    st = args[args.index("--design-qa") + 1].upper() if args.index("--design-qa") + 1 < len(args) else ""
    if st not in ("PASS", "FAIL"):
        sys.exit("--design-qa PASS|FAIL")
    checks = {}
    if "--checks" in args:
        for kv in args[args.index("--checks") + 1].split(","):
            k, _, v = kv.partition("=")
            checks[k.strip()] = v.strip().lower()
    note = args[args.index("--note") + 1] if "--note" in args else ""
    unknown = sorted(set(checks) - set(DESIGN_CHECKS))
    if unknown:
        sys.exit(f"--checks: unknown {unknown} (have {', '.join(DESIGN_CHECKS)})")
    if st == "PASS":
        miss = [c for c in DESIGN_CHECKS if checks.get(c) not in ("pass", "na")]
        if miss:
            sys.exit(f"design QA PASS needs every check pass (or na): {', '.join(miss)}")
    frames = style_frames(P, gid)
    if not frames:
        sys.exit(f"{gid}: no style frame to check (06_Graphics/styleframes/{gid}_*.png or creative.style_frame)")
    row, _ = overlay_row(P, gid)
    if st == "PASS":                                  # a picture cannot be judged against a purpose nobody wrote down
        from .gfxplan import brief_gaps
        gaps = brief_gaps(P, row)
        if gaps:
            sys.exit(f"{gid}: design QA PASS needs the director's brief first (overlay_spec row, 6th element): {', '.join(gaps)}")
    kind = args[args.index("--kind") + 1] if "--kind" in args else (row or {}).get("kind")
    fpr = design_fp(P, gid, row, kind) if row else {}
    rec = {"graphic_id": gid, "status": st, "checks": checks, "note": note, "frames": [os.path.relpath(f, P.root) for f in frames],
           "composition": kind, "fingerprint": fpr,
           "by": "claude (design QA; visual approval is the person's)", "time": time.time(),
           "date": time.strftime("%Y-%m-%d %H:%M")}
    os.makedirs(jdir(P), exist_ok=True)
    json.dump(rec, open(jdir(P, f"{gid}.design_qa.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"design QA {gid}: {st} ({len(frames)} style frame(s)) -> 06_Graphics/jobs/{gid}.design_qa.json")


def animation_only(P, gid, args):
    """re-bind a PASS design QA after an edit that only adds or retimes motion: allowed when kind, props, style, fonts,
    assets and style frame are unchanged (only the component source moved); the note says what changed."""
    dq = _read(jdir(P, f"{gid}.design_qa.json"))
    row, _ = overlay_row(P, gid)
    note = args[args.index("--animation-only") + 1] if args.index("--animation-only") + 1 < len(args) else ""
    if not dq or dq.get("status") != "PASS" or not row or not note:
        sys.exit(f"--animation-only \"what changed\" needs a PASS design QA of {gid} and its overlay row")
    stale = [x for x in qa_stale(P, gid, row, dq) if x != "component"]
    if stale:
        sys.exit(f"{gid}: not animation-only, the design changed ({', '.join(stale)}): new style frame + design QA")
    dq.setdefault("history", []).append({"date": time.strftime("%Y-%m-%d %H:%M"), "animation_only": note, "component_before": dq["fingerprint"].get("component")})
    dq["fingerprint"] = design_fp(P, gid, row)
    json.dump(dq, open(jdir(P, f"{gid}.design_qa.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"design QA {gid}: still PASS, re-bound after an animation-only edit ({note})")


def make(P, args):
    if not args:
        sys.exit("usage: doc.py <prj> job <id>")
    gid = args[0]
    if "--design-qa" in args:
        return design_qa(P, gid, args)
    if "--animation-only" in args:
        return animation_only(P, gid, args)
    job, probs = build(P, gid)
    os.makedirs(jdir(P), exist_ok=True)
    dst = jdir(P, f"JOB_{gid}.json")
    json.dump(job, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    e = job["engine"]
    print(f"job {gid} ({job['kind']}, level {e['level']}): {e['duration_s']} s, {len(e['words'])} words, {len(e['cues_s'])} cues, "
          f"{len(e['sources'])} source files, {len(e['assets'])} assets -> {os.path.relpath(dst, P.root)}")
    q = job.get("quality") or {}
    print(f"  quality: L{q.get('level')} {q.get('level_name')} ({q.get('why')}), route {q.get('route', {}).get('state')}, gate {q.get('gate')}")
    for x in (e.get("directing") or {}).get("to_decide") or []:
        print("  DIRECTOR TO DECIDE (design QA PASS waits for it):", x)
    for x in q.get("warnings") or []:
        print("  WARNING:", x)
    for x in q.get("blocking") or []:
        print("  DESIGN GATE (blocks the MOV render only):", x)
    if q.get("design_task"):
        print("  design task:", q["design_task"])
    for x in probs:
        print("  MISSING:", x)
    if probs:
        sys.exit(1)


# ---------------------------------------------------------------- fingerprint + runner
def fingerprint(P, job):
    e = job["engine"]
    h = hashlib.sha256()
    def add(tag, b):
        h.update(tag.encode() + b"\0" + (b if isinstance(b, bytes) else str(b).encode()) + b"\0")
    rem = P.p("06_Graphics", "remotion")
    for f in e["sources"]:
        add("src:" + f.replace("\\", "/"), open(P.p(f), "rb").read())
    for a in e["assets"]:
        add("asset:" + a, open(os.path.join(rem, "public", *a.split("/")), "rb").read())
    for v in (e["locked_style"]["fonts"] or {}).values():
        for f in v["files"]:
            fp = os.path.join(rem, "public", *(f or "").split("/"))
            if os.path.isfile(fp):
                add("font:" + f, open(fp, "rb").read())
    sj = os.path.join(rem, "src", "style.json")
    add("style", open(sj, "rb").read() if os.path.exists(sj) else b"")
    # only the timing the graphic is built on (cue times, beats); other words of the narration do not reach the render
    add("cues", json.dumps([e["cues_s"], e["beats_s"]], sort_keys=True))
    add("props", json.dumps([job["kind"], e["props"], e["duration_s"]], sort_keys=True))
    add("render", json.dumps({k: v for k, v in e["render"].items()}, sort_keys=True))
    return h.hexdigest()[:16]


def _run(cmd, log, **kw):
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"\n$ {' '.join(map(str, cmd))}\n")
        fh.flush()
        r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, **kw)
    return r.returncode


def _tail_errors(log, n=6):
    lines = open(log, encoding="utf-8", errors="ignore").read().splitlines()
    bad = [l for l in lines if re.search(r"error|cannot|failed|not found|exception", l, re.I)]
    return (bad or lines)[-n:]


def run(P, args):
    """doc.py <prj> runjob <id> [--dry-run] [--force] [--preview] [--no-sheet] [--from STEP]"""
    if not args:
        sys.exit(run.__doc__)
    gid, opts = args[0], set(args[1:])
    frm = next((args[i + 1] for i, a in enumerate(args) if a == "--from" and i + 1 < len(args)), None)
    if frm and frm not in STEPS:
        sys.exit(f"--from: one of {', '.join(STEPS)}")
    os.makedirs(jdir(P, "logs"), exist_ok=True)
    job, probs = build(P, gid)
    json.dump(job, open(jdir(P, f"JOB_{gid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sp = jdir(P, f"{gid}.state.json")
    st = _read(sp, {}) or {}
    res = {"id": gid, "status": None, "steps": {}}
    gate = (job.get("quality") or {}).get("blocking") or []
    if probs or gate:
        res.update(status="FAILED", step="validate", why=probs + [f"DESIGN GATE: {g}" for g in gate])
        if gate and not probs:
            res["next"] = (job.get("quality") or {}).get("design_task")
        return _finish(P, sp, st, res, opts)
    fp = fingerprint(P, job)
    e = job["engine"]
    rem = P.p("06_Graphics", "remotion")
    out_dir = P.p(e["output"]["dir"])
    same = st.get("fingerprint") == fp and "--force" not in opts
    done = (st.get("steps") or {}) if same else {}
    mov = done.get("render", {}).get("file")
    if same and mov and not os.path.exists(P.p(mov)):
        done = {}                                    # the output went away: render again
    version = st.get("version") if same and done.get("render") else e["output"]["next_version"]
    wanted = [s for s in STEPS if not (s == "preview" and "--preview" not in opts) and not (s == "sheet" and "--no-sheet" in opts)]
    if frm:                                          # redo from this step on (the earlier ones must be done for this fingerprint)
        for s in STEPS[STEPS.index(frm):]:
            done.pop(s, None)
    plan = [(s, "skip (done, same inputs)" if done.get(s, {}).get("ok") else "run") for s in wanted]
    res.update(fingerprint=fp, previous=st.get("fingerprint"), version=version,
               cache="forced" if "--force" in opts else "hit" if all(done.get(s, {}).get("ok") and not (s == "sheet" and "usable" not in done[s]) for s in wanted) else
               ("miss (inputs changed)" if st.get("fingerprint") and not same else "partial" if done else "miss"))
    if "--dry-run" in opts:
        res.update(status="DRY_RUN", plan=plan, output=f"{e['output']['dir']}/{gid}_{job['kind']}.v{version}.mov")
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return res
    log = jdir(P, "logs", f"{gid}_v{version}.log")
    rel = lambda x: os.path.relpath(x, P.root)
    dst = os.path.join(out_dir, f"{gid}_{job['kind']}.v{version}.mov")
    qa_dir = jdir(P, f"{gid}_v{version}_qa")
    row = {"id": gid, "kind": job["kind"], "gfx": job["kind"], "start": e["start"], "end": e["end"], "p": e["props"]}
    for s in wanted:
        if done.get(s, {}).get("ok") and not (s == "sheet" and "usable" not in done[s]):  # old sheets were never checked
            res["steps"][s] = "skipped"
            continue
        t0 = time.time()
        if s == "render":
            if os.path.exists(dst):
                done["render"] = {"ok": False, "why": f"{rel(dst)} exists and is not this job's output"}
            else:
                gj = {"id": gid, "kind": job["kind"], "engine": e["render"]["engine"], "dur": e["duration_s"], "fps": e["render"]["fps"],
                      "width": e["render"]["width"], "height": e["render"]["height"], "alpha": True, "p": e["props"],
                      "remotion_dir": rem, "out_dir": out_dir, "version": version}
                jp = jdir(P, f"{gid}.gfxjob.json")
                json.dump(gj, open(jp, "w", encoding="utf-8"), ensure_ascii=False)
                rc = _run([sys.executable, "-m", "docpipe.gfx_engines", "render", jp], log, cwd=ENGINE,
                          env=dict(os.environ, PYTHONIOENCODING="utf-8"))
                done["render"] = {"ok": rc == 0 and os.path.exists(dst), "file": rel(dst), "rc": rc}
        elif s == "verify":
            v = gfx_engines.verify(dst, e["duration_s"], e["render"]["fps"], (e["render"]["width"], e["render"]["height"]), True)
            done["verify"] = {"ok": v["status"] == "OK", "checks": v.get("checks"), "frames": v.get("frames"), "want": v.get("want_frames")}
        elif s == "qa":
            os.makedirs(qa_dir, exist_ok=True)
            # qa_frames.mjs reads $DOC_OUT/overlays.json: give it a folder holding just this row
            qd = jdir(P, f"{gid}_ovdir")
            os.makedirs(qd, exist_ok=True)
            json.dump([row], open(os.path.join(qd, "overlays.json"), "w", encoding="utf-8"), ensure_ascii=False)
            env = dict(os.environ, DOC_OUT=qd, QA_TIMES=",".join(str(t) for t in e["qa"]["qa_times"]))
            rc = _run(["node", "qa_frames.mjs", qa_dir, gid], log, cwd=rem, env=env)
            chk = subprocess.run([sys.executable, os.path.join(ENGINE, "tools", "gfx_qa.py"), "check", qa_dir], capture_output=True, text=True, encoding="utf-8")
            open(log, "a", encoding="utf-8").write(chk.stdout + chk.stderr)
            # gfx_qa.py check prints "<name> BLOCK ..." / "warn ..." / "OK" per graphic; its own BLOCK list decides
            block = [l.strip() for l in chk.stdout.splitlines() if " BLOCK " in f" {l} "]
            warn = [l.strip() for l in chk.stdout.splitlines() if " warn " in f" {l} "]
            done["qa"] = {"ok": rc == 0 and chk.returncode == 0 and not block, "frames_dir": rel(qa_dir), "blockers": block, "warnings": warn[:4], "rc": [rc, chk.returncode]}
        elif s == "sheet":
            rc = _run([sys.executable, os.path.join(ENGINE, "tools", "gfx_qa.py"), "sheet", qa_dir], log)
            sheets = sorted(glob.glob(os.path.join(qa_dir, "sheets", "*.jpg")))
            sj = os.path.join(qa_dir, "sheets", "sheet.json")
            rep = json.load(open(sj, encoding="utf-8")) if os.path.exists(sj) else {}
            g = (rep.get("graphics") or {}).get(f"{gid}_{job['kind']}") or next(iter((rep.get("graphics") or {}).values()), {})
            usable = rc == 0 and bool(sheets) and bool(rep.get("usable"))
            done["sheet"] = {"ok": usable, "usable": usable, "files": [rel(x) for x in sheets], "frames": g.get("tiles"),
                             "missing": g.get("missing"), "unreadable": g.get("unreadable"), "empty": g.get("empty"),
                             "why": None if usable else "contact sheet not usable (no readable QA frame, or frames missing): the render is not affected"}
        elif s == "preview":
            pv = jdir(P, f"{gid}_v{version}_preview.mp4")
            rc = _run([sys.executable, os.path.join(ENGINE, "tools", "gfx_qa.py"), "proxy", dst, pv], log)
            done["preview"] = {"ok": rc == 0 and os.path.exists(pv), "file": rel(pv)}
        done[s]["seconds"] = round(time.time() - t0, 1)
        res["steps"][s] = "OK" if done[s]["ok"] else "FAILED"
        if not done[s]["ok"]:
            res.update(status="FAILED", step=s, why=done[s].get("why") or _tail_errors(log))
            break
    else:
        res["status"] = "DONE"
    # per stage: DONE / FAILED / PENDING (not reached) / NOT_REQUESTED; TECHNICAL_PASS only when render, verify and QA all passed
    res["stages"] = {x: ("DONE" if done.get(x, {}).get("ok") else "FAILED" if x in done else "PENDING" if x in wanted else "NOT_REQUESTED") for x in STEPS}
    res["technical"] = ("TECHNICAL_PASS" if all(done.get(x, {}).get("ok") for x in ("render", "verify", "qa")) else
                        "TECHNICAL_FAIL" if any(x in done and not done[x].get("ok") for x in ("render", "verify", "qa")) else "INCOMPLETE")
    st["technical"] = res["technical"]
    res.update(output=done.get("render", {}).get("file"), log=rel(log), visual_approval="PENDING (person only)",
               qa=done.get("qa", {}).get("blockers"), sheet=done.get("sheet", {}).get("files"))
    st.update(fingerprint=fp, version=version, steps=done)
    res["result"] = result_json(P, gid, version, done, res, wanted)
    return _finish(P, sp, st, res, opts)


def result_json(P, gid, version, done, res, wanted):
    """the fixed-shape result a director reads whole (06_Graphics/jobs/<id>.result.json); no transcript, no judgement of looks"""
    stg = res["stages"]
    block, warn = [], list(done.get("qa", {}).get("warnings") or [])
    if res.get("status") == "FAILED":
        block.append(f"{res.get('step')}: {res.get('why')}")
    block += [b for b in done.get("qa", {}).get("blockers") or [] if b not in " ".join(block)]
    sh = done.get("sheet", {})
    if sh.get("empty"):
        warn.append(f"transparent QA frames (normal before a fade-in): {', '.join(sh['empty'])}")
    failed = res.get("step") if res.get("status") == "FAILED" else None
    nxt = ({"render": "fix the component or inputs, then runjob again", "verify": "check the render settings / output, then runjob --force",
            "qa": "fix the QA blockers in the component, then runjob (a new .vN)", "sheet": "check the QA frames dir, then runjob --from sheet",
            "preview": "runjob --preview again"}.get(failed) or
           ("visual review by the person: contact sheet" + (" and preview" if stg["preview"] == "DONE" else "")))
    out = {"graphic_id": gid, "output_version": version, "output": done.get("render", {}).get("file"),
           "render_status": "DONE" if done.get("render", {}).get("ok") and done.get("verify", {}).get("ok") else stg["render"] if stg["render"] != "DONE" else stg["verify"],
           "technical_qa": res["technical"], "contact_sheet": stg["sheet"], "contact_sheet_files": sh.get("files") or [],
           "preview": stg["preview"], "preview_file": done.get("preview", {}).get("file"),
           "visual_approval": "PENDING", "blocking_issues": block, "warnings": warn, "next_action": nxt,
           "cache": res.get("cache"), "log": res.get("log")}
    json.dump(out, open(jdir(P, f"{gid}.result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def _finish(P, sp, st, res, opts):
    st["last"] = {k: res.get(k) for k in ("status", "step", "why", "cache")}
    st["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(st, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if v not in (None, [], {})}, ensure_ascii=False, indent=1))
    if res["status"] == "FAILED":
        sys.exit(1)
    return res
