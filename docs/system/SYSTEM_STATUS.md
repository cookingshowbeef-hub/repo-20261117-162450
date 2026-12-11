# Trạng thái hệ thống (07/12/2026)

> Cập nhật 08/12/2026 (T001 bridge): đánh dấu các lỗi cấu hình đã sửa.

Chỉ ghi nhận, không sửa. Số token lấy từ `side-session-notes/.../gfx_v3_implementation.md`, `b01_quality_pass.md` và `_tests/01. Yellowstone.../TEST_REPORT.md`. Quy đổi input-eq = cache write ×1,25 + cache read ×0,1 + output ×5.

## 1. Token và hiệu năng (chỉ số đã đo)

| Hạng mục | Số đo | Nguồn |
|---|---|---|
| Phát triển pipeline (V3 engine, steps 1–10) | NOT_MEASURED | — |
| Nghiên cứu asset (B01 asset search + token forensics) | gộp trong session B01: 44 lượt, cache write 182k, read 6,12M, out 40k ≈ **1,04M** input-eq (không tách được) | b01_quality_pass |
| Xây skill (Graphics Skill Library) | NOT_MEASURED | — |
| Graphic mới (thiết kế + code), test A | 2 graphic, 46 lượt, ctx 64,5k→183k, ≈ **1,16M** (~0,58M/graphic), 16,4 phút | TEST_REPORT |
| Graphic mới, test B (chuyển chặng) | 1 graphic, 23 lượt, 63,8k→134k, ≈ **0,52M**, 9 phút | TEST_REPORT |
| Animation (Lean Worker B01 v3) | 7 lượt, ctx 63,6k→106k, write 106k, read 529k, out 20,7k ≈ **0,29M** (−44% so với B) | b01_quality_pass |
| Style frame B01 | 3 render + 5 lần xem ảnh ≤2k token/ảnh; tổng NOT_MEASURED riêng | b01_quality_pass |
| QA | test A ~0; test B 2k token kết quả QA | b01_quality_pass |
| Điều phối (orchestrator dài) | đọc lại ~185k/lượt; ≈0,25–0,3M cho lượt giao worker | b01_quality_pass |
| Overhead context | base 64k (subagent) / ~95k (session app, do danh sách tool MCP); 44 lượt × 95k ≈ 40% chi phí session B01 | b01_quality_pass |
| Đọc skill khi định tuyến | ~14k (A); 0 ở B (chỉ HANDOVER + gfx_skills.json ~8k) | TEST_REPORT |
| Lãng phí lớn nhất đã thấy | poll render 18 lần × ~170k ≈ 3M cache read (~27% chi phí A) — đã sửa luật trong SKILL.md | TEST_REPORT |
| Hạn mức Pro 5h | test Yellowstone A+B+điều phối: 74% → 97% | TEST_REPORT |
| Cả phim một session (phim 13) | 70–110% hạn mức 5h, hội thoại 373k (lý do tách chặng) | doc-pipeline SKILL.md |
| Render Remotion vs HyperFrames | HF chậm 1,5–1,9×, RAM ít hơn ~20% (SVG hero) | archive/GFX_V3_REPORT §3–4 |
| Toàn phim Jakarta (token) | NOT_MEASURED | — |

## 2. Version control và phục hồi

- **Bản ổn định**: commit `1bce2cb` (main, 12 commit, remote GitHub công khai; không có tag, không có stash).
- **Chưa commit** (`git status`): 20 file sửa (M) + 44 mục chưa track (??). Nhóm chính:
  - V3 đồ họa: `templates/remotion/*` (32 mục: lib/, families/, custom/, qa_frames.mjs, render_ov.mjs, Film/Overlays/index/style.js), `templates/hyperframes`, `templates/code/HERO_SPEC.md`, `docpipe/style.py`, `overlays.py`, `gfxplan.py`, `gfx_engines.py`, `styles/*.json` (5), `tools/{font_index,geo_assets,gfx_qa,gfx_bench}.py`, docs V3, `TECHNIQUE*`.
  - Skill: `claude/skills/doc-pipeline/SKILL.md` (M), `documentary-graphics/` (mới).
  - Muse (session khác): `tools/muse-mcp/README.md`, `docs/QUY_TRINH.md`, `SETUP_CLAUDE.md`, memory.
  - Memory: 5 mục trong `claude/memory`.
- **Sao lưu**: `06...\_backup_gfx_v3_20261207/` (doc.py, docpipe, docs, styles, claude, HEAD.txt, baseline) — bản trước V3. `~/.docpipe/keys.env.bak`. File `*.stage1.bak.*`, `*.orig`, `Yellow.jsx.bak_v1` trong dự án.
- **Module thử nghiệm**: `templates/hyperframes`, `gfx_engines.py` (nhánh HF), gfx-* EXPERIMENTAL, Job Manifest/worker, `06_Graphics/V3/` của Jakarta, `_v3_work/`, `_tests/`.
- **Rollback**: engine → `git checkout`/`git stash` về `1bce2cb` (sẽ mất V3 + Muse chưa commit — cần người dùng quyết) hoặc lấy file từ `_backup_gfx_v3_20261207`.
- **Resume một chặng**: đọc `HANDOVER.md`, chạy lại lệnh `doc.py` của chặng (bỏ qua phần đã có).
- **Re-render một graphic**: `doc.py <prj> gfx <id>` → MOV mới hậu tố `.vN`; `premiere` ghi `timeline_vN.xml`. Worker: `bash job/run_<id>.sh`.
- **Giữ phim cũ**: `style.py write_gfx` không ghi slot V3 cho src cũ; overlay row 5 phần tử build y hệt (đã kiểm byte với phim 11, ocean_hunters, Jakarta). Phim Resolve cũ không đụng (memory). Ngoại lệ đã biết: phim 19 `style.json` sẽ đổi khi ghi lại (lỗi cũ).

## 3. Sức khỏe kiến trúc (ghi nhận, chưa sửa)

**Trùng lặp**
- Kit/lib chép vào từng phim (`06_Graphics/remotion/src/lib`, families): sửa template không tự lan sang phim; Jakarta có thêm `V3/rv2`, `V3/rv3` là bản sao Remotion nữa.
- Hai Font Registry: `~/.docpipe/public/fonts/FONTS.json` (113 mục) và `templates/remotion/public/fonts/FONTS.json` (18 họ).
- Memory hai nơi (user memory và `ENGINE/claude/memory`, hiện khớp 22/22) — đồng bộ thủ công.
- Thư mục font cũ `03...\03. Font chữ Phim tài liệu` song song với `~/.docpipe/public/fonts`.
- Engine cũ `06...\02. Công cụ Auto & Engine - Python Tools` (broll_hunter, clip_vision_scorer, doc_engine) — LEGACY, không được doc.py gọi (NOT_VERIFIED hoàn toàn).
- Hai đường NLE (premiere.py 380 dòng, resolve.py 894 dòng) cùng dựng một cut.

**Cấu hình xung đột / sai**
- `DOCPIPE_LIBRARY` mặc định trong `ctx.py` trỏ `Y:\Data...` sai thư mục (HANDOVER Jakarta); `templates/code/audio_spec.py` cũng ghi cứng `Y:\Data`. — **ĐÃ SỬA 08/12** (`docpipe/ctx.py:50` trỏ `Y:\Data Footage\Discovery\nguồn`; `templates/code/audio_spec.py:3` dùng `DOCPIPE_LIBRARY`)
- `resolve.js` nhắc `docpipe/gfxreport.py` và `06_Graphics/render/gfx_report.json` — file `gfxreport.py` **không tồn tại** (thành phần chết/chưa làm). — **ĐÃ SỬA 08/12** (`templates/remotion/src/lib/resolve.js:4-5`; grep `templates/remotion/src`, `docpipe`, `tools`: 0 khớp)
- Luật mật độ: memory `graphics-density` ghi 2,5–3/phút; `netflix-cold.json` đã thêm [1,8; 3,0] (V3, chưa commit).
- `requirements.txt` thiếu rasterio (geo_assets cần). — **ĐÃ SỬA 08/12** (`requirements.txt:12-13` đã thêm `rasterio==1.4.3` và `fonttools==4.55.3`)

**Đường dẫn cứng**
- `tools/overnight.py` dòng 47, 48, 431: `D:\4. bot...`.
- `docpipe/newproject.py`: fallback node_modules = thư mục phim 01 Amazon.
- `docpipe/resolve.py`: `C:\ProgramData\Blackmagic`.

**Phụ thuộc mong manh / không dùng**
- node_modules Remotion của **mọi** phim + Yellowstone là junction/symlink tới `01. Bí mật Rừng Amazon/motion_v/remotion/node_modules`: xóa/di chuyển phim 01 làm hỏng render toàn hệ thống. `templates/remotion/node_modules` chưa được cài. — **ĐÃ SỬA 08/12** (`templates/remotion/node_modules` đã cài thật với 149 mục; `docpipe/newproject.py:17-20` ưu tiên `$DOC_NODE_MODULES` → `templates/remotion/node_modules` trước fallback phim 01; junction các phim cũ giữ nguyên)
- gsap INSTALLED_NOT_USED; openai cài nhưng cấm cho ảnh; vox-director không liên quan.

**Context thừa**
- Connector toàn tài khoản (vidiq >100 tool, notion, google, resolve, ...) làm base ~95k/lượt trong app; worker không MCP đang BLOCKED.
- doc-pipeline SKILL.md 15,8 KB nạp mỗi chặng.

**Việc AI đang làm mà script làm được**
- Chép lệnh render/QA/sheet/preview của mỗi graphic (đã gom thành `run_*.sh` cho B01 — chưa thành lệnh `doc.py`).
- Sinh Job Manifest từ `overlays.json` + `.words.json` + `gfx_skills.json` (hiện viết tay).
- Kiểm XML (minidom, file thiếu) — có thể là một lệnh `doc.py` riêng (hiện session tự làm).
- Đọc nhiều thư mục để biết trạng thái phim — chưa có lệnh `doc.py <prj> status`.

**Nút thắt**
- Chặng 3 nặng nhất (đồ họa hero code riêng mỗi phim: `custom/<Phim>.jsx`).
- Render tuần tự; HyperFrames chậm hơn.
- Duyệt bằng mắt của người dùng (B01, G06 v3, template V3 đều đang chờ).

**Rủi ro phim dài (30–45 phút)**
- Dung lượng: Jakarta 15→20 phút = 46 GB; test Yellowstone 3:40 = 13 GB (MOV ProRes 4444 + test). Phim 45 phút có thể >100 GB (ước lượng).
- Số graphic 2,5–3/phút → 110–135 graphic; mỗi graphic mới ~0,3–0,58M input-eq → vượt nhiều hạn mức 5h nếu không dùng stock families.
- `overlay_spec.py`/`edit.json` lớn → đọc vào context tốn; HANDOVER ≤20 dòng có thể không đủ.
- Phim dài vượt mục tiêu (Jakarta 20:10 so với 14–18) — chưa có kiểm thời lượng tự động trước voice.
