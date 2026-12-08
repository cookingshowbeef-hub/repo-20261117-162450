# gfx-macro-micro: EXPERIMENTAL

Đổi tỉ lệ liền mạch: từ thung lũng xuống bờ suối, rồi cây, rễ, tế bào; từ vùng xuống một điểm.

**Nguyên tắc**
- Cùng một thế giới trong một cú máy (zoom log), hoặc đi qua một hình khớp (vòng tròn, ống kính, chính vật thể).
- Mỗi cấp tỉ lệ có hình riêng đủ chi tiết, không chỉ phóng to một ảnh.
- Thanh tỉ lệ chỉ hiện khi có số đo thật. Không có thì ghi "not to scale".

**Nội dung hợp:** cảnh rộng xuống chi tiết, cây xuống rễ và nước, vùng xuống khu nghiên cứu, kính hiển vi.

**Typography**
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | Space Grotesk | 700 / 84 |
| Chapter title | Space Grotesk | 600 / 60 |
| Scientific label | Barlow Condensed | 600 caps / 26 |
| Data number | Space Grotesk | 700 / 56, tabular (giá trị thanh tỉ lệ) |
| Map annotation | Barlow Condensed | 500 / 24 |
| Body | Inter | 500 / 26 |
| Source caption | Inter | 400 / 22 |

Cả bộ có chữ Việt.

**Màu khởi điểm:** theo skill chính của phim. Vòng chuyển cấp dùng màu nhấn; cấp hiện tại sáng, cấp trước tối đi.

**Kỹ thuật:** continuous-zoom (`camAt`: tâm di chuyển đều trên màn hình, không trôi), macro-micro (vòng hoặc inset, **chưa có code**), parallax, object-transition.

**Công cụ:** Remotion `tkit` (`camAt`, `w2s`, `svgT`, `cssT`). Cần khối 3D thật thì dùng HyperFrames + three như gfx-projection-diorama.

**Asset:** hình cho từng cấp. Ảnh raster phải đủ độ phân giải cho mức zoom.

**Code mẫu:** zoom log 9× → 1× trong `G06Cutaway.jsx` (`CAM`, 1,4–3,5 s).

**QA riêng:**
- ảnh không vỡ ở zoom cao nhất;
- texture SVG không to bất thường;
- nhãn chiếu lại vị trí ở mỗi frame.

**Giới hạn:**
- chưa có component vòng hoặc inset kính lúp;
- chưa có thanh tỉ lệ;
- texture SVG phóng to theo zoom.

**Tham khảo Lemo:**
- flat-space-explainer §6, §8 (log-space dolly, through the ring, shape match);
- microscope §8 (the dive);
- colored-pencil §6 (the magnifier);
- iso-infographic §8 (frame within the frame).
