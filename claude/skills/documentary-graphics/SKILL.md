---
name: documentary-graphics
description: Điều phối đồ họa cho phim tài liệu doc.py (V3) - chọn 1 skill đồ họa chính + tối đa 2 skill phụ theo kịch bản (cinematic cutaway, geospatial, rich editorial, projection diorama, scientific mechanism, scientific atlas, archival investigation, macro-micro), rồi tự thiết kế composition theo lời dẫn bằng kit dùng chung (gkit, tkit, texkit, mkit). Use when planning or making graphics for a documentary film (stage 3 graphics, hero graphics, overlay_spec heroes, style frames, Remotion/HyperFrames graphics), when the user asks for a graphics style/skill for a film, or names one of the gfx-* skills.
---

# Documentary graphics (điều phối)

ENGINE = thư mục chứa `doc.py`. Skill này dùng **progressive disclosure**:
- đọc file này trước;
- rồi đọc `SKILL_REGISTRY.json`;
- sau đó **chỉ đọc** `skills/<id>/SKILL.md` của skill đã chọn.

Không đọc cả 8 skill. Không đọc source của kit đã kiểm chứng: API của các kit liệt kê ở mục cuối.

## 1. Chọn skill (một lần cho mỗi phim, ở chặng 3, hoặc khi người dùng đổi hướng)
**Phim có Art Direction từ phiếu** (`gfx_skills.json` có `"status": "proposal"`, người dùng đã duyệt ở chặng 0):
- Bắt đầu từ phương án đó, **không chọn lại từ đầu**.
- Đối chiếu với footage đã chọn, asset có thật và lời dẫn đã chốt.
- Chỉ đổi phần nào có lý do (ví dụ: không có ảnh tư liệu cho skill archival, palette chìm trên footage thật). Mỗi thay đổi ghi vào `changes`: `{"what", "why"}`.
- Thêm `per_graphic` khi cần.
- **Design token** (`gfx_skills.json` → `"design"`, cùng khoá với `templates/remotion/src/lib/resolve.js` DEFAULT: type slot/weight, `background`, `depth`, `motion.style`, `variants`...): Art Direction quyết định, không lấy từ style phim. Phim có `gfx_skills.json` dạng này thì palette, token và font của Art Direction đè lên `gfx` của style; thiếu bg/ink/accent, `design` hay font thì `DESIGN_REQUEST` (`doc.py <prj> gfx` dừng), không có netflix-cold dự phòng.
- **Trước khi khoá:** tải font từng vai trò (`doc.py <prj> fonts get "<Family>" --slot <vai trò>`), rồi `doc.py <prj> fonts check` phải 0 lỗi. Lệnh đọc file font thật: có file, có chữ Việt, đủ weight thiết kế cần, giấy phép dùng thương mại. Sau đó khoá: `doc.py <prj> style lock gfx` (ghi `"status": "locked"` + dấu vân tay). Đổi palette / token / font sau đó (kể cả `film.json` `gfx`) phải `style lock gfx --note "..."`, nếu không render đồ họa dừng.
- Hài hoà với Film Direction (`doc.py <prj> style`: concept, màu, nhịp, chương), nhưng Film Direction không giới hạn hay ghi đè lựa chọn đồ họa.
- Skill chưa READY làm theo `plans`.
- Khoá là khoá **nhận diện** (palette, font, tinh thần title / lower third / chapter, motion), không khoá bố cục từng graphic.

**Skill chính và phụ là định hướng nhận diện, không phải giới hạn năng lực.** Graphic nào thật sự cần năng lực khác thì nạp thêm skill cho riêng graphic đó (progressive disclosure: chỉ đọc `skills/<id>/SKILL.md` của skill ấy khi làm graphic đó), và ghi `per_graphic.<G>.skill` kèm `why`.

**Title, lower third, chapter:** cùng nhận diện, nhưng mỗi phần có composition và animation riêng. Không dùng chung một bố cục hay một kiểu hiện chữ máy móc.

**Phim dài:** giữ sự đa dạng giữa số liệu, bản đồ, infographic, timeline và scientific visualization. Không để một loại graphic lặp suốt phim.

**Phim không có phương án** (`"auto"` hoặc phim cũ) thì làm các bước dưới.

1. Đọc lời dẫn và ghi các **nhịp đồ họa**: điều footage không cho thấy được, như ở đâu, bên dưới, cơ chế, thiết kế nghiên cứu, thay đổi tỉ lệ, bằng chứng.
2. Gán mỗi nhịp vào một loại nội dung trong `SKILL_REGISTRY.json` (cột `use_for` và `content`).
3. Chọn **1 skill chính** (loại nội dung chiếm nhiều nhịp nhất, hoặc nhịp quan trọng nhất) và **tối đa 2 skill phụ**. Một graphic đặc thù được gọi skill khác, nhưng phải ghi lý do.
4. Ghi quyết định vào `04_Scripts_Code/gfx_skills.json`, rồi nhắc trong `HANDOVER.md`. Chặng sau và session sau đọc file này, không chọn lại:

```json
{"status": "locked", "changes": [{"what": "...", "why": "..."}],
 "primary": "gfx-scientific-mechanism", "secondary": ["gfx-geospatial", "gfx-rich-editorial"], "why": "...",
 "fonts": {"display": "...", "body": "...", "editorial": "...", "data": "..."}, "fonts_why": "...",
 "palette": {"bg": "#...", "ink": "#...", "accent": "#...", "second": "#..."},
 "per_graphic": {"G04": {"skill": "gfx-rich-editorial", "techniques": ["layer-reveal"], "why": "..."}}}
```

**Art direction tách khỏi style phim (rc2; Film Direction 09/12/2026).** Style phim (Film Direction riêng hoặc preset `netflix-cold`…) chỉ quyết định màu footage, nhịp, âm thanh. Nó không có nghĩa là đồ họa tối, nét mảnh hay tối giản. Font đồ họa do art direction chọn theo nội dung: `gfx_skills.json` → `"fonts": {"display", "body", "editorial", "data"}` (tên family trong thư viện font, OFL, có glyph tiếng Việt nếu phim tiếng Việt). Engine (`style.py font_roles`) ghi 4 vai trò vào `src/style.json`; các slot cũ `sans`/`text`/`serif`/`mono` chỉ là alias của vai trò. Thứ tự: style < art direction < `film.json gfx.fonts`. Không sửa font trong code graphic: dùng `ROLE`/`DISPLAY` của `style.js` hoặc resolver.

Không mặc định chọn Minimalist, `netflix-cold` hay phong cách Jakarta. `gkit` tự lấy font theo vai trò của phim; `configure({...})` chỉ dùng cho màu hoặc ngoại lệ có chủ đích.

## 1b. Routing và cấp chất lượng (V3.0-rc2)
- Phim mới có `film.json "gfx_routing": "v3"`: `doc.py <prj> overlays` tự gán cho **mọi row** một cấp L1–L4 và cách vẽ (V3 family + layout, component riêng của phim, hoặc NEEDS_DESIGN). **Không cần viết meta tay** cho từng graphic; meta chỉ để nói rõ hơn (purpose, level, layout).
- **L1 chức năng** (title, chapter, lower, end text): tối giản được phép. **L2 thích ứng** (chữ, số, danh sách): family V3. **L3 khoa học** (bản đồ, mặt cắt, cơ chế, dữ liệu) và **L4 hero**: composition thật, có dữ liệu/asset, chiều sâu, chất liệu, ánh sáng, motion khi có giá trị giải thích; không bao giờ minimal/wireframe, không chỉ đổi màu/font/token.
- Cấp tính theo vai trò nội dung (`visual_purpose`, hero spec, `gfx_skills.json per_graphic.level`, kind, toàn màn hình). Không tự hạ cấp để né yêu cầu thiết kế.
- Phim mới chỉ có V3: family (`families/registry.json`: title, end, chapter, lower, words, list, map; kind cũ như stat/quote/bars tự vào family qua `gfxplan.KIND_FAMILY`) hoặc composition riêng `src/custom/`. Không khớp → **NEEDS_DESIGN** (một design task): L1/L2 thì cho row đúng props của family, L3/L4 thì `heroes/G<n>.md` + style frame + composition. Không có legacy (phim cũ `compat` giữ nguyên).
- **Gate trước animation (L3/L4):** style frame (`06_Graphics/styleframes/<id>_*.png` hoặc `creative.style_frame`) → tự xem → `doc.py <prj> job <id> --design-qa PASS|FAIL --checks layout=…,typography=…,depth=…,detail=…,explains=…,cinematic=…,narration_fit=…,footage_integration=…,science=…`. PASS cần mọi mục pass/na. Thiếu hoặc FAIL thì `job`/`runjob`/`gfx` chặn. Design QA là của Claude; duyệt hình (approvals.json) vẫn là của người dùng.

## 2. Thiết kế (tự do, theo lời dẫn)
Skill chỉ cho năng lực, công cụ, chuẩn chất lượng và kỹ thuật. Skill **không** cố định bố cục, góc camera, vị trí vật thể, trình tự chuyển động hay nền. Mỗi graphic:
- **Một style chính cho mỗi shot.** Đổi style chỉ qua một chuyển cảnh có chủ đích (`object-transition`).
- **Chọn 2–5 kỹ thuật** trong `docs/TECHNIQUE_REGISTRY.json`, mỗi kỹ thuật gắn vào một chữ của lời dẫn. Mốc thời gian từng chữ: `01_Voice/lines/<id>.words.json`.
- **Giữ chung cả phim:** chữ, màu, nhãn, leader, dòng nguồn, disclaimer (`gkit`).
- **Meta trong `overlay_spec`:** tùy chọn (§1b); khi cần theo `docs/DO_HOA_V3.md` §2. Graphic L3/L4 viết riêng đặt ở `src/custom/<Phim>.jsx`.
- **Asset thiếu:** ghi `NEEDS_ASSET` hoặc `NEEDS_REVIEW`. Không vẽ thay bằng sơ đồ tối giản chung chung.

## 3. Chất lượng (Visual QA V3)
- Mỗi graphic: viết `06_Graphics/jobs/<id>.creative.json` (animation, cues = cụm chữ của lời dẫn, fixes, style_frame, limits), rồi `doc.py <prj> job <id>` và `doc.py <prj> runjob <id>`. Không chép tay giờ, font, màu: engine tự đọc. Runner không chấm thẩm mỹ: duyệt hình vẫn là việc của người dùng. Giao việc cho worker gọn: `python tools/lean_worker.py <prj> <id> --task-file <yêu cầu>` (claude -p không MCP, 6 tool, chỉ đọc file job cần; điều phối chỉ nhận JSON ngắn).
- Render khung theo từng nhịp: `QA_TIMES=<giây,...> node qa_frames.mjs <out> <id>`. Probe phải sạch: TEXT_CLIPPED, SAFE_AREA, FONT_MISSING, MISSING_ASSET. Sau đó xem bảng ghép khung và preview có lời dẫn.
- Kiểm tra trên khung hình:
  - chữ nằm trong vùng an toàn;
  - nhãn hiện đúng chữ và trên màn hình ít nhất 1,2 s;
  - có texture và chiều sâu;
  - không có con số hay cơ chế nào ngoài kịch bản và FACT_CHECK.
- Chỉ đổi màu, font hay gradient thì **không** tính là style mới.
- Không đạt thì ghi `NEEDS_REVIEW` cùng lý do.
- Ảnh trong SVG `<image>`/`<pattern>` hoặc `<img>` thường phải qua `useImagesReady` (`lib/imgready.js`); ngoài SVG thì dùng `<Img>` của Remotion. Không có thì 6 tab render chụp khung trước khi ảnh tải xong (T002: B01 mất nền ở khung 2–5).

## 4. Token
- **Thứ tự đọc:**
  1. `SKILL_REGISTRY.json`;
  2. skill đã chọn;
  3. mục của kỹ thuật đã chọn trong `TECHNIQUE_REGISTRY.json`;
  4. dòng tham khảo Lemo (chỉ mục được trỏ tới, URL đã ghim commit).
- **Không:**
  - chạy lại benchmark engine;
  - làm style frame hay storyboard cho graphic L1 đã duyệt (chapter, lower third, title);
  - đọc cả repo Lemo.
- Style frame bắt buộc cho graphic **L3/L4 thiết kế mới** (gate §1b), không cho L1/L2.
- Lệnh chạy lâu (render MOV mất 5–15 phút) chạy nền **một lần** và chờ thông báo xong. Không lặp Monitor, sleep hay `tail`: mỗi lần hỏi lại đọc lại toàn bộ context (bài test Yellowstone tốn khoảng 3M token cache chỉ vì 18 lần hỏi lại).
- Kit (`src/lib/*.jsx`) chỉ đọc phần export và chữ ký hàm (`grep -n "^export"`), không `cat` cả file. API tóm tắt ở mục Kit dưới đây.

## Kit dùng chung (`templates/remotion/src/lib`; phim V3 có bản copy trong `src/lib`)
- **`gkit.jsx`:**
  - `G`, `configure(o)`;
  - `Kicker`, `Headline`, `Label` (k = nhãn chính), `Leader`, `Badge`, `CalloutText`;
  - `DataNumber` (chỉ số liệu có nguồn), `Note`, `DISCLAIMER`, `estW`.
- **`tkit.jsx`:**
  - `k`, `win`, `eio`, `eo`, `ei`, `lin`;
  - `camAt(t, keys)` (zoom log), `w2s`, `svgT`, `cssT` (parallax, tham số f);
  - `Spotlight`, `IgniteLine`, `Dimension`, `ScanFront`, `TDefs`, `clampLabel`.
- **`texkit.jsx`:**
  - `CinematicDefs`: filter concrete, soil, clay, ripple, bark, leaf; gradient water, rays, fog, vig; glow, haze;
  - `PaperDefs`: wc, wash, grain; pattern clayl, stip, hatch;
  - `Grain`.
- **`mkit.jsx`:**
  - `FlowPath`, `Beads`, `WaterTable`, `Strata`;
  - `StudyGrid` (lưới thiết kế nghiên cứu), `ColorKey`;
  - `dye`, `mix`, `along`.

Công cụ và phiên bản: `TOOL_REGISTRY.json`. Font, glyph và hỗ trợ tiếng Việt: `templates/remotion/public/fonts/FONTS.json`.
- Thư viện font riêng của máy (không có trong repo): `~/.docpipe/public/fonts/FONTS.json`. Hiện có 113 họ UVN, đều có chữ Việt, và đã cài vào Windows.
  - Giấy phép không rõ, nên **không dùng cho phim** cho tới khi người dùng xác minh được quyền dùng thương mại (`doc.py <prj> fonts check` báo lỗi).
  - Khai báo giống font khác (`fonts/<file>`): engine tự chép từ thư viện này.
- Font khai báo theo vai trò `display` / `body` / `editorial` / `data` (`gfx_skills.json "fonts"` hoặc `film.json` `gfx.fonts.<vai trò>`); không có font mặc định ngầm (Jost / Georgia / Courier New), chọn có chủ đích cho từng phim. Dạng khai báo: `{"family": "<tên trong FONTS.json families>", "fallback": "sans-serif", "files": <chép nguyên families.<tên>.files>}`. Sau đó đồng bộ sang `src/style.json` và `public/fonts`, chạy từ ENGINE: `python -c "from docpipe.ctx import Project; from docpipe.style import write_gfx; write_gfx(Project(r'<thư mục dự án>'))"` (`doc.py <prj> gfx` cũng tự chạy bước này). Không cần đọc `doc.py` hay `style.py`.
- Phim tiếng Việt: Jost, Outfit, Cinzel, Bebas Neue, Archivo Black **không có** chữ Việt.
- Futura chỉ dùng khi người dùng có giấy phép.

Tham khảo Lemo-Opuscar (commit `439b98a`, giấy phép: `docs/TECHNIQUES.md`): đọc theo `refs` của từng skill.
