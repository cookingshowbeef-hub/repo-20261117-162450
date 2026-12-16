---
name: doc-pipeline
description: Làm phim tài liệu lời dẫn AI với Film Direction riêng cho từng phim (Claude thiết kế màu, nhịp, nhạc, âm thanh, chương; 4 preset Netflix lạnh, ấm cổ điển, explainer, noir chỉ để tham khảo hoặc khi người dùng yêu cầu) bằng engine doc.py (Aral V2 / Pagpag / Oymyakon) - kịch bản, giọng đọc, b-roll, đồ họa Remotion, nhạc, rồi dựng sẵn timeline DaVinci Resolve (mặc định: timeline.fcpxml) hoặc Adobe Premiere Pro (tùy chọn khi film.json đặt "editor": "premiere") để người dùng xem, chỉnh và tự xuất bản cuối. Use for any documentary film task in "D:\4. bot\documentary": new film, film direction / edit style (doc.py style, style lock, style set, styles/*.json), voice, b-roll search, graphics, audio mix, DaVinci Resolve timeline (review/resolve/notes/push/pull), Premiere timeline (premiere), QC, credits, or when the user mentions doc.py, timeline.fcpxml, timeline.xml, Resolve, Premiere, a film number like "phim 12", or Resolve markers/EDL.
---

# Doc pipeline - phim tài liệu lời dẫn AI

Engine nằm ở `D:\4. bot\documentary\06. Kịch bản & Công cụ Code - Scripts & Engine\03. Doc Pipeline - Quy trình Phim tài liệu\` (gọi tắt là ENGINE). Trên máy khác ổ đĩa có thể khác: tìm thư mục chứa `doc.py`. Máy chưa cài xong thì làm theo `ENGINE/SETUP_CLAUDE.md` rồi chạy `python setup_check.py`.

**Chỉ đọc tài liệu khi cần** (skill này cố ý ngắn để mỗi chặng không phải nạp phần của chặng khác):

| Khi nào | Đọc |
|---|---|
| Nhận kịch bản mới | `docs/NHAN_KICH_BAN.md` (**bắt buộc**, xem mục dưới) |
| Chạy `chain` / `overnight` | `docs/CHAY_TU_DONG.md` |
| Từng bước, luật dựng | `docs/QUY_TRINH.md` (chỉ mục của chặng đang làm) |
| Film Direction, preset, chỉnh style | `docs/STYLES.md` (cách viết Film Direction: `docs/NHAN_KICH_BAN.md`) |
| Thiết kế đồ họa theo phong cách tham khảo, tải font theo tên | skill `doc-gfx-styles` |
| Chọn skill đồ họa (cutaway, bản đồ, cơ chế khoa học...), kit kỹ thuật chuyển động, cấp L1–L4, font theo vai trò | skill `documentary-graphics` (đọc `SKILL_REGISTRY.json` trước; phim mới chỉ đi V3: family hoặc composition riêng) |
| Chọn b-roll bằng agent; xác minh địa danh (Verified / Representative / Unverified, tên thư mục không phải căn cứ) | `docs/PICKER_SONNET.md` |
| Vẫn thiếu b-roll: clip AI Muse (dự phòng) | `docs/QUY_TRINH.md` mục 3, "Thiếu b-roll" |
| Chặng 3a/3b: kế hoạch hình | `docs/KE_HOACH_HINH.md` |
| Chặng 3a: đồ họa V3 (Claude Opus tự đạo diễn, chia subagent code song song, tự duyệt reviewpack & xuất MOV; bridge Antigravity tùy chọn) | `docs/DO_HOA_V3.md` mục 0, 2, 3, 8, rồi `docs/PRODUCTION_QUICKSTART.md` mục 2 (nếu người dùng yêu cầu dùng bridge: `AGENT_BRIDGE.md` mục 2) |
| Bảo trì phim cũ (01–20, component legacy) | `docs/QUY_TRINH.md` mục "Phim cũ" |
| Mở timeline, góp ý, lỗi Premiere/Resolve/engine | `docs/TIMELINE_VA_BAI_HOC.md` |
| Duyệt phim | `docs/QC_CHECKLIST.md` |

## Phân vai (người dùng đã chốt)

- **Người dùng**:
  - viết và sửa lời dẫn (`04_Scripts_Code/Narration.md`);
  - mở timeline Claude dựng sẵn trên DaVinci Resolve (`05_Renders/review/timeline.fcpxml`, mặc định cho phim mới; hoặc Premiere nếu `film.json` đặt `"editor": "premiere"`), chỉnh, rồi tự xuất bản cuối.
- **Claude** làm mọi việc còn lại:
  - kịch bản hình, kiểm chứng số liệu;
  - giọng đọc, b-roll, ảnh;
  - đồ họa Remotion, nhạc, tiếng động;
  - file timeline đầy đủ;
  - đọc góp ý và dựng vòng mới;
  - QC trên bản cuối.
- **Không render phim cuối bằng ffmpeg trừ khi được yêu cầu.**

## Lệnh (chạy từ ENGINE; `<prj>` là số thư mục dự án, ví dụ `12`)

```
python doc.py styles                                   # 4 preset (tham khảo; phim mới dùng Film Direction riêng)
python doc.py intake "<kịch bản>" --save phieu.json   # phiếu phim: đọc kịch bản, gợi ý mọi câu cần hỏi (không tạo gì)
python doc.py voices vi | en [từ khóa] | check <id>     # giọng AI33 (ElevenLabs + Vbee), giọng phim trước dùng lên đầu
python doc.py new --intake phieu.json                   # tạo dự án từ phiếu đã trả lời (cách chuẩn)
python doc.py new "12. Tên phim (20 Phút) - slug" "FILM TITLE" --script <file> [--style <preset | style.json | brief>]   # không --style: Film Direction trống, chặng 1 viết
python doc.py <prj> style [set <preset | file.json | brief>] [-v]   # xem Film Direction / Art Direction (-v in đủ notes.chapters); set tự đồng bộ src/style.json
python doc.py <prj> style lock [gfx] [--note "vì sao"] | style sync # chốt Film/Art Direction (tự đồng bộ src/style.json); style sync đồng bộ thủ công
python doc.py <prj> voice | timeline | script
python doc.py <prj> nas [scan ["<folder>"...] | gaps [--handover] | list]   # đầu chặng 2: quét folder NAS người dùng gửi -> mini-sheet lk:* + xuất MISSING_NAS_BROLL.md
python doc.py <prj> search <set> | pick px:ID="mô tả" lk:ID="mô tả" ... | fetch | commons | freesound ...
python doc.py <prj> overlays | gfx stills | gfx
python doc.py [<prj>] fonts find <tên> | get "<Family>" [--slot display|body|editorial|data]   # font miễn phí theo tên (Google Fonts)
python doc.py <prj> music make <cue> "<prompt>" | music lib <từ khóa> | music credits
python doc.py <prj> lint           # mọi lỗi kế hoạch trong một lần, không ghi gì; sửa đến khi sạch
python doc.py <prj> build          # timeline + overlays + edit, khi lint đã sạch
python doc.py <prj> audio final
python doc.py <prj> review         # mặc định DaVinci Resolve -> 05_Renders/review/timeline.fcpxml (lần sau timeline_v2.fcpxml...; chạy premiere nếu "editor": "premiere")
python doc.py <prj> resolve        # luôn dựng timeline DaVinci Resolve (.fcpxml), kể cả khi "editor": "premiere"
python doc.py <prj> premiere       # tùy chọn dựng timeline Adobe Premiere Pro -> 05_Renders/premiere/timeline.xml (lần sau timeline_v2.xml...)
python doc.py <prj> notes <file.edl> | qc "<file>" | credits
python doc.py <prj> status        # đầu mỗi chặng: trạng thái từng phần + việc kế tiếp (thay vì tự đọc nhiều thư mục)
python doc.py <prj> gfxbrief [ids...] [--blocked|--stale|--l3]      # gói brief siêu gọn (~12 dòng/graphic: Art Direction + B-roll V1 + word@0.24 + brief; thay đọc JOB_*.json + edit.json)
python doc.py <prj> gfxpack [ids...] [--workers 4] [--sync]         # chia lô đồ họa thành các file src/custom/<GID>_<kind>.jsx + shard_NN.md để chạy 3-4 subagent code song song (tự gom custom/index.js)
python doc.py <prj> checkgfx <id...> [--draft] [--bg <file>]        # vòng lặp kiểm gộp ~3s/graphic: tự sync custom/index.js + bundle cache + 1 Chrome QA + styleframe + ghép trên B-roll thật
python doc.py <prj> reviewpack [ids...] [--pending]                 # bảng duyệt 1568px trên B-roll thật (4 cột, không che kicker) + tiền kiểm tự động để Opus duyệt khắt khe
python doc.py <prj> job <id[,id2...]>                               # JOB_<id>.json tự sinh; hoặc gộp nhiều id
python doc.py <prj> job G01,G02 --design-qa PASS|FAIL --checks all=pass,... [--note "..."]  # ghi design QA hàng loạt (all=pass tiết kiệm lệnh & token)
python doc.py <prj> runjob <id...> [--dry-run|--preview|--draft|--force|--workers N]        # render + kiểm + QA + sheet; persistent bundle cache, --preview tự ghép trên B-roll V1
python tools/lean_worker.py <prj> <id> --task-file f.md             # Lean Worker dự phòng (khi không có Antigravity và người dùng đồng ý)
python doc.py <prj> xmlcheck      # kiểm XML Premiere sau premiere (không sửa XML; sạch ≠ import thành công)
```

## Luật cứng (người dùng đã yêu cầu)

- **Xuất 1080p.** Chỉ làm 4K khi người dùng yêu cầu.
- **Không dùng OpenAI để tạo ảnh.**
- **Stock trả phí** chỉ dùng khi phiếu phim cho phép.
- **Luôn giữ:**
  - lời dẫn AI, không phỏng vấn quay thật;
  - đồ họa gắn đúng chữ trong lời dẫn, chia theo visual beat, không phủ cả đoạn;
  - b-roll đúng nội dung từng câu, không lặp lại.
- **Clip `generic` không bao giờ được gọi tên là một địa danh** (luật trung thực địa điểm).
- **Nhạc:**
  - cue chính tạo bằng Suno qua AI33 (`music make`, ~3.600 credit cho 2 bản không lời);
  - phần nối lấy từ kho 244 bài (`music lib`);
  - **không dùng vidIQ để tạo nhạc**;
  - chi tiết: `QUY_TRINH.md` mục 7.
- **Film Direction (phim mới, người dùng chốt 09/12/2026):** Claude làm đạo diễn, tự thiết kế phong cách phim từ kịch bản; không bắt buộc chọn 1 trong 4 preset, không mặc định kế thừa `netflix-cold`.
  - Nằm ở `04_Scripts_Code/style.json` của phim (`film.json` `"style": "style.json"`), `"status": "proposal"` → `"locked"`. Thứ tự đè: DEFAULTS ← style ← `film.json`.
  - **Ở mỗi chặng chạy `doc.py <prj> style` và làm theo thông số + `notes` (concept, màu, nhịp, shot, nhạc, âm thanh, chuyển cảnh, cảm xúc, cao trào/khoảng lặng, `notes.chapters`).** Không đổi phong cách tổng thể giữa chừng; đổi thì `style lock --note`.
  - `notes.chapters` là định hướng từng chương (chọn footage, nhịp cắt trong giới hạn, nhạc, xử lý). Engine **chưa** áp màu / độ dài cắt / mức nhạc riêng từng chương: không nói là engine đã làm.
  - 4 preset giữ để tham khảo, khi người dùng yêu cầu, và cho phim cũ. Phim preset thì làm theo `rules` + `notes` của preset đó.
  - **Footage là nền tảng kể chuyện** (11/12/2026): đồ họa chỉ thêm khi cho thấy điều footage và lời không cho thấy; footage đủ thì để sạch. `rules.gfx_per_min`, thời lượng, tỉ lệ che đều là gợi ý xem lại, không phải quota.
  - Đồ họa do **Art Direction** quyết định (`gfx_skills.json`: palette, `design` token, font 4 vai trò); Film Direction không ghi đè. Thiếu token thì `DESIGN_REQUEST`, không có phong cách cũ dự phòng. Sau `style lock gfx`, đổi palette/token/font phải `--note`, nếu không `doc.py <prj> gfx` dừng. Không sửa hằng số màu/font trong JSX.
  - **Người dùng nêu tên font thì tự tải, không hỏi lại** (`doc.py <prj> fonts get`). Font thương mại thì dùng bản miễn phí gần giống mà lệnh gợi ý; phim tiếng Việt phải dùng font có chữ Việt. Chi tiết: skill `doc-gfx-styles`.
- **Key API** đọc lúc chạy (biến môi trường, rồi `%USERPROFILE%\.docpipe\keys.env`).
  - Thiếu key: ghi vào `## Chờ người dùng`. Key người dùng đưa chỉ thêm vào `keys.env`.
  - **Không bao giờ in, ghi hay commit key.**
- Không đưa email hay thông tin cá nhân của người dùng ra dịch vụ ngoài.
- **Không xóa file:**
  - giữa chặng: ghi vào `## Chờ người dùng`;
  - có người dùng: hỏi trước;
  - ưu tiên di chuyển thay vì xóa.
- **Không sửa kho footage gốc.**
- **Không cập nhật DaVinci Resolve lên 21.1 trở lên.**
- **Không sửa trực tiếp trong Premiere hay Resolve; luôn xuất một timeline mới (người dùng chốt 04/12/2026).**
  - Không dùng MCP `davinci-resolve` hay computer use để chỉnh timeline, clip, marker hay project của người dùng. `push` chỉ chạy khi người dùng yêu cầu rõ.
  - Mọi chỉnh sửa đi qua engine: sửa spec / `film.json` → `lint` → `build` → `review` (mặc định ra `05_Renders/review/timeline*.fcpxml` cho DaVinci Resolve; nếu phim đặt `"editor": "premiere"` thì chạy `premiere` + `xmlcheck`).
  - Engine không bao giờ ghi đè timeline cũ: lần đầu `timeline.fcpxml` (hoặc `timeline.xml`), các lần sau `timeline_v2.fcpxml`, `timeline_v3.fcpxml`... Không xóa hay đổi tên bản cũ.
  - Báo người dùng tên file mới để import. Nhắc một dòng: phần họ chỉnh tay trên timeline cũ không có trong bản mới.

## Nhận kịch bản (bắt buộc, người dùng chốt 03/12/2026)

Nhận kịch bản (kể cả khi người dùng chỉ gửi mỗi file) thì **chưa tạo dự án**. Làm đúng `docs/NHAN_KICH_BAN.md`:
1. Chạy `doc.py intake --save phieu.json`. Từ khoá chỉ cho **ứng viên**, không quyết định.
2. **Làm Film Director và Art Director:** đọc kịch bản (dàn ý, khối `[…]`, lời dẫn), rồi viết vào phiếu:
   - `film_direction`: concept, visual identity, màu (contrast, saturation), nhịp và độ dài shot, chọn shot, nhạc, âm thanh, chuyển cảnh, cảm xúc, cao trào và khoảng lặng, từng chương, cộng các thông số engine (`engine`); không bắt buộc preset;
   - `art_direction`: phân tích 7 mục;
   - Graphics Skill chính + ≤2 phụ, kèm trạng thái; skill chưa READY phải có `plan`;
   - 0–3 tham khảo (chỉ mẫu thật sự hợp), palette;
   - font 4 vai trò chọn theo chủ đề, giấy phép dùng thương mại đã xác minh;
   - title, lower third, chapter, motion.

   Chạy `doc.py intake --check phieu.json` tới 0 lỗi.
3. Cho người dùng xem phiếu, bản xem trước `phieu_art_direction.md` (Film Direction Preview + Art Direction) và ảnh mẫu.
4. Hỏi **2 lượt AskUserQuestion**:
   - lượt 1: ngôn ngữ, **Film Direction** (duyệt / chỉnh / dùng preset nếu người dùng muốn), **Art Direction** (duyệt toàn bộ / để chặng 3a chọn; chỉnh từng phần qua Other), cách chạy now/chain/overnight;
   - lượt 2: giọng (id AI33), tựa/thư mục + lời dẫn keep/light, **thư mục nguồn B-Roll trên NAS (`nas_folders`: người dùng tự gửi/dán đường dẫn folder vào Other, hoặc chọn không có folder NAS riêng)**, chi phí (stock trả phí + ngân sách nhạc).
5. Ghi câu trả lời vào `phieu.json`, chạy `doc.py new --intake` (Film Direction vào `style.json`, Art Direction vào `gfx_skills.json`, cả hai `"status": "proposal"`), `doc.py <prj> style lock`, rồi làm theo "Cách chạy".

Đây là lần hỏi duy nhất của cả phim.

## Một chặng = một session (bắt buộc)

Phim 13 làm trọn trong một session tốn ~70–110% hạn mức 5 giờ của gói Pro: hội thoại phình tới 373k token. Mục tiêu là ≤ 25% cho cả phim, nên **mỗi chặng chạy trong một session mới** và chỉ đọc file của chặng đó. Hết chặng thì ghi bàn giao rồi dừng.

| Chặng | Model | Đọc | Lệnh | Xong khi có |
|---|---|---|---|---|
| **1. Kịch bản + giọng** | Opus | `PHIEU_PHIM.md`, kịch bản và file style của người dùng, `QUY_TRINH.md` mục 0–2, `film.json` của phim mẫu | Film Direction còn trống hoặc có brief → viết `style.json` (`NHAN_KICH_BAN.md`) + `style lock`, viết `Narration.md`, `film.json` (sections, `hold_after`), `FACT_CHECK.md`, `voice`, `timeline` | `01_Voice/narration.json`, `05_Renders/timeline.json` |
| **2. Hình** (ưu tiên quét NAS trước → xuất danh sách thiếu cho người dùng tải) | Sonnet | `media_spec.py`, `01_Voice/narration.json` (chỉ id + câu), `PICKER_SONNET.md` | **(1) Quét NAS trước:** viết `media_spec.py`; nếu `film.json` có `nas_folders` (hoặc người dùng gửi đường dẫn folder), chạy `doc.py <prj> nas scan ["<folder>"...]`, giao agent Sonnet xem `02_B-Roll/local/sheets/*_mini_*.jpg` + `clips.tsv` và `pick lk:<id>="mô tả"`, rồi chạy **`doc.py <prj> nas gaps --handover`** xuất ngay **`02_B-Roll/MISSING_NAS_BROLL.md`** liệt kê rõ chủ đề/cảnh NAS chưa có kèm từ khóa để người dùng tự tải bổ sung. **(2) Phần còn thiếu:** ban ngày (`now`/`chain`), nếu có `nas_folders` mà `MISSING_NAS_BROLL.md` còn mục thiếu thì chạy `commons` rồi dừng báo danh sách `MISSING_NAS_BROLL.md` cho người dùng tải bổ sung (trừ khi không có folder NAS hoặc người dùng dặn lấy stock miễn phí bù luôn); **chạy đêm (`overnight.py`)** hoặc không dùng NAS thì vẫn chạy tiếp `search` từng bộ → `mini_sheets.py` → agent Sonnet `pick` → `fetch` (+ `muse` dự phòng nếu vẫn thiếu) để lấp tạm cho chuỗi không dừng | `02_B-Roll/candidates/picks.json`; `02_B-Roll/MISSING_NAS_BROLL.md` (khi dùng NAS); `03_Images/commons/sheets/usable.md`; tóm tắt ghi vào bàn giao |
| **3a. Đồ họa** (Claude Opus tự tạo & tự duyệt thông suốt) | Opus | bàn giao chặng 2, `FACT_CHECK.md`, `KE_HOACH_HINH.md`, `DO_HOA_V3.md` mục 0, 2, 3, 8; dùng `doc.py <prj> gfxbrief` thay vì mở `JOB_*.json` + `edit.json` | Chốt Art Direction theo footage (`style lock gfx`), **đạo diễn đồ họa cả phim** trong `overlay_spec.py` + `04_Scripts_Code/heroes/Gnn.md`, chạy `overlays` + kiểm `gfxbrief`; chạy `gfxpack --workers 4` giao 3–4 subagent (`Agent`) viết JSX song song (`src/custom/<GID>_<kind>.jsx`, 0 Chrome trong subagent); chạy **1 lệnh** `checkgfx` + `reviewpack` (+ `runjob --draft` cho cảnh nhiều beat); **mở xem bảng `reviewpack` 1568px trên B-roll thật**, tự chấm khắt khe 10 mục Design QA (sửa tới khi đạt), ghi gộp `job ... --design-qa PASS --checks all=pass`, duyệt cấp phim (`lint`), rồi chạy `runjob` xuất trọn bộ `.mov` (không dừng giữa chặng) | mọi MOV đồ họa đã render (`gfx_render DONE`), `design QA PASS` đầy đủ (`gfx_quality DONE`) |
| **3b. Dựng** | Sonnet | bàn giao chặng 3a, `narration.json`, `picks.json`, `KE_HOACH_HINH.md`, `audio_spec.py` của phim mẫu | `visuals.py` + `gen_template.py`, `lint` → `build`, `music make`/`music lib`, `audio_spec.py`, `audio final`, `review` (mặc định xuất DaVinci Resolve `05_Renders/review/timeline*.fcpxml`; chỉ chạy `premiere` + `xmlcheck` nếu `film.json` đặt `"editor": "premiere"`). Không vẽ hay sửa đồ họa | `05_Renders/review/timeline*.fcpxml` mới nhất đã parse bằng minidom, không thiếu file (hoặc `premiere/timeline*.xml` khi `editor=premiere`) |
| **4. Góp ý** (mỗi vòng một session) | Sonnet | `TIMELINE_VA_BAI_HOC.md`, file `.edl` hoặc lời góp ý, `REVIEW_NOTES.md` | `notes`, sửa spec, `build`, `review` | `timeline_vN` mới (bản cũ giữ nguyên) |

- Cột Model là gợi ý khi mở session chặng: chạy đêm và session điều phối tự đặt model; session người dùng tự mở thì nhắc một dòng.
- **Đồ họa v4.5: Claude Opus tự tạo và tự duyệt thông suốt ở chặng 3a (người dùng chốt 16/12/2026).**
  - Để giữ chuẩn thẩm mỹ cao như T010/phim 24 và không lặp lại lỗi phim 22 Panama (1 session Sonnet vừa tự vẽ vừa tự chấm đại 34 cảnh explainer phẳng): session chặng 3a **bắt buộc dùng Opus** đóng vai trò **Graphics Director & Visual Reviewer**, tách bạch khâu code bằng cách dùng `gfxpack --workers 4` giao 3–4 subagent (`Agent`) viết các file `src/custom/<GID>_<kind>.jsx` song song (subagent không mở Chrome/Remotion và không chấm QA).
  - Sau khi subagent viết xong, Opus chạy `checkgfx` + `reviewpack` (+ `runjob --draft` cho hero nhiều beat), **bắt buộc mở mắt xem các bảng `reviewpack/board_*.jpg` ghép trên B-roll thật** để kiểm tra độ hở footage, dấu tiếng Việt, số liệu, phối cảnh và 10 mục Design QA. Chưa đạt phải sửa và chạy lại `checkgfx` trước khi ghi `--design-qa PASS` và xuất `runjob` `.mov`.
  - Chặng 3a chạy thẳng một mạch ra đủ `.mov` (không dừng chờ người dùng duyệt Vòng 1), mở khóa cả `chain` lẫn chạy đêm `overnight.py` đi trọn `1 → 2 → 3a → 3b`.
  - **Chế độ Bridge Antigravity (`bridge/`, `AGENT_BRIDGE.md`)** vẫn được giữ nguyên làm **tùy chọn** khi người dùng yêu cầu rõ muốn giao Antigravity code đồ họa.

**Bàn giao**
- Cuối mỗi chặng, ghi `05_Renders/HANDOVER.md` trong dự án, tối đa ~20 dòng. Nội dung:
  - đã xong gì;
  - quyết định của người dùng;
  - đầu vào của chặng sau;
  - việc còn lại, chỗ cần kiểm tra;
  - mục **`## Chờ người dùng`** (để trống nếu không có gì).
- Session mới **chỉ đọc `HANDOVER.md` và các file ở cột "Đọc"**. Bàn giao đã đủ thì không đọc lại `QUY_TRINH.md` hay toàn văn kịch bản.

**Không hỏi giữa chặng (người dùng chốt 02/12/2026)**
- **Session chặng không bao giờ dùng AskUserQuestion, và không mở thẻ `start_session` dạng `offer`.** Một câu hỏi không ai trả lời sẽ làm cả chuỗi đứng yên. Mọi quyết định lấy từ `HANDOVER.md`, `film.json` và style.
- B-roll không đủ: `doc.py <prj> muse gaps`, tìm lại nguồn thật cho các khối đó, rồi mới tạo clip dự phòng bằng `doc.py <prj> muse make <tên> --block <K..> --prompt "cinematic documentary shot, 16:9 landscape, ..."` (`QUY_TRINH.md` mục 3, dùng `HNMUSE_API_KEY` trong `keys.env` nên chạy được cả ban ngày lẫn chạy đêm `overnight.py`). Nếu thiếu key hoặc API báo lỗi/hết credit: `muse gaps --handover` ghi vào `## Chờ người dùng`.
- Gặp việc cần người dùng (thiếu key, muốn xóa file, nghi ngờ kịch bản, b-roll vẫn không đủ, Suno bị lọc...):
  - chọn cách an toàn: không tốn tiền, không xóa gì;
  - ghi việc đó vào `## Chờ người dùng` rồi làm tiếp phần còn lại;
  - không làm được gì nữa thì kết thúc chặng sớm, bàn giao ghi rõ lý do.
- **Credit:** người dùng đã đồng ý tiêu credit giọng và credit AI33 cho nhạc.
  - `music make` tự chặn theo ngân sách: `film.json` `"budget": {"ai33_credits": N}`; không ghi thì bằng số cue Suno tối đa của style × 4.000.
  - Bị chặn (`BUDGET:`, exit 2, chưa trừ credit): lấy bài trong kho (`music lib`) và ghi vào bàn giao.
- **Stock trả phí** lấy theo `PHIEU_PHIM.md` / `HANDOVER.md`. Chưa có quyết định thì coi là không dùng.
- **Hết chặng:**
  - ghi `HANDOVER.md`;
  - trả lời cuối ≤ 10 dòng: đã xong gì, file ra, mục `Chờ người dùng`;
  - dừng.
- Session người dùng tự mở thì để lại thẻ "New task" dạng `own_initiative` cho chặng sau. Session do session điều phối mở thì không đề xuất gì.
- **Tự chuyển chặng** (`docs/CHAY_TU_DONG.md`): app chỉ cho session điều phối tự mở chặng khi chính người dùng đã nói muốn mỗi chặng một session riêng, ví dụ "Làm phim N, tự chuyển chặng, mỗi chặng một session riêng, đừng hỏi lại." Chưa có lời đó thì nhắc người dùng gửi, đúng một lần, trước khi mở chặng đầu.
- **Lượt chạy đêm** (brief nói `tools/overnight.py`): làm đúng một chặng, không hỏi gì. Dòng cuối phải là `STAGE_DONE` hoặc `STAGE_BLOCKED: <lý do>`.

## Tiết kiệm token

- Opus cho chặng 1, chặng 3a (đạo diễn, điều phối subagent code đồ họa & tự duyệt bảng reviewpack) và sửa engine; chặng 2, 3b, 4 và subagent dùng Sonnet 5.5 (`CLAUDE_CODE_SUBAGENT_MODEL`), chọn model khi mở session, không đổi giữa chừng.
- Subagent mỗi con một việc, trả ≤ 10 dòng. Trả lời ngắn, không dán lại file, output hay lời dẫn.
- Đọc ít: `tail` / `grep` / `wc -l`, không `ls` thư mục ứng viên, không tự mở bảng ảnh lớn (agent Sonnet theo `docs/PICKER_SONNET.md`, `tools/mini_sheets.py`).
- **Tối ưu token & tốc độ Chặng 3a (~85% tiết kiệm):**
  - Dùng `doc.py <prj> gfxbrief [ids...] [--blocked|--stale]` thay vì mở từng `JOB_<id>.json` (470 dòng/file) hay `edit.json` (1.400 dòng).
  - Dùng `doc.py <prj> gfxpack [ids...] --workers 4` chia gói không đụng file cho 3–4 subagent code JSX song song (0 MB Chrome RAM), rồi chạy **1 lệnh gộp** `doc.py <prj> checkgfx <ids>`.
  - Duyệt đồ họa bằng `doc.py <prj> reviewpack [ids...] [--pending]` (1 bảng `1568px` cho mỗi 6 graphic ghép sẵn trên B-roll thật + tiền kiểm tự động) thay vì mở hàng chục ảnh 1080p lẻ, rồi chấm gộp bằng `doc.py <prj> job G02,G04,G18 --design-qa PASS --checks all=pass --note "..."`.
  - *(Nếu người dùng bật chế độ tùy chọn qua bridge Antigravity: đọc `AGENT_BRIDGE.md` bằng `powershell -ExecutionPolicy Bypass -File "D:\4. bot\documentary\_bridge\scripts\read_bridge.ps1" -Last 2`.)*
- Lệnh lâu (`commons`, `search`, `fetch`, `gfx`, `review`) chạy nền, không poll. `lint` gom mọi lỗi trước `build`.

## Sửa engine

- Lỗi chung thì sửa trong `ENGINE/docpipe/`, không sửa bản chép trong từng dự án.
- Đặt `DOC_OUT=<thư mục tạm>` để chạy thử mà không đụng `05_Renders` của dự án.
- Phim mẫu đã kiểm chứng là dự án `11` (Oymyakon): `DOC_OUT=<tạm> python doc.py 11 build` phải chạy xong trong vài giây.
- Thông số phong cách sửa trong `styles/`, không sửa `ctx.DEFAULTS`.
- Grade, vignette và letterbox dùng chung `docpipe/style.py`.
- Sửa skill này ở `ENGINE/claude/skills/doc-pipeline/SKILL.md`, rồi chép sang `~/.claude/skills/doc-pipeline/`.
