# Đồ họa V3: thiết kế trước, code sau (chặng 3a)

Áp dụng cho phim mới có `06_Graphics/remotion/src/lib/resolve.js` (template V3). Phim cũ giữ nguyên cách cũ.

## 0. Ai làm gì (người dùng chốt 09/12/2026)

**Antigravity làm đồ họa, Claude (Opus) duyệt.** Người vẽ không tự duyệt. Lý do: ở phim 22 Panama, session Sonnet tự vẽ và tự chấm design QA PASS, kết quả là 34 cảnh explainer phẳng phủ kín khung. Mẫu T010 do Antigravity code theo brief của Claude, qua 3 vòng duyệt, thì đạt.

| Ai | Làm |
|---|---|
| Claude (Opus, chặng 3a) | Chốt Art Direction theo footage (`style lock gfx`); lập kế hoạch đồ họa (`overlay_spec.py`, hero spec mục 2 và 4); viết [LỆNH] bridge; tự kiểm file, khung hình và ảnh ghép trên máy; viết [REVIEW]; ghi `job <id> --design-qa` với tư cách người duyệt |
| Antigravity | Code (`src/custom/`, biến thể trong family có sẵn), render, `qa_frames`, ảnh ghép trên footage thật, báo cáo kèm bằng chứng |
| Người dùng | Duyệt bằng mắt vòng 1 (mẫu chính). Đây là điểm dừng duy nhất của chặng 3a trong chuỗi tự động |

**Hai vòng:**
1. **Vòng 1:** 5–8 mẫu đại diện cho các loại đồ họa dùng nhiều nhất, cộng title, chapter và lower third. Mỗi mẫu có style frame, ảnh ghép trên footage thật và sheet 6 khung. Claude duyệt trước, rồi người dùng duyệt.
2. **Vòng 2:** phần còn lại theo cùng chuẩn, rồi `doc.py <prj> gfx` render MOV production. Claude kiểm theo mẫu (mỗi loại một graphic và mọi graphic có số liệu hoặc địa danh), rồi ghi design QA.

**Mỗi [LỆNH] đồ họa phải có** (mẫu: `_bridge/entries/T010_lenh.md`, `T013_lenh.md`):
- Bối cảnh phim, Art Direction đã khoá (palette, font theo vai trò). Token cản thiết kế thì Antigravity đề xuất, Claude khoá lại bằng `--note`.
- Chuẩn tham chiếu bằng hình (mẫu đã duyệt như `_bridge/tests/T010/out/`), kèm lỗi cần tránh nếu có.
- Từng graphic: id và thời gian trong overlays.json, câu lời dẫn theo id, điều người xem cần *thấy*, plate footage **Location Verified** đã được Claude xem khung, dữ liệu thật dùng được (DEM/OSM/S2 qua `tools/geo_assets.py`, ảnh Commons [LV]).
- Số liệu chỉ lấy từ lời dẫn và `FACT_CHECK.md`. Ghi rõ những gì không được hàm ý.
- Nơi được ghi: kind mới (`<phim>2_*`) khi làm lại, không sửa kind mà timeline cũ đang dùng. Render thử vào `_bridge/tests/T0nn/out/` qua `DOC_OUT` / `OV_OUT`.
- Đầu ra và 5 câu tự đánh giá như T008. Danh sách không được làm.

**Claude duyệt thật, không duyệt hình thức:**
- mở khung hình và ảnh ghép;
- so với mẫu chuẩn;
- kiểm chữ có chép lại lời dẫn không, có che chủ thể không, có hòa với footage không, có chiều sâu và chất liệu không;
- kiểm số liệu và địa danh.

FAIL thì [REVIEW] ghi rõ việc cần sửa cho từng graphic. Tối giản chỉ được ở L1 (title, lower, chapter, end) khi có chủ đích.

## 1. Ba nhóm, ba mức sản xuất

| Nhóm | Mức | Là gì | Ở đâu |
|---|---|---|---|
| A. Identity (tái dùng) | 1 | title, chapter, lower third, end text: giữ nhận diện của phim | `families/chapter.jsx`, `lower.jsx`, Title trong `Film.jsx` |
| B. Adaptive content | 2 | words, list, map: bố cục chọn theo nội dung, token theo style | `families/words.jsx`, `list.jsx`, `map.jsx` (`registry.json`) |
| C. Custom Hero | 3 | đồ họa khoa học/điểm nhấn riêng của phim (cutaway, cơ chế, InSAR...) | `src/custom/<Phim>.jsx`, **sau** khi có `04_Scripts_Code/heroes/Gnn.md` |

Không đổi tên một bố cục cũ thành "biến thể mới". Không thay bộ template cố định này bằng bộ cố định khác. Bố cục mới thì soạn mới (mức 3), hoặc thêm biến thể thật vào family (cấu trúc khác, không chỉ màu/chữ).

## 2. Bước Graphics Design Planning (trước `overlays`)

Với **mỗi** graphic, ghi meta vào phần tử thứ 6 của dòng `overlay_spec.OV`:

```python
(33, "insar", ["a4_12:satellites"], "+25", {...props...},
 {"visual_purpose": "explain", "design_level": 3, "engine": "remotion", "presentation_mode": "fullscreen",
  "reference_id": "satellite-briefing", "composition": "orbit track top-left, ground strip below, LOS arrow",
  "visual_depth": 2, "asset_requirements": ["assets/geo/jakarta_bay/s2_truecolor.png"],
  "animation_beats": {"pass": "a4_12:satellites", "measure": "a4_13:millimetres"},
  "scientific_source": "none: schematic", "necessity": "how a radar measures height change is invisible in footage"})
```

Câu phải trả lời (để trống = chưa thiết kế xong):
1. **Mục đích** (`visual_purpose`): locate / quantify / explain / compare / define / identify / emphasize / evidence / structure / transition.
2. **Khái niệm khoa học**, nguồn (`scientific_source`). Không có dữ liệu thật thì ghi rõ "schematic".
3. **Tham chiếu** (`reference_id`: style Lemo hoặc phim mẫu) và **cách trình bày** (`presentation_mode`).
4. **Bố cục** (`composition`), **biến thể** (`layout_variant`), **thứ bậc** (cái gì đọc trước), **chiều sâu** (`visual_depth` 0–3).
5. **Asset** cần có (`asset_requirements`, kiểm ở lint), **nhịp** (`animation_beats` gắn chữ trong lời), **engine**.
6. **Cần thiết** (`necessity`): graphic cho thấy điều gì mà lời và footage không cho thấy?

Hero và đồ họa giải thích: chọn một hướng ở mục 10 bên dưới (tối giản không phải mặc định), làm style frame tĩnh và chờ duyệt trước khi làm animation. Không mặc định chọn thẻ chữ, hình chữ nhật, icon hay wireframe. Thứ tự cân nhắc: footage đã đủ (không cần graphic) → bản đồ/ảnh vệ tinh/dữ liệu thật → sơ đồ cấu trúc → chữ. Chuyển động: một style + vài kỹ thuật trong `docs/TECHNIQUES.md` (`TECHNIQUE_REGISTRY.json`, code `src/lib/tkit.jsx`), gắn vào mốc thời gian từng chữ.

## 3. Kiểm tra cần thiết và mật độ (lint tự tính)

- Graphic nội dung: mềm **1,8–3,0/phút** (netflix-cold; style khác tự đặt `content_gfx_per_min`). **Không thêm graphic chỉ để đủ chỉ tiêu.**
- Identity (title, chapter, lower, stamp, end text) đếm riêng. Báo cả số lượng lẫn thời lượng trên màn hình.
- Thẻ chữ lặp lời dẫn (≥ 60% từ đã nói trong ±4 s): tối đa **15%** số graphic nội dung (`echo_cards_max`).

### Đồ họa che footage (người dùng chốt 10/12/2026, phim 22)

Ở Panama, footage bên dưới đồ họa đục vẫn cắt clip liên tục. Có chỗ còn cắt đúng lúc đồ họa đang mờ vào. Người xem thấy chuyển cảnh liên tục, gây khó chịu.

**Engine tự xử lý** (`edit.py` `full_windows` / `under_graphics` / `guard_cuts`, `resolve.overlay_coverage`):
- Engine đọc kênh alpha của file render mới nhất, khoảng 4 khung/giây. Đoạn nào ≥ 98% pixel đục là **cửa sổ đục**. Không còn dựa vào `full_kinds`.
- Kết quả cache trong `05_Renders/coverage.json`. Lần đầu quét có thể mất vài phút với ProRes nặng; các lần sau chỉ vài giây.
- Footage dưới cửa sổ đục bị **bỏ**, thay bằng plate:
  - đồ họa mờ vào trên clip trước đó;
  - clip sau bắt đầu khi đồ họa bắt đầu tắt;
  - không còn mẩu clip ngắn sát hai mép.
- **Không cắt clip trong lúc đồ họa vào hoặc ra** (`edit.cut_guard` = 0,6 s quanh fade), kể cả lower third và inset. Không dời được thì cảnh báo `cut collides ... - review`.
- Chưa có render thì engine ước đoán theo `full_kinds` cộng `presentation_mode: "fullscreen"`.

**Cần xem lại** (lint cảnh báo, `build` in dòng `covered:`, `status` ghi `covered X%`):
- một cửa sổ đục liên tục > 30 s;
- tổng đục > 40% phim.

Gặp một trong hai thì chặng 3a xem lại thiết kế: cắt ngắn sơ đồ, trả đoạn giữa về footage thật, hoặc dùng inset hay đồ họa bán trong suốt. Ghi chỗ cần xem vào `## Chờ người dùng`.

**[LỆNH] chặng 3a phải ghi ngân sách che:**
- mỗi đồ họa đục toàn khung nên ≤ 30 s, dài hơn thì quay về footage giữa chừng;
- tổng đục của phim ≤ 40%.

Đồ họa nhúng sẵn plate (frame đục, dùng khi cần khớp đúng clip) cũng tính là đục.

## 4. Hero (mức 3): thiết kế trước khi code

1. Chép `templates/code/HERO_SPEC.md` thành `04_Scripts_Code/heroes/Gnn.md`. Điền storyboard 3–5 khung, lớp, chuyển động, asset, độ chính xác khoa học.
2. Lint chặn `design_level: 3` khi chưa có file spec.
3. Code trong `src/custom/<Phim>.jsx`, đọc token từ `resolve('hero', p.v3)` (không hardcode màu, cỡ chữ, lề).
4. QA nhiều khung, so với spec. Ghi kết quả vào cuối file spec.

## 5. Không âm thầm thay thế (NEEDS_REVIEW)

| Thiếu gì | Engine làm gì |
|---|---|
| Biến thể không có trong registry | lint báo lỗi, render khung đỏ `UNKNOWN_VARIANT` (blocker) |
| Asset (ảnh vệ tinh, geojson, DEM) | khung `NEEDS ASSET` + `MISSING_ASSET` (blocker), không vẽ tay thay |
| Font hoặc glyph | `FONT_MISSING` (blocker), không dùng font dự phòng |
| Chữ không vừa ở cỡ tối thiểu | xuống dòng, ngắt từ, `FIT_OVERFLOW` (blocker), không bao giờ cắt chữ |
| Dữ liệu khoa học không đo thật | nhãn **SCIENTIFIC ILLUSTRATION** trên màn hình + `NEEDS_REVIEW` |
| Thang màu không lấy từ asset | không vẽ legend + `NEEDS_REVIEW` |

## 6. Dữ liệu mở (`tools/geo_assets.py`)

- Thư viện chung: `../04. Geo Assets - Thư viện dữ liệu mở/<bộ>/`, mỗi bộ có `meta.json` (nguồn, giấy phép, câu ghi công, ngày chụp, bbox).
- `osm` (ODbL), `dem` (Copernicus GLO-30), `s2` (Sentinel-2 L2A: một cảnh thật, có ngày chụp), rồi `use <bộ> <dự án>` để chép vào `public/assets/geo/`.
- Bản đồ có zoom: tải `s2 --width` gấp 3 khung (5760). Các ô Sentinel-2 cùng ngày được hòa trộn mềm ở vùng chồng lấn (mỗi ô hiệu chỉnh khí quyển riêng, ghép cứng sẽ lộ đường nối).
- Dòng nguồn luôn hiện trên màn hình (prop `source` = `attribution` trong meta).
- **Sentinel-2 là ảnh chụp bề mặt, không phải dữ liệu lún.** DEM là độ cao, không phải thay đổi độ cao.
- Tốc độ lún chỉ vẽ từ sản phẩm vận tốc InSAR thật (vd LiCSAR + LiCSBAS). Interferogram không phải bản đồ tốc độ lún.
- Không có dữ liệu InSAR thật thì graphic ghi "Scientific Illustration" hoặc "Schematic Visualization".

## 7. Font (`public/fonts/FONTS.json`, `tools/font_index.py`)

- Chỉ font giấy phép mở. Chỉ mục được đọc từ chính file font: weight, giấy phép, độ phủ chữ Việt.
- Mỗi phim 2–3 họ. Tiêu đề/nhấn mạnh dùng weight 600–900. Jost Light không còn là mặc định cho bố cục V3.
- Style V3 thêm slot `display` (tiêu đề) và `text` (chữ thân). Phim tiếng Việt cần font có chữ Việt (Bebas Neue → `fonts_vi.display` Anton).
- Futura (Futuris Bold) là font thương mại. Bản thay miễn phí gần nhất: League Spartan (đậm, hình học, có chữ Việt) hoặc Jost.

## 8. QA hình (`tools/gfx_qa.py`, `qa_frames.mjs`)

- Mỗi graphic: khung 0/25/50/75/~100% + khung nhiều chữ nhất (`peak`) → `sheet`. Kèm proxy xem cả chuyển động → `proxy`.
- `check`:
  - blocker từ probe trong trình duyệt: `TEXT_CLIPPED`, `FIT_OVERFLOW`, `FONT_MISSING`, `MISSING_ASSET`, `UNKNOWN_VARIANT`;
  - cảnh báo: `SAFE_AREA`, cạnh cứng ở mép khung.
- **Render chạy được không có nghĩa là PASS.** Phần nào chưa xem được (khớp lời, độ chính xác khoa học, so với tham chiếu) ghi `NOT_VERIFIED`.
- Phần trang trí cố ý tràn mép (số khổng lồ) đánh dấu `data-bleed`.

## 9. Engine

Remotion là chính. HyperFrames chỉ là thử nghiệm (`docs/archive/GFX_V3_REPORT.md` có kết quả đo). Không ép dùng HyperFrames khi Remotion tốt hơn.

- Adapter: `python -m docpipe.gfx_engines render <job.json>` (một GraphicsJob cho cả hai engine, không ghi đè file, tự verify codec/alpha/số khung).
- HyperFrames không có probe chữ: lấy khung QA từ MOV bằng `gfx_engines frames <mov> <dir> <id> <kind> --like <frames.json của bản Remotion>`, rồi xem bằng mắt.
- Pilot Jakarta: Remotion nhanh hơn 1,5–1,9 lần; HyperFrames ít RAM hơn ~20% với hero SVG. Import Premiere cho MOV HyperFrames chưa kiểm.
- Ảnh trong SVG `<image>`/`<pattern>` phải qua `useImagesReady` (hoặc `<Img>` của Remotion khi ở ngoài SVG). Bằng chứng: T002, 513/528 khung khác, khung 3 mất nền.

## 10. Định hướng thiết kế (gộp từ GFX_DIRECTIONS.md, 08/12/2026)

Đây là thư viện **định hướng**, không phải 12 renderer hay 12 bộ template. Với mỗi phim và mỗi hero, Claude chọn một hướng theo nội dung, rồi thiết kế riêng bằng component, token và asset có sẵn.

**Tối giản (minimal) không còn là mặc định** cho hero và đồ họa giải thích. Nó chỉ dùng cho phụ đề, lower third, title và các thành phần nhận diện.

### Quy trình cho hero

Visual Research → Asset Selection → Art Direction → Style Frame → **Duyệt** → Animation → Render → QA

- **Visual Research**: tư liệu thật của chủ đề (ảnh Commons, footage, ảnh vệ tinh) và phim tham chiếu.
- **Asset Selection**: ảnh, texture, dữ liệu có nguồn và giấy phép. Ghi nguồn trên màn hình khi dùng ảnh thật.
- **Art Direction**:
  - chọn hướng (bảng dưới);
  - viết bảng màu, chất liệu, ánh sáng, bố cục, thứ bậc chữ.
- **Style Frame**: 1 khung tĩnh 1920×1080 ở trạng thái đầy đủ nhất. Chưa làm animation trước khi khung được duyệt.

### Ưu tiên chung

- Chữ đậm, dễ đọc.
- Bố cục điện ảnh.
- Hình khối chi tiết.
- Texture và chất liệu thật.
- Chiều sâu không gian.
- Tư liệu thật.
- Chuyển động giải thích cơ chế.
- Thứ bậc thị giác rõ.

Không mặc định dùng: hình chữ nhật phẳng, hình tròn, wireframe, gradient đơn giản, nền tối.

### Các hướng

| Hướng | Dùng khi | Chất liệu / chiều sâu | Chữ | Engine |
|---|---|---|---|---|
| cinematic-scientific-cutaway | cơ chế bên dưới bề mặt (đất, nước, công trình) | mặt cắt có texture, ánh sáng xiên, sương, lớp tiền/trung/hậu cảnh | nhãn lớn, ít | Remotion (SVG + filter, ảnh texture) |
| textured-scientific-illustration | giải thích khái niệm cần ấm, gần sách khoa học | giấy, mực, nét khắc, màu nước | serif biên tập + nhãn tay | Remotion |
| realistic-isometric-diorama | công trình, khu dân cư, quy mô và quan hệ không gian | khối 3D, vật liệu PBR, bóng đổ mềm | nhãn nổi trên mô hình | Three.js (HyperFrames hoặc Remotion) |
| editorial-collage-motion | lịch sử, con người, chính sách | ảnh cắt, giấy rách, lớp chồng | tít báo lớn | Remotion |
| cinematic-geospatial | vị trí, quy mô, thay đổi theo thời gian | ảnh vệ tinh thật, DEM, khí quyển, camera bay | nhãn địa danh | Remotion (`map` family + `geo_assets.py`) |
| photorealistic-scientific-cgi | khi cần ảnh như thật mà không có footage | render 3D, đổ bóng thật | tối thiểu | Blender (chưa cài), Three.js path-tracing |
| archival-mixed-media | quá khứ, tư liệu, bản đồ cổ | scan, hạt phim, giấy cũ, chú thích tay | máy đánh chữ / serif | Remotion |
| scientific-atlas-illustration | so sánh nhiều nơi, bản đồ chuyên đề | bản in atlas, bóng địa hình, chú giải đầy đủ | serif atlas | Remotion |
| engineering-exploded-view | cấu tạo một công trình, máy móc | khối tách lớp, vật liệu kỹ thuật, kích thước | kỹ thuật, có callout | Three.js / Remotion |
| microscopic-visualization | hạt, lỗ rỗng, tinh thể | độ sâu trường ảnh, hạt có thể tích, ánh sáng xuyên | nhãn nhỏ, rõ | Three.js / Remotion |
| footage-integrated-motion | gắn nhãn, đo, theo vết lên footage thật | tracking, mask, đường dẫn | nhãn gọn | Remotion |
| rich-editorial-infographics | số liệu, so sánh, thứ tự | biểu đồ có chất liệu, ảnh, icon chi tiết | tít đậm, số lớn | Remotion |

### Ngôn ngữ hình hỗn hợp (người dùng duyệt 07/12/2026, mẫu Jakarta G06)

Mỗi phim chọn 3 hướng và xếp vai, không chọn một style duy nhất:

| Vai | Mẫu Jakarta | Dùng cho |
|---|---|---|
| Primary | B · cinematic-scientific-cutaway (2.5D) | phần lớn đồ họa: mặt cắt địa chất/đô thị, giải thích cơ chế |
| Secondary | A · textured-scientific-illustration (biên tập) | panel giải thích, khung tóm lược, explainer kiểu chương |
| Hero | C · realistic-isometric-diorama (3D) | hero, khoảnh khắc reveal, chuyển cảnh mạnh, toàn cảnh cao cấp |

- **Một shot = một style chính.** Không trộn ngẫu nhiên trong cùng frame. Chuyển style bằng chuyển cảnh có chủ đích:
  - camera 3D xoay về mặt cắt chính diện, khớp hình học, rồi hòa sang 2.5D;
  - tờ giấy biên tập trượt vào để tóm lược.
- **Thứ tự kể mặc định:** C hoặc B mở ý → B giải thích → A chốt hoặc tóm lược (nếu thời lượng cho phép, ≥ 3 s).
- **Bộ chung cả phim** (`gkit.jsx`), chỉ đổi chế độ sáng/tối theo nền:
  - chữ: League Spartan cho kicker, tít, nhãn; Inter cho callout, ghi chú;
  - bảng màu: accent (độ cao, ý chính, số), đường mực nước, chữ, nền nhãn;
  - nhãn có nền, leader có chấm neo, badge số;
  - dòng nguồn và disclaimer: một dòng, góc dưới trái, trong title-safe.
- Đoạn 3D render bằng HyperFrames/Three.js không có chữ. Nhãn do Remotion vẽ theo `anchors.json` (cùng module camera), nên dùng đúng bộ nhãn chung.
- Style thay đổi chất liệu, ánh sáng, chiều sâu và bố cục; không đổi bộ chung.

### Luật khoa học (giữ nguyên)

- Không tự tạo số liệu (cao độ, tốc độ lún...).
- Sơ đồ không có số đo thì ghi "Schematic · not to scale" hoặc "Scientific illustration".
- Thiếu công cụ hay tài nguyên thì ghi rõ giới hạn. Không quay về sơ đồ mặc định.
