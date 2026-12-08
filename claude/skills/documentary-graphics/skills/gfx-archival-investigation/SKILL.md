# gfx-archival-investigation: NOT_IMPLEMENTED (chỉ có hướng dẫn)

Bằng chứng từ tư liệu: ảnh lưu trữ, tài liệu, chuỗi sự kiện có ngày tháng, khoanh vùng và phóng to chi tiết, so sánh nhiều nguồn.

**Nguyên tắc**
- Tư liệu thật, mỗi nguồn ghi tên, ngày và giấy phép ngay trên hình.
- Không phóng to quá 1 px nguồn trên 1 px màn hình.
- Chú thích ảnh phải kiểm chứng. Ảnh minh họa không được gánh kết luận của nghiên cứu.
- Đồng bộ nhiều nguồn quanh một thời điểm ai cũng nhận ra được.

**Nội dung hợp:** chuỗi ảnh lưu trữ có ngày (ví dụ ảnh NPS 1995–1996), dòng chữ được làm nổi trong tài liệu, so sánh ảnh trước và sau có ngày, bàn ánh sáng.

**Typography**
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | Anton | 400 / 96 |
| Chapter title | Oswald | 600 caps / 60 |
| Scientific label | IBM Plex Mono | 600 caps / 22 (thẻ bằng chứng) |
| Data number | IBM Plex Mono | 700 / 56 (ngày tháng) |
| Map annotation | IBM Plex Mono | 500 / 22 |
| Body | IBM Plex Sans | 400 / 26 |
| Source caption | IBM Plex Mono | 400 / 20 |

Cả bộ có chữ Việt.

**Màu khởi điểm:** nền bàn `#1b1a18`, giấy ảnh `#e8e1d0`, khoanh đỏ `#e0442e`, nhãn `#f2efe6`.

**Kỹ thuật:** evidence-composition (freeze, khoanh, phóng; **chưa có code**), footage-to-graphic (vẽ lên ảnh: có, xem `Photo` trong `G06Cutaway.jsx`), before-after, focus-context (`Spotlight`).

**Công cụ:** Remotion. Có sẵn `tkit` `Spotlight`, `IgniteLine`; `gkit` `Label`, `Note`.

**Asset:** ảnh hoặc tài liệu có giấy phép: NPS, Library of Congress, Commons. Ghi vào `CREDITS` và FACT_CHECK.

**Code mẫu:** không có. Phần gần nhất: `G06Cutaway.jsx` `Photo` (vẽ một cạnh đã đo lên ảnh thật, rồi đẩy camera vào).

**QA riêng:**
- mọi ảnh có nguồn trên hình;
- ngày tháng đúng;
- không phóng quá độ phân giải gốc.

**Giới hạn:** chưa có component nào cho freeze, khoanh, kính lúp hay lưới đồng bộ. Phim cần thì viết trong `src/custom` và ghi `NEEDS_REVIEW`.

**Tham khảo Lemo:**
- visual-investigation §8 (freeze, circle, magnify; hard sync point);
- archive-lighttable §6, §8 (loupe, the line lights up);
- newsreel;
- kino-montage.
