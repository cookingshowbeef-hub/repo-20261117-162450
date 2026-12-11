"""Graphics plan checks (V3): the director's brief (overlay meta), routing, rhythm and film-level review.

Overlay rows in overlay_spec.OV may carry a 6th element, a dict of V3 meta (all optional):
  family            chapter | lower | words | list | map | title | hero (default: the row's kind)
  layout_variant    a variant of that family (templates/remotion/src/families/registry.json)
  visual_purpose    locate | quantify | explain | compare | define | identify | emphasize | evidence | transition | structure
  style_family      a key of the style's design.families;   reference_id: a key of design.references (a Lemo / reference look)
  design_level      1 functional | 2 adaptive | 3 scientific | 4 hero (3 and 4: a spec in 04_Scripts_Code/heroes/<id>.md,
                    a style frame and a design QA before animation; see route() below)
  legacy            "why": old component on purpose - compat films only (a V3 film reports NEEDS_DESIGN instead)
  engine            remotion | hyperframes
  presentation_mode overlay | footage-integrated | partial (inset, split: its layouts) | fullscreen | hybrid (footage, overlay and model
                    in one sequence); clean footage = no row at all
  question, footage, encoding   the director's brief: what the viewer is asking, what the shots before / under / after it do, what carries
                    the information; plate live | baked (footage inside the MOV) | none. See directing() below, docs/DO_HOA_V3.md section 2
  composition, visual_depth (0-3), asset_requirements [paths under public/], animation_beats {name: beat}, scientific_source,
  quality_requirements [...], necessity "what the picture shows that the narration and footage do not", tokens {...}
The meta goes to overlays.json "meta" and to the props as p.v3.

Routing (V3.0-rc2): film.json "gfx_routing": "v3" (every new film) resolves EVERY row, meta or not - route() gives its quality
level L1-L4 (from the content role: visual_purpose, kind, full screen, a custom component; never from the kind alone when the
row says more), the V3 family + layout variant when one fits the row's props (old kinds reach a family through KIND_FAMILY),
the film's own custom component, or NEEDS_DESIGN (a design task, never a dead end). V3 Native: a v3 film has no legacy
component at all, and an L3/L4 graphic never gets a "minimal" layout. Films without "gfx_routing" (made before rc2) keep the
old behaviour: rows without meta are drawn exactly as before ("compat").

Density: rules.gfx_per_min is a reference, never a target (footage first, 11/12/2026: in a v3 film a low count is not a warning); identity
graphics (title, chapter, lower thirds, stamps, end text) counted apart; both count and on-screen time. Text cards whose words
mostly repeat the narration around them: at most 15 % of the content graphics.
"""
import json, os, re

ENUM = {
    "visual_purpose": {"locate", "quantify", "explain", "compare", "define", "identify", "emphasize", "evidence", "transition", "structure"},
    "design_level": {1, 2, 3, 4},
    "engine": {"remotion", "hyperframes"},
    "presentation_mode": {"overlay", "fullscreen", "split", "inset", "footage-integrated", "partial", "hybrid"},
    "plate": {"live", "baked", "none"},
    "visual_depth": {0, 1, 2, 3},
}
KNOWN = set(ENUM) | {"family", "layout_variant", "style_family", "reference_id", "composition", "asset_requirements", "animation_beats",
                     "scientific_source", "quality_requirements", "necessity", "tokens", "legacy", "question", "footage", "encoding"}
IDENTITY = {"title", "end_text", "chapter", "lower", "stamp", "act", "counter"}
TEXT_KINDS = {"words", "quote", "define", "list", "checks", "process", "timeline", "stat"}
SKIP_KEYS = {"kind", "dur", "at", "v3", "image", "geojson", "src", "source", "file", "map", "cam", "path", "viewBox", "target", "coords", "bbox"}
REGISTRY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "remotion", "src", "families", "registry.json")


def registry(P=None):
    for p in ([P.p("06_Graphics", "remotion", "src", "families", "registry.json")] if P else []) + [REGISTRY]:
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    return {"families": {}}


def check_meta(P, gfx, kind, meta):
    """problems (blocking) of one row's V3 meta."""
    bad = []
    for k in meta:
        if k not in KNOWN:
            bad.append(f"GFX{gfx} {kind}: unknown meta key {k!r}")
    for k, allowed in ENUM.items():
        if k in meta and meta[k] not in allowed:
            bad.append(f"GFX{gfx} {kind}: {k}={meta[k]!r} not one of {sorted(allowed, key=str)}")
    fam = meta.get("family", kind)
    v = meta.get("layout_variant")
    fams = registry(P).get("families", {})
    if v:
        if fam not in fams:
            bad.append(f"GFX{gfx} {kind}: layout_variant {v!r} but family {fam!r} has no adaptive layouts ({', '.join(fams)})")
        elif v not in fams[fam]["variants"]:
            bad.append(f"GFX{gfx} {kind}: {fam} has no layout {v!r} ({', '.join(fams[fam]['variants'])}) - no fallback to another layout")
    pub = P.p("06_Graphics", "remotion", "public")
    for a in meta.get("asset_requirements") or []:
        if not os.path.exists(os.path.join(pub, *a.split("/"))):
            bad.append(f"GFX{gfx} {kind}: asset {a} missing in 06_Graphics/remotion/public (tools/geo_assets.py use ...)")
    if meta.get("design_level") in (3, 4) and not os.path.exists(os.path.join(P.code, "heroes", f"G{gfx:02d}.md")):
        bad.append(f"GFX{gfx} {kind}: design_level {meta['design_level']} needs its spec 04_Scripts_Code/heroes/G{gfx:02d}.md before code")
    if "animation_beats" in meta:
        ab = meta["animation_beats"]
        if not isinstance(ab, dict):
            bad.append(f"GFX{gfx} {kind}: animation_beats must be a dict {{name: 'line_id:phrase'}}, got {type(ab).__name__}")
        else:
            for bk, bv in ab.items():
                if not isinstance(bk, str) or not isinstance(bv, str) or (":" not in bv and not bv.startswith(("@", "^"))):
                    bad.append(f"GFX{gfx} {kind}: animation_beats[{bk!r}]={bv!r} must be a beat string ('line_id:phrase', '@line_id', or '^line_id')")
    return bad


def _texts(x, key=None):
    if key in SKIP_KEYS:
        return []
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [s for k, v in x.items() for s in _texts(v, k)]
    if isinstance(x, (list, tuple)):
        return [s for v in x for s in _texts(v)]
    return []


TOK = lambda s: [w for w in re.findall(r"[^\W\d_]{3,}", s.lower())]


def echo(P, o, window=4.0):
    """share of a text graphic's words said in the narration from `window` s before it to `window` s after it ends."""
    words = [w for s in _texts(o["p"]) for w in TOK(s)]
    if len(words) < 2:
        return 0.0
    said = set()
    for l in P.timeline()["lines"]:
        if l["end"] < o["start"] - window or l["start"] > o["end"] + window:
            continue
        for w, a, b in P.words(l["id"]):
            said.update(TOK(w))
    return sum(w in said for w in words) / len(words)


def stats(P, overlays, rules):
    """(summary bits, warnings) for style.check: content vs identity graphics, per minute and on-screen time, echo cards."""
    TL = P.timeline()
    minutes = TL["end"] / 60 or 1
    content = [o for o in overlays if o["kind"] not in IDENTITY]
    ident = [o for o in overlays if o["kind"] in IDENTITY]
    sec = lambda xs: sum(o["end"] - o["start"] for o in xs)
    bits, warn = [], []
    rate = len(content) / minutes
    lo, hi = rules.get("content_gfx_per_min") or rules.get("gfx_per_min") or (1.8, 3.0)
    bits.append(f"content {len(content)} = {rate:.1f}/min ({lo}-{hi}), {sec(content) / 60:.1f} min on screen ({100 * sec(content) / TL['end']:.0f}%)")
    bits.append(f"identity {len(ident)}, {sec(ident) / 60:.1f} min")
    if rate < lo - 0.05 and routing_mode(P) == "v3":
        pass                                  # fewer graphics than the reference is a choice, not a fault: the footage may tell it
    elif rate < lo - 0.05:
        warn.append(f"warning: {rate:.1f} content graphics/min under the soft {lo}-{hi}: add one only where the picture needs it (map, number, structure), never to fill the quota")
    elif rate > hi + 0.3:
        warn.append(f"warning: {rate:.1f} content graphics/min over {hi}: drop the ones the footage already shows")
    texts = [o for o in content if o["kind"] in TEXT_KINDS]
    try:
        echoes = [(o, echo(P, o)) for o in texts]
    except (FileNotFoundError, KeyError):
        echoes = []
    rep = [o for o, e in echoes if e >= 0.6]
    cap = rules.get("echo_cards_max", 0.15)
    if content:
        bits.append(f"echo cards {len(rep)}/{len(content)} ({100 * len(rep) / len(content):.0f}%, <= {100 * cap:.0f}%)")
        if len(rep) / len(content) > cap + 1e-9:
            warn.append(f"warning: {len(rep)} text cards mostly repeat the narration ({', '.join(o['id'] for o in rep[:8])}): keep <= {100 * cap:.0f}% - show what words cannot (data, place, structure) or cut them")
    return bits, warn


# ------------------------------------------------------------------ routing (V3.0-rc2)
LEVEL_NAME = {1: "functional", 2: "adaptive", 3: "scientific", 4: "hero"}
# kinds that explain something the footage cannot show (sections, maps, data figures, mechanisms): L3 unless the row says less
SCIENTIFIC = {"map", "cross", "insar", "fig", "ruler", "relsea", "split_labels", "wall", "chart", "graph", "section", "diagram",
              "cutaway", "mechanism", "globe", "rift", "domecut", "layers", "flow"}
ADAPTIVE = TEXT_KINDS | {"compare", "stat", "number", "quote", "checks"}
EXPLAINING = {"explain", "evidence", "compare"}
# old props -> family props, for rows written before the families (same meaning, other names)
PROP_MAP = {"lower": {"text": "name", "sub": "role", "title": "name"}, "chapter": {"subtitle": "sub", "small": "sub"}, "list": {"head": "title"}}


# V3 Native: kinds without a family of their own name the family (and layout) that draws them, with an adapter that turns
# the row's props into the family's props (the row keeps its own props too). A kind not here and not a family -> NEEDS_DESIGN.
_NUM = re.compile(r"^\s*(≈|~|>|<|khoảng|gần|hơn|trên|dưới|about|over|under|nearly)?\s*([\d.,]+)(?:\s*[–—-]\s*([\d.,]+))?\s*(.*)$", re.I)


def _lang(P):
    return str(((P.cfg.get("voice") or {}).get("language") or P.cfg.get("language") or "en")).lower()[:2]


def _num(txt, lang):
    """'1.234,5' (vi) / '1,234.5' (en) -> (value, decimals); None if it is not a number."""
    dec, th = (",", ".") if lang == "vi" else (".", ",")
    if lang == "vi" and txt.count(".") == 1 and "," not in txt and len(txt.split(".")[1]) != 3:
        dec, th = ".", ","                                  # '2.5' in a Vietnamese script: a decimal point, not thousands
    t = txt.replace(th, "")
    try:
        v = float(t.replace(dec, "."))
    except ValueError:
        return None
    d = len(t.split(dec)[1]) if dec in t else 0
    return (int(v) if d == 0 else v), d


def _stat(P, p):
    """legacy stat {big, sub, src} -> words/data-reveal {prefix, value, to, unit, decimals, context, src, locale}, or
    words/keyword-reveal when the big line is not a number ("Hàng triệu")."""
    big, lang = str(p.get("big", "")).strip(), _lang(P)
    m = _NUM.match(big)
    a = _num(m.group(2), lang) if m else None
    b = _num(m.group(3), lang) if m and m.group(3) else None
    if not a:
        return "keyword-reveal", {"keyword": big, "lines": [x for x in (big, p.get("sub")) if x]}
    out = {"value": a[0], "decimals": max(a[1], b[1] if b else 0), "unit": m.group(4).strip(), "locale": "vi-VN" if lang == "vi" else "en-US",
           "prefix": (m.group(1) + " ") if m.group(1) else ""}
    if b:
        out["to"] = b[0]
    if p.get("sub"):
        out["context"] = p["sub"]
    if p.get("src"):
        out["src"] = p["src"]
    return "data-reveal", out


def _pairs(x):
    return [list(r) if isinstance(r, (list, tuple)) else [r, ""] for r in (x or [])]


def _records(P, p):
    """legacy records rows [place, value text, date, colour] -> list/bars rows {label, value, shown, note}."""
    rows, lang = [], _lang(P)
    for r in _pairs(p.get("rows")):
        m = re.search(r"([−-]?)\s*([\d.,]+)", str(r[1]))
        n = _num(m.group(2), lang) if m else None
        if not n:
            return None, {}
        rows.append({"label": r[0], "value": (-1 if m.group(1) else 1) * n[0], "shown": str(r[1]), "note": r[2] if len(r) > 2 else ""})
    return "bars", dict(rows=rows, **({"sub": p["note"]} if p.get("note") else {}))


KIND_FAMILY = {   # kind: (family, layout or None, adapter(P, props) -> (layout or None, family props))
    "title": ("title", None, None),
    "end_text": ("end", None, None),
    "stat": ("words", None, _stat),
    "timeline": ("list", "timeline", lambda P, p: (None, {"events": [{"t": m[0], "text": m[1] if len(m) > 1 else ""} for m in _pairs(p.get("marks"))],
                                                         **({"cursor": p["steps"]} if p.get("steps") else {})})),
    "process": ("list", "process", lambda P, p: (None, {"active": p["at_step"]} if p.get("at_step") is not None else {})),
    "checks": ("list", "standard", lambda P, p: (None, {"items": _pairs(p.get("rows")), "marker": "check"})),
    "split_labels": ("words", "conceptual-comparison", lambda P, p: (None, {
        "left": {"term": (p.get("left") or [""])[0], "points": list((p.get("left") or [])[1:])},
        "right": {"term": (p.get("right") or [""])[0], "points": list((p.get("right") or [])[1:])}})),
    "quote": ("words", "quote", None),
    "define": ("words", "definition", lambda P, p: (None, {"term": p.get("word")} if p.get("word") else {})),
    "bars": ("list", "bars", lambda P, p: (None, {"rows": [{"label": r[0], "value": r[1]} for r in _pairs(p.get("rows"))]})),
    "records": ("list", None, _records),
    "stamp": ("lower", "stamp", None),
}


def routing_mode(P):
    """"v3" (new films: film.json gfx_routing "v3") or "compat" (films made before rc2: rows without meta as before)."""
    m = str(P.cfg.get("gfx_routing") or "compat").lower()
    return m if m in ("v3", "compat") else "compat"


def custom_kinds(P):
    """kinds the film's own src/custom components draw (FILM_EXTRA)."""
    import glob as _glob
    out = set()
    cdir = P.p("06_Graphics", "remotion", "src", "custom")
    for f in sorted(_glob.glob(os.path.join(_glob.escape(cdir), "*.js*"))):
        bn = os.path.basename(f)
        if bn.endswith(".bak") or ".bak_" in bn or ".orig" in bn or bn.startswith("_"):
            continue
        for m in re.finditer(r"export const \w+\s*=\s*\{([^}]*)\}", open(f, encoding="utf-8").read()):
            out |= {hit.group(1) for hit in re.finditer(r"['\"]?([\w-]+)['\"]?\s*:\s*(?:[A-Z]\w*|(?:\([^)]*\)|[A-Za-z_]\w*)\s*=>|function\b)", m.group(1))}
    return out


def level_of(P, gfx, kind, meta, p):
    """(L1-L4, why) from the graphic's content role. The meta's design_level wins; else purpose, kind, screen use.
    In V3 films, design_level / per_graphic.level cannot lower below the floor (heroes/Gxx.md level, or L3 for SCIENTIFIC / full_kinds)."""
    meta = meta or {}
    v3 = routing_mode(P) == "v3"
    hero = P.p("04_Scripts_Code", "heroes", f"G{gfx:02d}.md")
    floor_lvl, floor_why = 0, None
    if v3:
        if os.path.exists(hero):
            txt = open(hero, encoding="utf-8").read().lower()
            floor_lvl = 4 if re.search(r"\b(level|cấp)\s*:?\s*(4|l4)\b|\bhero\b.*\bl4\b", txt) else 3
            floor_why = "hero spec heroes/" + os.path.basename(hero)
        elif kind in SCIENTIFIC or kind in (P.cfg.get("edit", {}).get("full_kinds") or []):
            floor_lvl, floor_why = 3, f"explanatory kind {kind}"
    if meta.get("design_level") in (1, 2, 3, 4):
        lvl = meta["design_level"]
        if v3 and lvl < floor_lvl:
            return floor_lvl, f"{floor_why} (meta design_level={lvl} cannot lower below L{floor_lvl})"
        return lvl, "meta design_level"
    skills = _read_json(P.p("04_Scripts_Code", "gfx_skills.json"))
    per = ((skills or {}).get("per_graphic") or {}).get(f"G{gfx:02d}", {})
    if per.get("level") in (1, 2, 3, 4):
        lvl = per["level"]
        if v3 and lvl < floor_lvl:
            return floor_lvl, f"{floor_why} (gfx_skills per_graphic level={lvl} cannot lower below L{floor_lvl})"
        return lvl, "gfx_skills.json per_graphic level"
    if os.path.exists(hero):
        txt = open(hero, encoding="utf-8").read().lower()
        return (4 if re.search(r"\b(level|cấp)\s*:?\s*(4|l4)\b|\bhero\b.*\bl4\b", txt) else 3), "hero spec heroes/" + os.path.basename(hero)
    purpose = meta.get("visual_purpose")
    if kind in IDENTITY:
        return 1, f"identity kind {kind}"
    if purpose in EXPLAINING or (purpose == "locate" and kind not in IDENTITY):
        return 3, f"purpose {purpose}"
    if kind in SCIENTIFIC or kind in (P.cfg.get("edit", {}).get("full_kinds") or []):
        return 3, f"explanatory kind {kind}"
    if kind in custom_kinds(P):
        return 3, f"film's own component for {kind}"
    if purpose in ("quantify", "define", "emphasize", "structure") or kind in ADAPTIVE:
        return 2, f"text/data kind {kind}" if kind in ADAPTIVE else f"purpose {purpose}"
    return 2, "content graphic (no stronger role found)"


def _read_json(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _needs_ok(var, props):
    """the variant's needs (registry "needs") are present in the props (a "a | b" need is met by either)."""
    for n in var.get("needs") or []:
        n = n.split(" (")[0]
        alts = [a.strip().split(".")[0] for a in n.split("|")]
        if not any(props.get(a) not in (None, "", []) for a in alts):
            return False
    return True


def _fits(var, props):
    """the row's props say something the variant draws (at least one of its props) and its needs are there."""
    names = set(var.get("props") or [])
    return bool(names & {k for k, v in props.items() if v not in (None, "", [])}) and _needs_ok(var, props)


def route(P, gfx, kind, meta, p, design=None):
    """how this row is drawn. Returns {level, level_name, why, engine: family|custom|legacy, family, layout_variant,
    state: OK | NEEDS_DESIGN (v3) | LEGACY_ALLOWED (compat films only), note, props (family props when renamed)}."""
    meta = dict(meta or {})
    lvl, why = level_of(P, gfx, kind, meta, p)
    r = {"level": lvl, "level_name": LEVEL_NAME[lvl], "why": why, "mode": routing_mode(P)}
    adapted = []
    fam_name, fixed, adapt = meta.get("family") or KIND_FAMILY.get(kind, (kind, None, None))[0], None, None
    if not meta.get("family") and kind in KIND_FAMILY:
        _, fixed, adapt = KIND_FAMILY[kind]
    fams = registry(P).get("families", {})
    if design is None:
        sj = _read_json(P.p("06_Graphics", "remotion", "src", "style.json")) or {}
        design = (sj.get("design") or {})
    if meta.get("legacy") and r["mode"] == "compat":
        return dict(r, engine="legacy", state="LEGACY_ALLOWED", note=f"legacy on purpose: {meta['legacy']}")
    if kind in custom_kinds(P):
        return dict(r, engine="custom", family=None, state="OK", note="film's own component (src/custom)")
    if r["mode"] == "compat" and not meta:            # old film, row without meta: drawn exactly as before rc2
        return dict(r, engine="legacy", state="LEGACY_ALLOWED", note="film made before rc2 (compat): old component, as before")
    if fam_name in fams:
        variants = fams[fam_name]["variants"]
        props = dict(p)
        for a, b in PROP_MAP.get(fam_name, {}).items():
            if a in props and b not in props:
                props[b] = props[a]
        if adapt:
            v, extra = adapt(P, p)
            fixed = fixed or v
            if v is None and not extra:
                fixed = None
            props.update(extra)                          # the family's shape wins (bars rows [[l, v]] -> [{label, value}])
            adapted = sorted(extra)
        want = meta.get("layout_variant") or fixed
        if want:
            return dict(r, engine="family", family=fam_name, layout_variant=want, state="OK", props=props, adapted=adapted, note="variant named in meta" if meta.get("layout_variant") else f"{kind} -> {fam_name}/{want}")
        order = [design.get("variants", {}).get(fam_name)] + list(variants)
        for v in dict.fromkeys(x for x in order if x):
            if v not in variants:
                continue
            if lvl >= 3 and v == "minimal":
                continue                                   # never a minimal layout for a scientific / hero graphic
            if _fits(variants[v], props):
                note = "style default" if v == order[0] else f"first layout that fits the props (style default {order[0]!r} does not)"
                return dict(r, engine="family", family=fam_name, layout_variant=v, state="OK", props=props, adapted=adapted, note=note)
        miss = f"no {fam_name} layout fits the props {sorted(k for k in p if k not in ('kind', 'dur', 'at'))}"
    else:
        miss = f"no V3 family or film component draws kind {kind!r}"
    if r["mode"] == "compat":
        return dict(r, engine="legacy", state="LEGACY_ALLOWED", note="film made before rc2 (compat): old component, as before")
    # V3 Native: no old component for a new film. The design task says what to make: family props for L1-L2, a composition for L3-L4
    if meta.get("legacy"):
        miss = f"meta asks for the old component ({meta['legacy']}), which V3 films do not have"
    how = "give the row family props (registry.json) or a src/custom component" if lvl <= 2 else         f"design it (heroes/G{gfx:02d}.md, style frame, src/custom composition)"
    return dict(r, engine=None, state="NEEDS_DESIGN", note=f"{miss}: L{lvl} graphic - {how}; no legacy fallback")

# ------------------------------------------------------------------ directing (brief, rhythm, film review; 11/12/2026)
# The director's brief is the row's meta. Nothing here blocks a plan or sets a quota: lint prints it as "review:" for Claude to
# look at; only `job <id> --design-qa PASS` of an L3/L4 graphic asks for a complete brief (jobs.design_qa).
BRIEF_ONLY = ("question", "footage", "encoding", "plate")     # read by the director and the worker, never by a component (not in p.v3)
MODE_NAME = {"overlay": "transparent overlay", "footage-integrated": "environmental integration", "partial": "partial visualization",
             "inset": "partial visualization", "split": "partial visualization", "fullscreen": "fullscreen", "hybrid": "hybrid sequence"}
SOFT_DUR = {"lower": (3, 5), "title": (4, 8), "chapter": (3, 6), "stat": (4, 10), "measurement": (5, 12), "comparison": (6, 15),
            "map": (8, 20), "process": (12, 30)}              # seconds, guidance only
_ROLE_VARIANT = {"data-reveal": "stat", "elevation-ruler": "measurement", "env-measure": "measurement", "area-compare": "comparison",
                 "conceptual-comparison": "comparison", "comparison": "comparison", "bars": "comparison", "process": "process",
                 "causal-flow": "process", "orographic-process": "process"}
LONG = 30.0                                                   # a graphic or an opaque window worth a second look


def role_of(o):
    """what the graphic does, for the duration guide: a SOFT_DUR key, "hero", or None (no guide)."""
    m, r = o.get("meta") or {}, o.get("route") or {}
    kind = o["kind"]
    if kind in ("lower", "stamp"):
        return "lower"
    if kind in ("title", "chapter"):
        return kind
    if kind in IDENTITY:
        return None
    if r.get("level") == 4:
        return "hero"
    v = _ROLE_VARIANT.get(r.get("layout_variant"))
    if v:
        return v
    if kind == "map" or r.get("family") == "map" or m.get("visual_purpose") == "locate":
        return "map"
    return {"quantify": "stat", "compare": "comparison", "explain": "process", "evidence": "process"}.get(m.get("visual_purpose"),
                                                                                                          "stat" if kind == "stat" else None)


def beats_of(o):
    """(sorted beat times inside the graphic, longest stretch without a new beat) in seconds."""
    dur = max(0.0, o["end"] - o["start"])
    ab = (o.get("meta") or {}).get("animation_beats")
    named = [t for t in (ab.values() if isinstance(ab, dict) else ()) if isinstance(t, (int, float))]
    ts = sorted({round(t, 2) for t in list((o.get("p") or {}).get("at") or []) + named if -0.01 <= t < dur})
    edge = [0.0] + ts + [dur]
    return ts, round(max(b - a for a, b in zip(edge, edge[1:])), 1)


def brief_gaps(P, o):
    """what the director has not decided yet about an L3/L4 graphic of a V3 film ([] for L1/L2 and for old films)."""
    if routing_mode(P) != "v3" or ((o.get("route") or {}).get("level") or 0) < 3:
        return []
    m = o.get("meta") or {}
    board = os.path.exists(P.p("04_Scripts_Code", "heroes", f"{o['id']}.md"))      # a storyboard answers picture and beats
    gaps = []
    if not m.get("visual_purpose"):
        gaps.append("visual_purpose")
    if not (m.get("question") or m.get("necessity")):
        gaps.append("question/necessity")
    if not m.get("footage"):
        gaps.append("footage (what the shots before, under and after it do)")
    if not m.get("presentation_mode"):
        gaps.append("presentation_mode")
    if not (m.get("encoding") or m.get("composition") or board):
        gaps.append("encoding/composition")
    if not m.get("scientific_source"):
        gaps.append("scientific_source")
    if o["end"] - o["start"] > 12 and not (m.get("animation_beats") or board):
        gaps.append("animation_beats (a plan of what is new when)")
    return gaps


def directing(P, o):
    """the brief of one graphic as the job manifest carries it: purpose, footage, presentation, beats - what a worker must know."""
    m, dur = o.get("meta") or {}, round(o["end"] - o["start"], 2)
    role, (ts, hold) = role_of(o), beats_of(o)
    mode = m.get("presentation_mode")
    out = {"purpose": m.get("visual_purpose"), "question": m.get("question"), "shows": m.get("necessity"), "footage": m.get("footage"),
           "presentation": f"{mode} ({MODE_NAME[mode]})" if mode in MODE_NAME else None, "plate": m.get("plate"),
           "encoding": m.get("encoding"), "composition": m.get("composition"), "visual_beats_s": m.get("animation_beats"),
           "science": m.get("scientific_source"), "assets": m.get("asset_requirements"),
           "rhythm": {"duration_s": dur, "guide_s": SOFT_DUR.get(role), "role": role, "beats": len(ts), "longest_hold_s": hold}}
    out = {k: v for k, v in out.items() if v not in (None, [], {}, "")}
    gaps = brief_gaps(P, o)
    if gaps:
        out["to_decide"] = gaps
    return out


def _look(o):
    """what makes two graphics the same picture at plan level: the family layout, else the film component's kind."""
    r = o.get("route") or {}
    return f"{r['family']}/{r['layout_variant']}" if r.get("engine") == "family" else o["kind"]


def _union_s(spans, lo=0.0, hi=None):
    clipped = []
    for a, b in spans:
        s = max(lo, a)
        e = min(hi, b) if hi is not None else b
        if e > s:
            clipped.append((s, e))
    if not clipped:
        return 0.0
    clipped.sort()
    merged = [list(clipped[0])]
    for s, e in clipped[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return sum(e - s for s, e in merged)


def film_review(P, overlays, cov=None):
    """(summary line, [points]) of the whole film's graphics for the director. cov = coverage.json "summary" of the edit.
    Counts and times only: whether two compositions look alike or a subject is hidden is judged on the pictures."""
    from .ctx import tc
    if not overlays:
        return "no graphics: the footage tells it", []
    film = P.timeline()["end"] or 1.0
    cov = cov or {}
    old_cov = bool(cov) and "opaque_s" not in cov and bool(cov.get("total_s") or cov.get("long_windows"))
    opq = cov.get("opaque_s") or {}
    dur = lambda o: max(0.0, o["end"] - o["start"])
    total = _union_s([(o["start"], o["end"]) for o in overlays], 0.0, film)
    opq_spans = [(o["start"], min(o["end"], o["start"] + opq[o["id"]])) for o in overlays if opq.get(o["id"], 0.0) > 0]
    baked_spans = [(o["start"], min(o["end"], o["start"] + opq[o["id"]])) for o in overlays
                   if opq.get(o["id"], 0.0) > 0 and (o.get("meta") or {}).get("plate") == "baked"]
    opaque = min(total, _union_s(opq_spans, 0.0, film))
    baked = min(opaque, _union_s(baked_spans, 0.0, film))
    content = [o for o in overlays if o["kind"] not in IDENTITY]
    modes = {}
    for o in content:
        k = MODE_NAME.get((o.get("meta") or {}).get("presentation_mode"), "mode not stated")
        modes[k] = modes.get(k, 0) + 1
    m1 = lambda s: f"{s / 60:.1f} min ({100 * s / film:.0f}%)"
    mode_str = ", ".join(f"{v} {k}" for k, v in sorted(modes.items(), key=lambda x: -x[1]))
    if old_cov:
        line = (f"graphics {m1(total)} (opacity not measured per graphic, run build); no graphic {m1(max(0.0, film - total))}"
                + (f"; {mode_str}" if mode_str else ""))
    else:
        line = (f"graphics {m1(total)}: see-through {m1(max(0.0, total - opaque))}, opaque {m1(opaque)}"
                + (f" of which footage baked in {m1(baked)}" if baked else "") + f"; no graphic {m1(max(0.0, film - total))}"
                + (f"; {mode_str}" if mode_str else ""))
    if cov.get("estimated"):
        line += f" (opacity estimated for {cov['estimated']} without a render)"
    pts = []
    by = {o["id"]: o for o in overlays}
    win = []
    for ws, we, d in cov.get("long_windows") or []:
        inside = [o for o in overlays if o["end"] > ws and o["start"] < we and (old_cov or o["id"] in opq)]
        bk = [o["id"] for o in inside if (o.get("meta") or {}).get("plate") == "baked"]
        ids_str = ", ".join(o["id"] for o in inside) if inside else "opacity not measured per graphic, run build"
        win.append(f"{tc(ws)} {d:.0f} s ({ids_str}" + (f"; footage baked in: {', '.join(bk)}" if bk else "") + ")")
    if win:
        pts.append(f"{len(win)} opaque stretches over {LONG:.0f} s - can the footage come back in between? " + "; ".join(win[:10])
                   + (f"; +{len(win) - 10}" if len(win) > 10 else ""))
    over = []
    for o in content:
        g, (ts, hold) = SOFT_DUR.get(role_of(o)), beats_of(o)
        if dur(o) > LONG or (g and dur(o) > 1.25 * g[1]):
            over.append(f"{o['id']} {dur(o):.0f} s" + (f" ({role_of(o)} {g[0]}-{g[1]})" if g else "") + f", {len(ts)} beats, longest hold {hold:.0f} s")
    if over:
        pts.append(f"{len(over)} long graphics - new picture on each beat, or shorten / split with footage: " + "; ".join(over[:8])
                   + (f"; +{len(over) - 8}" if len(over) > 8 else ""))
    run = []
    for o in content + [None]:
        if run and o is not None and _look(o) == _look(run[-1]):
            run.append(o)
            continue
        if len(run) >= 3:
            pts.append(f"{len(run)} in a row with the same composition {_look(run[0])}: {', '.join(x['id'] for x in run)} - on purpose?")
        run = [o]
    chain = []
    for o in sorted(content, key=lambda o: o["start"]) + [None]:
        if chain and o is not None and o["start"] - chain[-1]["end"] < 3.0:
            chain.append(o)
            continue
        if len(chain) > 1 and chain[-1]["end"] - chain[0]["start"] > 60:
            pts.append(f"no rest {tc(chain[0]['start'])}-{tc(chain[-1]['end'])}: {', '.join(x['id'] for x in chain)} back to back - where does the footage breathe?")
        chain = [o]
    deep = [o for o in content if (o.get("route") or {}).get("level", 0) >= 3]
    if len(deep) >= 4 and all((o.get("meta") or {}).get("presentation_mode") == "fullscreen" for o in deep):
        pts.append(f"all {len(deep)} L3/L4 graphics are fullscreen: which could live in the shot?")
    gaps = {i: g for i, g in ((i, brief_gaps(P, o)) for i, o in by.items()) if g}
    if gaps:
        pts.append(f"brief to finish for {len(gaps)} L3/L4 graphic(s): " + "; ".join(f"{i} {', '.join(x.split(' (')[0] for x in g)}" for i, g in list(gaps.items())[:6])
                   + (f"; +{len(gaps) - 6}" if len(gaps) > 6 else ""))
    return line, pts
