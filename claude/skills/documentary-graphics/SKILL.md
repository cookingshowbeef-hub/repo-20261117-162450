---
name: documentary-graphics
description: Điều phối đồ họa cho phim tài liệu doc.py (V3) - chọn 1 skill đồ họa chính + tối đa 2 skill phụ theo kịch bản (cinematic cutaway, geospatial, rich editorial, projection diorama, scientific mechanism, scientific atlas, archival investigation, macro-micro), rồi đạo diễn đồ họa theo footage và lời dẫn (footage trước, visual beat, cách trình bày), thiết kế composition bằng kit dùng chung (gkit, tkit, texkit, mkit). Use when planning or making graphics for a documentary film (stage 3a graphics, hero graphics, overlay_spec heroes, style frames, Remotion/HyperFrames graphics), when the user asks for a graphics style/skill for a film, or names one of the gfx-* skills.
---

# Documentary graphics (chọn skill, font vai trò & kit API)

ENGINE = thư mục chứa `doc.py`. Dùng **progressive disclosure** để tiết kiệm token:
1. Đọc file này + `SKILL_REGISTRY.json`.
2. **Chỉ đọc** `skills/<id>/SKILL.md` của 1–3 skill đã chọn (không đọc cả 8 skill).
3. Quy trình thực thi Chặng 3a v4.5 (`gfxbrief → gfxpack → checkgfx → reviewpack → runjob`) nằm duy nhất ở `docs/DO_HOA_V3.md` (không nạp trùng file khác).

## 1. Chọn & Khoá Art Direction (`04_Scripts_Code/gfx_skills.json`)
- **Phim đã có Art Direction từ phiếu (`"status": "proposal"`):** bắt đầu từ phương án đó, đối chiếu với footage thật (`doc.py <prj> pool`), chỉ sửa phần có lý do và ghi vào `changes: [{"what", "why"}]`. Thêm `per_graphic.<GID>` nếu riêng cảnh đó cần skill khác.
- **Phim chưa có (`"auto"`):** gán các nhịp cần giải thích vào `SKILL_REGISTRY.json` → chọn **1 skill chính + ≤2 skill phụ**, palette (`bg`, `ink`, `accent`, `second`), `design` token và 4 vai trò font (`display`, `body`, `editorial`, `data`).
- **Tải & Khoá font trong 1 lệnh:** chạy `python doc.py <prj> fonts sync` (tự tải đủ 4 font vai trò còn thiếu và kiểm glyph tiếng Việt + giấy phép OFL), sau đó `python doc.py <prj> style lock gfx`. Đổi sau khi khoá phải kèm `--note "..."`.
- Title / lower third / chapter giữ chung nhận diện nhưng mỗi loại phải có composition và chuyển động riêng.

## 2. Nguyên tắc Composition V3
- Mỗi graphic L3/L4 đặt trong **1 file riêng** `06_Graphics/remotion/src/custom/<GID>_<kind>.jsx` (`export const EXTRA = { '<kind>': Component };`); `doc.py` tự đồng bộ `src/custom/index.js`.
- Chọn 2–5 kỹ thuật từ `docs/TECHNIQUE_REGISTRY.json`, khóa theo mốc chữ lời dẫn (`doc.py <prj> lines <sec> --words` hoặc `gfxbrief`).
- Ảnh trong SVG `<image>`/`<pattern>` phải qua `useImagesReady` (`lib/imgready.js`); ngoài SVG dùng `<Img>` của Remotion.
- Thiếu dữ liệu/asset thật → ghi `NEEDS_ASSET` / `NEEDS_REVIEW`, không lùi về sơ đồ tối giản chung chung.
- Subagent code JSX (`gfxpack`) **chỉ nhận nội dung file `shard_NN_*.md`**, không mở Chrome/Remotion và không nạp lại toàn bộ tài liệu quy trình.

## 3. Kit dùng chung (`src/lib` — tra nhanh API, không `cat` cả file)
- **`style.js`:** `PAL`, `ROLE`, `DISPLAY`, `SANS`, `SERIF`, `MONO`, `DESIGN`.
- **`gkit.jsx`:** `G`, `configure(o)`, `Kicker`, `Headline`, `Label`, `Leader`, `Badge`, `CalloutText`, `DataNumber` (chỉ số liệu có trong VO/`FACT_CHECK.md`), `Note`, `DISCLAIMER`, `estW`.
- **`tkit.jsx`:** `k`, `win`, `eio`, `eo`, `ei`, `lin`, `camAt(t, keys)` (zoom log), `w2s`, `svgT`, `cssT` (parallax `f`), `Spotlight`, `IgniteLine`, `Dimension`, `ScanFront`, `TDefs`, `clampLabel`.
- **`texkit.jsx`:** `CinematicDefs` (filter `concrete`, `soil`, `clay`, `ripple`, `bark`, `leaf`; gradient `water`, `rays`, `fog`, `vig`; `glow`, `haze`), `PaperDefs` (`wc`, `wash`, `grain`; pattern `clayl`, `stip`, `hatch`), `Grain`.
- **`mkit.jsx`:** `FlowPath`, `Beads`, `WaterTable`, `Strata`, `StudyGrid`, `ColorKey`, `dye`, `mix`, `along`.

Font & giấy phép: `templates/remotion/public/fonts/FONTS.json` (các họ Jost, Outfit, Cinzel, Bebas Neue, Archivo Black **không** có chữ Việt; font UVN trong `~/.docpipe/public/fonts` không dùng khi chưa xác minh bản quyền thương mại). Tham khảo Lemo-Opuscar (`439b98a`): đọc theo `refs` của từng skill.
