"""Resolve the project's overlay_spec.OV (and optional COUNTER) against the narration -> 05_Renders/overlays.json + counter.json.

Beat syntax:  "a1_07:picks"  onset of that phrase in line a1_07 (or the next two lines)   "@a1_07+0.4" / "^a1_07-1"  start / end of a line
End: a beat (the graphic ends just before it) or "+5" (seconds after the start).
OV rows: (gfx number, kind, [beats], end, props[, meta = the director's brief]). Map cameras may name places from public/geo/<map>.json ("pts").
meta (V3, optional): design plan of the graphic - family, layout_variant, visual_purpose, design_level, engine, ... (see
docpipe/gfxplan.py); validated here, written to overlays.json "meta" and to the props as p.v3.
Routing (rc2): every row gets overlays.json "route" (level L1-L4, family/custom/legacy, state). In a "gfx_routing": "v3" film
the route is also written into p.v3 (family + layout_variant; never legacy in a v3 film), so no row needs hand-written meta; NEEDS_DESIGN rows
are listed here and refused by doc.py gfx / runjob until they are designed. "compat" films (made before rc2) draw as before.
Checks: every beat found, no two graphics overlapping (counter excepted), beats inside each graphic's life, full-screen kinds held
at most overlay.full_hold s past their last beat.  A row may set props full_hold=<s> for itself.
"""
import json, os, re, sys, unicodedata
from .ctx import tc

norm = lambda w: re.sub(r"[^\w']", "", unicodedata.normalize("NFC", w).lower().replace("’", "'"))
ALIAS = {"kilometres": "kilometers", "metres": "meters", "neighbours": "neighbors", "neighbourhood": "neighborhood", "colour": "color",
         "travelled": "traveled", "honour": "honor", "labourers": "laborers", "programmes": "programs", "diarrhoea": "diarrhea"}


class Beats:
    def __init__(self, P):
        self.P, TL = P, P.timeline()
        self.line = {l["id"]: l for l in TL["lines"]}
        self.order = [l["id"] for l in TL["lines"]]
        self.pos = {lid: i for i, lid in enumerate(self.order)}
        self.alias = dict(ALIAS, **P.cfg["overlay"]["aliases"])
        self.words = {}
        for i, l in self.line.items():
            ws = []
            for w, a, b in P.words(i):
                for part in re.split(r"[-\s]+", w):
                    if norm(part):
                        ws.append((self.alias.get(norm(part), norm(part)), l["start"] + a))
            self.words[i] = ws

    def __call__(self, spec):
        if not isinstance(spec, str):
            raise KeyError(f"beat must be a string, got {spec!r}")
        m = re.fullmatch(r"([@^])([a-z]+\d*_\d{2,})([+-][\d.]+)?", spec)
        if m:
            return self.line[m.group(2)]["start" if m.group(1) == "@" else "end"] + float(m.group(3) or 0)
        if ":" not in spec:
            raise KeyError(f"invalid beat syntax: {spec!r}")
        lid, phrase = spec.split(":", 1)
        if lid not in self.pos:
            raise KeyError(f"unknown line id {lid!r} in {spec!r}")
        toks = [self.alias.get(norm(x), norm(x)) for x in re.split(r"[-\s]+", phrase) if norm(x)]
        idx = self.pos[lid]
        for lj in self.order[idx:idx + 3]:
            ws = self.words[lj]
            for s in range(len(ws)):
                if [w for w, _ in ws[s:s + len(toks)]] == toks:
                    return ws[s][1]
        raise KeyError(f"phrase not found: {spec!r}")


def unkw(x):
    """dict(from_=...) -> {"from": ...}: Python keywords spelled with a trailing underscore in the spec."""
    import keyword
    if isinstance(x, dict):
        return {(k[:-1] if k.endswith("_") and keyword.iskeyword(k[:-1]) else k): unkw(v) for k, v in x.items()}
    if isinstance(x, list):
        return [unkw(v) for v in x]
    return x


def run(P, args, save_on_error=False):
    sys.stdout.reconfigure(encoding="utf-8")
    spec = P.spec("overlay_spec")
    beat = Beats(P)
    full, hold = P.cfg["edit"]["full_kinds"], P.cfg["overlay"]["full_hold"]
    geo = P.p("06_Graphics", "remotion", "public", "geo")
    out, bad = [], []
    from .gfxplan import check_meta, route, routing_mode, BRIEF_ONLY
    mode = routing_mode(P)
    sj = P.p("06_Graphics", "remotion", "src", "style.json")
    sj_data = json.load(open(sj, encoding="utf-8")) if os.path.exists(sj) else {}
    design = sj_data.get("design") or {}
    if not design and mode == "v3" and sj_data.get("status") == "pending_art_direction":
        from . import style as _st
        design = _st.gfx(P).get("design") or {}
    for row in spec.OV:
        gfx, kind, beats, end, p = row[:5]
        meta = row[5] if len(row) > 5 else None
        if meta is not None:
            if not isinstance(meta, dict):
                bad.append(f"GFX{gfx} {kind}: 6th element must be a dict of V3 meta"); continue
            bad += check_meta(P, gfx, kind, meta)
        try:
            ts = [beat(b) for b in beats]
            t0 = ts[0] - (0.25 if ":" in beats[0] else 0)
            t1 = t0 + float(end[1:]) if end.startswith("+") else beat(end) - (0.1 if ":" in end else 0)
        except KeyError as e:
            bad.append(f"GFX{gfx} {kind}: {e}"); continue
        p = dict(p)
        if kind in full and kind != "end_text":     # end_text keeps its own length (capping it hid the closing lines)
            last = ts[-1]
            ab = (meta or {}).get("animation_beats")
            if isinstance(ab, dict):
                for v in ab.values():      # a planned visual beat is still to come: not a static hold
                    try:
                        last = max(last, beat(v))
                    except (KeyError, ValueError, TypeError, AttributeError):
                        pass                                                   # reported below
            t1 = min(t1, last + p.pop("full_hold", hold))   # a row may set its own full_hold (hold to the end of its line)
        if kind == "map" and "cam" in p:
            mp = os.path.join(geo, p.get("map", "") + ".json")
            if not p.get("map") or not os.path.isfile(mp):
                bad.append(f"GFX{gfx} {kind}: missing geo file {mp}"); continue
            g = json.load(open(mp, encoding="utf-8"))
            p["cam"] = [[c[0], *(g["pts"][c[1]] if isinstance(c[1], str) else c[1:3]), *c[3:]] for c in p["cam"]]
        p = unkw(p)
        if hasattr(spec, "fix_props"):
            p = spec.fix_props(kind, p)
        o = dict(id=f"G{gfx:02d}", gfx=gfx, kind=kind, start=round(t0, 3), end=round(t1, 3),
                 p=dict(p, kind=kind, dur=round(t1 - t0, 3), at=[round(t - t0, 3) for t in ts]))
        if meta:
            m = unkw(dict(meta))
            if isinstance(m.get("animation_beats"), dict):            # named beats -> seconds from the graphic's start
                resolved = {}
                for k, v in m["animation_beats"].items():
                    if not isinstance(k, str) or not isinstance(v, str) or (":" not in v and not v.startswith(("@", "^"))):
                        continue                                      # already reported by check_meta
                    try:
                        resolved[k] = round(beat(v) - t0, 3)
                    except (KeyError, ValueError, TypeError) as e:
                        bad.append(f"GFX{gfx} {kind} animation_beats: {e}")
                m["animation_beats"] = resolved
            o["meta"] = m
            o["p"]["v3"] = dict({k: v for k, v in m.items() if k not in BRIEF_ONLY}, family=m.get("family", kind))   # rewording the brief is not a new render
        r = route(P, gfx, kind, meta, o["p"], design)          # V3.0-rc2: every row gets a level and a way to be drawn
        o["route"] = {k: v for k, v in r.items() if k != "props"}
        if mode == "v3":
            v3 = dict(o["p"].get("v3") or {}, design_level=r["level"])
            v3.pop("legacy", None)                              # V3 Native: a meta "legacy" is reported, never obeyed
            if r["engine"] == "family":
                o["p"].update({k: v for k, v in r["props"].items() if k not in o["p"] or k in r.get("adapted", ())})   # family props of old kinds
                v3.update(family=r["family"], layout_variant=r["layout_variant"])
            elif r["engine"] == "custom":
                dropped = []
                if "layout_variant" in v3:
                    v3.pop("layout_variant", None); dropped.append("layout_variant")
                if v3.get("family") and v3.get("family") != kind:
                    v3.pop("family", None); dropped.append("family")
                if dropped:
                    print(f"warning: {o['id']} {kind}: routed to custom component (src/custom); omitted {', '.join(dropped)} from p.v3")
            elif r["engine"] == "legacy":
                v3["legacy"] = r["note"]                        # the families router leaves it to the old component
            o["p"]["v3"] = v3
        out.append(o)
    out.sort(key=lambda o: o["start"])
    for a, b in zip(out, out[1:]):
        if 0 < a["end"] - b["start"] <= 0.3:
            a["end"] = round(b["start"] - 0.02, 3); a["p"]["dur"] = round(a["end"] - a["start"], 3)
        elif b["start"] < a["end"]:
            bad.append(f"{a['id']} {a['kind']} overlaps {b['id']} {b['kind']} by {a['end'] - b['start']:.2f}s")
    for o in out:
        if o["p"]["dur"] < 1.5 or any(x > o["p"]["dur"] - 0.5 or x < -0.01 for x in o["p"]["at"]):
            bad.append(f"{o['id']} {o['kind']} dur {o['p']['dur']} beats {o['p']['at']}")
        if mode == "v3":
            ab = (o.get("meta") or {}).get("animation_beats")
            if isinstance(ab, dict):
                for bk, bv in ab.items():
                    if isinstance(bv, (int, float)) and (bv < -0.01 or bv > o["p"]["dur"] + 0.01):
                        bad.append(f"{o['id']} {o['kind']} animation_beats[{bk!r}]={bv}s outside [0, {o['p']['dur']}]s")
    cnt = []
    for gfx, b, v, cmode in getattr(spec, "COUNTER", []):
        try:
            cnt.append(dict(gfx=gfx, t=round(beat(b), 3), value=v, mode=cmode))
        except KeyError as e:
            bad.append(f"counter GFX{gfx}: {e}")
    if "-v" in args:                                              # the full table only on request: it is ~50 lines per run
        for o in out:
            print(f"{o['id']} {tc(o['start']):>7}-{tc(o['end']):>7} {o['kind']:12s} beats {o['p']['at']}")
    end = P.timeline()["end"] or 1.0
    print(f"{len(out)} graphics ({len(out) / (end / 60):.1f}/min, {sum(o['p']['dur'] for o in out) / 60:.1f} min on screen) + {len(cnt)} counter events")
    rc = {}
    for o in out:
        rc.setdefault(o["route"]["state"], []).append(o["id"])
    lv = {}
    for o in out:
        lv[o["route"]["level"]] = lv.get(o["route"]["level"], 0) + 1
    print(f"routing {mode}: " + ", ".join(f"L{k} {v}" for k, v in sorted(lv.items())) + " | "
          + ", ".join(f"{k} {len(v)}" for k, v in sorted(rc.items())))
    for o in out:
        r = o["route"]
        if mode == "v3" and r["state"] != "OK" or "-v" in args:
            print(f"  {o['id']} {o['kind']:12s} L{r['level']} {r['state']:17s} {r.get('family') or r['engine'] or '-'}"
                  f"{'/' + r['layout_variant'] if r.get('layout_variant') else ''}  ({r['why']}; {r['note']})")
    for b in bad:
        print("  !", b)
    if not bad or save_on_error:
        P.save_out("overlays.json", out)
        P.save_out("counter.json", sorted(cnt, key=lambda c: c["t"]))
    if bad:
        sys.exit(1)
