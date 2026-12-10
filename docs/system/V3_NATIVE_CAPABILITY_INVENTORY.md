# V3 Native: kiểm kê năng lực hiện tại (09/12/2026)

Kiểm kê chỉ đọc. Không sửa code, không render, không commit.

**Nguồn số liệu:**
- registry: `families/registry.json`, `SKILL_REGISTRY.json`, `TOOL_REGISTRY.json`, `TECHNIQUE_REGISTRY.json`, `FONTS.json` (2 bản), `ASSET_REGISTRY.json`;
- `git`;
- danh sách file và `overlays.json` của các phim;
- `docs/system/SYSTEM_STATUS.md` và `SKILL_TOOL_INVENTORY.md` (07/12);
- output thử nghiệm T005–T009 trong `_bridge\tests\`.

Số đếm bằng script. Mục nào không đo được ghi `NOT_MEASURED`.

**Thang trạng thái dùng trong báo cáo:**

| Trạng thái | Nghĩa |
|---|---|
| **PRODUCTION VERIFIED** | đã dùng để làm timeline, đồ họa hoặc âm thanh của một phim thật mà người dùng đã dựng (phim 10–20) |
| **READY** | có code, đã chạy thật trong một phim hoặc bài test (có MOV, PNG, XML), nhưng chưa có nghiệm thu sản xuất |
| **EXPERIMENTAL** | có code một phần, hoặc chỉ chạy trong bench thử |
| **REFERENCE ONLY** | chỉ là tài liệu hoặc ảnh tham khảo |
| **NOT IMPLEMENTED** | chưa có code |
| **LEGACY** | còn trong máy hoặc trong phim cũ, flow mới không dùng |
| **BROKEN** | có nhưng không chạy được |

---

## Executive Summary

| Nhóm | Tổng | Trạng thái thực tế |
|---|---|---|
| Skill liên quan pipeline (không đếm bản sao) | **16** | 3 skill engine dùng mỗi phim; 8 gfx-* lồng trong router (4 READY, 3 EXPERIMENTAL, 1 NOT_IMPLEMENTED); 5 skill Remotion/HyperFrames bên ngoài đã cài |
| Graphics skill | **10** | router `documentary-graphics`, 8 gfx-*, `doc-gfx-styles` |
| Film Style | **4** | `netflix-cold` (mặc định), `warm-vintage`, `clean-explainer`, `noir-crime`, cộng `_template.json` (không tính). Chỉ netflix-cold có phim dùng (18, 19, 21; phim 10–17 dùng mặc định); Jakarta dùng `style.json` riêng |
| Graphics Style (hướng thiết kế, `DO_HOA_V3.md` §10) | **12** | 4 có component dùng chung, 2 có custom composition, 6 chỉ có hướng dẫn |
| Reference style (Lemo) | **15** | REFERENCE ONLY (`~/.docpipe/lemo-styles`, không có trong repo) |
| Graphics engine | **2** | Remotion 4.0.542 (chính, PRODUCTION VERIFIED); HyperFrames 0.10.17 (phụ, EXPERIMENTAL) |
| Supporting technology | **9** | three.js, GSAP, SVG/CSS trong Chromium, rasterio/GDAL, `geo_assets.py`, OpenCV, ffmpeg, Pillow, fonttools. Chưa cài: d3, maplibre, turf, Blender, ImageMagick, GDAL CLI |
| Graphics family V3 | **7** | 4 nhóm A (nhận diện): title, end, chapter, lower; 3 nhóm B (thích ứng): words, list, map |
| Component dùng chung | **92** | 39 layout + 7 router family + 10 helper family + 36 thành phần kit (`lib/`) |
| Layout variant | **39** | 34 có từ trước; 5 thêm ở T005–T009 (EXPERIMENTAL) |
| Motion technique | **32** | 20 trong `TECHNIQUE_REGISTRY.json` (13 có code, 2 một phần, 5 chưa làm); 5 kiểu chữ hiện; 7 kỹ thuật mới từ T005–T009 (chưa ghi vào registry) |
| Font family | **138** | 20 OFL trong thư viện chung (15 có tiếng Việt), 113 UVN/SVN ở `~/.docpipe` (giấy phép không rõ, bị chặn), 5 trong thư mục font cũ |
| Font file | **251** | 30 + 215 + 6 |
| Shared graphics asset | **26 file** | 9 asset có registry (texture, cutout thực vật); 17 file geo cho 2 vùng (Jakarta Bay, Sri Lanka) |
| Automation capability | **13** | 6 chỉ script, 2 script + AI, 4 AI, 1 người duyệt (xem §10) |

**Kết luận ngắn:**
- Khung sản xuất đã chạy thật qua các phim 10–20: giọng, timeline, b-roll, nhạc, mix, Premiere XML, Remotion overlay.
- Đồ họa V3: family nhận diện (title, chapter, lower, stat, end) đã render trong phim 21 Strokkur.
- Các layout số liệu mới và kiểu đồ họa ghép vào footage (T005–T009) mới ở mức bench thử. Người dùng đã duyệt hướng, chưa dùng trong phim nào.
- Phần mạnh nhất chưa khai thác là bộ kỹ thuật sẵn có: `tkit`, `mkit`, `texkit`, map family, `geo_assets`, tracking qua props. Ít phim dùng chúng, vì đồ họa phim cũ vẫn viết tay riêng từng phim.

---

## 1. System version

**Engine:** `ENGINE = 06. Kịch bản & Công cụ Code - Scripts & Engine\03. Doc Pipeline - Quy trình Phim tài liệu`.

| Hạng mục | Giá trị |
|---|---|
| Branch đang checkout | `main` @ `1bce2cb` (= `origin/main`) |
| Nhánh V3 | `v3-native` @ `e4ac6b4`: hơn main 10 commit (Muse fallback, V3-rc1, Muse pipeline, V3-rc2, V3 Native, Film Intake, Image readiness, BGM path, Project lookup, New project) |
| Đã có trên GitHub | `main`, `v3-rc1` (`60245b4`), `update-2026-12-06` |
| Chưa lên GitHub | `v3-rc2`, `v3-native` (tức toàn bộ V3 Native và Film Intake) |
| Working tree so với `main` | 38 M, 2 D (`src/Film.jsx`, `src/Overlays.jsx` đã bỏ ở V3), 54 untracked |

**Working tree so với `v3-native`** (so từng file, bỏ khác biệt CRLF):
- 187/194 file giống hệt nhánh `v3-native`.
- 7 file khác nhánh, là thay đổi T005–T009 chưa commit: `families/kit.jsx`, `list.jsx`, `map.jsx`, `words.jsx`, `registry.json`, `public/fonts/FONTS.json`, `OFL.txt`.
- 2 file mới chưa có trong nhánh: `Alegreya-wght.ttf`, `Fraunces-SOFT-WONK-opsz-wght.ttf`.

| Thành phần | Repo (`v3-native`) | Chỉ trên máy này |
|---|---|---|
| Code engine, docs, styles, templates, 11 skill engine | có | — |
| Thay đổi T005–T009 (5 layout mới, sửa clip dấu ở `kit.jsx`) | **chưa commit** | working tree |
| Skill đã cài `~/.claude/skills` (17) | 11 skill engine giống hệt repo (so hash SKILL.md) | 6 skill bên ngoài (hyperframes ×2, remotion ×3, vox-director) |
| Lemo STYLE.md (15 style) | không (giấy phép NC) | `~/.docpipe/lemo-styles` |
| Font UVN/SVN (113 họ) | không | `~/.docpipe/public/fonts` |
| Khóa API, cookie Muse, MCP Muse đã vá | không | `~/.docpipe` |
| `node_modules` Remotion | không | junction tới `01. Bí mật Rừng Amazon\motion_v\remotion\node_modules` |
| `templates/hyperframes/node_modules` (hyperframes, three, gsap) | không | máy này |
| Thư viện geo (2 vùng), GFX Asset Library (9 asset) | không | `06...\04. Geo Assets`, `03...\05. Thư viện Asset đồ họa` |
| Bench và script thử T005–T009 (OpenCV tracking, composite) | không | `_bridge\tests\T005`, `T008` |

**Chưa đồng bộ sang máy khác:**
- toàn bộ `v3-native` và các thay đổi chưa commit;
- Lemo;
- font UVN;
- thư viện geo và asset;
- `node_modules`;
- cấu hình MCP Muse.

Máy mới clone `main` hiện chỉ có engine trước V3.

---

## 2. Skill inventory

Không đếm trùng bản repo với bản cài: 11 skill engine giống hệt nhau (so hash). Skill hệ thống của app (dataviz, docx, pdf, …) không tính.

| Nhóm | Skill | Đường dẫn | Chức năng | Trạng thái | Chặng | Khi Claude đọc | Dùng thật | SKILL.md |
|---|---|---|---|---|---|---|---|---|
| Production | doc-pipeline | repo `claude/skills/doc-pipeline` = cài | quy trình 5 chặng, luật token, lệnh doc.py | PRODUCTION VERIFIED | 0–4 | mọi việc phim, "doc.py", "phim N" | phim 10–21 | 16 KB |
| Graphics | documentary-graphics (router) | repo = cài (+ `SKILL_REGISTRY.json`, `TOOL_REGISTRY.json`) | chọn 1 skill chính + ≤2 phụ, luật thiết kế và QA | READY | 0 (intake), 3 | lập kế hoạch hoặc làm đồ họa | Strokkur, Yellowstone test, intake Sri Lanka | 12 KB (thư mục 44 KB) |
| Graphics | gfx-cinematic-cutaway | `documentary-graphics/skills/…` | mặt cắt, cái bên dưới bề mặt | READY | 3 | khi router chọn | Jakarta G06 v3, Strokkur cutaway | 3 KB |
| Graphics | gfx-geospatial | như trên | bản đồ, địa hình, vệ tinh | READY | 3 | như trên | Jakarta (map ×5), T008 C1 | 3 KB |
| Graphics | gfx-rich-editorial | như trên | trang biên tập, so sánh, số | READY | 3 | như trên | Yellowstone (phụ), T005–T009 | 2 KB |
| Graphics | gfx-scientific-mechanism | như trên | cơ chế, dòng chảy, chuỗi nhân quả | READY | 3 | như trên | Strokkur, Yellowstone (chính) | 3 KB |
| Graphics | gfx-projection-diorama | như trên | mô hình 3D có dữ liệu chiếu | EXPERIMENTAL | 3 | như trên | Jakarta G06 v2 (three.js) | 2 KB |
| Graphics | gfx-macro-micro | như trên | đổi thang đo | EXPERIMENTAL | 3 | như trên | zoom liên tục G06 v3; kính phóng ở T006 | 2 KB |
| Graphics | gfx-scientific-atlas | như trên | bản vẽ kiểu atlas, mẫu vật | EXPERIMENTAL | 3 | như trên | chỉ có chất liệu giấy/mực | 2 KB |
| Graphics | gfx-archival-investigation | như trên | tư liệu, bằng chứng | NOT_IMPLEMENTED | 3 | như trên | không | 2 KB |
| Graphics | doc-gfx-styles | repo = cài | 15 style Lemo tham khảo, tải font theo tên | READY (tham khảo) | 0, 3 | "phong cách đồ họa", tên style, "dùng font X" | intake Sri Lanka (references), `fonts get` T005 | 8 KB |
| Motion Design | remotion-best-practices | cài, ngoài repo (remotion-dev/skills, ghim) | kiến thức Remotion chính thức | READY | 3 | khi viết code Remotion | NOT_MEASURED | 4 KB (thư mục 446 KB) |
| Motion Design | remotion-render | như trên | xuất video, still | READY | 3 | khi render | NOT_MEASURED | 2 KB |
| Motion Design | remotion-maps | như trên | bản đồ động | READY | 3 | khi làm map | NOT_MEASURED | 1 KB (104 KB) |
| Motion Design | hyperframes | cài, ngoài repo (v0.10.17, ghim) | HTML thành video, alpha, three.js | EXPERIMENTAL | 3 (hero C) | khi dùng HyperFrames | Jakarta G06 v2 | 7 KB (1,2 MB) |
| Motion Design | hyperframes-cli | như trên | CLI HyperFrames | EXPERIMENTAL | 3 | như trên | Jakarta G06 v2 | 8 KB |

Các nhóm còn lại:
- **Audio, Editing, Research, QA, Agent Coordination:** không có skill riêng.
  - Phần âm thanh, dựng, nghiên cứu và QA nằm trong `doc-pipeline` cùng các lệnh `doc.py`.
  - Phần điều phối agent nằm ở `AGENT_BRIDGE.md` và `_bridge\scripts\`: đây là quy trình, không phải skill.
- **Ngoài pipeline:** `vox-director` đã cài (21 KB SKILL.md, thư mục 30 MB), không dùng cho doc.py.

---

## 3. Film Style inventory (4)

`styles/*.json`. Style của **phim** gồm màu, nhịp, âm thanh. Đồ họa do Art Direction quyết định.

| Style | Color grading (`render.grade`) | Pacing (`edit`) | Music | Sound design | Transition | Cảm xúc | Thể loại | Phim đã dùng |
|---|---|---|---|---|---|---|---|---|
| **netflix-cold** (mặc định) | contrast 0,2, lift 3, cool 0,03, sat 0,9, vignette 0,22 | shot 3,6 s (2,5–5), fade 0,45 | orchestral/ambient tối, cello, piano xa, 60–80 bpm; phủ 85%, dưới giọng 15 dB | nền rất nhỏ, whoosh/click nhẹ theo đồ họa | fade 0,45 s, act card 5,5 s | lạnh, nghiêm, tò mò | thiên nhiên, khoa học, xã hội | 18, 19, 21 (khai báo); 10–17 (mặc định) |
| **warm-vintage** | contrast 0,14, lift 9, warm 0,045, sat 0,82, vignette 0,3 | 4,4 s (3–6), fade 0,6 | solo piano, tứ tấu dây, 55–75 bpm; phủ 80%, −16 dB | máy chiếu, gió, phố cũ | fade 0,6 s, Ken Burns chậm | ấm, hoài niệm | lịch sử, văn hóa | chưa phim nào (đề xuất cho Sri Lanka, bench T005 AD-A) |
| **clean-explainer** | contrast 0,24, sat 1,08, vignette 0,08 | 2,9 s (2–4), fade 0,3 | electronic/indie nhẹ, 95–115 bpm; phủ 90%, −14 dB | pop/click/whoosh rõ | cắt nhanh, chữ hiện nhanh | lạc quan, rõ | explainer, giáo dục | chưa phim nào |
| **noir-crime** | contrast 0,34, sat 0,45, vignette 0,34, letterbox 2.39 | 4,2 s (2,8–6), fade 0,5 | dark ambient drone, 50–70 bpm; phủ 70%, −17 dB | đồng hồ, máy chữ, mưa nhỏ | chậm, nhiều khoảng lặng | căng, lạnh | true crime, điều tra | chưa phim nào |

**Tổng thực tế: 4 Film Style.**
- `_template.json` là mẫu, không tính.
- Jakarta (phim 20) dùng `style.json` riêng, không phải preset.
- 3 preset ngoài mặc định chưa được phim thật nào chạy: chúng có cấu hình, nhưng chưa có bằng chứng sản xuất.

---

## 4. Graphics style inventory

### 4a. Hướng thiết kế (`DO_HOA_V3.md` §10): 12

| Hướng | Mức triển khai | Căn cứ |
|---|---|---|
| cinematic-geospatial | **Component dùng chung** | `map` family (6 layout), `geo_assets.py`; Jakarta map ×5; T008 C1 |
| rich-editorial-infographics | **Component dùng chung** | `words`, `list` (18 layout); T005–T009 |
| footage-integrated-motion | **Component dùng chung** (EXPERIMENTAL) | `map/footage-integrated`, `words/tracked-annotation`, `words/env-measure` + prop `track` (T008/T009) |
| textured-scientific-illustration | **Component dùng chung một phần** | `texkit` (PaperDefs, Grain); Yellowstone B01 (custom) |
| cinematic-scientific-cutaway | **Custom composition** | Jakarta `G06Cutaway.jsx`, `G06Mixed.jsx`; Strokkur `cutaway`, `domecut` |
| realistic-isometric-diorama | **Custom composition** (EXPERIMENTAL) | Jakarta G06 v2 (HyperFrames + three.js) |
| editorial-collage-motion | Chỉ hướng dẫn | — |
| photorealistic-scientific-cgi | Chỉ hướng dẫn (không có Blender) | — |
| archival-mixed-media | Chỉ hướng dẫn | gfx-archival NOT_IMPLEMENTED |
| scientific-atlas-illustration | Chỉ hướng dẫn (có vật liệu giấy) | — |
| engineering-exploded-view | Chỉ hướng dẫn | kỹ thuật `exploded-assembly` chưa làm |
| microscopic-visualization | Chỉ hướng dẫn | — |

Tổng 12 hướng theo mức triển khai:
- **Component dùng chung: 4** (geospatial, rich-editorial, footage-integrated; textured một phần).
- **Custom composition: 2** (cutaway, diorama).
- **Chỉ hướng dẫn: 6.**

Cơ chế khoa học (`mkit`: FlowPath, Beads, WaterTable, Strata; Strokkur `rift`) không phải một hướng riêng trong §10. Nó đi theo skill gfx-scientific-mechanism và hướng cutaway.

### 4b. Các tầng khác (không đếm chồng lên 12 hướng)

| Tầng | Số | Ghi chú |
|---|---|---|
| Graphics skill (gfx-*) | 8 | 4 READY, 3 EXPERIMENTAL, 1 NOT_IMPLEMENTED (`SKILL_REGISTRY.json`) |
| Bộ token thiết kế theo Film Style (`gfx.design`) | 4 | type slot, motion style, background, depth cho từng preset |
| Lemo reference | 15 | archive-lighttable, briefing-board, dark-documentary, data-physical, dataviz, engraving, hardcore-info, iso-infographic, kino-montage, lidar-survey, map-explainer, newsreel, satellite-briefing, transit-map, visual-investigation. **REFERENCE ONLY**, không phải năng lực |
| Ngôn ngữ hình hỗn hợp A/B/C | 1 quy tắc | mẫu Jakarta G06, người dùng duyệt 07/12 |
| Art Direction mẫu | 1 | `docs/examples/ART_DIRECTION_SRI_LANKA.md`: ví dụ, không phải preset |

### 4c. Hướng phát triển từ T005–T009 (EXPERIMENTAL, chỉ trong bench)

Người dùng đã duyệt hướng, chưa nghiệm thu chất lượng cuối, chưa có phim nào dùng.

| Hướng | Layout / kỹ thuật | Output |
|---|---|---|
| Stat có thước đo hình ảnh (isotype) | `words/data-reveal` + `isotype` (khối 10×10, chấm lẻ hình quạt) | S1 v2, composite v2 |
| Environmental / Visual Measurement | `words/elevation-ruler`, `words/env-measure` | S2 v3, C3 v2 |
| So sánh diện tích tỷ lệ + kính phóng | `words/area-compare` | S3 v2 |
| Geographic footprint (ký hiệu tỷ lệ trên DEM thật) | `map/geographic-footprint` | C1 v2 |
| So sánh thời lượng bằng vạch | `list/duration-ticks` | C2 v2 |
| Footage-integrated / tracking / perspective | prop `track` (keyframe từ OpenCV, script ngoài engine), hiệu chuẩn phối cảnh theo vật thật | S1, S3, C2, C3 composite |
| Scientific Process | **chưa làm** (ưu tiên 3) | — |

---

## 5. Graphics engines và công nghệ

| Công nghệ | Phiên bản | Đường dẫn | Vai trò | Tích hợp | Alpha | Test thật | Hạn chế |
|---|---|---|---|---|---|---|---|
| **Remotion** | 4.0.542, React 18.3.1 | `templates/remotion` (node_modules dùng chung qua junction) | **Engine chính** | `render_ov.mjs` (concurrency 6), `qa_frames.mjs`, `doc.py gfx`, `runjob` | ProRes 4444 yuva444p12le | phim 10–21 (hàng trăm MOV), T005–T009 | không có 3D thật; feTurbulence nặng; ảnh SVG phải qua `useImagesReady` |
| **HyperFrames** | 0.10.17 (ghim) | `templates/hyperframes` | **Engine phụ** (hero 3D) | `gfx_engines.py`, PNG sequence được comp Remotion hiển thị | PNG seq / MOV alpha | Jakarta G06 v2 | chậm 1,5–1,9× so với Remotion; nhập MOV vào Premiere NOT_VERIFIED; không probe chữ |
| three.js | 0.187.0 | `templates/hyperframes/node_modules` | supporting (3D trong HF) | anchors.mjs / cam.mjs (Jakarta) | qua HF | G06 v2 | không chữ trong 3D; cần GPU |
| GSAP | 3.14.2 | như trên | supporting | — | — | **chưa dùng** | INSTALLED_NOT_USED |
| SVG / CSS (Chromium) | trong Remotion | — | supporting (cách vẽ chính) | mọi family | có | mọi graphic | CSS 3D chỉ là giả 3D |
| rasterio (GDAL 3.9.3 bên trong) | 1.4.3 | Python | supporting | `tools/geo_assets.py` (DEM, hillshade, Sentinel-2, OSM) | — | jakarta_bay, sri_lanka (T008) | không có GDAL CLI |
| OpenCV | 5.0.0 | Python | supporting (tracking) | **chỉ script trong `_bridge\tests\T008`**; engine nhận keyframe qua prop `track` | — | T008/T009 (S1, S3, C2, C3) | chưa có lệnh doc.py; tracking chạy tay |
| ffmpeg | 9.0 full | PATH | supporting (proxy, composite, QA, mix) | `doc.py` nhiều chặng | — | mọi phim | luật: không render bản cuối |
| Pillow / fonttools | 12.3.0 / 4.55.3 | Python | supporting (contact sheet, font index) | `mini_sheets.py`, `font_index.py` | — | có | — |

- **Canvas:** không dùng riêng.
- **Chưa cài:** d3, maplibre, turf, Blender, ImageMagick, GDAL CLI.
- **Ngoài graphics engine:** Premiere và Resolve là NLE, không phải graphics engine.

---

## 6. Graphics families và components

### 6a. Family V3 dùng chung (`templates/remotion/src/families`, 7 family / 39 layout)

| Family | Nhóm | Layout (có trong code) | Số |
|---|---|---|---|
| title | A nhận diện | cinematic, geographic, editorial | 3 |
| end | A | epigraph, credit | 2 |
| chapter | A | minimal, cinematic-editorial, geographic, layered, scientific | 5 |
| lower | A | minimal, editorial, geographic, scientific-label, stamp | 5 |
| words | B thích ứng | keyword-reveal, data-reveal*, **elevation-ruler**, **area-compare**, **env-measure**, tracked-annotation, conceptual-comparison, visual-definition, quote, definition | 10 |
| list | B | standard, comparison, timeline, process, causal-flow, hierarchical, bars, **duration-ticks** | 8 |
| map | B | satellite-zoom, terrain, geographic-vector, scientific-data, footage-integrated, **geographic-footprint** | 6 |

- **In đậm:** thêm ở T005–T009. `data-reveal*` được nâng cấp (isotype, scope, label, track) và vẫn tương thích ngược.
- **Ánh xạ nhóm yêu cầu:**

| Nhóm yêu cầu | Layout tương ứng |
|---|---|
| Stat | `words/data-reveal` |
| Data Visualization | `list/bars`, `words/area-compare`, `list/duration-ticks` |
| Comparison | `list/comparison`, `words/conceptual-comparison` |
| Timeline | `list/timeline` |
| Process | `list/process`, `list/causal-flow` |
| Quote | `words/quote` |
| Definition | `words/definition`, `words/visual-definition` |
| Map | `map/*` |

- **Không có family riêng cho:**
  - Scientific Mechanism: dùng `mkit` + custom.
  - Cutaway: custom.
  - Hero Graphics: Custom Hero mức 3, viết theo `HERO_SPEC` trong `src/custom/` của từng phim.

### 6b. Component dùng chung: 92

| Loại | Số | Tên |
|---|---|---|
| Layout component | 39 | như bảng trên |
| Router family | 7 | TITLE, END, CHAPTER, LOWER, WORDS, LIST, MAP |
| Helper family | 10 | `kit.jsx`: Txt, In, Env, Line, Backdrop, Missing; `map.jsx`: Source, Badge, Target; `list.jsx`: Head |
| Kit `lib/` | 36 | `gkit` 8 (Kicker, Headline, Label, Leader, Badge, CalloutText, DataNumber, Note); `tkit` 5 (Spotlight, IgniteLine, Dimension, ScanFront, TDefs); `texkit` 3 (CinematicDefs, PaperDefs, Grain); `mkit` 6 (FlowPath, Beads, WaterTable, Strata, StudyGrid, ColorKey); `FitLines` 1; `core` 13 (Env, Rise, Kicker, Rule*, Scrim*, Grain: thế hệ trước, kit.jsx vẫn import `k`, `useT`, `Grain`) |

Hạ tầng không phải component:
- `resolve.js`: Style Resolver;
- `qa.js`: probe;
- `fit.js`;
- `imgready.js`.

### 6c. Component riêng của phim

| Phim | Component | Ghi chú |
|---|---|---|
| 20 Jakarta | `G06Cutaway.jsx`, `G06Mixed.jsx`, `JakartaV3.jsx`, `StyleFramesG06.jsx`, `KitTest.jsx`, cộng bản sao `gkit` / `tkit` | hero G06 (cutaway 2.5D, diorama 3D), 65 MOV |
| 21 Strokkur | `StrokkurV3.jsx` (rift, cutaway, domecut) | 11 overlay: title, chapter ×3, lower, stat ×2, end đi qua family; 3 custom; 12 MOV |
| Yellowstone (test) | `BankV2.jsx` | B01 (đang chờ duyệt bản .v4) |
| 10–19 | `Film.jsx`, `Overlays.jsx` mỗi phim, cộng các hero riêng (`Pagpag.jsx`, `Cold.jsx`, `Ocean.jsx`, `IntroMotion.jsx`) | **LEGACY**: trước V3, mỗi phim một bản |
| Jakarta, Strokkur, Yellowstone, Runtime test | bản sao `Oymyakon.jsx`, `Pagpag.jsx` | LEGACY chép theo template cũ |

---

## 7. Motion techniques: 32

| Nhóm | Kỹ thuật | Implementation |
|---|---|---|
| Typography | rise, wipe, snap, type, draw (`kit.jsx` In; chọn theo `motion.style` của style) | **có code**. `draw` được sửa clip dấu ở T007 |
| Camera (2D/2.5D) | continuous-zoom (`tkit` camAt), parallax (`tkit` cssT/svgT/w2s) | có code |
| Camera (3D) | camera-orbit (Jakarta `anim/G06/C_seg/cam.mjs`) | có code, chỉ ở phim Jakarta |
| Reveal / focus | layer-reveal (ScanFront), focus-context (Spotlight), ignite-line, dimension-on-object, world-labels (w2s; three Vector3.project) | có code |
| Scientific | animated-cutaway, projection-level (G06Cutaway), editorial-type (gkit) | có code (custom Jakarta + gkit) |
| Transition | footage-to-graphic, object-transition (G06 v3) | có code (custom Jakarta); crossfade footage sang bản đồ ở T008 C1 |
| Data | data-driven | **một phần** (family đơn giản; hero tự viết) |
| Scale | macro-micro | **một phần**: zoom có; kính phóng inset đã có trong `area-compare` (T006) |
| Chưa làm | color-coded-mechanism, exploded-assembly, evidence-composition, before-after, flow-field | **chỉ mô tả** trong `TECHNIQUE_REGISTRY.json` |
| Mới T005–T009 (chưa có trong registry) | isotype fill khớp số đếm; vị trí đúng thang trên thước cao (ruler climb); lồng diện tích tỷ lệ; ký hiệu tỷ lệ trên bản đồ thật; quét vạch thời lượng; tracking footage qua prop `track`; đặt trên mặt phẳng phối cảnh hiệu chuẩn (affine) | **có code trong family** (EXPERIMENTAL). Tracking và hiệu chuẩn tính bằng script ngoài engine |

**Phân theo chiều:**
- 2D: phần lớn kỹ thuật.
- 2.5D: cutaway, parallax, mặt phẳng phối cảnh.
- 3D: chỉ camera-orbit / diorama qua HyperFrames + three.js (một phim).

---

## 8. Typography library

| Kho | Họ font | File | Tiếng Việt | Giấy phép | Trạng thái |
|---|---|---|---|---|---|
| `templates/remotion/public/fonts` (thư viện chung; `fonts get` tải vào đây) | 20 | 30 | 15 có / 5 không (Archivo Black, Bebas Neue, Cinzel, Jost, Outfit) | 20 OFL-1.1 (đã xác minh trong file) | dùng được; 2 file mới (Alegreya, Fraunces) chưa commit |
| `~/.docpipe/public/fonts` (registry thứ hai) | 113 (UVN / SVN) | 215 | 113 có | `unknown` | **bị chặn** bởi `fonts check` (giấy phép thương mại chưa xác minh); không được vào repo |
| `03...\03. Font chữ Phim tài liệu` (thư mục cũ) | 5 (Gaegu, Itim, Mali, Patrick Hand, …) | 6 | NOT_MEASURED | không có trong FONTS.json | LEGACY, ngoài resolver |

**Weight và style** (thư viện chung): 15 file variable (dải weight đầy đủ), 15 file static.
- Barlow Condensed có 5 weight, Be Vietnam Pro 4, IBM Plex Mono 3.
- Chỉ Lora có italic.

**Font dùng trong phim thật:**
- Phim 10–17: Jost + font hệ thống (Times New Roman, Courier New, Segoe UI). **Jost không có glyph tiếng Việt** theo FONTS.json, nên chữ có dấu rơi về font dự phòng (rủi ro hiển thị).
- Phim 20 Jakarta: Jost + Inter.
- Phim 21 Strokkur: Montserrat / Inter / Lora / IBM Plex Mono.
- Bench AD-A: Fraunces / Be Vietnam Pro / Alegreya / Barlow Condensed.
- Font hệ thống Windows chưa được kiểm giấy phép phân phối.

**Typography Resolver hiện tại:**
1. `gfx_skills.json` → `fonts` theo 4 vai: display, body, editorial, data.
2. `style.py write_gfx` ghi các vai vào `src/style.json`.
3. `resolve.js` ánh xạ type slot (title, head, body, label, number) sang vai. Thiếu vai thì báo `FONT_MISSING`.
4. `doc.py <prj> fonts get` tải Google Fonts TTF đầy đủ và cập nhật FONTS.json.
5. `doc.py <prj> fonts check` lỗi khi thiếu file, không có tiếng Việt, thiếu weight, hoặc giấy phép chưa xác minh.

Phim cũ không có vai: giữ SANS / SERIF / MONO.

Chưa kiểm cài đặt font vào Windows (cần cho Premiere text): NOT_MEASURED.

---

## 9. Graphics asset library

| Loại | Số | Nguồn / giấy phép | Tái sử dụng |
|---|---|---|---|
| Texture seamless 1024 | 5 | CC0 (`ASSET_REGISTRY.json`) | có |
| Cutout thực vật (minh họa khoa học) | 2 | Public domain (Commons, Thomé 1885) | có |
| Painted background 2400×1600 | 1 | PD | có |
| Ảnh (chưa dùng) | 1 | PD | có |
| DEM (GeoTIFF) | 2 | Copernicus GLO-30 (miễn phí, ghi nguồn) | theo vùng: Jakarta Bay, Sri Lanka |
| Hillshade / relief PNG | 4 | dẫn xuất từ DEM | theo vùng |
| Ảnh vệ tinh | 1 | Sentinel-2 true colour (Jakarta) | theo vùng |
| GeoJSON | 6 | OSM ODbL (coastline ×2, canals, dykes, rivers, admin) | theo vùng |
| Bathymetry | 0 | — | NOT_IMPLEMENTED |
| SVG dùng chung | 0 | — | — |
| Ảnh tư liệu dùng chung | 0 | Commons tải theo phim (`doc.py commons`), không có kho chung (`04. Kho ảnh tư liệu` rỗng) | — |
| 3D asset | 0 | three.js dựng bằng code trong phim | — |
| Khác (LEGACY) | 67 cutout PNG nhân vật (`01. Ảnh PNG tách nền`), 35 file prototype cũ (`02. Mẫu thiết kế`), demo Opuscar (67 file, 333 MB) | — | không dùng trong V3 |

**Shared graphics asset (V3 dùng được): 26 file** = 9 asset có registry + 17 file geo. Thư mục `sri_lanka_island` rỗng.

---

## 10. AI agents và automation

| Năng lực | Ai làm | Thực hiện bằng | Trạng thái |
|---|---|---|---|
| Claude Director (session điều phối) | AI | session app; `HANDOVER.md`; mỗi session một chặng | PRODUCTION VERIFIED (phim 16–21) |
| Claude Worker (subagent trong session) | AI | Agent tool, Sonnet cho chặng 2–4 | PRODUCTION VERIFIED |
| Lean Worker (`claude -p`, không MCP) | AI | `tools/lean_worker.py` | EXPERIMENTAL; **BLOCKED** khi OAuth CLI hết hạn (B01 v3 −44% token) |
| Antigravity | AI (agent khác) | Antigravity IDE (Gemini) | READY (T001–T009 qua bridge) |
| Agent Bridge | script + quy trình | `AGENT_BRIDGE.md`, `write_bridge.ps1`, `wait_bridge_turn.ps1`, `wake_antigravity.ps1` | READY (thỉnh thoảng không đưa được cửa sổ lên trước) |
| Render Job | script | `doc.py <prj> job <id>` (manifest) + `runjob` (render, verify, QA, sheet) | READY (Yellowstone, Strokkur) |
| Cache | script | fingerprint job (`jobs.fingerprint`), MOV `.vN` không ghi đè | READY |
| Resume | script | `runjob` bỏ qua phần đã xong; `lean_worker --resume`; HANDOVER mỗi chặng | READY |
| Technical QA | script | `qa.js` probe (TEXT_CLIPPED, SAFE_AREA, FONT_MISSING, FIT_OVERFLOW), `gfx_qa.py check`, `doc.py lint`, `qc` | READY; **không bắt được dấu bị cắt** (T005) |
| Design QA | AI + script | `jobs.design_qa` (fingerprint thiết kế), Claude xem contact sheet, picker Sonnet cho b-roll | READY |
| Visual Approval | người | style frame, contact sheet (`mini_sheets.py`), người dùng duyệt | quy trình |
| XML Validation | script | `doc.py <prj> xmlcheck` | READY (Premiere import: một phần đã kiểm) |
| Overnight | script + AI | `tools/overnight.py`, `08. Chạy đêm` (`queue.json`, phiếu) | READY (có đường dẫn cứng `D:\4. bot`) |

Ngoài bảng còn có `doc.py <prj> status` (trạng thái phim, script) và Film Intake (`intake`, `--check`: script; Art Direction: AI).

---

## 11. Capability matrix

| Năng lực | Trạng thái | Căn cứ |
|---|---|---|
| Kịch bản → giọng (AI33 ElevenLabs / Vbee) → word timing (faster-whisper) | PRODUCTION VERIFIED | phim 10–20 |
| Tìm b-roll local + stock, picker Sonnet, contact sheet | PRODUCTION VERIFIED | phim 16–20 (`clips.tsv`, `picks.json`) |
| Muse clip AI dự phòng | READY | memory `muse-mcp-setup`; chỉ trong app |
| Nhạc Suno + kho BGM, mix (duck, LUFS) | PRODUCTION VERIFIED | Jakarta (21.600 credit), phim 16–19 |
| Premiere FCP7 XML (`timeline_vN`) | PRODUCTION VERIFIED | phim 16–20 |
| Resolve (phim cũ) | LEGACY (vẫn chạy) | `resolve.py`; phim ≤15 |
| Remotion overlay ProRes 4444 | PRODUCTION VERIFIED | phim 10–20 |
| Family V3 nhận diện (title, chapter, lower, end) + `data-reveal` qua KIND_FAMILY | READY | Strokkur 12 MOV; chưa nghiệm thu phim dài |
| Family V3 nội dung (words, list, map, 34 layout cũ) | READY | Jakarta map ×5, words ×16, list ×7 (V3 riêng của phim) |
| 5 layout mới T005–T009 + prop `track` | EXPERIMENTAL | chỉ bench; người dùng duyệt hướng |
| Film Intake + Art Direction Proposal→Locked + `fonts check` | READY | commit `dc01eb5`; test Sri Lanka; `new --intake` chưa chạy thật |
| Router graphics skill (1 chính + ≤2 phụ) | READY | `gfx_skills.json` Strokkur, Yellowstone |
| gfx-cinematic-cutaway / geospatial / rich-editorial / scientific-mechanism | READY | registry, Jakarta, Strokkur |
| gfx-projection-diorama / macro-micro / scientific-atlas | EXPERIMENTAL | registry |
| gfx-archival-investigation | NOT IMPLEMENTED | registry |
| HyperFrames + three.js hero | EXPERIMENTAL | G06 v2; Premiere import chưa kiểm |
| Geo assets (DEM, Sentinel-2, OSM) | READY | jakarta_bay, sri_lanka |
| InSAR (LiCSAR) | EXPERIMENTAL | chỉ có interferogram |
| Tracking footage (OpenCV) | EXPERIMENTAL | script trong `_bridge\tests\T008`, không phải lệnh engine |
| 3 Film Style ngoài mặc định | READY (cấu hình) / chưa có bằng chứng sản xuất | `styles/*.json` |
| 15 Lemo style | REFERENCE ONLY | `~/.docpipe/lemo-styles` |
| 5 hướng thiết kế chỉ có hướng dẫn; 5 technique chưa làm | NOT IMPLEMENTED | §4a, §7 |
| GSAP | NOT IMPLEMENTED (đã cài, chưa dùng) | TOOL_REGISTRY |
| Lean Worker không MCP | BROKEN tạm thời (OAuth CLI hết hạn) | SKILL_TOOL_INVENTORY |
| Engine cũ `02. Công cụ Auto & Engine` (broll_hunter, clip_vision_scorer) | LEGACY | không được doc.py gọi |
| `core.jsx` (Scrim*, Rule*, Rise) | LEGACY trong V3 (kit.jsx chỉ dùng `k`, `useT`, `Grain`) | import trong `kit.jsx` |

---

## 12. Redundancy và gaps (chỉ báo cáo)

**Trùng lặp:**
- Hai Font Registry: thư viện chung 20 họ và `~/.docpipe` 113 họ UVN bị chặn. Thêm thư mục font cũ.
- Kit và family chép vào từng phim: Jakarta có bản sao `gkit` / `tkit` và `V3/rv2`, `rv3`. Sửa template không lan sang phim.
- `core.jsx` và `kit.jsx` cùng có Env / Kicker / Grain.
- Memory hai nơi (user và `claude/memory`), đồng bộ tay.
- Tài liệu hệ thống chồng nhau: `SYSTEM_OVERVIEW`, `SYSTEM_ARCHITECTURE`, `PROJECT_STRUCTURE`, `PRODUCTION_WORKFLOW`, `QUY_TRINH`, `PRODUCTION_QUICKSTART` cùng mô tả quy trình. `STYLES.md` trùng `styles/*.json`.
- Hai đường NLE (premiere.py, resolve.py) cùng dựng một cut.

**Ít dùng hoặc chưa dùng:**
- GSAP; HyperFrames (một phim); 3 Film Style; `mkit` (chỉ Strokkur, Yellowstone); `tkit` Dimension / IgniteLine (chỉ Jakarta).
- Map family chỉ Jakarta dùng nhiều.
- Lemo chỉ làm tham khảo.

**Đã có nhưng chưa khai thác:**
- `geo_assets.py` + `map` cho mọi phim địa lý (Sri Lanka, Áo, Ý chưa dùng).
- `tracked-annotation` / `footage-integrated` cho đồ họa gắn vào footage.
- `texkit` cho phim lịch sử.
- `warm-vintage` cho phim văn hóa.

**Năng lực còn thiếu:**
- Scientific Process (ưu tiên 3).
- before-after, evidence / archival, color-coded mechanism, exploded view, flow-field.
- Bathymetry (phim đại dương 16 không có).
- Kho ảnh tư liệu chung.
- Lệnh tracking trong engine.
- Kiểm thời lượng tự động trước bước voice.
- Probe phát hiện dấu bị cắt.

**Tăng context và token:**
- doc-pipeline SKILL.md 16 KB nạp mỗi chặng.
- Connector toàn tài khoản (vidIQ > 100 tool, Notion, Google, Resolve) làm base ~95k token/lượt.
- `words.jsx` 1.214 dòng, `map.jsx` 460, `list.jsx` 466: đọc cả file khi sửa một layout rất tốn.
- Tài liệu hệ thống trùng.
- vox-director 30 MB cài sẵn (không dùng).

**Lựa chọn sai khi sản xuất (đã thấy):**
- Phim 10–17 dùng Jost không có tiếng Việt.
- Đồ họa trước T005 thiên về tối giản / thẻ dashboard.
- T008: đặt dữ liệu cả nước trên skyline Colombo, đặt sân bóng khác độ sâu với mặt đỉnh, footage Ella không thuộc vùng di sản trong bảng (đã sửa ở T009).
- Nghĩa là router chọn đúng skill, nhưng chưa có bước kiểm *hàm ý sai về dữ liệu*.

---

## 13. Nên khai thác tốt hơn trước khi thêm công nghệ mới

1. **Commit và đồng bộ:** đưa T005–T009 và 2 font lên `v3-native`, rồi đóng gói V3 Native cho máy khác. Hiện máy mới clone `main` chỉ có bản trước V3.
2. **Dùng family có sẵn trước khi viết hero riêng.** 39 layout cùng `gkit`, `tkit`, `mkit`, `texkit` đã đủ cho phần lớn đồ họa stat, so sánh, bản đồ, đo lường và cơ chế. Mỗi hero tự viết tốn 0,3–0,58M token.
3. **`geo_assets.py` + `map/geographic-footprint` / `satellite-zoom`** cho các phim địa lý đang làm (Sri Lanka, Áo, Ý): miễn phí, có nguồn, đã chạy.
4. **Kỹ thuật ghép footage của T008:**
   - `track`, `env-measure`, `tracked-annotation`;
   - ghi các kỹ thuật mới vào `TECHNIQUE_REGISTRY.json`, để router biết mà chọn.
5. **Chạy thử 3 Film Style còn lại** (ít nhất `warm-vintage` cho Sri Lanka) để có bằng chứng sản xuất.
6. **Thêm vào QA (không phải engine mới):**
   - chuỗi kiểm dấu tiếng Việt;
   - câu hỏi "hình có tạo hàm ý sai về dữ liệu không" vào design QA.
7. **Gọn context:**
   - tắt connector không dùng khi làm phim;
   - đăng nhập lại Claude CLI để Lean Worker chạy được;
   - chỉ đọc đúng layout cần sửa trong `words.jsx`.
8. **Chưa cần d3, maplibre hay Blender.** Các nhu cầu hiện tại đã có SVG, rasterio và three.js đáp ứng.
