"""Open geodata asset library for the map graphics (V3). Every asset is saved with a meta.json: source, licence and the
attribution to show, acquisition date/time, bbox, CRS, processing, the command that made it.

  python tools/geo_assets.py osm  <set> --bbox W,S,E,N [--layers coastline,rivers,canals,dykes,admin]
  python tools/geo_assets.py dem  <set> --bbox W,S,E,N [--width 1920]       Copernicus DEM GLO-30 -> dem.tif, hillshade.png, relief.png
  python tools/geo_assets.py s2   <set> --bbox W,S,E,N [--from 2023-06-01 --to 2023-10-31] [--max-cloud 20] [--pick 6] [--width 1920]
                                                                           (zooming in? --width 3x the frame: a 4x zoom of 1920 px is blurry)
                                                                          least-cloud Sentinel-2 L2A true colour (one real scene, its date)
  python tools/geo_assets.py list                                         what the library holds
  python tools/geo_assets.py use  <set> "<project dir>"                   copy the set into <project>/06_Graphics/remotion/public/assets/geo/<set>/

Library: $DOCPIPE_GEO, else "<Scripts & Engine>/04. Geo Assets - Thư viện dữ liệu mở" (outside the public repo: rasters are large).
Rasters are reprojected to EPSG:4326 on the exact bbox, the projection the Remotion map family assumes (equirectangular,
cos(lat) aspect). Honesty rules (QUY_TRINH / KE_HOACH_HINH): Sentinel-2 optical imagery is a photo of the surface, never a
subsidence or InSAR product; a DEM is elevation, not change. Rates of ground motion need a real InSAR velocity product.
Network: Overpass API (OSM, ODbL), AWS open data copernicus-dem-30m, Element 84 Earth Search STAC (sentinel-2-l2a COGs).
Needs rasterio (pip install rasterio==1.4.3).
"""
import datetime, glob, json, math, os, shutil, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get("DOCPIPE_GEO") or os.path.normpath(os.path.join(HERE, "..", "..", "04. Geo Assets - Thư viện dữ liệu mở"))
UA = {"User-Agent": "docpipe-geo/1.0"}

OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
LAYERS = {   # Overpass filters (ways, output with geometry)
    "coastline": 'way["natural"="coastline"]',
    "rivers": 'way["waterway"="river"]',
    "canals": 'way["waterway"="canal"]',
    "dykes": 'way["man_made"="dyke"];way["barrier"="wall"]["wall"="flood_wall"];way["man_made"="breakwater"]',
    "admin": 'relation["boundary"="administrative"]["admin_level"~"^(4|5)$"]',
}
DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif"
STAC = "https://earth-search.aws.element84.com/v1/search"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def get(url, data=None, binary=False, timeout=180, ctype=None):
    req = urllib.request.Request(url, data=data, headers=dict(UA, **({"Content-Type": ctype} if ctype else {})))
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return b if binary else b.decode("utf-8")


def setdir(name):
    d = os.path.join(LIB, name)
    os.makedirs(d, exist_ok=True)
    return d


def write_meta(d, kind, extra):
    p = os.path.join(d, "meta.json")
    meta = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"set": os.path.basename(d), "assets": {}}
    meta["assets"][kind] = dict(extra, fetched=now(), command="python tools/geo_assets.py " + " ".join(sys.argv[1:]))
    json.dump(meta, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- OSM
def osm(name, bbox, layers):
    w, s, e, n = bbox
    d = setdir(name)
    for lay in layers:
        q = "".join(f"{f}({s},{w},{n},{e});" for f in LAYERS[lay].split(";"))
        body = urllib.parse.urlencode({"data": f"[out:json][timeout:120];({q});out geom;"}).encode()
        js, err = None, None
        for url in OVERPASS * 2:                                         # public servers are busy: retry, then the mirrors
            try:
                js = json.loads(get(url, data=body)); break
            except Exception as e:
                err = e; time.sleep(5)
        if js is None:
            sys.exit(f"Overpass unavailable ({err})")
        feats = []
        for el in js.get("elements", []):
            tags = el.get("tags", {})
            if el["type"] == "way" and el.get("geometry"):
                feats.append({"type": "Feature", "properties": {"name": tags.get("name"), "osm_id": el["id"], **{k: tags[k] for k in ("waterway", "natural", "man_made") if k in tags}},
                              "geometry": {"type": "LineString", "coordinates": [[p["lon"], p["lat"]] for p in el["geometry"]]}})
            elif el["type"] == "relation":
                lines = [[[p["lon"], p["lat"]] for p in m["geometry"]] for m in el.get("members", []) if m.get("geometry") and m.get("role") == "outer"]
                if lines:
                    feats.append({"type": "Feature", "properties": {"name": tags.get("name"), "osm_id": el["id"], "admin_level": tags.get("admin_level")},
                                  "geometry": {"type": "MultiLineString", "coordinates": lines}})
        gj = {"type": "FeatureCollection", "bbox": bbox, "features": feats}
        json.dump(gj, open(os.path.join(d, f"osm_{lay}.geojson"), "w", encoding="utf-8"), ensure_ascii=False)
        write_meta(d, f"osm_{lay}.geojson", {"source": "OpenStreetMap via Overpass API", "license": "ODbL-1.0",
                   "attribution": "© OpenStreetMap contributors", "bbox": bbox, "crs": "EPSG:4326", "features": len(feats),
                   "acquired": f"OSM database state at {now()[:10]}", "query": LAYERS[lay]})
        print(f"osm {lay}: {len(feats)} features -> {d}")


# ---------------------------------------------------------------- rasters: reproject a source window to EPSG:4326 on the bbox
def grid(bbox, width):
    w, s, e, n = bbox
    lat0 = math.radians((s + n) / 2)
    height = int(round(width * (n - s) / ((e - w) * math.cos(lat0))))
    from rasterio.transform import from_bounds
    return width, height, from_bounds(w, s, e, n, width, height)


def warp_to(src_paths, bbox, width, band_indexes=None, resampling="bilinear", dtype=None, feather=0):
    """Reproject and mosaic. feather > 0 (pixels): where tiles overlap they are blended with weights that ramp up from each
    tile's own edge, so a tile-to-tile tone step (Sentinel-2 L2A is atmospherically corrected tile by tile) fades over the
    overlap instead of showing as a hard seam. feather = 0 keeps the old rule (a later tile wins)."""
    import numpy as np
    import rasterio
    from rasterio.warp import reproject, Resampling
    W, H, T = grid(bbox, width)
    out = None
    acc = wsum = None
    for sp in src_paths:
        with rasterio.open(sp) as src:
            bands = band_indexes or list(range(1, src.count + 1))
            dst = np.zeros((len(bands), H, W), dtype=dtype or src.dtypes[0])
            for i, b in enumerate(bands):
                reproject(rasterio.band(src, b), dst[i], dst_transform=T, dst_crs="EPSG:4326", resampling=getattr(Resampling, resampling),
                          src_nodata=src.nodata, dst_nodata=0)
        if feather:
            from scipy.ndimage import distance_transform_edt
            valid = dst.sum(axis=0) > 0
            w = np.clip(distance_transform_edt(valid) / feather, 0, 1).astype("float32")
            acc = dst.astype("float32") * w if acc is None else acc + dst.astype("float32") * w
            wsum = w if wsum is None else wsum + w
        else:
            out = dst if out is None else np.where(dst != 0, dst, out)
    if feather:
        out = np.where(wsum > 0, acc / np.maximum(wsum, 1e-6), 0).round().astype(dtype or "uint8")
    return out, T


def save_png(path, arr):
    from PIL import Image
    Image.fromarray(arr).save(path)


# ---------------------------------------------------------------- Copernicus DEM GLO-30
def dem_tiles(bbox):
    w, s, e, n = bbox
    for lat in range(math.floor(s), math.floor(n) + 1):
        for lon in range(math.floor(w), math.floor(e) + 1):
            ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
            yield f"Copernicus_DSM_COG_10_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"


def hillshade(z, cell, az=315, alt=40):
    import numpy as np
    gy, gx = np.gradient(z.astype("float64"), cell[1], cell[0])
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, h = math.radians(360 - az + 90), math.radians(alt)
    return np.clip(np.sin(h) * np.cos(slope) + np.cos(h) * np.sin(slope) * np.cos(a - aspect), 0, 1)


def dem(name, bbox, width):
    import numpy as np
    import rasterio
    d = setdir(name)
    srcs = []
    for t in dem_tiles(bbox):
        url = "/vsicurl/" + DEM_URL.format(n=t)
        try:
            with rasterio.open(url):
                srcs.append(url)
        except Exception:
            print(f"  (no tile {t}: open sea)")
    if not srcs:
        sys.exit("no Copernicus DEM tile in this bbox")
    z, T = warp_to(srcs, bbox, width, dtype="float32")
    z = z[0]
    with rasterio.open(os.path.join(d, "dem.tif"), "w", driver="GTiff", width=z.shape[1], height=z.shape[0], count=1, dtype="float32",
                       crs="EPSG:4326", transform=T, compress="deflate") as o:
        o.write(z, 1)
    lat0 = math.radians((bbox[1] + bbox[3]) / 2)
    cell = (abs(T.a) * 111320 * math.cos(lat0), abs(T.e) * 110540)
    hs = hillshade(z, cell)
    save_png(os.path.join(d, "hillshade.png"), (hs * 255).astype("uint8"))
    lo, hi = float(np.percentile(z[z > 0], 1)) if (z > 0).any() else 0.0, float(np.percentile(z, 99.5))
    ramp = np.array([[20, 46, 60], [52, 84, 62], [120, 128, 84], [196, 180, 136], [244, 238, 226]], float)
    u = np.clip((z - lo) / max(hi - lo, 1e-6), 0, 1) * (len(ramp) - 1)
    i = np.minimum(u.astype(int), len(ramp) - 2)
    col = ramp[i] + (ramp[i + 1] - ramp[i]) * (u - i)[..., None]
    col = col * (0.55 + 0.45 * hs[..., None])
    col[z <= 0] = [12, 22, 30]                                           # sea / no data
    save_png(os.path.join(d, "relief.png"), np.clip(col, 0, 255).astype("uint8"))
    common = {"source": "Copernicus DEM GLO-30 (AWS Open Data: copernicus-dem-30m)", "license": "Copernicus DEM licence (GLO-30: free, worldwide)",
              "attribution": "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the EU and ESA",
              "acquired": "TanDEM-X acquisitions 2011-2015 (edited DSM)", "bbox": bbox, "crs": "EPSG:4326", "tiles": [s.split("/")[-1] for s in srcs],
              "note": "elevation of the surface (DSM: includes buildings), not ground motion"}
    write_meta(d, "dem.tif", dict(common, unit="m", min=float(z.min()), max=float(z.max())))
    write_meta(d, "hillshade.png", dict(common, processing="hillshade az 315 alt 40"))
    write_meta(d, "relief.png", dict(common, processing=f"colour ramp {lo:.1f}..{hi:.1f} m x hillshade; sea/no data dark", legend={"min": round(lo, 1), "max": round(hi, 1), "unit": "m", "ramp": ["#%02x%02x%02x" % tuple(int(v) for v in c) for c in ramp]}))
    print(f"dem: {z.shape[1]}x{z.shape[0]} {z.min():.1f}..{z.max():.1f} m -> {d}")


# ---------------------------------------------------------------- Sentinel-2 L2A true colour (one real scene)
def s2(name, bbox, width, t0, t1, max_cloud, pick=1):
    import numpy as np
    d = setdir(name)
    body = {"collections": ["sentinel-2-l2a"], "bbox": bbox, "datetime": f"{t0}T00:00:00Z/{t1}T23:59:59Z", "limit": 100,
            "query": {"eo:cloud_cover": {"lt": max_cloud}}}
    js = json.loads(get(STAC, data=json.dumps(body).encode(), timeout=120, ctype="application/json"))
    feats = js.get("features", [])
    if not feats:
        sys.exit(f"no Sentinel-2 L2A scene under {max_cloud}% cloud in {t0}..{t1}")
    # one acquisition date: the tiles (MGRS squares) of that pass are mosaicked; the date with the least cloud over the bbox wins
    by_day = {}
    for f in feats:
        if f["assets"].get("visual", {}).get("href"):
            by_day.setdefault(f["properties"]["datetime"][:10], []).append(f)
    w, s_, e, n = bbox

    def covers(fs):
        return min(x["bbox"][0] for x in fs) <= w and min(x["bbox"][1] for x in fs) <= s_ and max(x["bbox"][2] for x in fs) >= e and max(x["bbox"][3] for x in fs) >= n
    days = sorted(by_day.items(), key=lambda kv: (not covers(kv[1]), max(x["properties"].get("eo:cloud_cover", 100) for x in kv[1])))
    # the scene cloud % is for the whole 110 km tile: try the `pick` best days and keep the one with the fewest cloud-white
    # pixels inside the bbox itself
    best = None
    for day, fs in days[:max(1, pick)]:
        hrefs = [x["assets"]["visual"]["href"] for x in fs]
        rgb, T = warp_to(["/vsicurl/" + h for h in hrefs], bbox, width, dtype="uint8", feather=max(8, width // 15))
        valid = rgb.sum(axis=0) > 0
        cloud = float(((rgb.min(axis=0) > 200) & valid).sum() / max(valid.sum(), 1))
        print(f"  {day}: {len(fs)} tile(s), cloud-white in bbox {100 * cloud:.1f}%, no data {100 * (1 - valid.mean()):.1f}%")
        score = (valid.mean() < 0.99, cloud)                            # a full bbox first, then the least cloud
        if best is None or score < best[0]:
            best = (score, day, fs, rgb, T)
    (_, cloud_bbox), day, fs, rgb, T = best
    f = min(fs, key=lambda x: x["properties"].get("eo:cloud_cover", 100))
    img = np.moveaxis(rgb, 0, -1)
    if (img.sum(axis=2) == 0).mean() > 0.02:
        print(f"  ! {100 * (img.sum(axis=2) == 0).mean():.0f}% of the bbox outside the scene (no data, black)")
    save_png(os.path.join(d, "s2_truecolor.png"), img)
    P = f["properties"]
    write_meta(d, "s2_truecolor.png", {"source": "Copernicus Sentinel-2 L2A via Element 84 Earth Search (AWS Open Data)",
               "license": "Copernicus Sentinel data terms (free, full and open)", "attribution": f"Contains modified Copernicus Sentinel data {P['datetime'][:4]}",
               "scene": [x["id"] for x in fs], "acquired": P["datetime"], "cloud_cover": P.get("eo:cloud_cover"), "cloud_white_in_bbox": round(cloud_bbox, 4), "platform": P.get("platform"),
               "bbox": bbox, "crs": "EPSG:4326", "processing": f"TCI (true colour) reprojected to EPSG:4326, bilinear, {width} px wide, tile overlaps feathered",
               "note": "optical photo of the surface on that date; not an InSAR / subsidence product"})
    print(f"s2: {f['id']} {P['datetime']} cloud {P.get('eo:cloud_cover')}% -> {d}")


def lst():
    for m in sorted(glob.glob(os.path.join(LIB, "*", "meta.json"))):
        meta = json.load(open(m, encoding="utf-8"))
        print(meta["set"])
        for k, a in meta["assets"].items():
            print(f"   {k:22s} {a.get('license', '')[:40]:42s} {str(a.get('acquired', ''))[:40]}")


def use(name, prj):
    src = os.path.join(LIB, name)
    dst = os.path.join(prj, "06_Graphics", "remotion", "public", "assets", "geo", name)
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(src):
        shutil.copy2(os.path.join(src, f), dst)
    print(f"{name} -> {dst}  (props: image \"assets/geo/{name}/<file>\", source = meta.json attribution)")


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if not a:
        sys.exit(__doc__)
    bbox = [float(x) for x in opt("--bbox", "0,0,0,0").split(",")]
    if a[0] == "osm":
        osm(a[1], bbox, opt("--layers", "coastline,rivers,canals,dykes").split(","))
    elif a[0] == "dem":
        dem(a[1], bbox, int(opt("--width", 1920)))
    elif a[0] == "s2":
        s2(a[1], bbox, int(opt("--width", 1920)), opt("--from", "2023-06-01"), opt("--to", "2023-10-31"), float(opt("--max-cloud", 20)), int(opt("--pick", 1)))
    elif a[0] == "list":
        lst()
    elif a[0] == "use":
        use(a[1], a[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
