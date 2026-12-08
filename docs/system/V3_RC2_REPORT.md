# V3.0-rc2: V3 làm mặc định, typography thống nhất (08/12/2026)

Checkpoint trước khi sửa: nhánh `v3-rc1` @ `60245b4` trên GitHub, ghi chú ở `_checkpoints/v3_rc1_before_rc2_20261208/`.
- Cùng thư mục có `uncommitted_other_session.patch`: thay đổi `doc.py find()` và `newproject.py` do session khác làm, không phải rc2.
- Đợt này không phát triển V4, không thêm Graphics Skill, không cài engine mới, không render lại Jakarta.

## 1. Luồng routing

| | Trước (rc1) | Sau (rc2) |
|---|---|---|
| Graphic đi V3 khi nào | Chỉ khi row có meta V3 viết tay (phần tử thứ 6). Không có meta thì vẽ bằng component legacy, không báo gì | Phim có `film.json "gfx_routing": "v3"` (mọi phim mới, qua `templates/code/film.json`): **mọi row** được `gfxplan.route()` gán route |
| Chọn layout | Lấy `design.variants` của style, kể cả `minimal` | Ưu tiên variant mặc định của style. Nếu props của row không khớp thì lấy variant đầu tiên khớp. Đổi tên props cũ (lower: text→name, sub→role) |
| Không có component phù hợp | Fallback im lặng về legacy (hoặc ô magenta) | L1/L2: `LEGACY_FUNCTIONAL`, được báo ra. L3/L4: **NEEDS_DESIGN**, bị `job`, `runjob` và `gfx` chặn |
| Cấp chất lượng | 1–3, chỉ có khi viết meta | L1 functional, L2 adaptive, L3 scientific, L4 hero. Cấp tính theo thứ tự: meta, `gfx_skills.json per_graphic.level`, hero spec, `visual_purpose`, kind / toàn màn hình / component riêng. L3/L4 không bao giờ dùng `minimal` |
| Ghi lại | Không có | `overlays.json` có thêm `"route"` (level, why, engine, family/variant, state, note). Phim v3 có thêm `p.v3` (family + layout_variant, hoặc `legacy`) để Remotion vẽ đúng route |

**Legacy còn được dùng trong các trường hợp sau:**
1. Phim cũ không có `gfx_routing`, chạy chế độ `compat`: vẽ y như trước, không migrate gì.
2. Row ghi `meta legacy="lý do"`: lý do được in ra.
3. Graphic L1/L2 không có family nào khớp, ví dụ title, end_text, stat: `LEGACY_FUNCTIONAL`, được báo trong `overlays`.

## 2. Cách chọn font

| | Trước | Sau |
|---|---|---|
| Nguồn quyết định | Có 5 slot. `display`/`text` mang font của style, nhưng chỉ resolver và families đọc. `sans`/`serif`/`mono` mặc định **Jost / Georgia / Courier New**, và Film.jsx, Overlays.jsx, core đều đọc chúng. `gkit` cứng League Spartan / Inter / IBM Plex Mono. Riêng `fonts_vi` thay cả slot một cách mù quáng | 4 vai trò **display / body / editorial / data**, do `style.py font_roles()` quyết định. Thứ tự ưu tiên: style < art direction (`gfx_skills.json "fonts"`) < `film.json gfx.fonts`. Slot cũ chỉ còn là alias (`text`/`sans` = body, `serif` = editorial, `mono` = data) |
| Component | Mỗi nơi đọc một slot khác nhau | `style.js` xuất `ROLE` và `DISPLAY`. SANS / SERIF / MONO đọc theo vai trò. `gkit` khởi tạo từ `ROLE`. Tiêu đề legacy (Film.jsx Title) dùng `DISPLAY` |
| Tiếng Việt | Thay font theo slot, không kiểm tra | Đọc cmap thật bằng fontTools. Font thiếu dấu thì dùng `fonts_vi` của đúng vai trò đó và cảnh báo `FONT_NO_VI` |
| Weight | Không kiểm tra | Cảnh báo `FONT_WEIGHT_MISSING` khi file không có weight mà design token yêu cầu |
| Loading | Mỗi slot tạo một FontFace | Gộp theo file (alias không tải lại). Font thiếu vẫn làm render thất bại (`FONT_MISSING`) như trước |
| Style | `netflix-cold` mô tả "chữ Jost mảnh + Georgia nghiêng" | Thêm vai trò editorial = Lora, data = IBM Plex Mono (đều OFL, có tiếng Việt). Mô tả style ghi rõ: style phim không quyết định kiểu đồ họa. Slot cũ giữ nguyên cho phim cũ |

Phim có bản Remotion trước V3 (như Jakarta): `style.json` được ghi lại **giống hệt từng byte** (đã kiểm tra).

## 3. Quality gate, status, xmlcheck, phiếu phim
- **Job manifest có thêm `"quality"`:** level, mức tối thiểu của level, những điều cấm với L3/L4 (minimal / wireframe, chỉ đổi token, tự hạ cấp), 9 mục design check, style frame, design QA, gate.
- **Gate:** L3/L4 phải có style frame (`06_Graphics/styleframes/<id>_*.png` hoặc `creative.style_frame`) và design QA PASS mới hơn style frame.
  - Ghi design QA: `doc.py <prj> job <id> --design-qa PASS|FAIL --checks ...`. PASS cần cả 9 mục pass hoặc na.
  - Phim v3: thiếu thì `job`, `runjob` và `doc.py gfx` (render MOV) đều chặn. Phim compat: chỉ cảnh báo.
- **Lean Worker brief** có thêm mục "Quality contract": level, mức tối thiểu, điều cấm, giữ composition của style frame, chỉ dùng font theo vai trò.
- **`status` có thêm phần `gfx_quality`:**
  - L3/L4 đang dùng legacy, thiếu style frame hoặc design QA, NEEDS_DESIGN;
  - `overlays.json` chưa có route;
  - font: thiếu vai trò, không có tiếng Việt, thiếu weight, vai trò đổi sau khi render, vai trò lấy từ mặc định Jost / Georgia / Courier, QA báo `FONT_MISSING`;
  - phim compat: chỉ khuyên, trạng thái DONE, không chặn chặng sau.
- **`xmlcheck` có thêm `OUTPUT_VERSION`:** báo khi XML dùng file khác bản đã chọn. Thứ tự lấy bản đã chọn: `approvals.json "graphics"`, rồi `result.json` của job, rồi bản render mới nhất.
- **Phiếu phim:** thêm mục `art_direction` (mặc định `"auto"`, tức router tự chọn theo nội dung), tách khỏi style phim. Phiếu cũ không có mục này vẫn đọc được (hiểu là auto).

## 4. File đã sửa (engine)
- **docpipe:** `gfxplan.py` (route, level_of, custom_kinds), `overlays.py`, `style.py` (font_roles, font_index, has_vi), `jobs.py` (quality, design_qa, style_frames), `status.py` (gfx_quality), `xmlcheck.py` (selected_outputs), `intake.py`.
- **Lệnh và công cụ:** `doc.py` (gate cho gfx), `tools/lean_worker.py`.
- **Template Remotion:** `style.js`, `lib/gkit.jsx`, `Film.jsx`, `families/index.js`.
- **Template phim:** `templates/code/film.json` (`gfx_routing: v3`).
- **Style:** `styles/netflix-cold.json`, `noir-crime.json`, `warm-vintage.json`.
- **Skill và docs:** `claude/skills/documentary-graphics/SKILL.md`, `claude/skills/doc-pipeline/SKILL.md` (đã chép sang `~/.claude/skills`), `docs/PRODUCTION_QUICKSTART.md`.

Strokkur (dự án test):
- Bật `film.json "gfx_routing": "v3"`.
- Chép 4 file template Remotion mới vào bản của phim. Trước khi chép, cả 4 file trùng hoàn toàn với template rc1.
- Chạy lại `overlays.json`.
- `style.json` ghi lại theo vai trò.
- Thêm `public/geo/iceland_ne.geojson` (Natural Earth, public domain).
- Bản cũ để ở `05_Renders/tests/rc2_before/`.

## 5. Regression (giới hạn)
Script: `Strokkur/05_Renders/tests/rc2/regress.py` (chạy: `python regress.py <ENGINE>`). Script chạy chính `overlays.run` của engine với spec test, chỉ ghi vào `Strokkur/05_Renders/tests/rc2/`.

| Test | Kết quả |
|---|---|
| A. Title / lower dùng font mới | **PASS.** G01 title: Be Vietnam Pro (slot sans) → **League Spartan** (vai trò display). G03 lower: component legacy → V3 family lower, chữ Inter (body) |
| B. Bản đồ Iceland không meta đi V3 | **PASS.** Row map có geojson/bbox, không meta → `map/geographic-vector`, L3. Row map chỉ có props cũ (`map: iceland`) → NEEDS_DESIGN, không về map legacy |
| C. Mặt cắt mạch nước phun | **PASS.** Row `cross` không meta → L3, NEEDS_DESIGN, không về sơ đồ `cross` legacy. Hero thật G20 `cutaway` → L3, component riêng |
| D. Graphic giải thích thiếu style frame | **PASS.** `doc.py 21 job G20` báo STYLE_FRAME_MISSING + DESIGN_QA_MISSING. `doc.py 21 gfx G20` từ chối render. Design QA PASS thiếu mục bị từ chối. `status`: gfx_quality FAILED (G10, G20, G30) |
| E. Phim cũ (Jakarta, compat) | **PASS.** 60 row giống hệt `overlays.json` hiện có (chỉ thêm `route` khi tính). `style.json` giống từng byte. Dựng lại Premiere vào scratch ra 597 clip trùng `timeline_v3.xml`. xmlcheck 0 ERROR |

**Style frame** (3 ảnh still, không render MOV): `Strokkur/05_Renders/tests/rc2_styleframes_compare.jpg`.
1. G01 title, trước và sau.
2. G03 lower, trước và sau.
3. G91 bản đồ Iceland route tự động. Claude chấm **design QA FAIL**: route đúng V3, nhưng hình là đường viền phẳng trên nền tối, không có địa hình, chất liệu, ánh sáng hay liên kết với footage. Đây chính là trường hợp gate cần bắt.

## 6. Chưa giải quyết
1. **Route đúng không có nghĩa là hình đẹp.** Family V3 cho L2/L3 (map geographic-vector, list, words) vẫn khá phẳng. Gate hiện chặn chúng ở mức L3, nhưng chưa có layout L3 giàu chi tiết dùng chung (địa hình hoặc vệ tinh cần asset ảnh). L3 thật vẫn phải viết riêng qua `src/custom` + style frame.
2. **Title và end_text chưa có V3 family.** Chúng đi legacy (`LEGACY_FUNCTIONAL`). Font đã đúng vai trò, nhưng thiết kế vẫn là tiêu đề mảnh, giãn chữ cũ (weight 300). Chấp nhận được với L1, nhưng không có gì nổi bật.
3. **Lower `minimal` của netflix-cold:** dòng phụ nhỏ hơn bản legacy (nhãn kiểu caption). Cần người dùng xem.
4. **Hero G10/G20/G30 của Strokkur đã render trước rc2 nhưng chưa có style frame / design QA.** Phim giờ chạy chế độ v3 nên chúng bị gate chặn render lại. MOV cũ và timeline_v2 vẫn dùng được. `gfx_render` và `premiere` báo STALE vì nguồn template / `overlays.json` đã đổi.
5. **Phát hiện font render sai** mới dựa vào QA `FONT_MISSING`, so vai trò đã đổi sau khi render, và STALE. Chưa đối chiếu font thật trong từng khung hình.
6. **Jakarta (compat): 19 graphic L3 vẫn dùng legacy.** `status` chỉ khuyên. Muốn nâng thì phải bật v3 cho phim và thiết kế từng graphic, cần người dùng quyết định.
7. **Art direction của Strokkur** (`gfx_skills.json "fonts"`) vẫn ghi `mono: Courier New`, do router chép từ style cũ. Engine coi đó là lựa chọn có chủ đích, nên vai trò data = Courier New.
