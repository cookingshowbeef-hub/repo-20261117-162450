# Đồ họa V3: đạo diễn trước, code sau (chặng 3a)

Áp dụng cho phim mới có `06_Graphics/remotion/src/lib/resolve.js` (template V3). Phim cũ giữ nguyên cách cũ.

## 0. Ai làm gì (v4.5 — người dùng chốt 16/12/2026)

**Mặc định: Claude (Opus) ở chặng 3a tự đạo diễn, chia subagent code song song, tự duyệt trên B-roll thật và render trọn bộ `.mov` thông suốt.** Không cần chờ mở cửa sổ Antigravity và không dừng giữa chặng 3a chờ người dùng duyệt Vòng 1 (mở khóa cả `chain` lẫn `overnight.py` chạy thẳng `1 → 2 → 3a → 3b`).

Để giữ chất lượng chuẩn T010 / phim 24 và **không bao giờ lặp lại lỗi phim 22 Panama** (1 session Sonnet vừa vẽ vừa tự chấm đại 34 cảnh explainer phẳng), chặng 3a tách rõ vai trò ngay trong phiên Claude:

| Vai trò trong Chặng 3a | Làm |
|---|---|
| **Claude Opus (phiên chính — Graphics Director & Visual Reviewer)** | Chốt Art Direction theo footage (`style lock gfx`, tự đồng bộ `src/style.json`); **đạo diễn đồ họa cả phim** (mục 2: footage trước, visual beat, cách trình bày, brief trong `overlay_spec.py`, storyboard `04_Scripts_Code/heroes/Gnn.md`); chạy `overlays` và kiểm bằng `doc.py <prj> gfxbrief`; chia lô `doc.py <prj> gfxpack --workers 4` cho 3–4 subagent code JSX; gom kiểm bằng **1 lệnh** `doc.py <prj> checkgfx <ids>` + `reviewpack` (+ `runjob <id> --draft` cho cảnh chuyển động nhiều beat); **mở xem trực tiếp các bảng `reviewpack/board_*.jpg` trên B-roll thật**, chấm khắt khe 10 mục Design QA (mục 8), bắt sửa tới khi đạt rồi mới ghi gộp `job G01,G02,... --design-qa PASS --checks all=pass --note "..."`, kiểm `lint`, và chạy `doc.py <prj> runjob <ids>` xuất đủ toàn bộ `.mov` |
| **Subagent của Claude (`Agent` tool, 3–4 luồng song song)** | Mỗi subagent nhận đúng 1 file `06_Graphics/jobs/_packs/shard_NN_*.md`, chỉ viết file riêng `src/custom/<GID>_<kind>.jsx` (`export const EXTRA = {...}`), **không sửa `src/custom/index.js`**, **không gọi Chrome/Webpack/Remotion** (0 MB RAM Chrome), và không tự chấm Design QA |
| **Người dùng** | Không phải duyệt cắt ngang ở giữa chặng 3a; xem và tinh chỉnh tổng thể một lần trên timeline DaVinci Resolve (`05_Renders/review/timeline.fcpxml`, mặc định; hoặc Premiere `timeline.xml` nếu chọn) sau chặng 3b |

**Quy trình thực thi chuẩn trong Chặng 3a (tự hành 100%):**
1. **Đạo diễn & Chia gói (Ngưỡng khuyến nghị 12–22 đồ họa / phim 20–25 phút, tối đa 6–10 custom hero L3/L4):** Viết `overlay_spec.py` + `04_Scripts_Code/heroes/Gnn.md` → `python doc.py <prj> overlays` → `python doc.py <prj> lint` (kiểm cảnh báo vượt ngưỡng 24 đồ họa / 10 hero; tuyệt đối không đẻ 40–50 đồ họa làm nổ context >200k và cháy hạn mức 5h) → `python doc.py <prj> gfxbrief` kiểm tra B-roll V1 nằm dưới và số liệu đối chiếu `FACT_CHECK.md`. Nếu có ≥ 2 custom graphic, chạy `python doc.py <prj> gfxpack --workers 4`.
2. **Code JSX song song:** Mở 3–4 `Agent` subagent (**Sonnet 5.5**, prompt chỉ đọc đúng file `shard_NN_*.md`, 0 Chrome) trong cùng một lượt, mỗi con code đúng các file `.jsx` của shard mình (nếu graphic gắn footage chuyển động thì trích 2–3 khung ffmpeg ra xem tọa độ thật trước khi đặt nút/vùng; nếu bản đồ/địa cầu thì chiếu từ dữ liệu thật Natural Earth / DEM / ảnh vệ tinh, không vẽ tay bờ biển).
3. **Kiểm định gộp & Duyệt bằng mắt thật (CHỈ mở `reviewpack/board_*.jpg`, cấm mở ảnh lẻ):**
   - Chạy **một lệnh** `python doc.py <prj> checkgfx <tất_cả_ids>` → sửa ngay mọi lỗi probe (`TEXT_CLIPPED`, `SAFE_AREA`, `FONT_MISSING`, `FIT_OVERFLOW`, `MISSING_ASSET`) hoặc `CHECK_NUMBERS`.
   - Với các cảnh cơ chế chuyển động phức tạp nhiều beat: chạy `python doc.py <prj> runjob <ids> --draft` để kiểm chuyển động.
   - Chạy `python doc.py <prj> reviewpack` và **mở đọc đúng các bảng gộp `board_*.jpg` (1568px ghép trên B-roll thật — không mở riêng `Gnn_on_footage.jpg` / `Gnn_sheet.jpg` trừ 1 graphic cụ thể đang lỗi)**: kiểm tra không che chủ thể, dấu tiếng Việt không cắt, độ hở nền hợp lý, đúng 10 tiêu chí mục 8 và xem tổng thể cả phim (mục 3.3). Mẫu nào phẳng hoặc lỗi bố cục phải sửa `.jsx` rồi `checkgfx` + `reviewpack` lại.
4. **Chốt QA & Xuất MOV Production:** Ghi `python doc.py <prj> job <ids> --design-qa PASS --checks all=pass --note "..."`, rồi chạy batch `python doc.py <prj> runjob <all_ids>` (2 worker song song, tái dùng ảnh QA từ `checkgfx`, 0 Chrome thừa) xuất đủ 100% `.mov` vào `06_Graphics/render/ov/` trước khi ghi `HANDOVER.md` kết thúc chặng 3a.

> **Chế độ tùy chọn qua Bridge Antigravity (`bridge/`, `AGENT_BRIDGE.md`) — TÁCH 2 PHIÊN 3a-1 / 3a-2 (bắt buộc chống bẫy hết hạn cache 5 phút):**
> Khi người dùng chọn giao Antigravity làm đồ họa, **tuyệt đối KHÔNG ngồi chờ Antigravity trong cùng một phiên Opus** (chờ >5 phút sẽ làm hết hạn Prompt Cache và nạp lại 150k–300k token Opus với giá ×12.5 mỗi vòng!):
> - **Phiên 3a-1 (Đạo diễn & Giao việc — `Opus 5.5`, context < 45k):** Viết `overlay_spec.py` + `heroes/Gnn.md` → `overlays` → ghi **1 `[LỆNH]` duy nhất** giao Antigravity làm trọn bộ tất cả đồ họa (code + `checkgfx` + `reviewpack`), chạy `wake_antigravity.ps1 -Once -Force`, ghi `HANDOVER.md` rồi **DỪNG & ĐÓNG HẲN phiên 3a-1**.
> - **Phiên 3a-2 (Duyệt bảng `reviewpack` — MỞ PHIÊN MỚI TINH bằng `Sonnet 5.5` hoặc `Opus 5.5`, context < 30k):** Khi Antigravity làm xong và xuất sẵn `reviewpack/board_*.jpg`, mở một phiên mới hoàn toàn, chỉ đọc `HANDOVER.md` + `_bridge/scripts/read_bridge.ps1 -Last 2` + mở đúng các bảng `reviewpack/board_*.jpg` (cấm mở ảnh lẻ) → chấm 1 lệnh `job ... --design-qa PASS --checks all=pass` → ghi `[REVIEW]` giao Antigravity chạy `runjob` xuất toàn bộ `.mov`.

## 1. Ba nhóm, ba mức sản xuất

| Nhóm | Mức | Là gì | Ở đâu |
|---|---|---|---|
| A. Identity (tái dùng) | 1 | title, chapter, lower third, end text: giữ nhận diện của phim | `families/chapter.jsx`, `lower.jsx`, Title trong `Film.jsx` |
| B. Adaptive content | 2 | words, list, map: bố cục chọn theo nội dung, token theo style | `families/words.jsx`, `list.jsx`, `map.jsx` (`registry.json`) |
| C. Custom Hero | 3 | đồ họa khoa học/điểm nhấn riêng của phim (cutaway, cơ chế, InSAR...) | Mỗi graphic 1 file `src/custom/<GID>_<kind>.jsx` (`custom/index.js` tự gom), **sau** khi có `04_Scripts_Code/heroes/Gnn.md` |

Không đổi tên một bố cục cũ thành "biến thể mới". Không thay bộ template cố định này bằng bộ cố định khác. Bố cục mới thì soạn mới (mức 3), hoặc thêm biến thể thật vào family (cấu trúc khác, không chỉ màu/chữ).

## 2. Đạo diễn đồ họa (trước `overlays`)

Claude là **Graphics Director**, không phải người điền component. Làm một lượt cho cả phim ở chặng 3a, sau khi có `timeline.json` và footage đã chọn, trước khi viết `overlay_spec.OV`.

### 2.1 Footage trước, đồ họa sau

Footage là nền tảng kể chuyện. Đồ họa chỉ bổ sung điều footage không tự nói được. Với mỗi đoạn lời dẫn, trả lời theo thứ tự:
1. Footage ở đoạn này đã cho thấy gì?
2. Người xem còn **chưa thấy hoặc chưa hiểu** gì? Không có gì thì để footage sạch, không tạo dòng OV. Không thêm đồ họa để đủ mật độ.
3. Điều đó đặt thẳng vào cảnh quay được không (nhãn, số đo, dòng chảy, mặt cắt mở ra trên vật thật)?
4. Chỉ khi không được mới thay footage bằng hình độc lập.

### 2.2 Chia visual beat, không gắn một graphic vào cả đoạn

Một beat là một điều **mới** người xem nhìn thấy: chủ thể đổi, nguyên nhân sang kết quả, số liệu vừa được đọc, góc nhìn đổi. Dựa vào nghĩa của lời, word cue, chuyển động máy, nhịp dựng và cảm xúc của đoạn.

Một đoạn giải thích dài thường là một **chuỗi**, ví dụ: footage thật → nhãn hoặc số đo trên cảnh → mặt cắt mở ra → footage cho thấy kết quả → khoảng nghỉ. Đây là gợi ý, không phải công thức. Chuỗi như vậy là nhiều dòng OV ngắn với footage ở giữa, hoặc một graphic `hybrid`. Graphic dài mà giữ nguyên bố cục rồi lần lượt thay chữ là lỗi đạo diễn.

### 2.3 Cách trình bày (`presentation_mode`)

| Cách | Giá trị | Dùng khi |
|---|---|---|
| A. Clean footage | không có dòng OV | cảnh tự nói được, hoặc cần giữ cảm xúc |
| B. Transparent overlay | `overlay` | chữ, nhãn, số liệu, đường đo trên footage, không che quá mức cần |
| C. Environmental integration | `footage-integrated` | đồ họa bám không gian cảnh: phối cảnh, che khuất, tracking, dòng chảy, footprint |
| D. Partial visualization | `partial` (bố cục cụ thể: `inset`, `split`) | một phần cảnh mở ra mặt cắt, vùng phóng đại, lớp dữ liệu; phần còn lại vẫn là footage |
| E. Fullscreen | `fullscreen` | bản đồ, mô hình, infographic giải thích **tốt hơn** footage |
| F. Hybrid sequence | `hybrid` | một chuỗi liền mạch đi qua footage, mô hình, dữ liệu và quay về footage |

- Không mặc định `fullscreen` hay `split` cho L3/L4. Nửa trên footage, nửa dưới sơ đồ là lựa chọn cuối.
- `plate` cho biết footage ở đâu: `live` (clip của timeline hiện qua alpha), `baked` (footage nhúng trong MOV, dùng khi phải khớp đúng clip), `none`.
- Tracking, phối cảnh, đường đo phải có căn cứ (điểm bám thật, kích thước có nguồn). Không có thì dùng nhãn thường, hoặc mô hình ghi "Schematic".

### 2.4 Chọn phương pháp theo nghĩa của thông tin

Thứ tự: hiểu nội dung → người xem cần thấy gì → phương pháp trực quan hóa → skill và kỹ thuật → cách gắn với footage → family hoặc composition riêng → engine. Không chọn component trước rồi ép nội dung vào.

Gợi ý (không phải mapping cứng): chiều cao → số đo trên cảnh hoặc so tỉ lệ; diện tích → diện tích tỉ lệ, footprint; dân số → pictorial; thời lượng → trục thời gian; vị trí → geospatial; biến đổi → before/after; quy trình → cơ chế từng bước; nhiều yếu tố → sơ đồ hệ thống. Số liệu chỉ cần nhớ con số thì một dòng chữ đẹp là đủ, không ép thành infographic.

Cơ chế khoa học và kỹ thuật: ưu tiên hình dạng, vật liệu, chiều sâu, ánh sáng giúp **phân biệt bộ phận** và cho thấy cơ chế đang chạy, liên hệ được với vật thật. Không mặc định hình hộp địa tầng, ống vector, mặt cắt phẳng, gradient thay vật liệu, vòng tròn lặp lại, hay mũi tên thay cho cơ chế. Schematic hoặc tối giản vẫn dùng được **khi đó là cách rõ nhất** (ghi lý do ở `necessity`), không phải khi thiếu thời gian. Không thêm chi tiết chỉ để trông phức tạp.

### 2.5 Brief nằm trong dòng OV

Phần tử thứ 6 của dòng là brief duy nhất; không tạo file kế hoạch khác. `overlays` kiểm tra, `job <id>` đưa vào `JOB_<id>.json` mục `directing`, worker và [LỆNH] đọc từ đó.

```python
(33, "insar", ["a4_12:satellites"], "+18", {...props...},
 {"visual_purpose": "explain", "design_level": 3,
  "question": "how can a satellite see a street sink by millimetres?",            # câu người xem đang hỏi
  "necessity": "the radar beam and the returned wave are invisible in footage",  # hình cho thấy điều gì mà lời và footage không có
  "footage": "opens from the street shot of a4_12, returns to it on 'sinking'",  # quan hệ với footage trước / dưới / sau
  "presentation_mode": "hybrid", "plate": "live",
  "encoding": "phase shift of the wave = height change",                         # thông tin được mã hóa bằng hình gì
  "composition": "orbit low across the top, city in perspective below, beam links both",
  "animation_beats": {"satellite passes, beam lands": "a4_12:satellites", "wave returns shorter": "a4_13:millimetres"},
  "asset_requirements": ["assets/geo/jakarta_bay/s2_truecolor.png"], "scientific_source": "none: schematic"})
```

| Mức | Brief cần |
|---|---|
| L1 (title, chapter, lower, end) | không cần |
| L2 đơn giản | `necessity` một dòng nếu không hiển nhiên |
| L3/L4 | `visual_purpose`, `question` hoặc `necessity`, `footage`, `presentation_mode`, `encoding` hoặc `composition`, `scientific_source`; dài hơn 12 s thì thêm `animation_beats` (tên beat = điều mới người xem thấy) |
| L4 hoặc L3 phức tạp | thêm storyboard trong `heroes/Gnn.md`; không chép lại phần đã có trong dòng OV |

Cấp L1–L4 phản ánh **nhu cầu giải thích**, không phải số chi tiết. Hero L4 có thể rất ít chi tiết; một số đo đơn giản không cần lên L3 chỉ vì nằm trong phim khoa học. Cấp tự gán chưa đúng thì ghi `design_level` và lý do trong `necessity`.

Phim V3: thiếu mục nào, `job` và `lint` liệt kê; `job <id> --design-qa PASS` không nhận khi brief L3/L4 còn thiếu.

## 3. Nhịp hình và duyệt cấp phim

Mọi con số ở mục này là **gợi ý để xem lại, không phải hạn ngạch**. Không có tỷ lệ footage hay số graphic cố định cho mọi phim.

### 3.1 Thời lượng tham khảo

| Loại | Giây | | Loại | Giây |
|---|---|---|---|---|
| Lower third | 3–5 | | Comparison | 6–15 |
| Title | 4–8 | | Map | 8–20 |
| Chapter | 3–6 | | Scientific process | 12–30 |
| Stat | 4–10 | | Hero sequence | theo nội dung |
| Measurement | 5–12 | | | |

Graphic trên 30 s: xem lại số beat, góc nhìn có đổi không, có thông tin mới không, giữ hình tĩnh bao lâu, quay về footage được không. Không kéo dài để lấp lời dẫn; cũng không cắt ngắn tới mức người xem chưa kịp hiểu cơ chế.

### 3.2 Đa dạng bố cục

Thống nhất: palette, font, motion, Art Direction. Thay đổi theo từng graphic: bố cục, góc nhìn, tỉ lệ, asset, phương pháp, vị trí chữ, chiều sâu, cách chạm vào footage, logic chuyển động. Dùng lại một mô hình hoặc bản đồ để nối mạch chuyện thì tốt, miễn mỗi lần có mục đích riêng, không chỉ đổi tiêu đề và nhãn.

### 3.3 Duyệt cấp phim (Claude, trước khi giao người dùng)

`doc.py <prj> lint` của phim V3 in dòng `directing` và các dòng `review:`:
- tổng thời gian đồ họa, phần trong suốt, phần đục, phần đục có footage nhúng sẵn, phần không có đồ họa;
- cửa sổ đục dài, graphic quá thời lượng tham khảo, chỗ giữ hình lâu;
- cùng family/layout hoặc cùng bố cục liên tiếp, đoạn dài không có khoảng nghỉ, mọi L3/L4 đều toàn màn hình;
- brief còn thiếu.

Engine không biết graphic có đẹp, có che chủ thể, hay hai composition riêng có giống nhau không. Phần đó Claude xem trên contact sheet của cả phim và preview, rồi quyết định: giữ (có lý do), cắt ngắn, chuyển sang B/C/D, hoặc bỏ.

Thẻ chữ lặp lời dẫn (≥ 60% từ đã nói trong ±4 s): mặc định nhắc khi trên 15% số graphic nội dung (`echo_cards_max`).

### 3.4 Engine xử lý footage dưới đồ họa đục (người dùng chốt 10/12/2026)

Lỗi gốc ở phim 22: footage vẫn cắt clip dưới đồ họa đục, người xem thấy chuyển cảnh liên tục. Engine (`edit.py`, `resolve.overlay_coverage`) tự làm:
- đọc alpha của file render mới nhất (4 khung/giây, cache `05_Renders/coverage.json` và cache dùng chung `%USERPROFILE%\.docpipe\cache\coverage_cache.json` để `lint` không phải quét lại từ đầu); đoạn ≥ 98% pixel đục là **cửa sổ đục**; file hỏng/không đọc được thì không cache và rơi về ước đoán;
- bỏ footage dưới cửa sổ đó, thay bằng plate; clip trước giữ tới khi đồ họa vào, clip sau bắt đầu khi đồ họa tắt;
- không cắt clip quanh lúc đồ họa vào hoặc ra (`edit.cut_guard` 0,6 s); không dời được thì báo `cut collides ... - review`;
- chưa render thì ước đoán: `presentation_mode: "fullscreen"`, `plate: "baked"`, hoặc kind trong `full_kinds` khi dòng không khai cách trình bày khác (`overlay`, `footage-integrated`, `partial`, `inset`, `split`, `hybrid`); khi phim V3 đã có MOV đo được trong suốt hoàn toàn thì không chèn plate.

**Alpha đục không đồng nghĩa mất footage.** MOV nhúng footage vẫn kể bằng hình thật: khai `plate: "baked"` để báo cáo tách riêng. Ngược lại, overlay trong suốt vẫn có thể che mất chủ thể: chỉ nhìn ảnh ghép mới biết.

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

**Máy kiểm** (không có nghĩa là PASS):
- khung 0/25/50/75/~100% + khung nhiều chữ nhất (`peak`) → `sheet`;
- `check`: blocker `TEXT_CLIPPED`, `FIT_OVERFLOW`, `FONT_MISSING`, `MISSING_ASSET`, `UNKNOWN_VARIANT`; cảnh báo `SAFE_AREA`, cạnh cứng ở mép khung. Phần cố ý tràn mép đánh dấu `data-bleed`;
- `proxy <mov> <out.mp4> --bg <clip footage> [--at <giây>]`: ghép graphic lên **footage đang chạy**. Dùng cho mọi graphic nằm trên cảnh quay, thay vì chỉ xem alpha trên nền caro.

**Claude chấm trên hình thật**, ghi bằng `job <id> --design-qa PASS|FAIL --checks ...`:

| Check | Câu hỏi |
|---|---|
| `explains` | Người xem hiểu nhanh hơn nhờ hình? Chuyển động giải thích quá trình, hay chỉ trang trí? |
| `narration_fit` | Bổ sung cho lời dẫn chứ không chép lại? Đúng chữ đang đọc? |
| `footage_integration` | Footage còn kể chuyện? Có che chủ thể? Phối cảnh, tracking đúng? Vào và ra tự nhiên? |
| `rhythm` | Mỗi beat có điều mới? Dài hơn mức cần? Giữ hình tĩnh quá lâu? Có khoảng nghỉ? |
| `layout` | Bố cục hợp cảnh, khác các graphic bên cạnh, hoặc lặp có chủ đích? |
| `typography` | Font, weight đúng Art Direction? Dấu tiếng Việt đủ, không cắt? Nhãn đủ lớn để đọc? |
| `depth`, `detail` | Chiều sâu, vật liệu, chi tiết có giúp hiểu không? (tối giản có chủ đích thì `na`) |
| `cinematic` | Hòa với ánh sáng, màu, chuyển động của phim? |
| `science` | Tỉ lệ, hệ quy chiếu, đơn vị đúng? Có gây hiểu sai về địa lý, thời gian? Mô hình nguyên lý có bị hiểu thành khảo sát thật? Footage đúng địa danh hoặc đúng vai minh họa? |

Phần nào chưa xem được thì ghi `NOT_VERIFIED`.

## 9. Engine

Remotion là chính. HyperFrames chỉ là thử nghiệm (`docs/archive/GFX_V3_REPORT.md` có kết quả đo). Không ép dùng HyperFrames khi Remotion tốt hơn.

- Adapter: `python -m docpipe.gfx_engines render <job.json>` (một GraphicsJob cho cả hai engine, không ghi đè file, tự verify codec/alpha/số khung).
- HyperFrames không có probe chữ: lấy khung QA từ MOV bằng `gfx_engines frames <mov> <dir> <id> <kind> --like <frames.json của bản Remotion>`, rồi xem bằng mắt.
- Pilot Jakarta: Remotion nhanh hơn 1,5–1,9 lần; HyperFrames ít RAM hơn ~20% với hero SVG. Import Premiere cho MOV HyperFrames chưa kiểm.
- Ảnh trong SVG `<image>`/`<pattern>` phải qua `useImagesReady` (hoặc `<Img>` của Remotion khi ở ngoài SVG). Bằng chứng: T002, 513/528 khung khác, khung 3 mất nền.

## 10. Định hướng thiết kế (gộp từ GFX_DIRECTIONS.md, 08/12/2026)

Đây là thư viện **định hướng**, không phải 12 renderer hay 12 bộ template. Với mỗi phim và mỗi hero, Claude chọn một hướng theo nội dung, rồi thiết kế riêng bằng component, token và asset có sẵn.

**Tối giản** là một lựa chọn cao cấp, dùng được cho title, lower third, chapter, chữ, nhãn, số đo, dữ liệu và cả cơ chế khi đó là cách rõ nhất. Nó **không phải chỗ lùi** khi thiếu asset hay thiếu thời gian, và không đồng nghĩa với wireframe sơ sài.

### Quy trình cho hero

Visual Research → Asset Selection → Art Direction → Style Frame → **Duyệt** → Animation → Render → QA

- **Visual Research**: tư liệu thật của chủ đề (ảnh Commons, footage, ảnh vệ tinh) và phim tham chiếu.
- **Asset Selection**: ảnh, texture, dữ liệu có nguồn và giấy phép. Ghi nguồn trên màn hình khi dùng ảnh thật.
- **Art Direction**:
  - chọn hướng (bảng dưới);
  - viết bảng màu, chất liệu, ánh sáng, bố cục, thứ bậc chữ.
- **Style Frame**: 1 khung tĩnh 1920×1080 ở trạng thái đầy đủ nhất. Chưa làm animation trước khi khung được duyệt.

### Ưu tiên chung

Dễ đọc, đúng khoa học, thứ bậc rõ, chuyển động giải thích, gắn với cảnh quay. Texture, 3D, chi tiết chỉ khi có giá trị giải thích.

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

### Trộn nhiều hướng trong một phim

- **Một shot = một style chính.** Đổi style bằng chuyển cảnh có chủ đích (camera 3D xoay về mặt cắt chính diện rồi hòa sang 2.5D; tờ giấy biên tập trượt vào để tóm lược), không trộn ngẫu nhiên trong cùng khung.
- **Bộ chung cả phim** (`gkit.jsx`): chữ theo vai trò của Art Direction, bảng màu, nhãn có nền, leader có chấm neo, dòng nguồn và disclaimer ở góc dưới trái trong title-safe. Style đổi chất liệu, ánh sáng, chiều sâu, bố cục; không đổi bộ chung.
- Đoạn 3D render bằng HyperFrames/Three.js không có chữ. Nhãn do Remotion vẽ theo `anchors.json` (cùng module camera).
- Cách Jakarta xếp vai ba hướng (mẫu G06) lưu ở `docs/archive/GFX_DIRECTIONS.md`. Đó là ví dụ của một phim, không phải thứ tự kể mặc định.

### Luật khoa học (giữ nguyên)

- Không tự tạo số liệu (cao độ, tốc độ lún...).
- Sơ đồ không có số đo thì ghi "Schematic · not to scale" hoặc "Scientific illustration".
- Thiếu công cụ hay tài nguyên thì ghi rõ giới hạn. Không quay về sơ đồ mặc định.
