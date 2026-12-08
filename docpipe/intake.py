"""Intake: the film card (phiếu phim) Claude fills from a script and asks the user to confirm before any project exists.

  doc.py intake <script> [--save phieu.json]      read the script (nothing is written unless --save), print the card and the
                                                   options for each question; --save writes the card as JSON to answer and pass on
  doc.py voices [vi|en] [words...] [--refresh]    AI33 voices (ElevenLabs + Vbee): id, name, gender, accent, preview;
                                                   voices earlier films used come first
  doc.py voices check <voice_id>                  is it a real AI33 voice id?
  doc.py new --intake phieu.json                  make the project from the answered card (folder, title, script, style, voice,
                                                   speed, budget); the card goes in as 04_Scripts_Code/PHIEU_PHIM.md + phieu_phim.json,
                                                   and its decisions open 05_Renders/HANDOVER.md

The card's keys (all of them are what Claude asks about; see docs/NHAN_KICH_BAN.md):
  language, voice {id, speed, name}, style (the FILM style: grade, pacing, sound, colour; suggested from the script:
  docpipe/looks.py), art_direction (the GRAPHICS direction, separate from the film style: "auto" = Claude reads the content and
  the documentary-graphics router picks the Graphics Skills, fonts and levels -> gfx_skills.json; or the user's own words),
  gfx_styles (graphics references, skill doc-gfx-styles), title, folder, narration (keep | light), visual_notes (true: [HÌNH] notes guide the
  b-roll), paid_stock, music_budget (AI33 credits, null = the style's default), run (now | chain | overnight), note.
The AI33 voice list is cached in ~/.docpipe/ai33_voices.json for a week.
"""
import glob, json, os, re, sys, time, unicodedata
from .ctx import PROJECTS, key

CACHE = os.path.join(os.path.expanduser("~"), ".docpipe", "ai33_voices.json")
PROVIDERS = ("elevenlabs", "vbee")
WPM = {"vi": (165, 195), "en": (120, 148)}          # words per minute of finished film (films 11-19: voice + pauses + act cards)
NARRATION_WORDS = ("documentary", "narrat", "broadcast", "storytell", "audiobook", "thuyết minh", "tài liệu", "kể chuyện",
                   "đọc truyện", "sách nói", "tin tức", "truyền cảm", "trầm")
KNOWN = {"vbee_n_hanoi_male_sizonguyen_education_vc": "Sizo Nguyễn - Vbee, Hà Nội, nam (\"mr cu\")"}
UNLISTED = "không có trong danh sách AI33 (giọng thư viện/clone?)"   # works for TTS but /v3/voices does not list it
VI_CHARS = set("ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ")


# ---------------------------------------------------------------- voices

def _fetch():
    import requests
    k = key("AI33_API_KEY")
    h = {"xi-api-key": k, "Authorization": k, "User-Agent": "AI33-Documentary/1.0"}
    out = []
    for prov in PROVIDERS:
        page = 1
        while page <= 40:
            j = requests.get("https://api.ai33.pro/v3/voices", params={"provider": prov, "page": page, "page_size": 100},
                             headers=h, timeout=30).json()
            out += [dict(v, provider=prov) for v in j.get("data") or []]
            if not (j.get("pagination") or {}).get("has_more"):
                break
            page += 1
    return out


def catalogue(refresh=False):
    """every AI33 voice of PROVIDERS, from the cache when it is under a week old."""
    if not refresh and os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < 7 * 86400:
        return json.load(open(CACHE, encoding="utf-8"))
    try:
        v = _fetch()
    except Exception as e:                           # offline / AI33 down: an old cache is better than nothing
        print(f"  (AI33 voice list unavailable: {type(e).__name__}; using the cache if any)", file=sys.stderr)
        return json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else []
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(v, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    return v


def lang_of(v):
    s = f"{v.get('language') or ''} {v.get('locale') or ''}".lower()
    if "vietnam" in s or s.split()[:1] == ["vi"]:
        return "vi"
    if "english" in s or s.startswith("en"):
        return "en"
    return (v.get("language") or "?")[:2].lower()


def used_voices():
    """{voice id: {"speed", "language", "films": [folder names, newest first]}} from the projects' film.json."""
    out = {}
    for f in sorted(glob.glob(os.path.join(PROJECTS, "*", "04_Scripts_Code", "film.json")), reverse=True):
        try:
            v = json.load(open(f, encoding="utf-8")).get("voice") or {}
        except (ValueError, OSError):
            continue
        if v.get("id"):
            e = out.setdefault(v["id"], dict(speed=v.get("speed"), language=v.get("language"), films=[]))
            e["films"].append(os.path.basename(os.path.dirname(os.path.dirname(f))))
    return out


def _film_no(name):
    m = re.match(r"(\d+)\.", name)
    return int(m.group(1)) if m else 0


def suggestions(language, n_new=2):
    """voices to offer for a language: those earlier films used (newest film first), then a few narration-like ones."""
    cat = {v["voice_id"]: v for v in catalogue()}
    used = used_voices()
    mine = sorted(((vid, u) for vid, u in used.items() if (u.get("language") or lang_of(cat.get(vid, {}))) == language),
                  key=lambda x: -max(map(_film_no, x[1]["films"])))
    out = [dict(id=vid, name=(cat.get(vid) or {}).get("name") or KNOWN.get(vid) or UNLISTED, speed=u.get("speed"),
                why="đã dùng: " + ", ".join(f.split(" - ")[0].split(" (")[0] for f in u["films"][:3])) for vid, u in mine]
    pool = [v for v in cat.values() if lang_of(v) == language and v["voice_id"] not in used]
    score = lambda v: sum(w in json.dumps(v, ensure_ascii=False).lower() for w in NARRATION_WORDS) + (v.get("gender") == "male") * 0.5
    for v in sorted(pool, key=lambda v: -score(v))[:n_new]:
        out.append(dict(id=v["voice_id"], name=v.get("name"), speed=0.95 if language == "en" else 0.9,
                        why=f"chưa dùng; {v.get('gender') or '?'}, {v.get('accent') or v.get('locale') or ''}".rstrip(", ")))
    return out


def voices(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    refresh = "--refresh" in args
    args = [a for a in args if a != "--refresh"]
    cat = catalogue(refresh)
    if args[:1] == ["check"]:
        vid = args[1] if len(args) > 1 else sys.exit("doc.py voices check <voice_id>")
        v = next((v for v in cat if v["voice_id"] == vid), None)
        if not v:
            u = used_voices().get(vid)
            if u:
                return print(f"{vid}: {KNOWN.get(vid) or UNLISTED}; phim trước đã dùng: {', '.join(u['films'][:3])}")
            sys.exit(f"{vid}: không có trong {len(cat)} giọng AI33 công khai và chưa phim nào dùng. Giọng thư viện/clone vẫn có thể chạy: "
                     f"nghe thử trên ai33.pro trước. Danh sách: doc.py voices vi | en")
        return print(f"{vid}: {v.get('name')} | {lang_of(v)} | {v.get('gender')} | {v.get('accent') or v.get('locale') or ''}\n  {v.get('preview_url') or ''}")
    lang = args[0] if args and len(args[0]) == 2 else None
    words = [a.lower() for a in (args[1:] if lang else args)]
    used = used_voices()
    rows = [v for v in cat if (not lang or lang_of(v) == lang)
            and all(w in json.dumps(v, ensure_ascii=False).lower() for w in words)]
    rows.sort(key=lambda v: (v["voice_id"] not in used, v["provider"], v.get("name") or ""))
    listed = {v["voice_id"] for v in cat}
    rows = [dict(voice_id=vid, name=KNOWN.get(vid) or UNLISTED, language=u.get("language"), provider="")
            for vid, u in used.items() if vid not in listed and (not lang or u.get("language") == lang)] + rows
    for v in rows[:60]:
        u = used.get(v["voice_id"])
        print(f"{'*' if u else ' '} {v['voice_id']:52} {(v.get('name') or '')[:36]:36} {lang_of(v)} {v.get('gender') or '':6} "
              f"{(v.get('accent') or v.get('locale') or '')[:12]}" + (f"  ← {', '.join(f.split(' (')[0] for f in u['films'][:2])}" if u else ""))
    print(f"{len(rows)} giọng{' (in 60)' if len(rows) > 60 else ''}; * = phim trước đã dùng. Nghe thử: doc.py voices check <id>")


# ---------------------------------------------------------------- reading a script

def read_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".md", ".txt"):
        return open(path, encoding="utf-8-sig").read()
    if ext == ".docx":
        import docx
        return "\n".join(p.text for p in docx.Document(path).paragraphs)
    return None                                     # .pdf and others: Claude reads it


def detect_language(text):
    letters = [c for c in text.lower() if c.isalpha()]
    return "vi" if letters and sum(c in VI_CHARS for c in letters) / len(letters) > 0.02 else "en"


def slug(text):
    t = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return "_".join(re.findall(r"[a-z0-9]+", t))[:40] or "film"


TS = re.compile(r"^\s*\d{1,2}:\d\d\s*[–-]\s*\d{1,2}:\d\d")


def analyse(path):
    """what the script itself says: language, title, words of narration, sections, visual notes, format."""
    text = read_text(path)
    a = dict(script=os.path.abspath(path), readable=text is not None)
    if text is None:
        return a
    lines = [l.rstrip() for l in text.splitlines()]
    engine = sum(l.startswith("## ") for l in lines) >= 2
    notes = [l for l in lines if re.match(r"\s*(\[|\*\*(VISUAL|GFX|SFX|MUSIC)\b)", l)]
    stamps = [l for l in lines if TS.match(l)]

    def spoken(l):
        s = l.strip()
        if not s or s.startswith(("[", "(", "#", "**", "<!--", ">")) or TS.match(s) or "|" in s:
            return False
        if re.fullmatch(r"(VO|V\.O\.|LỜI DẪN|NARRATION)\s*:?", s, re.I):
            return False
        return not (s.isupper() and len(s.split()) < 16)          # headings in capitals

    vo = [re.sub(r"^(VO|V\.O\.)\s*:\s*", "", l.strip()) for l in lines if spoken(l)]
    words = sum(len(l.split()) for l in vo)
    lang = detect_language(" ".join(vo))
    sections = (sum(l.startswith("## ") for l in lines) if engine else len(stamps)
                or sum(1 for l in lines if l.strip().isupper() and 1 < len(l.split()) < 12) or sum(l.startswith("#") for l in lines))
    first = next((l.strip().lstrip("#").strip() for l in lines if l.strip()), "")
    lo, hi = WPM.get(lang, (130, 170))
    a.update(language=lang, words=words, voice_lines=len(vo), sections=sections, visual_notes=len(notes), timestamps=len(stamps),
             format="engine" if engine else "raw", title=first[:120], minutes=[round(words / hi), round(words / lo)])
    from .looks import suggest
    a["looks"] = suggest(text)                      # (film styles, graphics references) from what the script talks about
    return a


def folder_name(title, minutes, number=None):
    parts = [p.strip() for p in re.split(r"\s+[—–-]\s+|:\s+", title)
             if p.strip() and not re.fullmatch(r"(narration|script|voice[- ]?over|kịch bản|lời dẫn|bản hoàn chỉnh)", p.strip(), re.I)] or ["Film"]
    nice = " - ".join([parts[0].title()] + [p.capitalize() for p in parts[1:2]])
    mins = int(5 * round(sum(minutes) / 2 / 5)) if minutes else 0
    if number is None:
        nums = [_film_no(d) for d in os.listdir(PROJECTS)]
        number = max(nums, default=0) + 1
    return f"{number}. {nice}" + (f" ({mins} Phút)" if mins else "") + f" - {slug(parts[0])}"


def card(path):
    """the film card with the engine's best guess for every key; Claude asks the user to confirm or change it."""
    a = analyse(path)
    lang = a.get("language", "en")
    sug = suggestions(lang) if a.get("readable") else []
    films, gfx = a.get("looks") or ([("netflix-cold", "")], [])
    c = dict(script=a["script"], language=lang, title=a.get("title", ""), folder=folder_name(a.get("title", "Film"), a.get("minutes")),
             voice=dict(id=sug[0]["id"], speed=sug[0]["speed"], name=sug[0]["name"]) if sug else None,
             style=films[0][0], art_direction="auto", gfx_styles=[g[0] for g in gfx[:2]], narration="keep", visual_notes=bool(a.get("visual_notes")), paid_stock=False,
             music_budget=None, run="now", note="", confirmed=False)
    return c, a, sug


def show(c, a, sug):
    from .style import available
    print("PHIẾU PHIM (engine đoán; Claude hỏi người dùng xác nhận từng mục)\n")
    if not a.get("readable"):
        print(f"  ! {os.path.basename(a['script'])}: engine không đọc được loại file này; Claude đọc tay rồi điền phiếu\n")
    rows = [("Kịch bản", f"{os.path.basename(c['script'])} — {a.get('format') == 'engine' and 'đúng định dạng engine' or 'kịch bản thô, Claude chuyển thành Narration.md'}"),
            ("Ngôn ngữ", c["language"]),
            ("Độ dài", f"{a.get('words', '?')} chữ lời dẫn, {a.get('sections', '?')} phần → khoảng {a['minutes'][0]}–{a['minutes'][1]} phút" if a.get("minutes") else "?"),
            ("Tựa phim", c["title"]), ("Thư mục", c["folder"]),
            ("Giọng (id AI33)", f"{c['voice']['id']} ({c['voice']['name']}), tốc độ {c['voice']['speed']}" if c["voice"] else "chưa có gợi ý"),
            ("Style phim", c["style"] + (f"  ({(a.get('looks') or [[('', '')]])[0][0][1]})" if a.get("looks") else "")),
            ("Art direction đồ họa", "tự động theo nội dung (router documentary-graphics chọn Graphics Skill, font, cấp L1–L4)"
             if c.get("art_direction", "auto") == "auto" else c["art_direction"]),
            ("Style đồ họa", ", ".join(c.get("gfx_styles") or []) + "  (tham khảo, skill doc-gfx-styles; style phim không quyết định kiểu đồ họa)"),
            ("Lời dẫn", "giữ nguyên chữ, chỉ tách câu (keep)"),
            ("Chỉ dẫn hình", f"{a.get('visual_notes', 0)} khối [..] → gợi ý chọn b-roll, không đọc thành lời" if a.get("visual_notes") else "không có"),
            ("Stock trả phí", "không"), ("Ngân sách nhạc AI33", "mặc định của style"), ("Cách chạy", "ngay, từng chặng")]
    for k, v in rows:
        print(f"  {k:20} {v}")
    print("\nLỰA CHỌN CHO CÂU HỎI")
    print("  Giọng:")
    for s in sug:
        print(f"    {s['id']:52} {(s['name'] or '')[:34]:34} tốc độ {s['speed']}  ({s['why']})")
    print("    (khác: dán id AI33; danh sách: doc.py voices " + c["language"] + ")")
    films, gfx = a.get("looks") or ([], [])
    why = dict(films)
    print("  Style phim (gợi ý trước, theo nội dung kịch bản):")
    for n, label, desc, ext in sorted(available(), key=lambda x: [f[0] for f in films].index(x[0]) if x[0] in why else 99):
        print(f"    {n:16} {desc[:80]}" + (f"  <- {why[n]}" if n in why else ""))
    print("  Style đồ họa (tham khảo, chọn 1–3; ảnh mẫu: ~/.docpipe/lemo-styles/<slug>/poster.jpg):")
    lemo = os.path.join(os.path.expanduser("~"), ".docpipe", "lemo-styles")
    for n, w in gfx:
        print(f"    {n:22} {w}" + ("" if os.path.exists(os.path.join(lemo, n, "poster.jpg")) else "  (chưa tải: tools/lemo_styles.py)"))
    print("    (khác: bảng 15 style trong skill doc-gfx-styles)")
    print("  Lời dẫn: keep = giữ nguyên chữ | light = sửa nhẹ cho dễ đọc (số thành chữ, câu quá dài)")
    print("  Cách chạy: now = từng chặng trong app | chain = session điều phối tự chuyển chặng | overnight = vào hàng đợi chạy đêm")


def run(args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args or not os.path.isfile(args[0]):
        sys.exit(__doc__)
    c, a, sug = card(args[0])
    show(c, a, sug)
    if "--save" in args:
        out = args[args.index("--save") + 1]
        json.dump(c, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"\nphiếu: {out} (sửa theo câu trả lời, đặt \"confirmed\": true, rồi doc.py new --intake {os.path.basename(out)})")


# ---------------------------------------------------------------- applying an answered card (doc.py new --intake)

def load_card(path):
    c = json.load(open(path, encoding="utf-8"))
    miss = [k for k in ("script", "title", "folder", "language", "voice", "style") if not c.get(k)]
    if miss:
        sys.exit(f"{path}: thiếu {', '.join(miss)}")
    if not (c["voice"] or {}).get("id"):
        sys.exit(f"{path}: voice.id trống")
    vid, cat = c["voice"]["id"], catalogue()
    if not re.fullmatch(r"[a-z]+_[\w.-]+", vid):
        sys.exit(f"{path}: voice.id {vid!r} không giống id AI33 (dạng elevenlabs_xxx, vbee_xxx)")
    if cat and not any(v["voice_id"] == vid for v in cat) and vid not in used_voices():
        print(f"  ! giọng {vid}: không có trong danh sách AI33 công khai, chưa phim nào dùng; nếu sai id thì bước voice sẽ báo lỗi")
    return c


def apply(root, c):
    """film.json voice/budget from the card; the card itself and the decisions it holds into the project."""
    code = os.path.join(root, "04_Scripts_Code")
    fp = os.path.join(code, "film.json")
    s = open(fp, encoding="utf-8").read()
    v = dict(id=c["voice"]["id"], speed=float(c["voice"].get("speed") or 0.95), language=c["language"], file_words=3)
    s, n = re.subn(r'"voice":\s*\{[^}]*\}', '"voice": ' + json.dumps(v), s, count=1)
    if c.get("music_budget"):
        s = s.replace('"voice": ', f'"budget": {{"ai33_credits": {int(c["music_budget"])}}},\n "voice": ', 1)
    open(fp, "w", encoding="utf-8").write(s)
    json.dump(dict(c, confirmed=True), open(os.path.join(code, "phieu_phim.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    run_txt = {"now": "từng chặng trong app", "chain": "session điều phối tự chuyển chặng", "overnight": "hàng đợi chạy đêm"}
    dec = [f"- Ngôn ngữ: {c['language']}; giọng {c['voice']['id']} ({c['voice'].get('name') or ''}), tốc độ {v['speed']}",
           f"- Style: {c['style']}; lời dẫn: {'giữ nguyên chữ, chỉ tách câu' if c.get('narration', 'keep') == 'keep' else 'được sửa nhẹ cho dễ đọc'}",
           f"- Art direction đồ họa: {'tự động theo nội dung (router documentary-graphics, gfx_skills.json)' if c.get('art_direction', 'auto') == 'auto' else c['art_direction']}"
           " — tách khỏi style phim: style phim chỉ quyết định màu, nhịp, âm thanh; không có nghĩa là đồ họa tối, nét mảnh, tối giản",
           f"- Style đồ họa tham khảo: {', '.join(c.get('gfx_styles') or []) or 'không, router tự chọn'} (skill doc-gfx-styles)",
           f"- Chỉ dẫn hình trong kịch bản: {'dùng làm gợi ý b-roll' if c.get('visual_notes') else 'không dùng'}",
           f"- Stock trả phí: {'có' if c.get('paid_stock') else 'không'}; ngân sách nhạc AI33: {c.get('music_budget') or 'mặc định của style'}",
           f"- Cách chạy: {run_txt.get(c.get('run'), c.get('run'))}"] + ([f"- Lời dặn: {c['note']}"] if c.get("note") else [])
    open(os.path.join(code, "PHIEU_PHIM.md"), "w", encoding="utf-8").write(
        f"# Phiếu phim — {c['title']}\n\nKịch bản gốc: `{c['script']}`\n\n" + "\n".join(dec) + "\n")
    hp = os.path.join(root, "05_Renders", "HANDOVER.md")
    if not os.path.exists(hp):
        open(hp, "w", encoding="utf-8").write(
            f"# {c['title']} — bàn giao\n\n## Quyết định của người dùng (phiếu phim)\n" + "\n".join(dec) +
            "\n\n## Đã xong\n- Tạo dự án từ phiếu phim.\n\n## Chặng sau\n- Chặng 1: Narration.md, film.json sections, FACT_CHECK.md, voice, timeline.\n\n## Chờ người dùng\n")
    return n
