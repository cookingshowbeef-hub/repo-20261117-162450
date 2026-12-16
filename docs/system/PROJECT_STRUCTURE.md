# Cấu trúc thư mục (as-built, đo 07/12/2026)

Ký hiệu: **[S]** dùng chung mọi phim · **[F]** riêng từng phim · **REQ** bắt buộc · **OPT** tùy chọn · **AUTO** engine tự sinh.
Không liệt kê file media, `node_modules`, cache. `ROOT` = `D:\4. bot\documentary`, `ENGINE` = `ROOT\06. Kịch bản & Công cụ Code - Scripts & Engine\03. Doc Pipeline - Quy trình Phim tài liệu`.

## 1. ROOT và thư viện dùng chung

```
ROOT/
├─ 01. Kho B-Roll 4K - B-Roll Vault/         [S] kho footage 4K theo 10 chủ đề (Wildlife, Rivers, Forests...). Đọc bằng media/edit
├─ 02. Giọng đọc & Âm thanh - Voice & Audio/  [S] mẫu giọng CapCut/đa ngôn ngữ, 03 BGM Tracks, 04 SFX & Ambience
├─ 03. Hình ảnh, Đồ họa & Font chữ/           [S]
│   ├─ 01 Cutouts, 02 Graphic Prototypes, 04 Reference Images, style_demos_opuscar
│   ├─ 03. Font chữ Phim tài liệu/            font tham khảo cũ (font máy dùng thật ở ~/.docpipe/public/fonts)
│   └─ 05. Thư viện Asset đồ họa - GFX Asset Library/   MỚI (B01): ASSET_REGISTRY.json (9 asset, có licence), raw/ 25 MB, derived/ 8,9 MB, tools/ (plate_cutout.py, tone_textures_and_paint_bg.py)
├─ 04. Dự án đang Edit - Active Projects/     [F] 00 = template dự án, 01–20 = phim. DOCPIPE_PROJECTS mặc định trỏ đây
├─ 05. Video Hoàn thiện - Final Exports/      bản xuất cuối (người dùng xuất từ Premiere/Resolve)
├─ 06. Kịch bản & Công cụ Code - Scripts & Engine/
│   ├─ 01. Kịch bản & Storyboard              kịch bản/ý tưởng cũ
│   ├─ 02. Công cụ Auto & Engine - Python Tools   LEGACY: broll_hunter.py, clip_vision_scorer.py, doc_engine/... (trước doc.py)
│   ├─ 03. Doc Pipeline = ENGINE (git repo)   xem §2
│   ├─ 04. Geo Assets - Thư viện dữ liệu mở   [S] jakarta_bay/ (DEM, OSM, Sentinel-2, meta.json). DOCPIPE_GEO
│   ├─ _backup_gfx_v3_20261207/               bản sao engine trước V3 (HEAD.txt, baseline/)
│   ├─ _v3_work/                              nháp V3 (fixture, hf_test, variants, title_tests)
│   └─ _tests/01. Yellowstone ch4 ...         dự án THỬ (không phải phim), DOCPIPE_PROJECTS=_tests
├─ 07. Kho Meme & GIF Stock                   [S] không dùng cho phim tài liệu (NOT_VERIFIED có dùng)
├─ 08. Chạy đêm - Overnight/                  [S] queue.json + phieu/ cho tools/overnight.py
├─ Intro/, tools/mov2mp4, muse_test/, Tuấn/ (rỗng)   lặt vặt
└─ *.md / *.txt ở gốc                         kịch bản đầu vào người dùng thả vào (Oymyakon, Sri Lanka, ...), DocPipeline_setup.zip
```

## 2. ENGINE (git, branch main, 12 commit)

```
ENGINE/
├─ doc.py (162 dòng)            CLI: một lệnh = một bước; bảng lệnh ở docstring
├─ docpipe/ (≈4.900 dòng)       module: ctx (đường dẫn, config, keys), newproject, intake, voice, timeline, overlays, gfxplan,
│                               gfx_engines, style, fonts, looks, cues, edit, media, music, audio, render, premiere, resolve, lint, qc
├─ styles/*.json                style registry: netflix-cold (mặc định), warm-vintage, clean-explainer, noir-crime, _template
├─ templates/
│   ├─ code/                    file mẫu chép vào phim: film.json, Narration.md, script_template.md, media_spec.py,
│   │                           overlay_spec.py, audio_spec.py, geo_build.py, pools.py, HERO_SPEC.md
│   ├─ remotion/                dự án Remotion mẫu: src/{Film,Overlays,index}.jsx, style.js, lib/ (resolve.js, fit.js, FitText,
│   │                           qa.js, core, gkit, tkit, mkit, texkit), families/ (words, list, map, lower, chapter, kit + registry.json),
│   │                           custom/, legacy/; render_ov.mjs, qa_frames.mjs, public/fonts (18 họ + FONTS.json)
│   └─ hyperframes/             package.json ghim hyperframes 0.10.17, gsap 3.14.2, three 0.187.0 (+ node_modules, gitignored)
├─ tools/                       overnight.py, mini_sheets.py, font_index.py, geo_assets.py, gfx_qa.py, gfx_bench.py,
│                               lemo_styles.py, per_line_template_film12.py, muse-mcp/ (README)
├─ docs/                        QUY_TRINH, CHAY_TU_DONG, NHAN_KICH_BAN, PICKER_SONNET, KE_HOACH_HINH, DO_HOA_V3 (gồm định hướng thiết kế), archive/ (báo cáo lịch sử),
│                               TECHNIQUES(+_REGISTRY.json, 20 kỹ thuật), STYLES, QC_CHECKLIST, TIMELINE_VA_BAI_HOC, GFX_V3_*; system/ (bộ này)
├─ claude/skills/               bản gốc 3 skill: doc-pipeline, doc-gfx-styles, documentary-graphics (+ skills/gfx-* ×8)
├─ claude/memory/               bản sao memory (22 file, trùng khớp với memory người dùng)
├─ data/naturalearth/           bản đồ nền
├─ README.md, SETUP_CLAUDE.md, setup_check.py, requirements.txt
```

## 3. Ngoài ROOT

| Đường dẫn | Vai trò | Ghi chú |
|---|---|---|
| `~/.docpipe/keys.env` (+ `.bak`) | key AI33, Pexels, Pixabay, Freesound... | KHÔNG in, không commit. DOCPIPE_KEYS |
| `~/.docpipe/ai33_voices.json` (6,3 MB), `fontsource.json` | cache danh mục giọng / font | AUTO |
| `~/.docpipe/public/fonts/` | Font Registry: 216 file, `FONTS.json` 113 mục | `doc.py fonts get` tải vào đây |
| `~/.docpipe/lemo-styles/` | 15 style Lemo-Opuscar (CC BY-NC, không vào repo) | dùng bởi doc-gfx-styles |
| `~/.docpipe/muse-chat-mcp/` (85 MB) | Muse MCP đã vá | MCP `muse` cấu hình cho project ROOT |
| `~/.claude/skills/` | skill đã cài (xem SKILL_TOOL_INVENTORY) | |
| `~/.claude/settings.json` | env `CLAUDE_CODE_SUBAGENT_MODEL` | |
| `~/.claude/projects/D--4--bot-documentary/memory/` | memory (22 file, MEMORY.md 3 KB nạp mỗi session) | |
| `Y:\Data Footage\Discovery\nguồn` | thư viện nhạc/SFX mạng (DOCPIPE_LIBRARY) | mặc định trong `ctx.py` sai đường dẫn (HANDOVER Jakarta) |

## 4. Một phim: Jakarta (`04...\20. Jakarta - ...`) — 46 GB

| Nhóm | File | Loại | Nguồn sinh |
|---|---|---|---|
| **Config** | `04_Scripts_Code/film.json` (title, output, editor=resolve, style, nas_folders, sections, voice, timing, budget) | REQ | template + chặng 1 |
| | `04_Scripts_Code/style.json` | REQ | `doc.py style set` |
| | `PHIEU_PHIM.md`, `phieu_phim.json` | REQ (phim mới) | `doc.py intake` + thẻ hỏi |
| | `STYLE_BRIEF.md` | OPT | chặng 1 |
| **Input** | `SCRIPT_SOURCE.txt` (kịch bản gốc) | REQ | người dùng |
| | `Narration.md` (lời dẫn, `##` = section) | REQ | chặng 1 (Opus) |
| | `FACT_CHECK.md` | REQ theo quy trình | chặng 1 |
| **Voice** | `01_Voice/lines/*.mp3/.wav/.words.json` (531 file) | AUTO | `voice` (AI33 + faster-whisper) |
| | `01_Voice/narration.json` (id, section, text, file, duration) | AUTO | `voice` |
| **Clock** | `05_Renders/timeline.json` (lines, blocks, acts, end) | AUTO | `timeline` |
| **Footage** | `04_Scripts_Code/media_spec.py` (BROLL, TOPICS) | REQ | chặng 2 |
| | `02_B-Roll/candidates/<set>/sheet_N.jpg`, `seen.json` | AUTO | `search` |
| | `02_B-Roll/candidates/picks.json` | REQ | agent Sonnet chọn |
| | `02_B-Roll/pexels|pixabay/` (497 + 129 clip) | AUTO | `fetch` |
| | `03_Images/commons/<topic>/`, `manifest.json`, `sheets/usable.md` | AUTO/REQ | `commons` + agent |
| **Gán hình** | `gen_template.py`, `script_template.md` (VISUAL codes `px:`, `photo:`...) | REQ | chặng 3 |
| | `05_Renders/edit.json` (265 shot), `shots.csv` | AUTO | `build`/`edit` |
| | `<Title>_Script.md` | AUTO | `script` |
| **Graphics** | `overlay_spec.py` (OV rows: gfx, kind, beats, end, props[, meta]) | REQ | chặng 3 |
| | `05_Renders/overlays.json` (60 gfx), `counter.json` | AUTO | `overlays` |
| | `06_Graphics/remotion/` (src: Film, Overlays, index, style.js, style.json, `Jakarta.jsx` custom; node_modules = junction) | AUTO + code phim | `new` chép template |
| | `06_Graphics/render/ov/*.mov` (64, ProRes 4444 alpha, có `.v2`) | AUTO | `gfx` |
| | `06_Graphics/V3/` (rv2, rv3, pilot, styleframes, anim, specs, qa) | thử nghiệm V3 | session V3 |
| | `geo_build.py` | OPT | bản đồ |
| **Audio** | `audio_spec.py` (MUSIC, SFX theo cues) | REQ | chặng 3 |
| | `07_Audio/music/suno_*.mp3`, `suno_manifest.json`, `freesound/`, `sfx/` | AUTO | `music make/lib`, `freesound get` |
| | `07_Audio/audio_plan.json`, `final_mix.wav` | AUTO | `audio final` |
| **Timeline** | `05_Renders/premiere/timeline.xml`, `timeline_v2.xml`, `audio/`, `links/`, `plates/`, `grade.cube`, `narration.srt`, `vignette.png` | AUTO | `premiere` |
| | `05_Renders/review/timeline.fcpxml` | AUTO (đường Resolve) | `review` |
| **QA** | `lint` (in ra), `_review_N.jpg`, `05_Renders/tests/`, `QC_REPORT.md` (chưa có ở Jakarta) | AUTO | `lint`, `gfx stills`, `qc` |
| **Handover** | `05_Renders/HANDOVER.md` | REQ cuối mỗi chặng | session chặng |
| **Log/backup** | `05_Renders/logs/*.log`, `*.stage1.bak.*` | AUTO | |

## 5. Phần graphics mới: Yellowstone test (`_tests/01. Yellowstone ch4...`) — 13 GB

| File | Vai trò | Loại |
|---|---|---|
| `04_Scripts_Code/gfx_skills.json` | lựa chọn skill: primary + ≤2 secondary, why, style, fonts — nguồn sự thật về style đồ họa giữa các chặng | REQ (V3) |
| `04_Scripts_Code/HERO_SPEC.md` | spec hero trước khi code | REQ cho hero |
| `06_Graphics/remotion/src/lib/{gkit,tkit,mkit,texkit,...}` | kit dùng chung chép từ template | AUTO |
| `src/custom/Yellow.jsx`, `BankV2.jsx` (kind `yp_bank_v2`), `index.js` | composition riêng phim | code phim |
| `06_Graphics/remotion/qa_frames.mjs`, `still_b01.mjs` | QA khung, still | AUTO/OPT |
| `06_Graphics/test_A`, `test_B` (5,7 + 2,8 GB) | output test định tuyến | thử nghiệm |
| `test_B01v2/job/JOB_B01.json` (4 KB: graphic_id, kind, narration, word_cues_s, timecode, locked_style, typography, skill, assets, code, animation, output, limits) | **Job Manifest** cho Lean Graphics Worker | REQ (worker) |
| `test_B01v2/job/run_b01.sh` | một lệnh: render + QA + sheet + preview | AUTO |
| `test_B01v2/out/` (`B01_yp_bank_v2.v3.mov`, `_preview.mp4`, `_sheet.png`, qa_v3) | output; v2 giữ lại | AUTO |
| `test_B01v2/SF_B01_v3.png`, `NOTES.md` | style frame, kế hoạch animation | REQ trước animation |
| `TEST_REPORT.md` | kết quả test (NEEDS_REVIEW) | |
| `06_Graphics/remotion/node_modules` | symlink → phim 01 Amazon | xem SYSTEM_STATUS rủi ro |
