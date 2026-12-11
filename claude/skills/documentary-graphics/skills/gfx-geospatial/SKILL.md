# gfx-geospatial: READY (riêng geographic-vector còn yếu)

Bản đồ dựng từ dữ liệu thật: vị trí, tuyến đường, ranh giới, địa hình, ảnh vệ tinh, thay đổi trên một vùng có thật.

**Nguyên tắc**
- Chỉ vẽ dữ liệu thật: Sentinel-2, DEM, OSM, Natural Earth. Thiếu asset thì hiện khung NEEDS ASSET, không vẽ tay thay.
- Nguồn, ngày chụp và giấy phép luôn có trên hình.
- Ảnh quang học là ảnh bề mặt: không bao giờ gọi là dữ liệu sụt lún hay InSAR. DEM là cao độ, không phải sự thay đổi.
- Camera đi vào nơi được nhắc tới, đúng chữ của lời dẫn.

**Nội dung hợp:** định vị, zoom vệ tinh, địa hình, tuyến hoặc dòng sông, ranh giới (vườn quốc gia, khu nghiên cứu), định vị đặt trên footage.

**Typography**
| Vai trò | Font | Weight / cỡ |
|---|---|---|
| Main title | Oswald | 600 / 88 |
| Chapter title | Oswald | 500 caps / 60 |
| Scientific label | IBM Plex Sans | 600 / 24 |
| Data number | IBM Plex Mono | 600 / 48 (toạ độ, khoảng cách) |
| Map annotation | IBM Plex Sans (wdth 85) | 600 caps / 22, tracking 0.12em; tên sông viết nghiêng theo dòng |
| Body | Inter | 500 / 26 |
| Source caption | IBM Plex Mono | 400 / 20 |

Cả bộ đều có chữ Việt.

**Màu khởi điểm:**
- nền ảnh vệ tinh (giữ màu thật, giảm bão hòa 10–15%);
- đường nhấn `#ffb547`, ranh giới `#f2efe6` nét đứt;
- nước `#7fc6d9`, vùng nghiên cứu `#ff7a59` ở 35%.

**Bố cục:**
- điểm đến nằm ở khoảng 1/3 ngang;
- chú giải và thanh tỉ lệ ở góc;
- nhãn địa danh ở cạnh, không đè lên điểm quan trọng;
- hướng bắc lên trên, trừ khi camera quay có chủ đích.

**Kỹ thuật:** continuous-zoom (dive), ignite-line (tuyến, ranh giới), world-labels, before-after (2 ảnh cùng vùng, có ngày), focus-context.

**Công cụ:**
- Remotion `families/map.jsx`, các layout: satellite-zoom, terrain, geographic-vector, scientific-data, footage-integrated;
- `tools/geo_assets.py`: lệnh `osm`, `dem`, `s2`, `use` (rasterio 1.4.3);
- `tkit` `camAt` cho zoom tự do.

D3, MapLibre và Turf **chưa cài**. Chỉ cài khi một graphic cần (`TOOL_REGISTRY.json`).

**Asset:**
- `assets/geo/<set>/` kèm `meta.json` (nguồn, giấy phép, ngày chụp, bbox);
- ảnh rộng ≥ 3× khung nếu zoom 4×.

**Code mẫu:**
- `templates/remotion/src/families/map.jsx`;
- các pilot bản đồ Jakarta (`docs/archive/GFX_V3_REPORT.md`).

**QA riêng:**
- bbox và toạ độ khớp nhau;
- nhãn địa danh đúng chính tả;
- dòng nguồn và ngày chụp hiện suốt graphic;
- không lộ pixel ở zoom cuối.

**Giới hạn:**
- geographic-vector chưa tô đất và nước từ OSM;
- không có vector tile;
- chưa có InSAR thật.

**Tham khảo Lemo:**
- map-explainer §6, §8 (dive from orbit, line ignites);
- satellite-briefing §8 (range line, time rings);
- lidar-survey;
- flow-field §6.
