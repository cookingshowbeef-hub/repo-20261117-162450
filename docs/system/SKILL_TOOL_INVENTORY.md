# Kiểm kê skill và tool (đo bằng script, 07/12/2026)

Kích thước SKILL.md đo bằng `wc -c` / `wc -l`. Bản trong repo (`ENGINE/claude/skills`) và bản cài (`~/.claude/skills`) của 3 skill engine: **giống hệt** (`diff -q`).

## 1. Skill

### 1a. Đang dùng trong sản xuất (deployed)
| Skill | Đường dẫn | Chức năng | Chặng | Trigger | Phụ thuộc | SKILL.md | Test |
|---|---|---|---|---|---|---|---|
| doc-pipeline | `~/.claude/skills/doc-pipeline` (gốc `ENGINE/claude/skills/`) | quy trình phim, bảng chặng, luật token, sửa engine | 0–4 | mọi việc phim trong ROOT, "doc.py", "phim 12", Premiere/Resolve | doc.py, docs/*, memory | 15.805 B / 182 L | TESTED (phim 10–20) |
| doc-gfx-styles | `~/.claude/skills/doc-gfx-styles` | 15 style Lemo tham khảo, tải font theo tên | 0, 3 | "phong cách đồ họa", tên style Lemo, "dùng font X" | `~/.docpipe/lemo-styles`, `tools/lemo_styles.py`, `doc.py fonts` | 8.803 B / 77 L | TESTED (Jakarta 3 style mix) |
| remotion-best-practices / remotion-render / remotion-maps | `~/.claude/skills/…` (remotion-dev/skills @10b5cd07, có PINNED.md) | kiến thức Remotion chính thức | 3 | Remotion | — | 4.770 / 3.005 / 1.030 B | INSTALLED (guidance) |

### 1b. Mới, thử nghiệm (experimental)
| Skill | Chức năng | Chặng | Trigger | SKILL.md | Test |
|---|---|---|---|---|---|
| documentary-graphics (router) | chọn 1 skill chính + ≤2 phụ, ghi `gfx_skills.json`; luật thiết kế, QA, token; kit | 3 | lập kế hoạch/làm đồ họa, tên gfx-* | 7.337 B / 88 L (+ SKILL_REGISTRY.json, TOOL_REGISTRY.json) | 1 test Yellowstone: định tuyến đúng, style giữ được; chất lượng NEEDS_REVIEW |
| hyperframes, hyperframes-cli | HTML→video (tag v0.10.17, PINNED.md) | 3 (hero C) | HyperFrames | 8.031 / 8.220 B | TESTED trong pilot V3 (alpha, tất định, 4K); Premiere import NOT_VERIFIED |

### 1c. Chỉ hướng dẫn (guidance-only, lồng trong router — không phải skill top-level, không tự hiện trong danh sách skill; đọc qua đường dẫn)
`ENGINE/claude/skills/documentary-graphics/skills/<name>/SKILL.md`, trạng thái từ `SKILL_REGISTRY.json`:

| Skill | Engine | SKILL.md | Status |
|---|---|---|---|
| gfx-cinematic-cutaway | remotion | 3.721 B | READY (G06 v3 Jakarta, chờ duyệt) |
| gfx-geospatial | remotion `families/map.jsx` + `tools/geo_assets.py` | 3.071 B | READY |
| gfx-rich-editorial | remotion | 3.022 B | READY |
| gfx-scientific-mechanism | remotion (mkit) | 3.401 B | READY (Yellowstone primary) |
| gfx-projection-diorama | hyperframes + three, nhãn Remotion | 2.617 B | EXPERIMENTAL |
| gfx-macro-micro | remotion (tkit camAt) | 2.252 B | EXPERIMENTAL |
| gfx-scientific-atlas | remotion (texkit PaperDefs) | 2.284 B | EXPERIMENTAL |
| gfx-archival-investigation | remotion | 2.408 B | NOT_IMPLEMENTED |

### 1d. Không thuộc pipeline
`vox-director` (22.385 B, Atlas Cloud + ffmpeg, video collage) — đã cài, không dùng cho doc.py. Skill hệ thống (dataviz, docx, pdf...) — ngoài phạm vi.

## 2. Tool

### 2a. CLI và runtime
| Tool | Phiên bản | Vai trò | Status |
|---|---|---|---|
| Python | 3.11.9 | doc.py | TESTED |
| Node / npm | v26.13.1 / 11.20.0 | Remotion, HyperFrames | TESTED |
| ffmpeg / ffprobe | 9.0 (gyan full) | probe, cắt, mix, QA, proxy — **không** render bản cuối | TESTED |
| git | 2.55.0 | repo engine | INSTALLED |
| Claude Code CLI | 2.1.238 | `claude -p` worker không MCP | BLOCKED (OAuth CLI hết hạn) |
| yt-dlp (CLI) | 2026.08.19 | tải tư liệu | INSTALLED (dùng trong pipeline: NOT_VERIFIED) |
| gh | — | GitHub | NOT_INSTALLED |
| gdalinfo (GDAL CLI) | — | geo | NOT_INSTALLED (rasterio thay; TOOL_REGISTRY ghi gdal PARTIAL) |
| Blender | — | 3D | NOT_INSTALLED |
| ImageMagick | — | ảnh | NOT_INSTALLED |
| Adobe Premiere Pro | UNKNOWN | NLE phim mới | INSTALLED (NOT_VERIFIED phiên bản) |
| DaVinci Resolve | UNKNOWN | NLE phim cũ, MCP davinci-resolve | INSTALLED (NOT_VERIFIED) |

### 2b. Python (`importlib.metadata`)
| Gói | Bản | Status |
|---|---|---|
| numpy 2.4.6, opencv-python 5.0.0.93, requests 2.34.2, Pillow 12.3.0, scipy 1.17.1, soundfile 0.14.0 | | TESTED (requirements.txt) |
| faster-whisper 1.2.1, ctranslate2 4.8.2 (+ nvidia-cublas/cudnn-cu12) | | TESTED (word timing, CUDA) |
| rasterio 1.4.3 | | TESTED (geo_assets) — **không có trong requirements.txt** |
| fonttools 4.55.3 | | INSTALLED (font_index: NOT_VERIFIED dùng gói này) |
| lxml 6.1.3, pydub 0.25.1, playwright 1.63.0 | | INSTALLED (dùng trong engine: NOT_VERIFIED) |
| openai 3.13.0 | | INSTALLED — cấm dùng tạo ảnh (luật người dùng) |
| torch, open_clip, whisperx, moviepy, librosa, shapely, pyproj, anthropic, mcp | | NOT_INSTALLED (CLIP đã bỏ theo memory) |

### 2c. JS / render engines
| Gói | Bản | Nơi | Status |
|---|---|---|---|
| remotion, @remotion/cli | 4.0.542 | node_modules dùng chung ở phim 01 Amazon (`motion_v/remotion`), các phim nối bằng junction/symlink | TESTED (engine chính) |
| react / react-dom | ^18.3.1 | như trên | TESTED |
| hyperframes | 0.10.17 (ghim) | `templates/hyperframes/node_modules` | TESTED (thử nghiệm) |
| three | 0.187.0 | như trên | TESTED (SF_C diorama) |
| gsap | 3.14.2 | như trên | INSTALLED_NOT_USED |
| d3, maplibre, turf | — | — | NOT_INSTALLED |

### 2d. MCP servers (tên lấy từ config + danh sách tool của session)
| Server | Nguồn cấu hình | Vai trò với pipeline | Status |
|---|---|---|---|
| muse | `~/.claude.json` project ROOT → `~/.docpipe/muse-chat-mcp` (bản vá) | clip AI dự phòng b-roll (10 s ~704×1248) | TESTED (memory muse-mcp-setup) |
| footage-analyzer-baseline | `claude_desktop_config.json` | phân tích footage, shot list | INSTALLED (dùng trong pipeline: NOT_VERIFIED) |
| davinci-resolve | connector app | push/pull Resolve (phim cũ) | INSTALLED |
| vidiq, notion, google drive/sheets, youtube-channel-research, Affinity, artifacts, chrome, computer-use, scheduled-tasks | connector app (toàn tài khoản) | không dùng trong pipeline; **chiếm context mỗi lượt gọi** | INSTALLED |

### 2e. Dịch vụ AI / dữ liệu
| Dịch vụ | Dùng cho | Status |
|---|---|---|
| AI33 → ElevenLabs, Vbee (giọng "mr cu" = Vbee Sizo Nguyễn) | TTS | TESTED |
| AI33 → Suno | nhạc cue (ngân sách `film.json budget.ai33_credits`) | TESTED (Jakarta 21.600/30.000) |
| Pexels, Pixabay | b-roll stock | TESTED |
| Wikimedia Commons, NASA | ảnh tư liệu | TESTED |
| Freesound | SFX | TESTED |
| Google Fonts / Fontsource | font miễn phí theo tên | TESTED |
| OSM, Copernicus DEM, Sentinel-2 | geo assets | TESTED (jakarta_bay) |
| LiCSAR InSAR | dữ liệu sụt lún | EXPERIMENTAL (chỉ interferogram, chưa LiCSBAS) |
| Muse (qua MCP `muse`; model phía sau: UNKNOWN) | clip AI | TESTED, chỉ trong app |
| OpenAI image | — | CẤM |
| vidIQ music | — | không dùng (memory) |
