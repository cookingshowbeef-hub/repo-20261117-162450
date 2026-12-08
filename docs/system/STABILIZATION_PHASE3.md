# Ổn định V3 — Phase 3: Configuration Consistency (08/12/2026)

Không commit, không push, không render, không gọi AI33. Junction của 11 phim cũ và runtime Amazon không đổi. B01 determinism giữ **NEEDS_REVIEW** (không nghiên cứu thêm).

## 0. Checkpoint trước khi sửa
`_checkpoints/v3_candidate_20261208_p2/`: trạng thái sau Phase 2, gồm 104 file và `RESTORE.md`. Đã thử phục hồi vào thư mục scratch: **104/104 sha256 khớp**. Checkpoint Phase 1 (`v3_candidate_20261207`) giữ nguyên.

## 1. Đường dẫn
| Vấn đề | Xác minh | Xử lý |
|---|---|---|
| `DOCPIPE_LIBRARY` mặc định `Y:\Data Footage\Discovery\Kien` | Thư mục này **không tồn tại**. Thư viện thật là `Y:\Data Footage\Discovery\nguồn`: có `BGM_NoCopyright` (10 mục) và `SFX_Vault` (catalog, 2 nhóm). Khớp với ghi chú HANDOVER của Jakarta | `ctx.py`: sửa mặc định thành `…\nguồn`. Biến môi trường và `~/.docpipe/settings.env` vẫn được ưu tiên (đã test). Không film.json nào ghi `audio.library` riêng |
| `ctx.py` `TOOLS` (`02. Công cụ Авто…`) | Chữ "Авто" là ký tự Cyrillic, nhưng đó **đúng** là tên thư mục thật | Giữ nguyên |
| `overnight.py` dòng 47–48 (ví dụ `D:\4. bot\…`) | Chỉ là đường dẫn mẫu trong template hàng đợi | Tính từ `QUEUE_DIR` / `DOC_ROOT` (cấu hình sẵn có) |
| `overnight.py` dòng 431 | Câu hướng dẫn cách viết đường dẫn trong thông báo lỗi | Giữ nguyên (chỉ là ví dụ chữ) |
| `templates/code/audio_spec.py` | Đường dẫn chỉ nằm trong docstring | Đổi thành "film.json audio.library, mặc định DOCPIPE_LIBRARY". Bản đã chép trong các phim cũ không đổi |
| `resolve.py` / `setup_check.py` `C:\ProgramData\Blackmagic…` | Đường dẫn chuẩn của Resolve, chỉ dùng cho phim cũ | Giữ nguyên |

## 2. Trách nhiệm cấu hình (nguồn chính)
| File | Giữ gì | Ghi bởi |
|---|---|---|
| `film.json` | thiết lập sản xuất (voice, audio, budget, style được chọn, `gfx` riêng phim, `rules` riêng phim) | `doc.py new/intake`, người dùng |
| `styles/<name>.json` → `src/style.json` | **nhận diện hình ảnh đã khóa** (palette, fonts, design tokens), sinh lại bằng `write_gfx` | `style.py` |
| `gfx_skills.json` | định tuyến skill và art direction. `fonts` và `palette` trong đó chỉ là bản chép | router `documentary-graphics` |
| `overlay_spec.py` → `overlays.json` | nội dung, thời điểm, override theo cảnh (`tokens`, `style_family`, `reference_id`) | chặng 3 |
| `HERO_SPEC.md` | thiết kế hero riêng | chặng 3 |
| `SKILL.md` | hướng dẫn thực thi; không phải cấu hình | — |
| Memory | kinh nghiệm tham khảo; không có code nào đọc | — |

**Thứ tự thực tế**
- **Film:** `ctx.DEFAULTS` ← style (chuỗi `extends`) ← `film.json`.
- **Gfx:** khối `gfx` của `netflix-cold` làm nền ← gfx của style ← `film.json gfx`.
- **Resolver:** DEFAULT ← `style.json design` ← `families` ← `references` ← `overlay.tokens`. Đã test bằng harness esbuild: **7/7 PASS** (mỗi tầng đè đúng; tầng trên không có giá trị thì giữ giá trị tầng dưới; `density` scale đúng `gap`).
- Không có code nào đọc `gfx_skills.json` hay memory, nên chúng **không thể** đè style lúc render.

**Xung đột thật đã sửa:** `gfx_skills.json` có `fonts`/`palette` song song với style. Router SKILL.md giờ ghi rõ: style đã khóa là nguồn chính; muốn đổi thì sửa `film.json gfx` rồi chạy `write_gfx`; skill và memory không được ghi đè style.

**Giữ nguyên:**
- `netflix-cold` là nền kế thừa: mọi preset đều `extends` nó, và nó là mặc định khi phim không chọn style (memory edit-style-presets). Mỗi phim vẫn chọn style riêng, nên đây không phải style bắt buộc. Router đã cấm mặc định chọn `netflix-cold`/Jakarta.
- `gkit` mặc định theo bộ Jakarta. Phim khác phải `configure()`; luật này có sẵn.

## 3. Mật độ graphic
- **Xung đột:**
  - memory ghi "Target 2.5–3/phút";
  - `doc-pipeline` SKILL ghi "2,5–3 mỗi phút";
  - `qc.py` tính thiếu mật độ là **FIX**, tức thành quota;
  - `gfxplan.stats` thì đã ở dạng cảnh báo mềm (`content_gfx_per_min`).
- **Sửa:**
  - `qc.py`: dòng mật độ chỉ báo cáo (under/within/over), **không bao giờ là FIX**, và ghi "never add graphics to reach it";
  - memory `graphics-density` (bản repo và bản user, giữ khớp) thêm quyết định 08/12/2026: định hướng mềm, không phải quota, ưu tiên chất lượng và sự phù hợp với footage, không làm lại phim đã xong;
  - dòng index trong `MEMORY.md`;
  - một dòng trong `doc-pipeline` SKILL.md (bản repo và bản cài).
- **Giữ:** `rules.gfx_per_min` / `content_gfx_per_min` trong style, vì mỗi style có định hướng riêng.

## 4. Font registry
| Registry | Chức năng thực tế | Kết luận |
|---|---|---|
| `templates/remotion/public/fonts/FONTS.json` | Chỉ mục 18 họ / 28 file **OFL** đi theo repo công khai. Sinh bởi `tools/font_index.py`, dùng để chọn font | **nguồn chính** của font phân phối |
| `~/.docpipe/public/fonts/FONTS.json` | Thư viện riêng của máy: 113 họ UVN, license `unknown`. `style.py PUBLIC_DIRS` tra sau thư mục engine | giữ, chỉ để trên máy; dùng thì ghi NEEDS_REVIEW (memory đã ghi) |
| Theo dự án | Không có FONTS.json riêng. Manifest của từng phim là `src/style.json` `fonts` (sinh từ style + film.json); file font được `sync_fonts` chép vào `public/fonts` của phim | giữ |

- **Lỗ hổng đã sửa:** `doc.py fonts get` (chế độ dùng chung) tải font vào thư mục của repo nhưng không cập nhật copyright. Giờ:
  - `font_index.py` sinh lại `OFL.txt`: copyright đọc từ nameID 0 của từng file, kèm giữ nguyên toàn văn OFL. Font không phải OFL được cảnh báo để kèm giấy phép riêng;
  - `fonts get` gọi `font_index` sau khi tải;
  - chạy lại trên thư mục hiện tại thì `OFL.txt` và `FONTS.json` **giữ nguyên từng byte**.
- Không xóa hay thay font nào.

## 5. Dependency và tham chiếu chết
- `requirements.txt`: thêm `rasterio==1.4.3` (geo_assets) và `fonttools==4.55.3` (font_index, nay được `fonts get` gọi). Cả hai đúng bản đang cài và đã kiểm thử. Không nâng gói khác.
- `gfxreport.py` / `gfx_report.json`: không có module nào; chỉ còn comment cũ trong `templates/remotion/src/lib/resolve.js`. Đã sửa comment cho đúng thực tế; chỉ đổi comment, không ảnh hưởng hình. Không xây module. `docs/GFX_V3_AUDIT.md` là tài liệu lịch sử nên giữ nguyên. Bản `resolve.js` đã chép trong Yellowstone và Jakarta không đổi.

## 6. Regression (script, chỉ đọc)
Toàn bộ chạy bằng `p3_regress.py` và harness resolver: không render, không ghi vào dự án; dry run chặn mọi lệnh chép, 0 file bị chép.

| Kiểm tra | Kết quả |
|---|---|
| Path: thư viện âm thanh, projects, BGM vault, TOOLS; env override; ví dụ trong overnight | PASS ×6 |
| Config: đọc film.json của 12 phim (11–20, Yellowstone, dự án test Phase 2) | 12/12 OK. Phim 10 không có film.json (phim trước engine) |
| Style token (write_gfx dry run) | 3 unchanged, 7 phim trước style (không có style.json, không đụng), 2 sẽ đổi **nếu** chạy write_gfx. Cả 2 là lỗi có từ trước, không do Phase 3: phim 19 (đã biết); Yellowstone (`src/style.json` bị sửa tay `accent`/`water` ngày 07/12, không qua film.json). Không chạy write_gfx |
| Resolver | 7/7 PASS |
| Font | OFL.txt liệt kê đủ 28/28 TTF; FONTS.json công khai 18 họ đều OFL; thứ tự tra: engine → thư viện riêng; 0 cảnh báo font ở các phim |
| Density lint | Chạy được trên 9 phim; chỉ cảnh báo mềm (11, 13, 15, 17, 18 dưới định hướng). Phim đã xong không bị sửa. `qc` không còn tính FIX |
| Dự án mới nhận shared runtime | PASS (`newproject.NODE_MODULES` = `templates/remotion/node_modules`) |
| py_compile 5 file Python đã sửa | OK |

## 7. File đã sửa
- **Repo** (chưa commit; diff nhỏ, không đổi line ending):
  - `docpipe/ctx.py` (1 dòng), `docpipe/qc.py`, `docpipe/fonts.py`;
  - `tools/font_index.py`, `tools/overnight.py`;
  - `templates/code/audio_spec.py` (docstring), `templates/remotion/src/lib/resolve.js` (comment);
  - `requirements.txt`;
  - `claude/memory/graphics-density.md`, `claude/memory/MEMORY.md`;
  - `claude/skills/doc-pipeline/SKILL.md`, `claude/skills/documentary-graphics/SKILL.md`;
  - `docs/system/STABILIZATION_PHASE3.md` (mới).
- **Ngoài repo:** user memory `graphics-density.md`, `MEMORY.md`; skill đã cài `~/.claude/skills/doc-pipeline/SKILL.md`, `documentary-graphics/SKILL.md` (đều giữ khớp với bản repo); checkpoint `_checkpoints/v3_candidate_20261208_p2/`.

## 8. Giấy phép
- `OFL.txt` giữ nguyên, và nay tự cập nhật khi thêm font.
- Kiểm tra chuỗi trùng Lemo ở Phase 2 (shingle 10 từ) chỉ là **kiểm tra sơ bộ**, không phải bằng chứng đầy đủ về tuân thủ giấy phép. Tài liệu Lemo vẫn chỉ nằm ở `~/.docpipe`.

## 9. Blocker còn lại
- B01 determinism: NEEDS_REVIEW.
- Yellowstone `src/style.json` bị sửa tay, lệch với film.json: lần `write_gfx` sau sẽ đưa về màu của style. Cần người dùng chọn: ghi `accent`/`water` vào `film.json gfx`, hoặc bỏ. Phim 19 có lỗi tương tự từ trước.
- Thư viện UVN (113 họ) chưa rõ giấy phép: chỉ dùng trên máy.
- Chưa commit V3 / Muse; 11 phim cũ vẫn dùng runtime Amazon; Phase 5 cần `claude` → `/login`.

## 10. Token
Không đo tách riêng được cho Phase 3. Lúc viết báo cáo: context session 241k / 400k (60%; Messages 168k, MCP tools 31k); hạn mức Pro 5h đang dùng 20% (cửa sổ mới, chưa có mốc đầu phase).
