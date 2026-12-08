# gfx-scientific-atlas: EXPERIMENTAL (đã có chất liệu; chưa có code vẽ mẫu vật)

Trang atlas khoa học kiểu sách hướng dẫn thực địa: loài, giải phẫu, thực vật, bản vẽ nhiều lớp kèm tên Latin và tỉ lệ.

**Nguyên tắc**
- Vẽ như minh họa khoa học: nét mảnh, tô lớp, đổ bóng bằng hatching. Không dùng icon.
- Tên thường và tên Latin (in nghiêng) đặt cạnh nhau. Chỉ ghi kích thước khi có nguồn.
- So sánh đặt cạnh nhau, cùng tỉ lệ, cùng góc nhìn.

**Nội dung hợp:** trang loài (sói, nai sừng tấm, hải ly, liễu), cấu tạo cây, so sánh hai cây hoặc hai bờ suối, mẫu vật.

**Typography**
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | Playfair Display (Cinzel đẹp hơn nhưng không có chữ Việt) | 700 / 80 |
| Chapter title | Playfair Display | 600 / 58 |
| Scientific label | Lora | 400 / 26; tên Latin dùng Lora Italic |
| Data number | IBM Plex Mono | 600 / 44 |
| Map annotation | Lora | 400 / 22 |
| Body | Lora | 400 / 28 |
| Source caption | IBM Plex Mono | 400 / 20 |

**Màu khởi điểm:** giấy `#f1ead9`, mực `#2a2620`, màu nước tự nhiên (lá `#6f8f4e`, vỏ `#7a5a3c`, nước `#4f8ea0`), nhấn `#a5402a`.

**Kỹ thuật:** layer-reveal (lần lượt nét, màu, nhãn), focus-context, editorial-type, macro-micro.

**Công cụ:** Remotion, `texkit` `PaperDefs` (`wc`, `wash`, `hatch`, `stip`, `grain`), `gkit`.

**Asset:**
- hình vẽ mẫu vật phải **tự vẽ** bằng SVG trong code, hoặc lấy ảnh hay tranh public domain có ghi nguồn;
- không dùng OpenAI để tạo ảnh.

**Code mẫu:** chưa có. Gần nhất là chất liệu giấy trong `G06Mixed.jsx` `SegA`.

**QA riêng:**
- đặc điểm loài đúng theo nguồn;
- tên Latin đúng;
- tỉ lệ chỉ ghi khi có số liệu.

**Giới hạn:**
- chưa có thư viện hình mẫu vật;
- vẽ loài bằng SVG tốn công: chỉ làm khi đó là nhịp quan trọng.

Lần đầu dùng skill này cho một phim: ghi `NEEDS_REVIEW` cùng style frame và chờ duyệt.

**Tham khảo Lemo:**
- colored-pencil §6, §8 (focus is how fully something is drawn);
- engraving;
- microscope §8;
- dataviz.
