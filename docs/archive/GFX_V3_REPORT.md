# Báo cáo nâng cấp đồ họa V3 (07/12/2026)

Theo `GFX_V3_AUDIT.md` và các quyết định đã duyệt. Dừng ở bước **11: chờ duyệt template**. Chưa chạy Yellowstone. Chưa commit.

Mức độ chắc chắn dùng trong báo cáo:
- **ĐÃ KIỂM**: chạy thật và đo, hoặc xem khung hình.
- **NOT_VERIFIED**: chưa kiểm được, có ghi lý do.

## 1. Tóm tắt

| Bước | Kết quả | Bằng chứng |
|---|---|---|
| 1. Sao lưu | Jakarta gốc không bị sửa. Mọi thử nghiệm nằm trong `06_Graphics/V3/` và thư mục tạm | 05_Renders, render/ov và src gốc giữ nguyên |
| 2. Title (G01/G90) | `G01_title.v2.mov`, `G90_end_text.v2.mov`, `timeline_v2.xml`. Bản cũ giữ nguyên | diff timeline: chỉ khác 2 tham chiếu file + tên sequence |
| 3. Style Resolver | `lib/resolve.js` + `gfx.design` trong 4 preset: token đổi bố cục thật | 4 preset × 30 graphic: cấu trúc khác nhau rõ (`_v3_work/variants/`) |
| 4. Thư viện adaptive | 4 family (words, list, map, lower) + chapter, 25 biến thể ghi trong `registry.json` | khung QA 4 preset, probe sạch blocker |
| 5. overlay_spec | dòng OV nhận phần tử thứ 6 (meta). Dòng cũ build ra y hệt | phim 11, ocean_hunters, jakarta: overlays/edit/timeline giống từng byte |
| 6. Design planning | `docs/DO_HOA_V3.md`, `templates/code/HERO_SPEC.md`, lint (`docpipe/gfxplan.py`) | lint Jakarta in số liệu mật độ |
| 7. Font + asset mở | 15 họ font OFL, `FONTS.json` đọc từ file font; `geo_assets.py` (OSM, Copernicus DEM, Sentinel-2) | bộ `jakarta_bay` có meta.json |
| 8. QA hình | probe trong trình duyệt + `gfx_qa.py` (sheet, diff, check, compare, proxy) | QA tìm ra lỗi thật (xem mục 5) |
| 9. HyperFrames | 0.10.17 ghim phiên bản; adapter `docpipe/gfx_engines.py` | alpha, tính tất định, 4K, font: đã đo (mục 4) |
| 10. Pilot A/B/C | 5 graphic Jakarta × 3 bản; sheet so sánh, proxy, số đo | mục 3 |

## 2. File đã sửa / tạo

**Engine** (`03. Doc Pipeline - Quy trình Phim tài liệu/`)

`templates/remotion/src/`:
- `lib/resolve.js` (Style Resolver):
  - thêm token density và hierarchy;
  - thêm slot `display`/`text`;
  - báo FONT_MISSING khi slot không có font.
- `lib/fit.js`, `lib/FitText.jsx`: luật xuống dòng theo dấu ngăn chỉ áp cho tiêu đề.
- `lib/qa.js`: bỏ qua `data-bleed`.
- `style.js`: thêm `FAMILY.display` / `FAMILY.text`.
- `families/` mới:
  - `words.jsx`, `list.jsx`, `map.jsx`, `lower.jsx`, `registry.json`;
  - sửa `kit.jsx`, `chapter.jsx`, `index.js` (cache wrapper, chọn biến thể, UNKNOWN_VARIANT).

`templates/remotion/` khác:
- `qa_frames.mjs`: thêm UNKNOWN_VARIANT.
- `public/fonts/`: 15 họ OFL và `FONTS.json`.

`docpipe/`:
- `style.py`:
  - `write_gfx` bỏ `design` và các slot mới cho src cũ, nên style.json của phim cũ không đổi;
  - `check` gọi `gfxplan.stats`.
- `overlays.py`: thêm meta ở phần tử thứ 6 (kiểm enum, đổi beat ra giây, ghi vào `p.v3`).
- Mới:
  - `gfxplan.py`: lint meta, mật độ, thẻ chữ lặp lời;
  - `gfx_engines.py`: adapter Remotion/HyperFrames, verify, khung QA từ MOV.

`styles/`:
- `netflix-cold.json`, `warm-vintage.json`, `clean-explainer.json`, `noir-crime.json`: thêm khối `gfx.design` và font display/text, chèn tay để giữ nguyên bố cục file.
- `netflix-cold` và `_template`: thêm luật `content_gfx_per_min` [1.8, 3.0] và `echo_cards_max` 0.15.

`tools/` mới:
- `font_index.py`;
- `geo_assets.py`: mosaic Sentinel-2 có hòa trộn mềm vùng chồng lấn, tùy chọn `--width`;
- `gfx_qa.py`;
- `gfx_bench.py`.

Tài liệu:
- `docs/DO_HOA_V3.md` (mới);
- `docs/GFX_V3_REPORT.md` (file này);
- `docs/KE_HOACH_HINH.md`: thêm một dòng trỏ sang DO_HOA_V3;
- `templates/code/HERO_SPEC.md` (mới);
- `claude/skills/doc-pipeline/SKILL.md`: thêm một dòng bảng, đã chép sang `~/.claude/skills/`.

`templates/hyperframes/` mới:
- `package.json` ghim hyperframes 0.10.17 và gsap 3.14.2;
- `node_modules` (không đưa vào repo).

**Ngoài repo**
- `~/.claude/skills/`: các skill chính thức remotion-best-practices, remotion-render, remotion-maps (remotion-dev/skills @10b5cd07), hyperframes, hyperframes-cli (tag v0.10.17). Mỗi skill có `PINNED.md`.
- Thư viện dữ liệu mở `../04. Geo Assets - Thư viện dữ liệu mở/jakarta_bay/`:
  - DEM, hillshade, relief, OSM (bờ biển, sông, kênh, đê), Sentinel-2;
  - `meta.json`: nguồn, giấy phép, ngày chụp, bbox.
  - Bản Sentinel-2 cũ (1920 px, có đường nối) chuyển vào `_prev/`.

**Dự án Jakarta** (không sửa file gốc, chỉ thêm mới)
- `06_Graphics/render/ov/G01_title.v2.mov`, `G90_end_text.v2.mov`.
- `05_Renders/premiere/timeline_v2.xml`.
- `06_Graphics/V3/`:
  - `rv3/`: bản sao Remotion V3 có `custom/JakartaV3.jsx`;
  - `specs/PILOT_SPECS.md`;
  - `qa/`;
  - `pilot/` gồm B, C, sheet so sánh, `bench.jsonl`.

## 3. Pilot A/B/C (5 graphic Jakarta)

- A = Remotion gốc (khung QA của bản đang dùng).
- B = Remotion V3 (token netflix-cold + hero cấp 3).
- C = HyperFrames.

B và C dùng chung spec (`V3/specs/PILOT_SPECS.md`), dữ liệu, thời lượng, beat, độ phân giải và một vòng sửa.

### 3.1 Đo render (1920×1080, 30 fps, ProRes 4444 có kênh alpha, cùng máy)

| Graphic | Bản | Giây phim | Khung | Verify | Thời gian render (s) | RAM đỉnh (MB) | MOV (MB) |
|---|---|---|---|---|---|---|---|
| G04 map | B | 9.11 | 273 | OK | 66.3 | 3137 | 1197 |
| G04 map | C | 9.11 | 274 | OK | 85.3 | 4347 | 995 |
| G06 đê biển | B | 11.38 | 341 | OK | 17.9 | 2497 | 263 |
| G06 đê biển | C | 11.38 | 342 | OK | 29.1 | 1994 | 237 |
| G22 lỗ rỗng | B | 22.61 | 678 | OK | 28.4 | 2715 | 285 |
| G22 lỗ rỗng | C | 22.61 | 679 | OK | 48.1 | 2141 | 266 |
| G26 nén sét | B | 26.67 | 800 | OK | 31.1 | 2599 | 296 |
| G26 nén sét | C | 26.67 | 801 | OK | 51.8 | 2253 | 275 |
| G33 InSAR | B | 25.31 | 759 | OK | 34.6 | 2872 | 332 |
| G33 InSAR | C | 25.31 | 760 | OK | 53.4 | 2063 | 325 |

**Remotion và HyperFrames**
- Remotion nhanh hơn 1,5–1,9 lần.
- Với hero vẽ bằng SVG, HyperFrames dùng ít RAM hơn khoảng 20%. Với G04 (ảnh vệ tinh 5760 px) thì ngược lại: 4,3 GB so với 3,1 GB.
- G04 render lâu ở cả hai bản vì ảnh nguồn 41 MB. MOV ~1 GB vì ảnh vệ tinh nhiều chi tiết.

**Kiểm tra từng file**
- Mọi file đều qua `gfx_engines.verify`: codec, kênh alpha, cỡ khung, fps, số khung.
- Hero là toàn màn hình (đục). Kênh alpha chỉ trong suốt ở đoạn mờ vào và mờ ra.
- Ghi chép bench: `V3/pilot/bench.jsonl` (lần 1 trước khi sửa: `bench_run1.jsonl`).

### 3.2 Chất lượng (xem khung + proxy; đánh giá của Claude, cần người dùng duyệt)

| Graphic | A (gốc) | B (Remotion V3) | C (HyperFrames) |
|---|---|---|---|
| G04 | Bản đồ sơ đồ (đa giác tô màu). Không có ảnh thật | **Ảnh Sentinel-2 thật**, có ngày chụp và dòng nguồn, camera đẩy vào Muara Baru. Nhãn nhỏ ở góc dưới trái, vòng định vị mờ | Cùng ảnh, cùng camera. Vòng định vị có xung và đường dẫn tới nhãn đặt cạnh mục tiêu: **rõ hơn B**. B dùng biến thể family chung, C soạn riêng |
| G06 | Thẻ nhỏ giữa khung, đất phía sau không chuyển động | Mặt cắt toàn khung. Đất hạ dần xuống dưới vạch mực nước, có mũi tên kích thước, nhà và người làm tỉ lệ | Giống B (cùng spec). Sóng rõ hơn |
| G22 | Nét wireframe, nhiều chữ lặp lời dẫn | Chất liệu (cát, nước, bê tông). Cửa sổ phóng to: nước rút khỏi lỗ rỗng, đồng hồ áp suất giảm, mũi tải | Như B. Câu thân dài xuống 2 dòng (chữ to hơn B), vẫn trong khung |
| G26 | Nét wireframe | Hạt sét xoay dẹt, rồi lớp mỏng lại, mặt đất hạ, có thước đo. Đồng hồ đặt trong tầng chứa nước | Như B |
| G33 | Đã có vân giao thoa, ghi "schematic, not Jakarta data", câu "one fringe = half wavelength" | Nhãn SCIENTIFIC ILLUSTRATION, hai lượt bay, sóng lệch pha, Δ, thành phần thẳng đứng, bản đồ minh họa có thang "ổn định → lún" | Như B |

**Nhận xét chung**
- B/C hơn A ở dữ liệu thật (G04), ở chuyển động kể đúng storyboard và ở chất liệu.
- **G33: A giải thích khoa học tốt hơn** (khái niệm vân / nửa bước sóng). B/C chưa có khái niệm này, vì vậy G33 B/C là **NEEDS_REVIEW**: nên thêm một nhịp "một vòng màu = nửa bước sóng".
- **Các hero B/C là toàn màn hình (đục)**, còn A là overlay hoặc thẻ. Thay A bằng B/C sẽ che b-roll ở đoạn đó: đây là quyết định dựng, cần người dùng chọn.
- B và C gần như tương đương về hình (cùng spec, cùng token). Khác biệt nằm ở công cụ:
  - Remotion có probe chữ/font tự động và nhanh hơn;
  - HyperFrames viết bằng HTML/GSAP, cần tự lo QA chữ.
- **Ngân sách sửa không hoàn toàn bằng nhau:**
  - B: 2 vòng sửa bố cục (nhãn đè, thang màu, SAFE_AREA, nền chữ hiện sớm);
  - C: soạn sau, từ spec đã sửa, rồi 1 vòng (sóng hụt, nền mờ vào, chú thích đè mũi tên).
  - C được lợi từ các phát hiện của B.
- **Đề xuất:**
  - giữ Remotion làm chính;
  - HyperFrames chỉ dùng khi bố cục thuần HTML/CSS dễ hơn hẳn, và khi chấp nhận QA chữ bằng mắt.

### 3.3 File để xem

| Nội dung | Đường dẫn |
|---|---|
| Sheet so sánh A/B/C | `06_Graphics/V3/pilot/compare_G04.jpg`, `compare_G06.jpg`, `compare_G22.jpg`, `compare_G26.jpg`, `compare_G33.jpg` |
| Proxy H.264 nền caro | `06_Graphics/V3/pilot/proxy/B_*.mp4`, `C_*.mp4` |
| MOV | `06_Graphics/V3/pilot/B/mov/`, `C/mov/` (không nằm trong `render/ov` của phim) |
| Nguồn | B: `V3/rv3/src/custom/JakartaV3.jsx` + `pilot/B/overlays.json`. C: `pilot/C/build_c.py` → `pilot/C/<Gid>/index.html` |


## 4. HyperFrames: kết quả đo (thử nghiệm)

Composition thử: lower third 6 s, 1920×1080, 30 fps, nền trong suốt, League Spartan + Inter (`_v3_work/hf_test`).

| Hạng mục | Kết quả |
|---|---|
| Codec / alpha | ProRes 4444 `yuva444p12le`. **Alpha có thật**: khung giữa 91,5% điểm ảnh trong suốt; xuất png-sequence ra RGBA |
| Tất định | 2 lần render: 180/180 khung giống nhau từng điểm ảnh (sai khác tối đa 0) |
| 1080p / 4K | 1920×1080 ✓; `--resolution landscape-4k` → 3840×2160 ✓, 180 khung, 30 fps |
| Thời gian / RAM | 1080p 21–34 s, đỉnh 2,7 GB; 4K 47 s, 3,4 GB; png-seq 21 s, 2,6 GB |
| Font | `@font-face` file cục bộ hiển thị đúng (xem khung) |
| Số khung | HyperFrames làm tròn lên: graphic 11,38 s ra 342 khung, Remotion 341. Lệch 1 khung, adapter chấp nhận ±1 |
| Import Premiere | **NOT_VERIFIED**: Claude không mở Premiere. Cùng codec/pix_fmt với MOV Remotion mà Premiere đang import tốt, nên khả năng cao là được, nhưng chưa thử |
| Lint | 0 lỗi. 1 cảnh báo "nên tách sub-composition" (chỉ ảnh hưởng chỉnh trong app, không ảnh hưởng render) |
| Telemetry | Tắt (`HYPERFRAMES_TELEMETRY=0`, `DO_NOT_TRACK=1`). Không gửi "usage note" |
| Cách gọi | `node node_modules/hyperframes/bin/hyperframes.mjs`: shim `.cmd` của npm hỏng trên đường dẫn tiếng Việt |
| Probe chữ | HyperFrames **không có** probe TEXT_CLIPPED/FONT_MISSING như Remotion. QA bản C chỉ có `gfx_qa check` (pixel) + mắt xem → phần font/tràn chữ là NOT_VERIFIED tự động |

## 5. QA tìm ra gì (lỗi thật, không chỉ "render chạy được")

- Probe chặn Δ trong League Spartan (FONT_MISSING): đã đổi sang Inter, font có glyph này.
- Thang màu InSAR của B ban đầu tô vùng ổn định bằng màu đỏ: đã đổi thành thang "ổn định → lún".
- Bản đồ G04 lộ đường nối giữa hai ô Sentinel-2. Mỗi ô L2A được hiệu chỉnh khí quyển riêng; ảnh 1920 px còn vỡ khi zoom 4×. Đã sửa `geo_assets.py` (hòa trộn mềm, `--width 5760`).
- Nhãn đè lên nhà (G06), đồng hồ đè nhà (G26), nhãn đồng hồ ra ngoài vùng an toàn (G26, SAFE_AREA), nền chữ hiện trước chữ (G26): đã sửa.
- Lỗi có sẵn trong Jakarta, chỉ báo, không sửa:
  - G13/G22/G25/G26/G30: nhãn cross TEXT_CLIPPED ở khung p025;
  - G28: ký tự IPA không có trong Jost;
  - SAFE_AREA ở G14, G15, G33, G38.

## 6. Mật độ (lint Jakarta)

| Loại | Số lượng |
|---|---|
| Graphic nội dung | 43 = 2,1/phút (trong khoảng 1,8–3,0) |
| Identity | 17 (đếm riêng) |
| Thẻ chữ lặp lời dẫn | 22/43 = 51%, **vượt** ngưỡng 15% |

Lint báo cả số lượng lẫn thời lượng trên màn hình. Đây là cảnh báo cho phim mới, không tự sửa Jakarta.

## 6b. Test đã chạy

| Test | Kết quả |
|---|---|
| Hồi quy build: phim 11, ocean_hunters, jakarta (`DOC_OUT` tạm) | overlays/edit/timeline/shots giống baseline từng byte. Lint chỉ thêm số liệu mật độ |
| Hồi quy hình Jakarta (60 graphic × 6 khung, `gfx_qa diff`) | chỉ đổi G01/G90 (cố ý) và G24/G40 (tiêu đề chương vào vùng an toàn) |
| G01/G90 v2: render + `timeline_v2.xml` | MOV ProRes 4444 đúng số khung. Diff XML: chỉ 2 tham chiếu file + tên sequence |
| Tiêu đề dài / ngôn ngữ khác (FitText) | xuống dòng, co chữ tới cỡ tối thiểu, FIT_OVERFLOW khi không vừa |
| 4 preset × 30 graphic (S01–S05, V01–V25) | cấu trúc khác nhau rõ. Probe sạch blocker sau khi sửa |
| Map thiếu asset | khung NEEDS ASSET + MISSING_ASSET (không vẽ tay thay) |
| HyperFrames: alpha, tất định, 4K, png-seq, font | mục 4 |
| Adapter `gfx_engines render` với job G06, cả 2 engine | OK (Remotion 341 khung, HyperFrames 342). Chạy lại cùng version thì từ chối, không ghi đè |
| Pilot: 10 MOV verify + `gfx_qa check` B/C | 10/10 OK, check sạch. Probe B: không blocker |

## 7. Giới hạn còn tồn tại

1. **InSAR thật chưa có**:
   - LiCSAR frame 047D_09652_111009 phủ Jakarta nhưng chỉ có interferogram;
   - bản đồ vận tốc cần chạy LiCSBAS (ngoài phạm vi);
   - G33 vì vậy là **SCIENTIFIC ILLUSTRATION**: lưới trừu tượng, không đặt lên địa lý Jakarta.
2. **Futura** là font thương mại. Bản thay: League Spartan (có chữ Việt). Không có chữ Việt: Archivo Black, Bebas Neue, Cinzel, Jost, Outfit (`FONTS.json` ghi rõ). Phim tiếng Việt dùng `fonts_vi`.
3. **geographic-vector** (bản đồ chỉ có đường) còn yếu: chưa tô đất/nước từ OSM.
4. Bản C không có probe chữ tự động (mục 4).
5. Hero cấp 3 vẫn là code riêng từng phim (`custom/JakartaV3.jsx`): đúng thiết kế, nhưng tốn công cho mỗi phim mới.
6. Số đo thời gian/RAM chạy trên cùng máy, có lúc song song việc khác (tải Sentinel-2), nên chỉ dùng để so sánh tương đối.
7. Import Premiere cho MOV HyperFrames: NOT_VERIFIED.
8. Phim 19 (Italy): `style.json` "sẽ đổi" khi ghi lại. Lỗi có từ trước (đổi `fonts_vi` chưa từng được ghi), không liên quan V3, chưa động vào.

## 8. Chờ duyệt (bước 11)

Cần người dùng duyệt các template trước khi chạy Yellowstone (bước 12):
- chapter cinematic-editorial;
- words visual-definition;
- list (adaptive);
- map satellite-zoom và geographic;
- hero mặt cắt khoa học (G06/G22/G26);
- satellite briefing (G33).

Xem `V3/pilot/compare_*.jpg`, proxy `V3/pilot/proxy/` và `_v3_work/variants/presets_*.jpg`.
