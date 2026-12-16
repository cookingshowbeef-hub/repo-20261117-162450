"""Music and sound from the project's audio_spec.py, mixed under the narration.

audio_spec.py (in 04_Scripts_Code) defines, with times from docpipe.cues (S_, E_, word, END):
  MUSIC = [(cue, file in the library's BGM folders, film in, film out, offset into track or None = end on the track's end, fade in, fade out, gain dB)]
  SFX   = [(file in SFX_Vault or "fs:<name>" from 07_Audio/freesound, film in, film out or None, offset, fade in, fade out, level dBFS RMS, note)]
  GFX_SFX (optional) = {graphic kind: style} with style one of STYLES below; COUNTER_SFX (optional) = {counter mode: (file, dt, level, note)}
  doc.py <prj> audio            copy the picks into 07_Audio, write 07_Audio/audio_plan.json
  doc.py <prj> audio preview    + voice/music/SFX mix -> 07_Audio/preview_mix.m4a
  doc.py <prj> audio final      -> 07_Audio/final_mix.wav at audio.lufs (two-pass loudnorm, linear)
Music ducks audio.duck_db under the voice (smoothed), so a cue at -9..-13 dB gain sits about 15 dB under the narration.
"""
import json, os, re, shutil, subprocess, sys
import numpy as np
from . import cues

WHOOSH = ["11_Whoosh_Whip_06.mp3", "10_Whoosh_Whip_05.mp3"]
CLICK = ["15_CameraFilm_Switch_02.mp3", "17_CameraFilm_Switch_05.mp3", "21_CameraFilm_Switch_09.mp3"]
RUMBLE, PAGE, TICK = "01_Impact_Low_End_Rumble_Loop_01.mp3", "20_OfficePaper_Book_Page_Turn_06.mp3", "17_ClockHeartbeat_Ticking_clock.mp3"
STYLES = ("card", "map", "whoosh", "whoosh_hit", "page", "tick", "clicks", "stamp", "none")


def gfx_sfx(P, kinds, counter_sfx, pools=None):
    """accent sounds on the graphics' beats (from overlays.json) and on counter events (counter.json).
    pools (audio_spec.SFX_POOLS, optional) = {"whoosh"|"click"|"rumble"|"page": [files]}: each accent takes the next file of its
    pool in turn, so a film with many graphics does not repeat the same two whooshes. Without it the old fixed files are used."""
    out, n = [], 0
    pools = pools or {}
    turn = {}

    def nxt(kind, default):
        L = pools.get(kind) or default
        turn[kind] = turn.get(kind, -1) + 1
        return L[turn[kind] % len(L)]

    def add(f, t, g, note, t_out=None, fi=0.0, fo=0.05, off=0):
        out.append((f, t, t_out, off, fi, fo, g, "graphic: " + note))
    for o in P.load_out("overlays.json"):
        k, at = o["kind"], [o["start"] + x for x in o["p"]["at"]]
        st = kinds.get(k, "none")
        if st == "card":
            add(nxt("whoosh", [WHOOSH[0]]), at[0] - 0.3, -33, k + " whoosh"); add(nxt("rumble", [RUMBLE]), at[0] + 0.15, -27, k + " low hit", t_out=at[0] + 1.45, fo=0.6)
        elif st == "map":
            n += 1; add(nxt("whoosh", [WHOOSH[n % 2]]), at[0] - 0.1, -35, "map whoosh")
            for t in at[1:]:
                n += 1; add(nxt("click", [CLICK[n % 3]]), t, -37, "map beat click")
        elif st in ("whoosh", "whoosh_hit"):
            for t in at[:3]:
                n += 1; add(nxt("whoosh", [WHOOSH[n % 2]]), t - 0.12, -35, k + " whoosh")
            if st == "whoosh_hit":
                add(nxt("rumble", [RUMBLE]), at[0] + 0.05, -31, k + " low hit", t_out=at[0] + 1.35, fo=0.5)
        elif st == "page":
            add(nxt("page", [PAGE]), at[0] - 0.05, -32, k + " page")
        elif st == "tick":
            add(TICK, at[0], -36, k + " tick", t_out=at[0] + 1.6, fo=0.4)
        elif st == "clicks":
            last = -9
            for t in at:
                if t - last >= 0.15:
                    n += 1; add(nxt("click", [CLICK[n % 3]]), t, -37, k + " click"); last = t
        elif st == "stamp":
            add(nxt("click", [CLICK[0]]), at[0], -36, k + " stamp")
    if os.path.exists(P.out("counter.json")):
        for c in P.load_out("counter.json"):
            if c["mode"] in counter_sfx:
                f, dt, lvl, note = counter_sfx[c["mode"]]
                add(f, c["t"] + dt, lvl, note, fo=0.8 if f == RUMBLE else 0.05)
    return out


DEFAULT_GFX = {"chapter": "card", "title": "card", "map": "map", "stat": "whoosh_hit", "define": "page", "list": "clicks", "stamp": "stamp",
               "words": "whoosh", "timeline": "whoosh", "quote": "whoosh", "bars": "whoosh"}


def catalog(lib):
    import time
    from .ctx import BGM_VAULT, SFX_VAULT, CACHE_DIR
    roots = ([os.path.join(lib, "BGM_NoCopyright"), os.path.join(lib, "SFX_Vault"), BGM_VAULT, SFX_VAULT]
             if lib else [BGM_VAULT, SFX_VAULT])
    active = [r for r in roots if r and os.path.isdir(r)]
    sig = "|".join(f"{os.path.normcase(r)}:{int(os.path.getmtime(r))}" for r in active)
    cfile = os.path.join(CACHE_DIR, "audio_catalog.json")
    if os.path.isfile(cfile):
        try:
            cached = json.load(open(cfile, encoding="utf-8"))
            if cached.get("sig") == sig and (time.time() - cached.get("ts", 0)) < 3600:
                return cached["paths"]
        except Exception:
            pass
    paths = {}
    for rdir in active:
        for d, _, fs in os.walk(rdir):
            for f in fs:
                paths.setdefault(f, os.path.join(d, f))
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        tmp = f"{cfile}.{os.getpid()}.tmp"
        json.dump({"sig": sig, "ts": time.time(), "paths": paths}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
        os.replace(tmp, cfile)
    except OSError:
        pass
    return paths


def sfx_lib(P, args):
    """Search local SFX_Vault (and project 07_Audio/freesound) in one compact call (`/` separates batched queries)."""
    sys.stdout.reconfigure(encoding="utf-8")
    from .ctx import SFX_VAULT
    if args[:1] == ["lib"]:
        args = args[1:]
    A = P.cfg["audio"]
    sfx_roots = [r for r in (os.path.join(A["library"], "SFX_Vault") if A.get("library") else "", SFX_VAULT) if r and os.path.isdir(r)]
    entries, seen_fn = [], set()
    if sfx_roots:
        cat = catalog(A["library"])
        sfx_norms = [(r, os.path.normcase(r)) for r in sfx_roots]
        for fn, fp in sorted(cat.items()):
            if not fn.lower().endswith((".mp3", ".wav", ".ogg", ".flac")) or fn in seen_fn:
                continue
            fp_n = os.path.normcase(fp)
            for r_raw, r_norm in sfx_norms:
                if fp_n.startswith(r_norm):
                    seen_fn.add(fn)
                    entries.append((fn, os.path.relpath(fp, r_raw).replace("\\", "/")))
                    break
    fs_dir = P.p("07_Audio", "freesound")
    if os.path.isdir(fs_dir):
        man_p = os.path.join(fs_dir, "manifest.json")
        man = json.load(open(man_p, encoding="utf-8")) if os.path.isfile(man_p) else {}
        for k, m in sorted(man.items()):
            entries.append((f"fs:{k}", f"freesound/{k}.mp3 ({m.get('duration', '?')}s — {m.get('name', '')})"))
    groups, cur = [], []
    for tok in args:
        if tok == "/":
            if cur:
                groups.append(cur); cur = []
        else:
            cur.append(tok.lower())
    if cur or not groups:
        groups.append(cur)
    cap = 15 if len(groups) > 1 else 25
    for gi, words in enumerate(groups):
        if len(groups) > 1:
            print(f"=== sfx query {gi + 1}: {' '.join(words) or '(all)'} ===")
        hits = []
        for code, rel in entries:
            hay = (code + " " + rel).lower()
            sc = sum(2 * (w in code.lower()) + (w in hay) for w in words) if words else 1
            if sc:
                hits.append((sc, code, rel))
        for _, code, rel in sorted(hits, key=lambda h: (-h[0], h[1]))[:cap]:
            print(f"  {code:<42}  {rel}")
        print(f"{len(hits)} SFX matches (total indexed: {len(entries)})")


def load(path, sr=48000):
    if path.lower().endswith(".wav") and os.path.isfile(path):
        try:
            import soundfile as sf
            info = sf.info(path)
            if info.samplerate == sr and info.channels == 2:
                x, _ = sf.read(path, dtype="float32", always_2d=True)
                return x
        except Exception:
            pass
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def place(bus, x, t_in, t_out, off, fi, fo, gain, sr=48000):
    a = int(off * sr)
    n = len(x) - a if t_out is None else int((t_out - t_in) * sr)
    seg = x[a:a + n].copy()
    n = len(seg)
    env = np.ones(n, np.float32)
    if fi > 0:
        k = min(n, int(fi * sr)); env[:k] = np.linspace(0, 1, k)
    if fo > 0:
        k = min(n, int(fo * sr)); env[n - k:] *= np.linspace(1, 0, k)
    s = int(t_in * sr)
    if s < 0:
        cut = min(n, -s)
        seg, env, n, s = seg[cut:], env[cut:], n - cut, 0
    e = min(len(bus), s + n)
    if n > 0 and e > s:
        bus[s:e] += seg[:e - s] * env[:e - s, None] * 10 ** (gain / 20)


def run(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    cues.bind(P)
    spec = P.spec("audio_spec")
    A = P.cfg["audio"]
    OUT = P.p("07_Audio")
    sfx = list(spec.SFX) + gfx_sfx(P, getattr(spec, "GFX_SFX", DEFAULT_GFX), getattr(spec, "COUNTER_SFX", {}), getattr(spec, "SFX_POOLS", None))
    lib = catalog(A["library"])
    os.makedirs(os.path.join(OUT, "music"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "sfx"), exist_ok=True)
    plan = {"music": [], "sfx": []}
    for cue, f, a, b, off, fi, fo, g in spec.MUSIC:
        dst = os.path.join(OUT, "music", f)
        if not os.path.exists(dst):
            shutil.copy2(lib[f], dst)
        plan["music"].append(dict(cue=cue, file=f"music/{f}", t_in=round(a, 2), t_out=round(b, 2), offset=off, fade_in=fi, fade_out=fo, gain_db=g))
    for f, a, b, off, fi, fo, g, note in sfx:
        if f.startswith("fs:"):
            rel = f"freesound/{f[3:]}.mp3"
            if not os.path.exists(os.path.join(OUT, rel)):
                sys.exit(f"missing Freesound file 07_Audio/{rel} (run: doc.py <prj> freesound get {f[3:]} <id>)")
        else:
            rel = f"sfx/{f}"
            if not os.path.exists(os.path.join(OUT, rel)):
                if f not in lib:
                    sys.exit(f"missing SFX {f!r} in {A['library']}/SFX_Vault")
                shutil.copy2(lib[f], os.path.join(OUT, rel))
        plan["sfx"].append(dict(file=rel, t_in=round(a, 2), t_out=None if b is None else round(b, 2), offset=off, fade_in=fi, fade_out=fo, level_db=g, note=note))
    json.dump(plan, open(os.path.join(OUT, "audio_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cover = coverage(P, plan)
    want = P.cfg.get("rules", {}).get("music_coverage")
    print(f"{len(spec.MUSIC)} music cues, {len(sfx)} sound effects -> 07_Audio | music under {cover * 100:.0f}% of the narration"
          + (f" (style {P.cfg.get('style') or 'default'} wants >= {want * 100:.0f}%)" if want is not None else ""))
    if "preview" in args or "final" in args:
        mix(P, plan, final="final" in args)


def duck_smooth(act, rate, S):
    """audio.duck_smooth = {lead, hold, attack, release} (seconds): the duck starts `lead` before the voice and is fully down by
    the first word, stays down across pauses shorter than `hold` (no pumping between sentences), and comes back up slowly
    (one-pole, time constants attack/release). Without it the duck follows the voice within ~0.1 s (the old, abrupt behaviour)."""
    n = len(act)
    b = np.concatenate([[0], np.cumsum(act > 0.05, dtype=np.int64)])
    i = np.arange(n)
    lead, hold = int(S.get("lead", 0.5) * rate), int(S.get("hold", 0.9) * rate)
    d = ((b[np.minimum(i + lead + 1, n)] - b[np.maximum(i - hold, 0)]) > 0).astype(np.float64)
    ka, kr = 1 - np.exp(-1 / (S.get("attack", 0.2) * rate)), 1 - np.exp(-1 / (S.get("release", 0.7) * rate))
    out, e = np.empty(n, np.float32), 0.0
    for j, x in enumerate(d.tolist()):
        e += (x - e) * (ka if x > e else kr)
        out[j] = e
    return out


def coverage(P, plan):
    """share of narration time with a music cue playing (the house style wants near-continuous score)."""
    TL, on = P.timeline(), 0.0
    for l in TL["lines"]:
        segs = sorted((max(l["start"], m["t_in"]), min(l["end"], m["t_out"])) for m in plan["music"])
        t = l["start"]
        for a, b in segs:
            if b > max(a, t):
                on += b - max(a, t); t = b
    return on / sum(l["end"] - l["start"] for l in TL["lines"])


def mix(P, plan, sr=48000, final=False, stems=None):
    """final: 07_Audio/final_mix.wav; stems=<folder>: voice / music / sfx as separate wavs (ducked as in the mix, at the
    gain that brings their sum to audio.lufs), for the Resolve review timeline."""
    from concurrent.futures import ThreadPoolExecutor
    A, OUT, TL = P.cfg["audio"], P.p("07_Audio"), P.timeline()
    n = int((TL["end"] + 2) * sr)
    voice, music, sfx = (np.zeros((n, 2), np.float32) for _ in range(3))
    for l in TL["lines"]:
        place(voice, load(P.line(l["id"]), sr), l["start"], None, 0, 0, 0.02, 0, sr)
    uniq_paths = sorted({os.path.join(OUT, m["file"]) for m in plan["music"]} | {os.path.join(OUT, s["file"]) for s in plan["sfx"]})
    decoded = {}
    if uniq_paths:
        with ThreadPoolExecutor(max_workers=min(6, len(uniq_paths))) as ex:
            for p, arr in zip(uniq_paths, ex.map(lambda p: load(p, sr), uniq_paths)):
                decoded[p] = arr
    for m in plan["music"]:
        x = decoded[os.path.join(OUT, m["file"])]
        off = m["offset"] if m["offset"] is not None else max(0, len(x) / sr - (m["t_out"] - m["t_in"]))
        place(music, x, m["t_in"], min(m["t_out"], m["t_in"] + len(x) / sr - off), off, m["fade_in"], m["fade_out"], m["gain_db"], sr)
    rms_memo = {}
    for s in plan["sfx"]:
        sp = os.path.join(OUT, s["file"])
        x = decoded[sp]
        if sp not in rms_memo:
            loud = x[np.abs(x).max(1) > 10 ** (-50 / 20)]
            rms_memo[sp] = 20 * np.log10(np.sqrt(np.mean(loud ** 2)) + 1e-9)
        rms = rms_memo[sp]
        if s["t_out"] is not None:
            need = int((s["t_out"] - s["t_in"] + s["offset"]) * sr) + 1
            if need > len(x):
                x = np.tile(x, (need // len(x) + 1, 1))
        place(sfx, x, s["t_in"], s["t_out"], s["offset"], s["fade_in"], s["fade_out"], s["level_db"] - rms, sr)
    w = int(0.4 * sr)
    c = np.concatenate([[0], np.cumsum((np.abs(voice[:, 0]) > 0.01).astype(np.float64))])
    i = np.arange(len(voice))
    act = np.clip(((c[np.minimum(i + w // 2, len(voice))] - c[np.maximum(i - w // 2, 0)]) / w).astype(np.float32) * 3, 0, 1)
    if A.get("duck_smooth"):
        r = 1000
        lo = duck_smooth(act[::sr // r], r, A["duck_smooth"])
        act = np.interp(i / (sr / r), np.arange(len(lo)), lo).astype(np.float32)
    music = music * (10 ** (-A["duck_db"] * act / 20))[:, None]
    sfx = sfx * (10 ** (-A["sfx_duck_db"] * act / 20))[:, None]
    k = 1 / (np.sqrt(np.mean(voice[np.abs(voice[:, 0]) > 0.01] ** 2)) / 10 ** (A["voice_rms"] / 20))
    out = (voice + music + sfx) * k
    tmp = os.path.join(OUT, "_preview.f32")
    try:
        out.astype(np.float32).tofile(tmp)
        src = ["ffmpeg", "-nostdin", "-hide_banner", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", tmp]
        I = A["lufs"]
        if stems:
            log = subprocess.run(src + ["-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
            ms = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
            g = 10 ** ((I - float(ms[-1])) / 20) if ms else 1.0
            os.makedirs(stems, exist_ok=True)
            for name, bus in (("voice", voice), ("music", music), ("sfx", sfx)):
                bus = np.clip(bus * k * g, -0.98, 0.98).astype(np.float32)
                bus.tofile(tmp)
                subprocess.run(src + ["-c:a", "pcm_s24le", os.path.join(stems, f"{name}.wav")], check=True, capture_output=True)
            print("-> stems", ", ".join(f"{n}.wav" for n in ("voice", "music", "sfx")), "in", stems)
            return
        log = subprocess.run(src + ["-af", f"alimiter=limit=0.7:attack=2:release=60:level=false,loudnorm=I={I}:TP=-1.5:LRA=20:print_format=json", "-f", "null", "-"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
        ln = (f"loudnorm=I={I}:TP=-1.5:LRA=20:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
        dst = ["-c:a", "pcm_s24le", os.path.join(OUT, "final_mix.wav")] if final else ["-c:a", "aac", "-b:a", "192k", os.path.join(OUT, "preview_mix.m4a")]
        subprocess.run(src + ["-af", "alimiter=limit=0.7:attack=2:release=60:level=false," + ln + ",alimiter=limit=0.76:attack=1:release=50:level=false", "-ar", "48000"] + dst,
                       check=True, capture_output=True)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print("->", "07_Audio/final_mix.wav" if final else "07_Audio/preview_mix.m4a")
