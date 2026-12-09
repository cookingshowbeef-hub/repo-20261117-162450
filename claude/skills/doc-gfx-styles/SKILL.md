---
name: doc-gfx-styles
description: Tham khảo phong cách đồ họa cho phim tài liệu doc.py (bộ 15 style chọn từ thư viện Lemo-Opuscar - bản đồ 3D, ảnh vệ tinh, bàn soi tư liệu, biểu đồ dữ liệu, LiDAR, sơ đồ tàu điện, isometric, cắt lớp kỹ thuật, điều tra hình ảnh, montage, newsreel, khắc đồng...) và tải font theo tên. Use when choosing or designing the look of graphics (Remotion overlays, maps, charts, titles, a new styles/*.json) for a documentary film, when the user asks for a graphics style ("phong cách đồ họa", "đồ họa giống ...", a Lemo style name), or names a font to use ("dùng font X").
---

# Phong cách đồ họa cho phim tài liệu

Skill này **chỉ để tham khảo**. Đồ họa vẫn làm bằng Remotion của engine, theo skill `doc-pipeline`. Không dựng phim Lemo, không cài plugin Lemo (trừ khi người dùng yêu cầu riêng).

## Thư viện trên máy

- Tài liệu từng style nằm ở `~/.docpipe/lemo-styles/<slug>/`: `STYLE.md` (bản mô tả style), `poster.jpg` (một khung hình demo), `style.json`.
- **Máy mới không cần làm gì trước:** bảng dưới (trong repo) đủ để chọn style. Khi cần chi tiết, lệnh `show <slug>` tự tải style đó từ GitHub nếu máy chưa có. Tải cả bộ 15 một lần: `python ENGINE/tools/lemo_styles.py`. Thêm style khác trong 99 style: `... add <slug>` (danh sách: `... list`).
- **Bản quyền:** tài liệu của Lemo theo CC BY-NC 4.0, kèm quyền làm theo và chỉnh sửa để làm phim của chính người dùng (kể cả phim thương mại). Phim làm ra thuộc về người dùng.
  - **Không chép hay dán nội dung `STYLE.md` vào repo engine** (repo công khai).
  - Ghi vào `styles/*.json` hay code Remotion chỉ là thông số và cách làm đã chuyển thành của mình.

## Bộ 15 style hợp phim tài liệu

| slug | Trông như thế nào | Dùng cho cảnh | Font (phim tiếng Việt thay bằng) |
|---|---|---|---|
| `map-explainer` | Bản đồ địa hình 3D thật, lớp dữ liệu màu hổ phách phát sáng, máy quay hạ từ địa cầu xuống | Địa chính trị, tuyến đường, sông, biên giới | Barlow Condensed |
| `satellite-briefing` | Ảnh vệ tinh xám nhìn thẳng xuống, đường đo mảnh màu trắng, một số đo màu nhấn | Biến đổi khí hậu, trước/sau, đo đạc một địa điểm | Barlow Condensed + IBM Plex Mono |
| `archive-lighttable` | Tư liệu thật đặt trên bàn soi sáng từ dưới, kính lúp soi chi tiết | Lịch sử, giấy tờ, ảnh cũ, hiện vật | IBM Plex Mono + Inter |
| `dataviz` | Biểu đồ trên nền giấy, mỗi chuyển động là một thao tác biểu đồ, chú thích kiểu báo | Số liệu, xu hướng, so sánh | Newsreader + mono |
| `data-physical` | Số liệu thành vật thể thật: chồng đĩa, khối, xu theo đúng tỉ lệ | Con số lớn cần cảm nhận độ lớn | Inter (light) |
| `dark-documentary` | Nền đen, vật thể chỉ hiện khi tia quét radar chạm tới, vệt dư ảnh xanh lạnh | Khoa học, khảo cổ, vũ trụ, bí ẩn | IBM Plex Sans 200 + JetBrains Mono |
| `lidar-survey` | Đám mây điểm quét thật đông lại thành bề mặt, nền gần đen | Di tích, địa hình, công trình | Barlow Condensed 300 + IBM Plex Mono |
| `transit-map` | Sơ đồ kiểu tàu điện ngầm: chỉ 8 hướng, tuyến tự vẽ dần | Mạng lưới, tuyến đường, phát triển theo thời gian | Inter |
| `iso-infographic` | Isometric phẳng, 3 tông mỗi mặt, đường dẫn và nhãn | Quy trình, chuỗi cung ứng, cấu tạo | Jost (→ Be Vietnam Pro) |
| `hardcore-info` | Hình cắt lớp nét mực trên giấy kẻ ô, không đổ bóng | Máy móc, cấu tạo, kỹ thuật | IBM Plex Sans SemiBold + IBM Plex Mono |
| `visual-investigation` | Nhiều nguồn (ảnh, khung hình, lời khai) gặp nhau ở cùng một thời điểm; đồng hồ lớn, nền tối | Tái dựng sự kiện, kiểm chứng, tai nạn | IBM Plex Mono + Source Serif 4 Italic |
| `kino-montage` | Tư liệu in 2 tông kiểu Xô Viết, dải và khối đỏ `#D52B1E`, chữ lớn | Lịch sử công nghiệp, cột mốc, tập thể | Oswald |
| `newsreel` | Tư liệu thật trong khung 1.37:1, bạc ấm, nháy và xước phim, thẻ chữ kiểu phim câm | Lịch sử đầu thế kỷ 20, kỷ niệm | Limelight (→ Playfair Display SC) |
| `engraving` | Tranh khắc đồng: mọi sắc độ bằng nét gạch, màu nước nhạt | Khoa học xưa, bảo tàng, thiên nhiên | Bodoni Moda (→ Playfair Display) + Pinyon Script |
| `briefing-board` | Bảng men trong phòng họp, ảnh cắt dán thật, chữ bút dạ | So sánh phương án, kỹ thuật, thuyết trình | chữ bút dạ (→ Patrick Hand; kiểm tra bằng `fonts find`) |

Hợp với style engine đang có:
- `netflix-cold`: `satellite-briefing`, `dark-documentary`, `map-explainer`, `visual-investigation`.
- `warm-vintage`: `archive-lighttable`, `newsreel`, `engraving`.
- `clean-explainer`: `iso-infographic`, `transit-map`, `dataviz`, `hardcore-info`.
- `noir-crime`: `visual-investigation`, `kino-montage`.

## Cách dùng

1. **Chọn:** phim mới đã có 0–3 tham khảo trong Art Direction của phiếu (`gfx_skills.json` → `references`). Engine chỉ đưa ứng viên theo từ khoá (`docpipe/looks.py`); Claude chọn sau khi đọc kịch bản, người dùng duyệt ở phiếu phim. Phim chưa có thì khớp nhu cầu của từng đồ họa (bản đồ, con số, tư liệu, cấu tạo, mốc thời gian) với bảng trên.
   - Người dùng đang ngồi đó (đầu phim, hoặc khi họ hỏi): gửi 2–3 `poster.jpg` để họ chọn.
   - Giữa chặng (không hỏi được): chọn theo style của phim, ghi lựa chọn vào `HANDOVER.md`.
2. **Đọc ít:** `python ENGINE/tools/lemo_styles.py show <slug>` chỉ in các mục bản chất, màu, chữ, chuyển động, động tác đặc trưng (khoảng 3–5 nghìn token).
   - Không đọc cả `STYLE.md` nếu không cần.
   - Không tải code demo.
   - Mỗi phim tối đa 3 style tham khảo; không có mẫu hợp thì không chọn cho đủ số.
3. **Chuyển sang engine:**
   - **Cả phim một chất:** tạo `styles/<tên>.json` với `"extends"` từ preset gần nhất. Bảng màu lấy từ mục màu, font từ mục chữ (tải bằng `doc.py fonts get`), nhịp lấy từ mục chuyển động. Render thử still cho người dùng duyệt (`docs/STYLES.md`).
   - **Một vài đồ họa:** viết loại overlay Remotion mới, hoặc chỉnh loại có sẵn, theo "động tác đặc trưng" của style.
   - Ưu tiên SVG / canvas 2D. Three.js nặng và chậm render, chỉ dùng khi thật cần.
4. **Luật của engine vẫn đứng trên:**
   - đồ họa gắn đúng chữ trong lời dẫn;
   - mật độ đồ họa theo `rules` của style phim;
   - 1080p;
   - dữ liệu và bản đồ phải thật; nét vẽ minh họa thì ghi "sơ đồ". Luật này các style Lemo cũng yêu cầu.

## Font theo tên (người dùng gõ tên font là tự tải)

Người dùng nói "dùng font X", hoặc style tham khảo cần font X: **Claude tự tìm và tải, không cần hỏi lại** (người dùng chốt 04/12/2026).

```
python doc.py fonts find <tên>                                   # tìm: loại, có tiếng Việt không, weight, giấy phép
python doc.py <prj> fonts get "<Family>" [--slot sans|serif|mono] [--weights 300,400,700] [--italic]
                                                                 # tải vào 04_Scripts_Code/fonts/ + ghi film.json gfx.fonts.<slot>
python doc.py fonts get "<Family>"                               # tải vào templates/remotion/public/fonts/ (dùng chung cho styles/*.json)
```

- Chỉ tải font giấy phép mở (Google Fonts, qua danh mục Fontsource). File là TTF đầy đủ từ github.com/google/fonts.
- **Font thương mại** (Helvetica, Gotham, Futura, DIN…) không tải được. Lệnh in bản miễn phí gần giống nhất (Helvetica → Inter, Gotham → Montserrat, Futura → Jost…). Dùng bản đó, và báo người dùng một dòng.
- **Phim tiếng Việt:** lệnh từ chối font không có chữ Việt và gợi ý font cùng loại có chữ Việt. Chỉ dùng `--force` khi người dùng chấp nhận dấu bị vỡ.
- Tải xong: `doc.py <prj> gfx stills` để xem. Chữ Text của Premiere chỉ thấy font đã cài trong Windows (chuột phải file `.ttf` > Install). Nhắc người dùng nếu họ muốn chữ Premiere cũng dùng font đó.
