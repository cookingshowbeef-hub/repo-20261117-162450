"""Documentary pipeline: one command per step, run on a project folder.

  python doc.py new "<folder name>" "<FILM TITLE>" [--script <file>] [--style <preset | style.json | brief>]
                                                       new project (from templates/); no --style = netflix-cold
  python doc.py new --intake phieu.json                new project from an answered film card (folder, title, script, style, voice)
  python doc.py intake <script> [--save phieu.json]    the film card for a script: what Claude asks before a new film (read-only)
  python doc.py intake --check phieu.json             check the art direction Claude wrote in the card; writes the preview to approve
  python doc.py voices [vi|en] [words] | check <id>    AI33 voices (ElevenLabs + Vbee), voices used before first
  python doc.py [<prj>] fonts find <name> | get "<Family>" [--slot display|body|editorial|data] | sync | check   free fonts by name (sync = fetch all 4 roles from gfx_skills.json)
  python doc.py styles                                 the edit styles in styles/ (docs/STYLES.md)
  python doc.py <project> <step> [args]

Steps, in order (see docs/QUY_TRINH.md):
  style [set <preset | file.json | brief>]  the film's style and the settings it gives; set = use it (a .json is copied to 04_Scripts_Code/style.json)
  style lock [gfx] [--note "why"]          lock the Film Direction (style.json) or, with gfx, the Art Direction (gfx_skills.json); a change after the lock needs --note
  voice [ids]        narration markdown -> voice lines + word timings           (01_Voice)
  timeline           lines on the film clock                                     (05_Renders/timeline.json)
  script             readable script with V.O. text and numbered GFX             (04_Scripts_Code/<title>_Script.md)
  overlays           overlay_spec.py -> graphics times                           (05_Renders/overlays.json, counter.json)
  gfx [ids|stills [--all]]  Remotion renders; stills = only new/changed ones + review sheet _review_N.jpg                           (06_Graphics/render/ov/*.mov)
  edit               pictures on the clock                                       (05_Renders/edit.json)
  voicetrack         narration alone, for a rough cut                            (07_Audio/voice_only.wav)
  music lib|make|get|credits  score: Suno cues via AI33 + the BGM library     (07_Audio/music/suno_*.mp3)
  audio [preview|final]  music + SFX mix                                         (07_Audio/final_mix.wav)
  render [a b]       the film, or a section                                      (05_Renders/<output>, tests/section_a_b.mp4)
  patch a b [a b]    re-render sections into the existing film (~10 min, not a full render)
  review [--rendered]  DaVinci Resolve timeline by default (05_Renders/review/timeline.fcpxml); runs premiere when film.json sets "editor": "premiere"
  resolve [--rendered] always build the DaVinci Resolve timeline (.fcpxml), even when film.json sets "editor": "premiere"
  premiere [--no-hud]  always build the Adobe Premiere Pro timeline (05_Renders/premiere/timeline.xml; optional NLE)
  notes <file.edl>   Resolve's exported markers -> 05_Renders/review/REVIEW_NOTES.md (each note mapped to shot, graphic, line)
  push               put it into the running Resolve: shots, graphics, audio on named tracks, block markers (needs the bridge)
  pull               read the comment markers straight from Resolve -> REVIEW_NOTES.md
  credits            05_Renders/CREDITS.md
  qc [film]          05_Renders/QC_REPORT.md (film = the file Resolve rendered; default: the engine render)
  status [--json]    where the film stands, part by part (DONE/PENDING/STALE/FAILED/BLOCKED/NEEDS_REVIEW) + next action
  job <id[,id2...]>  graphics job manifest JOB_<id>.json, or --design-qa PASS|FAIL --checks all=pass,... [--note "..."]
  runjob <id...> [--dry-run|--force|--preview|--draft|--workers N|--from STEP]  validate, render, verify, QA, sheet
  lines [sec|id...] [--words]                        compact 1-line-per-sentence timeline + VO + overlay occupancy (+ inline word@0.24 timings)
  pool [--where X] [--only local|stock|commons|muse] compact 1-line-per-asset visual inventory (replaces reading picks.json + manifest.json)
  sfx [lib] <q1> [/ <q2>...]                         search local SFX_Vault + project freesound in one compact call
  gfxbrief [ids...] [--blocked|--stale|--l3|--all|--json]  compact low-token directing/worker packet (collapses DONE+OPEN items by default)
  gfxpack [ids...] [--blocked|--stale|--l3] [--workers 4] [--sync]  partition graphics into conflict-free parallel subagent shards + auto-sync src/custom/index.js
  checkgfx <id...> [--draft] [--bg <file>]           fast ~3s design loop: cached bundle + 1-Chrome QA + styleframe + real B-roll composite
  reviewpack [ids...] [--pending] [--out <dir>]      1568px Claude-Vision review boards (4 cols over real V1 B-roll) + pre-audit table
  xmlcheck [file]    check the Premiere XML (paths, in/out, tracks, overlaps, gaps, rate); never edits it
  lint               check timeline + overlays + edit + media in a scratch folder, print only the problems (before build)
  build              timeline + overlays + edit (after any change to the template or the specs)
Media: nas [scan ["<dir>"...]|gaps [--handover]|list] | search [<set>...|--all] [--mini N] | pick px:1=desc[@Place] lk:id=desc [--where X ...] | fetch | commons [topics] | sheets | freesound list "q1" ["q2"...] | freesound get n1=id1...
Muse (stage 2 last fallback): muse gaps [--handover] | muse make <name> --block K.. --prompt "..." [--image f] | muse get <name> <job_id> --block K.. | muse jobs | muse add <raw.mp4> <name> --block K.. --prompt "..." | muse keep|drop <name> | muse list
<project> may be a full path or the folder name (or its number, e.g. 11) inside the projects folder (DOCPIPE_PROJECTS, default ../../04. Dự án đang Edit - Active Projects).
"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from docpipe.ctx import PROJECTS as ACTIVE, setting  # noqa: E402  (DOCPIPE_PROJECTS in ~/.docpipe/settings.env)


def find(name):
    if os.path.isdir(name):
        return name
    if not os.path.isdir(ACTIVE):
        sys.exit(f"projects root not found: {ACTIVE} (set DOCPIPE_PROJECTS in ~/.docpipe/settings.env)")
    dirs = [d for d in os.listdir(ACTIVE) if os.path.isdir(os.path.join(ACTIVE, d))]
    # exact name or number prefix ("21" -> "21. ...") wins over a substring ("21" in "(21 Phút)")
    hits = [d for d in dirs if d == name or d.startswith(name + ".") or d.startswith(name + " ")]
    if not hits:
        hits = [d for d in dirs if name.lower() in d.lower()]
    if len(hits) != 1:
        sys.exit(f"project {name!r}: {'not found' if not hits else 'ambiguous: ' + ', '.join(hits)}")
    return os.path.join(ACTIVE, hits[0])


def changed_stills(P, rem, force):
    """ids whose props or the Remotion sources changed since their still was made (stills/_hash.json)."""
    import hashlib, json
    src = hashlib.sha1()
    for d, _, fs in sorted(os.walk(os.path.join(rem, "src"))):
        for f in sorted(fs):
            src.update(f.encode()); src.update(open(os.path.join(d, f), "rb").read())
    ovs = json.load(open(P.out("overlays.json"), encoding="utf-8"))
    hp = P.p("06_Graphics", "render", "ov", "stills", "_hash.json")
    old = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) and not force else {}
    new = {o["id"]: hashlib.sha1((src.hexdigest() + o["kind"] + json.dumps(o["p"], sort_keys=True)).encode()).hexdigest() for o in ovs}
    ids = [o["id"] for o in ovs if old.get(o["id"]) != new[o["id"]]
           or not os.path.exists(P.p("06_Graphics", "render", "ov", "stills", f"{o['id']}_{o['kind']}.png"))]
    return ids, new, hp, {o["id"]: o["kind"] for o in ovs}


def review_sheet(P, ids, kinds):
    """the stills to look at, 4x4 per image at 392x220 (+20px top label bar = 1568x960, 0 Vision downscale) -> stills/_review_N.jpg"""
    import glob, cv2, numpy as np
    d = P.p("06_Graphics", "render", "ov", "stills")
    for f in glob.glob(os.path.join(glob.escape(d), "_review_*.jpg")):
        os.remove(f)
    tiles = []
    for i in ids:
        fp = os.path.join(d, f"{i}_{kinds[i]}.png")
        if not os.path.isfile(fp):
            continue
        im = cv2.imdecode(np.fromfile(fp, np.uint8), cv2.IMREAD_UNCHANGED)
        if im is None:
            continue
        if im.ndim == 2:
            im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
        elif im.shape[2] == 4:                                     # transparent graphic: show it over mid grey
            a = im[..., 3:] / 255.0
            im = (im[..., :3] * a + 96 * (1 - a)).astype(np.uint8)
        im = cv2.resize(im, (392, 220), interpolation=cv2.INTER_AREA)
        bar = np.full((20, 392, 3), (22, 24, 28), np.uint8)
        cv2.putText(bar, f"{i} {kinds[i]}"[:46], (6, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(np.vstack([bar, im]))
    if not tiles:
        return 0
    for k in range(0, len(tiles), 16):
        part = tiles[k:k + 16]
        part += [np.zeros_like(part[0])] * (-len(part) % 4)
        cv2.imencode(".jpg", np.vstack([np.hstack(part[r:r + 4]) for r in range(0, len(part), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tofile(
            os.path.join(d, f"_review_{k // 16 + 1}.jpg"))
    return -(-len(tiles) // 16)


def gfx(P, args):
    import json
    rem = P.p("06_Graphics", "remotion")
    from docpipe.style import write_gfx
    from docpipe.gfxplan import routing_mode
    from docpipe.gfx_engines import ENGINE_REM, remotion_env, node_bin, ensure_bundle
    try:
        from docpipe.gfxtools import sync_custom_index
        sync_custom_index(rem)
    except Exception:
        pass
    node = node_bin()
    if write_gfx(P, strict=True):                  # the film's style -> src/style.json (palette, fonts, motion); new films: Art Direction tokens or stop
        print(f"gfx: style {P.cfg.get('style') or '(none)'} -> 06_Graphics/remotion/src/style.json")
    is_v3 = routing_mode(P) == "v3"
    serve_url = None
    if is_v3 and os.path.isdir(os.path.join(rem, "src")):
        try:
            serve_url = ensure_bundle(rem)
        except Exception:
            serve_url = None
    env = remotion_env(remotion_dir=rem if is_v3 else None, serve_url=serve_url)
    env["DOC_OUT"] = P.renders
    script = os.path.join(ENGINE_REM, "render_ov.mjs") if is_v3 else "render_ov.mjs"
    if args[:1] == ["stills"]:                     # only new or changed graphics, then one review sheet of just those
        force = "--all" in args
        ids, new, hp, kinds = changed_stills(P, rem, force)
        named = [a for a in args[1:] if a != "--all"]
        if named:                                  # stills G07 G15: exactly these
            bad = [a for a in named if a not in new]
            if bad:
                sys.exit(f"gfx stills: unknown graphic id(s): {', '.join(bad)}")
            ids = [i for i in new if i in named]
        if not ids:
            return print("stills: nothing changed since the last stills (--all to redo them)")
        subprocess.run([node, script, "stills", *ids], cwd=rem, check=True, env=env, stdout=subprocess.DEVNULL)
        done = {i: new[i] for i in ids}
        old = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
        json.dump({**old, **done}, open(hp, "w", encoding="utf-8"), indent=0)
        n = review_sheet(P, ids, kinds)
        return print(f"stills: {len(ids)} new/changed of {len(new)} -> {n} review sheet(s) 06_Graphics/render/ov/stills/_review_N.jpg"
                     f" ({', '.join(ids[:12])}{' ...' if len(ids) > 12 else ''})")
    rows = P.load_out("overlays.json") or []
    valid_ids = {o["id"] for o in rows if o.get("id")}
    named = [a for a in args if re.fullmatch(r"G\d+", a)]
    bad_ids = [a for a in named if a not in valid_ids]
    if bad_ids:
        sys.exit(f"gfx: unknown graphic id(s): {', '.join(bad_ids)}")
    if is_v3:                                      # rc2 gate: no animation for a graphic that is not designed yet
        from docpipe.jobs import quality
        stop = []
        for o in rows:
            if named and o["id"] not in named:
                continue
            _, block, _ = quality(P, o["id"], o)
            stop += [f"{o['id']} {o['kind']}: {b}" for b in block]
        if stop:
            print("gfx: not rendered - these graphics are not designed yet (V3 quality gate):")
            for x in stop:
                print("  !", x)
            sys.exit("render the others by name (doc.py <prj> gfx G01 G03 ...), or design these first (style frame + job <id> --design-qa)")
    subprocess.run([node, script, *args], cwd=rem, check=True, env=dict(env, DOC_GATE="1"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["intake"]:
        from docpipe.intake import run as intake
        return intake(sys.argv[2:])
    if sys.argv[1:2] == ["fonts"]:
        from docpipe.fonts import run as fonts
        return fonts(None, sys.argv[2:])
    if sys.argv[1:2] == ["voices"]:
        from docpipe.intake import voices
        return voices(None, sys.argv[2:])
    if len(sys.argv) < 3 and sys.argv[1:] != ["styles"]:
        sys.exit(__doc__)
    if sys.argv[1] == "styles":
        from docpipe.style import list_styles
        return list_styles()
    if sys.argv[1] == "new":
        from docpipe.newproject import create
        return create(ACTIVE, *sys.argv[2:])
    from docpipe.ctx import Project
    from docpipe import voice, timeline, overlays, edit, audio, render, qc, media, resolve, music, premiere, style
    P = Project(find(sys.argv[1]))
    step, args = sys.argv[2], sys.argv[3:]
    steps = {"voice": voice.run, "voicetrack": voice.track, "timeline": timeline.run, "script": timeline.script, "overlays": overlays.run,
             "gfx": gfx, "edit": edit.run, "music": music.run, "audio": audio.run, "render": render.run, "patch": render.patch, "credits": qc.credits, "qc": qc.qc,
             "search": media.search, "pick": media.pick, "fetch": media.fetch, "commons": media.commons, "sheets": media.sheets,
             "nas": lambda P, a: __import__("docpipe.nas", fromlist=["run"]).run(P, a),
             "sfx": audio.sfx_lib,
             "freesound": media.freesound, "muse": lambda P, a: __import__("docpipe.muse", fromlist=["run"]).run(P, a), "review": premiere.premiere if P.cfg.get("editor") == "premiere" else resolve.review, "resolve": resolve.review, "premiere": premiere.premiere, "notes": resolve.notes, "push": resolve.push, "pull": resolve.pull, "style": style.run,
             "fonts": lambda P, a: __import__("docpipe.fonts", fromlist=["run"]).run(P, a)}
    if step in ("status", "job", "runjob", "xmlcheck"):
        from docpipe import status as st, jobs, xmlcheck
        return {"status": st.run, "job": jobs.make, "runjob": jobs.run, "xmlcheck": xmlcheck.run}[step](P, args)
    if step in ("gfxbrief", "gfxpack", "checkgfx", "reviewpack", "lines", "pool"):
        from docpipe import gfxtools
        return {"gfxbrief": gfxtools.gfxbrief, "gfxpack": gfxtools.gfxpack, "checkgfx": gfxtools.checkgfx,
                "reviewpack": gfxtools.reviewpack, "lines": gfxtools.lines_cmd, "pool": gfxtools.pool_cmd}[step](P, args)
    if step == "lint":
        from docpipe import lint
        return lint.run(P, args)
    if step == "build":
        for f in (timeline.run, overlays.run, edit.run):
            f(P, [])
        return
    if step not in steps:
        sys.exit(f"unknown step {step!r}\n" + __doc__)
    steps[step](P, args)


if __name__ == "__main__":
    main()
