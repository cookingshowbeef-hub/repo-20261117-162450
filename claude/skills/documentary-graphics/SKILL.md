---
name: documentary-graphics
description: Điều phối đồ họa cho phim tài liệu doc.py (V3) - chọn 1 skill đồ họa chính + tối đa 2 skill phụ theo kịch bản (cinematic cutaway, geospatial, rich editorial, projection diorama, scientific mechanism, scientific atlas, archival investigation, macro-micro), rồi đạo diễn đồ họa theo footage và lời dẫn (footage trước, visual beat, cách trình bày), thiết kế composition bằng kit dùng chung (gkit, tkit, texkit, mkit). Use when planning or making graphics for a documentary film (stage 3 graphics, hero graphics, overlay_spec heroes, style frames, Remotion/HyperFrames graphics), when the user asks for a graphics style/skill for a film, or names one of the gfx-* skills.
---

# Documentary graphics (đạo diễn và điều phối)

ENGINE = thư mục chứa `doc.py`. Skill này dùng **progressive disclosure**:
- đọc file này trước;
- rồi đọc `SKILL_REGISTRY.json`;
- sau đó **chỉ đọc** `skills/<id>/SKILL.md` của skill đã chọn.

Không đọc cả 8 skill. Không đọc source của kit đã kiểm chứng: API của các kit liệt kê ở mục cuối.

## 0. Đạo diễn trước (Graphics Director)
Footage kể chuyện; đồ họa bổ sung điều footage không tự nói được. Trước khi chọn skill hay component, làm một lượt cho cả phim theo `docs/DO_HOA_V3.md` mục 2:
1. **Footage trước:** footage đã cho thấy gì, người xem còn chưa thấy gì? Không còn gì thì để footage sạch, không tạo graphic. Không đuổi theo mật độ.
2. **Visual beat:** mỗi beat là một điều mới người xem thấy. Đoạn dài = chuỗi footage ↔ overlay ↔ mặt cắt ↔ footage, không phải một graphic phủ cả đoạn.
3. **Cách trình bày:** clean · `overlay` · `footage-integrated` · `partial` · `fullscreen` · `hybrid`. `fullscreen`/`split` không phải mặc định của L3/L4.
4. **Thứ tự chọn:** nội dung → người xem cần thấy gì → phương pháp trực quan hóa → skill, kỹ thuật → cách gắn với footage → family hoặc composition riêng → engine.
5. **Brief** nằm trong phần tử thứ 6 của dòng OV, đi vào `JOB_<id>.json` mục `directing`. L1 không cần; L3/L4 phải đủ mới ghi được design QA PASS.
6. **Duyệt cấp phim:** `lint` in `directing` + `review:` (gợi ý xem lại, không phải hạn ngạch), rồi nhìn contact sheet cả phim (mục 3.3).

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

**Phim dài:** giữ sự đa dạng về phương pháp và bố cục. Graphic liền nhau cùng composition mà không có lý do kể chuyện thì xem lại kế hoạch.

**Phim không có phương án** (`"auto"` hoặc phim cũ) thì làm các bước dưới.

1. Lấy các nhịp cần đồ họa từ mục 0: điều footage không cho thấy được, như ở đâu, bên dưới, cơ chế, thiết kế nghiên cứu, thay đổi tỉ lệ, bằng chứng.
2. Gán mỗi nhịp vào một loại nội dung trong `SKILL_REGISTRY.json` (cột `use_for` và `content`).
3. Chọn **1 skill chính** (loại nội dung chiếm nhiều nhịp nhất, hoặc nhịp quan trọng nhất) và **tối đa 2 skill phụ**. Một graphic đặc thù được gọi skill khác, nhưng phải ghi lý do.
4. Ghi vào `04_Scripts_Code/gfx_skills.json`, nhắc trong `HANDOVER.md`; session sau đọc file này, không chọn lại:

```json
{"status": "locked", "changes": [{"what": "...", "why": "..."}],
 "primary": "gfx-scientific-mechanism", "secondary": ["gfx-geospatial", "gfx-rich-editorial"], "why": "...",
 "fonts": {"display": "...", "body": "...", "editorial": "...", "data": "..."}, "fonts_why": "...",
 "palette": {"bg": "#...", "ink": "#...", "accent": "#...", "second": "#..."},
 "per_graphic": {"G04": {"skill": "gfx-rich-editorial", "techniques": ["layer-reveal"], "why": "..."}}}
```

**Art direction tách khỏi style phim (rc2; Film Direction 09/12/2026).** Style phim (Film Direction riêng hoặc preset `netflix-cold`…) chỉ quyết định màu footage, nhịp, âm thanh. Font đồ họa do art direction chọn theo nội dung: `gfx_skills.json` → `"fonts": {"display", "body", "editorial", "data"}` (tên family trong thư viện font, OFL, có glyph tiếng Việt nếu phim tiếng Việt). Engine (`style.py font_roles`) ghi 4 vai trò vào `src/style.json`; các slot cũ `sans`/`text`/`serif`/`mono` chỉ là alias của vai trò. Thứ tự: style < art direction < `film.json gfx.fonts`. Không sửa font trong code graphic: dùng `ROLE`/`DISPLAY` của `style.js` hoặc resolver.

Không mặc định theo một phim hay preset nào. `gkit` tự lấy font theo vai trò của phim; `configure({...})` chỉ dùng cho màu hoặc ngoại lệ có chủ đích.

## 1b. Routing và cấp chất lượng (V3.0-rc2)
- Phim mới có `film.json "gfx_routing": "v3"`: `doc.py <prj> overlays` tự gán cho **mọi row** một cấp L1–L4 và cách vẽ (V3 family + layout, component riêng của phim, hoặc NEEDS_DESIGN). L1 và L2 đơn giản không cần meta; L3/L4 cần brief (mục 0).
- **L1 chức năng** (title, chapter, lower, end text): tối giản được phép. **L2 thích ứng** (chữ, số, danh sách): family V3. **L3 khoa học** (bản đồ, mặt cắt, cơ chế, dữ liệu) và **L4 hero**: composition thật: dữ liệu/asset, chiều sâu, chất liệu, ánh sáng, motion khi có giá trị giải thích. Tối giản hoặc schematic chỉ khi đó là cách rõ nhất và `necessity` nói vì sao; không bao giờ là chỗ lùi, không chỉ đổi màu/font/token.
- Cấp tính theo vai trò nội dung (`visual_purpose`, hero spec, `gfx_skills.json per_graphic.level`, kind, toàn màn hình). Cấp theo **nhu cầu giải thích**, không theo số chi tiết: không ép stat đơn giản thành hero, cũng không hạ cấp để né thiết kế. Đổi cấp bằng `design_level` và ghi lý do.
- Phim mới chỉ có V3: family (`families/registry.json`: title, end, chapter, lower, words, list, map; kind cũ như stat/quote/bars tự vào family qua `gfxplan.KIND_FAMILY`) hoặc composition riêng `src/custom/`. Không khớp → **NEEDS_DESIGN** (một design task): L1/L2 thì cho row đúng props của family, L3/L4 thì `heroes/G<n>.md` + style frame + composition. Không có legacy (phim cũ `compat` giữ nguyên).
- **Gate trước animation (L3/L4):** style frame (`06_Graphics/styleframes/<id>_*.png` hoặc `creative.style_frame`, do `doc.py <prj> checkgfx <id>` tự xuất) → xem bảng ghép trên B-roll thật (`doc.py <prj> reviewpack`) → ghi gộp `doc.py <prj> job G01,G02 --design-qa PASS|FAIL --checks all=pass,science=na --note "..."` (`all=pass` điền nhanh cả 10 mục, mục lẻ ghi sau sẽ đè lên). PASS cần mọi mục pass/na. Thiếu hoặc FAIL thì `job`/`runjob`/`gfx` chặn. Design QA là của Claude; duyệt hình (approvals.json) vẫn là của người dùng.

## 2. Thiết kế (tự do, theo lời dẫn)
Skill chỉ cho năng lực, công cụ, chuẩn chất lượng và kỹ thuật. Skill **không** cố định bố cục, góc camera, vị trí vật thể, trình tự chuyển động hay nền. Mỗi graphic:
- **Một style chính cho mỗi shot.** Đổi style chỉ qua một chuyển cảnh có chủ đích (`object-transition`).
- **Chọn 2–5 kỹ thuật** trong `docs/TECHNIQUE_REGISTRY.json`, mỗi kỹ thuật gắn vào một chữ của lời dẫn. Mốc thời gian từng chữ: `01_Voice/lines/<id>.words.json`.
- **Giữ chung cả phim:** chữ, màu, nhãn, leader, dòng nguồn, disclaimer (`gkit`).
- Graphic L3/L4 viết riêng đặt mỗi graphic một file độc lập `src/custom/<GID>_<kind>.jsx` (`export const EXTRA = { '<kind>': Component };`) để các subagent code song song không đụng file và sửa 1 graphic không làm stale dấu vân tay các graphic khác; `doc.py` tự động đồng bộ `src/custom/index.js`.
- **Asset thiếu:** ghi `NEEDS_ASSET` hoặc `NEEDS_REVIEW`. Không vẽ thay bằng sơ đồ tối giản chung chung.

## 3. Chất lượng, Đa luồng Code & Vòng lặp nhanh (Visual QA V3)
- **Đọc brief siêu gọn:** `python doc.py <prj> gfxbrief [ids...] [--blocked|--stale]` gộp Art Direction + B-roll V1 nằm dưới (`edit.json` + `[LV]`) + lời dẫn + mốc từng chữ `word@0.24` + props + `directing` trong ~12 dòng/graphic (không mở `JOB_*.json` 470 dòng hay `edit.json`).
- **Chia luồng code JSX song song (Antigravity, ≥ 3 graphic):** `python doc.py <prj> gfxpack [ids...] [--workers 4]` tự tách thành tối đa 4 gói độc lập `06_Graphics/jobs/_packs/shard_NN.md` (mỗi graphic sở hữu file riêng `src/custom/<GID>_<kind>.jsx`, có sẵn bảng tra nhanh API kit `gkit`/`tkit`/`texkit`/`mkit`). Antigravity mở 3–4 subagent code song song (0 Chrome RAM, cấm sửa `src/custom/index.js` và cấm chạy render trong subagent).
- **Kiểm gộp 1 lần ~3 giây/graphic:** Ngay khi các subagent code xong, chạy 1 lệnh `python doc.py <prj> checkgfx <id1,id2,...> [--draft]` — tự đồng bộ `src/custom/index.js` + `src/style.json`, dùng persistent Remotion bundle cache + 1 phiên Chrome duy nhất cho cả lô, xuất `styleframes/<id>_<kind>.png`, ảnh ghép 1080p trên đúng cảnh B-roll thật (`<id>_on_footage.jpg`), sheet 6 khung (`<id>_sheet.jpg`, thanh nhãn nằm trên không che kicker) và kiểm tự động DOM / độ hở nền / số liệu ngoài VO.
- **Bảng duyệt Claude Vision (`1568px`):** `python doc.py <prj> reviewpack [ids...] [--pending]` ghép 6 graphic/bảng (`[B-roll V1 | 25% | Peak | 100%]`) + bảng tiền kiểm để Claude duyệt với ít hơn ~85% vision token, rồi chấm batch `doc.py <prj> job G01,G02 --design-qa PASS --checks all=pass --note "..."`.
- **Render sản xuất & proxy video:** khi design QA đã PASS, chạy batch `doc.py <prj> runjob G01 G02 ... [--preview]` (`--preview` tự ghép proxy MP4 lên đúng clip B-roll V1 ở `edit.json`, hoặc gọi lẻ `tools/gfx_qa.py proxy <mov> <out.mp4> --bg <clip> --at <in_s>`). Không chép tay giờ, font, màu: engine tự đọc. Duyệt hình cuối cùng vẫn là việc của người dùng.
- Render khung theo từng nhịp: `QA_TIMES=<giây,...> node qa_frames.mjs <out> <id>`. Probe phải sạch: TEXT_CLIPPED, SAFE_AREA, FONT_MISSING, MISSING_ASSET. Sau đó xem bảng ghép khung và preview có lời dẫn.
- Trên khung hình: chữ trong vùng an toàn; nhãn hiện đúng chữ và ở lại ≥ 1,2 s; mỗi beat có điều mới; không có con số hay cơ chế nào ngoài kịch bản và FACT_CHECK. Không đạt thì ghi `NEEDS_REVIEW` cùng lý do.
- Ảnh trong SVG `<image>`/`<pattern>` hoặc `<img>` thường phải qua `useImagesReady` (`lib/imgready.js`); ngoài SVG thì dùng `<Img>` của Remotion. Không có thì 6 tab render chụp khung trước khi ảnh tải xong (T002: B01 mất nền ở khung 2–5).

## 4. Token
- **Thứ tự đọc:** `SKILL_REGISTRY.json` → skill đã chọn → mục kỹ thuật đã chọn trong `TECHNIQUE_REGISTRY.json` → dòng tham khảo Lemo được trỏ tới (URL đã ghim commit).
- **Không:** chạy lại benchmark engine; làm style frame cho L1 đã duyệt; đọc cả repo Lemo.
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
- Font khai báo theo vai trò `display` / `body` / `editorial` / `data` (`gfx_skills.json "fonts"` hoặc `film.json` `gfx.fonts.<vai trò>`); không có font mặc định ngầm (Jost / Georgia / Courier New), chọn có chủ đích cho từng phim. Dạng khai báo: `{"family": "<tên trong FONTS.json families>", "fallback": "sans-serif", "files": <chép nguyên families.<tên>.files>}`. Sau đó đồng bộ sang `src/style.json` và `public/fonts` bằng `python doc.py <prj> style sync` (`style lock gfx`, `style set`, `fonts get`, `checkgfx`, `runjob`, `gfx` cũng tự đồng bộ). Không cần đọc `doc.py` hay `style.py`.
- Phim tiếng Việt: Jost, Outfit, Cinzel, Bebas Neue, Archivo Black **không có** chữ Việt.
- Futura chỉ dùng khi người dùng có giấy phép.

Tham khảo Lemo-Opuscar (commit `439b98a`, giấy phép: `docs/TECHNIQUES.md`): đọc theo `refs` của từng skill.
