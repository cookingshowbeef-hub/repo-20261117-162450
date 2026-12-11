# Graphics Architecture Upgrade V3: audit và kế hoạch

Ngày 07/12/2026. Trạng thái: **chờ người dùng duyệt** (chưa sửa code nào).

Phạm vi đã đọc:
- `templates/remotion/src/` (Film.jsx 491 dòng, Overlays.jsx 452, index.jsx, style.js, style.json), `render_ov.mjs`;
- `docpipe/overlays.py`, `style.py` (`gfx`, `write_gfx`, `sync_fonts`), `premiere.py` (track V4), `resolve.py` (`ov_file`), `doc.py gfx` (`changed_stills`, `review_sheet`);
- phim 20 Jakarta: `overlay_spec.py`, `Jakarta.jsx` (432 dòng), `style.json`, `film.json`, `overlays.json`, 4 ảnh duyệt `_review_N.jpg`;
- thống kê `overlay_spec.py` của mọi phim 10–20.

Film.jsx và Overlays.jsx của Jakarta giống hệt bản trong engine. Jakarta chỉ thêm `Jakarta.jsx` và một dòng trong `index.jsx`.

---

## 1. Kết quả audit

### 1.1 Đường đi của một đồ họa (giữ nguyên ở V3)

```
overlay_spec.py OV (gfx, kind, [beats], end, props)
  → overlays.py: neo chữ vào words.json → 05_Renders/overlays.json {id, kind, start, end, p:{...props, dur, at[]}}
  → style.py write_gfx: style ← film.json gfx → 06_Graphics/remotion/src/style.json
  → render_ov.mjs: mỗi overlay một Composition "Gfx" → render/ov/<id>_<kind>.mov (ProRes 4444, alpha)
  → premiere.py: track V4, tìm file bằng ov_file() (bản .vN.mov mới nhất), dài theo p.dur
```

Đặc điểm:
- Mỗi đồ họa là một file riêng: sửa một cái chỉ render lại cái đó (`gfx G07`).
- `gfx stills` băm props + toàn bộ `src/`, nên sửa một file JSX làm mọi khung render lại.
- Không có registry thật: `index.jsx` tra `FILM[kind] || OVERLAYS[kind] || JAKARTA[kind]`, không thấy thì nền magenta.

### 1.2 Phân loại component

| Nhóm | Component | Nhận xét |
|---|---|---|
| **Layout cố định**, style chỉ đổi chữ/font/màu/opacity | title, end_text, stamp, define, stat, words, quote, list, checks, split_labels, split, bars, records, timeline, process | Mỗi cái một bố cục duy nhất. Tùy chọn chỉ là cờ màu (`red`, `accent_last`) hoặc cỡ chữ (`size`). |
| **Có biến thể thật**, nhưng ít | chapter (`small`: thẻ góc trái thay vì giữa màn hình), lower (`side` trái/phải) | 2 bố cục mỗi cái. |
| **Nhiều tùy chọn, cùng một ngôn ngữ hình** | map (region, overlay trượt, lines, isobars, counter, fullframe), cross của Jakarta (8 `mode`) | map chỉ có một kiểu vẽ: đất phẳng `LAND`, viền 1 px, chữ Jost. 8 mode của cross dùng chung một hình học (4 dải ngang + 6 hộp nhà); chỉ thêm ống kính phóng to và mũi tên. |
| **Viết riêng cho một phim, nằm trong thư viện chung** | Oymyakon: tod, daylight, bowl, thermo, engine, permafrost, threshold, body, range, loop. Pagpag: etym, daybook, parking, equation, clock, reloc | Chữ và nhãn viết cứng ("Oymyakon", "cold air is heavy", "too far from any job", "A PARKING SPACE"). Mọi phim mới chép theo 16 component này dù không dùng. |

**Lặp lại giữa các phim** (đếm trên 10 phim có `overlay_spec.py`):

| kind | số lần | số phim |
|---|---|---|
| list | 83 | 7 |
| words | 72 | 7 |
| stat | 63 | 6 |
| map | 51 | 7 |
| lower | 48 | 8 |
| chapter | 38 | 7 |
| define | 35 | 8 |
| split_labels | 25 | 7 |
| stamp | 16 | 6 |
| title, end_text | 8 | 8 |

Đây là phần lõi cần thành component thích nghi. Mọi kind còn lại chỉ dùng ở 1–2 phim.

**Jakarta: 60 đồ họa (47 chung, 13 riêng), 649,6 s trên màn hình**
- 13 đồ họa riêng (cross 7, fig 2, wall, insar, ruler, relsea) chiếm **270,8 s, tức 42% thời lượng đồ họa**.
- 47 đồ họa chung chiếm 378,8 s, gồm words 16 cái / 94 s, list 7 / 124 s, chapter 8 / 30 s, lower 7 / 34 s, map 5 / 62 s.
- 16 thẻ `words` (27% số đồ họa) gần như nhắc lại lời dẫn. Ví dụ:
  - a4_12 "It is different from a sudden sinkhole..." → "Not a sudden sinkhole.";
  - a2_20 → "The weight of buildings / is not the whole story."

### 1.3 Thuộc tính style: cái nào thật sự được dùng

| Thuộc tính | Renderer dùng? |
|---|---|
| `gfx.palette.{text, dim, accent, accent_text, danger, danger_text, warm, bg, land, sea}` | Có (qua `style.js` → PAL) |
| `gfx.fonts.{sans, serif, mono}` (+ `files`, `fonts_vi`) | Có |
| `gfx.motion.{ease_out, ease_inout, rise.dy/blur/len, tracking}` | Có |
| `gfx.text_shadow`, `gfx.grain`, `gfx.scrim` | Có |
| `notes.graphics`, gồm tỷ lệ "map-explainer 40% / satellite-briefing 35% / dark-documentary 25%" của Jakarta | **Không.** Chỉ là văn xuôi cho Claude đọc. Không đoạn code nào đọc hay đo tỷ lệ này, nên con số trong HANDOVER chưa từng được kiểm. |
| `rules.gfx_per_min` | Chỉ `lint` và `overlays` (đếm), không ảnh hưởng hình |
| Style tham khảo Lemo (`PHIEU_PHIM.md`) | **Không.** Chỉ ảnh hưởng gián tiếp qua cách Claude viết `Jakarta.jsx` |
| Layout variant, thang cỡ chữ / thứ bậc, lề / lưới / khoảng cách, nền, mật độ, chiều sâu, ánh xạ reference | **Chưa có khóa nào.** Tất cả viết cứng trong JSX |

Viết cứng trong 3 file JSX của Jakarta:
- khoảng 30 mã hex và 116 `rgba(...)`: màu băng `rgba(111,174,219,…)` của netflix-cold nằm thẳng trong map, cross, wall; màu ngà Pagpag `rgba(238,231,219,…)` nằm trong list/timeline/process;
- khoảng 110 giá trị `fontSize`;
- khoảng 97 vị trí tuyệt đối (`left: 120`, `top: 300`…).

Vì thế, đổi style chỉ đổi màu chính, font và độ mượt chữ trồi; bố cục giữa các phim y hệt nhau. Các primitive `Env`, `Rise`, `Rule`, `Kicker`, `Scrim*`, `k()` được chép **3 lần** (Film, Overlays, Jakarta) và đã lệch nhau: Rule của Overlays có đổ bóng, của Film thì không.

### 1.4 Vì sao đồ họa custom vẫn trông đơn giản

**Renderer không phải nguyên nhân.** Remotion vẽ được ảnh, video, canvas, WebGL/three.js, Lottie; Jakarta không dùng thứ nào. Nguyên nhân nằm ở quy trình và tài nguyên:

1. **Không có bước thiết kế.** 6 component của `Jakarta.jsx` được viết thẳng thành SVG trong một session chặng 3 (Sonnet), không storyboard, không khung tham khảo, không thu thập asset. Style tham khảo chỉ tồn tại thành một câu văn ("dark-documentary scan-and-echo") lúc viết code.
2. **Không có asset.**
   - Ngoài `geo/java.json` và `geo/indo.json` (Natural Earth cỡ quốc gia), mọi thứ là hình cơ bản: nét 1,5–2 px, mảng màu opacity 0,05–0,26.
   - Không DEM, không ảnh vệ tinh, không texture, không dữ liệu thật.
   - Kết quả: bản đồ G04 phóng ×9 trên đường bờ biển cỡ quốc gia ra một khối răng cưa; Jakarta là một đa giác thô.
3. **Bố cục lặp và hụt.**
   - 7 hình cross cùng một khung: 4 dải ngang ở nửa dưới; nửa trên chỉ có tiêu đề và vài dòng chú thích.
   - wall và relsea nằm trong một hộp chữ nhật bo góc chiếm khoảng 30% khung hình: đúng kiểu "hình chữ nhật + đường kẻ + chữ".
4. **Chữ gánh phần giải thích.**
   - Nhãn là chữ in hoa 17–22 px ở 1080p: quá nhỏ, khó đọc trên TV/điện thoại.
   - Mỗi sơ đồ có 2–4 câu chú thích nói bằng chữ điều mà hình lẽ ra phải cho thấy.
5. **Không có chiều sâu.** Không ánh sáng, phối cảnh, lớp tiền/hậu cảnh hay parallax. "Camera" chỉ là trôi 6 px hoặc phóng 6%.
6. **Chuyển động phẳng.** Hầu như chỉ có fade opacity và quét chiều rộng (`k()`). Hạt "nén lại" chỉ là thu khoảng cách lưới, không có mô phỏng.
7. **Không có dữ liệu thật**, nên chữ trên hình phải ghi "schematic, not Jakarta data" (insar) hay "not a subsidence map". Trung thực là đúng; vấn đề là chưa ai đi tìm dữ liệu mở (InSAR, DEM, ảnh vệ tinh) để khỏi phải dùng sơ đồ.
8. **QA quá mỏng.**
   - Mỗi đồ họa chỉ một khung (sau nhịp cuối + 1,6 s), trên nền xám; không xem chuyển động, không so với reference, không kiểm chữ tràn.
   - **Lỗi thật đang nằm trong timeline Jakarta:** thẻ tựa G01 (và phần tựa cuối G90) bị cắt hai bên, vì component Title xếp chữ trên một hàng không xuống dòng (128 px, giãn 0,45 em). Ảnh duyệt chụp ở giây 1,6, lúc các chữ giữa câu chưa hiện, nên không thấy. Kiểm lại bằng một khung ở giây 4,5: chỉ đọc được "E CITY THAT IS SI".

Ghi chú phụ:
- 60 file ProRes 4444 của Jakarta nặng **16 GB**.
- Hash của `gfx stills` tính trên toàn bộ `src/`, nên thêm một file component mới cũng làm render lại mọi khung.

### 1.5 HyperFrames trên máy này

- **Chưa cài.** Không có trong engine, không cài global, không có project nào. Không có Agent Skills của Remotion lẫn HyperFrames trong `~/.claude/skills` (chỉ có doc-gfx-styles, doc-pipeline, vox-director).
- Còn dấu vết đã chạy bằng `npx` ngày 10–19/11/2026: 5 lần render thành công, đã tắt telemetry, có `chrome-headless-shell` trong `~/.cache/hyperframes`. Chưa có code nào trong engine gọi nó.
- npm: `hyperframes` 0.10.17 (heygen-com/hyperframes), cần Node ≥ 22.19 (máy có 26.13.1).
  - Viết HTML (+ GSAP), có lệnh `render`, `lint`, `benchmark`, `doctor`, chế độ batch, và `update` cài cả skills.
  - README chỉ nói xuất MP4; **chưa xác nhận xuất được kênh alpha.** Phải đọc tài liệu đầy đủ trước khi viết adapter (xem 2.5).
- Remotion trong phim: 4.0.x (`@remotion/cli`, `remotion`). ffmpeg 9.0 có sẵn.

---

## 2. Kế hoạch V3 (sau khi người dùng duyệt)

Nguyên tắc:
- phim cũ giữ nguyên, kể cả bản `src/` riêng của chúng;
- engine chỉ đổi `templates/` cho phim mới, và `docpipe/` theo kiểu tương thích ngược;
- Jakarta chỉ làm trên bản sao `06_Graphics/V3_pilot/`;
- không chạy `premiere`, không đụng timeline, giọng, nhạc, footage.

### 2.1 Thư viện chung + component thích nghi (làm trước)

```
templates/remotion/src/
  lib/core.jsx          một bản duy nhất của Env/Rise/Rule/Kicker/Scrim/Grain/k + useFit (tự co chữ, báo tràn)
  lib/resolve.js        Style Resolver (2.2)
  lib/registry.js       family → {variants, default, supports[]}; kind cũ → component cũ
  families/chapter.jsx  minimal | cinematic-editorial | geographic | layered | scientific
  families/words.jsx    keyword-reveal | data-reveal | tracked-annotation | conceptual-comparison | visual-definition
  families/list.jsx     standard | comparison | timeline | process | causal-flow | hierarchical
  families/map.jsx      satellite-zoom | terrain | geographic-vector | scientific-data | footage-integrated
  families/lower.jsx    minimal | editorial | geographic | scientific-label
  Film.jsx, Overlays.jsx  giữ nguyên tên kind và hành vi khi không có trường V3
```

- Mỗi variant khác nhau ở **bố cục, cấu trúc hình và kịch bản chuyển động**, không phải màu hay font. Đổi font hay màu không tính là variant mới. Ví dụ với list:
  - `causal-flow`: các nút nối mũi tên, nút sau sinh từ nút trước;
  - `hierarchical`: cây có gốc;
  - `timeline`: trục thời gian có tỷ lệ.
- `map.satellite-zoom` và `map.terrain` cần asset ảnh/DEM (2.6). Khi thiếu asset, component **không tự rơi về vector**: nó báo `NEEDS_ASSET`.
- Sửa Title: `useFit` cho xuống dòng hoặc co chữ, sửa lỗi cắt chữ của G01.
- 16 component một-phim (Oymyakon, Pagpag) vẫn đăng ký để phim nào chép template vẫn chạy, nhưng dời sang `legacy/` và không còn được giới thiệu như thư viện.
- Kiểm thử:
  - render still của mọi đồ họa phim 11 bằng template cũ và mới, so pixel; không có trường V3 thì phải giống hệt;
  - render một bảng mẫu cho mỗi variant.

### 2.2 Style Resolver

- Thêm khối tùy chọn `gfx.design` vào `styles/*.json` (thiếu khối thì giữ hành vi cũ):
  - `family`, `variants` (variant mặc định cho từng nhóm);
  - `type_scale` (thứ bậc chữ), `spacing` (lề, lưới), `background` (footage | plate | texture), `density`, `depth`, `motion_profile`;
  - `references` (reference_id → bộ token).
- Thứ tự đè: mặc định ← `style.gfx` ← `gfx.design` ← token của `reference_id` ← trường của từng đồ họa.
- Kết quả là prop `S` truyền cho **cả component chung lẫn component riêng**. Component riêng của phim import `useStyle()` thay cho hằng số tự đặt.
- Mỗi component khai báo `supports: [...]`. Resolver ghi các token bị bỏ qua vào `06_Graphics/render/gfx_report.json`, và báo cáo cuối liệt kê "thuộc tính X không được component Y hỗ trợ".
- Token tham khảo Lemo là bản chúng ta tự rút ra (số, không chép chữ). File ánh xạ slug → token để ở `~/.docpipe/lemo-styles/tokens/`, ngoài repo công khai. Repo chỉ chứa các family do chúng ta tự đặt tên.
- Không còn viết cứng màu trong component mới. Màu nền và màu chất liệu (đất, nước, sét, cát) thành token `palette.material.*`.

### 2.3 `overlay_spec.py` mở rộng, tương thích ngược

Mọi dạng hàng hiện có vẫn hợp lệ. Có thêm hai dạng:

```python
(26, "cross", [...beats], "^a4_09", dict(mode="pump"), dict(visual_purpose="mechanism", design_level=3, engine="remotion", ...))  # thêm phần tử thứ 6
dict(id=26, type="cutaway", anchor=[...], end="^a4_09", text=..., props=..., visual_purpose=..., layout_variant=..., ...)       # dạng dict
```

- Trường mới, đều tùy chọn:
  - `visual_purpose`, `style_family`, `layout_variant`, `design_level` (1/2/3), `engine` (remotion | hyperframes);
  - `reference_id`, `presentation_mode` (overlay | fullscreen | split), `composition`, `visual_depth`;
  - `asset_requirements`, `animation_beats`, `scientific_source`, `quality_requirements`;
  - `necessity` (2.4).
- Kiểm enum, báo khóa gõ sai. Trường V3 đi vào `overlays.json` ở `meta`, và `p.v3` cho phần component cần.
- Kiểm thử:
  - `DOC_OUT=<tạm> doc.py 11 build` và `lint` trên phim 11 (Oymyakon) và 20;
  - `overlays.json` phải giống hệt bản trước khi sửa (diff).

### 2.4 Kiểm tra "có cần đồ họa không" + mật độ

Trước mỗi đồ họa, ghi `necessity` gồm 4 ý:
- footage đã đủ giải thích chưa;
- đồ họa có thêm kiến thức mới không;
- thay chữ bằng hình, dữ liệu hay cơ chế được không;
- overlay hay toàn màn hình.

`lint` cảnh báo khi:
- đồ họa không có `necessity`;
- chữ trên hình trùng lời dẫn quá ~60% (so từ với `words.json`), vì thẻ `words` nhắc lại lời dẫn là trường hợp phổ biến nhất ở Jakarta;
- thẻ chỉ có chữ vượt tỷ lệ trần.

Luật này sẽ ghi vào `KE_HOACH_HINH.md` và `QUY_TRINH.md` mục 5.

**Xung đột với luật 2,5–3 đồ họa/phút của `netflix-cold`** (người dùng chốt 18/11/2026). Đề xuất (cần người dùng chọn):
- **A (khuyên dùng):**
  - `gfx_per_min` thành khoảng mềm [1,8, 3,0];
  - lint chỉ đếm đồ họa qua bước kiểm tra cần thiết;
  - thêm `rules.text_card_max = 0.15` (thẻ chỉ có chữ tối đa 15% số đồ họa);
  - phần thời gian trống để cho b-roll hoặc cho Hero dài hơn. Không đếm Hero hai lần để đạt chỉ tiêu.
- **B:** giữ 2,5–3/phút, nhưng phần thêm phải là đồ họa thích nghi (map, dataviz, so sánh), không phải thẻ chữ. Tốn công hơn, dễ thành đồ họa thừa.

### 2.5 Ba cấp sản xuất + Hero thiết kế trước

- Cấp 1 tái sử dụng: title, lower, chapter, nhận diện kênh. Cấp 2 thích nghi: map, list, dataviz, so sánh, định nghĩa, editorial. Cấp 3 Hero: cơ chế khoa học, mặt cắt, kỹ thuật, cảnh giải mã chính.
- `film.json` có `"gfx_heroes": [26, 33, ...]` chọn từ đầu chặng 3. Không đặt tỷ lệ cứng.
- Mỗi Hero có `06_Graphics/heroes/<id>/HERO_SPEC.md` **trước khi viết JSX**. Mẫu ở `templates/code/HERO_SPEC.md`, gồm:
  - nội dung khoa học + nguồn, reference;
  - góc nhìn, bố cục, chủ thể;
  - các lớp không gian, hình khối, texture, thứ bậc chữ;
  - các bước animation, mốc đồng bộ lời.
- Tài liệu ghi rõ: không bắt đầu từ hình chữ nhật + đường kẻ + chữ; "cinematic" không có nghĩa mặc định là nền tối + chữ mảnh.
- Không tự rơi về template. Layout không đạt reference thì thử lần lượt:
  1. sửa bố cục;
  2. thêm asset;
  3. sửa animation;
  4. thử engine khác;
  5. render lại preview.

  Vẫn không đạt thì đánh `NEEDS_REVIEW` trong `meta.qa` và báo cáo.

### 2.6 HyperFrames + adapter

1. Cài CLI vào `templates/hyperframes/` (package.json, ghim 0.10.17), không cài global. Chạy `hyperframes doctor`.
2. Cài **Agent Skills chính thức** của Remotion và HyperFrames vào `~/.claude/skills`, rồi ghi bước cài vào `SETUP_CLAUDE.md`.
3. Đọc tài liệu đầy đủ (hyperframes.heygen.com) về xuất alpha, fps, độ phân giải, font cục bộ, chế độ batch.
4. Adapter `docpipe/gfx_engines.py`. Cả hai engine nhận **cùng một GraphicsJob JSON** gồm:
   - id, duration, fps, kích thước;
   - đường dẫn asset;
   - token style đã resolve, reference;
   - `at[]` (đồng bộ lời);
   - đường dẫn output, alpha.

   Remotion đọc qua `render_ov.mjs` như cũ. HyperFrames dùng một template HTML đọc job JSON, timeline GSAP tua theo frame.
5. Output luôn là `<id>_<kind>.mov` ProRes 4444 có alpha, để `premiere.py` không đổi gì. Nếu HyperFrames không xuất alpha trực tiếp: render chuỗi PNG nền trong rồi ghép ProRes bằng ffmpeg. Đây chỉ là file trung gian của một đồ họa, không phải render phim cuối.
6. Engine chọn theo từng đồ họa (`engine`). Remotion vẫn là mặc định. HyperFrames chỉ thử cho Hero và editorial thích nghi.

### 2.7 Pilot Jakarta: 5 đồ họa × A/B/C

| Pilot | Đồ họa gốc (A) | Lời dẫn | Thời lượng |
|---|---|---|---|
| Mặt cắt kè biển | G06 `wall` | a1_10–a1_11 | 11,4 s |
| Khai thác nước ngầm | G22 `cross` mode drain | a3_16–a3_19 | 22,6 s |
| Nén chặt trầm tích | G26 `cross` mode pump | a4_05–a4_09 | 26,7 s |
| InSAR | G33 `insar` | a5_03–a5_06 | 25,3 s |
| Bản đồ địa lý Jakarta | G04 `map` | a1_04–a1_05 | 9,1 s |

- A dùng file MOV đang có, không render lại; chỉ trích khung để so.
- B (Remotion thiết kế lại) và C (HyperFrames) dùng chung `spec.json`: reference, visual spec, dữ liệu, asset, duration, `at[]`, tiêu chí chấm.
- So A với B để thấy lợi ích của thiết kế; B với C để thấy lợi ích của engine.
- Thư mục: `20…/06_Graphics/V3_pilot/{remotion_v3, hyperframes, specs, A, B, C, qa}`. Bản gốc `06_Graphics/remotion` và `render/ov` không bị đụng.

**Asset cần tải** (dữ liệu mở; cần người dùng đồng ý tải):
- đường bờ biển, sông, ranh giới hành chính Jakarta từ OpenStreetMap (Overpass, ODbL);
- DEM Copernicus GLO-30 cho vùng Jakarta;
- ảnh vệ tinh Sentinel-2 không mây (EOX s2cloudless 2016, CC BY 4.0, hoặc một cảnh Copernicus Sentinel-2 L2A);
- interferogram COMET-LiCSAR của một frame phủ Jakarta, nếu có bản mở. Không có thì InSAR vẫn là minh họa và ghi rõ trên hình.

Số liệu chỉ lấy từ `FACT_CHECK.md` (Abidin et al. 2011; Handika et al. 2024). Nguồn ghi vào `scientific_source`.

### 2.8 QA hình ảnh

`tools/gfx_qa.py <thư mục> <id...>`:
- khung ở 0/25/50/75/~100% → contact sheet cho mỗi đồ họa, A/B/C đặt cạnh nhau;
- proxy H.264 nhỏ để xem chuyển động (chỉ để duyệt);
- kiểm chữ tràn hoặc bị cắt (`useFit` báo qua console → log), so timecode `at[]` với mốc lời.

Phiếu chấm 1–5 cho 7 tiêu chí: bám reference, bố cục, độ rõ khoa học, chữ dễ đọc, chiều sâu và độ hoàn thiện, chuyển động, đồng bộ lời.
- PASS cần đủ cả hai điều kiện:
  - không lỗi chặn: sai khoa học/dữ liệu, chữ bị cắt, sai timecode, thiếu asset;
  - độ rõ khoa học, chữ dễ đọc và đồng bộ lời đều ≥ 4.
- Không PASS dựa trên tên style hay file JSON.

Đo hiệu năng: `tools/gfx_bench.py` bọc lệnh render, ghi thời gian render và RAM đỉnh của cả cây tiến trình (psutil).

### 2.9 Điểm dừng duyệt mẫu (mục 12)

Sau 2.1–2.8, render bộ mẫu:
- chapter card;
- words / visual definition;
- list thích nghi;
- bản đồ địa lý;
- scientific cutaway;
- satellite briefing.

Mỗi mẫu có contact sheet + proxy chuyển động, cùng 5 pilot A/B/C. **Dừng chờ người dùng duyệt**, duyệt xong thì khóa mẫu. Phần nhận diện kênh (title, chapter, lower) giữ nhất quán giữa các phim. Đồ họa khoa học đổi bố cục theo nội dung nhưng dùng chung design system.

### 2.10 Báo cáo cuối (mục 13)

`06_Graphics/V3_pilot/V3_REPORT.md`, gồm:
- số đồ họa theo cấp (tái sử dụng / thích nghi / custom);
- độ phủ style theo số lượng và theo thời lượng trên màn hình (đếm từ `meta`, không đổi nhãn để đạt tỷ lệ);
- layout variant thực dùng, engine thực dùng, độ phủ reference;
- thuộc tính style không được hỗ trợ;
- thời gian render, RAM đỉnh;
- kết quả QA và các mục `NEEDS_REVIEW`.

### 2.11 Thứ tự, an toàn, chi phí

Thứ tự thực hiện:
1. 2.1 + 2.2, kiểm thử trên phim 11;
2. 2.3 + 2.4, lint/build phim 11 và 20 vào thư mục tạm;
3. tài liệu chặng 3;
4. 2.8 (công cụ QA);
5. 2.6 (HyperFrames);
6. 2.7 (pilot);
7. 2.9: dừng duyệt mẫu.

An toàn:
- Không commit/push nếu người dùng chưa yêu cầu. Các thay đổi chưa commit của session Muse giữ nguyên.
- Skill sửa trong repo thì chép sang `~/.claude/skills/`.
- Rollback:
  - engine: `git diff` / `git checkout -- <file>` trên đúng các file V3 (danh sách ghi trong báo cáo);
  - Jakarta: xóa thư mục `V3_pilot` là trở về như cũ (chỉ xóa khi người dùng đồng ý).

Chi phí:
- Dung lượng: pilot thêm khoảng 2–4 GB ProRes (B và C, 5 đồ họa).
- Không tốn credit API. HyperFrames chạy cục bộ, telemetry đã tắt.

**Lỗi G01/G90 của Jakarta (việc riêng, cần người dùng đồng ý):** sau khi sửa Title, render G01 và G90 thành `G01_title.v2.mov` / `G90_end_text.v2.mov` (engine tự chọn bản `.vN` mới nhất; file cũ giữ nguyên), rồi xuất `timeline_v2.xml`. Nếu người dùng chưa muốn đụng phim Jakarta thì chỉ ghi vào báo cáo.
