"""Premiere timeline check (FCP7 XML from `doc.py <prj> premiere`). Read-only: never edits the XML.

  doc.py <prj> xmlcheck [file.xml] [--json]      default: the newest 05_Renders/premiere/timeline*.xml

ERROR   breaks the import or the cut: XML does not parse, a media file is missing, in >= out, a clip runs past its media, two clips overlap on one track, a clip at another frame rate, a file id used but never defined.
        A clip past the sequence end that the plan (overlays.json) does not place there is an UNPLANNED overflow (ERROR).
WARNING probably wrong: a clip past the sequence end that matches the plan but is not marked "overflow": "intended" in its
        overlays.json row, or that cannot be compared with a plan (UNDETERMINED); a gap in the picture track V1 (black frames), clip length != in/out span without a Time Remap,
        a graphic that has a newer .vN beside it.
INFO    by design: an overflow the overlay row marks "overflow": "intended"; gaps on graphics / text / audio tracks (they only hold what the cut needs), Time Remap clips, counts.
A clean check means the XML is consistent; it does not prove Premiere imports it (only an import in Premiere shows that).
"""
import glob, json, os, re, sys, urllib.parse
import xml.etree.ElementTree as ET


def local_path(url):
    if not url:
        return None
    u = urllib.parse.unquote(url)
    if os.name == "nt" and re.match(r"^file://(localhost)?//[^/]", u):
        raw = re.sub(r"^file://(localhost)?//", "", u)
        if not re.match(r"^[A-Za-z]:", raw):
            return "\\\\" + raw.replace("/", "\\")
    u = re.sub(r"^file://(localhost)?/*", "", u)
    return u.replace("/", os.sep) if re.match(r"^[A-Za-z]:", u) else "/" + u


def overflow(name, cn, st, en, sdur, tb, plan):
    """a clip ending after the sequence: (level, message). INTENDED (the overlay row says "overflow": "intended") -> INFO;
    UNPLANNED (not in the plan, or the XML differs from it) -> ERROR; UNDETERMINED (matches a plan that does not say, or no
    plan to compare with) -> WARNING."""
    past = f"{name} {cn}: ends at {en}, {en - sdur} frames ({(en - sdur) / (tb or 30):.2f} s) after the sequence end {sdur}"
    gid = (cn or "").split(" ")[0]
    rows = (plan or {}).get("rows")
    if rows is None or not re.match(r"^[A-Z]+\d+$", gid):
        return "WARNING", f"UNDETERMINED overflow: {past} (no plan row to compare with)"
    row = rows.get(gid)
    if not row or "end" not in row:
        return "ERROR", f"UNPLANNED overflow: {past}; {gid} is not in overlays.json"
    pe = round(row["end"] * tb)
    if abs(pe - en) > 1:
        return "ERROR", f"UNPLANNED overflow: {past}; overlays.json ends {gid} at frame {pe}"
    if str(row.get("overflow") or row.get("p", {}).get("overflow") or "").lower() == "intended":
        return "INFO", f"INTENDED overflow: {past} (overlays.json {gid} overflow: intended)"
    return "WARNING", (f"UNDETERMINED overflow: {past}; the plan puts {gid} there (overlays.json end {row['end']} s, film end "
                       f"{(plan or {}).get('end')} s) without saying it is meant: mark the row overflow: intended or shorten it")


def check(path, plan=None):
    rep = {"file": path, "ERROR": [], "WARNING": [], "INFO": []}
    add = lambda lvl, msg: rep[lvl].append(msg)
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        add("ERROR", f"XML does not parse: {e}")
        return rep
    seq = root.find(".//sequence")
    if seq is None:
        add("ERROR", "no <sequence>")
        return rep
    tb = int(seq.findtext("rate/timebase") or 0)
    sdur = int(seq.findtext("duration") or 0)
    rep["sequence"] = {"name": seq.findtext("name"), "timebase": tb, "duration_frames": sdur}
    files = {}
    for f in root.iter("file"):
        fid, url = f.get("id"), f.findtext("pathurl")
        if url is not None:
            files[fid] = {"path": local_path(url), "rate": f.findtext("rate/timebase"), "dur": f.findtext("duration")}
    missing = sorted({v["path"] for v in files.values() if v["path"] and not os.path.exists(v["path"])})
    for m in missing:
        add("ERROR", f"missing media: {m}")
    counts = {}
    seen_gfx = set()
    for kind in ("video", "audio"):
        for ti, tr in enumerate(seq.findall(f"media/{kind}/track"), 1):
            name = f"{'V' if kind == 'video' else 'A'}{ti}"
            items = [c for c in tr if c.tag in ("clipitem", "generatoritem")]
            counts[name] = len(items)
            spans = []
            for c in items:
                cn = c.findtext("name") or c.get("id")
                if kind == "video" and name != "V1":
                    mg = re.match(r"^(G\d+)\b", cn or "")
                    if mg:
                        seen_gfx.add(mg.group(1))
                st, en = int(c.findtext("start") or -1), int(c.findtext("end") or -1)
                i, o = int(c.findtext("in") or 0), int(c.findtext("out") or 0)
                d = c.findtext("duration")
                remap = any((e.findtext("effectid") or "") == "timeremap" for e in c.iter("effect"))
                r = c.findtext("rate/timebase")
                if st < 0 or en < 0:
                    continue                          # -1: a transition decides it (none written by the engine)
                if en <= st:
                    add("ERROR", f"{name} {cn}: end {en} <= start {st}")
                if c.tag == "clipitem" and o <= i:
                    add("ERROR", f"{name} {cn}: out {o} <= in {i}")
                if c.tag == "clipitem" and (en - st) != (o - i):
                    add("INFO" if remap else "WARNING", f"{name} {cn}: length {en - st} != in/out span {o - i}" + (" (Time Remap)" if remap else ""))
                if d and c.tag == "clipitem" and o > int(d) + 1:
                    add("ERROR", f"{name} {cn}: out {o} past the media length {d}")
                if sdur and en > sdur:
                    add(*overflow(name, cn, st, en, sdur, tb, plan))
                if r and tb and int(r) != tb:
                    add("ERROR", f"{name} {cn}: timebase {r} != sequence {tb}")
                fe = c.find("file")
                if fe is not None and fe.get("id") not in files:
                    add("ERROR", f"{name} {cn}: file id {fe.get('id')} is never defined with a pathurl")
                elif fe is not None and kind == "video" and name != "V1":
                    p = files[fe.get("id")]["path"] or ""
                    m = re.match(r"(G\d+_[\w-]+?)(?:\.v(\d+))?\.mov$", os.path.basename(p))
                    if m and os.path.isdir(os.path.dirname(p)) and os.path.exists(p):
                        p_mt = os.path.getmtime(p)
                        newer_vs = [int(x.group(1)) for f in os.listdir(os.path.dirname(p))
                                    for x in [re.match(re.escape(m.group(1)) + r"\.v(\d+)\.mov$", f)]
                                    if x and int(x.group(1)) > int(m.group(2) or 1)
                                    and os.path.getmtime(os.path.join(os.path.dirname(p), f)) > p_mt + 1]
                        if newer_vs:
                            add("WARNING", f"{name} {cn}: uses {os.path.basename(p)}, a newer .v{max(newer_vs)} exists")
                    gid = (re.match(r"(G\d+)_", os.path.basename(p)) or [None, None])[1]
                    want = ((plan or {}).get("selected") or {}).get(gid)
                    if want:
                        same_f = False
                        try:
                            wpath = want[0] if os.path.isabs(want[0]) else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(p))), want[0])
                            if os.path.exists(p) and os.path.exists(wpath):
                                same_f = os.path.samefile(p, wpath)
                        except OSError:
                            same_f = False
                        if not same_f and os.path.normcase(os.path.basename(p)) != os.path.normcase(os.path.basename(want[0])):
                            add("WARNING", f"{name} {cn}: OUTPUT_VERSION uses {os.path.basename(p)}, the chosen output is "
                                           f"{os.path.basename(want[0])} ({want[1]}): rebuild the timeline (doc.py <prj> premiere)")
                spans.append((st, en, cn))
            spans.sort()
            for (a0, a1, an), (b0, b1, bn) in zip(spans, spans[1:]):
                if b0 < a1:
                    add("ERROR", f"{name}: {an} [{a0}-{a1}] overlaps {bn} [{b0}-{b1}]")
                elif b0 > a1:
                    gap = b0 - a1
                    if name == "V1" and gap > 1:
                        add("WARNING", f"V1: gap of {gap} frames ({gap / (tb or 30):.2f} s) between {an} and {bn} (black)")
            if name == "V1" and spans and spans[0][0] > 0:
                add("WARNING", f"V1: starts at frame {spans[0][0]}, not 0")
            if name != "V1" and spans:
                gaps = sum(1 for (a0, a1, _), (b0, _, _) in zip(spans, spans[1:]) if b0 > a1)
                if gaps:
                    add("INFO", f"{name}: {gaps} gaps (graphics/text/audio tracks hold only what the cut needs)")
    if (plan or {}).get("rows"):
        for gid, row in plan["rows"].items():
            if gid not in seen_gfx:
                add("ERROR", f"missing graphic on timeline: {gid} ({row.get('kind', '')}) is in overlays.json but not on V4")
    rep["tracks"] = counts
    rep["media_files"] = len(files)
    add("INFO", f"{len(files)} media files, tracks " + ", ".join(f"{k}:{v}" for k, v in counts.items()))
    return rep


def selected_outputs(P, rows):
    """{graphic id: (file, why)} of the render chosen for the timeline: approvals.json "graphics" (the person's pick), else the
    job runner's result.json output, else the newest render (what doc.py premiere / review put in)."""
    from .resolve import ov_file
    ap = ((json.load(open(P.out("approvals.json"), encoding="utf-8")) if os.path.exists(P.out("approvals.json")) else {})
          .get("graphics") or {})
    ovd = P.p("06_Graphics", "render", "ov")
    out = {}
    for o in rows:
        pick = (ap.get(o["id"]) or {}).get("file")
        if pick:
            out[o["id"]] = (pick, "approvals.json")
            continue
        res = P.p("06_Graphics", "jobs", f"{o['id']}.result.json")
        try:
            f = (json.load(open(res, encoding="utf-8")).get("output") or "") if os.path.exists(res) else ""
        except ValueError:
            f = ""
        if f and os.path.exists(P.p(f)) and os.path.getmtime(P.p(f)) >= os.path.getmtime(ov_file(ovd, o)) - 1:
            out[o["id"]] = (f, "job result.json")
        elif os.path.exists(ov_file(ovd, o)):
            out[o["id"]] = (ov_file(ovd, o), "newest render")
    return out


def run(P, args):
    js = "--json" in args
    args = [a for a in args if a != "--json"]
    if args:
        path = args[0] if os.path.isabs(args[0]) else P.p(args[0]) if os.path.exists(P.p(args[0])) else args[0]
    else:
        xs = glob.glob(os.path.join(glob.escape(P.renders), "premiere", "timeline*.xml"))
        num = lambda f: int((re.search(r"_v(\d+)\.xml$", f) or [0, 1])[1])
        path = max(xs, key=num) if xs else sys.exit("no 05_Renders/premiere/timeline*.xml: run doc.py <prj> premiere")
    plan = None
    try:                                               # the graphics plan, to tell a planned overflow from a stray one
        rows = P.load_out("overlays.json")
        plan = {"rows": {o["id"]: o for o in rows}, "end": P.timeline().get("end"), "selected": selected_outputs(P, rows)}
    except (OSError, ValueError, KeyError):
        pass
    rep = check(path, plan)
    rep["note"] = "XML consistency only; a successful Premiere import is not verified here"
    if js:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        print(f"xmlcheck {os.path.basename(path)}: {len(rep['ERROR'])} ERROR, {len(rep['WARNING'])} WARNING, {len(rep['INFO'])} INFO")
        for lvl in ("ERROR", "WARNING"):
            for m in rep[lvl][:12]:
                print(f"  {lvl}: {m}")
            if len(rep[lvl]) > 12:
                print(f"  ... {len(rep[lvl]) - 12} more {lvl} (--json for all)")
        print("  " + rep["note"])
    if rep["ERROR"]:
        sys.exit(1)
    return rep
