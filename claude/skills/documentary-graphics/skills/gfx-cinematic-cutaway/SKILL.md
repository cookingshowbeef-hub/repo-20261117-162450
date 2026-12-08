# gfx-cinematic-cutaway: READY

Mặt cắt điện ảnh 2.5D: nhìn xuyên qua mặt đất, bức tường, công trình ngay tại nơi footage đã cho thấy.

**Nguyên tắc**
- Bắt đầu từ thật (ảnh hoặc footage của chính nơi đó), rồi mới mở ra phần không thấy.
- Vật liệu có ánh sáng và texture, không tô phẳng. Có 3 lớp sâu: nền ảnh thật, mặt cắt, bụi hoặc hạt phía trước.
- Ánh sáng dẫn mắt: vùng được nói đến sáng nhất.
- Mỗi nhãn bám một vật, hiện đúng chữ và rời đi khi hết vai trò.

**Nội dung hợp:** mặt cắt địa tầng hoặc đô thị, chênh lệch cao độ, mực nước so với đất, móng công trình, ống ngầm, chuyển từ footage sang mặt cắt.

**Typography** (cỡ ở 1080p; nền tối, nhãn trên plate tối 66%)
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | League Spartan | 800 / 84–110 |
| Chapter title | Barlow Condensed | 700 caps / 64, tracking 0.06em |
| Scientific label | League Spartan | 700 caps / 24, tracking 0.22em; nhãn chính 800 / 32 màu nhấn |
| Data number | Barlow Condensed | 700 / 72, tabular |
| Map annotation | Barlow Condensed | 600 caps / 26 |
| Body | Inter | 500 / 26 |
| Source caption | Inter | 400 / 22, một dòng dưới trái |

Thứ bậc: nhãn chính (1 mỗi shot) > nhãn vật thể > chú thích > nguồn. Cả bộ đều có chữ Việt.

**Màu khởi điểm** (phim tự chỉnh):
- nền ấm tối `#16110c`, bầu trời `#c9b48f`;
- nhấn `#ffcf7a` (ý chính, cao độ), nước `#bfe3ea`;
- chữ `#f6efe2`, đất `#6f665b` / `#8a7255`, sét `#6e665c`, bê tông `#a8a296`.

**Bố cục:**
- vật thể chính chiếm ít nhất 1/3 chiều cao khung ở nhịp quan trọng;
- đường chân trời ở khoảng 40% chiều cao;
- phần dưới đất chiếm khoảng 1/3 dưới, để tối cho tới khi được nói đến;
- nhãn đặt ở khoảng trống, không đè lên vật chính.

**Kỹ thuật** (`TECHNIQUE_REGISTRY.json`):
- footage-to-graphic, object-transition, continuous-zoom;
- animated-cutaway, layer-reveal (scan front), projection-level;
- focus-context, dimension-on-object, world-labels, parallax.

**Công cụ:** Remotion. Dùng kit:
- `tkit`: `camAt`, `w2s`, `svgT`, `cssT`, `Spotlight`, `IgniteLine`, `Dimension`, `ScanFront`;
- `texkit` `CinematicDefs`;
- `gkit`.

**Asset:**
- ảnh hoặc footage thật của nơi đó, có giấy phép, ghi nguồn trên hình;
- một ảnh nền xa (skyline) cho parallax;
- một đặc điểm **đo trên ảnh** (cạnh, đường) để vẽ lên footage.

**Code mẫu chạy được:**
- `Jakarta/06_Graphics/V3/rv3/src/custom/G06Cutaway.jsx`: ảnh thật → khớp chất liệu → zoom log → mực nước chiếu lên các hàng nhà → quét lớp đất → đẩy tới cửa nhà;
- nghệ thuật mặt cắt: `G06Mixed.jsx` (`HOUSES`, `CutawayDefs`).

**QA riêng:**
- đường vẽ trên ảnh nằm đúng cạnh thật suốt cú đẩy;
- ở zoom lớn nhất không lộ pixel; đầu sáng của `IgniteLine` không quá 20 px;
- lớp đất chỉ gồm lớp có trong kịch bản hoặc FACT_CHECK; disclaimer "Schematic cutaway · not to scale".

**Giới hạn:**
- noise SVG to ra khi zoom (bê tông ở zoom 9× trông mịn);
- không có 3D thật (cần thì gọi gfx-projection-diorama);
- chưa có cutaway có phối cảnh nghiêng.

**Tham khảo Lemo** (`.../439b98a/styles/<slug>/STYLE.md`):
- map-explainer §8 cut the map open;
- precise-mechanism §8 section with hatching;
- colored-pencil §6 sink;
- dark-documentary §8 scan reveal.
