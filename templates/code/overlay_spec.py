"""On-screen graphics, pinned to the narration (resolved by `doc.py <prj> overlays` -> 05_Renders/overlays.json).

Row: (GFX number, kind, [beats], end, props[, brief])
Beats:  "a1_07:picks"        onset of that phrase in line a1_07 (plain words; numbers as the transcript writes them, often digits)
        "@a1_07" / "^a1_07"  start / end of the line, with an offset: "@a1_07-3.8", "^c0_12+0.4"
End:    a beat (the graphic ends just before it) or "+5" (seconds after the start)
Kinds are drawn by the V3 families (06_Graphics/remotion/src/families/registry.json: title, end, chapter, lower, words, list,
map) or the film's own compositions (src/custom). Older kind names still work and reach a family (docpipe/gfxplan.py
KIND_FAMILY: stat, end_text, timeline, process, checks, split_labels, quote, define, bars, records, stamp); anything else is a
design task (NEEDS_DESIGN). Each component gets the props plus dur (s) and at (beat times, s from its start).
Full-screen kinds (film.json edit.full_kinds, e.g. map) get a plain plate under them in the edit.
Footage first (docs/DO_HOA_V3.md section 2): a row exists because it shows what the footage and the words cannot; where the footage
already tells it, there is no row. There is no number of graphics to reach. A long passage is several short rows with footage
between them (or one "hybrid" row that keeps changing), not one card held under the whole narration.
Brief (6th element): none for title/chapter/lower/end; L3/L4 (map, section, mechanism, data figure, hero) need visual_purpose,
question or necessity, footage, presentation_mode, encoding or composition, scientific_source, and animation_beats over 12 s.
"""

OV = [
    (1, "title", ["^c0_02+0.5"], "+5.5", dict(title="FILM TITLE", subtitle="One line that says what the film is")),
    (2, "chapter", ["@a1_01-3.8"], "@a1_01-0.1", dict(part="PART ONE", title="Part title")),
    (3, "lower", ["@a1_01+0.2"], "+5.2", dict(name="Place name", role="Region, Country")),
    # (4, "stat", ["a1_02:some phrase"], "^a1_02", dict(big="1937", sub="what the number means")),
    # (5, "map", ["@a1_03", "a1_03:phrase"], "^a1_03", dict(map="zoom", cam=[["@0", 960, 540, 0.9], ["@1", "Place", None, 1.2]],
    #                                                     pts=[dict(name="Place", at=1, big=True)], caption=dict(kicker="REGION", title="Place", at=1))),
    # (6, "sluice", ["a2_04:water"], "^a2_05", dict(...),                       # the film's own composition (src/custom)
    #  dict(visual_purpose="explain", design_level=3, question="what pushes the ship up?",
    #       necessity="the culverts under the chamber floor are never visible", footage="opens on the chamber wall of a2_04, returns to the ship rising",
    #       presentation_mode="partial", plate="live", encoding="water volume moving = level rising",
    #       animation_beats={"valve opens, culvert fills": "a2_04:water", "ship starts to lift": "a2_05:rises"}, scientific_source="none: schematic")),
    (90, "end_text", ["^c9_01+0.5"], "+19", dict(lines=["First end line.", "Second.", "Third."], title="FILM TITLE", subtitle="One line that says what the film is")),
]

# optional running counter drawn by the render engine (film.json "hud"): (GFX number, beat, value, mode)
COUNTER = []


def fix_props(kind, p):
    """optional: adjust props after the beats are resolved."""
    return p
