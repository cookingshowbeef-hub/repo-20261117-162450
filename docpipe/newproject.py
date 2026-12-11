"""New project folder from templates/:

  python doc.py new "<NN. Tên phim (xx Phút) - slug>" "FILM TITLE" [--script <file>] [--style <preset | style.json | brief>]
  python doc.py new --intake phieu.json      the same from an answered film card (docpipe/intake.py): folder, title, script,
                                             style, plus voice id/speed/language and music budget into film.json

--script: the user's narration. A .md/.txt goes in as 04_Scripts_Code/Narration.md (Claude still checks the engine format);
          any other file (.docx, .pdf ...) is kept as SCRIPT_SOURCE.<ext> for Claude to turn into Narration.md.
--style:  a preset name (styles/), the user's own .json style file (-> 04_Scripts_Code/style.json), or a brief
          (.md/.txt/.docx/.pdf/image -> STYLE_BRIEF.<ext>, turned into style.json by Claude). Without it: netflix-cold.
A bare third argument is taken as --style (older usage).
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(HERE, "templates")
# shared Remotion node_modules: $DOC_NODE_MODULES, else templates/remotion/node_modules (npm install there once), else the Amazon project's
NODE_MODULES = next((p for p in (os.environ.get("DOC_NODE_MODULES"), os.path.join(TPL, "remotion", "node_modules"),
                                 os.path.join(os.path.dirname(os.path.dirname(HERE)), "04. Dự án đang Edit - Active Projects",
                                              "01. Bí mật Rừng Amazon (25 Phút 4K) - amazon_secrets_4k", "motion_v", "remotion", "node_modules"))
                     if p and os.path.isdir(p)), "")
DIRS = ["01_Voice/lines", "02_B-Roll/candidates", "03_Images/commons", "04_Scripts_Code", "05_Renders/tests", "06_Graphics/render/ov",
        "06_Graphics/remotion/public/geo", "07_Audio/freesound"]


USAGE = ('usage: python doc.py new "<NN. Tên phim (xx Phút) - slug>" "FILM TITLE" [--script <file>] [--style <preset | file>]\n'
         '       python doc.py new --intake phieu.json')


def parse(args):
    pos, opt, it = [], {}, iter(args)
    for a in it:
        if a in ("--style", "--script", "--intake"):
            opt[a[2:]] = next(it, None) or sys.exit(USAGE)
        else:
            pos.append(a)
    if opt.get("intake"):
        from .intake import load_card
        c = load_card(opt["intake"])
        fd = c["film_direction"]                       # a preset name only when the user asked for one; else the Film Direction
        return c["folder"], c["title"], fd if isinstance(fd, str) and fd != "auto" else None, c["script"], c
    if len(pos) > 2:
        opt.setdefault("style", pos[2])
    if len(pos) < 2:
        sys.exit(USAGE)
    return pos[0], pos[1], opt.get("style"), opt.get("script"), None     # no --style: a Film Direction Claude writes (no preset)


def film_direction(code, card, brief_note=None):
    """04_Scripts_Code/style.json = the Film Direction ("status": "proposal"): the card's, or an empty one stage 1 fills
    from the script (docs/NHAN_KICH_BAN.md). No preset, no netflix-cold inheritance."""
    import time
    from .intake import fd_style, empty_fd
    if card is not None and isinstance(card.get("film_direction"), dict):
        s, note = fd_style(card), "Film Direction from the film card -> 04_Scripts_Code/style.json (status proposal; lock: doc.py <prj> style lock)"
    else:
        s = fd_style({"film_direction": empty_fd(), "title": (card or {}).get("title", "")})
        s["history"] = [{"when": time.strftime("%Y-%m-%d %H:%M"), "what": "empty Film Direction", "why": "stage 1 writes it from the script"}]
        note = ("empty Film Direction -> 04_Scripts_Code/style.json: stage 1 writes it from the script before voice/timeline"
                " (docs/NHAN_KICH_BAN.md), then doc.py <prj> style lock" + (f"; {brief_note}" if brief_note else ""))
    json.dump(s, open(os.path.join(code, "style.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return "style.json", note


def create(active, *args):
    name, title, style_src, script, card = parse(args)
    from .style import load as load_style, adopt, BRIEF_EXT, _read
    if not style_src:                          # Adaptive Film Direction: 04_Scripts_Code/style.json, written below
        pass
    elif os.path.isfile(style_src):            # a file: check it can be used before making any folder
        if not style_src.lower().endswith((".json",) + BRIEF_EXT):
            sys.exit(f"--style {style_src}: give a preset name, a .json style file, or a brief ({', '.join(BRIEF_EXT)})")
        if style_src.lower().endswith(".json"):
            s = _read(style_src, style_src)        # broken JSON or a missing "extends" preset: stop now
            if s.get("extends"):
                load_style(s["extends"], os.path.dirname(os.path.abspath(style_src)))
    else:
        load_style(style_src)                  # unknown preset: stop now
    if script and not os.path.isfile(script):
        sys.exit(f"--script {script}: file not found")
    root = os.path.join(active, name)
    if os.path.exists(root):
        sys.exit(f"already exists: {root}")
    for d in DIRS:
        os.makedirs(os.path.join(root, d))
    code = os.path.join(root, "04_Scripts_Code")
    for f in os.listdir(os.path.join(TPL, "code")):
        if not os.path.isfile(os.path.join(TPL, "code", f)):   # __pycache__ and other folders
            continue
        dst = "pools_example.py" if f == "pools.py" else f
        shutil.copy2(os.path.join(TPL, "code", f), os.path.join(code, dst))
    if style_src:
        style_val, style_note = adopt(style_src, code)
    else:
        style_val, style_note = None, None
    if not style_val:                              # no preset asked for (or a brief): the film's own Film Direction
        style_val, style_note = film_direction(code, card, style_note)
    script_note = "no script yet: write 04_Scripts_Code/Narration.md"
    if script:
        ext = os.path.splitext(script)[1].lower()
        if ext in (".md", ".txt"):
            shutil.copy2(script, os.path.join(code, "Narration.md"))
            script_note = f"script {os.path.basename(script)} -> 04_Scripts_Code/Narration.md (check the engine format: one line per sentence, '## ' per section)"
        else:
            shutil.copy2(script, os.path.join(code, "SCRIPT_SOURCE" + ext))
            script_note = f"script {os.path.basename(script)} -> 04_Scripts_Code/SCRIPT_SOURCE{ext}: Claude turns it into Narration.md"
    slug = name.rsplit(" - ", 1)[-1] if " - " in name else re.sub(r"\W+", "_", title.lower())
    cfg_p = os.path.join(code, "film.json")
    cfg_d = json.load(open(cfg_p, encoding="utf-8"))
    cfg_d["title"] = title
    cfg_d["output"] = f"{slug}_1080p.mp4"
    cfg_d["style"] = style_val
    json.dump(cfg_d, open(cfg_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in ("script_template.md", "overlay_spec.py") + (() if script else ("Narration.md",)):
        p = os.path.join(code, f)
        s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(s.replace("FILM TITLE", title))
    open(os.path.join(code, "FACT_CHECK.md"), "w", encoding="utf-8").write(
        f"# {title} — fact check\n\n| Claim (line) | Source | Status |\n|---|---|---|\n")
    rem = os.path.join(root, "06_Graphics", "remotion")
    # not node_modules: SETUP puts the shared one in templates/remotion, and it is linked below (a copy is GBs and blocks the junction)
    shutil.copytree(os.path.join(TPL, "remotion"), rem, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules"))
    if not NODE_MODULES:
        print("  ! no Remotion node_modules: run  npm install  in templates/remotion  (or set DOC_NODE_MODULES), then make this project again")
    else:
        subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(rem, "node_modules"), NODE_MODULES], check=True, capture_output=True)
    # neutral placeholder so a new film without Art Direction never inherits netflix-cold palette; write_gfx replaces it once ready
    json.dump({"palette": {}, "fonts": {}, "design": {}, "motion": {}, "status": "pending_art_direction",
               "_note": "written by doc.py gfx once Art Direction (gfx_skills.json) or a preset style is ready"},
              open(os.path.join(rem, "src", "style.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if card:                                   # voice, budget, PHIEU_PHIM.md, the first HANDOVER.md
        from .intake import apply
        apply(root, card)
        script_note += f"\n  phiếu phim: giọng {card['voice']['id']} tốc độ {card['voice'].get('speed')}, {card['language']} -> film.json; 04_Scripts_Code/PHIEU_PHIM.md; 05_Renders/HANDOVER.md"
    from .ctx import Project
    from .style import write_gfx
    write_gfx(Project(root))                   # src/style.json for the Remotion graphics
    print(f"new project: {root}\n  style: {style_note}  (film.json style = {style_val}; change: doc.py <prj> style set <preset | file>)"
          f"\n  {script_note}\n  next: python doc.py \"{name.split('.')[0]}\" voice")
