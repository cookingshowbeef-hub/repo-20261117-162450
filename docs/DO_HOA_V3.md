# Đồ họa V3: thiết kế trước, code sau (chặng 3)

Áp dụng cho phim mới có `06_Graphics/remotion/src/lib/resolve.js` (template V3). Phim cũ giữ nguyên cách cũ.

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

Hero và đồ họa giải thích: chọn một hướng trong `docs/GFX_DIRECTIONS.md` (tối giản không phải mặc định), làm style frame tĩnh và chờ duyệt trước khi làm animation. Không mặc định chọn thẻ chữ, hình chữ nhật, icon hay wireframe. Thứ tự cân nhắc: footage đã đủ (không cần graphic) → bản đồ/ảnh vệ tinh/dữ liệu thật → sơ đồ cấu trúc → chữ. Chuyển động: một style + vài kỹ thuật trong `docs/TECHNIQUES.md` (`TECHNIQUE_REGISTRY.json`, code `src/lib/tkit.jsx`), gắn vào mốc thời gian từng chữ.

## 3. Kiểm tra cần thiết và mật độ (lint tự tính)

- Graphic nội dung: mềm **1,8–3,0/phút** (netflix-cold; style khác tự đặt `content_gfx_per_min`). **Không thêm graphic chỉ để đủ chỉ tiêu.**
- Identity (title, chapter, lower, stamp, end text) đếm riêng. Báo cả số lượng lẫn thời lượng trên màn hình.
- Thẻ chữ lặp lời dẫn (≥ 60% từ đã nói trong ±4 s): tối đa **15%** số graphic nội dung (`echo_cards_max`).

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

Remotion là chính. HyperFrames chỉ là thử nghiệm (`docs/GFX_V3_REPORT.md` có kết quả đo). Không ép dùng HyperFrames khi Remotion tốt hơn.

- Adapter: `python -m docpipe.gfx_engines render <job.json>` (một GraphicsJob cho cả hai engine, không ghi đè file, tự verify codec/alpha/số khung).
- HyperFrames không có probe chữ: lấy khung QA từ MOV bằng `gfx_engines frames <mov> <dir> <id> <kind> --like <frames.json của bản Remotion>`, rồi xem bằng mắt.
- Pilot Jakarta: Remotion nhanh hơn 1,5–1,9 lần; HyperFrames ít RAM hơn ~20% với hero SVG. Import Premiere cho MOV HyperFrames chưa kiểm.
