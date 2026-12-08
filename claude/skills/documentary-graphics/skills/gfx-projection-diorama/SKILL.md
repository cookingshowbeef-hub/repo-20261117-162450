# gfx-projection-diorama: EXPERIMENTAL (mới dùng một lần)

Mô hình 3D của một nơi như một vật thật trên bàn, có dữ liệu chiếu lên (mực nước, vùng, giai đoạn). Dùng cho hero, khoảnh khắc reveal, toàn cảnh cao cấp.

**Nguyên tắc**
- Mô hình là vật thể: vật liệu mờ, ánh sáng mềm, bóng đổ, nền tối.
- Dữ liệu là ánh sáng chiếu lên mô hình (lớp sáng, đường viền), không phải nhãn dán.
- Mỗi phim chỉ 1–2 lần dùng: tốn một engine nữa.
- Camera kết thúc ở góc nhìn khớp với shot kế tiếp (`object-transition`).

**Nội dung hợp:** toàn cảnh một khu vực hay thung lũng, mực nước hay vùng ngập chiếu lên địa hình, giai đoạn phát triển, so sánh độ cao.

**Typography** (nhãn do Remotion vẽ, không vẽ trong 3D)
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | Outfit (không có chữ Việt: dùng Montserrat) | 700 / 84 |
| Chapter title | Jost (không có chữ Việt: dùng League Spartan) | 600 / 60 |
| Scientific label | Space Grotesk | 600 caps / 24 |
| Data number | Space Grotesk | 700 / 64 |
| Map annotation | Space Grotesk | 500 / 22 |
| Body | Inter | 500 / 26 |
| Source caption | IBM Plex Mono | 400 / 20 |

**Màu khởi điểm:** mô hình `#e9e4da`, nền `#0f1114`, dữ liệu `#7fd3ff` (nước) và `#ffb547` (nhấn), bóng `#000` ở 40%.

**Kỹ thuật:** camera-orbit (`cam.mjs`), projection-level, world-labels (`anchors.json`), object-transition.

**Công cụ:**
- HyperFrames 0.10.17 + three 0.187 render PNG sequence;
- Remotion hiện frame và vẽ nhãn từ `anchors.json` (`three` `Vector3.project` chạy trong Node, không cần WebGL).

**Asset:**
- dạng địa hình (DEM qua `geo_assets.py dem`) hoặc hình khối tự dựng;
- có HDRI thì dùng (chưa có trong thư viện).

**Code mẫu:** `Jakarta/06_Graphics/V3/anim/G06/C_seg/`:
- `index.html`;
- `cam.mjs`, dùng chung cho render và nhãn;
- `anchors.mjs`.

Phần Remotion: `G06Mixed.jsx` `SegC`.

**QA riêng:**
- render 2 lần ra frame giống hệt (tất định);
- nhãn bám đúng vật ở mọi frame;
- khung cuối khớp hình học với shot sau.

**Giới hạn:**
- import MOV của HyperFrames vào Premiere NOT_VERIFIED;
- chưa có post-process (DOF, AO);
- chưa có projection bằng shader: mực nước hiện là một mặt phẳng;
- chậm hơn Remotion 1,5–1,9×.

**Tham khảo Lemo:**
- white-model §6, §8 (the rising level, the hole, layers by time);
- iso-infographic;
- teardown §6.
