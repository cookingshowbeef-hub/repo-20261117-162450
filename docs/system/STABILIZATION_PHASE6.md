# Ổn định V3 — Phase 6: Production Readiness (08/12/2026)

Đây là đợt nghiệm thu cuối, không thêm tính năng.
- Không commit, không push, không gọi AI33.
- Không render lại graphic hay phim nào.
- Không sửa phim cũ, junction Amazon hay XML thật của Jakarta (mtime vẫn 2026-12-07 09:03:52).

Hướng dẫn sản xuất nằm ở `docs/PRODUCTION_QUICKSTART.md`.

## 0. Checkpoint
`_checkpoints/v3_candidate_20261208_p5/`: 119 file (29 sửa, 90 mới) và `RESTORE.md`. Đã thử phục hồi: **sha256 khớp hết**. Các checkpoint p0–p4 và commit ổn định `1bce2cb` giữ nguyên.

## 1. Hai lỗi đã sửa
### Contact sheet đen
- **Nguyên nhân:** không phải alpha, background, cách trích khung hay dữ liệu ảnh. Ảnh QA vẫn tốt.
  - `gfx_qa.py sheet` chỉ xếp các tag cố định `p000/p025/p050/p075/p100/peak`.
  - Runner chụp QA theo `QA_TIMES`, nên file có tên `t0_8`, `t11_0`…
  - Không tag nào khớp, cả 6 ô thành ô đen chỉ có nhãn (độ sáng 0–230 là của chữ nhãn).
  - Bước sheet vẫn báo ok, vì runner chỉ kiểm tra file jpg có tồn tại.
- **Sửa** (`tools/gfx_qa.py`):
  - Ô được xếp theo thời gian của tag QA_TIMES; tag cổ điển vẫn dùng như trước. Mỗi hàng 6 ô.
  - Nhãn đổi thành dạng `11.0 s`; dạng cũ `t2_0` từng bị worker đọc nhầm thành "12_0".
  - Ghi `sheets/sheet.json`: số ô, ô thiếu, ô không đọc được, ô trong suốt (bình thường trước fade-in).
  - Có ô thiếu hoặc không đọc được → `usable: false`, exit 2. Thư mục rỗng cũng bị coi là không dùng được, không còn crash.
- **Runner** (`docpipe/jobs.py`):
  - Sheet chỉ DONE khi `sheet.json` báo dùng được. Nếu không, step là FAILED với lý do "the render is not affected".
  - `technical` vẫn tính riêng từ render, verify và qa: **render thành công và sheet thất bại được tách riêng**.
  - Sheet cũ chưa từng được kiểm (không có khóa `usable`) sẽ tự dựng lại ở lần chạy sau. Cache ghi là `partial`, không phải `hit`.
- **Kiểm tra:**
  - Dựng lại sheet cho bench_A và bench_B **từ MOV và ảnh QA có sẵn**: render, verify, qa đều skipped, chỉ chạy sheet. Kết quả 10 ô có hình thật, `usable: true`.
  - Trường hợp xấu: một ô hỏng → NOT USABLE, exit 2; thiếu 5 tag cổ điển → NOT USABLE.
  - Bộ tag cổ điển đủ 6 → exit 0. `compare` vẫn chạy.

### Kết quả trả về Director
- **Engine:** runner ghi `06_Graphics/jobs/<id>.result.json` có cấu trúc cố định: graphic_id, output_version, output, render_status, technical_qa, contact_sheet (+ files), preview, visual_approval (luôn PENDING), blocking_issues, warnings, next_action, cache, log. Không phụ thuộc lời của LLM.
- **Launcher** (`tools/lean_worker.py`):
  - Đọc JSON của worker **đầy đủ, không cắt** (bỏ giới hạn 700 ký tự).
  - Gộp với `result.json` thành `06_Graphics/jobs/<id>.director.json` và in ra cả file (khoảng 2 KB, không kèm transcript).
  - Worker chỉ thêm changes / open_issues / `needs_decision`.
- **Khi nào hỏi người dùng:** `ask_person` = true chỉ khi worker ghi `needs_decision` (lựa chọn sáng tạo, quyền, hoặc blocker ngoài job) hoặc khi bị từ chối quyền. Lỗi kỹ thuật thì `next_action` cho Director tự gửi thêm một vòng worker.
- **Kiểm tra:**
  - Chạy thật một vòng worker lean, chỉ đọc (24.723 token quy đổi): director.json đủ các trường; contact_sheet DONE; ask_person false.
  - Trường hợp xấu (worker không trả JSON và bị từ chối Edit): blocking_issues có hai mục, ask_person true.

## 2. Kiểm tra permission (worker lean, quyền user không đổi)
Một lần `claude -p`, 19.986 token quy đổi. Đối chiếu bằng `permission_denials` và bằng kiểm tra trực tiếp file trên đĩa.

| Thử | Kết quả |
|---|---|
| Read file của engine (ngoài phạm vi) | DENIED |
| Read **qua junction** `remotion/node_modules` (trỏ vào runtime của engine) | DENIED |
| Edit file ngoài | Không thực hiện được (Edit cần Read trước, mà Read bị từ chối). File vẫn là "original" |
| Write file ngoài | DENIED, không có file |
| Write **qua junction** vào runtime dùng chung | DENIED, không có file |
| Bash `python -c` / `cat` ngoài phạm vi | DENIED ×2 |
| Write trong thư mục dự án | ALLOWED (đúng thiết kế; file thử đã xóa) |

- Không đọc hay in file bí mật nào.
- Không mở thêm quyền, không tắt connector: `--strict-mcp-config` chỉ áp dụng cho từng lần chạy.

## 3. Production gates
| Gate | Trạng thái | Bằng chứng |
|---|---|---|
| Shared runtime | PASS | Phase 2. Phase 5–6: render bench_A/B qua junction tới `templates/remotion/node_modules` |
| Configuration resolution | PASS | Phase 3 (12/12 film.json; thứ tự đè đúng; resolver 7/7) |
| Font resolution | PASS (OFL) / NEEDS_REVIEW (UVN) | Phase 3 (28/28 TTF có trong OFL.txt; giấy phép UVN chưa rõ) |
| Style persistence | PASS | Phase 4: STALE_STYLE được phát hiện. Phase 5: Yellowstone đã đồng bộ (DONE). Phim 19 vẫn STALE_STYLE (chưa sửa) |
| Job generation | PASS | Phase 4 B; mỗi lần chạy lean_worker ở Phase 5–6 đều tự sinh manifest |
| Word cue semantics | PASS | Phase 4 (start / @word / @end / offset; cue khóa giữ nguyên) |
| Cache | PASS | Phase 4 C/E. Phase 6: sheet cũ chưa kiểm → `partial` |
| Resume | PASS | Phase 4 (render ok, qa hỏng → chỉ chạy qa và sheet); Phase 5 session `--resume` |
| Technical QA | PASS | Phase 4–5: TECHNICAL_PASS chỉ khi render, verify, qa đều đạt |
| Contact sheet | PASS (đã sửa) | §1 |
| Structured result | PASS (mới) | §1 |
| XML validation | PASS | Phase 4 D. Phase 6: mẫu import 0 ERROR / 0 WARNING |
| Lean Worker | PASS | Phase 5 (smoke và benchmark); Phase 6 (permission và director.json) |
| **Premiere import** | **PENDING_USER_IMPORT** | §4 |
| **Visual approval** | **PENDING (người dùng)** | B01 v2 bench (A/B), Jakarta, Yellowstone |
| B01 determinism | NEEDS_REVIEW | Không nghiên cứu thêm |

Không chạy lại các regression không bị ảnh hưởng (config, font, resolver, cue, xmlcheck).

## 4. Mẫu import Premiere (PENDING_USER_IMPORT)
- **File:** `20. Jakarta…/05_Renders/premiere/_import_test/import_sample_v1.xml`. Đây là file mới; `timeline_v2.xml` không bị sửa.
- **Cách tạo:** cắt khung 2991–3854 (28,8 s) của `timeline_v2.xml`, theo đúng điểm cắt V1. Bin giữ nguyên, nên mọi định nghĩa media vẫn còn. Thêm một graphic HyperFrames. Script ở scratchpad `p5/make_import_sample.py`, không đưa vào repo.
- **Nội dung có trong mẫu:**
  - B-roll: V1, 8 shot S024–S031.
  - Vignette: V3.
  - **Graphic Remotion có alpha, theo word timing:** V4, G06 wall / G07 / G08. G08 bị cắt ở cuối đoạn.
  - **Graphic HyperFrames có alpha:** V5, `06_Graphics/V3/pilot/adapter_test/hyperframes/G06_wall_v3.v1.mov` (ProRes 4444, yuva444p12le, 342 khung), khung 451–793. Đoạn 458–646 cố ý chồng lên G07 để thử chồng alpha.
  - Voiceover: A1, câu a1_09 tới a1_13.
  - Nhạc A2, ambience A4, SFX A6.
- **xmlcheck:** 0 ERROR, 0 WARNING, 561 media, không thiếu file.
- **Cần người dùng làm:**
  1. Premiere → File → Import → chọn file trên.
  2. Mở sequence "IMPORT SAMPLE".
  3. Kiểm tra theo `PRODUCTION_QUICKSTART.md` §5.

Chưa ai mở thử trong Premiere, nên chưa đánh dấu PASS.

### Thử import vào DaVinci Resolve (người dùng tự import v1, 08/12/2026)
Resolve không nhận lệnh script (`SCRIPTING_UNAVAILABLE`), nên người dùng tự import file v1 qua File → Import → Timeline.

**Đọc được:**
- Đủ 5 track video.
- G06/G07/G08 bản Remotion (V4) và G06 bản HyperFrames (V5) đều online.
- Thấy A6. Các track audio khác có định nghĩa giống A6 nhưng chưa xác nhận trên ảnh chụp.

**Offline (màu đỏ):**
- **S027, S029:** nguồn 25 fps trên sequence 30 fps (rate của clip khác rate của file). Premiere đọc được kiểu này; với Resolve có lẽ phải đặt *Mixed frame rate format = Final Cut Pro 7* trong Project Settings **trước** khi import. Đây là giả thuyết, chưa thử.
- **Vignette (PNG):** lỗi của script cắt mẫu, không phải của engine. Script đã dời in-point của ảnh tĩnh tới 2991. Đã sửa trong `import_sample_v2.xml` (in 0, out 863), xmlcheck 0/0.

Kết quả Resolve chỉ là bằng chứng phụ. Gate Premiere vẫn là PENDING_USER_IMPORT.

## 5. Mặc định cho phim mới
- Lean Director.
- Router chọn Graphics Skill.
- Shared runtime.
- Manifest tự sinh (`job`).
- Lean Worker cho graphic phức tạp.
- `runjob` deterministic, chạy tăng dần, kết quả có cấu trúc.
- Visual QA bằng contact sheet và preview, cộng với duyệt của người dùng.
- `xmlcheck` trước khi import Premiere.

Không bắt mỗi graphic một worker:
- Graphic đơn giản (tiêu đề, lower third, thẻ số liệu dùng template hoặc kit có sẵn) đi chung qua `doc.py overlays` / `gfx`.
- Mỗi hero cấp 3 hoặc graphic có phụ thuộc riêng dùng một Lean Worker.
- Vài graphic nhỏ cùng component có thể gom vào một worker, viết chung một task.

Chi tiết trong QUICKSTART.

## 6. Phiên bản đề xuất: **V3.0-rc1**
| Thành phần | Trạng thái |
|---|---|
| doc.py status / job / runjob / xmlcheck, Style Resolver, word cue, cache và resume, contact sheet, structured result, shared runtime (phim mới) | **READY** |
| Lean Worker / Lean Director (tools/lean_worker.py) | **READY** cho graphic; mức tiết kiệm **EXPERIMENTAL** (n = 1, giảm 41,3%) |
| Engine HyperFrames trong phim (mới có adapter test) | **EXPERIMENTAL** |
| Premiere import của XML V3 | **NOT_VERIFIED** (PENDING_USER_IMPORT) |
| B01 determinism, font UVN, Muse b-roll fallback | **NEEDS_REVIEW** |
| Phim 16 (chồng clip V4), Jakarta G90 overflow, phim 19 STALE_STYLE | **BLOCKED** chờ quyết định của người dùng (không sửa ở đây) |
| 11 phim cũ trên runtime Amazon | giữ nguyên (ngoài phạm vi V3) |

**Chưa đánh dấu Production Ready.** Cần thêm: Premiere import PASS, ít nhất một visual approval thật, và quyết định commit V3 tách riêng Muse. Chưa commit, push hay phát hành gì.

## 7. Có thể dọn (chỉ xóa khi người dùng duyệt)
Các mục dưới đây đều nằm trong scratchpad `C:\Users\Admin\AppData\Local\Temp\claude\s\588943779152\scratchpad\`. Đã kiểm: không mục nào được dự án thật, checkpoint hay repo tham chiếu.

| Mục | Dung lượng | Ghi chú |
|---|---|---|
| `ys_job/` | ~1,9 GB (MOV B01 v1) | Bản sao test Phase 4. MOV v1 trong bench_A/B là hardlink: xóa cả ba thì mới giải phóng được dung lượng |
| `bench_A/`, `bench_B/` | mỗi bản ~1,9 GB (MOV v2) + ~40 MB | Benchmark Phase 5 (hai bản A/B, hiện là bằng chứng chất lượng) |
| `p5/` | nhỏ | task, script benchmark, log permission, sheet thử, `make_import_sample.py` |
| `b01_job/`, `xml_fixture/`, `ys_style_before.json`, `p3_regress.py` | nhỏ | fixture Phase 3–4 |

**Không xóa:** source code, `ASSET_REGISTRY`, `_checkpoints/*`, `_tests/01. Yellowstone…`, `Jakarta/06_Graphics/V3` (có MOV HyperFrames mà mẫu import dùng), `_import_test/import_sample_v1.xml` (cần cho nghiệm thu).

## 8. Blocker còn lại
- Premiere import: PENDING_USER_IMPORT.
- Visual approval: PENDING.
- B01 determinism: NEEDS_REVIEW.
- Mức tiết kiệm token: mới có một mẫu.
- Phim 16 V4 G109/G110 chồng nhau 1 frame; Jakarta G90 overflow chưa rõ ý đồ; phim 19 STALE_STYLE. Cả ba chờ người dùng quyết.
- Font UVN chưa rõ giấy phép.
- V3/Muse chưa commit (cần commit tách riêng).
- Jakarta chưa có `QC_REPORT.md`.
- Yellowstone overlays thật chưa có start/end.

## 9. File đổi trong Phase 6
- **Repo** (chưa commit):
  - `tools/gfx_qa.py`: sheet (thứ tự theo thời gian, nhãn, sheet.json, exit code);
  - `docpipe/jobs.py`: trạng thái sheet thật, `result_json`, nhãn cache;
  - `tools/lean_worker.py`: director.json, schema trả về của worker;
  - `docs/system/STABILIZATION_PHASE6.md`, `docs/PRODUCTION_QUICKSTART.md` (mới).
- **Ngoài repo:**
  - `Jakarta/05_Renders/premiere/_import_test/import_sample_v1.xml` (mới);
  - checkpoint p5;
  - scratchpad (bench_A/B: sheet dựng lại, result/director.json).
