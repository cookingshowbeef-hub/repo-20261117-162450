"""Music for the score: original cues from Suno (through the AI33 API) plus the house BGM library (244 tracks, 8 moods).

  doc.py <prj> music lib <words> [/ <words2>...] [--cat N] [--max S]   search the BGM library (use `/` to batch multiple queries)
  doc.py <prj> music make <cue> "<prompt>" [<cue2> "<prompt2>"...]      one or more instrumental Suno cues in parallel (~3,600 credits/cue)
  doc.py <prj> music get <cue> <task_id>                fetch a task that was still running when `make` gave up waiting
  doc.py <prj> music credits                            AI33 credit balance (shared with the narration voice) + this film's budget

Suno cues land straight in 07_Audio/music, so audio_spec.MUSIC names them like any library track ("suno_a5_famine_1.mp3").
Library tracks are named by their file name and copied in by `audio` from audio.library (DOCPIPE_LIBRARY) as before.
Each `make` returns two takes; listen to both, use one, and note the pick in HANDOVER.md.

Budget, so no one has to be asked mid-stage: `make` refuses (exit 2, nothing charged) when the AI33 balance is under one cue
(COST) or when this film's Suno spend (suno_manifest.json) plus one cue would pass film.json "budget": {"ai33_credits": N}.
No N = the style's rules.suno_cues maximum x COST. Refused -> take the cue from the library (`music lib`) and say so in HANDOVER.md.
"""
import json, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import requests
from .ctx import key, BGM_VAULT

_MAN_LOCK = threading.Lock()

API = "https://api.ai33.pro"
VAULT = BGM_VAULT                                     # DOCPIPE_BGM in ~/.docpipe/settings.env
SUFFIX = " Instrumental documentary underscore that sits under narration: no vocals, no humming, no choir words, no drop."
BROWSER = {"User-Agent": "Mozilla/5.0"}          # Suno's CDN answers 403 to python's default agent
COST = 4000                                           # one cue, rounded up (films 13-18: ~3,600)


def _ai33(method, path, body=None):
    r = requests.request(method, API + path, headers={"xi-api-key": key("AI33_API_KEY")}, json=body, timeout=60)
    r.raise_for_status()
    return r.json()


def lufs(path):
    out = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", out, re.M)
    return float(m[-1]) if m else None


def lib(P, args):
    cat = int(args[args.index("--cat") + 1]) if "--cat" in args else None
    mx = float(args[args.index("--max") + 1]) if "--max" in args else None
    skip = {i for i, a in enumerate(args) if a in ("--cat", "--max")} | {i + 1 for i, a in enumerate(args) if a in ("--cat", "--max")}
    tokens = [a for i, a in enumerate(args) if i not in skip]
    groups, cur = [], []
    for tok in tokens:
        if tok == "/":
            if cur:
                groups.append(cur); cur = []
        else:
            cur.append(tok.lower())
    if cur or not groups:
        groups.append(cur)
    C = json.load(open(os.path.join(VAULT, "bgm_vault_catalog.json"), encoding="utf-8"))
    limit_rows = 12 if len(groups) > 1 else 20
    for gi, words in enumerate(groups):
        if len(groups) > 1:
            print(f"=== query {gi + 1}: {' '.join(words) or '(all)'} ===")
        hits = []
        for n, c in enumerate(C["categories"], 1):
            if cat and n != cat:
                continue
            for t in c["tracks"]:
                if mx and t["duration_sec"] > mx:
                    continue
                feel, rest = t["feel"].lower(), " ".join((t["title"], t["instruments"], t["description"], c["folder_name"])).lower()
                sc = sum(3 * (w in feel) + (w in rest) for w in words) if words else 1
                if sc:
                    hits.append((sc, n, t))
        for sc, n, t in sorted(hits, key=lambda h: (-h[0], h[1], h[2]["index"]))[:limit_rows]:
            print(f'{n} {t["filename"]:<58} {t["duration"][3:]} {t["bpm"]:>3}bpm  {t["feel"][:60]}')
        print(f"{len(hits)} matches; use the file name in audio_spec.MUSIC (Kevin MacLeod, CC BY 4.0, credited automatically)")


def _save(P, cue, t, prompt=None):
    out = P.p("07_Audio", "music"); os.makedirs(out, exist_ok=True)
    urls = t["metadata"].get("all_audio_urls") or [t["metadata"]["audio_url"]]
    mp = os.path.join(out, "suno_manifest.json")
    downloaded = []
    for i, u in enumerate(urls, 1):
        name = f"suno_{cue}_{i}.mp3"
        a = requests.get(u, headers=BROWSER, timeout=180); a.raise_for_status()
        open(os.path.join(out, name), "wb").write(a.content)
        clips = (t["metadata"].get("suno_result") or {}).get("clips") or []
        clip = clips[i - 1] if i <= len(clips) else {}
        lv = lufs(os.path.join(out, name)) or 0
        downloaded.append((name, clip, lv))
    with _MAN_LOCK:
        man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
        for name, clip, lv in downloaded:
            man[name] = dict(cue=cue, task_id=t["id"], prompt=prompt or man.get(name, {}).get("prompt"), model=t["metadata"].get("major_model_version"),
                             duration=clip.get("duration"), credit_cost=t.get("credit_cost"), made=time.strftime("%Y-%m-%d"), source="Suno via AI33")
            print(f"  {name}  {clip.get('duration') or 0:.0f}s  {lv:.1f} LUFS", flush=True)
        json.dump(man, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _wait(tid, tries=60):
    for _ in range(tries):
        try:
            t = _ai33("GET", f"/v1/task/{tid}")
        except Exception as e:                   # AI33 answers 503 now and then while a task runs (film 14): keep polling
            print(f"  poll {tid[:8]}: {type(e).__name__}, retrying")
            time.sleep(10); continue
        if t.get("status") in ("done", "error", "failed", "cancelled", "canceled"):
            return t
        time.sleep(10)
    return None


def spent(P):
    """AI33 credits this film's Suno cues cost so far (both takes of a task share one charge)."""
    mp = P.p("07_Audio", "music", "suno_manifest.json")
    man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
    return sum({m.get("task_id"): m.get("credit_cost") or COST for m in man.values()}.values())


def limit(P):
    n = (P.cfg.get("budget") or {}).get("ai33_credits")
    return int(n) if n else max(P.cfg["rules"].get("suno_cues") or [6]) * COST


def check_budget(P, count=1):
    used, cap, bal = spent(P), limit(P), _ai33("GET", "/v1/credits")["credits"]
    need = count * COST
    if bal < need:
        print(f"BUDGET: AI33 balance {bal} is under {count} cue(s) ({need}). Nothing charged; use `music lib` for this cue.")
        sys.exit(2)
    if used + need > cap:
        print(f"BUDGET: this film has used {used} of {cap} AI33 credits for music; {count} more cue(s) ({need}) would pass it. "
              f"Nothing charged; use `music lib`, or raise film.json budget.ai33_credits.")
        sys.exit(2)
    print(f"budget: film {used}/{cap} credits, balance {bal} (requesting {count} cue(s))")


def make_batch(P, pairs):
    validated = []
    for cue, prompt in pairs:
        if not re.fullmatch(r"[a-z0-9_]+", cue):
            sys.exit(f"cue name {cue!r}: lowercase letters, digits and _ only (e.g. a5_famine)")
        full = prompt.strip().rstrip(".") + "." + SUFFIX
        if len(full) > 500:
            sys.exit(f"cue {cue}: prompt is {len(full)} chars with the house suffix; Suno takes 500")
        validated.append((cue, full))
    check_budget(P, count=len(validated))
    tasks = []
    for cue, full in validated:
        r = _ai33("POST", "/v1s/task/music-generation", {"create_mode": "simple", "make_instrumental": True, "gpt_description_prompt": full})
        print(f"task {r['task_id']} for {cue} (AI33 credits left before charge: {r.get('ec_remain_credits')})", flush=True)
        tasks.append((cue, full, r["task_id"]))

    def _poll_one(item):
        cue, full, tid = item
        t = _wait(tid)
        if t is None:
            return f"still running after 10 min; later: doc.py <prj> music get {cue} {tid}"
        if t["status"] != "done":
            return f"Suno {cue} {t['status']}: {t.get('error_message')} (reword or use the library)"
        print(f"done {cue}, {t.get('credit_cost')} credits", flush=True)
        _save(P, cue, t, full)
        return None

    with ThreadPoolExecutor(max_workers=min(4, len(tasks))) as ex:
        errs = [e for e in ex.map(_poll_one, tasks) if e]
    if errs:
        sys.exit("\n".join(errs))


def make(P, cue, prompt):
    return make_batch(P, [(cue, prompt)])


def run(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args:
        sys.exit(__doc__)
    if args[0] == "lib":
        return lib(P, args[1:])
    if args[0] == "credits":
        return print("AI33 credits:", _ai33("GET", "/v1/credits")["credits"], f"| this film's music: {spent(P)} of {limit(P)}")
    if args[0] == "make" and len(args) >= 2:
        rest = args[1:]
        if all("=" in a and re.match(r"^[a-z0-9_]+=", a) for a in rest):
            pairs = [a.split("=", 1) for a in rest]
            return make_batch(P, pairs)
        if len(rest) % 2 == 0:
            pairs = [(rest[i], rest[i + 1]) for i in range(0, len(rest), 2)]
            return make_batch(P, pairs)
    if args[0] == "get" and len(args) == 3:
        t = _wait(args[2], 1) or sys.exit("still running")
        if t["status"] != "done":
            sys.exit(f"task {t['status']}: {t.get('error_message')}")
        return _save(P, args[1], t)
    sys.exit(__doc__)
