# gfx-rich-editorial: READY (chart phức tạp thì EXPERIMENTAL)

Trang biên tập giàu chất liệu (giấy, mực, màu nước), dùng để giải thích một lập luận: thiết kế nghiên cứu, so sánh, các ý đánh số, con số chính, tóm lược.

**Nguyên tắc**
- Lưới có ý nghĩa: hàng và cột là các biến thật, không phải ô trang trí.
- Thông tin đến theo nhịp lời dẫn. Không hiện toàn bộ tiêu đề và mọi nhãn suốt graphic.
- Chất liệu: giấy có grain, nét vẽ tay hơi rung, màu nước. Không làm khối phẳng kiểu slide.
- Mỗi trang chỉ một màu nhấn. Một màu một nghĩa, giữ cho cả phim.

**Nội dung hợp:** lưới 2×2 của thí nghiệm, so sánh A/B, giải thích đánh số 1–3, trang tóm lược, con số chính có nguồn, chart cột/đường đơn giản.

**Typography** (nền giấy)
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | Playfair Display | 800 / 84 |
| Chapter title | Playfair Display | 700 / 64 |
| Scientific label | Barlow Condensed | 700 caps / 26, tracking 0.18em |
| Data number | Anton | 400 / 120 |
| Map annotation | Manrope | 600 / 22 |
| Body | Manrope | 500 / 28 |
| Source caption | Inter | 400 / 22 |

Cả bộ có chữ Việt. Cinzel đẹp cho tiêu đề Latin nhưng không có chữ Việt.

**Màu khởi điểm:** giấy `#efe6d4`, mực `#1c2427`, nhấn `#b4522a`, màu thứ hai `#2f7d93`, màu wash `#c8a983` / `#8f8270`.

**Bố cục:**
- lề vùng an toàn 132 px;
- tiêu đề trên trái, nội dung chính ở giữa và phải;
- callout đánh số nối bằng leader tới đúng phần tử;
- chừa khoảng trắng; ảnh in thật (polaroid) chỉ khi có ảnh có giấy phép.

**Kỹ thuật:**
- editorial-type (đến theo nhịp);
- layer-reveal (lần lượt từng ô);
- focus-context (làm mờ các ô khác);
- data-driven (chỉ số liệu có nguồn);
- before-after.

**Công cụ:** Remotion.
- `gkit`: `Kicker`, `Headline`, `Label`, `Badge`, `CalloutText`, `DataNumber`, `Note`;
- `texkit` `PaperDefs` và `Grain`;
- `mkit`: `StudyGrid`, `ColorKey`;
- chart: SVG tự vẽ (chưa có d3).

**Asset:** không bắt buộc. Ảnh thật nếu dùng phải ghi nguồn trên hình.

**Code mẫu:**
- `Jakarta/.../G06Mixed.jsx` `SegA` (trang mặt cắt màu nước có callout);
- `rv3/src/custom/KitTest.jsx` (`StudyGrid`, `ColorKey`, `DataNumber`).

**QA riêng:**
- mỗi ô hoặc ý hiện đúng chữ của nó;
- chữ body ≥ 26 px;
- không có số liệu thiếu nguồn;
- đọc kịp (≥ 1,2 s mỗi nhãn).

**Giới hạn:**
- chưa có thư viện chart (d3 chưa cài);
- nét vẽ tay là filter, không phải nét vẽ thật;
- chưa có kiểu chữ chạy dọc theo đường.

**Tham khảo Lemo:**
- swiss-motion §8 (the grid means something, snap = beat);
- dataviz §8 (axes grow with the story, one mark = one fact);
- iso-infographic §8 (focus + context).
