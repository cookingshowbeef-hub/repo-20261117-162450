"""Index of the font library, read from the font files themselves (not from what a download said).

  python tools/font_index.py [<fonts_dir>]      default templates/remotion/public/fonts -> <fonts_dir>/FONTS.json
  python tools/font_index.py check <family> [<text>]   does the library have this family, which weights, does it draw <text>

Per file: family (name table), weight range (variable 'wght' axis or OS/2 weight class), italic, licence (name id 13/14),
Vietnamese coverage (every letter of a test string with all the tone marks), missing Vietnamese letters, glyph count.
The Remotion font gate and qa.js check the rendered text at render time; this index is for choosing fonts for a style.
Needs fontTools (pip install fonttools==4.55.3).
"""
import glob, json, os, sys

from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "..", "templates", "remotion", "public", "fonts")
VI = "ăâđêôơưĂÂĐÊÔƠƯàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ" \
     "ÀẢÃÁẠẰẲẴẮẶẦẨẪẤẬÈẺẼÉẸỀỂỄẾỆÌỈĨÍỊÒỎÕÓỌỒỔỖỐỘỜỞỠỚỢÙỦŨÚỤỪỬỮỨỰỲỶỸÝỴ"


def name(f, i):
    r = f["name"].getName(i, 3, 1, 0x409) or f["name"].getName(i, 1, 0, 0)
    return str(r) if r else None


def info(path):
    f = TTFont(path, lazy=True)
    cmap = f.getBestCmap() or {}
    fam = name(f, 16) or name(f, 1)
    if "fvar" in f:
        ax = {a.axisTag: (a.minValue, a.maxValue) for a in f["fvar"].axes}
        w = ax.get("wght")
        weight = f"{int(w[0])} {int(w[1])}" if w else str(f["OS/2"].usWeightClass)
        axes = sorted(ax)
    else:
        weight, axes = str(f["OS/2"].usWeightClass), []
    sub = (name(f, 17) or name(f, 2) or "").lower()
    italic = "italic" in sub or bool(f["OS/2"].fsSelection & 1)
    miss = [c for c in VI if ord(c) not in cmap]
    lic = (name(f, 13) or "").replace("\n", " ")
    return {"file": "fonts/" + os.path.basename(path), "family": fam, "weight": weight, "italic": italic, "axes": axes,
            "vietnamese": not miss, "vi_missing": "".join(miss[:20]), "glyphs": len(cmap),
            "license": "OFL-1.1" if "Open Font License" in lic or "OFL" in lic else (lic[:80] or "unknown"),
            "license_url": name(f, 14)}


def index(d):
    rows = [info(p) for p in sorted(glob.glob(os.path.join(glob.escape(d), "*.[ot]tf")))]
    fams = {}
    for r in rows:
        x = fams.setdefault(r["family"], {"files": [], "vietnamese": True, "license": r["license"]})
        x["files"].append({k: r[k] for k in ("file", "weight", "italic")})
        x["vietnamese"] &= r["vietnamese"]
    out = {"_doc": "written by tools/font_index.py from the font files; open-licence fonts only (no commercial files here)",
           "families": fams, "files": rows}
    dst = os.path.join(d, "FONTS.json")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for fam, x in sorted(fams.items()):
        ws = ", ".join(f["weight"] + (" i" if f["italic"] else "") for f in x["files"])
        print(f"{fam:20s} {x['license']:8s} VI {'yes' if x['vietnamese'] else 'NO '}  weights {ws}")
    print(f"-> {dst}")
    licence_file(d, rows)
    return out


def licence_file(d, rows):
    """<fonts_dir>/OFL.txt: every OFL family's copyright notice (name id 0 of its own files) + the OFL 1.1 text, kept from the
    current OFL.txt. The OFL requires both whenever the fonts are redistributed (the public repo). A font that is not OFL
    is named here and needs its own licence file next to it."""
    p = os.path.join(d, "OFL.txt")
    old = open(p, encoding="utf-8").read().splitlines() if os.path.exists(p) else []
    i = next((k for k, l in enumerate(old) if l.startswith("SIL OPEN FONT LICENSE Version 1.1")), None)
    if i is None:
        print(f"! {p}: no OFL 1.1 text to keep; copy it from https://openfontlicense.org first")
        return
    body = old[max(0, i - 1):]
    fams, other = {}, []
    for r in rows:
        if r["license"] != "OFL-1.1":
            other.append(os.path.basename(r["file"]))
            continue
        c = (name(TTFont(os.path.join(d, os.path.basename(r["file"])), lazy=True), 0) or "").replace("\n", " ").strip()
        fams.setdefault((r["family"], c), []).append(os.path.basename(r["file"]))
    out = ["Fonts in this folder (unmodified files) and their copyright notices,",
           "read from each font file's own name table (nameID 0):", ""]
    for (fam, c), fs in fams.items():
        out += [f"{fam}: {c}", "  files: " + ", ".join(fs)]
    out += ["", "All of the fonts above are licensed under the SIL Open Font License, Version 1.1.",
            "This license is copied below, and is also available with a FAQ at:", "https://openfontlicense.org", "", ""]
    open(p, "w", encoding="utf-8", newline="\n").write("\n".join(out + body).rstrip() + "\n")
    print(f"-> {p} ({len(fams)} OFL families)")
    for f in other:
        print(f"! {f}: not OFL - put its own licence file next to it before it goes to the public repo")


def check(fam, text, d):
    rows = [r for r in (info(p) for p in glob.glob(os.path.join(glob.escape(d), "*.[ot]tf"))) if (r["family"] or "").lower() == fam.lower()]
    if not rows:
        sys.exit(f"{fam}: not in the library ({d})")
    for r in rows:
        cmap = TTFont(os.path.join(d, os.path.basename(r["file"])), lazy=True).getBestCmap()
        miss = sorted({c for c in text if not c.isspace() and ord(c) not in cmap})
        print(f"{r['file']}  weight {r['weight']}  italic {r['italic']}  missing: {''.join(miss) or 'none'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["check"]:
        if len(a) < 2:
            sys.exit(__doc__)
        check(a[1], a[2] if len(a) > 2 else VI, DEFAULT)
    else:
        index(a[0] if a else DEFAULT)
