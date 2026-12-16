---
name: nas-first-broll
description: "16/12/2026 (v4.5): Stage 2 scans user-provided NAS folder(s) first (doc.py <prj> nas scan -> Sonnet pick lk:* -> nas gaps --handover) and outputs 02_B-Roll/MISSING_NAS_BROLL.md for user downloads; overnight fills gaps temporarily with Pexels/Pixabay"
metadata:
  node_type: memory
  type: feedback
  originSessionId: e87dd557-afb3-488c-b91e-22ff03ce50a7
  modified: 2026-12-16T08:25:00.000Z
---

On 16/12/2026 the user added a mandatory **NAS-first step** at the start of **Stage 2 (Hình)**:
1. **User supplies the NAS folder path(s)** (`nas_folders` in `phieu.json` / `film.json`, asked in intake round 2 or sent directly in chat).
2. **Start of Stage 2 (right after writing `media_spec.py`):**
   - Run `python doc.py <prj> nas scan ["<folder1>" ...]` to index 16:9 clips (`>= 720p`) into `02_B-Roll/local/index.json` + `clips.tsv` + `02_B-Roll/local/sheets/<group>_mini_N.jpg` (preserving existing `lk:<id>` codes across re-scans when the user adds downloaded clips later).
   - Dispatch Sonnet picker subagents (`docs/PICKER_SONNET.md`) on the NAS mini-sheets to save matching picks via `python doc.py <prj> pick lk:<id>="english description"` (subfolder name is never location proof without visual/filename verification).
   - Run `python doc.py <prj> nas gaps --handover` to immediately write **`02_B-Roll/MISSING_NAS_BROLL.md`** (plus a summary under `## Chờ người dùng` in `HANDOVER.md`) listing every missing (`0` clips) or thin (`1` clip) topic/query with copy-ready search keywords for the user to download.
3. **Daytime vs Overnight behavior on missing topics:**
   - **Daytime (`now` / `chain`):** When `nas_folders` is used and `MISSING_NAS_BROLL.md` has missing video topics, surface `02_B-Roll/MISSING_NAS_BROLL.md` immediately (still fetch `commons` archival photos) and let `## Chờ người dùng` pause the chain after Stage 2 so the user can download supplemental clips and re-run `nas scan` (unless no NAS folder was given or the user asks to fill with free stock).
   - **Overnight (`tools/overnight.py`):** Still scan & pick all matching NAS clips first and record `MISSING_NAS_BROLL.md` + `## Chờ người dùng` (so `overnight_report.md` gives the download list in the morning), **and automatically continue with Pexels/Pixabay (`search` -> `pick` -> `fetch`, plus `muse` if needed) as temporary fill** so `1 -> 2 -> 3a -> 3b` completes overnight.

Related: [[sonnet-picks-broll]], [[film-intake-card]], [[stage-per-session]].
