"""Find and download fonts by name, so the user can ask for any free font and Claude fetches it.

  doc.py fonts find <name>                                  closest families: category, Vietnamese yes/no, weights, licence
  doc.py fonts get "<Family>" [--weights 300,400,700] [--italic]
        -> templates/remotion/public/fonts/ (shared: any style.json can then name "fonts/<file>")
  doc.py <prj> fonts get "<Family>" [--slot display|body|editorial|data (V3) | sans|serif|mono (old films)] [--weights ...] [--italic] [--force]
        -> 04_Scripts_Code/fonts/ + film.json gfx.fonts.<slot> (and gfx.fonts_vi.<slot> for a Vietnamese film);
           then  doc.py <prj> gfx stills  shows it. Default: V3 film editorial (serif) / data (mono) / display; old film serif / mono / sans.
  doc.py <prj> fonts check                                  the film's four font roles, read from the font FILES: file present,
        Vietnamese letters (Vietnamese film), the weights the design asks for, licence (name table). Exit 1 on a problem.
        Stage 3 runs it before gfx_skills.json gets "status": "locked" (docs/NHAN_KICH_BAN.md).

Only open-licence fonts: the catalogue is Fontsource's (Google Fonts and other OFL fonts, cached for 7 days in
~/.docpipe/fontsource.json); the files are the full TTFs of github.com/google/fonts (every glyph in one file, as Remotion
and Premiere need). A font that is not there (a commercial font such as Helvetica or Gotham) cannot be downloaded:
`find` lists the closest free names, and Claude proposes a free look-alike instead.
A Vietnamese film needs a font with Vietnamese glyphs: `get` refuses one without them (--force to use it anyway).
Premiere's own text only sees fonts installed in Windows: right-click the downloaded .ttf > Install if it is wanted there.
"""
import difflib, json, os, re, subprocess, sys, time, urllib.request

CATALOGUE = "https://api.fontsource.org/v1/fonts"
CACHE = os.path.join(os.path.expanduser("~"), ".docpipe", "fontsource.json")
GOOGLE = "https://raw.githubusercontent.com/google/fonts/main/{dir}/{name}/{file}"
UA = {"User-Agent": "docpipe-fonts/1.0"}
FALLBACK = {"serif": '"Times New Roman", serif', "monospace": "monospace", "handwriting": "cursive"}
DEFAULT_WEIGHTS = [300, 400, 600, 700]
VI_PICKS = {   # well-made fonts with Vietnamese glyphs, offered when the asked one has none
    "sans-serif": ["Be Vietnam Pro", "Inter", "Montserrat", "Barlow", "Barlow Condensed", "Oswald", "Roboto Condensed", "Archivo"],
    "serif": ["Playfair Display", "Lora", "Noto Serif", "EB Garamond", "Cormorant Garamond", "Literata", "Source Serif 4"],
    "display": ["Anton", "Oswald", "Bungee", "Big Shoulders Display", "Saira Condensed", "Bebas Neue Pro"],
    "monospace": ["JetBrains Mono", "IBM Plex Mono", "Roboto Mono", "Space Mono"],
    "handwriting": ["Dancing Script", "Pacifico", "Caveat", "Patrick Hand"],
}
ALIKE = {   # commercial / system fonts -> free look-alikes in Google Fonts (first = closest)
    "helvetica": ["Inter", "Work Sans", "Roboto"], "helveticaneue": ["Inter", "Work Sans", "Roboto"], "arial": ["Inter", "Arimo"],
    "akzidenzgrotesk": ["Inter", "Work Sans"], "univers": ["Inter", "Roboto"], "sfpro": ["Inter"], "segoeui": ["Noto Sans", "Open Sans"],
    "futura": ["Jost", "Outfit"], "gotham": ["Montserrat", "Figtree"], "proximanova": ["Figtree", "Montserrat"],
    "avenir": ["Nunito Sans", "Figtree"], "avenirnext": ["Nunito Sans", "Figtree"], "din": ["Barlow", "Barlow Condensed"],
    "dinpro": ["Barlow", "Barlow Condensed"], "frutiger": ["Hind", "Noto Sans"], "gillsans": ["Lato", "Cabin"],
    "franklingothic": ["Libre Franklin"], "trajan": ["Cinzel"], "optima": ["Marcellus", "Tenor Sans"],
    "garamond": ["EB Garamond", "Cormorant Garamond"], "adobegaramond": ["EB Garamond"], "baskerville": ["Libre Baskerville"],
    "caslon": ["Libre Caslon Text"], "didot": ["Bodoni Moda", "Playfair Display"], "bodoni": ["Bodoni Moda"],
    "timesnewroman": ["Tinos", "Noto Serif"], "times": ["Tinos", "Noto Serif"], "georgia": ["Gelasio", "Noto Serif"],
    "rockwell": ["Roboto Slab", "Arvo"], "couriernew": ["Courier Prime", "Cousine"], "courier": ["Courier Prime"],
    "impact": ["Anton", "Oswald"], "knockout": ["Oswald", "Anton"], "tradegothic": ["Oswald", "Barlow Condensed"],
}


def _get(url, binary=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        data = r.read()
    return data if binary else data.decode("utf-8")


def catalogue(refresh=False):
    if not refresh and os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < 7 * 86400:
        return json.load(open(CACHE, encoding="utf-8"))
    data = json.loads(_get(CATALOGUE))
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(data, open(CACHE, "w", encoding="utf-8"))
    return data


norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def search(name, n=8):
    """(exact match or None, closest families; for a known commercial font its free look-alikes come first)."""
    cat, q = catalogue(), norm(name)
    exact = next((f for f in cat if norm(f["family"]) == q or f["id"] == name.lower()), None)
    by = {norm(f["family"]): f for f in cat}
    alike = [by[norm(a)] for a in ALIKE.get(q, ALIKE.get(re.sub(r"(lt|std|pro|bold|regular|light)$", "", q), [])) if norm(a) in by]
    if alike and not exact:
        return None, alike
    close = [by[k] for k in difflib.get_close_matches(q, list(by), n=n, cutoff=0.5)]
    close += [f for f in cat if q and q in norm(f["family"]) and f not in close]
    return exact, [f for f in close if f is not exact][:n]


def row(f):
    vi = "có" if "vietnamese" in f.get("subsets", []) else "KHÔNG"
    w = f.get("weights") or []
    return (f"{f['family']:<28} {f.get('category', ''):<12} tiếng Việt: {vi:<6} weight {min(w, default='?')}–{max(w, default='?')}"
            f"{' (variable)' if f.get('variable') else ''}  {f.get('license', '')}{'' if f.get('type') == 'google' else ' (ngoài Google Fonts)'}")


def google_files(f):
    """the font's files in github.com/google/fonts: [(url, filename, weight, style, axes)]."""
    name = norm(f["family"])
    for d in ("ofl", "apache", "ufl"):
        try:
            meta = _get(GOOGLE.format(dir=d, name=name, file="METADATA.pb"))
        except Exception:
            continue
        axes = {m.group(1): (float(m.group(2)), float(m.group(3)))
                for m in re.finditer(r'axes\s*\{\s*tag:\s*"(\w+)"\s*min_value:\s*([\d.]+)\s*max_value:\s*([\d.]+)', meta)}
        out = []
        for blk in re.findall(r"fonts\s*\{(.*?)\}", meta, re.S):
            fn = re.search(r'filename:\s*"([^"]+)"', blk).group(1)
            st = re.search(r'style:\s*"(\w+)"', blk).group(1)
            wt = int(re.search(r"weight:\s*(\d+)", blk).group(1))
            out.append((GOOGLE.format(dir=d, name=name, file=fn), fn, wt, st, axes if "[" in fn else {}))
        return out
    return []


def download(f, dest, weights=None, italic=False):
    """download the font into dest; returns the style.json "files" entries (file names relative to dest's parent)."""
    files = google_files(f)
    if not files:
        sys.exit(f"{f['family']}: không có trong github.com/google/fonts ({f.get('type')}, {f.get('license')}); "
                 f"tải tay từ https://fontsource.org/fonts/{f['id']} hoặc chọn font khác")
    styles = {"normal", "italic"} if italic else {"normal"}
    var = [x for x in files if x[4] and x[3] in styles]
    if var:                                            # one variable file covers every weight
        pick = var
    else:
        have = sorted({x[2] for x in files})
        want = weights or [w for w in DEFAULT_WEIGHTS if w in have] or [min(have, key=lambda w: abs(w - 400))]
        want = {min(have, key=lambda h: abs(h - w)) for w in want}
        pick = [x for x in files if x[2] in want and x[3] in styles]
    os.makedirs(dest, exist_ok=True)
    out = []
    for url, fn, wt, st, axes in pick:
        local = re.sub(r"\[([^\]]+)\]", lambda m: "-" + m.group(1).replace(",", "-"), fn)   # Name[wght].ttf -> Name-wght.ttf
        path = os.path.join(dest, local)
        if not os.path.exists(path):
            open(path, "wb").write(_get(url, binary=True))
        w = axes.get("wght")
        e = {"file": "fonts/" + local, "weight": f"{int(w[0])} {int(w[1])}" if w else str(wt)}
        if st == "italic":
            e["style"] = "italic"
        out.append(e)
        print(f"  {local}  ({e['weight']}{', italic' if st == 'italic' else ''})")
    return out


def _opts(args):
    o = dict(weights=None, italic="--italic" in args, force="--force" in args, slot=None, name=[])
    it = iter(args)
    for a in it:
        if a == "--weights":
            v = next(it, None) or sys.exit("--weights needs comma-separated weights (e.g. 400,700)")
            o["weights"] = [int(x) for x in v.split(",")]
        elif a == "--slot":
            o["slot"] = next(it, None) or sys.exit("--slot needs display|body|editorial|data")
        elif not a.startswith("--"):
            o["name"].append(a)
    o["name"] = " ".join(o["name"])
    return o


OPEN_LICENCE = re.compile(r"open font license|\bofl\b|apache|ubuntu font licen|\bufl\b|cc0|public domain", re.I)


def check(P):
    """the film's font roles checked on the files: present, Vietnamese letters, weights the design asks for, licence."""
    from .style import gfx, _font_path
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    from font_index import info
    g = gfx(P, roles=True)
    vi = str(P.cfg.get("voice", {}).get("language", "")).lower().startswith("vi")
    errs = [w for w in g.get("font_warnings") or [] if w.startswith(("FONT_NO_VI", "FONT_WEIGHT_MISSING", "FONT_ROLE_MISSING"))]
    for role, r in (g.get("font_roles") or {}).items():
        f = g["fonts"][role]
        files = [x for x in f.get("files") or []]
        if not files:
            errs.append(f"{role} {f['family']}: không có file font trong dự án hay thư viện (doc.py <prj> fonts get \"{f['family']}\" --slot {role})")
            continue
        for x in files:
            p = _font_path(P, x["file"])
            if not p:
                errs.append(f"{role} {f['family']}: thiếu file {x['file']} (doc.py <prj> fonts get)")
                continue
            i = info(p)
            lic = i["license"] if i["license"] != "unknown" else ""
            ok_lic = bool(OPEN_LICENCE.search(lic or "")) or lic.startswith("OFL")
            print(f"  {role:9} {f['family']:22} {os.path.basename(p):34} weight {i['weight']:8} "
                  f"VI {'có' if i['vietnamese'] else 'KHÔNG'}  {lic or 'không ghi giấy phép'}")
            if vi and not i["vietnamese"] and not x.get("style") == "italic":
                errs.append(f"{role} {f['family']}: file {os.path.basename(p)} thiếu chữ Việt {i['vi_missing']}")
            if not ok_lic:
                errs.append(f"{role} {f['family']}: giấy phép chưa xác minh dùng thương mại ({lic or 'file không ghi'}); "
                            f"không dùng cho phim, chọn font OFL / Apache")
    for e in errs:
        print("  LỖI " + e)
    print(f"{len(errs)} lỗi" + ("" if errs else ": font đạt, khoá được art direction"))
    sys.exit(1 if errs else 0)


def sync_roles(P):
    """Download any missing V3 role fonts declared in 04_Scripts_Code/gfx_skills.json in a single pass, then run check."""
    gsk_p = os.path.join(P.code, "gfx_skills.json")
    if not os.path.isfile(gsk_p):
        return check(P)
    gsk = json.load(open(gsk_p, encoding="utf-8"))
    fonts_cfg = gsk.get("fonts") or {}
    rem_pub = P.p("06_Graphics", "remotion", "public")
    code_fonts = os.path.join(P.code, "fonts")
    for role in ("display", "body", "editorial", "data"):
        spec = fonts_cfg.get(role)
        fam = spec.get("family") if isinstance(spec, dict) else (spec if isinstance(spec, str) else None)
        if not fam:
            continue
        files = (spec.get("files") if isinstance(spec, dict) else None) or []
        have_all = bool(files) and all(
            os.path.isfile(os.path.join(rem_pub, *(x.get("file") or "").split("/")))
            or os.path.isfile(os.path.join(code_fonts, os.path.basename(x.get("file") or "")))
            for x in files if x.get("file")
        )
        if not have_all:
            run(P, ["get", fam, "--slot", role])
    return check(P)


def run(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    if args[:1] == ["check"] and P is not None:
        return check(P)
    if args[:1] == ["sync"] and P is not None:
        return sync_roles(P)
    if not args or args[0] not in ("find", "get"):
        sys.exit(__doc__)
    o = _opts(args[1:])
    if not o["name"]:
        sys.exit("cho tên font, ví dụ:  doc.py fonts find playfair")
    exact, close = search(o["name"])
    if args[0] == "find" or not exact:
        if exact:
            print(row(exact))
        elif args[0] == "get":
            print(f"không có font miễn phí tên {o['name']!r} (font thương mại thì không tải được). "
                  + ("Bản miễn phí gần giống:" if norm(o["name"]) in ALIKE else "Tên gần nhất:"))
        for f in close:
            print(("  " if exact else "") + row(f))
        if args[0] == "get":
            sys.exit(1)
        return
    f = exact
    vi_film = P is not None and str(P.cfg.get("voice", {}).get("language", "")).lower().startswith("vi")
    has_vi = "vietnamese" in f.get("subsets", [])
    if vi_film and not has_vi and not o["force"]:
        picks = VI_PICKS.get(f.get("category"), VI_PICKS["sans-serif"])
        alts = [x for x in catalogue() if x["family"] in picks and "vietnamese" in x.get("subsets", [])]
        sys.exit(f"{f['family']} không có chữ tiếng Việt, phim này đọc tiếng Việt: dấu sẽ vỡ. Dùng --force nếu vẫn muốn, "
                 f"hoặc chọn font cùng loại có tiếng Việt: {', '.join(x['family'] for x in alts)}")
    dest = os.path.join(P.code, "fonts") if P else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                                   "templates", "remotion", "public", "fonts")
    print(f"{f['family']} ({f.get('category')}, {f.get('license')}, tiếng Việt: {'có' if has_vi else 'không'}) -> {dest}")
    files = download(f, dest, o["weights"], o["italic"])
    entry = {"family": f["family"], "fallback": FALLBACK.get(f.get("category"), "sans-serif"), "files": files}
    if P is None:
        print('style.json: "gfx": {"fonts": {"<sans|serif|mono>": ' + json.dumps(entry, ensure_ascii=False) + "}}")
        # the shared folder goes to the public repo: keep FONTS.json and OFL.txt (copyright notices) in step with its files
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "font_index.py"), dest],
                           capture_output=True, text=True, encoding="utf-8")
        print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("->", "!"))) or r.stderr.strip())
        return
    fp = os.path.join(P.code, "film.json")
    cfg = json.load(open(fp, encoding="utf-8"))
    cat = f.get("category")
    if str(cfg.get("gfx_routing") or "").lower() == "v3":   # V3 films: a font role (--slot display|body|editorial|data)
        slot = o["slot"] or ("editorial" if cat == "serif" else "data" if cat == "monospace" else "body" if cat == "sans-serif" else "display")
    else:                                                 # compat films keep the old slots
        slot = o["slot"] or ("serif" if cat == "serif" else "mono" if cat == "monospace" else "sans")
    g = cfg.setdefault("gfx", {})
    g.setdefault("fonts", {})[slot] = entry
    if has_vi:
        g.setdefault("fonts_vi", {})[slot] = entry     # the style's Vietnamese substitute for this slot must not win over it
    json.dump(cfg, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:
        from .ctx import Project
        from .style import write_gfx
        write_gfx(Project(P.root), strict=False)
    except Exception:
        pass
    print(f"film.json gfx.fonts.{slot} = {f['family']}" + (f" (+ fonts_vi.{slot})" if has_vi else "")
          + f". Tiếp:  doc.py <prj> gfx stills. Premiere text dùng font này thì cài vào Windows: chuột phải file .ttf > Install")
