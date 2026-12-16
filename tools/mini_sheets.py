"""Compact Vision-optimal contact sheets (<=1568px): first N candidates per query (Pexels + Pixabay interleaved)
-> candidates/<set>/mini_N.jpg, 6 cols x 6 rows of 256x162 (= 1536x972, zero Claude Vision server downscaling).

  python tools/mini_sheets.py "<project>" intro,school 4
  python tools/mini_sheets.py "<project>" all 4
"""
import json, os, sys
import numpy as np, cv2


def build_mini(cand_dir, per_query=4, cols=6, rows=6):
    cp = os.path.join(cand_dir, "candidates.json")
    if not os.path.exists(cp):
        return 0, 0
    C = json.load(open(cp, encoding="utf-8"))
    byq = {}
    for cid, c in C.items():
        byq.setdefault(c["q"], []).append(cid)
    order = []
    for q, ids in byq.items():
        px = [i for i in ids if i.startswith("px")]
        pb = [i for i in ids if i.startswith("pb")]
        mix = [x for pair in zip(px, pb) for x in pair] + px[len(pb):] + pb[len(px):]
        order += mix[:per_query]
    tiles = []
    for cid in order:
        p = os.path.join(cand_dir, cid.replace(":", "_") + ".jpg")
        im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR) if os.path.exists(p) else None
        if im is None:
            continue
        im = np.pad(cv2.resize(im, (256, 144), interpolation=cv2.INTER_AREA), ((0, 18), (0, 0), (0, 0)))
        cv2.putText(im, f"{cid} {C[cid]['q'][:18]}", (3, 157), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(im)
    for fn in os.listdir(cand_dir):
        if fn.startswith("mini_") and fn.endswith(".jpg"):
            try:
                os.remove(os.path.join(cand_dir, fn))
            except OSError:
                pass
    per = cols * rows
    for k in range(0, len(tiles), per):
        part = tiles[k:k + per] + [np.zeros_like(tiles[0])] * (-len(tiles[k:k + per]) % cols)
        grid = np.vstack([np.hstack(part[i:i + cols]) for i in range(0, len(part), cols)])
        cv2.imencode(".jpg", grid, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tofile(os.path.join(cand_dir, f"mini_{k // per + 1}.jpg"))
    return len(tiles), -(-len(tiles) // per) if tiles else 0


if __name__ == "__main__":
    root = sys.argv[1]
    raw_sets = sys.argv[2]
    N = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    croot = os.path.join(root, "02_B-Roll", "candidates")
    sets = (sorted(d for d in os.listdir(croot) if os.path.isdir(os.path.join(croot, d)))
            if raw_sets in ("all", "*", "--all") else [s.strip() for s in raw_sets.split(",") if s.strip()])
    for s in sets:
        nt, ns = build_mini(os.path.join(croot, s), per_query=N)
        print(s, nt, "tiles,", ns, "sheets")
