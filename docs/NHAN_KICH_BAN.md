# Nhận kịch bản: quy trình chuẩn (bắt buộc, người dùng chốt 03/12/2026)

Đọc file này khi người dùng gửi kịch bản mới (skill doc-pipeline trỏ tới đây). Nhận kịch bản, kể cả khi người dùng chỉ gửi mỗi file, thì **chưa tạo dự án**. Làm đúng 5 bước sau.

1. **Đọc phiếu phim:** `python doc.py intake "<kịch bản>" --save "<scratchpad>/phieu.json"`.
   - Lệnh chỉ đọc, không tạo gì. Nó in phiếu và các lựa chọn cho từng câu hỏi:
     - ngôn ngữ (đoán từ chữ), tựa (dòng đầu), số chữ lời dẫn, số phần, độ dài ước tính, tên thư mục;
     - các khối chỉ dẫn hình `[…]`;
     - giọng gợi ý: giọng các phim trước cùng ngôn ngữ đã dùng, cộng 1–2 giọng mới hợp thuyết minh;
     - **style phim gợi ý** (preset xếp theo nội dung kịch bản, kèm lý do: "khớp: di sản ×20, thế kỷ ×10…");
     - **style đồ họa gợi ý** (2–3 trong bộ 15 style tham khảo của skill `doc-gfx-styles`, kèm lý do).
   - File `.pdf` engine không đọc được. Claude tự đọc rồi điền phiếu tay theo đúng các mục trên.
2. **Cho người dùng xem phiếu:** một bảng ngắn, đúng các dòng engine in. Không dán lại kịch bản.
   - Gửi kèm ảnh mẫu của các style đồ họa được gợi ý (`~/.docpipe/lemo-styles/<slug>/poster.jpg`, bằng SendUserFile nếu đang trong app), để người dùng nhìn trước khi chọn. Thiếu ảnh thì `python ENGINE/tools/lemo_styles.py add <slug>`.
3. **Hỏi bằng AskUserQuestion, đúng 2 lượt.** Mỗi lượt tối đa 4 câu. Lựa chọn đầu tiên là gợi ý của engine, ghi "(Recommended)".
   - **Lượt 1:**
     - **Ngôn ngữ phim** (vi / en).
     - **Style phim:** các preset theo thứ tự engine gợi ý. Mô tả mỗi lựa chọn ghi chất hình (một dòng) và lý do engine gợi ý. Có file style hoặc brief thì người dùng gõ vào Other.
     - **Style đồ họa** (`multiSelect`): 2–3 style engine gợi ý (nhãn: slug; mô tả: trông như thế nào, lấy từ bảng của `doc-gfx-styles`, kèm lý do), cộng lựa chọn "Không, đồ họa theo style phim". Người dùng gõ Other để nêu style khác trong bảng, hoặc nêu font muốn dùng.
     - **Cách chạy:** `now` = từng chặng trong app; `chain` = session điều phối tự chuyển chặng; `overnight` = vào hàng đợi chạy đêm.
   - **Lượt 2:**
     - **Giọng (id AI33):**
       - Lựa chọn lấy từ `doc.py voices <ngôn ngữ đã chốt>`, hoặc từ phần gợi ý của phiếu.
       - Nhãn ghi tên giọng và tốc độ. Mô tả ghi id và "đã dùng ở phim X".
       - Người dùng gõ Other để dán id khác.
       - Nếu ngôn ngữ chốt ở lượt 1 khác ngôn ngữ phiếu đoán, chạy lại `doc.py voices <ngôn ngữ>` trước khi hỏi.
     - **Tựa và thư mục:** giữ như phiếu, hoặc người dùng gõ tên khác.
     - **Lời dẫn:** `keep` = giữ nguyên chữ, chỉ tách câu; `light` = sửa nhẹ cho dễ đọc (viết số thành chữ, tách câu quá dài).
     - **Chi phí** (gộp một câu): "Không stock trả phí, nhạc AI33 theo mặc định của style (Recommended)" / "Có stock trả phí, nhạc mặc định" / "Không stock, ngân sách nhạc khác" (người dùng gõ số credit vào Other).
   - Chỉ dẫn hình mặc định được dùng làm gợi ý b-roll, ghi sẵn trên phiếu. Người dùng muốn khác thì tự nói; không hỏi thêm câu riêng.
   - Mỗi câu chỉ hỏi một lần. Người dùng bỏ qua hoặc nói "mặc định" thì dùng gợi ý của engine.
4. **Ghi câu trả lời vào `phieu.json`** với `"confirmed": true`. Style đồ họa ghi vào `gfx_styles` (danh sách slug; `[]` nếu người dùng chọn "Không"). Font người dùng nêu ghi vào `note`, rồi chặng 3 tải bằng `doc.py <prj> fonts get`.
   - Giọng lạ thì kiểm tra bằng `doc.py voices check <id>`. Một số giọng phim trước đã dùng không có trong danh sách công khai của AI33 nhưng vẫn chạy được.
   - Cho người dùng xem phiếu cuối một lần, dạng bảng. Không hỏi thêm.
5. **Chạy theo "Cách chạy":**
   - `now`: `python doc.py new --intake "<phieu.json>"`, rồi làm chặng 1 ngay trong session này.
   - `chain`: `new --intake`, rồi làm session điều phối (`docs/CHAY_TU_DONG.md`).
   - `overnight`:
     - chép phiếu vào `08. Chạy đêm - Overnight\phieu\`;
     - thêm `{"intake": "<đường dẫn phiếu>"}` vào `queue.json`;
     - nhắc người dùng chạy `tools/overnight.py` (chạy `--dry-run` trước).
   - `new --intake` làm 3 việc:
     - ghi giọng, tốc độ, ngôn ngữ và ngân sách vào `film.json`;
     - tạo `04_Scripts_Code/PHIEU_PHIM.md` và `phieu_phim.json`;
     - mở `05_Renders/HANDOVER.md` với mục "Quyết định của người dùng".

## Sau phiếu phim

- **Không hỏi thêm gì nữa** (xem "Không hỏi giữa chặng" trong skill). Mọi chặng đọc quyết định từ `PHIEU_PHIM.md` / `HANDOVER.md`.
- Chặng 1 làm `Narration.md` theo lựa chọn "Lời dẫn". Với `keep`: không đổi chữ nào, chỉ tách câu và đặt `## `.
- Các khối `[HÌNH…]` không được đọc thành lời. Nếu phiếu ghi dùng chỉ dẫn hình thì chép chúng vào `media_spec.py` làm gợi ý tìm b-roll.

## Kịch bản và file style

- Kịch bản `.md` / `.txt` vào thẳng `Narration.md`; engine vẫn kiểm tra định dạng.
- File khác (`.docx`, `.pdf`) được giữ là `SCRIPT_SOURCE.<ext>`. Claude chuyển nó thành `Narration.md`.
- File style người dùng gửi kèm theo một trong ba dạng:
  - **`.json`:** engine kiểm tra rồi chép thành `04_Scripts_Code/style.json`.
  - **File mô tả hoặc ảnh tham khảo:** engine giữ là `STYLE_BRIEF.<ext>`. Claude viết `style.json` dùng `"extends"`, render thử vài still cho người dùng duyệt, rồi chạy `style set`.
  - **Tên preset:** dùng luôn.
  Chi tiết từng dạng ở `docs/STYLES.md`, mục "Người dùng đưa kịch bản kèm file style".
- Không có file style thì dùng `netflix-cold`. Không hỏi lại; chỉ nhắc một dòng rằng người dùng có thể gửi file style.
- Style dùng cho nhiều phim thì đề nghị người dùng chép vào `ENGINE/styles/<tên>.json` để thành preset. Chỉ commit khi người dùng đồng ý.
