"""The film as a ready-built Adobe Premiere Pro timeline (FCP7 XML / xmeml, which Premiere imports natively), the same cut
as the Resolve review timeline: every element in place from its source file, nothing rendered but the HUD.

  doc.py <prj> premiere [--force] [--no-hud]   -> 05_Renders/premiere/timeline.xml + its media
  (film.json "editor": "premiere" also makes `review` do this)

In Premiere: File > Import... > timeline.xml (it comes in as a bin with the sequence). Then the grade, once:
File > New > Adjustment Layer, drop it on V2 over the whole film, Lumetri Color > Creative > Look: docpipe_<TITLE>_grade.

Tracks (film clock, film.json render.fps: 29.97 = NTSC 30000/1001 for films since 03/12/2026, 4K 3840x2160; older films 30 fps 1080p)
  V1  every shot from its source, named "S131 px:6831205": stock clips at the renderer's in-point and speed (Time Remap),
      scaled to cover the frame; photos with the renderer's camera move as Scale/Center keyframes; plates as solid frames
  V2  empty: for the adjustment layer with the grade LUT (it grades the shots below, not the graphics above)
  V3  the vignette, V4 the Remotion graphics (ProRes 4444 with alpha), V5 the HUD (film.json "hud")
  A1  the voice lines; A2+ the music cues, then the sound effects, each baked with the mix's level, fades and ducking
  markers  one per V.O. block with its narration; subtitles: narration.srt (File > Import)
"""
import glob, json, os, re, shutil, sys
from urllib.parse import quote

import numpy as np, cv2

from .resolve import (escape as _escape, fr, safe_name, src_info, clip_timing, shot_speed, photo_views, hud_clip, srt, grade_lut, lut_slug,
                      vignette_png, bake_audio, duration_s)

LUT_DIR = os.path.join(os.environ.get("APPDATA", ""), "Adobe", "Common", "LUTs", "Creative")


def escape(x):
    """XML-escape, and drop control characters (they make Premiere's XML reader fail)."""
    return _escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", str(x)))


def pathurl(path):
    """file:// URL for <pathurl>. '&' stays literal (XML-escaped to &amp;): Premiere drops a
    %26-encoded '&' and then can't find "Tiryns & Mycenae ..." (film 05, user-tested 02/12/2026)."""
    return escape("file://localhost/" + quote(os.path.abspath(path).replace("\\", "/"), safe="/&"))


def rate(num, den=1):
    """xmeml <rate>: 29.97 is timebase 30 + ntsc TRUE (num/den = 30000/1001, or the film clock 30000/1001 as a float)."""
    tb = round(num / den)
    ntsc = den == 1001 or abs(num / den - tb) > 1e-3
    return f"<rate><timebase>{tb}</timebase><ntsc>{'TRUE' if ntsc else 'FALSE'}</ntsc></rate>"


def premiere(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    from .render import Renderer
    R = Renderer(P)
    FPS, W, H = R.FPS, R.W, R.H
    D = P.out("premiere")
    os.makedirs(D, exist_ok=True)
    force, no_hud = "--force" in args, "--no-hud" in args
    # native: every clip, voice line and music/SFX file is referenced at its own path and name (no ASCII links, no baked
    # audio copies); the mix's level, fades and ducking become Audio Levels keyframes. film.json "premiere": {"native": true};
    # voice lines from the user's own files: "voice": {"sources": {"c0_01": "<original .wav>", ...}}, or a part of one long
    # file: "c1_02": {"file": "<original .mp3>", "start": 18.5, "end": 36.2} (film 07)
    native = bool((P.cfg.get("premiere") or {}).get("native")) or "--native" in args
    end = fr(R.TL["end"], FPS)
    A = P.cfg["audio"]
    SEQ = rate(FPS)

    hudp = os.path.join(D, "hud.mov")
    if P.cfg.get("hud") and not no_hud and (force or not os.path.exists(hudp) or not os.path.exists(hudp + ".json")
                                             or os.path.getmtime(hudp) < os.path.getmtime(P.out("counter.json"))):
        print("rendering the HUD track…", flush=True)
        hud_clip(P, R, hudp)
    srt(R.TL, os.path.join(D, "narration.srt"))
    lut = os.path.join(D, "grade.cube")
    grade_lut(P, lut)
    vig = os.path.join(D, "vignette.png")
    try:
        vignette_png(P, vig, W, H)
    except PermissionError:                                  # open in Premiere: keep the file already there
        if not os.path.exists(vig):
            raise
        print("   vignette.png is in use (Premiere open?) - kept the existing one")

    files, ids, fnames = {}, [0], {}

    def nid():
        ids[0] += 1
        return ids[0]

    def file_el(path, kind, w=None, h=None, num=FPS, den=1, frames=None):
        """the <file> of a clipitem: full the first time a file is used, a reference after that."""
        if path in files:
            return f'<file id="{files[path]}"/>'
        fid = files[path] = f"file-{len(files) + 1}"
        real = path if native else safe_name(path, D)
        fnames[fid] = os.path.basename(real)
        media = ""
        if kind in ("video", "still"):
            media += (f"<video><samplecharacteristics>{rate(num, den)}<width>{w}</width><height>{h}</height>"
                      f"<pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></video>")
        if kind == "audio":
            media += "<audio><samplecharacteristics><depth>24</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount></audio>"
        return (f'<file id="{fid}"><name>{escape(os.path.basename(real))}</name><pathurl>{pathurl(real)}</pathurl>{rate(num, den)}'
                f"<duration>{frames}</duration><timecode>{rate(num, den)}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>"
                f"<media>{media}</media></file>")

    def motion(scale, cx=0.0, cy=0.0, keys=None):
        """Basic Motion: Scale in % of the source's own size (Premiere does not fit on import), Center as a fraction of the
        frame from its middle (x right, y down). keys: [(frame in clip, scale, cx, cy)]."""
        if keys:
            sk = "".join(f"<keyframe><when>{t}</when><value>{s:.3f}</value></keyframe>" for t, s, _, _ in keys)
            ck = "".join(f"<keyframe><when>{t}</when><value><horiz>{x:.5f}</horiz><vert>{y:.5f}</vert></value></keyframe>" for t, _, x, y in keys)
            sv = f"<value>{keys[0][1]:.3f}</value>{sk}"
            cv = f"<value><horiz>{keys[0][2]:.5f}</horiz><vert>{keys[0][3]:.5f}</vert></value>{ck}"
        else:
            sv, cv = f"<value>{scale:.3f}</value>", f"<value><horiz>{cx:.5f}</horiz><vert>{cy:.5f}</vert></value>"
        return ("<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory>"
                "<effecttype>motion</effecttype><mediatype>video</mediatype>"
                f"<parameter authoringApp=\"PremierePro\"><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax>{sv}</parameter>"
                f"<parameter authoringApp=\"PremierePro\"><parameterid>center</parameterid><name>Center</name>{cv}</parameter>"
                "</effect></filter>")

    def speed_filter(pct):
        return ("<filter><effect><name>Time Remap</name><effectid>timeremap</effectid><effectcategory>motion</effectcategory>"
                "<effecttype>motion</effecttype><mediatype>video</mediatype>"
                f"<parameter><parameterid>variablespeed</parameterid><name>variablespeed</name><valuemin>0</valuemin><valuemax>1</valuemax><value>0</value></parameter>"
                f"<parameter><parameterid>speed</parameterid><name>speed</name><valuemin>-100000</valuemin><valuemax>100000</valuemax><value>{pct:.4f}</value></parameter>"
                "<parameter><parameterid>reverse</parameterid><name>reverse</name><value>FALSE</value></parameter>"
                "<parameter><parameterid>frameblending</parameterid><name>frameblending</name><value>FALSE</value></parameter>"
                "</effect></filter>")

    def vclip(name, start, n, file_xml, cin, length, filters=""):
        if native:      # the clip on the timeline carries its source file's own name
            name = fnames.get(re.search(r'<file id="([^"]+)"', file_xml).group(1), name)
        return (f'<clipitem id="clipitem-{nid()}"><name>{escape(name)}</name><enabled>TRUE</enabled><duration>{length}</duration>{SEQ}'
                f"<start>{start}</start><end>{start + n}</end><in>{cin}</in><out>{cin + n}</out>"
                f"<alphatype>straight</alphatype>{file_xml}{filters}</clipitem>")

    tracks = {k: [] for k in ("V1", "V3", "V4", "V5")}
    # ---------------------------------------------------------------- V1 shots
    uses, slowed = {}, 0
    os.makedirs(os.path.join(D, "plates"), exist_ok=True)
    for s in R.SHOTS:
        a, b = fr(s["start"], FPS), fr(s["end"], FPS)
        n = b - a
        if n <= 0:
            continue
        kind, ref = s["src"].split(":", 1)
        name = f"{s['id']} {s['src']}"
        if kind == "plate":
            pp = os.path.join(D, "plates", f"plate_{ref}_solid.png")
            if not os.path.exists(pp):
                im = np.empty((H, W, 3), np.uint8); im[:] = [int(ref[4:6], 16), int(ref[2:4], 16), int(ref[0:2], 16)]
                cv2.imencode(".png", im)[1].tofile(pp)
            tracks["V1"].append(vclip(f"{s['id']} plate", a, n, file_el(pp, "still", W, H, frames=end), 0, end, motion(100)))
            continue
        if kind == "photo":
            path = P.p("03_Images", "commons", R.MAN[R.IDX[ref]]["file"])
        elif kind == "nasa":
            path = P.p("03_Images", "nasa", ref)
        elif kind == "file":
            path = P.p(ref)
        elif kind == "lk":
            path = P.local(ref)
        else:
            path = glob.glob(P.p("02_B-Roll", {"px": "pexels", "pb": "pixabay"}[kind], f"{ref}_*.mp4"))[0]
        if path.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
            t0, speed, cdur = clip_timing(path, n, FPS, uses, shot_speed(P, s))
            si = src_info(path)
            sc = max(W / si["w"], H / si["h"]) * 100
            fx = file_el(path, "video", si["w"], si["h"], si["num"], si["den"], si["frames"])
            # in/out on the sequence clock; with Time Remap they count the remapped (slowed) media
            cin = round(t0 * FPS / speed)
            length = round(si["frames"] * si["den"] / si["num"] * FPS / speed)
            cin = min(cin, max(0, length - n))
            filt = motion(sc)
            if abs(speed - 1) > 0.001:   # slowed (short clip) or sped up (edit.speed)
                slowed += 1
                filt = speed_filter(speed * 100) + filt
            tracks["V1"].append(vclip(name, a, n, fx, cin, length, filt))
            continue
        im = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_2)
        ih, iw = im.shape[0] * 2, im.shape[1] * 2
        move = s["treatment"] if kind == "photo" else (s["treatment"] or "in")
        va, vb, cw0, ch0 = photo_views(iw, ih, W, H, move, s.get("focus"), R.SHOTS.index(s))
        cover = max(W / iw, H / ih)
        keys = []
        for j in range(5):                                          # the renderer's smoothstep ease, sampled
            u = j / 4; e = u * u * (3 - 2 * u)
            cx, cy, z = (va[q] + (vb[q] - va[q]) * e for q in range(3))
            keys.append((min(round(n * u), n - 1), cover * z * 100, (0.5 - cx) * cw0 * z / W, (0.5 - cy) * ch0 * z / H))
        tracks["V1"].append(vclip(name, a, n, file_el(path, "still", iw, ih, frames=end), 0, end, motion(0, keys=keys)))
    tracks["V1"] = shot_transitions(P, R, tracks["V1"], FPS, end, SEQ)
    # ---------------------------------------------------------------- V3 vignette, V4 graphics, V5 HUD
    tracks["V3"].append(vclip("vignette", 0, end, file_el(vig, "still", W, H, frames=end), 0, end, motion(100)))
    for o in R.OVS:
        f = os.path.join(R.OVD, f"{o['id']}_{o['kind']}.mov")
        if not os.path.exists(f):
            print("  ! missing graphic", f); continue
        a, n = fr(o["start"], FPS), fr(o["p"]["dur"], FPS)
        si = src_info(f)
        length = max(n, round(si["frames"] * si["den"] / si["num"] * FPS))
        label = o["p"].get("text") or o["p"].get("title") or o["p"].get("big") or o["p"].get("head") or ""
        tracks["V4"].append(vclip(f"{o['id']} {o['kind']}" + (f" · {label}" if label else ""), a, n,
                                  file_el(f, "video", si["w"], si["h"], si["num"], si["den"], si["frames"]), 0, length,
                                  motion(min(W / si["w"], H / si["h"]) * 100)))
    if os.path.exists(hudp) and P.cfg.get("hud") and not no_hud:
        hp = json.load(open(hudp + ".json")) if os.path.exists(hudp + ".json") else dict(k=1, cx=W / 2, cy=H / 2)
        si = src_info(hudp)
        tracks["V5"].append(vclip("HUD", 0, end, file_el(hudp, "video", si["w"], si["h"], si["num"], si["den"], si["frames"]), 0,
                                  max(end, si["frames"]), motion(100, (hp["cx"] - W / 2) / W, (hp["cy"] - H / 2) / H)))
    # ---------------------------------------------------------------- V6+ editable text (04_Scripts_Code/text_spec.py, optional)
    ntext = 0
    for tr, items in text_tracks(P, FPS, end, nid).items():
        tracks[tr] = items
        ntext += sum(x.startswith("<generatoritem") for x in items)
    # ---------------------------------------------------------------- audio
    if native:
        import tempfile, hashlib
        tmp = os.path.join(tempfile.gettempdir(), "docpipe_levels", hashlib.md5(D.encode("utf-8")).hexdigest()[:10])
        aud = native_audio(P, R, bake_audio(P, R, D, A, out=tmp), FPS)
    else:
        aud = bake_audio(P, R, D, A)

    def levels(x):
        if not x.get("keys"):
            return ""
        k0 = x["keys"]
        kf = "".join(f"<keyframe><when>{x['in'] + t}</when><value>{v:.5f}</value></keyframe>" for t, v in k0) if len(k0) > 1 else ""
        return ("<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><effectcategory>audiolevels</effectcategory>"
                "<effecttype>audiolevels</effecttype><mediatype>audio</mediatype><parameter authoringApp=\"PremierePro\"><parameterid>level</parameterid>"
                f"<name>Level</name><valuemin>0</valuemin><valuemax>3.98109</valuemax><value>{k0[0][1]:.5f}</value>{kf}</parameter></effect></filter>")

    def audio_tracks(mono):
        """stereo (used): one stereo clip per file on a Premiere stereo track, as Premiere itself exports. The track needs
        currentExplodedTrackIndex/totalExplodedTrackCount, or Premiere drops every audio track on import (film 12).
        mono: the classic FCP7 form, each file as a left and a right clip on a pair of tracks (kept as a fallback)."""
        atr = {}
        for x in aud:
            n = x["frames"]
            for ch in ((1, 2) if mono else (1,)):
                tr = (x["track"] - 1) * 2 + ch if mono else x["track"]
                atr.setdefault(tr, []).append(
                    f'<clipitem id="clipitem-{nid()}"{"" if mono else " premiereChannelType=" + chr(34) + "stereo" + chr(34)}>'
                    f"<name>{escape(os.path.basename(x['path']) if native else x['name'])}</name><enabled>TRUE</enabled><duration>{n}</duration>{SEQ}"
                    f"<start>{x['frame']}</start><end>{x['frame'] + n}</end><in>{x.get('in', 0)}</in><out>{x.get('in', 0) + n}</out>"
                    f"{file_el(x['path'], 'audio', frames=x.get('src_frames', n))}<sourcetrack><mediatype>audio</mediatype><trackindex>{ch}</trackindex></sourcetrack>"
                    f"{levels(x)}</clipitem>")
        attrs = ' currentExplodedTrackIndex="0" totalExplodedTrackCount="1" premiereTrackType="Stereo"' if not mono else ""
        return "".join(f'<track{attrs}>{"".join(atr.get(t, []))}<enabled>TRUE</enabled><locked>FALSE</locked>'
                       f"<outputchannelindex>{(t - 1) % 2 + 1 if mono else 1}</outputchannelindex></track>" for t in range(1, max(atr, default=1) + 1))
    json.dump(aud, open(os.path.join(D, "audio.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # ---------------------------------------------------------------- markers, LUT, the XML
    markers = []
    for bl in R.TL["blocks"]:
        text = " ".join(f"[{l['id']}] {l['text']}" for l in R.TL["lines"] if l["block"] == bl["id"])
        markers.append(f"<marker><name>{escape(bl['id'] + ' · ' + ', '.join(bl['lines']))}</name><comment>{escape(text[:900])}</comment>"
                       f"<in>{fr(bl['start'], FPS)}</in><out>-1</out></marker>")
    lname = "docpipe_" + lut_slug(P) + "_grade.cube"
    try:
        os.makedirs(LUT_DIR, exist_ok=True)
        shutil.copy2(lut, os.path.join(LUT_DIR, lname))
    except OSError as e:
        print(f"   ! could not copy the LUT into Premiere's LUT folder ({e}); browse to 05_Renders/premiere/grade.cube in Lumetri")

    vtrack = lambda items: f"<track>{''.join(items)}<enabled>TRUE</enabled><locked>FALSE</locked></track>"
    vnames = ["V1", "V2", "V3", "V4", "V5"] + sorted((k for k in tracks if k[1:].isdigit() and int(k[1:]) > 5), key=lambda k: int(k[1:]))
    video = "".join(vtrack(tracks[k]) if k in tracks else vtrack([]) for k in vnames)
    title = escape(P.cfg["title"])
    out = os.path.join(D, "timeline.xml")
    audio = audio_tracks(False)
    bins = ""
    if native:
        role = {x["path"]: {"dialogue": "Voice", "music": "Music", "effects": "SFX"}[x["role"]] for x in aud}
        proj = os.path.normcase(os.path.dirname(P.p("05_Renders")))
        cat = lambda p: role.get(p) or ("Render" if os.path.normcase(os.path.abspath(p)).startswith(proj) else "Footage")
        video, audio, bins = organise_bins(video, audio, {fid: (p, cat(p)) for p, fid in files.items()}, SEQ)
    write_xml(out, title, end, SEQ, W, H, video, audio, markers, bins)
    from .audio import lp
    missing =[f for f in files if not os.path.exists(lp(f) if native else safe_name(f, D))]
    nl = sum(x["role"] == "dialogue" for x in aud); nm = sum(x["role"] == "music" for x in aud); ns = sum(x["role"] == "effects" for x in aud)
    print(f"-> {out}: {len(tracks['V1'])} shots ({slowed} retimed), {len(tracks['V4'])} graphics, {ntext} text, {nl} voice lines, {nm} music cues, "
          f"{ns} sound effects, {len(markers)} block markers" + (f", {len(missing)} MISSING" if missing else ""))
    print(f"   Premiere: File > Import > timeline.xml. Grade: Adjustment Layer on V2 over the film, Lumetri > Creative > Look: {lname}")
    if not os.environ.get("DOC_OUT"):            # a test run elsewhere doesn't change which takes the film uses
        from . import suno_registry
        suno_registry.mark_used(P.root, [x["path"] for x in aud if x["role"] == "music"])


def native_audio(P, R, items, FPS):
    """baked items -> the same items pointing at their source files: voice lines at the user's original file (film.json
    voice.sources, in-point past the silence the engine trimmed), music and SFX at their own file and offset. The baked gain,
    fades and ducking become Audio Levels keyframes (linear, max +12 dB), one per frame where the level moves > 0.25 dB."""
    from .resolve import voice_activity
    from .audio import load
    SR, RATE = 48000, 1000
    act = voice_activity(P, R, RATE)
    srcs = (P.cfg.get("voice") or {}).get("sources") or {}
    clamped, out = 0, []
    for x in items:
        m = dict(x["mix"])
        path, cin = m["src"], round(m["off"] * FPS)
        if x["role"] == "dialogue" and x["name"] in srcs:
            # a path, or {"file", "start", "end"}: one line cut from a longer file (several lines may share it)
            s = srcs[x["name"]]
            path, t0 = (s["file"], float(s.get("start", 0))) if isinstance(s, dict) else (s, 0.0)
            y = load(path)
            y = y[int(t0 * SR):int(float(s["end"]) * SR) if isinstance(s, dict) and s.get("end") else None]
            nz = np.nonzero(np.abs(y).max(axis=1) > 10 ** (-50 / 20))[0]
            cin = int(round((t0 + (nz[0] / SR if len(nz) else 0)) * FPS))
        n = x["frames"]
        t = np.arange(n + 1) / FPS
        g = np.full(n + 1, 10 ** ((m["gain_db"] + m["g_final"]) / 20) * m["k"])
        if m["fi"] > 0:
            g *= np.clip(t / m["fi"], 0, 1)
        if m["fo"] > 0.05:
            g *= np.clip((n / FPS - t) / m["fo"], 0, 1)
        if m["duck_db"]:
            g *= 10 ** (-m["duck_db"] * np.interp((m["t_in"] + t) * RATE, np.arange(len(act)), act) / 20)
        clamped += int((g > 3.98109).any())
        g = np.minimum(g, 3.98109)
        db = 20 * np.log10(np.maximum(g, 1e-5))
        keys, last = [(0, g[0])], db[0]
        for i in range(1, n + 1):
            if abs(db[i] - last) > 0.25 or i == n or (g[i] < 1e-4) != (g[i - 1] < 1e-4):
                keys.append((i, g[i])); last = db[i]
        if max(db) - min(db) < 0.1:
            keys = [(0, g[0])]
        L = duration_s(path)
        out.append(dict(x, path=path, keys=[(a, float(v)) for a, v in keys], src_frames=int(L * FPS)))
        out[-1]["in"] = cin
    if clamped:
        print(f"   ! {clamped} audio clip(s) wanted more than +12 dB: Premiere's clip level stops there")
    return out


TEXT_STYLES = {   # Premiere "Text" generator: size in px, origin (x, y) as a share of the frame from the centre, y down; font: text_font()
    "title":    dict(size=110, origin=(0, -0.04)),
    "subtitle": dict(size=44, origin=(0, 0.08)),
    "chapter":  dict(size=84, origin=(0, -0.03)),
    "chapter_sub": dict(size=38, origin=(0, 0.07)),
    "fact":     dict(size=46, origin=(0, 0.36)),
}


def text_font(P):
    """the font of the Premiere text: gfx.premiere_font, else the style's serif family (as the Remotion graphics use it).
    Premiere only sees fonts installed in Windows, so a family that is not installed falls back to Georgia, with a note
    naming the style's font file to install (right-click > Install) if that look is wanted in Premiere."""
    from .style import gfx, installed
    g = gfx(P)
    serif = (g.get("fonts") or {}).get("serif") or {}
    fam = g.get("premiere_font") or serif.get("family") or "Georgia"
    if installed(fam):
        return fam
    files = [x["file"] for x in serif.get("files") or []] if not g.get("premiere_font") else []
    print(f"  ! Premiere text: font {fam} (style {P.cfg.get('style') or '-'}) is not installed in Windows, using Georgia"
          + (f"; to use {fam}, install " + ", ".join(f"06_Graphics/remotion/public/{f}" for f in files) + " and run premiere again" if files else ""))
    return "Georgia"


def text_tracks(P, FPS, end, nid):
    """04_Scripts_Code/text_spec.py TEXT = [(t_in, t_out, text, style)] with times from docpipe.cues (S_, E_, word, END)
    -> {"V6": [...], "V7": [...]}: editable Premiere Text generators with a cross dissolve in and out (Premiere ignores
    keyframes on generators, so no motion). Overlapping items go to the next track up; style = a TEXT_STYLES key or a dict."""
    from . import cues
    if not os.path.exists(os.path.join(P.code, "text_spec.py")):
        return {}
    cues.bind(P)
    spec = P.spec("text_spec")
    SEQ, D = rate(FPS), round(0.5 * FPS)
    lanes, out = [], {}
    font = text_font(P)
    for t_in, t_out, text, style in sorted(spec.TEXT, key=lambda x: x[0]):
        st = dict(TEXT_STYLES["fact"], font=font)
        st.update(TEXT_STYLES[style] if isinstance(style, str) else style)     # a dict style may name its own "font"
        st["size"] = round(st["size"] * P.cfg["render"]["height"] / 1080)     # sizes are for 1080p; 4K doubles them
        a, b = max(0, fr(t_in, FPS)), min(end, fr(t_out, FPS))
        if b - a < 2 * D:
            print(f"  ! text too short, skipped: {text!r}"); continue
        lane = next((i for i, e in enumerate(lanes) if e <= a), None)
        if lane is None:
            lanes.append(0); lane = len(lanes) - 1
        lanes[lane] = b
        n, (ox, oy) = b - a, st["origin"]
        dis = lambda s0, s1, al: (f"<transitionitem>{SEQ}<start>{s0}</start><end>{s1}</end><alignment>{al}</alignment><effect><name>Cross Dissolve</name>"
                                  "<effectid>Cross Dissolve</effectid><effectcategory>Dissolve</effectcategory><effecttype>transition</effecttype>"
                                  "<mediatype>video</mediatype><wipecode>0</wipecode><wipeaccuracy>100</wipeaccuracy><startratio>0</startratio>"
                                  "<endratio>1</endratio><reverse>FALSE</reverse></effect></transitionitem>")
        par = lambda pid, name, val: f"<parameter><parameterid>{pid}</parameterid><name>{name}</name><value>{val}</value></parameter>"
        g = (f'<generatoritem id="generator-{nid()}"><name>{escape(text[:60])}</name><duration>{n}</duration>{SEQ}<start>{a}</start><end>{b}</end>'
             f"<in>0</in><out>{n}</out><enabled>TRUE</enabled><anamorphic>FALSE</anamorphic><alphatype>black</alphatype>"
             "<effect><name>Text</name><effectid>Text</effectid><effectcategory>Text</effectcategory><effecttype>generator</effecttype><mediatype>video</mediatype>"
             + par("str", "Text", escape(text)) + par("fontname", "Font", st["font"]) + par("fontsize", "Size", st["size"])
             + par("fontstyle", "Style", 1) + par("fontalign", "Alignment", 2)
             + par("fontcolor", "Font Color", "<alpha>255</alpha><red>255</red><green>255</green><blue>255</blue>")
             + par("origin", "Origin", f"<horiz>{ox}</horiz><vert>{oy}</vert>") + "</effect></generatoritem>")
        out.setdefault(f"V{6 + lane}", []).extend([dis(a, a + D, "start"), g, dis(b - D, b, "end")])
    return out


TRANSITIONS = {"dissolve": ("Cross Dissolve", "Dissolve"), "black": ("Dip to Black", "Dissolve")}


def transition_xml(SEQ, s0, s1, align, kind):
    name, cat = TRANSITIONS[kind]
    return (f"<transitionitem>{SEQ}<start>{s0}</start><end>{s1}</end><alignment>{align}</alignment><effect><name>{name}</name>"
            f"<effectid>{name}</effectid><effectcategory>{cat}</effectcategory><effecttype>transition</effecttype>"
            "<mediatype>video</mediatype><wipecode>0</wipecode><wipeaccuracy>100</wipeaccuracy><startratio>0</startratio>"
            "<endratio>1</endratio><reverse>FALSE</reverse></effect></transitionitem>")


def _handle(x, h, before):
    """make a clipitem have >= h frames of media before its <in> (before=True) or after its <out>; slides in/out together
    (the shot's place on the timeline stays). Returns (xml, handle frames available)."""
    g = lambda n: int(re.search(rf"<{n}>(-?\d+)</{n}>", x).group(1))
    cin, cout, length = g("in"), g("out"), g("duration")
    d = (h - cin) if before else -(h - (length - cout))
    if before and d > 0:
        d = min(d, length - cout)
    elif not before and d < 0:
        d = max(d, -cin)
    else:
        d = 0
    if d:
        x = re.sub(r"<in>-?\d+</in>", f"<in>{cin + d}</in>", x, count=1)
        x = re.sub(r"<out>-?\d+</out>", f"<out>{cout + d}</out>", x, count=1)
        x = re.sub(r"<when>(-?\d+)</when>", lambda m: f"<when>{int(m.group(1)) + d}</when>", x)   # photo moves ride along
        cin, cout = cin + d, cout + d
    return x, (cin if before else length - cout)


def shot_transitions(P, R, items, FPS, end, SEQ):
    """V1 transitions from film.json "premiere": {"transitions": [{"at": <where>, "type": "dissolve" | "black", "len": s}]}.
    at: a line id ("c0_02": the V1 cut nearest that line's first word), seconds on the film clock (the nearest cut),
    "start" (fade up from black on the first shot) or "end" (fade out to black on the last shot). Every other cut stays a cut.
    Premiere names: Cross Dissolve, Dip to Black (centred on the cut; the clips need ~len/2 of media past the cut)."""
    spec = (P.cfg.get("premiere") or {}).get("transitions") or []
    if not spec or not items:
        return items
    pos = lambda x: (int(re.search(r"<start>(\d+)</start>", x).group(1)), int(re.search(r"<end>(\d+)</end>", x).group(1)))
    se = [pos(x) for x in items]
    cuts = [k for k in range(1, len(items)) if se[k][0] == se[k - 1][1]]      # index of the clip that starts at a cut
    lines = {l["id"]: l for l in R.TL["lines"]}
    before, after, used = {}, {}, set()
    for t in spec:
        kind, L = t.get("type", "dissolve"), max(2, fr(t.get("len", 1.0), FPS))
        if kind not in TRANSITIONS:
            raise SystemExit(f"premiere.transitions: unknown type {kind!r} (use {', '.join(TRANSITIONS)})")
        at = t["at"]
        if at == "start":
            before[0] = transition_xml(SEQ, se[0][0], se[0][0] + L, "start", kind); continue
        if at == "end":
            after[len(items) - 1] = transition_xml(SEQ, se[-1][1] - L, se[-1][1], "end", kind); continue
        sec = lines[at]["start"] if isinstance(at, str) else float(at)
        if not cuts:
            continue
        k = min(cuts, key=lambda k: abs(se[k][0] - sec * FPS))
        if k in used:
            print(f"  ! transition at {at!r}: cut already has one, skipped"); continue
        used.add(k)
        c, h = se[k][0], L // 2
        h = min(h, (se[k - 1][1] - se[k - 1][0]) // 2, (se[k][1] - se[k][0]) // 2)
        # handles: media before the incoming clip's in and after the outgoing clip's out; slide the in/out if short
        items[k], hb = _handle(items[k], h, before=True)
        items[k - 1], ha = _handle(items[k - 1], h, before=False)
        h = min(h, ha, hb)
        before[k] = transition_xml(SEQ, c - h, c + h, "center", kind)
        # FCP7 xmeml: a clip edge that meets a transition is written as -1 (Premiere exports it this way; real frame
        # numbers there made Premiere 2025 build a "damaged" project, film 05)
        items[k - 1] = re.sub(r"<end>\d+</end>", "<end>-1</end>", items[k - 1], count=1)
        items[k] = re.sub(r"<start>\d+</start>", "<start>-1</start>", items[k], count=1)
        print(f"  transition {kind} {2 * h / FPS:.2f}s at {c / FPS:.2f}s ({at})")
    out = []
    for k, x in enumerate(items):
        if k in before:
            out.append(before[k])
        out.append(x)
        if k in after:
            out.append(after[k])
    return out


BIN_ORDER = ["Voice", "Music", "SFX", "Footage", "Render"]


def organise_bins(video, audio, fmap, SEQ):
    """Project bins (native mode): every source file becomes a master clip in its bin — Voice, Music, SFX, Footage (the
    clips picked from the user's library) and Render (what the engine rendered: graphics, vignette, plates). The full <file> moves into its master clip; the sequence keeps references + masterclipid.
    fmap: {file id: (path, "Bin" or "Bin/Sub")}. Returns (video, audio, bins xml)."""
    full = {}

    def take(m):
        full.setdefault(m.group(1), m.group(0))
        return f'<file id="{m.group(1)}"/>'
    pat = re.compile(r'<file id="(file-\d+)">.*?</file>', re.S)
    video, audio = pat.sub(take, video), pat.sub(take, audio)
    mid = lambda fid: "masterclip-" + fid.split("-")[1]
    link = re.compile(r'(<clipitem id="[^"]+"[^>]*>)((?:(?!<clipitem ).)*?<file id="(file-\d+)")', re.S)
    video = link.sub(lambda m: f"{m.group(1)}<masterclipid>{mid(m.group(3))}</masterclipid>{m.group(2)}", video)
    audio = link.sub(lambda m: f"{m.group(1)}<masterclipid>{mid(m.group(3))}</masterclipid>{m.group(2)}", audio)
    tree = {}
    for fid, (path, b) in sorted(fmap.items(), key=lambda kv: os.path.basename(kv[1][0]).lower()):
        if fid not in full:
            continue
        f = full[fid]
        dur = re.search(r"<duration>(\d+)</duration>", f).group(1)
        kind = "audio" if "<video>" not in f.split("<media>", 1)[-1] else "video"
        name = escape(os.path.basename(path))
        clip = (f'<clip id="{mid(fid)}"><masterclipid>{mid(fid)}</masterclipid><ismasterclip>TRUE</ismasterclip><name>{name}</name>'
                f"<duration>{dur}</duration>{SEQ}<media><{kind}><track><clipitem id=\"{mid(fid)}-item\"><masterclipid>{mid(fid)}</masterclipid>"
                f"<name>{name}</name>{f}</clipitem></track></{kind}></media></clip>")
        top, _, sub = b.partition("/")
        tree.setdefault(top, {}).setdefault(sub, []).append(clip)

    def bin_xml(name, kids):
        return f"<bin><name>{escape(name)}</name><children>{kids}</children></bin>\n"
    out = ""
    for top in BIN_ORDER + sorted(set(tree) - set(BIN_ORDER)):
        if top not in tree:
            continue
        subs = tree[top]
        kids = "".join(subs.get("", [])) + "".join(bin_xml(s, "".join(c)) for s, c in sorted(subs.items()) if s)
        out += bin_xml(top, kids)
    return video, audio, out


def write_xml(out, title, end, SEQ, W, H, video, audio, markers, bins=""):
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<xmeml version="4">
{bins}<sequence id="sequence-1">
<name>{title}</name>
<duration>{end}</duration>
{SEQ}
<timecode>{SEQ}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>
<media>
<video>
<format><samplecharacteristics>{SEQ}<width>{W}</width><height>{H}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance><colordepth>24</colordepth></samplecharacteristics></format>
{video.replace("</clipitem>", "</clipitem>" + chr(10))}
</video>
<audio>
<numOutputChannels>2</numOutputChannels>
<format><samplecharacteristics><depth>24</depth><samplerate>48000</samplerate></samplecharacteristics></format>
<outputs><group><index>1</index><numchannels>2</numchannels><downmix>0</downmix><channel><index>1</index></channel><channel><index>2</index></channel></group></outputs>
{audio.replace("</clipitem>", "</clipitem>" + chr(10))}
</audio>
</media>
{chr(10).join(markers)}
</sequence>
</xmeml>
"""
    open(out, "w", encoding="utf-8").write(xml)
    from xml.dom import minidom
    minidom.parse(out)                                               # fail here, not in Premiere
