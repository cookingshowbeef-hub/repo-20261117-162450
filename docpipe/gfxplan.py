"""Graphics plan checks (V3): overlay meta validation, density and necessity statistics.

Overlay rows in overlay_spec.OV may carry a 6th element, a dict of V3 meta (all optional):
  family            chapter | lower | words | list | map | title | hero (default: the row's kind)
  layout_variant    a variant of that family (templates/remotion/src/families/registry.json)
  visual_purpose    locate | quantify | explain | compare | define | identify | emphasize | evidence | transition | structure
  style_family      a key of the style's design.families;   reference_id: a key of design.references (a Lemo / reference look)
  design_level      1 functional | 2 adaptive | 3 scientific | 4 hero (3 and 4: a spec in 04_Scripts_Code/heroes/<id>.md,
                    a style frame and a design QA before animation; see route() below)
  legacy            "why": draw this row with the old component on purpose (V3 films only; the reason is printed)
  engine            remotion | hyperframes
  presentation_mode overlay | fullscreen | split | inset | footage-integrated
  composition, visual_depth (0-3), asset_requirements [paths under public/], animation_beats {name: beat}, scientific_source,
  quality_requirements [...], necessity "what the picture shows that the narration and footage do not", tokens {...}
The meta goes to overlays.json "meta" and to the props as p.v3.

Routing (V3.0-rc2): film.json "gfx_routing": "v3" (every new film) resolves EVERY row, meta or not - route() gives its quality
level L1-L4 (from the content role: visual_purpose, kind, full screen, a custom component; never from the kind alone when the
row says more), the V3 family + layout variant when one fits the row's props, the film's own custom component, or NEEDS_DESIGN.
An L3/L4 graphic is never sent to a legacy component or to a "minimal" layout without being told (meta legacy="why"); L1/L2
may use the old component when no family fits (reported as LEGACY_FUNCTIONAL). Films without "gfx_routing" (made before rc2)
keep the old behaviour: rows without meta are drawn exactly as before ("compat").

Density (user decision 07/12/2026): content graphics 1.8-3.0 per minute (soft; never add graphics to reach it), identity
graphics (title, chapter, lower thirds, stamps, end text) counted apart; both count and on-screen time. Text cards whose words
mostly repeat the narration around them: at most 15 % of the content graphics.
"""
import json, os, re

ENUM = {
    "visual_purpose": {"locate", "quantify", "explain", "compare", "define", "identify", "emphasize", "evidence", "transition", "structure"},
    "design_level": {1, 2, 3, 4},
    "engine": {"remotion", "hyperframes"},
    "presentation_mode": {"overlay", "fullscreen", "split", "inset", "footage-integrated"},
    "visual_depth": {0, 1, 2, 3},
}
KNOWN = set(ENUM) | {"family", "layout_variant", "style_family", "reference_id", "composition", "asset_requirements", "animation_beats",
                     "scientific_source", "quality_requirements", "necessity", "tokens", "legacy"}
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
    if rate < lo - 0.05:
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
PROP_MAP = {"lower": {"text": "name", "sub": "role", "title": "name"}, "chapter": {"subtitle": "sub"}}


def routing_mode(P):
    """"v3" (new films: film.json gfx_routing "v3") or "compat" (films made before rc2: rows without meta as before)."""
    m = str(P.cfg.get("gfx_routing") or "compat").lower()
    return m if m in ("v3", "compat") else "compat"


def custom_kinds(P):
    """kinds the film's own src/custom components draw (FILM_EXTRA)."""
    out = set()
    for f in sorted(__import__("glob").glob(P.p("06_Graphics", "remotion", "src", "custom", "*.js*"))):
        if ".bak" in f:
            continue
        for m in re.finditer(r"export const \w+\s*=\s*\{([^}]*)\}", open(f, encoding="utf-8").read()):
            out |= {k for k in re.findall(r"(\w+)\s*:", m.group(1))}
    return out


def level_of(P, gfx, kind, meta, p):
    """(L1-L4, why) from the graphic's content role. The meta's design_level wins; else purpose, kind, screen use."""
    meta = meta or {}
    if meta.get("design_level") in (1, 2, 3, 4):
        return meta["design_level"], "meta design_level"
    skills = _read_json(P.p("04_Scripts_Code", "gfx_skills.json"))
    per = ((skills or {}).get("per_graphic") or {}).get(f"G{gfx:02d}", {})
    if per.get("level") in (1, 2, 3, 4):
        return per["level"], "gfx_skills.json per_graphic level"
    hero = P.p("04_Scripts_Code", "heroes", f"G{gfx:02d}.md")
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
    state: OK | LEGACY_FUNCTIONAL | LEGACY_ALLOWED | NEEDS_DESIGN, note, props (family props when renamed)}."""
    meta = dict(meta or {})
    lvl, why = level_of(P, gfx, kind, meta, p)
    r = {"level": lvl, "level_name": LEVEL_NAME[lvl], "why": why, "mode": routing_mode(P)}
    fam_name = meta.get("family", kind)
    fams = registry(P).get("families", {})
    if design is None:
        sj = _read_json(P.p("06_Graphics", "remotion", "src", "style.json")) or {}
        design = (sj.get("design") or {})
    if meta.get("legacy"):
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
        want = meta.get("layout_variant")
        if want:
            return dict(r, engine="family", family=fam_name, layout_variant=want, state="OK", props=props, note="variant named in meta")
        order = [design.get("variants", {}).get(fam_name)] + list(variants)
        for v in dict.fromkeys(x for x in order if x):
            if v not in variants:
                continue
            if lvl >= 3 and v == "minimal":
                continue                                   # never a minimal layout for a scientific / hero graphic
            if _fits(variants[v], props):
                note = "style default" if v == order[0] else f"first layout that fits the props (style default {order[0]!r} does not)"
                return dict(r, engine="family", family=fam_name, layout_variant=v, state="OK", props=props, note=note)
        miss = f"no {fam_name} layout fits the props {sorted(k for k in p if k not in ('kind', 'dur', 'at'))}"
    else:
        miss = f"no V3 family or film component draws kind {kind!r}"
    if r["mode"] == "compat":
        return dict(r, engine="legacy", state="LEGACY_ALLOWED", note="film made before rc2 (compat): old component, as before")
    if lvl <= 2:
        return dict(r, engine="legacy", state="LEGACY_FUNCTIONAL", note=f"{miss}: old component allowed for an L{lvl} graphic")
    return dict(r, engine=None, state="NEEDS_DESIGN",
                note=f"{miss}: L{lvl} graphic - design it (heroes/G{gfx:02d}.md, style frame, src/custom) or give family props;"
                     " no silent legacy fallback")
