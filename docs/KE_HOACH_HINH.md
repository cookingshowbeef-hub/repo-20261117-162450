# Kế hoạch hình phải khớp lời (chặng 3; lỗi người dùng bắt ở phim 12)

- **Phim mới dùng `"edit": {"mode": "timed"}`** (người dùng chọn). Mỗi hình lên đúng một mốc rồi kéo dài đến mốc sau. Mốc có ba dạng:
  - `@"cụm từ"`: lúc cụm từ đó được đọc;
  - `@+giây`: tính từ đầu khối;
  - không ghi: đầu câu.

  Engine không tự lấp hình từ pool ở chế độ `timed` (nhưng vẫn tự bỏ footage bị đồ họa đục che kín và dời điểm cắt tránh lúc đồ họa vào/ra, mục dưới). Mốc lỗi thì `edit` dừng và in danh sách câu cần sửa: sửa mốc trong dict V của script sinh template rồi chạy lại. Khi người dùng cần duyệt thời điểm, gửi họ `05_Renders/shots.csv`. Chi tiết: `QUY_TRINH.md` mục 4.
- Chế độ cũ: `edit` chia đều thời gian của khối cho các hình. Khối 2–3 câu làm hình lệch khỏi câu nói về nó.
- **Mỗi câu thoại là một khối `{{id}}`**; câu ≤ 2 s gộp với câu kế. Để giữ nhịp nghỉ cũ:
  - đặt `timing.gap_block = gap_line`;
  - cộng phần chênh vào `hold_after` của câu cuối mỗi ý;
  - trừ phần đó khỏi `act_card`.
- **Neo hình vào chữ** cho mọi hình minh họa một chữ cụ thể ở giữa câu, ví dụ `px:123@"double rainbow"` (cụm từ đúng như bản ghi Whisper). Không neo thì hình chỉ theo thứ tự, chia đều thời gian câu, và có thể lên sớm hoặc muộn vài giây so với chữ.
- **Mỗi khối ghi đủ số hình**, khoảng (thời lượng câu + 0,75 s) / 3,6, đúng thứ tự lời nói:
  - thiếu hình: engine bốc một clip bất kỳ trong pool của cả phần, thường lạc đề;
  - thừa hình: hình cuối bị bỏ.
- **Clip Muse** chặng 2 đã làm: danh sách ở `02_B-Roll/muse/muse_log.md`. Gắn bằng `file:02_B-Roll/muse/<tên>.mp4`, mỗi lần ≤ 4 s, chỉ dưới câu không gọi tên nơi hay người.
- **Viết file lớn một lần:** tạo `script_template.md` bằng script Python sinh từ một dict `{line_id: "mã hình"}`. Mẫu ở `ENGINE/tools/per_line_template_film12.py`; với phim mới, sửa dict V, JOIN, ACTS. Không viết tay rồi sửa nhiều lần.
- **Lint trước build:** sửa template hoặc spec xong thì chạy `lint`. Lệnh in khoảng 15 dòng, gom mọi lỗi và file thiếu. Sửa hết rồi mới chạy `build`; không chạy `build` liên tục để dò từng lỗi một. `overlays` chỉ in bảng đồ họa khi có `-v`.
- **Đồ họa:** `gfx stills` chỉ render đồ họa mới hoặc đã sửa, gộp chúng vào `stills/_review_N.jpg` (16 khung mỗi ảnh). Chỉ xem các ảnh `_review`; không mở từng PNG, không xem lại khung đã duyệt.
- **Footage trước, đồ họa sau & đoạn bị đồ họa đục che** (từ 10/12/2026, `docs/DO_HOA_V3.md` mục 2 & 3.4):
  - lên kế hoạch hình cho mọi câu mà đồ họa không che kín (cảnh mở và cảnh kết quả quanh graphic phải là footage thật, đủ dài để người xem nhận ra);
  - đoạn bị đồ họa đục che kín không cần chọn hình, engine tự bỏ và thay bằng plate;
  - không cắt clip sát lúc đồ họa vào hoặc ra.
  
  Sau `lint`/`build`, đọc dòng `covered:`, `directing` và các dòng `review:` / `cut collides`. Đó là chỗ Claude xem lại về đạo diễn, không phải chỉ tiêu; chỉ điều cần người dùng quyết mới ghi vào `## Chờ người dùng`.
- Sửa spec bằng Python có `assert` chuỗi gốc, hoặc viết lại cả khối. Ở phim 13, một regex sửa gain trong `audio_spec.py` đã thay nhầm mốc thời gian.

**Phim mới (V3 Native):** `overlays` tự route mọi row vào family hoặc composition riêng; phần tử thứ 6 của dòng OV là brief: L1 không cần, L3/L4 phải đủ. Row không khớp là NEEDS_DESIGN. L3/L4 cần spec + style frame + design QA trước animation: `docs/PRODUCTION_QUICKSTART.md` mục 2, chi tiết `docs/DO_HOA_V3.md`.
