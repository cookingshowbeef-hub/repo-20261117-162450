"""Where a film stands, read from its files (no LLM, writes only 05_Renders/status.json).

  doc.py <prj> status [--json]       summary + 05_Renders/status.json; --json prints the JSON and writes nothing

Each part: DONE | PENDING (not made yet) | STALE (made, but an input changed after it) | FAILED (made, but a check fails) |
BLOCKED (cannot start: an earlier part is missing) | NEEDS_REVIEW (made; a person has to look) | STALE_STYLE (the generated
06_Graphics/remotion/src/style.json no longer matches film.json + the style, its sources). A file that exists is not DONE
when it is older than what it was made from. Visual approval is never set here: a person records it in
05_Renders/approvals.json {"visual": {"status": "PASS" | "FAIL", "by": "...", "date": "...", "note": "..."}}.
"""
import glob, json, os, re, sys, time

ORDER = ["script", "narration", "timeline", "footage", "gfx_plan", "style", "gfx_render", "gfx_quality", "audio", "premiere", "tech_qa", "visual"]
NEXT = {"script": "write/check 04_Scripts_Code/Narration.md and FACT_CHECK.md (stage 1)",
        "narration": "doc.py <prj> voice", "timeline": "doc.py <prj> timeline", "footage": "doc.py <prj> search / pick / fetch (stage 2), then edit",
        "gfx_plan": "doc.py <prj> overlays (after overlay_spec.py; V3: gfx_skills.json)",
        "style": "doc.py <prj> style sync  (rewrites 06_Graphics/remotion/src/style.json + copies fonts; renders nothing)", "gfx_render": "doc.py <prj> gfx  or  runjob <id...>",
        "gfx_quality": "design the listed graphics: style frame (06_Graphics/styleframes/<id>_*.png) + doc.py <prj> job <id> --design-qa, or a family/custom route (doc.py <prj> overlays -v shows the routes)",
        "audio": "doc.py <prj> audio final", "premiere": "doc.py <prj> review  (or premiere when editor=premiere)", "tech_qa": "doc.py <prj> qc",
        "visual": "the user looks at the timeline/graphics and records the verdict in 05_Renders/approvals.json"}



def _json_status(path):
    """the "status" of a JSON file (gfx_skills.json: proposal | locked), None when unreadable."""
    try:
        return json.load(open(path, encoding="utf-8")).get("status")
    except (OSError, ValueError, AttributeError):
        return None

def mt(p):
    return os.path.getmtime(p) if p and os.path.exists(p) else None


def newest(paths):
    ts = [mt(p) for p in paths if mt(p)]
    return max(ts) if ts else None


def part(state, detail, files=None, missing=None):
    return {"state": state, "detail": detail, **({"files": files} if files else {}), **({"missing": missing} if missing else {})}


def made(out, inputs, what):
    """DONE / STALE / PENDING for one output file against the files it was made from."""
    if not mt(out):
        return part("PENDING", f"no {what}")
    src = [p for p in inputs if mt(p)]
    late = [os.path.basename(p) for p in src if mt(p) > mt(out) + 1]
    return part("STALE", f"{what} older than {', '.join(late)}") if late else part("DONE", what)


def collect(P):
    R = P.renders
    code = P.code
    S = {}
    # script + fact check
    nar = os.path.join(code, P.cfg.get("narration_md", "Narration.md"))
    fc = os.path.join(code, "FACT_CHECK.md")
    if not mt(nar):
        S["script"] = part("PENDING", "no Narration.md")
    else:
        rows = [l for l in open(fc, encoding="utf-8").read().splitlines() if l.startswith("|") and not re.match(r"^\|\s*(Claim|-)", l)] if mt(fc) else []
        open_rows = [l for l in rows if re.search(r"unverified|todo|\?\s*\|\s*$|needs", l, re.I)]
        S["script"] = (part("NEEDS_REVIEW", f"FACT_CHECK.md has no checked claim") if not rows else
                       part("NEEDS_REVIEW", f"{len(open_rows)} of {len(rows)} claims not verified") if open_rows else part("DONE", f"script + {len(rows)} checked claims"))
    # narration + word alignment
    nj = os.path.join(P.root, "01_Voice", "narration.json")
    S["narration"] = made(nj, [nar], "narration.json")
    if S["narration"]["state"] == "DONE":
        try:
            n = json.load(open(nj, encoding="utf-8"))
            ids = [l["id"] for l in (n if isinstance(n, list) else n.get("lines", []))]
        except Exception:
            ids = []
        nowords = [i for i in ids if not P.line_stem(i) or not os.path.exists(P.line(i, ".words.json"))]
        if nowords:
            S["narration"] = part("FAILED", f"{len(nowords)} lines without word timings", missing=nowords[:10])
        else:
            S["narration"]["detail"] += f", {len(ids)} lines with word timings"
    tl = os.path.join(R, "timeline.json")
    S["timeline"] = made(tl, [nj], "timeline.json") if mt(nj) else part("BLOCKED", "no narration")
    # footage
    picks = os.path.join(P.root, "02_B-Roll", "candidates", "picks.json")
    ed = os.path.join(R, "edit.json")
    if not mt(tl):
        S["footage"] = part("BLOCKED", "no timeline")
    elif not mt(picks) and not mt(ed):
        S["footage"] = part("PENDING", "no picks.json / edit.json")
    else:
        S["footage"] = made(ed, [tl, picks, os.path.join(code, "script_template.md")], "edit.json")
        cs = (_read(os.path.join(R, "coverage.json")) or {}).get("summary") or {}
        if cs.get("windows"):
            S["footage"]["detail"] += f", covered {cs['pct']:.0f}% ({len(cs.get('long_windows', []))} >30s)"
    # graphics plan
    ov = os.path.join(R, "overlays.json")
    spec = os.path.join(code, "overlay_spec.py")
    v3 = os.path.exists(P.p("06_Graphics", "remotion", "src", "lib", "resolve.js"))
    if not mt(tl):
        S["gfx_plan"] = part("BLOCKED", "no timeline")
    else:
        S["gfx_plan"] = made(ov, [spec, tl], "overlays.json")
        gsk = os.path.join(code, "gfx_skills.json")
        if v3 and S["gfx_plan"]["state"] == "DONE" and not mt(gsk):
            S["gfx_plan"] = part("PENDING", "V3 film without gfx_skills.json (documentary-graphics router)")
        elif v3 and S["gfx_plan"]["state"] == "DONE" and _json_status(gsk) == "proposal":
            S["gfx_plan"] = part("PENDING", "gfx_skills.json is still the stage-0 proposal: the router checks it against the footage and sets status locked")
    S["style"] = style_state(P)
    # graphics render (newest .vN per overlay; job runner state when there is one)
    rows = json.load(open(ov, encoding="utf-8")) if mt(ov) else []
    od = P.p("06_Graphics", "render", "ov")
    rem = P.p("06_Graphics", "remotion")
    style_j = os.path.join(rem, "src", "style.json")
    all_srcs = [f for f in glob.glob(os.path.join(glob.escape(os.path.join(rem, "src")), "**", "*.*"), recursive=True) if not re.search(r"\.bak|\.orig", os.path.basename(f))]
    all_src_t = newest(all_srcs + [style_j])
    from .jobs import component as _comp, local_deps as _deps, build as _jbuild, fingerprint as _jfp
    comp_mtime_cache = {}
    def _row_src_t(o):
        k = (o["kind"], (o.get("route") or {}).get("family"))
        if k not in comp_mtime_cache:
            _, ent = _comp(rem, o["kind"], k[1])
            comp_mtime_cache[k] = newest((_deps(ent) if ent else []) + [style_j, os.path.join(rem, "src", "index.jsx"), os.path.join(rem, "src", "style.js")]) or all_src_t
        return comp_mtime_cache[k]
    miss, stale, failed = [], [], []
    for o in rows:
        cands = (glob.glob(os.path.join(glob.escape(od), f"{o['id']}_{o['kind']}.mov"))
                 + glob.glob(os.path.join(glob.escape(od), f"{o['id']}_{o['kind']}.v*.mov")))
        if not cands:
            miss.append(o["id"])
            continue
        mov_t = max(mt(c) for c in cands)
        sp = P.p("06_Graphics", "jobs", f"{o['id']}.state.json")
        st = _read(sp)
        if st and (st.get("last") or {}).get("status") == "FAILED" and mov_t <= (mt(sp) or 0) + 1:
            failed.append(o["id"])
            continue
        if st and st.get("fingerprint") and (st.get("last") or {}).get("status") == "DONE":
            try:
                jb, probs = _jbuild(P, o["id"])
                if not probs and _jfp(P, jb) == st.get("fingerprint"):
                    continue
            except BaseException:
                pass
        if mov_t + 1 < (_row_src_t(o) or 0):
            stale.append(o["id"])
    if not rows:
        S["gfx_render"] = part("BLOCKED" if S["gfx_plan"]["state"] != "DONE" else "DONE", "no overlays planned" if not mt(ov) else "0 graphics")
    elif failed:
        S["gfx_render"] = part("FAILED", f"{len(failed)} job(s) failed", missing=failed)
    elif miss:
        S["gfx_render"] = part("PENDING", f"{len(rows) - len(miss)}/{len(rows)} rendered", missing=miss[:15])
    elif stale:
        S["gfx_render"] = part("STALE", f"{len(stale)} graphics older than the Remotion sources/style (render again or confirm unchanged)", missing=stale[:15])
    elif S["gfx_plan"]["state"] != "DONE":
        S["gfx_render"] = part("STALE", f"{len(rows)} graphics rendered, but the plan is {S['gfx_plan']['state']} ({S['gfx_plan']['detail']})")
    else:
        S["gfx_render"] = part("DONE", f"{len(rows)} graphics rendered")
    S["gfx_quality"] = gfx_quality(P, rows, v3)
    # audio
    mix = P.p("07_Audio", "final_mix.wav")
    S["audio"] = made(mix, [os.path.join(code, "audio_spec.py"), tl], "final_mix.wav") if mt(tl) else part("BLOCKED", "no timeline")
    # NLE timeline: DaVinci Resolve FCPXML by default ("editor": "resolve"); Premiere FCP7 XML when "editor": "premiere"
    is_premiere = P.cfg.get("editor", "resolve") == "premiere"
    xs = glob.glob(os.path.join(glob.escape(R), "premiere", "timeline*.xml"))
    fcpx = [f for f in glob.glob(os.path.join(glob.escape(R), "review", "timeline*.fcpxml"))
            if not os.path.basename(f).startswith("timeline_video")]
    num = lambda f: int((re.search(r"_v(\d+)\.(?:xml|fcpxml)$", f) or [0, 1])[1])
    xml = max(xs, key=num) if xs else None
    fcp = max(fcpx, key=num) if fcpx else None
    if not is_premiere:
        cut_file = fcp or xml
        if not fcp:
            S["premiere"] = part("PENDING" if mt(ed) else "BLOCKED",
                                 "no Resolve timeline (.fcpxml)" + ("" if mt(ed) else " (no edit.json)"))
        else:
            S["premiere"] = made(fcp, [ed, ov, mix], os.path.basename(fcp) + " (DaVinci Resolve)")
            try:
                from xml.dom import minidom
                minidom.parse(fcp)
                if S["premiere"]["state"] == "DONE":
                    S["premiere"]["detail"] += ", FCPXML minidom OK"
            except Exception as e:
                S["premiere"] = part("FAILED", f"{os.path.basename(fcp)}: invalid FCPXML ({e})")
    else:
        cut_file = xml or fcp
        if not xml:
            S["premiere"] = part("PENDING" if mt(ed) else "BLOCKED", "no timeline XML" + ("" if mt(ed) else " (no edit.json)"))
        else:
            S["premiere"] = made(xml, [ed, ov, mix], os.path.basename(xml))
            from .xmlcheck import check, selected_outputs
            tl_end = (_read(tl) or {}).get("end")
            rep = check(xml, {"rows": {o["id"]: o for o in rows}, "end": tl_end, "selected": selected_outputs(P, rows)} if rows else None)
            if rep["ERROR"]:
                S["premiere"] = part("FAILED", f"{os.path.basename(xml)}: {len(rep['ERROR'])} XML errors (doc.py <prj> xmlcheck)", missing=rep["ERROR"][:5])
            else:
                S["premiere"]["detail"] += f", xmlcheck 0 ERROR / {len(rep['WARNING'])} WARNING (Premiere import not verified)"
    # technical QA
    qc = os.path.join(R, "QC_REPORT.md")
    if not mt(qc):
        S["tech_qa"] = part("PENDING" if cut_file else "BLOCKED", "no QC_REPORT.md")
    else:
        fixes = open(qc, encoding="utf-8").read().count("**FIX**")
        st = made(qc, [ed, ov, mix, cut_file], "QC_REPORT.md")
        S["tech_qa"] = st if st["state"] != "DONE" else (part("FAILED", f"QC_REPORT.md has {fixes} FIX rows") if fixes else part("DONE", "QC report clean"))
    # visual approval: only what a person recorded
    ap = (_read(os.path.join(R, "approvals.json")) or {}).get("visual")
    if ap and ap.get("status") == "PASS":
        later = [k for k in ("gfx_render", "premiere") if S[k]["state"] in ("STALE", "FAILED")]
        S["visual"] = part("STALE", f"approved {ap.get('date')} but {', '.join(later)} changed since") if later else part("DONE", f"approved by {ap.get('by')} {ap.get('date')}")
    elif ap and ap.get("status") == "FAIL":
        S["visual"] = part("FAILED", f"rejected: {ap.get('note', '')}")
    else:
        S["visual"] = part("NEEDS_REVIEW" if cut_file else "BLOCKED", "no visual verdict from a person (never set automatically)")
    # blockers recorded by the stages
    blockers = []
    ho = os.path.join(R, "HANDOVER.md")
    if mt(ho):
        blockers += [l.strip("-* ").strip() for l in open(ho, encoding="utf-8").read().splitlines() if re.search(r"BLOCK|NEEDS_ASSET|NEEDS_REVIEW|blocker", l, re.I)][:6]
    for o in rows:
        flags = [k for k in ("NEEDS_ASSET", "NEEDS_REVIEW") if k in json.dumps(o)]
        if flags:
            blockers.append(f"{o['id']}: {', '.join(flags)}")
    nxt = next((k for k in ORDER if S[k]["state"] not in ("DONE",)), None)
    nxt_act = ("doc.py <prj> premiere, then xmlcheck" if is_premiere else "doc.py <prj> review  (DaVinci Resolve .fcpxml)") if nxt == "premiere" else NEXT.get(nxt)
    return {"project": os.path.basename(P.root), "checked": time.strftime("%Y-%m-%d %H:%M:%S"), "parts": S,
            "blockers": blockers[:12], "next": {"part": nxt, "action": nxt_act} if nxt else None}


def gfx_quality(P, rows, v3):
    """V3.0-rc2 checks of the graphics plan: levels, routes, style frames + design QA, fonts. FAILED = a v3 film has graphics
    the gate blocks; NEEDS_REVIEW = warnings (old films: advice only, nothing is migrated)."""
    from .gfxplan import routing_mode
    from .jobs import quality
    mode = routing_mode(P)
    if not rows:
        return part("BLOCKED", "no overlays planned")
    block, warn = [], []
    if v3 and mode == "v3" and any("route" not in o for o in rows):
        warn.append("overlays.json made before rc2 (rows without a level/route): run doc.py <prj> overlays")
    for o in rows:
        try:
            _, b, w = quality(P, o["id"], o)
        except Exception as e:                              # a row the router cannot read: say so, do not hide it
            b, w = [], [f"cannot route: {e}"]
        block += [f"{o['id']} {o['kind']}: {x}" for x in b]
        warn += [f"{o['id']} {o['kind']}: {x}" for x in w]
        st = _read(P.p("06_Graphics", "jobs", f"{o['id']}.state.json"))
        if st and "FONT_MISSING" in json.dumps(st.get("last") or {}):
            warn.append(f"{o['id']}: its last QA reported FONT_MISSING (the render did not use the chosen font)")
    sj = _read(P.p("06_Graphics", "remotion", "src", "style.json")) or {}
    if v3:
        if not sj.get("font_roles"):
            warn.append("src/style.json has no font roles (written before rc2): doc.py <prj> gfx stills rewrites it")
        else:
            from .style import gfx
            g = gfx(P, roles=True)
            warn += g.get("font_warnings") or []
            now = {k: v.get("family") for k, v in (g.get("font_roles") or {}).items()}
            was = {k: v.get("family") for k, v in sj["font_roles"].items()}
            if now != was:
                warn.append(f"font roles changed ({was} -> {now}): graphics rendered before use the old fonts")
            for k, v in sj["font_roles"].items():
                if v.get("family") in ("Jost", "Georgia", "Courier New") and "film.json" not in v.get("from", "") and "art direction" not in v.get("from", ""):
                    warn.append(f"font role {k} = {v['family']} comes from a default ({v.get('from')}), not from the art direction")
    from .gfxplan import route
    lv = {}
    for o in rows:
        r = o.get("route") or route(P, o.get("gfx", 0), o["kind"], o.get("meta"), o.get("p", {}))
        lv[r.get("level", "?")] = lv.get(r.get("level", "?"), 0) + 1
    det = f"routing {mode}; levels " + ", ".join(f"L{k} {v}" for k, v in sorted(lv.items(), key=str))
    if block:
        ids = sorted({x.split()[0] for x in block})
        return part("FAILED", f"{len(ids)} graphic(s) blocked by the quality gate ({', '.join(ids[:8])}); {det}", missing=block[:15])
    if warn and mode == "compat":                       # an old film: advice only, it is not migrated and does not stop the stages
        return part("DONE", f"film made before rc2 (compat): {len(warn)} advisory warning(s), nothing migrated; {det}", missing=warn[:15])
    if warn:
        return part("NEEDS_REVIEW", f"{len(warn)} warning(s); {det}", missing=warn[:15])
    return part("DONE", f"{det}; every L3/L4 graphic has a style frame and a design QA")


def style_state(P):
    """STALE_STYLE when src/style.json differs from what write_gfx would make now (palette, design, motion, font families...).
    Read-only: nothing is copied or written."""
    from .style import gfx
    src = P.p("06_Graphics", "remotion", "src")
    if not os.path.exists(os.path.join(src, "style.js")):
        return part("DONE", "film made before styles: its graphics keep their own constants")
    cur = _read(os.path.join(src, "style.json"))
    if cur is None:
        return part("PENDING", "no src/style.json")
    v3 = os.path.exists(os.path.join(src, "lib", "resolve.js"))
    g, req = gfx(P, roles=v3, report=True)
    if req and cur.get("status") == "pending_art_direction":
        return part("PENDING", "waiting for Art Direction tokens/fonts: " + "; ".join(req)[:120])
    g.pop("font_warnings", None)
    if not v3:
        g.pop("design", None)
        for slot in ("display", "text", "body", "editorial", "data"):
            (g.get("fonts") or {}).pop(slot, None)
    fam = lambda x: {k: (v or {}).get("family") for k, v in (x.get("fonts") or {}).items()}
    diff = sorted(k for k in set(g) | set(cur) if k != "fonts" and g.get(k) != cur.get(k))
    if fam(g) != fam(cur):
        diff.append("fonts")
    if not diff:
        return part("DONE", "src/style.json matches film.json + style")
    det = []
    for k in diff[:3]:
        a, b = cur.get(k), g.get(k)
        if isinstance(a, dict) and isinstance(b, dict):
            ks = [x for x in set(a) | set(b) if a.get(x) != b.get(x)][:4]
            det.append(f"{k}." + "/".join(f"{x} {a.get(x)}->{b.get(x)}" for x in ks))
        else:
            det.append(k)
    return part("STALE_STYLE", "src/style.json is older than its sources: " + "; ".join(det)[:160])


def _read(p):
    try:
        return json.load(open(p, encoding="utf-8")) if p and os.path.exists(p) else None
    except Exception:
        return None


def run(P, args):
    rep = collect(P)
    if "--json" in args:                           # to stdout only: nothing is written
        return print(json.dumps(rep, ensure_ascii=False, indent=1))
    if "--no-write" not in args:
        sp = os.path.join(P.renders, "status.json")
        prev = _read(sp)
        if not prev or {k: v for k, v in prev.items() if k != "checked"} != {k: v for k, v in rep.items() if k != "checked"}:
            json.dump(rep, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"status {rep['project']}")
    for k in ORDER:
        s = rep["parts"][k]
        print(f"  {k:10s} {s['state']:12s} {s['detail'][:110]}")
    for b in rep["blockers"][:5]:
        print(f"  blocker: {b[:120]}")
    if rep["next"]:
        print(f"  next: {rep['next']['part']} -> {rep['next']['action']}")
    print("  (05_Renders/status.json)")
    return rep
