"""Check a native Premiere XML before handing it over (rules from films 04-05).

    python tools/check_premiere_xml.py "<project folder>"   [or the path of a timeline.xml]

Fails (exit 1) when: a pathurl's file is missing; a path goes through links/ or premiere/audio/ (copies);
a clip name differs from its file's name; bins are not exactly Voice, Music, SFX, Footage, Render;
a '&' is written as %26 (Premiere drops it, film 05); a file sits in another film's folder (the folder alone would not
travel: SFX of films 04-10). Prints the sequence size and frame rate. Prints the music files so you can see which score is in.
"""
import os
import sys
from urllib.parse import unquote
from xml.dom import minidom

BINS = ["Voice", "Music", "SFX", "Footage", "Render"]


def main(arg):
    xml = arg if arg.lower().endswith(".xml") else os.path.join(arg, "05_Renders", "premiere", "timeline.xml")
    raw = open(xml, encoding="utf-8").read()
    d = minidom.parse(xml)
    files = {}
    for f in d.getElementsByTagName("file"):
        u = f.getElementsByTagName("pathurl")
        if u:
            files[f.getAttribute("id")] = unquote(u[0].firstChild.data.replace("file://localhost/", ""))
    errs = []
    errs += [f"missing file: {x}" for x in files.values() if not os.path.exists(("\\\\?\\" + os.path.abspath(x)) if len(os.path.abspath(x)) >= 250 and os.name == "nt" else x)]
    errs += [f"copy/link path: {x}" for x in files.values() if "links/" in x or "premiere/audio" in x]
    # a film handed to another machine as its own folder must not reach into another film's folder (SFX, film 04-10):
    # shared sound effects come from the SFX library (ctx.SFX_LIBRARY), not from the film that downloaded them first
    root = os.path.normcase(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(xml)))))
    films = os.path.normcase(os.path.dirname(root))
    for x in files.values():
        p = os.path.normcase(os.path.abspath(x))
        if p.startswith(films + os.sep) and not p.startswith(root + os.sep):
            errs.append(f"another film's file: {x} (use the shared library: fs:<name> / its own path)")
    for c in d.getElementsByTagName("clipitem"):
        fe = c.getElementsByTagName("file")
        if fe and fe[0].getAttribute("id") in files:
            name = c.getElementsByTagName("name")[0].firstChild.data
            base = os.path.basename(files[fe[0].getAttribute("id")])
            if name != base:
                errs.append(f"clip name {name!r} != file {base!r}")
    bins = [b.getElementsByTagName("name")[0].firstChild.data for b in d.getElementsByTagName("bin")]
    if bins != BINS:
        errs.append(f"bins {bins} (want {BINS})")
    if "%26" in raw:
        errs.append("'&' written as %26 in a pathurl (Premiere drops it): fix docpipe/premiere.py pathurl")
    music = sorted({os.path.basename(x) for x in files.values() if os.sep + "music" in x.lower().replace("/", os.sep)
                    or "nhạc" in x.lower()})
    seq = d.getElementsByTagName("sequence")[0]
    fmt = seq.getElementsByTagName("format")[0]
    tag = lambda el, n: el.getElementsByTagName(n)[0].firstChild.data
    rate = seq.getElementsByTagName("rate")[0]
    fps = "29.97" if tag(rate, "ntsc") == "TRUE" and tag(rate, "timebase") == "30" else tag(rate, "timebase")
    print(f"{xml}\n  sequence {tag(fmt, 'width')}x{tag(fmt, 'height')} @ {fps} fps\n  {len(files)} files, bins {bins}\n  music: {music}")
    for e in errs:
        print("  ERROR", e)
    print("  OK" if not errs else f"  {len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
