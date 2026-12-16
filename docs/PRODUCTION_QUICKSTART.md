# Production Quickstart — V3 Native

Hướng dẫn ngắn để làm phim Discovery bằng engine `doc.py`. Chi tiết từng bước có trong `docs/QUY_TRINH.md` và skill `doc-pipeline`.

## 1. Bắt đầu phim mới
1. Mở một session Claude **mới** (Lean Director). Đưa kịch bản và, nếu có, file style.
2. Director làm phiếu phim theo `docs/NHAN_KICH_BAN.md`:
   - `python doc.py intake <script> --save phieu.json`. Từ khoá chỉ cho ứng viên.
   - Director đọc kịch bản và viết **Art Direction** vào phiếu:
     - phân tích 7 mục;
     - style phim;
     - 1 Graphics Skill chính + tối đa 2 phụ, ghi trạng thái, và `plan` nếu skill chưa READY;
     - 0–3 tham khảo (chỉ mẫu thật sự hợp), palette, font 4 vai trò (giấy phép dùng thương mại đã xác minh);
     - title, lower third, chapter, motion.
   - `python doc.py intake --check phieu.json` → bản xem trước cho người dùng duyệt (toàn bộ, hoặc chỉnh từng phần).
   - Hỏi 2 lượt, rồi `python doc.py new --intake phieu.json`: Art Direction vào `gfx_skills.json` (`"status": "proposal"`).
3. Đi theo từng chặng, mỗi chặng một session (xem HANDOVER.md):
   - `voice` → `timeline` → `script`;
   - b-roll: `search` / `pick` / `fetch`;
   - `overlays`;
   - graphics (mục 2);
   - `edit` → `music` / `audio` → `review` (DaVinci Resolve `.fcpxml` mặc định; hoặc `premiere` + `xmlcheck` khi `editor=premiere`) → `qc`.
4. Không cố định phong cách. Mỗi phim có Art Direction riêng: đề xuất ở phiếu, chặng 3 (router `documentary-graphics`) đối chiếu với footage, sửa nếu có lý do (`changes`) rồi chốt `"status": "locked"`. Jakarta và Yellowstone chỉ là ví dụ, không phải template.

## 2. Graphics
- **Đạo diễn trước** (`docs/DO_HOA_V3.md` mục 2): footage đã đủ thì không tạo graphic; đoạn dài chia thành visual beat xen footage; chọn cách trình bày (clean / overlay / footage-integrated / partial / fullscreen / hybrid); brief L3/L4 viết trong phần tử thứ 6 của dòng OV. Sau đó đọc `directing` và `review:` của `lint` để duyệt cấp phim (mục 3.3).
- **Chỉ có V3** (phim mới có `film.json "gfx_routing": "v3"`). `doc.py <prj> overlays` tự gán cấp L1–L4 và cách vẽ cho mọi row (L1 và L2 đơn giản không cần meta); `overlays -v` liệt kê route. Mỗi row đi vào một family (title, end, chapter, lower, words, list, map) hoặc composition riêng (`src/custom/`). Kind cũ (stat, quote, bars, timeline...) tự vào family. Không khớp → NEEDS_DESIGN, một design task, không có legacy.
- **Cấp chất lượng:** L1 (title, lower, end) được đơn giản; L2 bố cục theo nội dung; L3/L4 là composition có tỷ lệ, dữ liệu, chiều sâu; tối giản chỉ khi là cách rõ nhất, không phải chỗ lùi. Không ép texture hay 3D; G06 Jakarta, Strokkur không phải template.
- **Family dùng chung** được duyệt một lần khi vào registry; hero mới vẫn cần style frame + design QA.
- **Art Direction khoá nhận diện, không khoá bố cục:** skill chính/phụ là định hướng; graphic nào cần thì nạp thêm skill (`per_graphic`). Trước khi khoá: `doc.py <prj> fonts check` 0 lỗi. Title / lower third / chapter cùng nhận diện nhưng khác composition và animation; phim dài giữ đa dạng số liệu, bản đồ, infographic, timeline, scientific visualization.
- **Font theo vai trò** display / body / editorial / data, do art direction chọn theo chủ đề phim (`gfx_skills.json "fonts"`, không chép bộ font của preset), ghi vào `src/style.json`; mọi component đọc cùng một nguồn.
- **L3/L4 trước animation:** style frame `06_Graphics/styleframes/<id>_*.png` → `doc.py <prj> job <id[,id2...]> --design-qa PASS|FAIL --checks all=pass,... [--kind <composition>]`. QA gắn với dấu vân tay (kind, component, props, style, font, asset, style frame): đổi thiết kế là `STALE_DESIGN_QA`, cần style frame + QA mới; chỉ thêm chuyển động thì `job <id> --animation-only "ghi chú"`. Chỉ MOV production bị chặn; job, task thiết kế và style frame vẫn làm được.
- **Quy trình v4.5 — Tối ưu Token & Tốc độ song song (Claude Opus tự hành Chặng 3a):**
  1. **Brief gọn (`gfxbrief`) & Chia gói code song song (`gfxpack`):**
     - `python doc.py <prj> gfxbrief [ids...] [--blocked|--stale]` in 1 header Art Direction + ~12 dòng/graphic (gồm mốc từng chữ `word@0.24`, cảnh B-roll V1 nằm dưới từ `edit.json` + `[LV]`, props không lặp `v3`, brief và `BRIEF_GAP`) — không phải mở từng `JOB_<id>.json` 470 dòng hay `edit.json` 1.400 dòng.
     - Khi có ≥ 2 custom graphic cần code: `python doc.py <prj> gfxpack [ids...] [--blocked|--stale] --workers 4` tự chia thành các `06_Graphics/jobs/_packs/shard_01_*.md` không đụng file (tự gom chung các graphic cùng `kind` và nhúng sẵn `directing` + `heroes/<id>.md`). Phiên Claude Opus chặng 3a mở 2–4 subagent (`Agent`) song song trong 1 lượt, mỗi subagent **chỉ viết file riêng** `06_Graphics/remotion/src/custom/<GID>_<kind>.jsx` (`export const EXTRA = { '<kind>': Component };`), **không sửa `src/custom/index.js`** và **không bật Chrome/Remotion trong subagent** (0 MB RAM Chrome, không đụng bundle).
  2. **Vòng lặp kiểm chứng gộp ~3–4s/graphic (`checkgfx`):** Sau khi các subagent code xong, phiên Opus chính chạy **1 lệnh gộp** `python doc.py <prj> checkgfx <tất_cả_ids>` — tự quét và nối toàn bộ `src/custom/*.jsx` vào `src/custom/index.js`, đồng bộ `src/style.json`, dùng 1 persistent Remotion bundle cache (~0.01s khi hit) + 1 phiên Chrome duy nhất, ghi luôn `styleframes/<id>_<kind>.png`, ghép ảnh 1080p + sheet 6 khung lên đúng khung hình B-roll thật, và tiền kiểm DOM / độ hở nền / số liệu ngoài VO.
  3. **Bảng duyệt tiết kiệm Vision token (`reviewpack`):** `python doc.py <prj> reviewpack [ids...] [--pending]` xuất bảng `1568px` (6 graphic/bảng, 4 cột `[B-roll V1 | 25% | Peak | 100%]`, nhãn nằm ở thanh trên không che kicker) + bảng tóm tắt tiền kiểm để Claude Opus mở xem trực tiếp, bắt sửa nếu chưa đạt 10 mục Design QA, rồi ghi batch `python doc.py <prj> job G02,G04,G18 --design-qa PASS --checks all=pass --note "..."` và chạy `python doc.py <prj> runjob <all_ids>` xuất trọn bộ `.mov`.
  4. **Chế độ tùy chọn Bridge Antigravity (`bridge/`):** Chỉ dùng khi người dùng yêu cầu rõ muốn giao Antigravity code đồ họa (đọc bridge gọn bằng `_bridge/scripts/read_bridge.ps1 -Last 2`).
- **Graphic đơn giản** (tiêu đề, lower third, thẻ số liệu dùng kit có sẵn): khai báo trong `overlay_spec.py`, rồi chạy `doc.py <prj> overlays` và `doc.py <prj> gfx`. Gom chung, không cần worker.
- **Ai làm (v4.5 — từ 16/12/2026):** Claude (Opus) ở chặng 3a tự đạo diễn, chia gói cho 3–4 subagent code JSX song song, tự duyệt khắt khe trên bảng `reviewpack` + B-roll thật, ghi `--design-qa PASS` và xuất hết `.mov` thông suốt (không dừng chờ người dùng ở giữa chặng 3a; mở khóa cả `chain` và `overnight.py` `1 → 2 → 3a → 3b`). Xem `docs/DO_HOA_V3.md` mục 0.
- **Lean Worker độc lập** (tùy chọn khi muốn tách CLI worker riêng cho một hero đơn lẻ):
  1. Director viết `06_Graphics/jobs/<id>.creative.json` (animation, cues theo cụm chữ của lời dẫn, fixes, style_frame, limits).
  2. Viết yêu cầu vào một file `task.md`.
  3. Chạy:
     ```
     python tools/lean_worker.py <prj> <id> --task-file task.md
     ```
     Launcher tự sinh manifest, viết brief và chạy worker. Worker không có MCP, dùng 6 tool, chỉ đọc và sửa trong thư mục dự án. Nó tự render và QA bằng `runjob`.
  4. Director chỉ đọc `06_Graphics/jobs/<id>.director.json`, không đọc transcript.
- Có vài graphic nhỏ cùng một component thì gom vào một task cho một worker. Chọn cách chạy theo độ phức tạp và phụ thuộc thực tế, không phải mỗi graphic một worker.
- Cue: chuỗi = đầu cụm từ. Muốn đúng một chữ thì dùng `{"phrase": "...", "anchor": "word", "word": "..."}`; ngoài ra có `"anchor": "end"`, `"offset"`, và `"t"` để khóa giờ.

## 3. Đọc kết quả và xử lý job lỗi
`director.json` → `next_action`:

| Tình huống | Làm gì |
|---|---|
| `technical_qa` = TECHNICAL_PASS, `contact_sheet` = DONE | Đưa sheet / preview cho người dùng duyệt hình (`visual_approval` luôn PENDING cho tới khi người dùng duyệt) |
| `render_status` FAILED | Xem `blocking_issues` và log; gửi worker thêm một vòng (`--task-file` mô tả lỗi) |
| `technical_qa` FAIL (QA blocker) | Worker sửa component; `runjob` tự tạo bản `.vN` mới, không ghi đè |
| `contact_sheet` FAILED | Render vẫn tốt. Kiểm tra thư mục QA, rồi `doc.py <prj> runjob <id> --from sheet` |
| `ask_person` true | Hỏi người dùng đúng câu trong `next_action` (lựa chọn sáng tạo, quyền, blocker ngoài job) |
| Thiếu dữ liệu manifest | `doc.py <prj> job <id>` báo MISSING: sửa overlays / creative, không tự bịa |

- Chạy lại `runjob` khi đầu vào không đổi: không render lại (cache); chỉ render lại graphic có thay đổi.
- Sửa hình và kiểm nhanh bằng `doc.py <prj> checkgfx <id...> [--draft]` (~4s, bundle cache + ghép trên B-roll thật + tự xuất styleframe); chỉ render MOV cuối (`runjob`) khi thiết kế đã PASS.
- Gộp nhiều id trong một lệnh (`doc.py <prj> runjob G07 G12 G15 ...`) để dùng chung persistent bundle.
- `--force` render bản mới.
- `--preview` thêm proxy MP4 tự ghép trên đúng clip B-roll V1 ở `edit.json`.

## 4. Tiếp tục khi hết context
1. Mở session mới.
2. `python doc.py <prj> status`: liệt kê các phần chưa DONE và `next`.
3. Đọc phần đầu `HANDOVER.md`.
4. Với graphic đang dở: `06_Graphics/jobs/<id>.state.json` và `<id>.result.json` cho biết đã xong bước nào. `runjob` tự resume từ bước hỏng.
5. Session worker có thể nối tiếp: `python tools/lean_worker.py <prj> <id> --resume <session_id>`. `session_id` nằm trong `director.json` → `logs.worker`.

Không đọc lại engine, docs hay audit cũ.

## 5. Import DaVinci Resolve (mặc định) / Adobe Premiere (tùy chọn)
1. **Mặc định DaVinci Resolve (`"editor": "resolve"`):** chạy `python doc.py <prj> review` (hoặc `resolve`) → Resolve › **File › Import › Timeline…** › `05_Renders/review/timeline[_vN].fcpxml` (tick *Automatically import source clips* + *Use sizing information*). Ở trang Color, áp LUT `docpipe › <TITLE>_grade` cho track footage (không áp lên track graphic `.mov`).
2. **Tùy chọn Premiere (`"editor": "premiere"`):** chạy `python doc.py <prj> premiere`, rồi `python doc.py <prj> xmlcheck` (phải có 0 ERROR) → Premiere › File › Import › `05_Renders/premiere/timeline_vN.xml`.
3. Kiểm tra trên NLE:
   - không có media offline;
   - graphic có nền trong suốt, b-roll hiện bên dưới;
   - graphic khớp đúng chữ trong lời dẫn;
   - giọng đọc, nhạc, SFX đúng track;
   - track text (nếu có) chỉnh sửa được;
   - độ dài sequence đúng.
4. Không chỉnh trực tiếp trong Premiere để sửa lỗi engine. Sửa spec, rồi `premiere` dựng lại `timeline_vN+1`.
5. xmlcheck sạch **không** có nghĩa là import thành công. Chỉ người dùng mở trong Premiere mới xác nhận được.

Mẫu nghiệm thu V3: `20. Jakarta…/05_Renders/premiere/_import_test/import_sample_v1.xml`. Mẫu gồm b-roll, voiceover, graphic Remotion và HyperFrames có alpha, timing theo chữ, nhạc và SFX.

## 6. Luật giữ nguyên
- Render 1080p. Không dùng ffmpeg cho bản cut cuối. Không ảnh OpenAI. Chỉ dùng asset có giấy phép mở.
- Không quay về tối giản để tiết kiệm token; tối giản có chủ đích thì được.
- Không commit hay push khi người dùng chưa duyệt. Muse commit tách riêng.
