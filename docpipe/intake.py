"""Intake: the film card (phiếu phim) Claude fills from a script and asks the user to confirm before any project exists.

  doc.py intake <script> [--save phieu.json]      read the script (nothing is written unless --save), print the card, the
                                                   options for each question, the outline and the ART DIRECTION CANDIDATES
                                                   (keywords: a shortlist only); --save writes the card as JSON
  doc.py intake --check phieu.json                after Claude wrote "film_direction" and "art_direction" (its own reading of
                                                   the script): checks the Film Direction (engine look keys, creative notes,
                                                   chapter treatment), then skills (status, plan for a skill not READY),
                                                   references, palette, fonts (glyphs, weights, licence) and the identity
                                                   directions; writes the preview <phieu>_art_direction.md (Film Direction
                                                   Preview + Art Direction) next to the card for the user to approve
  doc.py voices [vi|en] [words...] [--refresh]    AI33 voices (ElevenLabs + Vbee): id, name, gender, accent, preview;
                                                   voices earlier films used come first
  doc.py voices check <voice_id>                  is it a real AI33 voice id?
  doc.py new --intake phieu.json                  make the project from the answered card (folder, title, script, style, voice,
                                                   speed, budget); the card goes in as 04_Scripts_Code/PHIEU_PHIM.md + phieu_phim.json,
                                                   and its decisions open 05_Renders/HANDOVER.md

The card's keys (all of them are what Claude asks about; see docs/NHAN_KICH_BAN.md):
  language, voice {id, speed, name}, film_direction (ADAPTIVE FILM DIRECTION: the film's own look, pacing, music, sound,
  transitions, emotional arc and chapter treatment, written by Claude from the script, see empty_fd; no preset needed. A
  preset name instead only when the user asks for one; "auto" = stage 1 writes it), art_direction (the GRAPHICS
  direction, separate from the film direction; Claude writes it from its reading of the script, see AD_KEYS: analysis, summary,
  primary/secondary Graphics Skills with status and plan, palette, fonts by role, title / lower_third / chapter / motion),
  gfx_styles (0-3 graphics references, only those that fit; skill doc-gfx-styles), title, folder, narration (keep | light), visual_notes (true: [HÌNH]
  notes guide the b-roll), paid_stock, music_budget (AI33 credits, null = the direction's rules.suno_cues), run (now | chain | overnight), note.
new --intake writes the film direction into 04_Scripts_Code/style.json ("status": "proposal"; film.json "style": "style.json"),
the one config every session, worker and the overnight runner read (doc.py <prj> style); it is locked with doc.py <prj> style lock.
Old cards with "style" (a preset) still work.
new --intake writes the art direction into 04_Scripts_Code/gfx_skills.json with "status": "proposal" (the one config the
graphics stages read); stage 3 (documentary-graphics) may change it for a reason it records, then sets "status": "locked".
Old cards with art_direction "auto" (or the user's own words) still work: the router decides at stage 3.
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
    if not PROJECTS or not os.path.isdir(PROJECTS):
        return out
    for f in sorted(glob.glob(os.path.join(glob.escape(PROJECTS), "*", "04_Scripts_Code", "film.json")), reverse=True):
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
        try:
            import docx
            return "\n".join(p.text for p in docx.Document(path).paragraphs)
        except ImportError:
            import zipfile, xml.etree.ElementTree as ET
            with zipfile.ZipFile(path) as zf:
                root = ET.fromstring(zf.read("word/document.xml"))
            ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            return "\n".join("".join(t.text or "" for t in p.iter(ns + "t")) for p in root.iter(ns + "p"))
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
    heads = ([l[3:].strip() for l in lines if l.startswith("## ")] if engine else [TS.sub("", l).strip(" |—–-") for l in stamps]) \
        or [l.strip() for l in lines if l.strip().isupper() and 1 < len(l.split()) < 12]
    a["outline"] = heads[:40]                       # what Claude reads first (with the [..] notes) before the art direction
    from .looks import suggest, skill_candidates
    a["looks"] = suggest(text)                      # keyword CANDIDATES: film styles, graphics references
    a["skills"] = skill_candidates(text)            # keyword CANDIDATES: Graphics Skills
    return a


def folder_name(title, minutes, number=None):
    parts = [p.strip() for p in re.split(r"\s+[—–-]\s+|:\s+", title)
             if p.strip() and not re.fullmatch(r"(narration|script|voice[- ]?over|kịch bản|lời dẫn|bản hoàn chỉnh)", p.strip(), re.I)] or ["Film"]
    nice = " - ".join([parts[0].title()] + [p.capitalize() for p in parts[1:2]])
    mins = int(5 * round(sum(minutes) / 2 / 5)) if minutes else 0
    if number is None:
        nums = [_film_no(d) for d in (os.listdir(PROJECTS) if PROJECTS and os.path.isdir(PROJECTS) else [])]
        number = max(nums, default=0) + 1
    return f"{number}. {nice}" + (f" ({mins} Phút)" if mins else "") + f" - {slug(parts[0])}"


# ---------------------------------------------------------------- the card and its art direction

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ENGINE, "claude", "skills", "documentary-graphics", "SKILL_REGISTRY.json")
LEMO = os.path.join(os.path.expanduser("~"), ".docpipe", "lemo-styles")
ANALYSIS = {"subject": "Chủ đề trung tâm", "angle": "Góc nhìn khai thác", "mechanisms": "Cơ chế / hiện tượng cần giải thích",
            "history_culture": "Yếu tố lịch sử và văn hóa", "assets": "Tài nguyên hình ảnh có thể dùng",
            "graphic_types": "Các loại graphic có khả năng xuất hiện", "emotion_pacing": "Cảm xúc và nhịp kể"}
IDENTITY = {"title": "Title", "lower_third": "Lower third", "chapter": "Chapter", "motion": "Motion direction"}
ROLES = ("display", "body", "editorial", "data")
OPEN_LICENCES = ("OFL", "APACHE", "UFL", "CC0")
OPEN_LICENCE_RE = re.compile(r"\b(open font license|ofl|apache|ubuntu font licen\w*|ufl|cc0|public domain)\b", re.I)
HEX = re.compile(r"#[0-9a-fA-F]{6}")


def empty_ad():
    """the art direction Claude writes after reading the script (docs/NHAN_KICH_BAN.md); the engine never guesses it.
    primary / secondary: {"id": gfx skill, "why": ..., "plan": how it is made when the skill is not READY}."""
    return dict(analysis={k: "" for k in ANALYSIS}, summary="", primary=dict(id="", why="", plan=""), secondary=[],
                palette=dict(bg="", ink="", accent="", second=""), palette_why="", fonts={r: "" for r in ROLES}, fonts_why="",
                **{k: "" for k in IDENTITY}, images=[])


FD_NOTES = ("concept", "visual_identity", "color", "pacing", "broll", "music", "sound", "transition", "emotional_arc", "climax_silence")


def empty_fd():
    """the Film Direction Claude writes after reading the script (docs/NHAN_KICH_BAN.md); the engine never guesses it.
    engine = the look numbers the engine applies to the whole film (same keys as a style file); the text fields and
    chapters are the creative direction (chapters: {chapter: mood, pacing, footage, music, treatment} - written guidance:
    the engine does not apply per-chapter grades, cut lengths or music levels). reference_presets: presets it borrows from (optional)."""
    return dict(summary="", **{k: "" for k in FD_NOTES}, chapters={}, reference_presets=[],
                engine=dict(render=dict(grade=dict(contrast=None, lift=None, cool=None, warm=None, saturation=None, vignette=None, letterbox=0)),
                            edit=dict(target=None, min=None, max=None, fade=None, plate=""),
                            timing=dict(gap_line=None, gap_block=None, act_card=None),
                            audio=dict(duck_db=None),
                            rules=dict(gfx_per_min=None, music_coverage=None, music_under_voice_db=None, suno_cues=None)))


def _clean(x):
    """drop empty values (None, "", {}, []) so an unfilled skeleton key reads as missing, not as a value."""
    if isinstance(x, dict):
        x = {k: _clean(v) for k, v in x.items()}
        return {k: v for k, v in x.items() if v not in (None, "", {}, [])}
    return x


def fd_style(c):
    """the card's film_direction -> the film's style.json (a Film Direction, "status": "proposal")."""
    fd = c["film_direction"]
    eng = _clean(fd.get("engine") or {})
    if (fd.get("engine") or {}).get("render", {}).get("grade", {}).get("letterbox") == 0:      # 0 = off is a choice, keep it
        eng.setdefault("render", {}).setdefault("grade", {})["letterbox"] = 0
    notes = {k: fd.get(k) for k in FD_NOTES if fd.get(k)}
    notes["chapters"] = {k: v for k, v in (fd.get("chapters") or {}).items() if v}
    s = dict(status="proposal", label=c.get("title", ""), description=fd.get("summary", ""),
             _doc="Film Direction (Adaptive Film Direction): Claude designed it from the script at intake; the user approved the card. "
                  "Every stage reads it with doc.py <prj> style. Keep the overall look; adapt per chapter only within notes.chapters "
                  "(written guidance: the engine applies one grade, one cut length and one music level to the whole film). "
                  "Lock: doc.py <prj> style lock; a later change needs --note. Graphics palette, tokens and fonts belong to "
                  "the Art Direction (gfx_skills.json), not here.",
             **eng, notes=notes, history=[{"when": time.strftime("%Y-%m-%d %H:%M"), "what": "proposal from the film card", "why": ""}])
    if fd.get("reference_presets"):
        s["notes"]["reference_presets"] = ", ".join(fd["reference_presets"])
    return s


def fd_check(c):
    """(errors, warnings, preview markdown lines) for the card's film direction."""
    from .style import direction_problems, problems, load, available
    fd = c.get("film_direction", c.get("style"))
    names = [n for n, *_ in available()]
    if isinstance(fd, str):
        if fd == "auto":
            return [], ["film_direction auto: chặng 1 viết Film Direction từ kịch bản trước khi làm voice/timeline"], [
                "## 0. Film Direction", "", "- **auto:** chặng 1 viết `04_Scripts_Code/style.json` từ kịch bản, rồi `doc.py <prj> style lock`.", ""]
        if fd not in names:
            return [f"film_direction {fd!r}: không phải preset ({', '.join(names)}) và cũng không phải Film Direction"], [], []
        return [], [], ["## 0. Film Direction", "", f"- **Preset `{fd}`** (người dùng chỉ định): {load(fd).get('description', '')}", ""]
    if not isinstance(fd, dict):
        return ["thiếu film_direction (Claude viết sau khi đọc kịch bản; xem docs/NHAN_KICH_BAN.md)"], [], []
    s = fd_style(c)
    ext = [p for p in fd.get("reference_presets") or [] if p not in names]
    err = [f"Film Direction: {x}" for x in problems(s) + direction_problems(s)] + [f"reference_presets: {p!r} không phải preset" for p in ext]
    if not str(fd.get("summary") or "").strip():
        err.append("Film Direction: thiếu summary (một đoạn)")
    cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
    g = (s.get("render") or {}).get("grade") or {}
    e, tm, au, ru = s.get("edit") or {}, s.get("timing") or {}, s.get("audio") or {}, s.get("rules") or {}
    rows = [["Creative concept", fd.get("concept")], ["Visual identity", fd.get("visual_identity")], ["Color, contrast, saturation", fd.get("color")],
            ["Editing pacing, shot duration", fd.get("pacing")], ["Shot selection", fd.get("broll")], ["Music", fd.get("music")],
            ["Sound design", fd.get("sound")], ["Transition", fd.get("transition")], ["Emotional arc", fd.get("emotional_arc")],
            ["Cao trào và khoảng lặng", fd.get("climax_silence")]]
    md = ["## 0. Film Direction Preview", "",
          "Claude thiết kế từ kịch bản; không bắt buộc preset" + (f" (mượn ý từ: {', '.join(fd['reference_presets'])})" if fd.get("reference_presets") else "")
          + ". Duyệt cả mục này cùng Art Direction, hoặc ghi chỉnh sửa / tên preset muốn dùng.", "",
          f"**{fd.get('summary', '')}**", "",
          "| Mục | Hướng |", "|---|---|"] + [f"| {a} | {cell(b or '')} |" for a, b in rows] + ["",
          "### Thông số engine áp cho cả phim", "",
          f"- Grade: contrast {g.get('contrast')}, lift {g.get('lift')}, cool {g.get('cool', 0)}, warm {g.get('warm', 0)}, saturation {g.get('saturation')}, "
          f"vignette {g.get('vignette')}, letterbox {g.get('letterbox') or 'tắt'}",
          f"- Cắt cảnh: trung bình {e.get('target')} s ({e.get('min')}–{e.get('max')} s), fade {e.get('fade')} s; nền plate {e.get('plate')}",
          f"- Nhịp lời: nghỉ giữa câu {tm.get('gap_line')} s, giữa đoạn {tm.get('gap_block')} s, thẻ chương {tm.get('act_card')} s",
          f"- Nhạc: phủ {ru.get('music_coverage')}, dưới giọng {ru.get('music_under_voice_db')} dB, duck {au.get('duck_db')} dB, Suno {ru.get('suno_cues')} cue; đồ họa {ru.get('gfx_per_min')}/phút", "",
          "### Theo chương (định hướng; engine chưa áp riêng màu, nhịp cắt, mức nhạc cho từng chương)", "",
          "| Chương | Cảm xúc, nhịp, footage, nhạc, xử lý |", "|---|---|"] + [f"| {cell(k)} | {cell(v)} |" for k, v in (fd.get("chapters") or {}).items()] + [""]
    return err, [], md


def ad_filled(ad):
    """False for the empty skeleton (nothing written yet), True once Claude wrote anything."""
    def any_text(x):
        return any(any_text(v) for v in x.values()) if isinstance(x, dict) else any(map(any_text, x)) if isinstance(x, list) else bool(x)
    return isinstance(ad, dict) and any_text(ad)


def registry():
    try:
        return {s["id"]: s for s in json.load(open(REGISTRY, encoding="utf-8"))["skills"]}
    except (OSError, ValueError, KeyError):
        return {}


def card(path):
    """the film card: the engine's guess for every key except the art direction, which Claude writes from the script."""
    a = analyse(path)
    lang = a.get("language", "en")
    sug = suggestions(lang) if a.get("readable") else []
    films, gfx = a.get("looks") or ([], [])
    c = dict(script=a["script"], language=lang, title=a.get("title", ""), folder=folder_name(a.get("title", "Film"), a.get("minutes")),
             voice=dict(id=sug[0]["id"], speed=sug[0]["speed"], name=sug[0]["name"]) if sug else None,
             film_direction=empty_fd(), art_direction=empty_ad(), gfx_styles=[], narration="keep", visual_notes=bool(a.get("visual_notes")),
             nas_folders=[], paid_stock=False, music_budget=None, run="now", note="", confirmed=False)
    return c, a, sug


def show(c, a, sug):
    from .style import available
    print("PHIẾU PHIM (engine đoán; Claude hỏi người dùng xác nhận từng mục)\n")
    if not a.get("readable"):
        print(f"  ! {os.path.basename(a['script'])}: engine không đọc được loại file này; Claude đọc tay rồi điền phiếu\n")
    ad = c.get("art_direction")
    rows = [("Kịch bản", f"{os.path.basename(c['script'])} — {a.get('format') == 'engine' and 'đúng định dạng engine' or 'kịch bản thô, Claude chuyển thành Narration.md'}"),
            ("Ngôn ngữ", c["language"]),
            ("Độ dài", f"{a.get('words', '?')} chữ lời dẫn, {a.get('sections', '?')} phần → khoảng {a['minutes'][0]}–{a['minutes'][1]} phút" if a.get("minutes") else "?"),
            ("Tựa phim", c["title"]), ("Thư mục", c["folder"]),
            ("Giọng (id AI33)", f"{c['voice']['id']} ({c['voice']['name']}), tốc độ {c['voice']['speed']}" if c["voice"] else "chưa có gợi ý"),
            ("Film Direction", "Claude thiết kế sau khi đọc kịch bản (màu, nhịp, nhạc, âm thanh, chuyển cảnh, cảm xúc, từng chương); không bắt buộc preset"),
            ("Art direction", (ad.get("summary") or "Claude viết sau khi đọc kịch bản") if isinstance(ad, dict) else ad),
            ("Tham khảo đồ họa", ", ".join(c.get("gfx_styles") or []) or "Claude chọn 0–3, chỉ mẫu thật sự hợp (ứng viên bên dưới)"),
            ("Lời dẫn", "giữ nguyên chữ, chỉ tách câu (keep)"),
            ("Chỉ dẫn hình", f"{a.get('visual_notes', 0)} khối [..] → gợi ý chọn b-roll, không đọc thành lời" if a.get("visual_notes") else "không có"),
            ("Thư mục NAS B-Roll", ", ".join(c.get("nas_folders") or []) or "người dùng tự gửi đường dẫn folder (nếu có)"),
            ("Stock trả phí", "không"), ("Ngân sách nhạc AI33", "theo Film Direction (rules.suno_cues)"), ("Cách chạy", "ngay, từng chặng")]
    for k, v in rows:
        print(f"  {k:20} {v}")
    print("\nLỰA CHỌN CHO CÂU HỎI")
    print("  Giọng:")
    for s in sug:
        print(f"    {s['id']:52} {(s['name'] or '')[:34]:34} tốc độ {s['speed']}  ({s['why']})")
    print("    (khác: dán id AI33; danh sách: doc.py voices " + c["language"] + ")")
    films, gfx = a.get("looks") or ([], [])
    why = dict(films)
    print("  Film Direction: Claude viết film_direction (không phải chọn preset). Preset chỉ để tham khảo, hoặc dùng khi người dùng yêu cầu:")
    for n, label, desc, ext in sorted(available(), key=lambda x: [f[0] for f in films].index(x[0]) if x[0] in why else 99):
        print(f"    {n:16} {desc[:80]}" + (f"  <- {why[n]}" if n in why else ""))
    print("  Lời dẫn: keep = giữ nguyên chữ | light = sửa nhẹ cho dễ đọc (số thành chữ, câu quá dài)")
    print("  Cách chạy: now = từng chặng trong app | chain = session điều phối tự chuyển chặng (mỗi chặng một session riêng; người dùng gửi thêm câu 'Làm phim N, tự chuyển chặng, mỗi chặng một session riêng, đừng hỏi lại.') | overnight = vào hàng đợi chạy đêm")
    reg = registry()
    print("\nỨNG VIÊN ART DIRECTION (đếm từ khoá: chỉ để khoanh vùng, không quyết định; Claude đọc kịch bản rồi viết art_direction)")
    print("  Graphics Skill (1 chính + tối đa 2 phụ = định hướng nhận diện; graphic cần thì nạp skill khác; chưa READY phải ghi plan):")
    for sid, w in a.get("skills") or []:
        print(f"    {sid:28} {(reg.get(sid) or {}).get('status', '?'):16} {w}")
    print(f"    (8 skill, use_for: claude/skills/documentary-graphics/SKILL_REGISTRY.json)")
    print("  Tham khảo đồ họa (0–3 mẫu hợp chủ đề trong bộ 15 style doc-gfx-styles; ảnh mẫu ~/.docpipe/lemo-styles/<slug>/poster.jpg):")
    for n, w in gfx:
        print(f"    {n:22} {w}" + ("" if os.path.exists(os.path.join(LEMO, n, "poster.jpg")) else "  (chưa tải: tools/lemo_styles.py)"))
    print("  Font: chọn theo chủ đề cho display / body / editorial / data; tra: doc.py fonts find <tên>; --check kiểm glyph, weight, giấy phép")
    if a.get("outline"):
        print("\nDÀN Ý (đọc trước, cùng các khối [..]):")
        for i, h in enumerate(a["outline"], 1):
            print(f"  {i:2}. {h[:110]}")


def _weights(ws):
    """'100–900 (variable)' or '400, 700' from FONTS.json weight strings / Fontsource weight numbers."""
    ws = [str(w) for w in ws]
    nums = sorted({int(x) for w in ws for x in w.split() if x.isdigit()})
    if any(" " in w for w in ws):
        return f"{nums[0]}–{nums[-1]} (variable)", nums
    return ", ".join(map(str, nums)), nums


def font_check(role, name, vi):
    """(preview row, errors, warnings) for one font: the machine's library or Google Fonts; glyphs, weights, licence."""
    from .style import font_index
    err, warn = [], []
    lib = font_index().get(name)
    if lib:
        src, has_vi, lic = "thư viện máy", bool(lib.get("vietnamese")), str(lib.get("license") or "unknown")
        wtxt, nums = _weights([f.get("weight", "") for f in lib.get("files") or []])
        variable = "variable" in wtxt
    else:
        try:
            from .fonts import catalogue
            f = next((x for x in catalogue() if x["family"].lower() == name.lower()), None)
        except Exception as e:                       # offline and no cache
            f, warn = None, warn + [f"{role} {name}: không tra được Fontsource ({type(e).__name__})"]
        if not f:
            return [role, name, "KHÔNG TÌM THẤY", "?", "?", "?"], [f"font {role} {name!r}: không có trong thư viện máy hay Fontsource (doc.py fonts find {name})"], warn
        src = "Google Fonts (chặng 3: doc.py <prj> fonts get)" if f.get("type") == "google" else "Fontsource, ngoài Google Fonts"
        if f.get("type") != "google":
            warn.append(f"font {role} {name}: không có trong github.com/google/fonts, fonts get không tải được")
        has_vi, lic = "vietnamese" in (f.get("subsets") or []), str(f.get("license") or "?")
        nums = sorted(f.get("weights") or [])
        variable = bool(f.get("variable"))
        wtxt = (f"{nums[0]}–{nums[-1]}" + (" (variable)" if variable else "")) if nums else "?"
    if vi and not has_vi:
        err.append(f"font {role} {name}: không có chữ Việt (phim tiếng Việt)")
    if not (any(lic.upper().startswith(o) for o in OPEN_LICENCES) or OPEN_LICENCE_RE.search(lic or "")):
        err.append(f"font {role} {name}: giấy phép {lic} chưa xác minh dùng thương mại; chọn font OFL / Apache")
    if role in ("body", "editorial") and len(nums) < 2 and not variable:
        warn.append(f"font {role} {name}: chỉ có weight {wtxt}, không có đậm/nhạt để phân cấp chữ")
    return [role, name, src, "có" if has_vi else "KHÔNG", wtxt, lic], err, warn


def ad_check(c, pre=((), ())):
    """(errors, warnings, preview markdown) for the card's art direction; pre = (errors, warnings) found before (the film
    direction's), listed first in the check section."""
    ad, err, warn = c.get("art_direction"), list(pre[0]), list(pre[1])
    if not isinstance(ad, dict):
        return [f"art_direction là {ad!r}: phiếu V3 cần art direction Claude viết (xem docs/NHAN_KICH_BAN.md)"], [], ""
    reg = registry()
    for k, label in ANALYSIS.items():
        if not str((ad.get("analysis") or {}).get(k) or "").strip():
            err.append(f"phân tích thiếu: {label} (analysis.{k})")
    if not str(ad.get("summary") or "").strip():
        err.append("thiếu summary (hướng đồ họa, một đoạn)")
    sk = [("chính", ad.get("primary") or {})] + [("phụ", s) for s in ad.get("secondary") or []]
    if len(ad.get("secondary") or []) > 2:
        err.append("tối đa 2 skill phụ")
    srows = []
    for kind, s in sk:
        sid, st = s.get("id") or "", (reg.get(s.get("id")) or {}).get("status", "?")
        if not sid:
            err.append(f"thiếu skill {kind}")
            continue
        if sid not in reg:
            err.append(f"skill {sid!r} không có trong SKILL_REGISTRY.json")
        if not s.get("why"):
            err.append(f"skill {sid}: thiếu lý do (why)")
        if st != "READY" and not s.get("plan"):
            err.append(f"skill {sid} đang {st}: ghi plan (làm bằng custom composition hay skill READY nào), không dùng như năng lực đã hoàn thiện")
        if kind == "chính" and st == "NOT_IMPLEMENTED":
            warn.append(f"skill chính {sid} chưa triển khai: phần việc của nó làm theo plan")
        srows.append([kind, sid, st, s.get("why", ""), s.get("plan", "") or "—"])
    refs = c.get("gfx_styles") or []
    if len(refs) > 3:                                # 0-3: no reference is better than one that does not fit
        err.append(f"tham khảo đồ họa (gfx_styles): tối đa 3, đang có {len(refs)}")
    from .looks import GFX
    for r in refs:
        if r not in GFX and not os.path.isdir(os.path.join(LEMO, r)):
            warn.append(f"tham khảo {r}: ngoài bộ 15 style và chưa tải (python tools/lemo_styles.py add {r})")
    pal = ad.get("palette") or {}
    for k in ("bg", "ink", "accent"):
        if not HEX.fullmatch(str(pal.get(k) or "")):
            err.append(f"palette.{k}: cần mã màu #RRGGBB")
    for k, v in pal.items():
        if v and k not in ("bg", "ink", "accent") and not HEX.fullmatch(str(v)):
            err.append(f"palette.{k} {v!r}: cần mã màu #RRGGBB")
    frows = []
    vi = c.get("language") == "vi"
    for r in ROLES:
        name = str((ad.get("fonts") or {}).get(r) or "").strip()
        if not name:
            err.append(f"thiếu font {r}")
            continue
        row, e, w = font_check(r, name, vi)
        frows.append(row)
        err += e
        warn += w
    if not str(ad.get("fonts_why") or "").strip():
        err.append("thiếu fonts_why (vì sao bộ font hợp chủ đề phim)")
    for k, label in IDENTITY.items():
        if not str(ad.get(k) or "").strip():
            err.append(f"thiếu hướng thiết kế {label} ({k})")
    imgs = [os.path.join(LEMO, r, "poster.jpg") for r in refs if os.path.exists(os.path.join(LEMO, r, "poster.jpg"))]
    imgs += [p for p in ad.get("images") or [] if os.path.exists(p)]
    for p in ad.get("images") or []:
        if not os.path.exists(p):
            warn.append(f"ảnh tham khảo không có: {p}")
    cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
    table = lambda head, rows: "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(cell, r)) + " |" for r in rows])
    md = [f"# Film Direction + Art Direction dự kiến — {c.get('title', '')}", "",
          "Phương án chặng 0, **dự kiến**. Đến chặng 3, Claude được điều chỉnh theo footage, asset và nội dung thực tế nếu có lý do "
          "(ghi vào `changes`), kiểm font thật (`doc.py <prj> fonts check`), rồi chốt trong `04_Scripts_Code/gfx_skills.json`. "
          "Khoá là khoá **nhận diện** (palette, font, tinh thần title / lower third / chapter, motion), không khoá bố cục từng graphic.", "",
          f"- **Film Direction:** {_fd_line(c)} (màu, nhịp, âm thanh; không quyết định đồ họa)",
          f"- **Hướng đồ họa:** {ad.get('summary', '')}", "",
          "## 1. Phân tích kịch bản", table(["Mục", "Claude đọc được"], [[l, (ad.get('analysis') or {}).get(k, '')] for k, l in ANALYSIS.items()]), "",
          "## 2. Graphics Skill",
          "Định hướng nhận diện của cả phim, không giới hạn năng lực: graphic nào thật sự cần thì nạp thêm skill khác (ghi trong `per_graphic`).", "",
          table(["Vai trò", "Skill", "Trạng thái", "Vì sao", "Cách làm khi chưa READY"], srows), "",
          "## 3. Tham khảo đồ họa", "\n".join(f"- `{r}`" + ("" if os.path.exists(os.path.join(LEMO, r, "poster.jpg")) else " (chưa có ảnh mẫu)") for r in refs)
          or "- (không có mẫu phù hợp)", "",
          "## 4. Palette dự kiến", table(["Vai trò", "Màu"], [[k, v] for k, v in pal.items() if v]), "", str(ad.get("palette_why") or ""), "",
          "## 5. Typography", table(["Vai trò", "Font", "Nguồn", "Tiếng Việt", "Weight", "Giấy phép"], frows), "", str(ad.get("fonts_why") or ""), "",
          "## 6. Nhận diện và chuyển động", table(["Phần", "Hướng thiết kế"], [[l, ad.get(k, "")] for k, l in IDENTITY.items()]), "",
          "## 7. Ảnh tham khảo", "\n".join(f"- `{p}`" for p in imgs) or "- (không có)", "",
          "## 8. Kiểm tra", "\n".join([f"- LỖI: {e}" for e in err] + [f"- Cảnh báo: {w}" for w in warn]) or "- Đạt: không có lỗi hay cảnh báo.", ""]
    return err, warn, "\n".join(md)


def _fd_line(c):
    fd = c.get("film_direction", c.get("style"))
    return (fd.get("summary") or "(chưa viết)") if isinstance(fd, dict) else f"`{fd}`"


def run(args):
    sys.stdout.reconfigure(encoding="utf-8")
    if args[:1] == ["--check"]:
        show_md = "-v" in args or "--print" in args
        rest_a = [a for a in args[1:] if a not in ("-v", "--print")]
        p = rest_a[0] if rest_a and os.path.isfile(rest_a[0]) else sys.exit("doc.py intake --check phieu.json [-v|--print]")
        c = json.load(open(p, encoding="utf-8"))
        fe, fw, fmd = fd_check(c)
        err, warn, md = ad_check(c, (fe, fw))
        if md and fmd:                                   # Film Direction Preview first, then the Art Direction (one file to approve)
            head, rest = md.split("## 1. ", 1)
            md = head + "\n".join(fmd) + "\n## 1. " + rest
        out = os.path.splitext(p)[0] + "_art_direction.md"
        if md:
            open(out, "w", encoding="utf-8").write(md)
            if show_md:
                print(md)
            else:
                for e in err:
                    print(f"  LỖI: {e}")
                for w in warn:
                    print(f"  Cảnh báo: {w}")
            print(f"preview: {out}" + ("" if show_md else "  (-v to print full markdown)"))
        elif fe:
            print("\n".join(f"  LỖI: {e}" for e in fe))
        print(f"{len(err)} lỗi, {len(warn)} cảnh báo" + (": sửa film_direction / art_direction trong phiếu rồi chạy lại" if err else ""))
        sys.exit(1 if err else 0)
    if not args or not os.path.isfile(args[0]):
        sys.exit(__doc__)
    c, a, sug = card(args[0])
    show(c, a, sug)
    if "--save" in args:
        idx_s = args.index("--save")
        if idx_s + 1 >= len(args):
            sys.exit("doc.py intake <script> --save phieu.json")
        out = args[idx_s + 1]
        json.dump(c, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"\nphiếu: {out} (Claude đọc kịch bản, viết film_direction + art_direction, chạy doc.py intake --check {os.path.basename(out)}; "
              f"sau khi người dùng duyệt: \"confirmed\": true, rồi doc.py new --intake {os.path.basename(out)})")


# ---------------------------------------------------------------- applying an answered card (doc.py new --intake)

def load_card(path):
    c = json.load(open(path, encoding="utf-8"))
    miss = [k for k in ("script", "title", "folder", "language", "voice") if not c.get(k)]
    if not c.get("film_direction") and not c.get("style"):
        miss.append("film_direction")
    if miss:
        sys.exit(f"{path}: thiếu {', '.join(miss)}")
    if not (c["voice"] or {}).get("id"):
        sys.exit(f"{path}: voice.id trống")
    vid, cat = c["voice"]["id"], catalogue()
    if not re.fullmatch(r"[a-z]+_[\w.-]+", vid):
        sys.exit(f"{path}: voice.id {vid!r} không giống id AI33 (dạng elevenlabs_xxx, vbee_xxx)")
    if cat and not any(v["voice_id"] == vid for v in cat) and vid not in used_voices():
        print(f"  ! giọng {vid}: không có trong danh sách AI33 công khai, chưa phim nào dùng; nếu sai id thì bước voice sẽ báo lỗi")
    if not c.get("film_direction"):                      # an old card: its "style" preset is the film direction
        c["film_direction"] = c["style"]
    elif isinstance(c["film_direction"], dict) and not ad_filled(c["film_direction"]):
        print("  ! phiếu chưa có Film Direction: chặng 1 viết 04_Scripts_Code/style.json từ kịch bản")
        c["film_direction"] = "auto"
    fe, fw, _ = fd_check(c)
    for w in fw:
        print("  ! " + w)
    if fe:
        sys.exit(f"{path}: Film Direction chưa đạt ({len(fe)} lỗi):\n  " + "\n  ".join(fe) + f"\n(doc.py intake --check {path})")
    ad = c.get("art_direction")
    if isinstance(ad, dict) and not ad_filled(ad):        # a card nobody wrote an art direction for (e.g. a script-only night queue)
        print("  ! phiếu chưa có art direction: chặng 3 (router documentary-graphics) tự chọn từ kịch bản")
        c["art_direction"] = "auto"
    elif isinstance(ad, dict):
        err, warn, _ = ad_check(c)
        for w in warn:
            print("  ! " + w)
        if err:
            sys.exit(f"{path}: art direction chưa đạt ({len(err)} lỗi):\n  " + "\n  ".join(err) + f"\n(doc.py intake --check {path})")
    return c


def write_gfx_skills(code, c):
    """the card's art direction -> 04_Scripts_Code/gfx_skills.json, "status": "proposal" (never over an existing file)."""
    ad, gp = c["art_direction"], os.path.join(code, "gfx_skills.json")
    if os.path.exists(gp):
        return gp, False
    reg = registry()
    sk = [ad["primary"]] + list(ad.get("secondary") or [])
    g = dict(status="proposal", source=f"phiếu phim chặng 0, {time.strftime('%Y-%m-%d')}",
             _doc="Art direction dự kiến từ phiếu phim. Chặng 3 (skill documentary-graphics) đọc file này; footage, asset hay nội dung "
                  "thực tế cho lý do thì được đổi (ghi vào changes: what, why); doc.py <prj> fonts check phải 0 lỗi; rồi đặt status locked. "
                  "Khoá nhận diện, không khoá bố cục từng graphic. primary/secondary là định hướng: per_graphic được nạp skill khác khi "
                  "graphic đó thật sự cần. Đây là nguồn cấu hình duy nhất của art direction: không tạo file khác.",
             primary=ad["primary"]["id"], secondary=[s["id"] for s in ad.get("secondary") or []], why=ad["primary"].get("why", ""),
             skill_status={s["id"]: (reg.get(s["id"]) or {}).get("status") for s in sk},
             plans={s["id"]: s["plan"] for s in sk if s.get("plan")},
             summary=ad.get("summary", ""), analysis=ad.get("analysis") or {},
             fonts={r: ad["fonts"][r] for r in ROLES if (ad.get("fonts") or {}).get(r)}, fonts_why=ad.get("fonts_why", ""),
             palette={k: v for k, v in (ad.get("palette") or {}).items() if v}, palette_why=ad.get("palette_why", ""),
             references=c.get("gfx_styles") or [], identity={k: ad.get(k, "") for k in ("title", "lower_third", "chapter")},
             motion=ad.get("motion", ""), images=ad.get("images") or [], changes=[], per_graphic={},
             **({"design": ad["design"]} if isinstance(ad.get("design"), dict) else {"design": ad["tokens"]} if isinstance(ad.get("tokens"), dict) else {}))
    json.dump(g, open(gp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return gp, True


def apply(root, c):
    """film.json voice/budget from the card; the art direction into gfx_skills.json; the card and its decisions into the project."""
    code = os.path.join(root, "04_Scripts_Code")
    fp = os.path.join(code, "film.json")
    cfg = json.load(open(fp, encoding="utf-8"))
    v = dict(id=c["voice"]["id"], speed=float(c["voice"].get("speed") or 0.95), language=c["language"], file_words=3)
    cfg["voice"] = v
    raw_nas = c.get("nas_folders")
    nas_list = [str(p).strip().strip('"').strip("'") for p in (raw_nas if isinstance(raw_nas, list) else re.split(r"[;\r\n]+", str(raw_nas or ""))) if str(p).strip()]
    cfg["nas_folders"] = nas_list
    if c.get("music_budget"):
        cfg["budget"] = {"ai33_credits": int(c["music_budget"])}
    json.dump(cfg, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(c, confirmed=True), open(os.path.join(code, "phieu_phim.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ad = c.get("art_direction", "auto")
    if isinstance(ad, dict):
        write_gfx_skills(code, c)
        sec = ", ".join(s["id"] for s in ad.get("secondary") or []) or "không"
        art = (f"- Art direction đồ họa (dự kiến, chặng 3 chốt; `gfx_skills.json`): {ad.get('summary', '')}\n"
               f"  - Skill chính {ad['primary']['id']}, phụ {sec}; font {' / '.join(ad['fonts'].get(r, '') for r in ROLES)} "
               f"(display / body / editorial / data)")
    else:
        art = f"- Art direction đồ họa: {'tự động theo nội dung (router documentary-graphics ở chặng 3, gfx_skills.json)' if ad == 'auto' else ad}"
    run_txt = {"now": "từng chặng trong app", "chain": "session điều phối tự chuyển chặng", "overnight": "hàng đợi chạy đêm"}
    dec = [f"- Ngôn ngữ: {c['language']}; giọng {c['voice']['id']} ({c['voice'].get('name') or ''}), tốc độ {v['speed']}",
           f"- Film Direction: {_fd_line(c)} (`04_Scripts_Code/style.json`, doc.py <prj> style; màu, nhịp, âm thanh, từng chương); lời dẫn: {'giữ nguyên chữ, chỉ tách câu' if c.get('narration', 'keep') == 'keep' else 'được sửa nhẹ cho dễ đọc'}",
           art + "\n  - Tách khỏi Film Direction: palette, design token, font của đồ họa do Art Direction quyết định. Phim mới chỉ dùng V3, không legacy.",
           f"- Tham khảo đồ họa: {', '.join(c.get('gfx_styles') or []) or 'router tự chọn'} (skill doc-gfx-styles)",
           f"- Chỉ dẫn hình trong kịch bản: {'dùng làm gợi ý b-roll' if c.get('visual_notes') else 'không dùng'}",
           f"- Thư mục nguồn NAS B-Roll: {', '.join(f'`{p}`' for p in nas_list) if nas_list else 'chưa gửi folder NAS riêng (nếu người dùng gửi bổ sung ở chặng 2 thì quét bằng `doc.py <prj> nas scan`)'}",
           f"- Stock trả phí: {'có' if c.get('paid_stock') else 'không'}; ngân sách nhạc AI33: {c.get('music_budget') or 'theo Film Direction (rules.suno_cues)'}",
           f"- Cách chạy: {run_txt.get(c.get('run'), c.get('run'))}"] + ([f"- Lời dặn: {c['note']}"] if c.get("note") else [])
    open(os.path.join(code, "PHIEU_PHIM.md"), "w", encoding="utf-8").write(
        f"# Phiếu phim — {c['title']}\n\nKịch bản gốc: `{c['script']}`\n\n" + "\n".join(dec) + "\n")
    hp = os.path.join(root, "05_Renders", "HANDOVER.md")
    if not os.path.exists(hp):
        open(hp, "w", encoding="utf-8").write(
            f"# {c['title']} — bàn giao\n\n## Quyết định của người dùng (phiếu phim)\n" + "\n".join(dec) +
            "\n\n## Đã xong\n- Tạo dự án từ phiếu phim.\n\n## Chặng sau\n- Chặng 1: Narration.md, film.json sections, FACT_CHECK.md, voice, timeline.\n\n## Chờ người dùng\n")
    return dec
