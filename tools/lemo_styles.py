"""Graphics style references from the Lemo-Opuscar library (github.com/lemomo-ai/lemo-opuscar), kept on this machine only.

  python tools/lemo_styles.py                 fetch the documentary set (DOC_SET) into ~/.docpipe/lemo-styles/<slug>/
  python tools/lemo_styles.py add <slug> ...  fetch more styles (any of the library's 99; names: list)
  python tools/lemo_styles.py list            every style in the library, with its category
  python tools/lemo_styles.py show <slug>     the reference's main sections (essence, colour, type, motion, native moves);
                                              fetches the style first if this machine does not have it

Each style folder gets STYLE.md (the style prompt), style.json (name, uses) and poster.jpg (a frame of its demo film).
The skill doc-gfx-styles reads them to design graphics for doc.py films (Remotion), not to make Lemo films.

Licence: the library's docs (STYLE.md) are CC BY-NC 4.0 with an extra permission to follow and adapt them for your own
films, commercial ones included. So they stay in ~/.docpipe, outside the public engine repo: never commit or paste them
into the repo. Films made with them are the user's own.
"""
import json, os, re, sys, urllib.request

RAW = "https://raw.githubusercontent.com/lemomo-ai/lemo-opuscar/main/styles/{slug}/{file}"
TREE = "https://api.github.com/repos/lemomo-ai/lemo-opuscar/git/trees/HEAD?recursive=1"
DEST = os.path.join(os.path.expanduser("~"), ".docpipe", "lemo-styles")
DOC_SET = ["map-explainer", "satellite-briefing", "archive-lighttable", "dataviz", "data-physical", "dark-documentary",
           "lidar-survey", "transit-map", "iso-infographic", "hardcore-info", "visual-investigation", "kino-montage",
           "newsreel", "engraving", "briefing-board"]
SECTIONS = (1, 3, 4, 5, 8)          # essence, colour, type, motion, native moves: what designing a graphic needs


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "docpipe-lemo-styles"}), timeout=60) as r:
        return r.read()


def fetch(slugs):
    for s in slugs:
        d = os.path.join(DEST, s)
        os.makedirs(d, exist_ok=True)
        for f in ("STYLE.md", "style.json", "poster.jpg"):
            try:
                open(os.path.join(d, f), "wb").write(get(RAW.format(slug=s, file=f)))
            except Exception as e:
                print(f"  ! {s}/{f}: {e}")
        j = json.load(open(os.path.join(d, "style.json"), encoding="utf-8")) if os.path.exists(os.path.join(d, "style.json")) else {}
        print(f"  {s:<22} {j.get('en', '?')}  ({j.get('category_en', '')})")
    print(f"-> {DEST}")


def library():
    t = json.loads(get(TREE))["tree"]
    return sorted({p["path"].split("/")[1] for p in t if p["path"].startswith("styles/") and p["path"].endswith("/style.json")})


def show(slug):
    p = os.path.join(DEST, slug, "STYLE.md")
    if not os.path.exists(p):                         # a new machine, or a style outside the set: fetch it first
        fetch([slug])
    if not os.path.exists(p):
        sys.exit(f"{slug}: could not fetch it (offline, or no such style: python tools/lemo_styles.py list)")
    s = open(p, encoding="utf-8").read()
    for n in SECTIONS:
        m = re.search(r"\n(## %d\.[^\n]*\n.*?)(?=\n## |\Z)" % n, s, re.S)
        if m:
            print(m.group(1).strip(), "\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a:
        return fetch(DOC_SET)
    if a[0] == "add" and a[1:]:
        return fetch(a[1:])
    if a[0] == "list":
        have = set(os.listdir(DEST)) if os.path.isdir(DEST) else set()
        for s in library():
            print(("* " if s in have else "  ") + s)
        return print("(* = on this machine)")
    if a[0] == "show" and a[1:]:
        return show(a[1])
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
