# Định hướng thiết kế đồ họa (V3)

Đây là thư viện **định hướng**, không phải 12 renderer hay 12 bộ template. Với mỗi phim và mỗi hero, Claude chọn một hướng theo nội dung, rồi thiết kế riêng bằng component, token và asset có sẵn.

**Tối giản (minimal) không còn là mặc định** cho hero và đồ họa giải thích. Nó chỉ dùng cho phụ đề, lower third, title và các thành phần nhận diện.

## Quy trình cho hero

Visual Research → Asset Selection → Art Direction → Style Frame → **Duyệt** → Animation → Render → QA

- **Visual Research**: tư liệu thật của chủ đề (ảnh Commons, footage, ảnh vệ tinh) và phim tham chiếu.
- **Asset Selection**: ảnh, texture, dữ liệu có nguồn và giấy phép. Ghi nguồn trên màn hình khi dùng ảnh thật.
- **Art Direction**:
  - chọn hướng (bảng dưới);
  - viết bảng màu, chất liệu, ánh sáng, bố cục, thứ bậc chữ.
- **Style Frame**: 1 khung tĩnh 1920×1080 ở trạng thái đầy đủ nhất. Chưa làm animation trước khi khung được duyệt.

## Ưu tiên chung

- Chữ đậm, dễ đọc.
- Bố cục điện ảnh.
- Hình khối chi tiết.
- Texture và chất liệu thật.
- Chiều sâu không gian.
- Tư liệu thật.
- Chuyển động giải thích cơ chế.
- Thứ bậc thị giác rõ.

Không mặc định dùng: hình chữ nhật phẳng, hình tròn, wireframe, gradient đơn giản, nền tối.

## Các hướng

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

## Ngôn ngữ hình hỗn hợp (người dùng duyệt 07/12/2026, mẫu Jakarta G06)

Mỗi phim chọn 3 hướng và xếp vai, không chọn một style duy nhất:

| Vai | Mẫu Jakarta | Dùng cho |
|---|---|---|
| Primary | B · cinematic-scientific-cutaway (2.5D) | phần lớn đồ họa: mặt cắt địa chất/đô thị, giải thích cơ chế |
| Secondary | A · textured-scientific-illustration (biên tập) | panel giải thích, khung tóm lược, explainer kiểu chương |
| Hero | C · realistic-isometric-diorama (3D) | hero, khoảnh khắc reveal, chuyển cảnh mạnh, toàn cảnh cao cấp |

- **Một shot = một style chính.** Không trộn ngẫu nhiên trong cùng frame. Chuyển style bằng chuyển cảnh có chủ đích:
  - camera 3D xoay về mặt cắt chính diện, khớp hình học, rồi hòa sang 2.5D;
  - tờ giấy biên tập trượt vào để tóm lược.
- **Thứ tự kể mặc định:** C hoặc B mở ý → B giải thích → A chốt hoặc tóm lược (nếu thời lượng cho phép, ≥ 3 s).
- **Bộ chung cả phim** (`gkit.jsx`), chỉ đổi chế độ sáng/tối theo nền:
  - chữ: League Spartan cho kicker, tít, nhãn; Inter cho callout, ghi chú;
  - bảng màu: accent (độ cao, ý chính, số), đường mực nước, chữ, nền nhãn;
  - nhãn có nền, leader có chấm neo, badge số;
  - dòng nguồn và disclaimer: một dòng, góc dưới trái, trong title-safe.
- Đoạn 3D render bằng HyperFrames/Three.js không có chữ. Nhãn do Remotion vẽ theo `anchors.json` (cùng module camera), nên dùng đúng bộ nhãn chung.
- Style thay đổi chất liệu, ánh sáng, chiều sâu và bố cục; không đổi bộ chung.

## Luật khoa học (giữ nguyên)

- Không tự tạo số liệu (cao độ, tốc độ lún...).
- Sơ đồ không có số đo thì ghi "Schematic · not to scale" hoặc "Scientific illustration".
- Thiếu công cụ hay tài nguyên thì ghi rõ giới hạn. Không quay về sơ đồ mặc định.
