---
name: doc-gfx-styles
description: Tham khảo 15 phong cách đồ họa Lemo-Opuscar cho phim tài liệu doc.py và tải font miễn phí theo tên. Use when choosing/designing graphics style ("phong cách đồ họa", Lemo style name) or downloading a named font ("dùng font X").
---

# Tham khảo phong cách đồ họa & Tải font theo tên

Skill **chỉ để tham khảo** (đồ họa vẫn vẽ bằng Remotion của engine theo `doc-pipeline`; **không chép nội dung `STYLE.md` vào repo công khai**). File gốc trên máy: `~/.docpipe/lemo-styles/<slug>/` (`STYLE.md`, `poster.jpg`). Xem gọn 1 style (chỉ ~3–5k token, không đọc cả `STYLE.md`): `python ENGINE/tools/lemo_styles.py show <slug>` (tự tải nếu thiếu; tải cả 15: `lemo_styles.py`; thêm từ 99 mẫu: `add <slug>` / `list`). Tối đa 3 tham khảo/phim; ưu tiên SVG/Canvas 2D.

## 15 style hợp phim tài liệu

| slug | Đặc trưng & cảnh hợp | Font (phim VI thay bằng) |
|---|---|---|
| `map-explainer` | Địa hình 3D thật, lớp hổ phách phát sáng · Địa chính trị, sông, biên giới | Barlow Condensed |
| `satellite-briefing` | Ảnh vệ tinh xám, đường đo mảnh · Khí hậu, trước/sau, đo đạc | Barlow Condensed + IBM Plex Mono |
| `archive-lighttable` | Tư liệu thật trên bàn soi sáng, kính lúp · Lịch sử, giấy tờ, hiện vật | IBM Plex Mono + Inter |
| `dataviz` | Biểu đồ trên nền giấy kiểu báo · Số liệu, xu hướng, so sánh | Newsreader + mono |
| `data-physical` | Số liệu thành vật thể/khối theo đúng tỉ lệ · Con số lớn | Inter |
| `dark-documentary` | Nền đen, tia quét radar xanh lạnh · Khoa học, vũ trụ, bí ẩn | IBM Plex Sans + JetBrains Mono |
| `lidar-survey` | Đám mây điểm 3D trên nền tối · Di tích, địa hình, công trình | Barlow Condensed + IBM Plex Mono |
| `transit-map` | Sơ đồ 8 hướng kiểu tàu điện · Mạng lưới, tuyến đường, tiến trình | Inter |
| `iso-infographic` | Isometric phẳng 3 tông, leader · Quy trình, chuỗi cung ứng | Be Vietnam Pro |
| `hardcore-info` | Mặt cắt nét mực trên giấy kẻ ô · Máy móc, cấu tạo, kỹ thuật | IBM Plex Sans + IBM Plex Mono |
| `visual-investigation` | Nhiều nguồn tụ về 1 mốc giờ, nền tối · Tái dựng sự kiện, kiểm chứng | IBM Plex Mono + Source Serif 4 |
| `kino-montage` | Tư liệu 2 tông + khối đỏ `#D52B1E` · Lịch sử công nghiệp, cột mốc | Oswald |
| `newsreel` | Khung 1.37:1 bạc ấm, xước phim · Lịch sử đầu thế kỷ 20 | Playfair Display SC |
| `engraving` | Tranh khắc đồng nét gạch + màu nước nhạt · Khoa học xưa, tự nhiên | Playfair Display + Pinyon Script |
| `briefing-board` | Bảng men, ảnh cắt dán, chữ bút dạ · So sánh phương án, kỹ thuật | Patrick Hand |

## Tải font miễn phí theo tên (tự tải, không hỏi lại)

```
python doc.py fonts find <tên>                                              # kiểm loại, glyph Việt, weight, giấy phép OFL
python doc.py <prj> fonts get "<Family>" --slot display|body|editorial|data # tải về 04_Scripts_Code/fonts/ + đồng bộ style.json
python doc.py <prj> fonts sync                                              # tải gộp cả 4 font vai trò trong gfx_skills.json + check
```
- Font thương mại (Helvetica, Gotham, Futura, DIN…) → dùng bản miễn phí gần giống mà lệnh gợi ý và báo 1 dòng.
- Phim tiếng Việt: lệnh tự từ chối font thiếu dấu Việt (chỉ dùng `--force` nếu chấp nhận lỗi dấu).
