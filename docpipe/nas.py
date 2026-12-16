"""NAS / local folder B-roll scanner, mini contact-sheet builder, and missing-footage shopping list (Stage 2 step 1).

  doc.py <prj> nas [scan] ["<folder1>" "<folder2>" ...] [--no-sheets] [--per-sheet 24]
      Index video clips in the user-supplied NAS folder(s) (saved into 04_Scripts_Code/film.json "nas_folders")
      -> 02_B-Roll/local/index.json + 02_B-Roll/local/clips.tsv + 02_B-Roll/local/sheets/<group>_mini_N.jpg
      Existing lk:<id> codes are preserved across re-scans when the user downloads new files into the folder.

  doc.py <prj> nas gaps [--handover]
      Compare media_spec.BROLL sets/queries (and narration duration budget) against vetted lk:* picks in picks.json
      (and raw NAS index candidates) -> 02_B-Roll/MISSING_NAS_BROLL.md + 02_B-Roll/local/missing_nas.json.
      With --handover: writes the missing download list into "## Chờ người dùng" of 05_Renders/HANDOVER.md.

  doc.py <prj> nas list
      Print configured nas_folders, indexed clip count, vetted lk:* picks, and missing topic summary.
"""
from concurrent.futures import ThreadPoolExecutor
import glob, hashlib, json, math, os, re, subprocess, sys, unicodedata
import cv2, numpy as np
from .ctx import CACHE_DIR

NAS_PROBE_CACHE = os.path.join(CACHE_DIR, "nas_probe_cache.json")

VIDEO_EXTS = (".mp4", ".mov", ".m4v", ".mkv")
SKIP_DIRS = {"_raw", "_check", "unused", "thumbs", "sheets", "$recycle.bin", ".appledouble", "@eadir", "__macosx", "_legacy_project_clips"}
STOP_WORDS = {
    "a", "an", "and", "are", "at", "by", "close", "closeup", "drone", "for", "from", "footage", "hd", "in", "into",
    "landscape", "of", "on", "over", "shot", "slow", "motion", "the", "to", "up", "video", "view", "wide", "with", "4k", "aerial",
}


def _norm_folders(val):
    if not val:
        return []
    raw = val if isinstance(val, list) else re.split(r"[;\r\n]+", str(val))
    out = []
    seen = set()
    for p in raw:
        s = str(p or "").strip().strip('"').strip("'")
        if not s:
            continue
        ap = os.path.abspath(s)
        k = os.path.normcase(ap)
        if k not in seen:
            seen.add(k)
            out.append(ap)
    return out


def _save_nas_folders(P, folders):
    fp = os.path.join(P.code, "film.json")
    cfg = json.load(open(fp, encoding="utf-8-sig"))
    merged = _norm_folders(list(cfg.get("nas_folders") or []) + list(folders))
    cfg["nas_folders"] = merged
    P.cfg["nas_folders"] = merged
    json.dump(cfg, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return merged


def _slug_ascii(text, limit=16):
    t = unicodedata.normalize("NFKD", str(text or "").replace("đ", "d").replace("Đ", "D"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    parts = [w for w in re.findall(r"[a-z0-9]+", t) if not w.isdigit()]
    if not parts:
        parts = re.findall(r"[a-z0-9]+", t)
    s = "_".join(parts)[:limit].strip("_")
    return s or "nas"


def _group_for(root, filepath):
    rel_dir = os.path.relpath(os.path.dirname(filepath), root)
    if rel_dir in (".", ""):
        return _slug_ascii(os.path.basename(root), 14)
    first = rel_dir.split(os.sep)[0]
    # Strip leading numbering like "01 - Ella (...)" or "17. Bạch tuộc"
    cleaned = re.sub(r"^\d+(?:\.\d+)?\s*[-._)]\s*", "", first)
    cleaned = cleaned.split("(")[0].split(" - ")[0].strip() or first
    return _slug_ascii(cleaned, 14)


def _probe_video(path):
    try:
        cmd = [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate,duration:format=duration",
            "-of", "json", path,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25)
        if r.returncode != 0 or not r.stdout.strip():
            return None
        j = json.loads(r.stdout)
        st = (j.get("streams") or [{}])[0]
        w = int(st.get("width") or 0)
        h = int(st.get("height") or 0)
        dur_s = st.get("duration") or (j.get("format") or {}).get("duration") or 0
        dur = round(float(dur_s), 2) if dur_s else 0.0
        rfps = str(st.get("r_frame_rate") or "30/1")
        num, _, den = rfps.partition("/")
        fps = round(float(num) / max(1.0, float(den or 1)), 2) if num.replace(".", "").isdigit() else 30.0
        if w <= 0 or h <= 0:
            return None
        return {"w": w, "h": h, "dur": dur, "fps": fps}
    except Exception:
        return None


def _extract_thumb(video_path, dur, dst_jpg):
    if os.path.isfile(dst_jpg) and os.path.getsize(dst_jpg) > 500:
        return True
    os.makedirs(os.path.dirname(dst_jpg), exist_ok=True)
    ss = max(0.0, round((dur or 4.0) * 0.35, 2))
    try:
        cmd = [
            "ffmpeg", "-nostdin", "-v", "error", "-y",
            "-ss", str(ss), "-i", video_path,
            "-frames:v", "1", "-vf", "scale=360:202:force_original_aspect_ratio=increase,crop=360:202",
            "-q:v", "4", dst_jpg,
        ]
        subprocess.run(cmd, capture_output=True, timeout=30)
        if os.path.isfile(dst_jpg) and os.path.getsize(dst_jpg) > 500:
            return True
    except Exception:
        pass
    # Fallback via OpenCV if -ss seek landed past EOF
    try:
        cap = cv2.VideoCapture(video_path)
        ok, frame = cap.read()
        cap.release()
        if ok and frame is not None:
            im = cv2.resize(frame, (360, 202), interpolation=cv2.INTER_AREA)
            cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 84])[1].tofile(dst_jpg)
            return True
    except Exception:
        pass
    return False


def _make_tile(thumb_jpg, cid, meta):
    im = cv2.imdecode(np.fromfile(thumb_jpg, np.uint8), cv2.IMREAD_COLOR) if os.path.isfile(thumb_jpg) else None
    if im is None:
        return None
    if im.shape[1] != 360 or im.shape[0] != 184:
        im = cv2.resize(im, (360, 184), interpolation=cv2.INTER_AREA)
    bar = np.full((24, 360, 3), (20, 22, 26), dtype=np.uint8)
    fn_ascii = unicodedata.normalize("NFKD", os.path.splitext(meta.get("file", ""))[0].replace("đ", "d").replace("Đ", "D"))
    fn_ascii = "".join(c for c in fn_ascii if not unicodedata.combining(c))
    fn_ascii = re.sub(r"[^A-Za-z0-9._-]+", " ", fn_ascii).strip()[:22]
    label = f"lk:{cid} {meta.get('dur', 0):.0f}s {fn_ascii}"
    cv2.putText(bar, label, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.39, (0, 230, 255), 1, cv2.LINE_AA)
    return np.vstack([im, bar])


def _build_sheets(local_dir, index_data, per_sheet=24, cols=4):
    """Pack clips onto continuous 4x6 Vision-optimal sheets (1440x1248 <= 1568px) + per-sheet .tsv sidecars (~2 KB each),
    skipping rebuild when the clip list & mtimes are unchanged."""
    thumbs_dir = os.path.join(local_dir, "thumbs")
    sheets_dir = os.path.join(local_dir, "sheets")
    os.makedirs(thumbs_dir, exist_ok=True)
    os.makedirs(sheets_dir, exist_ok=True)

    ordered = sorted(index_data.items(), key=lambda kv: (kv[1].get("group") or "nas", kv[0]))
    sig_src = json.dumps([[cid, m.get("size", 0), int(m.get("mtime") or 0)] for cid, m in ordered], separators=(",", ":"))
    sig = hashlib.sha1(f"{per_sheet}:{cols}:{sig_src}".encode("utf-8")).hexdigest()
    sig_path = os.path.join(sheets_dir, "_manifest.sha1")
    existing = sorted(glob.glob(os.path.join(glob.escape(sheets_dir), "*_mini_*.jpg")))
    if existing and os.path.isfile(sig_path):
        try:
            if open(sig_path, encoding="utf-8").read().strip() == sig:
                return existing
        except OSError:
            pass

    for pat in ("*_mini_*.jpg", "*_mini_*.tsv"):
        for old in glob.glob(os.path.join(glob.escape(sheets_dir), pat)):
            try:
                os.remove(old)
            except OSError:
                pass

    def _thumb_job(item):
        cid, m = item
        tj = os.path.join(thumbs_dir, f"{cid}.jpg")
        ok = _extract_thumb(m["path"], m.get("dur", 4.0), tj)
        return cid, tj if ok else None

    thumb_map = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for cid, tj in ex.map(_thumb_job, ordered):
            if tj:
                thumb_map[cid] = tj

    tiles, tile_meta = [], []
    for cid, m in ordered:
        tj = thumb_map.get(cid)
        if not tj:
            continue
        tile = _make_tile(tj, cid, m)
        if tile is not None:
            tiles.append(tile)
            tile_meta.append((cid, m))

    written = []
    if tiles:
        blank = np.zeros_like(tiles[0])
        for s in range(0, len(tiles), per_sheet):
            part = tiles[s:s + per_sheet]
            m_part = tile_meta[s:s + per_sheet]
            part = part + [blank] * (-len(part) % cols)
            rows = [np.hstack(part[r:r + cols]) for r in range(0, len(part), cols)]
            grid = np.vstack(rows)
            idx_n = s // per_sheet + 1
            sp = os.path.join(sheets_dir, f"nas_mini_{idx_n:02d}.jpg")
            tp = os.path.join(sheets_dir, f"nas_mini_{idx_n:02d}.tsv")
            cv2.imencode(".jpg", grid, [cv2.IMWRITE_JPEG_QUALITY, 83])[1].tofile(sp)
            tsv_rows = ["code\tdur_s\tres\tfolder\tfilename"]
            for cid, m in m_part:
                tsv_rows.append(f"lk:{cid}\t{m.get('dur', 0):.1f}\t{m.get('w', 0)}x{m.get('h', 0)}\t{m.get('subfolder', '')}\t{m.get('file', '')}")
            open(tp, "w", encoding="utf-8").write("\n".join(tsv_rows) + "\n")
            written.append(sp)
    try:
        open(sig_path, "w", encoding="utf-8").write(sig)
    except OSError:
        pass
    return written


def scan(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    no_sheets = "--no-sheets" in args
    per_sheet = 24
    folder_args = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--no-sheets":
            i += 1
        elif a == "--per-sheet" and i + 1 < len(args):
            per_sheet = max(4, int(args[i + 1]))
            i += 2
        elif a.startswith("--"):
            i += 1
        else:
            folder_args.append(a)
            i += 1

    if folder_args:
        folders = _save_nas_folders(P, folder_args)
    else:
        folders = _norm_folders(P.cfg.get("nas_folders"))

    if not folders:
        print("nas: chưa có thư mục NAS nào trong film.json ('nas_folders').")
        print("  Cách dùng: python doc.py <prj> nas scan \"<đường_dẫn_folder_NAS>\" [\"<folder_2>\" ...]")
        return

    missing_dirs = [d for d in folders if not os.path.isdir(d)]
    valid_dirs = [d for d in folders if os.path.isdir(d)]
    for md in missing_dirs:
        print(f"  ! không tìm thấy hoặc chưa kết nối ổ NAS: {md}")
    if not valid_dirs:
        sys.exit("nas: không mở được thư mục NAS nào (kiểm tra kết nối ổ mạng Y:/Z: hoặc đường dẫn).")

    local_dir = P.p("02_B-Roll", "local")
    os.makedirs(local_dir, exist_ok=True)
    idx_path = os.path.join(local_dir, "index.json")
    old_idx = json.load(open(idx_path, encoding="utf-8-sig")) if os.path.isfile(idx_path) else {}

    by_norm_path = {}
    used_ids = set()
    max_seq = {}
    for cid, ent in old_idx.items():
        p = ent.get("path") if isinstance(ent, dict) else ent
        if p:
            by_norm_path[os.path.normcase(os.path.abspath(p))] = (cid, ent if isinstance(ent, dict) else {"path": p})
        used_ids.add(cid)
        m = re.match(r"^([a-z0-9_]+)_(\d+)$", cid)
        if m:
            max_seq[m.group(1)] = max(max_seq.get(m.group(1), 0), int(m.group(2)))

    discovered = []
    seen_files = set()
    for root in valid_dirs:
        for cur, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP_DIRS and not d.startswith("."))
            for fn in sorted(files):
                if not fn.lower().endswith(VIDEO_EXTS) or fn.startswith("._"):
                    continue
                fp = os.path.abspath(os.path.join(cur, fn))
                nk = os.path.normcase(fp)
                if nk in seen_files:
                    continue
                seen_files.add(nk)
                discovered.append((root, fp))

    os.makedirs(CACHE_DIR, exist_ok=True)
    global_probe = {}
    if os.path.isfile(NAS_PROBE_CACHE):
        try:
            global_probe = json.load(open(NAS_PROBE_CACHE, encoding="utf-8"))
        except Exception:
            global_probe = {}
    probe_dirty = [False]

    def _inspect(pair):
        root, fp = pair
        nk = os.path.normcase(fp)
        try:
            st = os.stat(fp)
        except OSError:
            return None
        prev = by_norm_path.get(nk)
        if prev and isinstance(prev[1], dict):
            pm = prev[1]
            if pm.get("size") == st.st_size and abs((pm.get("mtime") or 0) - st.st_mtime) < 2 and pm.get("w") and pm.get("h"):
                return (root, fp, st, {"w": pm["w"], "h": pm["h"], "dur": pm.get("dur", 0), "fps": pm.get("fps", 30)}, None)
        gp = global_probe.get(nk)
        if isinstance(gp, dict) and gp.get("size") == st.st_size and abs((gp.get("mtime") or 0) - st.st_mtime) < 2 and gp.get("w") and gp.get("h"):
            return (root, fp, st, {"w": gp["w"], "h": gp["h"], "dur": gp.get("dur", 0), "fps": gp.get("fps", 30)}, None)
        info = _probe_video(fp)
        if not info:
            return None
        rec = {"size": st.st_size, "mtime": round(st.st_mtime, 2), **info}
        return (root, fp, st, info, (nk, rec))

    probed = []
    skipped_low_or_vert = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(_inspect, discovered):
            if not res:
                continue
            root, fp, st, info, new_rec = res
            if new_rec:
                global_probe[new_rec[0]] = new_rec[1]
                probe_dirty[0] = True
            if info["h"] > info["w"] or (info["w"] < 1280 and info["h"] < 720):
                skipped_low_or_vert += 1
                continue
            probed.append((root, fp, st, info))
    if probe_dirty[0]:
        try:
            tmp_c = f"{NAS_PROBE_CACHE}.{os.getpid()}.tmp"
            json.dump(global_probe, open(tmp_c, "w", encoding="utf-8"), ensure_ascii=False)
            os.replace(tmp_c, NAS_PROBE_CACHE)
        except OSError:
            pass

    new_idx = {}
    new_count = 0
    for cid, ent in old_idx.items():
        # Retain manual local entries (e.g. trimmed clips inside 02_B-Roll/local/)
        p = ent.get("path") if isinstance(ent, dict) else ent
        if p and os.path.isfile(p) and os.path.normcase(os.path.abspath(p)).startswith(os.path.normcase(local_dir)):
            new_idx[cid] = ent

    for root, fp, st, info in probed:
        nk = os.path.normcase(fp)
        grp = _group_for(root, fp)
        rel_sub = os.path.relpath(os.path.dirname(fp), root)
        if rel_sub == ".":
            rel_sub = os.path.basename(root)
        if nk in by_norm_path:
            cid = by_norm_path[nk][0]
        else:
            seq = max_seq.get(grp, 0) + 1
            while f"{grp}_{seq:03d}" in used_ids:
                seq += 1
            max_seq[grp] = seq
            cid = f"{grp}_{seq:03d}"
            used_ids.add(cid)
            new_count += 1
        new_idx[cid] = {
            "path": fp,
            "group": grp,
            "subfolder": rel_sub,
            "file": os.path.basename(fp),
            "dur": info["dur"],
            "w": info["w"],
            "h": info["h"],
            "fps": info["fps"],
            "size": st.st_size,
            "mtime": round(st.st_mtime, 2),
        }

    json.dump(new_idx, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if hasattr(P, "_local"):
        delattr(P, "_local")

    tsv_path = os.path.join(local_dir, "clips.tsv")
    tsv_lines = ["code\tgroup\tsubfolder\tdur_s\tres\tfile"]
    for cid, m in new_idx.items():
        if not isinstance(m, dict):
            continue
        tsv_lines.append(f"lk:{cid}\t{m.get('group', '')}\t{m.get('subfolder', '')}\t{m.get('dur', 0)}\t{m.get('w', '?')}x{m.get('h', '?')}\t{m.get('file', '')}")
    open(tsv_path, "w", encoding="utf-8").write("\n".join(tsv_lines) + "\n")

    sheets = [] if no_sheets else _build_sheets(local_dir, {k: v for k, v in new_idx.items() if isinstance(v, dict)}, per_sheet=per_sheet)

    print(f"nas scan: {len(probed)} clip 16:9 (>=720p) từ {len(valid_dirs)} thư mục NAS ({new_count} mới, bỏ qua {skipped_low_or_vert} clip dọc/độ phân giải thấp)")
    print(f"  index : {os.path.relpath(idx_path, P.root)} ({len(new_idx)} mã lk:*)")
    print(f"  table : {os.path.relpath(tsv_path, P.root)}")
    if sheets:
        print(f"  sheets: {len(sheets)} bảng mini trong 02_B-Roll/local/sheets/ (giao agent Sonnet xem & chạy `doc.py <prj> pick lk:<id>=\"mô tả\"`)")
    print("  tiếp  : sau khi agent Sonnet chọn xong các clip NAS khớp kịch bản, chạy `python doc.py <prj> nas gaps --handover` để xuất danh sách nguồn còn thiếu cho người dùng tải.")


def _tokens(text):
    t = unicodedata.normalize("NFKD", str(text or "").replace("đ", "d").replace("Đ", "D"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return {w for w in re.findall(r"[a-z0-9]{3,}", t) if w not in STOP_WORDS}


def _match_score(q_tokens, hay_tokens):
    if not q_tokens or not hay_tokens:
        return 0.0
    hits = sum(1 for qt in q_tokens if any(qt == ht or (len(qt) >= 4 and (qt in ht or ht in qt)) for ht in hay_tokens))
    return hits / len(q_tokens)


def _update_handover_waiting(P, md_summary_lines):
    hp = P.out("HANDOVER.md")
    block = "\n".join(md_summary_lines).strip()
    if not os.path.isfile(hp):
        open(hp, "w", encoding="utf-8").write(f"# {P.cfg.get('title', '')} — bàn giao\n\n## Chờ người dùng\n{block}\n")
        return hp
    txt = open(hp, encoding="utf-8-sig").read()
    marker_re = re.compile(r"(<!-- NAS_GAPS_START -->.*?<!-- NAS_GAPS_END -->)", re.S)
    wrapped = f"<!-- NAS_GAPS_START -->\n{block}\n<!-- NAS_GAPS_END -->"
    if marker_re.search(txt):
        txt = marker_re.sub(lambda _: wrapped, txt)
    elif re.search(r"^##\s*Chờ người dùng\s*$", txt, re.M):
        txt = re.sub(r"(^##\s*Chờ người dùng\s*\n)", lambda m: m.group(1) + wrapped + "\n", txt, count=1, flags=re.M)
    else:
        txt = txt.rstrip() + f"\n\n## Chờ người dùng\n{wrapped}\n"
    open(hp, "w", encoding="utf-8").write(txt)
    return hp


def gaps(P, args):
    sys.stdout.reconfigure(encoding="utf-8")
    write_ho = "--handover" in args
    folders = _norm_folders(P.cfg.get("nas_folders"))
    idx = P.load("02_B-Roll", "local", "index.json", default={}) or {}
    picks = P.load("02_B-Roll", "candidates", "picks.json", default={}) or {}
    lk_picks = picks.get("local") or {}

    spec = P.spec("media_spec", required=False)
    broll_sets = dict(getattr(spec, "BROLL", {}) or {}) if spec else {}

    # Estimate film shot budget from timeline.json if already built
    tl_p = P.out("timeline.json")
    film_dur = 0.0
    if os.path.isfile(tl_p):
        try:
            film_dur = float((json.load(open(tl_p, encoding="utf-8-sig")) or {}).get("end") or 0.0)
        except Exception:
            film_dur = 0.0
    target_s = float((P.cfg.get("edit") or {}).get("target") or 3.6)
    est_shots = int(math.ceil(film_dur / max(2.0, target_s))) if film_dur > 0 else 0

    # Pre-tokenize vetted lk:* picks and raw NAS index items
    vetted_pool = []
    for cid, val in lk_picks.items():
        desc = val[0] if isinstance(val, list) and val else str(val)
        where = val[1] if isinstance(val, list) and len(val) > 1 else "generic"
        meta = idx.get(cid) if isinstance(idx.get(cid), dict) else {}
        toks = _tokens(f"{desc} {where} {meta.get('subfolder', '')} {meta.get('file', '')} {meta.get('group', '')}")
        vetted_pool.append((cid, desc, where, toks))

    raw_pool = []
    for cid, meta in idx.items():
        if not isinstance(meta, dict):
            continue
        toks = _tokens(f"{meta.get('subfolder', '')} {meta.get('file', '')} {meta.get('group', '')}")
        raw_pool.append((cid, meta, toks))

    missing_rows = []
    thin_rows = []
    covered_rows = []

    for set_name, queries in broll_sets.items():
        for q in (queries or []):
            q_toks = _tokens(f"{set_name} {q}")
            only_q = _tokens(q) or q_toks
            v_hits = [cid for cid, _, _, htoks in vetted_pool if _match_score(only_q, htoks) >= 0.45]
            r_hits = [cid for cid, _, htoks in raw_pool if _match_score(only_q, htoks) >= 0.45]
            best_n = len(v_hits) if lk_picks else len(r_hits)
            entry = {
                "set": set_name,
                "query": q,
                "vetted_matches": v_hits[:6],
                "raw_matches": r_hits[:6],
                "need_clips": "2–3 clip" if best_n == 0 else "1–2 clip bổ sung",
            }
            if best_n == 0:
                missing_rows.append(entry)
            elif best_n == 1:
                thin_rows.append(entry)
            else:
                covered_rows.append(entry)

    out_md = P.p("02_B-Roll", "MISSING_NAS_BROLL.md")
    out_json = P.p("02_B-Roll", "local", "missing_nas.json")
    os.makedirs(os.path.dirname(out_json), exist_ok=True)

    report_obj = {
        "nas_folders": folders,
        "indexed_nas_clips": len(idx),
        "vetted_nas_picks": len(lk_picks),
        "estimated_film_shots": est_shots,
        "missing_queries": missing_rows,
        "thin_queries": thin_rows,
        "covered_queries": len(covered_rows),
    }
    json.dump(report_obj, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    L = [
        f"# Danh sách nguồn B-Roll còn thiếu trên NAS — {P.cfg.get('title', '')}",
        "",
        f"- **Thư mục NAS đã quét:** {', '.join(f'`{d}`' for d in folders) if folders else '*(chưa cung cấp đường dẫn thư mục NAS)*'}",
        f"- **Tổng số clip 16:9 đọc được từ NAS:** `{len(idx)}` clip | **Đã duyệt khớp kịch bản (`lk:*`):** `{len(lk_picks)}` clip"
        + (f" | **Ước tính cả phim cần:** `~{est_shots}` cảnh ({film_dur/60:.1f} phút)" if est_shots else ""),
        f"- **Độ phủ theo danh mục tìm hình (`media_spec.BROLL`):** Đã đủ `{len(covered_rows)}` mục · Còn mỏng `{len(thin_rows)}` mục · **Thiếu hoàn toàn `{len(missing_rows)}` mục**",
        "",
    ]

    if not broll_sets:
        L += [
            "> Chưa có `04_Scripts_Code/media_spec.py` (`BROLL`). Hãy viết các bộ từ khóa B-Roll theo kịch bản vào `media_spec.py` rồi chạy lại `python doc.py <prj> nas gaps`.",
            "",
        ]
    elif not missing_rows and not thin_rows:
        L += [
            "Kho NAS đã phủ đủ toàn bộ các chủ đề trong `media_spec.BROLL` — không cần tải thêm nguồn ngoài.",
            "",
        ]
    else:
        if missing_rows:
            L += [
                "## 1. Cần tải ưu tiên (NAS chưa có clip phù hợp — 0 clip)",
                "",
                "| # | Nhóm cảnh (`set`) | Từ khóa / Cảnh cần tải (copy để tìm tải) | Số lượng gợi ý | Yêu cầu kỹ thuật |",
                "|---|---|---|---|---|",
            ]
            for idx_r, r in enumerate(missing_rows, 1):
                L.append(f"| {idx_r} | `{r['set']}` | **{r['query']}** | {r['need_clips']} | Ngang 16:9, ≥ 1080p (ưu tiên 4K), ≥ 4s, không watermark |")
            L.append("")

        if thin_rows:
            L += [
                "## 2. Nên tải bổ sung (NAS mới có 1 clip, cần thêm góc cắt để tránh lặp)",
                "",
                "| # | Nhóm cảnh (`set`) | Từ khóa / Cảnh cần tải thêm | Đã có trên NAS | Số lượng cần thêm |",
                "|---|---|---|---|---|",
            ]
            for idx_r, r in enumerate(thin_rows, 1):
                have = ", ".join(f"`lk:{c}`" for c in (r["vetted_matches"] or r["raw_matches"])[:2])
                L.append(f"| {idx_r} | `{r['set']}` | {r['query']} | {have} | {r['need_clips']} |")
            L.append("")

        L += [
            "## 3. Cách bổ sung sau khi tải",
            "- Thả các video vừa tải vào đúng thư mục NAS ở trên (hoặc gửi đường dẫn thư mục mới cho Claude).",
            "- Chạy lại `python doc.py <prj> nas scan` (các mã `lk:*` cũ được giữ nguyên, chỉ đánh số nối tiếp các clip mới tải).",
            "",
        ]

    open(out_md, "w", encoding="utf-8").write("\n".join(L))
    print(f"nas gaps: thiếu hoàn toàn {len(missing_rows)} mục, còn mỏng {len(thin_rows)} mục, đã đủ {len(covered_rows)} mục")
    print(f"  report: {os.path.relpath(out_md, P.root)}")

    if write_ho:
        if missing_rows or thin_rows or not folders:
            preview_q = ", ".join(f"`{r['query']}`" for r in (missing_rows + thin_rows)[:8])
            more = f" (+{len(missing_rows) + len(thin_rows) - 8} mục khác)" if (len(missing_rows) + len(thin_rows)) > 8 else ""
            ho_lines = [
                f"- **Bổ sung B-Roll còn thiếu sau khi quét NAS** (chi tiết đầy đủ tại `02_B-Roll/MISSING_NAS_BROLL.md`): "
                + (f"chưa có đường dẫn folder NAS." if not folders else
                   f"đã chọn được `{len(lk_picks)}/{len(idx)}` clip từ NAS; còn thiếu **{len(missing_rows)}** mục (0 clip) và **{len(thin_rows)}** mục mỏng (1 clip): {preview_q}{more}.")
            ]
            hp = _update_handover_waiting(P, ho_lines)
            print(f"  handover: đã ghi tóm tắt nguồn thiếu vào {os.path.relpath(hp, P.root)} (mục ## Chờ người dùng)")
        else:
            _update_handover_waiting(P, [])


def status_list(P, _args):
    sys.stdout.reconfigure(encoding="utf-8")
    folders = _norm_folders(P.cfg.get("nas_folders"))
    idx = P.load("02_B-Roll", "local", "index.json", default={}) or {}
    lk_picks = (P.load("02_B-Roll", "candidates", "picks.json", default={}) or {}).get("local") or {}
    miss_j = P.load("02_B-Roll", "local", "missing_nas.json", default={}) or {}
    print(f"nas folders ({len(folders)}): {', '.join(folders) if folders else '(none)'}")
    print(f"indexed clips: {len(idx)} | vetted lk:* picks: {len(lk_picks)}")
    if miss_j:
        print(f"missing queries: {len(miss_j.get('missing_queries') or [])} | thin queries: {len(miss_j.get('thin_queries') or [])} -> 02_B-Roll/MISSING_NAS_BROLL.md")


def run(P, args):
    if not args or args[0] == "scan":
        return scan(P, args[1:] if args[:1] == ["scan"] else [])
    if args[0] in ("gaps", "missing", "report"):
        return gaps(P, args[1:])
    if args[0] == "list":
        return status_list(P, args[1:])
    # Bare folder paths passed straight to `doc.py <prj> nas "Z:\..."`
    return scan(P, args)
