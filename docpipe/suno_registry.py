"""One register of every Suno cue across all films, so a copyright claim can be traced and answered fast.

  doc.py <prj> music reg [words]            list / search the register (film, cue, prompt, status, video...)
  doc.py <prj> music sync [folder]          add every suno_manifest.json under DOCPIPE_PROJECTS (or folder) to the register
  doc.py <prj> music link <youtube url>     the film's video is published: write the link on the cues it uses
  doc.py <prj> music find <audio|video> [--from S] [--len S]   which Suno cue is this? (Chromaprint match, e.g. the claimed part)
  doc.py <prj> music claim <file|id> "<note>"   mark a cue claimed (its sister take too) and print the evidence for a dispute

Register: ~/.docpipe/suno/registry.csv (UTF-8 with BOM, opens in Excel), fingerprints in ~/.docpipe/suno/fp/.
Status: spare (made, not in the timeline) -> used (in the last Premiere XML of its film) -> claimed / retired.
`music make` registers, tags (ID3) and fingerprints each take; `premiere` marks which takes the film uses.
"""
import csv, os, subprocess, sys, time
import numpy as np
from .ctx import setting, PROJECTS

HOME = setting("DOCPIPE_SUNO") or os.path.join(os.path.expanduser("~"), ".docpipe", "suno")
REG = os.path.join(HOME, "registry.csv")
FP = os.path.join(HOME, "fp")
COLS = ["id", "file", "film", "title", "cue", "take", "status", "videos", "made", "task_id", "clip_id", "model", "duration",
        "credits", "prompt", "note", "path"]
ITEM = 0.1238                       # seconds per Chromaprint item


def load():
    if not os.path.exists(REG):
        return []
    with open(REG, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save(rows):
    os.makedirs(HOME, exist_ok=True)
    tmp = REG + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, REG)


def film_of(root):
    """'05. Greece - Intro (1 Phút) - greece' -> ('05-greece', ...); 'Voice12216. 80. Uganda - Quỳnh' -> ('Voice12216-uganda', ...)."""
    from .ctx import film_key
    base = os.path.basename(os.path.normpath(root))
    return film_key(base), base


def tag(path, row):
    """ID3 tags inside the mp3 (audio copied, not re-encoded), so the file keeps its origin wherever it goes."""
    tmp = path + ".tag.mp3"
    meta = {"title": row["id"], "artist": "Suno via AI33", "album": row["film"], "date": row["made"],
            "comment": f"task={row['task_id']}; clip={row['clip_id']}; cue={row['cue']}; take={row['take']}; made={row['made']}"}
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-map", "0:a", "-c", "copy", "-id3v2_version", "3"]
    for k, v in meta.items():
        cmd += ["-metadata", f"{k}={v}"]
    r = subprocess.run(cmd + [tmp], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0:
        os.replace(tmp, path)
    elif os.path.exists(tmp):
        os.remove(tmp)


SR, NFFT, HOP = 11025, 4096, 1024          # ~0.093 s per frame


def _pcm(path, start=None, length=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error"] + (["-ss", str(start)] if start else []) + ["-i", path] + \
          (["-t", str(length)] if length else []) + ["-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)


def fingerprint(path, start=None, length=None):
    """Frame-to-frame change of 24 log bands (40 Hz-5 kHz), each frame unit length. Survives a voice laid on top of the
    music (tested on films 02/05 mixes, music 15 dB under the narration), unlike Chromaprint which only matches clean music."""
    x = _pcm(path, start, length)
    if len(x) < NFFT * 2:
        return np.zeros((0, 24), np.float32)
    nf = 1 + (len(x) - NFFT) // HOP
    fr = np.lib.stride_tricks.as_strided(x, (nf, NFFT), (x.strides[0] * HOP, x.strides[0])) * np.hanning(NFFT).astype(np.float32)
    S = np.abs(np.fft.rfft(fr, axis=1))
    f = np.fft.rfftfreq(NFFT, 1 / SR)
    e = np.geomspace(40, 5000, 25)
    C = np.diff(np.log1p(100 * np.stack([S[:, (f >= a) & (f < b)].sum(1) for a, b in zip(e[:-1], e[1:])], 1)), axis=0)
    C -= C.mean(1, keepdims=True)
    C /= np.linalg.norm(C, axis=1, keepdims=True) + 1e-9
    return C.astype(np.float32)


def _slide(t, q):
    """Similarity of q at every offset in t -> (best offset, z of the best against all offsets)."""
    L = len(q)
    if len(t) < L:
        return 0, 0.0
    win = np.lib.stride_tricks.sliding_window_view(t, (L, t.shape[1]))[:, 0]
    sims = np.einsum("olk,lk->o", win, q) / L
    o = int(sims.argmax())
    return o, float((sims[o] - sims.mean()) / (sims.std() + 1e-9))


def _fp_file(rid):
    return os.path.join(FP, rid + ".bands.npy")


def store_fp(row):
    os.makedirs(FP, exist_ok=True)
    np.save(_fp_file(row["id"]), fingerprint(row["path"]))


def upsert(rows, row):
    for r in rows:
        if os.path.normcase(r["path"]) == os.path.normcase(row["path"]) or r["id"] == row["id"]:
            keep = {k: r[k] for k in ("status", "videos", "note") if r.get(k)}
            r.update(row); r.update(keep)
            return r
    row.setdefault("status", "spare")
    rows.append(row)
    return row


def register(root, name, path, m, take=None):
    """m: one entry of suno_manifest.json. Adds/updates the row, tags the file, stores its fingerprint."""
    film, title = film_of(root)
    stem = os.path.splitext(name)[0]
    row = dict(id=stem if stem.startswith("SUNO_") else f"{film}_{stem}", file=name, film=film, title=title,
               cue=m.get("cue") or "", take=str(take or m.get("take") or stem.rsplit("_", 1)[-1].lstrip("t")),
               made=m.get("made") or "", task_id=m.get("task_id") or "", clip_id=m.get("clip_id") or "",
               model=m.get("model") or "", duration=f"{m.get('duration') or 0:.0f}", credits=str(m.get("credit_cost") or ""),
               prompt=m.get("prompt") or "", path=os.path.abspath(path))
    rows = load()
    row = upsert(rows, row)
    save(rows)
    if os.path.exists(path):
        tag(path, row)
        store_fp(row)
    return row


def _backfill(man, mp):
    """Older manifests lack the Suno clip id (the song's own id, the best evidence in a dispute): ask AI33 once per task."""
    import json
    from .music import _ai33
    todo = {m["task_id"] for m in man.values() if m.get("task_id") and not m.get("clip_id")}
    for tid in todo:
        try:
            t = _ai33("GET", f"/v1/task/{tid}")
        except Exception as e:
            print(f"  task {tid[:8]}: {type(e).__name__}, clip id not filled"); continue
        clips = (t.get("metadata", {}).get("suno_result") or {}).get("clips") or []
        for name, m in man.items():
            if m.get("task_id") != tid:
                continue
            k = int(m.get("take") or os.path.splitext(name)[0].rsplit("_", 1)[-1].lstrip("t") or 1)
            if k <= len(clips):
                m["take"], m["clip_id"] = k, clips[k - 1].get("id")
                m["model"] = m.get("model") or t["metadata"].get("major_model_version") or clips[k - 1].get("model_name")
    if todo:
        json.dump(man, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def sync(folder=None):
    import json
    n = 0
    for base in [folder or PROJECTS]:
        for d in sorted(os.listdir(base)):
            mp = os.path.join(base, d, "07_Audio", "music", "suno_manifest.json")
            if not os.path.exists(mp):
                continue
            man = json.load(open(mp, encoding="utf-8"))
            _backfill(man, mp)
            for name, m in man.items():
                p = os.path.join(os.path.dirname(mp), name)
                if os.path.exists(p):
                    register(os.path.join(base, d), name, p, m); n += 1
            plan = os.path.join(base, d, "07_Audio", "audio_plan.json")
            if os.path.exists(plan):                  # which takes the film's last mix uses
                pl = json.load(open(plan, encoding="utf-8"))
                files = [x.get("file") or x.get("path") or "" for x in pl.get("music", [])]
                files = [f if os.path.isabs(f) else os.path.join(base, d, "07_Audio", f) for f in files]
                mark_used(os.path.join(base, d), files)
    rows = load()
    print(f"{n} takes registered; register has {len(rows)} -> {REG}")


def mark_used(root, paths):
    """After a Premiere XML: takes of this film in the timeline -> used, the film's other takes -> spare (claimed/retired kept)."""
    rows = load()
    if not rows:
        return
    film, _ = film_of(root)
    used = {os.path.normcase(os.path.abspath(p)) for p in paths}
    hit = []
    for r in rows:
        if r["film"] != film or r["status"] in ("claimed", "retired"):
            continue
        r["status"] = "used" if os.path.normcase(r["path"]) in used else "spare"
        if r["status"] == "used":
            hit.append(r["file"])
    save(rows)
    if hit:
        print(f"   Suno register: in use {', '.join(hit)}")


def show(rows):
    for r in rows:
        print(f"{r['id']:<34} {r['status']:<8} {r['made']:<10} {r['duration']:>4}s  task {r['task_id'][:8]}  "
              f"{r['videos'] or '-'}  {r['note']}")


def reg(words):
    rows = load()
    w = [x.lower() for x in words]
    sel = [r for r in rows if all(x in " ".join(r.values()).lower() for x in w)]
    show(sel)
    print(f"{len(sel)}/{len(rows)} in {REG}")


def link(root, url):
    rows = load()
    film, _ = film_of(root)
    n = 0
    for r in rows:
        if r["film"] == film and r["status"] == "used":
            vids = [v for v in r["videos"].split(" | ") if v]
            if url not in vids:
                r["videos"] = " | ".join(vids + [url])
            n += 1
    save(rows)
    print(f"{n} used cue(s) of {film} linked to {url}" if n else f"no used Suno cue for {film} (run premiere first)")


def find(path, start=None, length=None, top=5):
    q = fingerprint(path, start, length)
    if len(q) < 40:
        sys.exit("too little audio to match: give 8 s or more (--from / --len)")
    h = len(q) // 2
    res = []
    for r in load():
        f = _fp_file(r["id"])
        if not os.path.exists(f) and os.path.exists(r["path"]):
            store_fp(r)
        if not os.path.exists(f):
            continue
        t = np.load(f)
        o, z = _slide(t, q)
        o1, _ = _slide(t, q[:h]); o2, _ = _slide(t, q[h:])
        agree = abs(o1 - o) <= 3 and abs(o2 - (o + h)) <= 3      # both halves land where the whole does
        res.append((z, agree, o, r))
    res.sort(key=lambda x: -x[0])
    if not res:
        sys.exit("register is empty (music sync)")
    gap = res[0][0] - (res[1][0] if len(res) > 1 else 0)
    for n, (z, agree, o, r) in enumerate(res[:top]):
        v = ("MATCH" if agree and z >= 4.5 and gap >= 1.0 else "likely" if agree or gap >= 1.0 else "unclear") if n == 0 else "-"
        print(f"{v:<7} score {z:4.1f}  {r['id']}  ({r['status']})  at {o * HOP / SR:.1f}s of the cue"
              + ("  [halves agree]" if agree else ""))
    print("MATCH = clear winner and both halves of the clip land on the same spot; give 10-20 s of the claimed part for best results")


def claim(key, note):
    rows = load()
    k = key.lower()
    hit = [r for r in rows if k in (r["id"].lower(), r["file"].lower()) or r["path"].lower() == k]
    if not hit:
        sys.exit(f"no cue {key!r} in the register (music reg <words> to search)")
    r = hit[0]
    stamp = time.strftime("%Y-%m-%d")
    r["status"] = "claimed"
    r["note"] = (r["note"] + " | " if r["note"] else "") + f"{stamp} claimed: {note}"
    for s in rows:                               # same task = same generation: don't reuse the sister take
        if s is not r and s["task_id"] and s["task_id"] == r["task_id"] and s["status"] in ("spare", "used"):
            s["status"] = "retired"
            s["note"] = (s["note"] + " | " if s["note"] else "") + f"{stamp} sister take of claimed {r['id']}"
    save(rows)
    print(f"{r['id']} -> claimed. Evidence for the dispute:")
    for k2 in ("file", "film", "made", "task_id", "clip_id", "model", "credits", "videos", "prompt"):
        print(f"  {k2:<8} {r[k2]}")
    print("  source   generated with Suno through the AI33 API (account billing shows the credit charge on that date)")
    print("Replace it in Premiere with another cue or a library track (music lib), then re-export.")
