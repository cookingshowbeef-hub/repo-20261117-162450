# Nhận kịch bản: quy trình chuẩn (bắt buộc; người dùng chốt 03/12/2026, Art Direction V3 Native và Adaptive Film Direction 09/12/2026)

Đọc file này khi người dùng gửi kịch bản mới (skill doc-pipeline trỏ tới đây). Nhận kịch bản, kể cả khi người dùng chỉ gửi mỗi file, thì **chưa tạo dự án**. Làm đúng 7 bước sau.

Ở chặng 0, Claude làm việc của một **Film Director** và một **Art Director**: đọc kịch bản rồi tự thiết kế phong cách làm phim (Film Direction) và hướng đồ họa (Art Direction), hai hệ thống riêng, phối hợp hài hoà. Không bị giới hạn trong 4 preset; không chọn preset theo từ khoá.

1. **Đọc phiếu phim:** `python doc.py intake "<kịch bản>" --save "<scratchpad>/phieu.json"`.
   - Lệnh chỉ đọc, không tạo gì. Nó in:
     - phiếu: ngôn ngữ, tựa, số chữ lời dẫn, số phần, độ dài, thư mục, các khối chỉ dẫn hình `[…]`;
     - giọng gợi ý: giọng phim trước cùng ngôn ngữ, cộng 1–2 giọng mới hợp thuyết minh;
     - 4 preset (chỉ để tham khảo, hoặc khi người dùng yêu cầu);
     - **ứng viên Art Direction**: Graphics Skill (kèm trạng thái READY / EXPERIMENTAL / NOT_IMPLEMENTED) và style đồ họa tham khảo;
     - **dàn ý** của kịch bản.
   - Ứng viên chỉ đến từ việc **đếm từ khoá**: dùng để khoanh vùng, **không bao giờ** dùng để quyết định.
   - File `.pdf` engine không đọc được. Claude tự đọc rồi điền phiếu tay theo đúng các mục.
2. **Phân tích kịch bản, viết Film Direction và Art Direction** vào `phieu.json` → `film_direction` và `art_direction` (khung trống đã có sẵn).
   - **Film Direction** (`film_direction`): phong cách riêng của phim này, từ nội dung, góc nhìn và cảm xúc của kịch bản. Có thể pha đặc điểm của nhiều preset hay tạo hướng mới; không tạo preset cố định mới.
     - `summary` (một đoạn), `concept`, `visual_identity`, `color` (hướng màu, contrast, saturation), `pacing` (nhịp dựng, độ dài shot), `broll` (chọn shot), `music`, `sound`, `transition`, `emotional_arc`, `climax_silence` (cách xây cao trào và khoảng lặng).
     - `chapters`: `{tên chương: cảm xúc, nhịp, footage, nhạc, cách xử lý}`. Mỗi chương được khác nhau (hook bí ẩn, địa lý hùng vĩ, giải thích khoa học rõ ràng, hiện tượng mạnh, lịch sử sâu, kết chiêm nghiệm), nhưng giữ nhận diện chung. Đây là **định hướng** cho chọn footage, dựng, nhạc ở các chặng sau; engine chưa áp màu, độ dài cắt hay mức nhạc riêng từng chương.
     - `engine`: thông số engine áp cho **cả phim**, phải điền đủ (để trống thì engine sẽ dùng số cũ của netflix-cold, nên `--check` báo lỗi): `render.grade` (contrast, lift, cool, warm, saturation, vignette, letterbox 0 = tắt), `edit` (target, min, max, fade, plate), `timing` (gap_line, gap_block, act_card), `audio.duck_db`, `rules` (gfx_per_min, music_coverage, music_under_voice_db, suno_cues).
     - `reference_presets` (tùy chọn): preset đã mượn ý.
     - Người dùng chỉ định preset thì `film_direction` = tên preset (ví dụ `"warm-vintage"`).
     - Film Direction **không** chọn palette, font hay token đồ họa: đó là Art Direction.
   - **Đọc:** dàn ý, các khối `[…]` và lời dẫn. Kịch bản dài (trên khoảng 8.000 chữ) thì đọc đoạn mở và đoạn kết của mỗi phần, cộng những chỗ nói về cơ chế hay số liệu.
   - **`analysis`** (bắt buộc đủ 7 mục, mỗi mục 1–3 câu cụ thể của phim này):
     - `subject`: chủ đề trung tâm;
     - `angle`: góc nhìn khai thác;
     - `mechanisms`: cơ chế hoặc hiện tượng cần giải thích;
     - `history_culture`: yếu tố lịch sử và văn hóa;
     - `assets`: tài nguyên hình ảnh có thể dùng (footage, ảnh tư liệu, bản đồ, dữ liệu mở);
     - `graphic_types`: các loại graphic có khả năng xuất hiện;
     - `emotion_pacing`: cảm xúc và nhịp kể.
   - **`summary`:** một đoạn mô tả hướng đồ họa của phim.
   - **Graphics Skill:** `primary` = `{"id", "why", "plan"}`, và `secondary` tối đa 2 skill cùng dạng.
     - Đây là **định hướng nhận diện** của cả phim, không phải giới hạn năng lực. Ở chặng 3, graphic nào thật sự cần thì được nạp thêm skill khác (progressive disclosure: chỉ đọc `SKILL.md` của skill đó, ghi vào `per_graphic`).
     - Skill chưa READY phải có `plan`: làm bằng custom composition (`src/custom/`) hay bằng skill READY nào.
     - Không âm thầm chọn skill NOT_IMPLEMENTED như năng lực đã hoàn thiện.
     - Nếu skill hợp nhất chưa sẵn sàng, ghi rõ phương án thay.
   - **Tham khảo đồ họa** (`gfx_styles`): tối đa 3 slug trong bộ 15 style của `doc-gfx-styles`, chọn vì hợp chủ đề. Không có mẫu hợp thì để trống, không chọn cho đủ số.
     - **Không** đề xuất LiDAR chỉ vì kịch bản có chữ "đền" hay "địa hình". LiDAR chỉ hợp khi phim thật sự nói về khảo sát hay phát hiện thứ bị che phủ.
   - **Palette** (`palette`: `bg`, `ink`, `accent`, `second`, mã `#RRGGBB`), kèm `palette_why`.
   - **Font** (`fonts`: `display`, `body`, `editorial`, `data`), kèm `fonts_why`.
     - Chọn có chủ đích theo chủ đề phim; **không** chép bộ font của preset.
     - Phim tiếng Việt cần font có chữ Việt.
     - Chỉ dùng font đã xác minh quyền dùng thương mại (OFL / Apache / UFL). Font giấy phép không rõ (ví dụ bộ UVN trong thư viện máy) **không** dùng cho phim.
     - Tra font bằng `doc.py fonts find <tên>`.
   - **Nhận diện:** `title`, `lower_third`, `chapter`, `motion`.
     - Ba phần title, lower third, chapter dùng chung nhận diện (palette, font, chất liệu, tinh thần chuyển động).
     - Mỗi phần có composition và animation riêng, hợp vai trò của nó. Không lặp cùng một bố cục hay một kiểu hiện chữ máy móc.
   - **Phim dài** (từ khoảng 20 phút): trong `graphic_types` và `summary`, lên kế hoạch cho sự đa dạng: số liệu, bản đồ, infographic, timeline, scientific visualization. Không để cả phim chỉ có một loại graphic.
   - **`images`** (tùy chọn): đường dẫn ảnh tham khảo khác, ngoài ảnh mẫu của style tham khảo.
   - **Không** viết thông số kỹ thuật thay cho người dùng chọn: cấp L1–L4, kỹ thuật, layout từng graphic là việc của chặng 3.
3. **Kiểm tra:** `python doc.py intake --check "<scratchpad>/phieu.json"`.
   - Lệnh kiểm:
     - Film Direction: đủ thông số engine và đủ các mục sáng tạo, có ít nhất một chương (hoặc preset có thật);
     - đủ 7 mục phân tích;
     - skill có thật, trạng thái của skill, và skill chưa READY có `plan`;
     - tối đa 3 tham khảo;
     - mã màu;
     - font có thật (thư viện máy hoặc Google Fonts), có chữ Việt, có đủ weight; giấy phép chưa xác minh dùng thương mại là **lỗi**;
     - đủ 4 hướng nhận diện.
   - Lệnh ghi bản xem trước `phieu_art_direction.md` cạnh phiếu: mục 0 là **Film Direction Preview**, sau đó là Art Direction.
   - Sửa cho tới khi **0 lỗi**. Cảnh báo thì nói với người dùng.
   - Đây là kiểm tra theo danh mục font. Kiểm tra trên file font thật chạy ở chặng 3, trước khi khoá (`doc.py <prj> fonts check`).
4. **Cho người dùng xem:**
   - phiếu: một bảng ngắn, không dán lại kịch bản;
   - bản xem trước Film Direction + Art Direction (`phieu_art_direction.md`);
   - ảnh mẫu của các style tham khảo (`~/.docpipe/lemo-styles/<slug>/poster.jpg`) và ảnh trong `images`.

   Trong app thì gửi bằng SendUserFile. Thiếu ảnh mẫu thì chạy `python ENGINE/tools/lemo_styles.py add <slug>`.
5. **Hỏi bằng AskUserQuestion, đúng 2 lượt.** Mỗi lượt tối đa 4 câu. Lựa chọn đầu tiên là đề xuất của Claude, ghi "(Recommended)".
   - **Lượt 1:**
     - **Ngôn ngữ phim** (vi / en).
     - **Film Direction** (thay câu "style phim", không thêm câu): "Duyệt Film Direction Claude đề xuất (Recommended)" kèm một dòng tóm tắt; một preset gần nhất làm lựa chọn khác. Người dùng chỉnh từng phần hoặc gửi file style / brief qua Other.
     - **Art Direction:**
       - "Duyệt toàn bộ phương án (Recommended)";
       - "Để chặng 3 tự chọn theo footage" (`art_direction` = `"auto"`).

       Mô tả câu hỏi ghi: muốn chỉnh riêng phần nào (skill, tham khảo, palette, font, title, lower third, chapter, motion) thì gõ vào Other. Không hỏi từng thông số.
     - **Cách chạy:** `now` = từng chặng trong app (mặc định Claude tự làm Chặng 3a); `chain` = session điều phối (chạy Sonnet) tự chuyển chặng `1 → 2 → 3a → 3b`; `overnight` = vào hàng đợi chạy đêm; `agy_3a` = dùng **Antigravity cho Chặng 3a** (tách 2 phiên siêu nhẹ `3a-1` giao việc rồi đóng phiên → `3a-2` mở phiên mới duyệt `reviewpack` để tránh hết hạn cache 5 phút). Khi chọn `chain`, nhắc người dùng gửi câu "Làm phim N, tự chuyển chặng, mỗi chặng một session riêng, đừng hỏi lại.".
   - **Lượt 2:**
     - **Giọng (id AI33):**
       - Lựa chọn lấy từ `doc.py voices <ngôn ngữ đã chốt>`, hoặc từ phần gợi ý của phiếu.
       - Nhãn ghi tên giọng và tốc độ. Mô tả ghi id và "đã dùng ở phim X".
       - Người dùng gõ Other để dán id khác.
       - Nếu ngôn ngữ chốt ở lượt 1 khác ngôn ngữ phiếu đoán, chạy lại `doc.py voices <ngôn ngữ>` trước khi hỏi.
     - **Tựa, thư mục và lời dẫn** (gộp một câu): "Giữ tựa + thư mục như phiếu, giữ nguyên chữ lời dẫn — keep (Recommended)" / "Giữ tựa + thư mục, sửa nhẹ lời dẫn cho dễ đọc — light" (muốn đổi tựa hay tên thư mục thì gõ vào Other).
     - **Thư mục nguồn B-Roll trên NAS (`nas_folders`):**
       - Nếu người dùng đã gửi kèm đường dẫn folder NAS cùng kịch bản: đặt `"(Recommended) Quét folder NAS: <đường dẫn>"` lên đầu.
       - Nếu chưa gửi: `"Dán đường dẫn folder NAS vào Other (Claude sẽ quét NAS đầu Chặng 2 và lập danh sách cảnh còn thiếu để tải bổ sung)"` và `"Không có folder NAS riêng — tìm trực tiếp trên Pexels/Pixabay/Commons"`.
     - **Chi phí** (gộp một câu): "Không stock trả phí, nhạc AI33 theo Film Direction (Recommended)" / "Có stock trả phí, nhạc mặc định" / "Không stock, ngân sách nhạc khác" (người dùng gõ số credit vào Other).
   - Chỉ dẫn hình mặc định được dùng làm gợi ý b-roll, ghi sẵn trên phiếu. Người dùng muốn khác thì tự nói; không hỏi thêm câu riêng.
   - Mỗi câu chỉ hỏi một lần. Người dùng bỏ qua hoặc nói "mặc định" thì dùng đề xuất của Claude.
6. **Ghi câu trả lời vào `phieu.json`** với `"confirmed": true`.
   - Người dùng chỉnh Film Direction hay Art Direction (gõ ở Other) thì sửa đúng phần đó, chạy lại `--check` cho tới 0 lỗi.
   - Font người dùng nêu ghi vào `art_direction.fonts.<vai trò>`.
   - Giọng lạ thì kiểm tra bằng `doc.py voices check <id>`. Một số giọng phim trước đã dùng không có trong danh sách công khai của AI33 nhưng vẫn chạy được.
   - Cho người dùng xem phiếu cuối một lần, dạng bảng. Không hỏi thêm.
7. **Chạy theo "Cách chạy":**
   - `now`: `python doc.py new --intake "<phieu.json>"`, rồi làm chặng 1 ngay trong session này.
   - `chain`: `new --intake`, rồi làm session điều phối (`docs/CHAY_TU_DONG.md`).
   - `overnight`:
     - chép phiếu (đã có Art Direction) vào `08. Chạy đêm - Overnight\phieu\`;
     - thêm `{"intake": "<đường dẫn phiếu>"}` vào `queue.json`;
     - nhắc người dùng chạy `tools/overnight.py` (chạy `--dry-run` trước).
   - `new --intake` làm 4 việc:
     - ghi giọng, tốc độ, ngôn ngữ và ngân sách vào `film.json` (phim mới luôn có `"gfx_routing": "v3"`);
     - ghi Art Direction vào `04_Scripts_Code/gfx_skills.json` với `"status": "proposal"`;
     - tạo `04_Scripts_Code/PHIEU_PHIM.md` và `phieu_phim.json`;
     - mở `05_Renders/HANDOVER.md` với mục "Quyết định của người dùng".
   - Phiếu có Art Direction chưa đạt `--check` thì `new --intake` dừng và in lỗi. Phiếu không có Art Direction (khung trống, ví dụ hàng đợi đêm chỉ có kịch bản) thì chạy với `"auto"`: chặng 3 tự chọn.

## Sau phiếu phim

- **Không hỏi thêm gì nữa** (xem "Không hỏi giữa chặng" trong skill). Mọi chặng đọc quyết định từ `PHIEU_PHIM.md` / `HANDOVER.md`.
- Chặng 1 làm `Narration.md` theo lựa chọn "Lời dẫn". Với `keep`: không đổi chữ nào, chỉ tách câu và đặt `## `.
- Các khối `[HÌNH…]` không được đọc thành lời. Nếu phiếu ghi dùng chỉ dẫn hình thì chép chúng vào `media_spec.py` làm gợi ý tìm b-roll.
- **Chặng 3 chốt Art Direction** (skill `documentary-graphics`, mục 1):
  - đọc `gfx_skills.json` (phương án dự kiến);
  - đối chiếu với footage, asset và lời dẫn thực tế;
  - đổi phần nào có lý do thì ghi vào `changes` (`what`, `why`);
  - tải font (`doc.py <prj> fonts get "<Family>" --slot <vai trò>`), rồi `doc.py <prj> fonts check` phải 0 lỗi (file có thật, chữ Việt, weight, giấy phép đọc từ file);
  - đặt `"status": "locked"`.
- Khoá là khoá **nhận diện** (palette, font, tinh thần title / lower third / chapter, motion). Bố cục từng graphic vẫn thiết kế tự do theo lời dẫn.

  Không tạo file cấu hình khác. `doc.py <prj> status` báo PENDING khi file vẫn là `proposal`.

## Phương án mẫu

- `docs/examples/ART_DIRECTION_SRI_LANKA.md`: Art Direction người dùng duyệt ngày 09/12/2026, để xem một phương án đạt chuẩn trông thế nào.
- Đây **không** phải preset. Không chép palette, font hay skill của nó sang phim khác; mỗi phim tự phân tích kịch bản của mình.

## Phim cũ

- Phim cũ (không có `"gfx_routing": "v3"`) giữ nguyên chế độ `compat`. Phiếu cũ có `art_direction` là `"auto"` hoặc lời của người dùng vẫn chạy được: router chọn ở chặng 3.

## Kịch bản và file style

- Kịch bản `.md` / `.txt` vào thẳng `Narration.md`; engine vẫn kiểm tra định dạng.
- File khác (`.docx`, `.pdf`) được giữ là `SCRIPT_SOURCE.<ext>`. Claude chuyển nó thành `Narration.md`.
- File style người dùng gửi kèm theo một trong ba dạng:
  - **`.json`:** engine kiểm tra rồi chép thành `04_Scripts_Code/style.json`.
  - **File mô tả hoặc ảnh tham khảo:** engine giữ là `STYLE_BRIEF.<ext>`. Claude viết `style.json` dùng `"extends"`, render thử vài still cho người dùng duyệt, rồi chạy `style set`.
  - **Tên preset:** dùng luôn.
  Chi tiết từng dạng ở `docs/STYLES.md`, mục "Người dùng đưa kịch bản kèm file style".
- File style chỉ quyết định phong cách phim (màu, nhịp, âm thanh). Art Direction đồ họa vẫn viết theo bước 2.
- Không có file style thì dùng Film Direction đã duyệt ở phiếu. Chỉ nhắc một dòng rằng người dùng có thể gửi file style.

## Sau khi tạo dự án: khoá và giữ nhất quán

- `doc.py new --intake` ghi Film Direction vào `04_Scripts_Code/style.json` (`"status": "proposal"`, `film.json` `"style": "style.json"`) và Art Direction vào `gfx_skills.json`. Đây là hai nguồn cấu hình duy nhất; không tạo file khác.
- Phiếu đã được người dùng duyệt thì chạy `doc.py <prj> style lock` ngay. Art Direction khoá ở chặng 3 sau khi có `design` token và `fonts check` 0 lỗi: `doc.py <prj> style lock gfx`.
- Mọi session, Lean Worker, Antigravity và chạy đêm đọc định hướng bằng `doc.py <prj> style` (manifest đồ họa chỉ mang phần cần: concept, visual identity, màu, chương của graphic đó).
- Đổi phong cách sau khi khoá phải có lý do: `doc.py <prj> style lock [gfx] --note "..."`. Chưa ghi thì `style`, `lint` báo `FILM_DIRECTION_CHANGED_AFTER_LOCK`; đồ họa thì `doc.py <prj> gfx` và job manifest dừng với `GFX_CHANGED_AFTER_LOCK`.
- Phim tạo không có phiếu (`doc.py new` không `--style`) hay phiếu `film_direction: "auto"`: `style.json` trống, chặng 1 viết nó trước voice/timeline.
- Style dùng cho nhiều phim thì đề nghị người dùng chép vào `ENGINE/styles/<tên>.json` để thành preset. Chỉ commit khi người dùng đồng ý.
