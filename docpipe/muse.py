"""Muse AI clips: the last fallback of stage 2 when real b-roll is not good enough (rules: docs/QUY_TRINH.md, "Thiếu b-roll").

  doc.py <prj> muse gaps [--handover]       stretches of the script short of pictures -> 02_B-Roll/muse/gaps.json
                                            (--handover: also list them under "## Chờ người dùng" in HANDOVER.md)
  doc.py <prj> muse make <name> --block <K..> --prompt "..." [--image <ref.png>] [--duration 10] [--timeout 1500] [--no-wait]
                                            generate a 16:9 Muse video via HN Muse API (HNMUSE_API_KEY in ~/.docpipe/keys.env),
                                            download raw clip -> 02_B-Roll/muse/_raw/, upscale to 1080p (no audio) as
                                            02_B-Roll/muse/<name>.mp4, write 3 check frames in muse/_check/ + muse_log.md
  doc.py <prj> muse get <name> <job_id> --block <K..> [--timeout 1500]
                                            wait for / fetch an already-submitted HN Muse job_id and ingest it into the film
  doc.py <prj> muse jobs [--limit 10]       recent video jobs on HN Muse API (status, progress, credit cost, prompt)
  doc.py <prj> muse add <raw.mp4> <name> --block <K..> --prompt "..."
                                            ingest an already-downloaded Muse clip: refuse portrait, 16:9 -> 1080p + 3 check frames
  doc.py <prj> muse keep <name> | drop <name> ["why"]
                                            after looking at the check frames; drop moves the clip to muse/unused/ (never deleted)
  doc.py <prj> muse list                    the film's Muse clips, the 6-clip budget, and shots of them longer than 4 s

A stretch (a block plus the blocks after it that have no VISUAL line) is short when it has fewer pictures of its own than one
per edit.muse_gap s (default 3.6) of the time not hidden under full-screen graphics; none at all comes first.
Generic shots only: never real people, named places, real events or evidence.
"""
import datetime, json, mimetypes, os, re, shutil, subprocess, sys, time, unicodedata
import cv2
import requests

from .ctx import VO, key, setting

LIMIT, MAX_ON = 6, 4.0          # Muse clips per film; seconds one Muse shot may stay on screen (720p source)
HNMUSE_URL = (setting("HNMUSE_URL") or "https://hnpaid.com").rstrip("/")
ACTIVE_STATES = {"pending", "running", "retry_wait"}
FAIL_STATES = {"failed", "skipped", "cancelled", "canceled"}


def _dir(P, *p):
    return P.p("02_B-Roll", "muse", *p)


def _db(P):
    f = _dir(P, "muse.json")
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {"clips": {}}


def _save(P, db):
    os.makedirs(_dir(P), exist_ok=True)
    json.dump(db, open(_dir(P, "muse.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _log(P, row):
    f = _dir(P, "muse_log.md")
    new = not os.path.exists(f)
    with open(f, "a", encoding="utf-8") as fh:
        if new:
            fh.write("# Muse clips (AI, generic shots only)\n\n| date | file | block | state | prompt / note |\n|---|---|---|---|---|\n")
        fh.write("| " + " | ".join(str(x).replace("|", "/") for x in row) + " |\n")


def safe_name(name):
    s = unicodedata.normalize("NFKD", name.replace("đ", "d").replace("Đ", "D"))
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", s.encode("ascii", "ignore").decode()).strip("_").lower()
    return s or "muse_clip"


# ------------------------------------------------------------------ gaps
def gaps(P, gap=None):
    """[{block ids, lines, text, span, visible, own, need}] for every stretch short of pictures."""
    from .edit import Edit
    ed = Edit(P)
    gap = gap or P.cfg["edit"].get("muse_gap", 3.6)
    try:
        ed.WIN = ed.full_windows()
    except Exception:                          # no overlays.json yet: nothing is hidden
        ed.WIN = []
    groups, pending, last = [], [], []
    for line in P.template().split("\n"):
        if line.startswith("**VISUAL"):
            pending += ed.expand(line)
        for _ in VO.findall(line):
            groups.append((pending or last, bool(pending)))
            last = pending or last
            pending = []
    TL = ed.TL
    blocks = TL["blocks"]
    if len(groups) != len(blocks):
        sys.exit(f"muse gaps: script_template.md has {len(groups)} V.O. blocks, the timeline {len(blocks)} - run doc.py <prj> timeline")
    text = {l["id"]: l["text"] for l in TL["lines"]}
    stretches = []                             # a block without its own VISUAL line holds the previous pictures: one stretch
    for k, (b, (assets, own)) in enumerate(zip(blocks, groups)):
        hi = blocks[k + 1]["start"] if k + 1 < len(blocks) else TL["end"]
        lo = b["start"] if not stretches or own else stretches[-1]["lo"]
        if own or not stretches:
            stretches.append({"blocks": [b["id"]], "lines": list(b["lines"]), "act": b["act"], "lo": lo, "hi": hi,
                              "own": len(dict.fromkeys(assets)) if own else 0})
        else:
            s = stretches[-1]
            s["blocks"].append(b["id"]); s["lines"] += b["lines"]; s["hi"] = hi
    out = []
    for s in stretches:
        span = s["hi"] - s["lo"]
        vis = span - ed.covered(s["lo"], s["hi"])
        if vis < 2.0:                          # under a full-screen graphic: no b-roll shows
            continue
        need = max(1, round(vis / gap))
        if s["own"] < need:                    # fewer of its own pictures than one per `gap` s (0 = nothing fits the words)
            out.append({"blocks": s["blocks"], "act": s["act"], "start": round(s["lo"], 2), "end": round(s["hi"], 2),
                        "visible": round(vis, 1), "own": s["own"], "need": need, "missing": need - s["own"],
                        "lines": s["lines"], "text": " ".join(text.get(i, "") for i in s["lines"])})
    return sorted(out, key=lambda g: (g["own"] > 0, -g["missing"], g["start"]))   # nothing at all first, then the worst


def cmd_gaps(P, args):
    G = gaps(P)
    db = _db(P)
    kept = sum(1 for c in db["clips"].values() if c["state"] != "dropped")
    os.makedirs(_dir(P), exist_ok=True)
    json.dump({"made": datetime.datetime.now().isoformat(timespec="seconds"), "budget_left": LIMIT - kept, "gaps": G},
              open(_dir(P, "gaps.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for g in G:
        print(f"{'/'.join(g['blocks'])} {g['start']:.1f}-{g['end']:.1f}s  {g['own']} picture(s) for {g['visible']:.1f}s visible "
              f"(want {g['need']})  {g['text'][:110]}")
    print(f"muse gaps: {len(G)} short stretch(es) -> 02_B-Roll/muse/gaps.json | Muse budget {LIMIT - kept}/{LIMIT} clips left")
    if G:
        print('next: search stock / Commons / footage vault again for these first; only then Muse (generic shots, 16:9 prompt): '
              'doc.py <prj> muse make <name> --block <K..> --prompt "cinematic documentary shot, 16:9 landscape, ...", '
              'look at the 3 check frames, muse keep <name>, then name file:02_B-Roll/muse/<name>.mp4 in the VISUAL line')
    if "--handover" in args and G:
        h = P.p("05_Renders", "HANDOVER.md")
        lines = [f"- Muse (stage 2 fallback): {'/'.join(g['blocks'])} "
                 f"{g['start']:.0f}-{g['end']:.0f}s, {g['own']} picture(s) for {g['visible']:.0f}s - \"{g['text'][:80]}\"" for g in G]
        body = open(h, encoding="utf-8").read() if os.path.exists(h) else ""
        lines = [l for l in lines if l not in body]
        if lines:
            if "## Chờ người dùng" in body:
                i = body.index("## Chờ người dùng") + len("## Chờ người dùng")
                body = body[:i] + "\n" + "\n".join(lines) + body[i:]
            else:
                body = body.rstrip() + "\n\n## Chờ người dùng\n" + "\n".join(lines) + "\n"
            open(h, "w", encoding="utf-8").write(body)
            print(f"handover: {len(lines)} gap(s) written under '## Chờ người dùng' in 05_Renders/HANDOVER.md")


# ------------------------------------------------------------------ add / keep / drop
def _probe(f):
    cap = cv2.VideoCapture(f)
    w, h, n, fps = (cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT),
                    cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS) or 24)
    cap.release()
    return int(w), int(h), (n / fps if n else 0)


def _frames(src, out_stem, dur):
    os.makedirs(os.path.dirname(out_stem), exist_ok=True)
    cap, files = cv2.VideoCapture(src), []
    for tag, t in (("a", 0.3), ("b", dur / 2), ("c", max(0.3, dur - 0.4))):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, img = cap.read()
        if ok:
            f = f"{out_stem}_{tag}.jpg"
            cv2.imencode(".jpg", cv2.resize(img, (960, 540)), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tofile(f)
            files.append(f)
    cap.release()
    return files


def _opt(args, flag, default=None):
    if flag not in args:
        return default
    i = args.index(flag)
    if i + 1 >= len(args):
        sys.exit(f"muse: {flag} requires a value")
    return args[i + 1]


def _validate_slot(P, name, block):
    if block not in {b["id"] for b in P.timeline()["blocks"]}:
        sys.exit(f"muse: no block {block} in the timeline")
    db = _db(P)
    kept = sum(1 for c in db["clips"].values() if c["state"] != "dropped")
    if name in db["clips"] and db["clips"][name]["state"] != "dropped":
        sys.exit(f"muse: {name} is already in the film ({db['clips'][name]['state']}) - pick another name")
    if kept >= LIMIT:
        sys.exit(f"muse: the film already has {kept} Muse clips (limit {LIMIT}) - drop one first or find real footage")
    return db


def _ingest_clip(P, db, raw, name, block, prompt, meta_extra=None):
    w, h, dur = _probe(raw)
    if not w:
        sys.exit(f"muse: cannot read {raw}")
    if h >= w:
        sys.exit(f"muse: {w}x{h} is portrait - a 16:9 crop would be ~{w}x{round(w * 9 / 16)}; ask Muse again for a 16:9 landscape shot")
    out = _dir(P, f"{name}.mp4")
    os.makedirs(_dir(P), exist_ok=True)
    vf = "scale=1920:1080:flags=lanczos,unsharp=5:5:0.4" if abs(w / h - 16 / 9) < 0.02 else \
         "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,unsharp=5:5:0.4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf", vf, "-an", "-c:v", "libx264", "-crf", "16",
                    "-pix_fmt", "yuv420p", out], check=True)
    chk = _frames(out, _dir(P, "_check", name), dur)
    rec = {"file": f"02_B-Roll/muse/{name}.mp4", "raw": os.path.relpath(raw, P.root) if os.path.abspath(raw).startswith(os.path.abspath(P.root)) else raw,
           "block": block, "prompt": prompt, "src": f"{w}x{h}", "seconds": round(dur, 2), "state": "review",
           "check": [os.path.relpath(f, P.root) for f in chk], "added": datetime.date.today().isoformat()}
    if meta_extra:
        rec.update({k: v for k, v in meta_extra.items() if v not in (None, "")})
    db["clips"][name] = rec
    _save(P, db)
    _log(P, [datetime.date.today().isoformat(), f"{name}.mp4", block, "review", prompt])
    print(f"muse: {w}x{h} {dur:.1f}s -> 02_B-Roll/muse/{name}.mp4 (1080p, no audio)")
    if rec.get("soft_prompt"):
        print(f"  note: Muse softened the prompt -> {rec['soft_prompt'][:120]}")
    print("check frames (look before use: warped hands/objects, gibberish text, faces, logos, obvious AI look = drop):")
    for f in chk:
        print("  ", f)
    print(f'next: doc.py <prj> muse keep {name}   or   muse drop {name} "why"')


def _hnm_headers():
    return {"Authorization": f"Bearer {key('HNMUSE_API_KEY')}"}


def _hnm_error(r):
    try:
        err = (r.json() or {}).get("error") or {}
        if isinstance(err, dict) and err.get("message"):
            return f"HTTP {r.status_code} ({err.get('code', 'ERROR')}): {err['message']}"
    except Exception:
        pass
    return f"HTTP {r.status_code}: {(r.text or '')[:240]}"


def _hnm_wait_and_download(P, job_id, name, timeout_s=1500):
    hdr = _hnm_headers()
    t0 = time.time()
    last_msg = None
    job = None
    while True:
        r = requests.get(f"{HNMUSE_URL}/api/v1/jobs", params={"ids": str(job_id)}, headers=hdr, timeout=30)
        if not r.ok:
            sys.exit(f"muse api poll job {job_id} failed: {_hnm_error(r)}")
        items = r.json() or []
        if not items:
            sys.exit(f"muse api: job {job_id} not found on {HNMUSE_URL}")
        job = items[0]
        st = job.get("status") or "unknown"
        prog = job.get("progress") or 0
        msg = f"  job {job_id}: {st} {prog}%" + (f" ({job.get('message')})" if job.get("message") else "")
        if msg != last_msg:
            print(msg, flush=True)
            last_msg = msg
        if st == "done":
            break
        if st in FAIL_STATES or st not in ACTIVE_STATES:
            why = job.get("error") or job.get("message") or st
            sys.exit(f"muse job {job_id} {st}: {why}")
        if time.time() - t0 > timeout_s:
            sys.exit(f"muse job {job_id} still {st} after {timeout_s}s; resume later with: doc.py <prj> muse get {name} {job_id} --block <K..>")
        time.sleep(6)

    assets = job.get("assets") or []
    vid = next((a for a in assets if a.get("kind") == "video"), assets[0] if assets else None)
    if not vid:
        sys.exit(f"muse job {job_id} finished without video assets")
    rel_url = vid.get("url") or f"/api/v1/assets/{vid['id']}/file"
    dl_url = (rel_url if rel_url.startswith("http") else f"{HNMUSE_URL}{rel_url}")
    dl_url += ("&" if "?" in dl_url else "?") + "download=true"

    raw_dir = _dir(P, "_raw")
    os.makedirs(raw_dir, exist_ok=True)
    raw_dst = os.path.join(raw_dir, f"{job_id}_{name}.mp4")
    with requests.get(dl_url, headers=hdr, stream=True, timeout=180) as dr:
        if not dr.ok:
            sys.exit(f"muse download asset {vid.get('id')} failed: {_hnm_error(dr)}")
        with open(raw_dst + ".part", "wb") as fh:
            for chunk in dr.iter_content(1 << 20):
                if chunk:
                    fh.write(chunk)
    os.replace(raw_dst + ".part", raw_dst)
    return raw_dst, job


def cmd_make(P, args):
    if not args or args[0].startswith("--") or "--block" not in args or "--prompt" not in args:
        sys.exit('usage: doc.py <prj> muse make <name> --block <K..> --prompt "..." [--image <ref.png>] [--duration 10] [--timeout 1500] [--no-wait]')
    name = safe_name(args[0])
    block = _opt(args, "--block")
    prompt = (_opt(args, "--prompt") or "").strip()
    if not prompt:
        sys.exit("muse make: --prompt cannot be empty")
    img_p = _opt(args, "--image")
    dur_opt = _opt(args, "--duration")
    provider = _opt(args, "--provider", "muse_web")
    timeout_s = int(_opt(args, "--timeout", "1500"))
    no_wait = "--no-wait" in args

    db = _validate_slot(P, name, block)
    hdr = _hnm_headers()

    fields = [
        ("kind", (None, "img2video" if img_p else "video")),
        ("prompt", (None, prompt)),
        ("aspect_ratio", (None, "16:9")),
        ("count", (None, "1")),
        ("split_lines", (None, "false")),
        ("provider", (None, provider)),
    ]
    if dur_opt:
        fields.append(("duration", (None, str(dur_opt))))
    fh_img = None
    try:
        if img_p:
            full_img = img_p if os.path.isabs(img_p) else P.p(img_p)
            if not os.path.isfile(full_img):
                sys.exit(f"muse make: --image not found: {full_img}")
            mime = mimetypes.guess_type(full_img)[0] or "image/png"
            fh_img = open(full_img, "rb")
            fields.append(("images", (os.path.basename(full_img), fh_img, mime)))
        r = requests.post(f"{HNMUSE_URL}/api/v1/jobs", headers=hdr, files=fields, timeout=60)
    finally:
        if fh_img:
            fh_img.close()
    if not r.ok:
        sys.exit(f"muse make failed: {_hnm_error(r)}")
    created = r.json() or []
    job = created[0] if isinstance(created, list) and created else (created if isinstance(created, dict) else {})
    job_id = job.get("id")
    if not job_id:
        sys.exit(f"muse make: unexpected API response (no job id)")
    print(f"muse make: queued job {job_id} on {HNMUSE_URL} (16:9, cost={job.get('credit_cost', '?')} credit) for block {block}", flush=True)
    if no_wait:
        print(f"next: doc.py <prj> muse get {name} {job_id} --block {block}")
        return
    raw_dst, done_job = _hnm_wait_and_download(P, job_id, name, timeout_s=timeout_s)
    _ingest_clip(P, _db(P), raw_dst, name, block, prompt,
                 meta_extra={"job_id": job_id, "credit_cost": done_job.get("credit_cost"), "soft_prompt": done_job.get("soft_prompt")})


def cmd_get(P, args):
    if len(args) < 2 or args[0].startswith("--") or "--block" not in args:
        sys.exit("usage: doc.py <prj> muse get <name> <job_id> --block <K..> [--prompt \"...\"] [--timeout 1500]")
    name, job_id = safe_name(args[0]), int(args[1])
    block = _opt(args, "--block")
    timeout_s = int(_opt(args, "--timeout", "1500"))
    _validate_slot(P, name, block)
    raw_dst, done_job = _hnm_wait_and_download(P, job_id, name, timeout_s=timeout_s)
    prompt = _opt(args, "--prompt") or done_job.get("prompt") or f"hnmuse job {job_id}"
    _ingest_clip(P, _db(P), raw_dst, name, block, prompt,
                 meta_extra={"job_id": job_id, "credit_cost": done_job.get("credit_cost"), "soft_prompt": done_job.get("soft_prompt")})


def cmd_jobs(P, args):
    lim = int(_opt(args, "--limit", "10"))
    r = requests.get(f"{HNMUSE_URL}/api/v1/jobs", params={"limit": str(lim), "kind": "video"}, headers=_hnm_headers(), timeout=30)
    if not r.ok:
        sys.exit(f"muse jobs failed: {_hnm_error(r)}")
    rows = r.json() or []
    if not rows:
        print("muse jobs: none")
        return
    print(f"{'ID':>7}  {'STATUS':<11} {'PROG':>4}  {'AR':<5} {'CRED':>4}  {'CREATED':<16}  PROMPT / ERROR")
    for j in rows:
        note = (j.get("error") or j.get("prompt") or "").replace("\n", " ")[:72]
        print(f"{j.get('id', 0):>7}  {str(j.get('status', '')):<11} {int(j.get('progress') or 0):>3}%  "
              f"{str(j.get('aspect_ratio', '')):<5} {str(j.get('credit_cost', '')):>4}  {str(j.get('created_at', ''))[:16]:<16}  {note}")


def cmd_add(P, args):
    if len(args) < 2 or "--block" not in args or "--prompt" not in args:
        sys.exit('usage: doc.py <prj> muse add <raw.mp4> <name> --block <K..> --prompt "..."')
    raw, name = args[0], safe_name(args[1])
    block, prompt = _opt(args, "--block"), _opt(args, "--prompt")
    raw = raw if os.path.isabs(raw) else P.p(raw)
    if not os.path.exists(raw):
        sys.exit(f"muse add: no file {raw}")
    db = _validate_slot(P, name, block)
    _ingest_clip(P, db, raw, name, block, prompt)


def cmd_mark(P, args, state):
    if not args:
        sys.exit(f"usage: doc.py <prj> muse {state[:4]} <name>")
    name, why = safe_name(args[0]), " ".join(args[1:])
    db = _db(P)
    c = db["clips"].get(name) or sys.exit(f"muse: no clip {name} (muse list)")
    if state == "dropped":
        src = P.p(c["file"])
        if os.path.exists(src):
            os.makedirs(_dir(P, "unused"), exist_ok=True)
            shutil.move(src, _dir(P, "unused", os.path.basename(src)))
            c["file"] = f"02_B-Roll/muse/unused/{os.path.basename(src)}"
    c["state"] = state
    if why:
        c["note"] = why
    _save(P, db)
    _log(P, [datetime.date.today().isoformat(), f"{name}.mp4", c["block"], state, why or c["prompt"]])
    if state == "kept":
        print(f"muse keep: {name} -> name it in the VISUAL line of {c['block']}: file:02_B-Roll/muse/{name}.mp4 "
              f"(on screen <= {MAX_ON:.0f} s; generic shot, not under a line that names a place or person)")
    else:
        print(f"muse drop: {name} moved to 02_B-Roll/muse/unused/ (kept on disk)")


def cmd_list(P, args):
    db = _db(P)
    kept = [n for n, c in db["clips"].items() if c["state"] != "dropped"]
    for n, c in db["clips"].items():
        print(f"{c['state']:8} {n:28} {c['block']:6} {c['src']:>10}  {c['prompt'][:70]}")
    print(f"muse: {len(kept)}/{LIMIT} clips in the film" + (f", {sum(1 for n in kept if db['clips'][n]['state'] == 'review')} waiting for a look" if kept else ""))
    for w in check(P):
        print("warning:", w)
    if kept:
        print("remember (HANDOVER): YouTube - turn on the altered/synthetic content disclosure if a Muse clip looks like real footage")


def check(P):
    """warnings for the edit: Muse shots on screen longer than 4 s, Muse clips the script names that were never kept."""
    try:
        shots = P.load_out("edit.json")
    except Exception:
        return []
    db, out = _db(P), []
    for s in shots:
        src = s.get("src", "")
        if src.startswith("file:02_B-Roll/muse/"):
            n = os.path.splitext(os.path.basename(src))[0]
            if s["end"] - s["start"] > MAX_ON + 0.05:
                out.append(f"{src} on screen {s['end'] - s['start']:.1f}s at {s['start']:.1f}s (Muse max {MAX_ON:.0f}s: add a mark or a second picture)")
            if db["clips"].get(n, {}).get("state") != "kept":
                out.append(f"{src} is in the edit but not kept (muse keep {n} after looking at its check frames)")
    return out


def run(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    sub, rest = (args[0] if args else "list"), args[1:]
    if sub == "gaps":
        return cmd_gaps(P, rest)
    if sub == "make":
        return cmd_make(P, rest)
    if sub == "get":
        return cmd_get(P, rest)
    if sub == "jobs":
        return cmd_jobs(P, rest)
    if sub == "add":
        return cmd_add(P, rest)
    if sub in ("keep", "drop"):
        return cmd_mark(P, rest, "kept" if sub == "keep" else "dropped")
    if sub == "list":
        return cmd_list(P, rest)
    sys.exit(__doc__)
