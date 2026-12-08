# gfx-scientific-mechanism: READY (primitive đã render thử; phim đầu tiên dùng là bài test Yellowstone)

Cho thấy một quá trình vận hành: dòng nước, năng lượng hay dinh dưỡng; chuỗi nguyên nhân; rễ và mực nước ngầm; vòng phản hồi.

**Nguyên tắc**
- Hệ thống hiện ra màu xám trước, rồi **nhuộm màu theo thứ tự dòng chảy** (nước trước, rồi đến rễ, cây...).
- Mỗi mắt xích chỉ hiện khi lời dẫn nói đến nó.
- Mắt xích **đã quan sát** dùng nét liền. Mắt xích **giả thuyết** dùng nét đứt kèm nhãn "proposed" hoặc "hypothesis", nếu kịch bản phân biệt.
- Chuyển động có nghĩa: dòng chảy đi đúng chiều, tốc độ không mang số liệu nếu không có nguồn.
- Có chiều sâu và texture (lớp đất, vỏ cây, nước). Không làm sơ đồ hộp-mũi tên phẳng.

**Nội dung hợp:** chuỗi dinh dưỡng (trophic cascade), dòng nước trong đất, mực nước ngầm và rễ, đập hải ly và dòng chảy, vòng phản hồi, thí nghiệm có điều kiện.

**Typography**
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | Montserrat | 800 / 80 |
| Chapter title | Montserrat | 700 / 60 |
| Scientific label | IBM Plex Sans | 600 caps / 24, tracking 0.14em |
| Data number | IBM Plex Mono | 600 / 56 |
| Map annotation | IBM Plex Sans | 500 / 22 |
| Body | Inter | 500 / 26 |
| Source caption | Inter | 400 / 22 |

Cả bộ có chữ Việt.

**Màu khởi điểm** (một nghĩa mỗi màu, cả phim):
- nước `#2f7d93`, sinh vật hoặc cây `#5f8f3e`;
- tác động hoặc áp lực `#b4522a`, trung tính xám `#9a9a9a`;
- nền giấy `#efe6d4` hoặc nền tối `#14120f`.

**Bố cục:**
- chuỗi đọc từ trái sang phải, hoặc từ trên xuống dưới nếu là mặt cắt đất;
- mắt xích đang được nói đến ở giữa, các mắt xích khác lùi về và mờ đi;
- chú giải màu (`ColorKey`) ở một góc cố định cho cả phim.

**Kỹ thuật:** color-coded-mechanism (`dye`), layer-reveal (`Strata`, `ScanFront`), focus-context, world-labels, continuous-zoom (từ cây xuống rễ), dimension-on-object (khoảng cách rễ tới mực nước, không ghi số nếu không có nguồn).

**Công cụ:** Remotion.
- `mkit`: `FlowPath`, `Beads`, `WaterTable`, `Strata`, `ColorKey`, `dye`, `mix`, `along`;
- `tkit`, `texkit` (`CinematicDefs` cho nền tối, `PaperDefs` cho nền giấy), `gkit`.

**Asset:** không bắt buộc. Cơ chế phải lấy từ kịch bản hoặc FACT_CHECK (nguồn nghiên cứu).

**Code mẫu:** `rv3/src/custom/KitTest.jsx` (mọi primitive). Chưa có hero trong phim nào: đây là điều bài test Yellowstone sẽ chứng minh.

**QA riêng:**
- màu đúng nghĩa trong chú giải;
- giả thuyết không vẽ giống quan sát;
- không có số hay tốc độ bịa;
- disclaimer: `DISCLAIMER.schematic` hoặc `experiment`.

**Giới hạn:**
- chưa có cây, rễ hay sinh vật vẽ sẵn: phải tự vẽ bằng SVG cho từng phim;
- chưa có primitive cho vòng phản hồi (dựng bằng `FlowPath` trên đường cong).

**Tham khảo Lemo:**
- precise-mechanism §8 (dye by system, follow the force);
- teardown §8;
- flat-space-explainer §8;
- flow-field §8 (beads on a track).
