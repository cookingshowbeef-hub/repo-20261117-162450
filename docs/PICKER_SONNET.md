# Chọn b-roll và ảnh bằng agent Sonnet (chặng 2)

Phiên chính không mở bảng ảnh. Mỗi agent nhận **2–3 bộ b-roll** (khoảng 30–45 từ khóa; mỗi agent tốn một khoản cố định khoảng 60–80k token Sonnet nên gộp bộ thì rẻ hơn) hoặc một nhóm chủ đề ảnh Commons. Agent chạy với `model: "sonnet"`, `subagent_type: "general-purpose"`. Agent xem ảnh, chạy `pick`, ghi danh sách ảnh dùng được, rồi trả về **tối đa 10 dòng**. Ảnh không bao giờ vào hội thoại chính.

Chuẩn bị trước khi giao:
- **Nếu dự án có `nas_folders` (bước đầu tiên bắt buộc của Chặng 2):** chạy `python doc.py <prj> nas scan` để sinh các bảng gộp `1440×1248` `02_B-Roll/local/sheets/nas_mini_NN.jpg` kèm file nhẹ `nas_mini_NN.tsv` (~2 KB/bảng, mã `lk:<id>`). Giao agent Sonnet duyệt kho NAS trước, xong chạy `python doc.py <prj> nas gaps --handover` để lập danh sách cảnh còn thiếu (`02_B-Roll/MISSING_NAS_BROLL.md`) cho người dùng tải bổ sung.
- **Khi tìm trên Pexels/Pixabay (không có NAS, người dùng yêu cầu bù stock, hoặc chạy đêm `overnight.py` lấp tạm):** chạy **1 lệnh gộp** `python doc.py <prj> search --all` (tự cache 24h, tải thumbnail song song, tạo sẵn `02_B-Roll/candidates/<set>/mini_N.jpg` khổ `1536×972` không cần gọi thêm `mini_sheets.py`, và lưu luôn link CDN để `fetch` tốn 0 API call).
- `python doc.py <prj> commons` để có các bảng gộp `1536×1350` `03_Images/commons/sheets/board_NN.jpg` + `photos.tsv` (~12 KB).
- Có thể giao nhiều agent cùng lúc, mỗi agent 2–4 bộ; chúng ghi vào `picks.json` bằng **1 lệnh `pick` gộp** (hỗ trợ gắn `@<Place>` ngay sau mô tả).

## Xác minh địa danh (mọi nguồn: Pexels, Pixabay, thư viện footage riêng)

Mỗi clip được chọn thuộc đúng một trong ba mức. Các mức ghi bằng chính `pick` và trường `where` sẵn có:

| Mức | Khi nào | Ghi thế nào | Được dùng |
|---|---|---|---|
| **Location Verified** | Tên file hoặc slug/metadata nguồn ghi đúng địa danh **và** hình khớp: thấy được công trình, địa hình hay chi tiết nhận ra được | `--where "<Địa danh>"` | Cho câu, lower third hay bản đồ nói đúng địa danh đó |
| **Representative B-roll** | Chỉ minh họa ý chung (rừng mưa, đồi chè, bãi biển, mưa) | `generic` | Cho câu nói ý chung. Không bao giờ đặt dưới tên một địa danh |
| **Location Unverified** | Chưa có căn cứ: chỉ có tên thư mục, tên file mơ hồ, hoặc hình không đủ để nhận ra | `generic`, mô tả kết thúc bằng ` ~`, ghi chú `(unverified: <lý do>)` | Như Representative, và chỉ khi trong hình không có gì mâu thuẫn |

- **Tên thư mục không phải căn cứ.** Thư viện riêng thường xếp clip theo thư mục địa danh, và cột `where` trong `clips.tsv` / `index.json` lấy từ tên thư mục. Coi cột đó là Unverified cho đến khi tên file hoặc hình xác nhận.
- **Clip quay ở nước khác** (tên file ghi nơi khác, hoặc thấy chữ, biển báo, kiến trúc, loài vật của nước khác) không bao giờ minh họa một địa danh cụ thể. Nó chỉ được lấp câu thật sự chung, khi không có gì trong hình làm người xem hiểu sai. Ghi `(filmed in <nơi>)`.
- Nghi ngờ thì hạ một mức. Thà để câu nói về địa danh dùng ít clip đúng hơn là dùng clip sai.

Phiên chính đọc kết quả tóm tắt và ghi vào `HANDOVER.md`. Nếu nghi một lựa chọn, hỏi lại agent đó bằng SendMessage thay vì tự mở ảnh.

## Mẫu yêu cầu: b-roll

Thay `<...>` rồi gửi nguyên văn làm `prompt`:

```
You vet stock-video candidates for a Netflix-style documentary, "<FILM TITLE>", about <one-line subject>.
Project: <full project path>
Engine: D:\4. bot\documentary\06. Kịch bản & Công cụ Code - Scripts & Engine\03. Doc Pipeline - Quy trình Phim tài liệu
Sets (do them one after another, same rules): <set>: <the comment above the set in media_spec.py>; <set2>: <comment>; ...

The film needs about one picture every 3.6 s, so most queries need 2-3 usable clips. Coverage matters as much as precision.
1. Read every 02_B-Roll/candidates/<set>/mini_N.jpg with the Read tool. Each tile is labelled "<code> <query>" (code = px:<id> or pb:<id>).
   02_B-Roll/candidates/<set>/candidates.json gives each code's full query, page slug and author.
2. For each query, pick 2-3 tiles that fit what the query says (the best first). A tile that shows the idea but not exactly
   (an empty corridor for "crowded corridor", a generic office for a specific one) is still picked, with " ~" at the end of its
   description and a note on why. Pick nothing for a query only when every tile breaks a rule in step 3 or is plainly off-topic.
3. Reject outright: flags or signs of another country; visible text in the wrong language; logos or watermarks;
   blurred, low-detail or off-topic frames (e.g. a hotel room standing in for a classroom); close-up faces of children.
4. Place rule (3 levels). VERIFIED: the slug in candidates.json names the place AND the frame fits it (a landmark, terrain or
   detail you can recognise): add --where "<Place>". REPRESENTATIVE: the clip only shows the general idea: generic.
   UNVERIFIED: no evidence (a look-alike, a vague slug): generic, " ~" and "(unverified: <why>)" in the note.
   A look-alike street is never captioned as the place. A clip whose slug names a place in another country (Istanbul, Lagos,
   an Indian city) is never used for a line naming a specific place: generic, " ~" and "(filmed in <place>)", only to fill
   general lines where nothing on screen gives it away. In doubt, go one level down.
5. Save ALL picks in ONE batched command (append `@Place` for verified locations; omit `@Place` for generic):
   cd "<engine>" && python doc.py "<project>" pick px:123="short description" pb:45="short description" px:678="Yakutsk street"@Yakutsk
   Descriptions: 2-6 English words of what is on screen.
6. Write 02_B-Roll/candidates/<set>/picker_notes.md per set: one line per query (picked codes, ~ marks, or "none: <why>"), plus every rejection with its reason.
7. Reply in at most 10 lines: per set the number of picks and of "~" picks, the queries left empty (list them), anything the director should look at.
   No image descriptions beyond that.
```

## Mẫu yêu cầu: b-roll từ thư mục NAS (`lk:*`)

```
You vet local/NAS footage for a Netflix-style documentary, "<FILM TITLE>", about <one-line subject>.
Project: <full project path>
Engine: D:\4. bot\documentary\06. Kịch bản & Công cụ Code - Scripts & Engine\03. Doc Pipeline - Quy trình Phim tài liệu
NAS sheets assigned to you: <nas_mini_01, nas_mini_02, ...>
Target sets/queries from media_spec.BROLL: <paste the sets & queries this agent should match>

1. For each assigned sheet `nas_mini_NN`, read ONLY its ~2 KB sidecar `02_B-Roll/local/sheets/nas_mini_NN.tsv` and image `02_B-Roll/local/sheets/nas_mini_NN.jpg` with the Read tool (DO NOT read the full `clips.tsv` or `index.json`).
2. Pick every clean 16:9 clip that matches any subject/query of the film. Include relevant English query keywords in your 3-8 word
   description so `doc.py <prj> nas gaps` accurately sees which queries are covered.
3. Reject: watermarks/logos, wrong-country signs/flags, blurred/broken frames, close-up faces of children.
4. Place rule (3 levels): subfolder name alone is NEVER evidence of location. Append `@<Place>` ONLY when the file name AND visual
   landmark/terrain confirm that exact place; otherwise leave default `generic` (add " ~" if unverified look-alike).
5. Save ALL picks in ONE batched command:
   cd "<engine>" && python doc.py "<project>" pick lk:grp_001="english description matching query" lk:grp_009="verified landmark"@Place
6. Reply in at most 10 lines: picked count per group, which media_spec queries got 2+ clips, 1 clip, or 0 clips from NAS.
```

## Mẫu yêu cầu: ảnh Commons

```
You vet archival photos (Wikimedia Commons) for a Netflix-style documentary, "<FILM TITLE>".
Project: <full project path>
Topics: <topic1, topic2, ...>

1. Read `03_Images/commons/sheets/photos.tsv` (compact ~12 KB table with `topic#n`, dimensions, title, description — NEVER read the huge `03_Images/commons/manifest.json`!) and read the combined 1536px contact boards `03_Images/commons/sheets/board_NN.jpg` with the Read tool. Each tile is labelled `<topic>#<n> <title>`.
2. Keep a photo only if it clearly shows the topic, is sharp enough for a 1920x1080 frame with a slow push-in, and has no
   watermark, collage, map screenshot, text-heavy poster or close-up face of a child. Keep a place photo only if its title or
   description names that place.
3. Write 03_Images/commons/sheets/usable.md: per topic, the kept codes as photo:<topic>#n with 3-6 words each, best first, then
   the rejected numbers with a short reason.
4. Reply in at most 10 lines: kept count per topic and any topic with fewer than 3 usable photos.
```

## Ghi chú

- Sonnet rẻ hơn mô hình của phiên chính, và ảnh nằm trong ngữ cảnh của agent, nên hội thoại chính không phình theo số bảng ảnh.
- Thử trên phim 13 (bộ hospital + migrants, một agent): 76 clip so với 75 phim đã chọn, giữ 73% lựa chọn cũ; 29 clip đúng ý (không `~`) thì 25 trùng phim 13. Khoảng 100k token Sonnet cho cả hai bộ, bằng lần thử một bộ trước đó, nên gộp bộ giảm một nửa chi phí mỗi bộ.
- Mô tả kết thúc bằng ` ~` là hình gần đúng: dùng được để lấp chỗ, nhưng ưu tiên hình khác khi gán vào kịch bản, và để ý ở vòng góp ý.
- Agent làm sai thì sửa thẳng `picks.json` (xóa mã) hoặc chạy lại `pick` với mô tả đúng; không cần render lại gì.
- Mắt người vẫn là bước duyệt cuối: các lựa chọn hiện trên timeline Resolve ở vòng góp ý (`review`).
