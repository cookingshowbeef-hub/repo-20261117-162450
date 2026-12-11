# Kỹ thuật chuyển động (độc lập với style)

**Style** quyết định:
- hình khối, vật liệu, texture;
- màu, chữ, bố cục, ánh sáng.

Danh sách hướng thiết kế ở `DO_HOA_V3.md` mục 10.

**Technique** quyết định:
- camera;
- cách lộ hình, nhịp thông tin;
- chuyển cảnh, biến đổi dữ liệu.

Một graphic gồm **một style và vài technique** chọn theo câu lời dẫn, ví dụ:
- Cutaway B + continuous-zoom + layer-reveal;
- Diorama + projection-level + world-labels;
- Satellite + before-after + world-labels.

Danh mục đầy đủ có ở `TECHNIQUE_REGISTRY.json`. Mỗi kỹ thuật ghi: id, mục đích, loại nội dung, đầu vào, engine, code dùng lại, giới hạn, QA, tham khảo. Code dùng lại nằm ở `templates/remotion/src/lib/tkit.jsx`.

## Cách dùng (tiết kiệm token)
1. Đọc câu lời dẫn và mốc thời gian từng chữ (`01_Voice/lines/<id>.words.json`), rồi chọn 2–5 kỹ thuật trong registry. Mỗi nhịp chữ một hành động.
2. Chỉ đọc mục Lemo của kỹ thuật đang dùng: dòng `refs` (slug: mục > động tác). URL raw đã ghim commit nằm trong `lemo.raw`. Không đọc cả repo, không chép chữ của Lemo vào repo.
3. Ưu tiên Remotion. Chỉ thêm HyperFrames/Three khi khối 3D là ý chính, vì mỗi engine thêm là một lần render nữa.
4. Nhãn luôn đi qua một hàm world→screen duy nhất (`w2s`). Nhãn không vẽ trong khung 3D.
5. QA theo cột `qa` của từng kỹ thuật:
   - chạy `QA_TIMES=<các giây> node qa_frames.mjs` cho từng nhịp;
   - xem bảng ghép khung;
   - xem preview có lời dẫn.

## Không được
- Một graphic chỉ có fade, slide, scale và chữ hiện ra.
- Hiện toàn bộ tiêu đề và mọi nhãn suốt cả graphic.
- Dùng con số, lớp địa chất hay cơ chế không có trong kịch bản hoặc FACT_CHECK. Đường mực nước hay kích thước không có số liệu thì phải ghi schematic.

## Lemo-Opuscar: dùng đúng giấy phép
Repo: github.com/lemomo-ai/lemo-opuscar. Ghim commit `439b98a` (26/11/2026).

| Phần | Giấy phép | Ta được |
|---|---|---|
| `*.md` (STYLE, DEMO, TECHNIQUE) | CC BY-NC 4.0, kèm "Additional permission" trong LICENSE | đọc và làm theo để làm phim của mình, kể cả phim thương mại; **không** chép vào repo engine công khai (repo là sản phẩm) |
| code demo, `core/` | MIT | dùng được, phải giữ dòng bản quyền MIT. Hiện **chưa** chép dòng code nào: `tkit.jsx` do ta tự viết |
| poster, still, phim demo | CC BY 4.0, phần chất liệu bên thứ ba giữ giấy phép riêng | không dùng làm hình trong phim |
| font | OFL | tải bản gốc từ Google Fonts |
| dữ liệu, ảnh vệ tinh, model, nhạc | theo CREDITS của từng demo | không dùng |
| Clawd, giao diện Claude | không cấp phép | không dùng |

Phim làm ra là của mình, không bắt buộc ghi công Lemo. Không cài installer hay dependency nào của Lemo.
