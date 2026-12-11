# HERO SPEC · G__ · <tên ngắn>

> Chép thành `04_Scripts_Code/heroes/G__.md` trước khi viết code (lint chặn `design_level: 3` khi chưa có file này).
> Phần đã viết trong brief của dòng OV (question, necessity, footage, presentation_mode, encoding, animation_beats) thì **không chép lại**: chỉ ghi "như dòng OV".

## 1. Lý do có graphic này
- Câu lời dẫn (id dòng + chữ):
- Người xem cần hiểu gì mà footage không cho thấy:
- Footage trước / dưới / sau graphic làm gì, graphic vào và ra khỏi cảnh thế nào:
- Nếu bỏ graphic này thì mất gì:

## 2. Khoa học / dữ liệu
- Khái niệm:
- Nguồn (bài báo, bộ dữ liệu, ngày, giấy phép):
- Dữ liệu thật hay minh họa? (minh họa → nhãn "Scientific Illustration" trên màn hình)
- Điều KHÔNG được ngụ ý (vd: ảnh quang học ≠ dữ liệu lún):

## 3. Tham chiếu và trình bày
- reference_id / phim mẫu:
- presentation_mode: overlay | footage-integrated | partial (inset, split) | fullscreen | hybrid; plate: live | baked | none
- Engine: remotion | hyperframes (lý do):

## 4. Storyboard (3–5 khung, mỗi khung gắn một beat)
| # | beat (chữ trong lời) | điều **mới** người xem thấy | khung hình: bố cục, lớp, cái gì đọc trước | chuyển động giải thích gì |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

## 5. Lớp và chiều sâu (visual_depth 0–3)
- Nền / trung cảnh / tiền cảnh:
- Chất liệu (material tokens: water, sand, clay, concrete...):
- Ánh sáng, bóng, khí quyển:

## 6. Chữ
- Vai trò (title/head/label/caption) và nội dung từng nhãn. Không nhãn nào dưới cỡ tối thiểu của style (mặc định 24 px label, 28 px chữ thân).
- Ngôn ngữ / glyph đặc biệt:

## 7. Asset
| file (public/...) | nguồn | giấy phép | đã có? |
|---|---|---|---|

## 8. Tiêu chí duyệt (quality_requirements)
- [ ] khớp storyboard ở các khung 0/25/50/75/100%
- [ ] không blocker QA (TEXT_CLIPPED, FIT_OVERFLOW, FONT_MISSING, MISSING_ASSET)
- [ ] đúng khoa học: tỉ lệ, chiều, đơn vị, nhãn minh họa
- [ ] nhịp khớp lời (beats)
- [ ] khác rõ với graphic khác trong phim (không lặp bố cục)

## 9. Kết quả QA (điền sau khi render)
- Contact sheet:
- Proxy:
- Đạt / NEEDS_REVIEW / NOT_VERIFIED và lý do:
