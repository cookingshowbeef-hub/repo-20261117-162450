"""Finding and fetching pictures and sounds. Queries and Commons topics live in the project's media_spec.py:
  BROLL  = {set name: [search queries]}                       stock video searches (Pexels + Pixabay)
  TOPICS = {topic: ([queries], how many to keep, must-mention regex, min width)}   Wikimedia Commons photos

  doc.py <prj> search [<set>...|--all] [--mini N] [--full-sheets]  24h-cached search + parallel thumbs + 1536px mini_N.jpg
  doc.py <prj> pick px:123=desc[@Place] [pb:45=... lk:sig_003=...] [--where "Place" ...]   add vetted clips to picks.json
  doc.py <prj> fetch                                               parallel CDN download using cached URLs (0 extra API calls)
  doc.py <prj> commons [topic ...]                                 rate-paced Commons photos -> 03_Images/commons/<topic>/ + manifest.json + sheets
  doc.py <prj> sheets [--per-topic]                                Vision-optimal 1536px boards + index.json + compact photos.tsv
  doc.py <prj> freesound list "q1" ["q2"...] [--dur min max] | freesound get <name> <id> | freesound get n1=id1 n2=id2...
Keys come from the environment or ~/.docpipe/keys.env (multi-key rotation supported) and are never printed.
"""
import glob, hashlib, json, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, requests
from .ctx import CACHE_DIR, key, keys

SEARCH_CACHE_DIR = os.path.join(CACHE_DIR, "media_search")
SEARCH_TTL_S = 24 * 3600


def _sheet(tiles, out, per=48, cols=6):
    blank = np.zeros_like(tiles[0])
    for s in range(0, len(tiles), per):
        part = tiles[s:s + per]; part += [blank] * (-len(part) % cols)
        cv2.imencode(".jpg", np.vstack([np.hstack(part[i:i + cols]) for i in range(0, len(part), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tofile(
            os.path.join(out, f"sheet_{s // per + 1}.jpg"))


def _mini_sheets(cands, out, per_query=4, cols=6, rows=6):
    """Vision-optimal 1536x972 mini sheets (6x6 tiles of 256x162, long edge <= 1568px -> 0 Claude downscale)."""
    byq = {}
    for cid, c in cands.items():
        byq.setdefault(c["q"], []).append(cid)
    order = []
    for q, ids in byq.items():
        px = [i for i in ids if i.startswith("px")]
        pb = [i for i in ids if i.startswith("pb")]
        mix = [x for pair in zip(px, pb) for x in pair] + px[len(pb):] + pb[len(px):]
        order += mix[:per_query]
    tiles = []
    for cid in order:
        p = os.path.join(out, cid.replace(":", "_") + ".jpg")
        im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR) if os.path.exists(p) else None
        if im is None:
            continue
        im = np.pad(cv2.resize(im, (256, 144), interpolation=cv2.INTER_AREA), ((0, 18), (0, 0), (0, 0)))
        cv2.putText(im, f"{cid} {cands[cid]['q'][:18]}", (3, 157), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(im)
    for fn in os.listdir(out):
        if fn.startswith("mini_") and fn.endswith(".jpg"):
            try:
                os.remove(os.path.join(out, fn))
            except OSError:
                pass
    if not tiles:
        return 0, 0
    per = cols * rows
    for k in range(0, len(tiles), per):
        part = tiles[k:k + per] + [np.zeros_like(tiles[0])] * (-len(tiles[k:k + per]) % cols)
        grid = np.vstack([np.hstack(part[i:i + cols]) for i in range(0, len(part), cols)])
        cv2.imencode(".jpg", grid, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tofile(os.path.join(out, f"mini_{k // per + 1}.jpg"))
    return len(tiles), -(-len(tiles) // per)


def _cache_path(provider, query):
    os.makedirs(SEARCH_CACHE_DIR, exist_ok=True)
    h = hashlib.sha1(f"{provider}:{query.strip().lower()}".encode("utf-8")).hexdigest()[:20]
    return os.path.join(SEARCH_CACHE_DIR, f"{provider}_{h}.json")


def _read_cache(provider, query):
    p = _cache_path(provider, query)
    if os.path.exists(p) and (time.time() - os.path.getmtime(p)) < SEARCH_TTL_S:
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            return None
    return None


def _write_cache(provider, query, payload):
    p = _cache_path(provider, query)
    tmp = f"{p}.{os.getpid()}.tmp"
    try:
        json.dump(payload, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
        os.replace(tmp, p)
    except OSError:
        pass


class _KeyPool:
    def __init__(self, provider, pool):
        self.provider = provider
        self.pool = list(pool)
        self.idx = 0
        self.dead = set()
        self.lock = threading.Lock()
        self.warned = False

    def active(self):
        with self.lock:
            if not self.pool or len(self.dead) >= len(self.pool):
                return None
            for _ in range(len(self.pool)):
                k = self.pool[self.idx % len(self.pool)]
                if k not in self.dead:
                    return k
                self.idx += 1
            return None

    def mark_throttled(self, bad_key):
        with self.lock:
            self.dead.add(bad_key)
            self.idx += 1
            rem = len(self.pool) - len(self.dead)
            if rem > 0:
                print(f"  ! {self.provider}: key throttled (429), rotating to backup key ({rem} remaining)", flush=True)
            elif not self.warned:
                self.warned = True
                print(f"  ! {self.provider}: all configured key(s) throttled (429); continuing with remaining sources", flush=True)


def search(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    spec = P.spec("media_spec")
    mini_n = 4
    full_sheets = "--full-sheets" in args
    no_cache = "--no-cache" in args
    clean_args = []
    it = iter(args)
    for a in it:
        if a == "--mini":
            nxt = next(it, "4")
            mini_n = int(nxt)
        elif a in ("--full-sheets", "--no-cache"):
            continue
        else:
            clean_args.append(a)
    if "--all" in clean_args or "all" in clean_args or not clean_args:
        if not clean_args:
            sys.exit("search needs set name(s) or --all from media_spec.BROLL: " + ", ".join(spec.BROLL))
        set_names = list(spec.BROLL.keys())
    else:
        set_names = []
        for a in clean_args:
            for part in a.split(","):
                s = part.strip()
                if s:
                    if s not in spec.BROLL:
                        sys.exit(f"unknown BROLL set {s!r}; available: {', '.join(spec.BROLL)}")
                    if s not in set_names:
                        set_names.append(s)

    seen_p = P.p("02_B-Roll", "candidates", "seen.json")
    seen = set(json.load(open(seen_p, encoding="utf-8"))) if os.path.exists(seen_p) else set()
    picks = P.load("02_B-Roll", "candidates", "picks.json", default={"pexels": {}, "pixabay": {}})
    seen |= {f"px:{k}" for k in picks.get("pexels", {})} | {f"pb:{k}" for k in picks.get("pixabay", {})}

    pex_pool = _KeyPool("Pexels", keys("PEXELS_API_KEY", required=False))
    pix_pool = _KeyPool("Pixabay", keys("PIXABAY_API_KEY", required=False))
    if not pex_pool.pool and not pix_pool.pool:
        key("PEXELS_API_KEY")  # triggers standard missing-key error

    tls = threading.local()

    def _sess():
        s = getattr(tls, "s", None)
        if s is None:
            s = tls.s = requests.Session()
            s.headers["User-Agent"] = "DocPipeline/4.5"
        return s

    def _query_pexels(q):
        if not no_cache:
            cached = _read_cache("pexels", q)
            if cached is not None:
                return cached
        while True:
            k = pex_pool.active()
            if not k:
                return []
            try:
                r = _sess().get("https://api.pexels.com/videos/search", headers={"Authorization": k},
                                params={"query": q, "per_page": 15}, timeout=25)
                if r.status_code == 429:
                    pex_pool.mark_throttled(k)
                    continue
                if r.status_code != 200:
                    return []
                vids = r.json().get("videos", [])
                _write_cache("pexels", q, vids)
                return vids
            except requests.RequestException:
                return []

    def _query_pixabay(q):
        if not no_cache:
            cached = _read_cache("pixabay", q)
            if cached is not None:
                return cached
        while True:
            k = pix_pool.active()
            if not k:
                return []
            try:
                r = _sess().get("https://pixabay.com/api/videos/",
                                params={"key": k, "q": q, "per_page": 15, "video_type": "film"}, timeout=25)
                if r.status_code == 429:
                    pix_pool.mark_throttled(k)
                    continue
                if r.status_code != 200:
                    return []
                hits = r.json().get("hits", [])
                _write_cache("pixabay", q, hits)
                return hits
            except requests.RequestException:
                return []

    for name in set_names:
        Q = spec.BROLL[name]
        out = P.p("02_B-Roll", "candidates", name)
        os.makedirs(out, exist_ok=True)

        def _fetch_q(q):
            return q, _query_pexels(q), _query_pixabay(q)

        with ThreadPoolExecutor(max_workers=4) as ex:
            q_results = list(ex.map(_fetch_q, Q))

        cands = {}
        for q, px_vids, pb_hits in q_results:
            for v in px_vids:
                files = sorted((f for f in v.get("video_files", []) if f.get("width")), key=lambda f: f["width"])
                hd = [dict(link=f["link"], width=f["width"], height=f.get("height") or 0) for f in files if f["width"] >= 1920 and f.get("link")]
                cid = f"px:{v['id']}"
                if cid in seen or not hd:
                    continue
                pics = v.get("video_pictures") or []
                cands.setdefault(cid, dict(
                    q=q, slug=re.sub(r"https://www.pexels.com/video/|-\d+/?$", "", v["url"]),
                    user=(v.get("user") or {}).get("name", ""), dur=v.get("duration", 0),
                    thumb=pics[len(pics) // 2]["picture"] if pics else None,
                    page_url=v.get("url", ""), files=hd,
                ))
            for h in pb_hits:
                big = (h.get("videos") or {}).get("large") or {}
                cid = f"pb:{h['id']}"
                if cid in seen or (big.get("width") or 0) < 1920 or not big.get("url"):
                    continue
                cands.setdefault(cid, dict(
                    q=q, slug=h.get("tags", ""), user=h.get("user", ""), dur=h.get("duration", 0),
                    thumb=((h.get("videos") or {}).get("medium") or {}).get("thumbnail") or big.get("thumbnail"),
                    page_url=h.get("pageURL", ""), url=big["url"], width=big["width"],
                ))

        def _dl_thumb(item):
            cid, c = item
            p = os.path.join(out, cid.replace(":", "_") + ".jpg")
            if c.get("thumb") and not os.path.exists(p):
                try:
                    r = _sess().get(c["thumb"], timeout=25)
                    if r.status_code == 200:
                        open(p, "wb").write(r.content)
                except requests.RequestException:
                    pass

        with ThreadPoolExecutor(max_workers=12) as ex:
            list(ex.map(_dl_thumb, list(cands.items())))

        json.dump(cands, open(os.path.join(out, "candidates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        seen |= set(cands)
        json.dump(sorted(seen), open(seen_p, "w", encoding="utf-8"))

        if full_sheets:
            tiles = []
            for cid, c in cands.items():
                p = os.path.join(out, cid.replace(":", "_") + ".jpg")
                im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR) if os.path.exists(p) else None
                if im is None:
                    continue
                im = np.pad(cv2.resize(im, (320, 180)), ((0, 22), (0, 0), (0, 0)))
                cv2.putText(im, f"{cid} {c['slug'][:24]}", (3, 196), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1, cv2.LINE_AA)
                tiles.append(im)
            if tiles:
                _sheet(tiles, out)

        nt, ns = _mini_sheets(cands, out, per_query=mini_n)
        print(f"{name:16s} {len(cands):3d} new candidates -> {ns} mini sheet(s) ({nt} tiles, 1536px) in {out}", flush=True)


def pick(P, args):
    """Supports repeatable `--where Place` blocks AND inline `@Place` suffix (`px:123="street"@Yakutsk`)."""
    path = P.p("02_B-Roll", "candidates", "picks.json")
    d = P.load("02_B-Roll", "candidates", "picks.json", default={"pexels": {}, "pixabay": {}})
    kinds = {"px": "pexels", "pb": "pixabay", "lk": "local"}
    # Backward compat: if `--where X` appears once at the very end, apply X as default where for preceding items
    default_where = "generic"
    if "--where" in args:
        first_idx = args.index("--where")
        if first_idx > 0 and args.count("--where") == 1 and first_idx == len(args) - 2:
            default_where = args[first_idx + 1]
            args = args[:first_idx]
    cur_where = default_where
    n, places = 0, set()
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--where":
            if i + 1 >= len(args):
                sys.exit("--where needs a location tag (e.g. --where generic)")
            cur_where = args[i + 1]
            i += 2
            continue
        code, _, use = a.partition("=")
        item_where = cur_where
        if "@" in use:
            base_use, _, tail_where = use.rpartition("@")
            if tail_where.strip():
                use, item_where = base_use, tail_where.strip()
        if ":" not in code or code.split(":", 1)[0] not in kinds:
            sys.exit(f"bad pick {a!r}: expected px:<id>=use[@Place], pb:<id>=use[@Place], or lk:<file>=use[@Place]")
        kind, vid = code.split(":", 1)
        d.setdefault(kinds[kind], {})[vid] = [use or "?", item_where]
        places.add(item_where)
        n += 1
        i += 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{n} picks saved ({', '.join(sorted(places)) or cur_where})")


def fetch(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    picks = P.load("02_B-Roll", "candidates", "picks.json")
    pex_pool = _KeyPool("Pexels", keys("PEXELS_API_KEY", required=False))
    pix_pool = _KeyPool("Pixabay", keys("PIXABAY_API_KEY", required=False))

    # Build lookup from all candidates.json files so fetch uses 0 extra API calls whenever URLs were cached at search time
    cand_index = {}
    croot = P.p("02_B-Roll", "candidates")
    if os.path.isdir(croot):
        for cp in sorted(glob.glob(os.path.join(glob.escape(croot), "*", "candidates.json"))):
            try:
                for cid, meta in json.load(open(cp, encoding="utf-8")).items():
                    cand_index.setdefault(cid, meta)
            except Exception:
                pass

    tls = threading.local()

    def _sess():
        s = getattr(tls, "s", None)
        if s is None:
            s = tls.s = requests.Session()
            s.headers["User-Agent"] = "DocPipeline/4.5"
        return s

    def api_get(provider, url, params=None):
        pool = pex_pool if provider == "pexels" else pix_pool
        for wait in (10, 25, 45, 90):
            k = pool.active()
            if not k:
                if provider == "pexels" and pex_pool.pool:
                    k = pex_pool.pool[0]
                elif provider == "pixabay" and pix_pool.pool:
                    k = pix_pool.pool[0]
                else:
                    key("PEXELS_API_KEY" if provider == "pexels" else "PIXABAY_API_KEY")
            hdrs = {"Authorization": k} if provider == "pexels" else {}
            prms = dict(params or {})
            if provider == "pixabay":
                prms["key"] = k
            r = _sess().get(url, headers=hdrs, params=prms, timeout=30)
            if r.status_code != 429:
                r.raise_for_status()
                return r.json()
            pool.mark_throttled(k)
            if pool.active():
                continue
            print(f"   {provider} 429, waiting {wait}s", flush=True)
            time.sleep(wait)
        r.raise_for_status()

    def stream(url, dst):
        with _sess().get(url, stream=True, timeout=180) as r:
            r.raise_for_status()
            tmp = f"{dst}.{threading.get_ident()}.part"
            with open(tmp, "wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    fh.write(chunk)
        os.replace(tmp, dst)

    def height(path):
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                            "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split()
        o = o[0].strip(",") if o else ""
        return int(o) if o.isdigit() else 0

    man_lock = threading.Lock()
    for kind in ("pexels", "pixabay"):
        out = P.p("02_B-Roll", kind)
        os.makedirs(out, exist_ok=True)
        mpath = os.path.join(out, "manifest.json")
        man = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {}
        todo = [(vid, use, where) for vid, (use, where) in picks.get(kind, {}).items()
                if not (vid in man and os.path.exists(os.path.join(out, man[vid]["file"])))]
        if not todo:
            continue

        def _fetch_one(item):
            vid, use, where = item
            cid = f"{'px' if kind == 'pexels' else 'pb'}:{vid}"
            cmeta = cand_index.get(cid)
            try:
                if kind == "pexels":
                    files = (cmeta or {}).get("files")
                    user = (cmeta or {}).get("user") or ""
                    page = (cmeta or {}).get("page_url") or ""
                    if not files or not page:
                        v = api_get("pexels", f"https://api.pexels.com/videos/videos/{vid}")
                        files = sorted((f for f in v["video_files"] if (f.get("width") or 0) >= 1920), key=lambda f: f["width"])
                        user, page = v["user"]["name"], v["url"]
                    url, w = files[0]["link"], files[0]["width"]
                    slug = re.sub(r"https://www.pexels.com/video/|-?\d+/?$", "", page).strip("/") or "clip"
                    name = f"{vid}_{slug[:50]}.mp4"
                    dst = os.path.join(out, name)
                    try:
                        stream(url, dst)
                    except requests.HTTPError:
                        v = api_get("pexels", f"https://api.pexels.com/videos/videos/{vid}")
                        files = sorted((f for f in v["video_files"] if (f.get("width") or 0) >= 1920), key=lambda f: f["width"])
                        url, w, user, page = files[0]["link"], files[0]["width"], v["user"]["name"], v["url"]
                        stream(url, dst)
                    for f in files[1:]:
                        if height(dst) >= 1080:
                            break
                        stream(f["link"], dst)
                        w = f["width"]
                else:
                    url = (cmeta or {}).get("url")
                    w = (cmeta or {}).get("width")
                    user = (cmeta or {}).get("user") or ""
                    page = (cmeta or {}).get("page_url") or ""
                    tags = (cmeta or {}).get("slug") or ""
                    if not url or not page:
                        h = api_get("pixabay", "https://pixabay.com/api/videos/", params={"id": vid})["hits"][0]
                        big = h["videos"]["large"]
                        url, w, user, page, tags = big["url"], big["width"], h["user"], h["pageURL"], h["tags"]
                    slug = re.sub(r"[^a-z0-9]+", "-", tags.lower())[:40].strip("-") or "clip"
                    name = f"{vid}_{slug[:50]}.mp4"
                    dst = os.path.join(out, name)
                    try:
                        stream(url, dst)
                    except requests.HTTPError:
                        h = api_get("pixabay", "https://pixabay.com/api/videos/", params={"id": vid})["hits"][0]
                        big = h["videos"]["large"]
                        url, w, user, page = big["url"], big["width"], h["user"], h["pageURL"]
                        stream(url, dst)
                entry = dict(file=name, user=user, url=page, width=w, use=use, where=where,
                             licence="Pexels License" if kind == "pexels" else "Pixabay Content License")
                with man_lock:
                    man[vid] = entry
                    json.dump(man, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(f"{kind} {vid} {w}px {name[:60]}", flush=True)
            except Exception as e:
                print(f"{kind} {vid} FAILED {type(e).__name__}", flush=True)

        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(_fetch_one, todo))


FREE = re.compile(r"^(public domain|pd|cc0|cc by(-sa)? \d|cc-by(-sa)?-\d)", re.I)
clean = lambda html: re.sub(r"<[^>]+>", "", html or "").strip()


def commons(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    spec = P.spec("media_spec")
    root = P.p("03_Images", "commons")
    os.makedirs(root, exist_ok=True)
    ua = P.cfg["commons_user_agent"]
    has_contact = False
    try:
        contact = key("COMMONS_CONTACT")
        ua = ua.replace(") ", f"; {contact}) ", 1)
        has_contact = True
    except SystemExit:
        pass
    API = "https://commons.wikimedia.org/w/api.php"
    tls = threading.local()
    rate_lock = threading.Lock()
    last_dl = [0.0]
    min_interval = 0.65 if has_contact else 1.0

    def _sess():
        s = getattr(tls, "s", None)
        if s is None:
            s = tls.s = requests.Session()
            s.headers["User-Agent"] = ua
        return s

    def get_api(params):
        ckey = json.dumps(params, sort_keys=True)
        cached = _read_cache("commons", ckey)
        if cached is not None:
            return cached
        for attempt in range(6):
            r = _sess().get(API, params=params, timeout=40)
            if r.status_code == 429:
                time.sleep(15 * (attempt + 1)); continue
            r.raise_for_status()
            time.sleep(0.35)
            j = r.json()
            _write_cache("commons", ckey, j)
            return j
        raise RuntimeError("Commons kept rate-limiting")

    def dl_photo(cand):
        with rate_lock:
            wait = min_interval - (time.time() - last_dl[0])
            if wait > 0:
                time.sleep(wait)
            last_dl[0] = time.time()
        for attempt in range(4):
            try:
                a = _sess().get(cand["url"], timeout=120)
            except requests.RequestException:
                return False
            if a.status_code != 429:
                break
            wait = int(a.headers.get("retry-after") or 60) + 10
            print(f"   throttled, waiting {wait}s", flush=True)
            time.sleep(wait)
        if a.status_code != 200:
            return False
        open(cand["dst"], "wb").write(a.content)
        return True

    mpath = os.path.join(root, "manifest.json")
    manifest = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {}
    for topic, (queries, keep, must, minw) in spec.TOPICS.items():
        if args and topic not in args:
            continue
        os.makedirs(os.path.join(root, topic), exist_ok=True)
        got = sum(1 for v in manifest.values() if v["topic"] == topic)
        seen_names = set(manifest.keys())
        used_safes = {os.path.basename(v["file"]) for v in manifest.values() if v["topic"] == topic}
        pending = []
        for q in queries:
            if got + len(pending) >= keep:
                break
            j = get_api({"action": "query", "generator": "search", "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": 40,
                         "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1920, "format": "json"})
            for p in sorted(j.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
                if got + len(pending) >= keep:
                    break
                ii = (p.get("imageinfo") or [{}])[0]
                m = ii.get("extmetadata", {})
                lic, name = clean(m.get("LicenseShortName", {}).get("value")), p["title"][5:]
                desc = clean(m.get("ImageDescription", {}).get("value"))
                if not re.search(must, name + " " + desc + " " + clean(m.get("Categories", {}).get("value")), re.I):
                    continue
                if name in seen_names or ii.get("mime") not in ("image/jpeg", "image/png") or ii.get("width", 0) < minw or not FREE.match(lic):
                    continue
                seen_names.add(name)
                url = ii["url"] if ii["width"] <= 1920 else (ii.get("thumburl") or ii["url"])
                base, ext = os.path.splitext(name)
                safe = re.sub(r"[^\w-]+", "_", base)[:60] + ext.lower()
                if safe in used_safes or os.path.exists(os.path.join(root, topic, safe)):
                    safe = re.sub(r"[^\w-]+", "_", base)[:50] + f"_{p.get('pageid', got + len(pending))}" + ext.lower()
                used_safes.add(safe)
                pending.append(dict(
                    name=name, url=url, dst=os.path.join(root, topic, safe),
                    entry=dict(topic=topic, file=f"{topic}/{safe}", author=clean(m.get("Artist", {}).get("value"))[:120],
                               licence=lic, page=ii.get("descriptionurl"), width=ii["width"], height=ii["height"],
                               date=clean(m.get("DateTimeOriginal", {}).get("value"))[:40], description=desc[:300]),
                ))
        if pending:
            workers = 2 if has_contact else 1
            with ThreadPoolExecutor(max_workers=workers) as ex:
                ok_flags = list(ex.map(dl_photo, pending))
            for cand, ok in zip(pending, ok_flags):
                if ok:
                    manifest[cand["name"]] = cand["entry"]
                    got += 1
            json.dump(manifest, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{topic:18s} {got:3d} images", flush=True)
    sheets(P, [])


def sheets(P, args):
    """Vision-optimal 1536px boards (4 cols x max 5 rows = 1536x1350, 0 server downscale) + index.json + compact photos.tsv.
    Pass --per-topic to also write legacy <topic>.jpg files."""
    R = P.p("03_Images", "commons")
    mp = os.path.join(R, "manifest.json")
    if not os.path.exists(mp):
        return print("0 photos (no manifest.json)")
    M = json.load(open(mp, encoding="utf-8"))
    sdir = os.path.join(R, "sheets")
    os.makedirs(sdir, exist_ok=True)
    per_topic = "--per-topic" in args

    idx, by, flat = {}, {}, []
    for t, m in M.items():
        by.setdefault(m["topic"], []).append(t)
    for topic, titles in by.items():
        for n, t in enumerate(titles):
            code = f"{topic}#{n}"
            idx[code] = t
            flat.append((code, topic, n, t, M[t]))

    def _make_tile(item):
        code, topic, n, t, meta = item
        fp = os.path.join(R, meta["file"])
        im = cv2.imdecode(np.fromfile(fp, np.uint8), cv2.IMREAD_COLOR) if os.path.exists(fp) else None
        ok = im is not None
        if not ok:
            print(f"  {code} unreadable, do not use: {meta['file']}")
            im = np.full((244, 384, 3), 60, np.uint8)
        s = min(384 / im.shape[1], 244 / im.shape[0])
        im = cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))), interpolation=cv2.INTER_AREA)
        tile = np.zeros((270, 384, 3), np.uint8)
        tile[:im.shape[0], :im.shape[1]] = im
        cv2.putText(tile, f"{code} {t[:34]}", (4, 262), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1, cv2.LINE_AA)
        return code, tile, ok

    with ThreadPoolExecutor(max_workers=6) as ex:
        built = list(ex.map(_make_tile, flat))

    for fn in os.listdir(sdir):
        if fn.startswith("board_") and fn.endswith(".jpg"):
            try:
                os.remove(os.path.join(sdir, fn))
            except OSError:
                pass

    all_tiles = [b[1] for b in built]
    cols, per_board = 4, 20  # 4x5 of 384x270 = 1536 x 1350 (<= 1568px, crisp labels)
    n_boards = 0
    if all_tiles:
        blank = np.zeros_like(all_tiles[0])
        for s in range(0, len(all_tiles), per_board):
            part = all_tiles[s:s + per_board] + [blank] * (-len(all_tiles[s:s + per_board]) % cols)
            grid = np.vstack([np.hstack(part[i:i + cols]) for i in range(0, len(part), cols)])
            n_boards += 1
            cv2.imencode(".jpg", grid, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tofile(os.path.join(sdir, f"board_{n_boards:02d}.jpg"))

    if per_topic:
        tile_map = {b[0]: b[1] for b in built}
        for topic, titles in by.items():
            tt = [tile_map[f"{topic}#{n}"] for n in range(len(titles))]
            tt += [np.zeros_like(tt[0])] * (-len(tt) % 4)
            cv2.imencode(".jpg", np.vstack([np.hstack(tt[i:i + 4]) for i in range(0, len(tt), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tofile(
                os.path.join(sdir, f"{topic}.jpg"))

    tsv_lines = ["code\tsize\ttitle\tdescription"]
    for (code, topic, n, t, meta), (_, _, ok) in zip(flat, built):
        if not ok:
            continue
        desc = re.sub(r"[\r\n\t]+", " ", (meta.get("description") or "")).strip()[:90]
        tsv_lines.append(f"{code}\t{meta.get('width', 0)}x{meta.get('height', 0)}\t{t[:70]}\t{desc}")
    open(os.path.join(sdir, "photos.tsv"), "w", encoding="utf-8").write("\n".join(tsv_lines) + "\n")
    json.dump(idx, open(os.path.join(sdir, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(idx)} photos across {len(by)} topics -> {n_boards} board(s) (1536px) + photos.tsv in {sdir}")


def freesound(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args or args[0] not in ("list", "get") or len(args) < 2:
        sys.exit('usage: doc.py <prj> freesound list "<q1>" ["<q2>"...] [--dur min max] | freesound get <name> <id> | freesound get n1=id1 n2=id2...')
    K = key("FREESOUND_API_KEY")
    lib = P.p("07_Audio", "freesound"); os.makedirs(lib, exist_ok=True)
    S = requests.Session()
    F = "id,name,username,duration,license,url,num_downloads,avg_rating,num_ratings,previews,tags,description"
    if args[0] == "list":
        rest = list(args[1:])
        mind, maxd = 1.0, 240.0
        if "--dur" in rest:
            di = rest.index("--dur")
            mind, maxd = float(rest[di + 1]), float(rest[di + 2])
            rest = rest[:di] + rest[di + 3:]
        elif len(rest) == 3 and all(re.fullmatch(r"\d+(?:\.\d+)?", x) for x in rest[1:]):
            mind, maxd, rest = float(rest[1]), float(rest[2]), [rest[0]]
        sc = lambda x: x["num_downloads"] ** 0.5 * (1 + (x["avg_rating"] or 3) / 5) * (1 if x["num_ratings"] >= 2 else 0.6)
        cap = 8 if len(rest) > 1 else 12
        for q in rest:
            if len(rest) > 1:
                print(f"=== freesound: {q} ===")
            r = S.get("https://freesound.org/apiv2/search/text/",
                      params={"query": q, "filter": f'license:"Creative Commons 0" duration:[{mind} TO {maxd}]',
                              "fields": F, "page_size": 40, "token": K}, timeout=40)
            r.raise_for_status()
            for x in sorted(r.json().get("results", []), key=sc, reverse=True)[:cap]:
                print(f'{x["id"]:>8} {x["duration"]:6.1f}s {x["num_downloads"]:6d}dl  {x["name"][:55]}  [{",".join(x["tags"][:7])}]')
        return

    rest = list(args[1:])
    if all("=" in a for a in rest):
        pairs = [a.split("=", 1) for a in rest]
    elif len(rest) >= 2 and len(rest) % 2 == 0:
        pairs = [(rest[i], rest[i + 1]) for i in range(0, len(rest), 2)]
    else:
        sys.exit('usage: doc.py <prj> freesound get <name> <id>  OR  freesound get name1=id1 name2=id2...')

    mp = os.path.join(lib, "manifest.json")
    man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
    lock = threading.Lock()

    def _dl_sfx(pair):
        name, sid = pair
        r = requests.get(f"https://freesound.org/apiv2/sounds/{sid}/", params={"token": K, "fields": F}, timeout=40)
        r.raise_for_status(); x = r.json()
        if "Creative Commons 0" not in x["license"] and "publicdomain/zero" not in x["license"]:
            sys.exit(f"{sid} is not CC0: {x['license']}")
        a = requests.get(x["previews"]["preview-hq-mp3"], timeout=180); a.raise_for_status()
        open(os.path.join(lib, name + ".mp3"), "wb").write(a.content)
        with lock:
            man[name] = dict(id=x["id"], name=x["name"], author=x["username"], license=x["license"], url=x["url"], duration=round(x["duration"], 1))
            json.dump(man, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("got", name, "<-", x["name"], f"({x['duration']:.1f}s)", flush=True)

    with ThreadPoolExecutor(max_workers=min(4, len(pairs))) as ex:
        list(ex.map(_dl_sfx, pairs))
