"""Narration: one AI33 voice clip per paragraph of the narration markdown, then word timings with faster-whisper.

Each "## " heading starts a section (tags from film.json "sections"); every non-empty, non-# line is one voice line <tag>_<nn>.
Writes 01_Voice/lines/<name>.mp3 / .wav (48 kHz stereo, trimmed) / .words.json and 01_Voice/narration.json.
<name> is the line id, plus its first words when film.json has voice.file_words (new films: 3 -> a10_01_venice_floats_on).
Films without it (up to 19) keep <id>. A line keeps the file it already has; a redo names the new file from the current text.
  doc.py <prj> voice              all missing lines, then timings
  doc.py <prj> voice c0_02 a3_05  redo those lines (old files kept as .old)
"""
import json, os, re, subprocess, sys, threading, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
import requests, soundfile as sf
from .ctx import key, TOOLS, LINE_EXT

_TLS = threading.local()
_POLL_BASES = ["https://api.ai33.pro/v3/task", "https://api.ai33.pro/v1/task"]


def _session(api_key):
    s = getattr(_TLS, "session", None)
    if s is None:
        s = _TLS.session = requests.Session()
        s.headers.update({"xi-api-key": api_key, "Authorization": api_key, "User-Agent": "AI33-Documentary/1.0"})
    return s


def paragraphs(P):
    body = re.sub(r"<!--.*?-->", "", open(os.path.join(P.code, P.cfg["narration_md"]), encoding="utf-8").read(), flags=re.S)
    tags, out, sec, n = P.cfg["sections"], [], -1, 0
    for line in body.splitlines():
        if line.startswith("## "):
            sec, n = sec + 1, 0
        elif line.strip() and not line.startswith("#") and sec >= 0:
            if sec >= len(tags):
                continue
            n += 1
            out.append(dict(id=f"{tags[sec]}_{n:02d}", section=tags[sec], text=re.sub(r"\*([^*]+)\*", r"\1", line.strip())))
    if sec + 1 != len(tags):
        sys.exit(f"narration has {sec + 1} sections, film.json lists {len(tags)}")
    return out


def head(text, n):
    """first n words as ASCII for a file name: "Venice floats on water." -> "venice_floats_on" ("Đà Lạt" -> "da_lat")."""
    t = unicodedata.normalize("NFKD", re.sub(r"['’]", "", text).replace("đ", "d").replace("Đ", "D"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return "_".join(re.findall(r"[a-z0-9]+", t)[:n])[:40].strip("_")


def tts(text, mp3, vcfg, api_key=None):
    s = _session(api_key or key("AI33_API_KEY"))
    for attempt in range(3):
        r = s.post("https://api.ai33.pro/v3/text-to-speech",
                   files={"voice_id": (None, vcfg["id"]), "text": (None, text), "speed": (None, str(vcfg["speed"]))}, timeout=60)
        if r.status_code == 200:
            break
        time.sleep(6 * (attempt + 1))
    else:
        raise RuntimeError(f"submit failed with status {r.status_code}")
    tid, t0, poll_i = r.json()["task_id"], time.time(), 0
    waits = (1.5, 2.0, 2.5, 3.0, 4.0)
    while time.time() - t0 < 600:
        time.sleep(waits[min(poll_i, len(waits) - 1)])
        poll_i += 1
        for bi, base in enumerate(list(_POLL_BASES)):
            try:
                p = s.get(f"{base}/{tid}", timeout=20)
                if p.status_code != 200:
                    continue
                if bi > 0:
                    _POLL_BASES[0], _POLL_BASES[bi] = _POLL_BASES[bi], _POLL_BASES[0]
                j = p.json(); d = j.get("data") or {}
                st = j.get("status") or d.get("status")
                if st == "done":
                    meta = j.get("metadata") or d.get("metadata") or {}
                    dl = s.get(meta.get("audio_url") or j.get("audio_url") or d.get("audio_url"), timeout=120)
                    dl.raise_for_status()
                    open(mp3, "wb").write(dl.content)
                    return
                if st in ("failed", "error", "cancelled", "canceled"):
                    raise RuntimeError("voice task failed")
                break
            except requests.RequestException:
                pass
    raise RuntimeError("voice task timed out")


def run(P, args):
    out = P.p("01_Voice", "lines")
    os.makedirs(out, exist_ok=True)
    vcfg = P.cfg["voice"]
    nw = int(vcfg.get("file_words") or 0)
    paras = paragraphs(P)
    for p in paras:
        old = P.line_stem(p["id"])
        if old and p["id"] in args:
            for ext in LINE_EXT:
                f = os.path.join(out, old + ext)
                if os.path.exists(f):
                    os.replace(f, f + ".old")
            old = None
        h = head(p["text"], nw) if nw else ""
        p["file"] = old or (f"{p['id']}_{h}" if h else p["id"])

    todo = [p for p in paras if not os.path.exists(os.path.join(out, p["file"] + ".wav"))]
    api_key = key("AI33_API_KEY") if any(not os.path.exists(os.path.join(out, p["file"] + ".mp3")) for p in todo) else None

    def voice(p):
        mp3, wav = os.path.join(out, p["file"] + ".mp3"), os.path.join(out, p["file"] + ".wav")
        if not os.path.exists(mp3):
            tts(p["text"], mp3, vcfg, api_key=api_key)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "2", "-ar", "48000", "-af",
                        "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse",
                        wav], check=True)
        print("voiced", p["file"], flush=True)

    if todo:
        with ThreadPoolExecutor(vcfg["threads"]) as ex:
            list(ex.map(voice, todo))
        P._line_stems = None

    model, batched = None, None
    for p in paras:
        wav_p = os.path.join(out, p["file"] + ".wav")
        wj = os.path.join(out, p["file"] + ".words.json")
        if not os.path.exists(wj):
            if model is None:
                from . import cuda_dlls  # noqa: F401  (pip-installed NVIDIA DLLs on PATH)
                from faster_whisper import WhisperModel
                try:
                    model = WhisperModel(vcfg["whisper"], device="cuda", compute_type="float16")
                except Exception as ex:
                    print(f"  ! CUDA unavailable for Whisper ({ex}), falling back to CPU int8", flush=True)
                    model = WhisperModel(vcfg["whisper"], device="cpu", compute_type="int8", cpu_threads=6)
                try:
                    from faster_whisper import BatchedInferencePipeline
                    batched = BatchedInferencePipeline(model=model)
                except Exception:
                    batched = None
            segs, _ = (batched.transcribe(wav_p, language=vcfg["language"], word_timestamps=True, batch_size=8)
                       if batched is not None else model.transcribe(wav_p, language=vcfg["language"], word_timestamps=True))
            json.dump([[w.word.strip(), round(w.start, 3), round(w.end, 3)] for sg in segs for w in (sg.words or [])],
                      open(wj, "w", encoding="utf-8"), ensure_ascii=False)
        try:
            p["duration"] = round(float(sf.info(wav_p).duration), 2)
        except Exception:
            p["duration"] = round(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                                        wav_p], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout), 2)
    json.dump(paras, open(P.p("01_Voice", "narration.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(paras)} lines, {sum(p['duration'] for p in paras) / 60:.1f} min of voice")


def track(P, args):
    """narration alone on the film clock -> 07_Audio/voice_only.wav (voice RMS at audio.voice_rms), for the rough cut."""
    import numpy as np
    TL, SR = P.timeline(), 48000
    bus = np.zeros((int((TL["end"] + 1) * SR), 2), np.float32)
    for l in TL["lines"]:
        lp = P.line(l["id"])
        info = sf.info(lp) if lp.lower().endswith(".wav") and os.path.exists(lp) else None
        if info and info.samplerate == SR and info.channels == 2:
            x, _ = sf.read(lp, dtype="float32", always_2d=True)
        else:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", lp, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout
            x = np.frombuffer(raw, np.float32).reshape(-1, 2)
        s = int(l["start"] * SR); bus[s:s + len(x)] += x[:len(bus) - s]
    v = bus[np.abs(bus[:, 0]) > 0.01]
    bus *= 10 ** (P.cfg["audio"]["voice_rms"] / 20) / np.sqrt(np.mean(v ** 2))
    os.makedirs(P.p("07_Audio"), exist_ok=True)
    tmp = P.p("07_Audio", "_v.f32")
    try:
        bus.astype(np.float32).tofile(tmp)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", tmp, "-af", "alimiter=limit=0.89:level=false",
                        "-c:a", "pcm_s16le", P.p("07_Audio", "voice_only.wav")], check=True)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print(f"voice_only.wav {len(bus) / SR:.1f}s")
