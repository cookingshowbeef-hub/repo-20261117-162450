# Ổn định V3 — Phase 1 (giữ trạng thái) + kế hoạch Phase 2 (07/12/2026)

Không commit, không push, không reset/checkout, không xóa file. Commit ổn định `1bce2cb` giữ nguyên.

## 1. Phân loại 20 file sửa (M) + 44 mục untracked (79 file, không tính node_modules)

| Nhóm | File |
|---|---|
| **V3 đồ họa** | `docpipe/overlays.py`, `style.py` (M); `docpipe/gfxplan.py`, `gfx_engines.py`; `styles/*.json` ×5 (M); `templates/remotion/{render_ov.mjs, src/Film.jsx, Overlays.jsx, index.jsx, style.js}` (M); `templates/remotion/{qa_frames.mjs, src/custom, src/families, src/legacy, src/lib}`; `templates/remotion/public/fonts` (22 TTF OFL + FONTS.json); `templates/hyperframes/{package.json, package-lock.json}`; `templates/code/HERO_SPEC.md`; `tools/{font_index,geo_assets,gfx_qa,gfx_bench}.py`; `docs/{DO_HOA_V3,GFX_DIRECTIONS,GFX_V3_AUDIT,GFX_V3_REPORT,TECHNIQUES}.md`, `docs/TECHNIQUE_REGISTRY.json`, `docs/KE_HOACH_HINH.md` (M); `claude/skills/documentary-graphics/` |
| **Muse** (session khác) | `tools/muse-mcp/README.md`, `docs/QUY_TRINH.md` (M); `claude/memory/muse-mcp-setup.md` (M), `muse-broll-fallback.md` |
| **Lẫn hai nhóm** | `claude/skills/doc-pipeline/SKILL.md` (3 dòng Muse + 2 dòng gfx), `claude/memory/MEMORY.md` (1 + 1) |
| **Setup/memory** | `SETUP_CLAUDE.md` (M: lệnh lemo_styles, model subagent, mục 11 "Cập nhật máy đã cài"); `claude/memory/fonts-and-gfx-styles.md` (M), `graphics-skill-library.md` |
| **Tài liệu** | `docs/system/*` (session này) |
| **Test** | không có trong repo (`_tests/`, `Jakarta/06_Graphics/V3/` nằm ngoài repo) |

## 2. Checkpoint (đã tạo, đã thử phục hồi)

`06. Kịch bản & Công cụ Code - Scripts & Engine/_checkpoints/v3_candidate_20261207/` (ngoài repo, ~5,3 MB): `HEAD.txt`, `tracked.patch` (`git diff --binary`), `untracked.tar`, `MANIFEST.sha256` (99 file), `status.txt`, `RESTORE.md`.
**Kiểm tra:** clone vào scratch → checkout `1bce2cb` → apply patch → giải nén tar → `sha256sum -c`: **99/99 khớp**. Thư mục đang làm không bị đụng.

## 3. Kiểm tra trước khi commit (chưa commit)

| Mục | Kết quả |
|---|---|
| Secrets (sk-, api_key=, AKIA, ghp_, Bearer, PRIVATE KEY) trong 78 file text | **0** |
| Đường dẫn cá nhân mới thêm (dòng `+` của diff) | 1 (`Y:\Data` trong `fonts-and-gfx-styles.md`). Các `D:\4. bot`, `C:\Users\Admin` khác đã có sẵn trong repo công khai. `docs/system/*` (mới) chứa `D:\`, `Y:\` |
| Font OFL ×22 trong `templates/remotion/public/fonts` | **BLOCKER cho commit công khai**: không có file `OFL.txt` (OFL-1.1 bắt buộc kèm giấy phép khi phân phối). FONTS.json đã ghi `license: OFL-1.1` |
| Lemo-Opuscar (CC BY-NC) | `TECHNIQUE_REGISTRY.json`, `TECHNIQUES.md` ghi rõ giấy phép và là lời tự viết; 22 file có nhắc "Lemo". **NEEDS_REVIEW** bằng mắt người dùng rằng không có đoạn chép nguyên văn trước khi đưa lên repo công khai |
| HyperFrames | Apache-2.0 (chỉ package.json/lock vào repo) |
| Remote | `origin` là GitHub công khai → V3 candidate chỉ để local |

## 4. Đề xuất (chờ người dùng duyệt)

Branch local `v3-candidate` tách từ `1bce2cb`, không push, 3 commit: (a) V3 đồ họa, (b) Muse fallback — cần session Muse/người dùng đồng ý vì không phải việc của session này, (c) docs/system + memory/setup. File lẫn (`doc-pipeline/SKILL.md`, `MEMORY.md`) dùng `git add -p` để tách. Trước commit: thêm `OFL.txt` cho fonts, người dùng duyệt phần Lemo. `main` giữ ở `1bce2cb`.

## 5. Phase 2 — kế hoạch shared runtime (theo dependency thật)

**Hiện trạng đo được**
- 11 phim (10–20) và Yellowstone: `06_Graphics/remotion/node_modules` là **junction** → `01. Bí mật Rừng Amazon/motion_v/remotion/node_modules`.
- Amazon có `package-lock.json` (lockfile v3, 293 gói): remotion, @remotion/cli/renderer/bundler/compositor-win32-x64-msvc **4.0.542**, react/react-dom **18.3.1**, esbuild 0.28.1, webpack 5.105.0; bản cài khớp lock.
- `templates/remotion/package.json` dùng `^` (không tái lập được), **không có lock**, **chưa có** `node_modules`.
- Code template chỉ import `remotion`, `react`, `@remotion/bundler`, `@remotion/renderer` (đều có trong lock trên).
- `docpipe/newproject.py` đã ưu tiên: `DOC_NODE_MODULES` → `templates/remotion/node_modules` → Amazon. Có runtime ở template thì dự án mới tự dùng, không cần sửa code.

**Các bước**
1. Chép `package-lock.json` của Amazon vào `templates/remotion/`; ghim `package.json` đúng bản (bỏ `^`). Không nâng version.
2. `npm ci` trong `templates/remotion` → runtime độc lập (`node_modules` đã gitignore; lock vào repo). Chrome headless của Remotion có thể tải lần đầu khi render: cần mạng, ghi nhận nếu xảy ra.
3. Test trên Yellowstone (dự án test): đổi junction của nó sang runtime template (ghi lại đích cũ để đổi về), chạy `run_b01.sh` một lần ở nền, so khung với `B01_yp_bank_v2.v3.mov` bằng `tools/gfx_qa.py diff`.
4. Regression Jakarta không đụng junction: chép `06_Graphics/remotion` (trừ node_modules) ra scratch, junction tới runtime mới, render 2 graphic (1 family, 1 custom), diff với MOV cũ trong `render/ov`.
5. Dự án mới: `doc.py new` trong `_tests` → kiểm junction trỏ template, render 1 still.
6. Phim cũ giữ junction Amazon; chuyển từng phim sau khi người dùng duyệt. Không xóa runtime Amazon.

**Dung lượng runtime mới:** NOT_MEASURED (`du` trên node_modules Amazon quá 2 phút, đã dừng).

## 6. Blocker
- Commit: thiếu `OFL.txt`; Lemo NEEDS_REVIEW; nhóm Muse cần người sở hữu đồng ý.
- Phase 5: CLI OAuth hết hạn (`claude` → `/login`).
