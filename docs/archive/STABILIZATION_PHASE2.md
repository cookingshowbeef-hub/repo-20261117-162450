# Ổn định V3 — Phase 2: Shared Remotion Runtime (08/12/2026)

Không commit, không push, không reset, không xóa. `1bce2cb` và checkpoint `_checkpoints/v3_candidate_20261207/` giữ nguyên. Runtime Amazon không bị sửa. Junction của 11 phim cũ (10–20) không đổi (đã kiểm lại: 11/11 vẫn trỏ Amazon).

## 1. Runtime mới
- Đường dẫn: `ENGINE/templates/remotion/node_modules` (đã gitignore). `docpipe/newproject.py` tự chọn nó, không sửa code.
- Cách tạo: chép `package-lock.json` của Amazon → `templates/remotion/`. Đổi 2 trường cho khớp với `package.json` của template: `name` và `dependencies` ở mục gốc của lock. Không đổi gói nào trong `packages`. Ghim `package.json` đúng bản (bỏ `^`), rồi `npm ci`: 243 gói, 23 s.
- Phiên bản (đọc từ node_modules): remotion, @remotion/cli, bundler, renderer, compositor-win32-x64-msvc **4.0.542**; react, react-dom **18.3.1**; esbuild 0.28.1; webpack 5.105.0. Giống bản Amazon.
- Chrome Headless Shell **158.0.8127.2-remotion-v3** (giống Amazon) tự tải 131 MB ở lần render đầu, nằm trong `node_modules/.remotion`.
- npm cảnh báo esbuild postinstall chưa nằm trong allowScripts. Binary `@esbuild/win32-x64` đã có và chạy được (`transformSync` OK).
- Dung lượng: **218 MB** (14.611 file) + Chrome 303 MB ≈ **0,52 GB**.

## 2. Junction và rollback (Yellowstone)
- Script: kiểm tra đúng là junction (reparse tag MOUNT_POINT). Chỉ gỡ reparse point (`os.rmdir`, không đệ quy), tạo junction mới, kiểm tra lại đích.
- Đích cũ đã ghi vào `_checkpoints/v3_candidate_20261207/phase2_junctions.json`: `…/01. Bí mật Rừng Amazon (25 Phút 4K) - amazon_secrets_4k/motion_v/remotion/node_modules`.
- Đã thử khứ hồi: template → Amazon → template. Cả 3 lần đều OK. Runtime Amazon vẫn đủ 145 mục.
- Yellowstone hiện trỏ `templates/remotion/node_modules`. Đổi về Amazon: chạy lại script với đích Amazon, hoặc `rmdir "<link>"` (không `/s`) rồi `mklink /J "<link>" "<đích Amazon>"`.

## 3. Regression

| Test | Cách làm | Kết quả |
|---|---|---|
| **A. Yellowstone B01 v3** | Render lại với runtime mới vào thư mục riêng `06_Graphics/test_runtime_p2/`. Không đổi source; source không đổi kể từ bản v3 (đã kiểm mtime). Bản cũ không bị ghi đè. | Metadata giống hệt: prores 4444, yuva444p12le, 1920×1080, 30 fps, 528 khung, 17,6 s. Alpha giống hệt (PSNR a = inf). Màu: 79/528 khung giống bit, PSNR Y trung bình 45,2 (min 21,0). Khác biệt chỉ ở 2 vùng ảnh raster (tranh cành liễu Thomé); hình vector và chữ không đổi. **Đối chứng:** render lại B01 bằng **runtime Amazon** trên bản sao tạm. So với bản v3 cũ cũng chỉ 258/528 khung giống (PSNR 40,3, min 23,8). So với bản runtime mới thì PSNR 41,8, min 23,9. → **B01 vốn không tất định ở vùng ảnh raster; nguyên nhân không phải runtime.** Runtime mới: **PASS (tương đương)**. Bản B01 bit-identical: **không đạt, do chính B01** |
| **B. Jakarta G04_map** | Bản sao tạm chỉ chứa code (3 MB: `06_Graphics/remotion` không kèm node_modules, cộng `overlays.json`) trong scratchpad, junction → runtime mới. Dự án thật không đụng. | Metadata giống hệt (273 khung, 9,1 s). **273/273 khung giống bit** khi decode yuva444p12le. **PASS** |
| **C. Dự án mới** | `doc.py new "02. Runtime P2 test - runtime_p2"` trong `_tests` (đặt `DOCPIPE_PROJECTS` bằng biến môi trường). Không gọi AI33, không voice. Render một lower third "Yellowstone / Wyoming, Hoa Kỳ". | Junction → `templates/remotion/node_modules` (remotion 4.0.542). Render 120 khung, 18 s, prores 4444 alpha. Chữ và dấu tiếng Việt hiển thị đúng (đã xem khung 2,5 s). **PASS** |

Phát hiện ngoài phạm vi, chưa sửa: B01 (`custom/BankV2.jsx`) render không lặp lại được ở vùng ảnh `staticFile` (có thể do thời điểm tải hoặc giải mã ảnh khi render song song với concurrency 6). Ảnh hưởng: không thể dùng diff bit cho B01 làm QA hồi quy; nên dùng ngưỡng PSNR, hoặc sửa ở Phase QA sau.

## 4. Giấy phép
- **OFL**: thêm `templates/remotion/public/fonts/OFL.txt`. Copyright của 18 họ / 28 file đọc từ name table (nameID 0) của chính từng file font, cộng toàn văn SIL OFL 1.1 (lấy từ bản OFL trong gói hyperframes). Cả 28 file đều ghi OFL ở nameID 13. Lora và Playfair Display có Reserved Font Name; font không bị sửa nên vẫn hợp lệ. (Phase 1 ghi "22 TTF" là sai, thực tế có **28**.)
- **Lemo-Opuscar**: `tools/lemo_styles.py` ghi rõ tài liệu STYLE.md theo CC BY-NC 4.0 kèm quyền bổ sung được làm theo và phỏng theo cho phim của mình, kể cả phim thương mại. Tài liệu chỉ để ở `~/.docpipe/lemo-styles` (15 style), không đưa vào repo. Đã quét 10-word shingle giữa 15 STYLE.md + style.json và toàn bộ file text của repo (tracked + untracked): **0 trùng nguyên văn**. Repo chỉ có reference, attribution và lời tự viết → không còn là blocker. Người dùng vẫn có thể xem lại nếu muốn.

## 5. File đã thay đổi
- Repo engine (chưa commit):
  - `templates/remotion/package.json` (M: ghim bản);
  - `templates/remotion/package-lock.json` (mới);
  - `templates/remotion/public/fonts/OFL.txt` (mới);
  - `docs/system/STABILIZATION_PHASE2.md` (mới).
- Ngoài repo:
  - `templates/remotion/node_modules` (runtime, gitignore);
  - `_tests/01. Yellowstone…/06_Graphics/remotion/node_modules` (junction đổi đích);
  - `_tests/01. Yellowstone…/06_Graphics/test_runtime_p2/` (MOV mới + log);
  - `_tests/02. Runtime P2 test - runtime_p2/` (dự án test mới);
  - `_checkpoints/v3_candidate_20261207/phase2_junctions.json`.
- Scratchpad của session (tạm): `jak_p2/`, `ys_ctrl/` (bản sao code + MOV đối chứng), `junction.py`, `movcmp.py`.

## 6. Blocker còn lại
- Chưa commit V3 / Muse (chờ người dùng). Muse vẫn tách riêng.
- B01 không tất định (mục 3): cần quyết định ngưỡng QA cho graphic có ảnh raster trước khi dùng diff làm cổng.
- 11 phim cũ vẫn phụ thuộc runtime Amazon. Chỉ chuyển từng phim khi người dùng duyệt.
- Phase 5: CLI OAuth hết hạn (`claude` → `/login`).
