# Mở timeline, góp ý, và bài học Premiere / Resolve / engine

Đọc file này khi cuối chặng 3 hướng dẫn người dùng mở timeline, ở chặng 4 (góp ý), hoặc khi gặp lỗi import hay lỗi engine.

## Phim mới (mặc định từ v4.5): DaVinci Resolve (`"editor": "resolve"`)

`film.json` của phim mới mặc định có `"editor": "resolve"`, nên lệnh `review` (hoặc `resolve`) xuất thẳng FCPXML cho DaVinci Resolve:
```
python doc.py <prj> review         # -> 05_Renders/review/timeline.fcpxml (lần sau timeline_v2.fcpxml, _v3... không ghi đè)
```

**Mở timeline trong DaVinci Resolve:**
1. **File › Import › Timeline…** (`Ctrl+Shift+I`), chọn `05_Renders/review/timeline.fcpxml` mới nhất (`timeline_vN.fcpxml`; bản cũ được giữ nguyên).
2. Tick **Automatically import source clips into media pool** và **Use sizing information**.
3. Ở trang **Color**, gắn LUT `docpipe › <TITLE>_grade` **chỉ cho các clip hình ở track footage thấp nhất** (thường là V2 vì Resolve để V1 trống) — không gắn LUT lên track đồ họa `.mov` trong suốt.

**Góp ý & bản cuối:**
1. Người dùng xuất góp ý bằng **File › Export › Timeline Markers to EDL**.
2. Claude chạy `python doc.py <prj> notes <file.edl>` để ra `REVIEW_NOTES.md`, sửa kế hoạch, rồi chạy lại `review` (ra `timeline_vN.fcpxml` mới).
3. `push` / `pull` chỉ là tùy chọn khi người dùng yêu cầu và đã bật `resolve_bridge`.
4. Khi người dùng gửi file đã xuất, chạy `python doc.py <prj> qc "<file>"` rồi `credits`.

## Tùy chọn Adobe Premiere Pro (`"editor": "premiere"` hoặc các phim 16–24)

Khi `film.json` đặt `"editor": "premiere"` (hoặc chạy trực tiếp `doc.py <prj> premiere`):
```
python doc.py <prj> premiere       # -> 05_Renders/premiere/timeline.xml (XML FCP7: đủ shot, vignette, đồ họa, HUD, âm thanh, marker)
```
Mỗi lần dựng lại, engine ghi một file mới, không ghi đè bản cũ: `timeline.xml`, rồi `timeline_v2.xml`, `timeline_v3.xml`… Sequence tên `<TITLE> v2`… Claude không sửa trực tiếp trong Resolve hay Premiere. Media dùng chung (render đồ họa, HUD, vignette, LUT) được làm mới tại chỗ, nên timeline cũ mở lại sẽ thấy đồ họa bản mới.

1. Trong Premiere: **File › Import…**, chọn file timeline mới nhất. Sequence nằm trong một bin mới.
2. Grade, làm một lần cho cả phim:
   - **File › New › Adjustment Layer**, đặt lên **V2** phủ cả phim (V2 được để trống sẵn cho việc này).
   - **Lumetri Color › Creative › Look**, chọn `docpipe_<TITLE>_grade`.
   - LUT đã được chép vào `%APPDATA%\Adobe\Common\LUTs\Creative`. Nếu không thấy, chọn Browse tới `05_Renders/premiere/grade.cube`.
3. Khi xuất, bật **Effects › Loudness Normalization** (true peak −1) nếu engine báo peak vượt −1 dBTP.

Vòng góp ý trên Premiere (đọc marker) chưa làm: người dùng tự chỉnh trên timeline.

## Bài học Premiere (engine đã xử lý, nhớ khi gặp lại)

| Triệu chứng | Nguyên nhân | Cách engine xử lý |
|---|---|---|
| Import xong không có track âm thanh nào (phim 12) | Track stereo thiếu `currentExplodedTrackIndex`/`totalExplodedTrackCount`, nên Premiere bỏ cả phần audio | `premiere.py` ghi đủ thuộc tính như khi Premiere tự xuất |
| Premiere không mở được FCPXML | Premiere chỉ đọc XML FCP7 (xmeml) | `premiere.py` ghi xmeml riêng, dùng chung tính toán với `resolve.py` |
| Người dùng dán đường dẫn rút gọn (`12. ...born_in_north_korea\...`) | Premiere báo "Path does not exist" | Luôn đưa đường dẫn đầy đủ |
| Footage bị Media Offline khi thư mục dự án dài, có dấu nháy đơn `'` (`%27`) + tiếng Việt, hoặc clip stock là MP4 phân mảnh (`iso5`/`moof`) / ảnh JPEG xám `mode=L` (phim 23) | Trình đọc FCP7 `xmeml` cũ của Premiere trên Windows vấp URL dài/`%27`, từ chối fMP4 `iso5` thiếu bảng mẫu `moov` và ảnh JPEG đơn kênh kèm ICC | `premiere.py` tự tạo NTFS junction ASCII ngắn trong `_premiere_links/<num>_<slug>`, remux lossless fMP4 sang `isom +faststart` và chuẩn hóa JPEG sang 24-bit RGB |

Premiere không tự fit clip khi import:
- Scale tính theo kích thước gốc: cover = max(W/w, H/h)·100.
- Center là phần của khung tính từ giữa; x tăng sang phải, y tăng xuống dưới.

## Bài học Resolve (engine đã xử lý, nhớ khi gặp lại)

| Triệu chứng | Nguyên nhân | Cách engine xử lý |
|---|---|---|
| "N clips were not yet found" | File ảnh tên toàn số (`000000.png`) bị đọc thành chuỗi ảnh | Đặt tên plate là `plate_<n>_solid.png` |
| Một cảnh Media Offline giữa timeline | Timecode drop-frame (`;`) bị tính lệch | Remux không timecode thành `links/*_notc.mp4` |
| Resolve không nhận clip 25/29.97 fps hoặc clip có TC | Khai format sai | Mỗi asset một `<format>` theo file gốc (`src_info`) |
| Ảnh tĩnh bị viền đen | Resolve bỏ qua `adjust-conform`, luôn fit | Nhân thêm Scale theo tỉ lệ cover/fit |
| Marker trên clip bị mất | Resolve bỏ marker gắn vào clip | Gắn marker vào gap (marker timeline) |
| Ghi PNG thất bại không báo lỗi trên đường dẫn tiếng Việt | `cv2.imwrite` không ghi được đường dẫn Unicode | `cv2.imencode(...)[1].tofile(path)` |
| Tên file có chữ Nga hoặc dấu, đường dẫn ≥ 240 byte | Resolve có thể không tìm thấy file | Hardlink tên ASCII trong `review/links` |
| "DOM parser error. Line N" khi import | Câu thoại có dấu `"` ghi thẳng vào `note=` của marker | `escape()` trong `resolve.py` escape cả `"` (sửa ở phim 12) |
| Màn hình viewer đen suốt phim dù thumbnail các shot vẫn hiện và có tiếng (phim 23) | Clip `vignette.png` (`RGBA` nền `[0,0,0]`) phủ toàn phim trên track giữa bị Resolve bỏ kênh alpha (lỗi FCPXML PNG alpha / hoặc bị dính LUT khi Ctrl+A ở trang Color) | `resolve.py` bỏ mặc định lớp `vignette.png` khỏi FCPXML (chỉ bật khi có `--vignette` kèm scale `1.002`) |

**Muốn biết Resolve không tìm thấy file nào:** quét các `src=` trong FCPXML, rồi so với file thật và quy tắc đặt tên. Đừng thử từng clip một trong Resolve. Không dò lỗi bằng cách đẩy hàng loạt file thử: parse FCPXML bằng Python (`xml.dom.minidom`) trước khi giao.

## Bài học engine khác (phim 12)

| Triệu chứng | Nguyên nhân | Đã sửa |
|---|---|---|
| `audio final` lỗi `'NoneType' has no attribute 'rindex'` | stderr của ffmpeg có đường dẫn tiếng Việt; Python giải mã bằng cp1258 làm luồng đọc chết | `subprocess.run(..., encoding="utf-8", errors="replace")` trong audio/qc/render/resolve/voice |
| `commons` chờ "throttled 615s" liên tục | Xin ảnh thu nhỏ 2560 px, không phải cỡ chuẩn của Wikimedia | `iiurlwidth=1920`; giữ số ảnh mỗi chủ đề ≤ 30 |
| `geo_build.py` báo không thấy file Natural Earth | Đường dẫn `..\..\..` vượt MAX_PATH | `os.path.normpath` (đã sửa trong template) |
| Suno (AI33) trả lỗi bộ lọc nội dung | Prompt nhắc chủ đề nhạy cảm | Không gửi lại nguyên prompt; tả cảm xúc trung tính hơn, hoặc lấy bài trong kho (`music lib`) |
| Tải nhạc Suno bị 403 | CDN Suno chặn trình tải mặc định | `music.py` đã gửi header trình duyệt; tự tải thì thêm `User-Agent` |
| Nhạc chỉ thấp hơn giọng 10–13 dB | Gain đặt theo LUFS của file | Đo bằng stems (`audio.mix(..., stems=dir)`), chỉnh gain từng đoạn cho chênh ≈ 15 dB |
