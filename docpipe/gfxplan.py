"""Graphics plan checks (V3): overlay meta validation, density and necessity statistics.

Overlay rows in overlay_spec.OV may carry a 6th element, a dict of V3 meta (all optional):
  family            chapter | lower | words | list | map | title | hero (default: the row's kind)
  layout_variant    a variant of that family (templates/remotion/src/families/registry.json)
  visual_purpose    locate | quantify | explain | compare | define | identify | emphasize | evidence | transition | structure
  style_family      a key of the style's design.families;   reference_id: a key of design.references (a Lemo / reference look)
  design_level      1 identity | 2 adaptive | 3 custom hero (needs a HERO_SPEC in 04_Scripts_Code/heroes/<id>.md)
  engine            remotion | hyperframes
  presentation_mode overlay | fullscreen | split | inset | footage-integrated
  composition, visual_depth (0-3), asset_requirements [paths under public/], animation_beats {name: beat}, scientific_source,
  quality_requirements [...], necessity "what the picture shows that the narration and footage do not", tokens {...}
Rows without meta are unchanged (old films and specs). The meta goes to overlays.json "meta" and to the props as p.v3.

Density (user decision 07/12/2026): content graphics 1.8-3.0 per minute (soft; never add graphics to reach it), identity
graphics (title, chapter, lower thirds, stamps, end text) counted apart; both count and on-screen time. Text cards whose words
mostly repeat the narration around them: at most 15 % of the content graphics.
"""
import json, os, re

ENUM = {
    "visual_purpose": {"locate", "quantify", "explain", "compare", "define", "identify", "emphasize", "evidence", "transition", "structure"},
    "design_level": {1, 2, 3},
    "engine": {"remotion", "hyperframes"},
    "presentation_mode": {"overlay", "fullscreen", "split", "inset", "footage-integrated"},
    "visual_depth": {0, 1, 2, 3},
}
KNOWN = set(ENUM) | {"family", "layout_variant", "style_family", "reference_id", "composition", "asset_requirements", "animation_beats",
                     "scientific_source", "quality_requirements", "necessity", "tokens"}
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
    if meta.get("design_level") == 3 and not os.path.exists(os.path.join(P.code, "heroes", f"G{gfx:02d}.md")):
        bad.append(f"GFX{gfx} {kind}: design_level 3 (custom hero) needs its spec 04_Scripts_Code/heroes/G{gfx:02d}.md before code")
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
