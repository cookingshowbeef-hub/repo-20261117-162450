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
1. Đọc lời dẫn và ghi các **nhịp đồ họa**: điều footage không cho thấy được, như ở đâu, bên dưới, cơ chế, thiết kế nghiên cứu, thay đổi tỉ lệ, bằng chứng.
2. Gán mỗi nhịp vào một loại nội dung trong `SKILL_REGISTRY.json` (cột `use_for` và `content`).
3. Chọn **1 skill chính** (loại nội dung chiếm nhiều nhịp nhất, hoặc nhịp quan trọng nhất) và **tối đa 2 skill phụ**. Một graphic đặc thù được gọi skill khác, nhưng phải ghi lý do.
4. Ghi quyết định vào `04_Scripts_Code/gfx_skills.json`, rồi nhắc trong `HANDOVER.md`. Chặng sau và session sau đọc file này, không chọn lại:

```json
{"primary": "gfx-scientific-mechanism", "secondary": ["gfx-geospatial", "gfx-rich-editorial"], "why": "...",
 "fonts": {"title": "...", "chapter": "...", "label": "...", "data": "...", "map": "...", "body": "...", "caption": "..."},
 "palette": {"bg": "#...", "ink": "#...", "accent": "#...", "second": "#..."},
 "per_graphic": {"G04": {"skill": "gfx-rich-editorial", "techniques": ["layer-reveal"], "why": "..."}}}
```

`fonts` và `palette` trong `gfx_skills.json` chỉ là bản chép để tra nhanh: nguồn chính là style đã khóa (`film.json` `gfx` / `src/style.json`). Muốn đổi font hay màu thì sửa `film.json` `gfx` rồi chạy `write_gfx`, không sửa ở `gfx_skills.json` hay trong code graphic. Skill và memory không được ghi đè style đã khóa.

Không mặc định chọn Minimalist, `netflix-cold` hay phong cách Jakarta. Giá trị mặc định của `gkit` là bộ đã duyệt của Jakarta: phim khác **phải** gọi `configure({...})` bằng font và màu của mình.

## 2. Thiết kế (tự do, theo lời dẫn)
Skill chỉ cho năng lực, công cụ, chuẩn chất lượng và kỹ thuật. Skill **không** cố định bố cục, góc camera, vị trí vật thể, trình tự chuyển động hay nền. Mỗi graphic:
- **Một style chính cho mỗi shot.** Đổi style chỉ qua một chuyển cảnh có chủ đích (`object-transition`).
- **Chọn 2–5 kỹ thuật** trong `docs/TECHNIQUE_REGISTRY.json`, mỗi kỹ thuật gắn vào một chữ của lời dẫn. Mốc thời gian từng chữ: `01_Voice/lines/<id>.words.json`.
- **Giữ chung cả phim:** chữ, màu, nhãn, leader, dòng nguồn, disclaimer (`gkit`).
- **Meta trong `overlay_spec`:** theo `docs/DO_HOA_V3.md` §2. Hero cấp 3 đặt ở `src/custom/<Phim>.jsx`.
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

## 4. Token
- **Thứ tự đọc:**
  1. `SKILL_REGISTRY.json`;
  2. skill đã chọn;
  3. mục của kỹ thuật đã chọn trong `TECHNIQUE_REGISTRY.json`;
  4. dòng tham khảo Lemo (chỉ mục được trỏ tới, URL đã ghim commit).
- **Không:**
  - chạy lại benchmark engine;
  - làm style frame hay storyboard cho thành phần nhận diện đã duyệt (chapter, lower third, title);
  - đọc cả repo Lemo.
- Style frame chỉ dành cho **hero mới**.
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
  - Giấy phép không rõ. Chỉ dùng khi phim cần đúng chất Việt và người dùng đã chọn; ghi `NEEDS_REVIEW (font licence)`.
  - Khai báo giống font khác (`fonts/<file>`): engine tự chép từ thư viện này.
- Font nào cũng phải có trong `film.json` `gfx.fonts.<slot>` (tên slot tùy ý). Dạng khai báo: `{"family": "<tên trong FONTS.json families>", "fallback": "sans-serif", "files": <chép nguyên families.<tên>.files>}`. Sau đó đồng bộ sang `src/style.json` và `public/fonts`, chạy từ ENGINE: `python -c "from docpipe.ctx import Project; from docpipe.style import write_gfx; write_gfx(Project(r'<thư mục dự án>'))"` (`doc.py <prj> gfx` cũng tự chạy bước này). Không cần đọc `doc.py` hay `style.py`.
- Phim tiếng Việt: Jost, Outfit, Cinzel, Bebas Neue, Archivo Black **không có** chữ Việt.
- Futura chỉ dùng khi người dùng có giấy phép.

Tham khảo Lemo-Opuscar (commit `439b98a`, giấy phép: `docs/TECHNIQUES.md`): đọc theo `refs` của từng skill.
