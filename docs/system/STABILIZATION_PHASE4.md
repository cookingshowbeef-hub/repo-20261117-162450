# Ổn định V3 — Phase 4: Deterministic Automation (08/12/2026)

Không commit, không push, không gọi AI33, không render lại phim nào. Chỉ có **một** lần render thật: B01 của Yellowstone, trên bản sao trong scratchpad, để thử runner. Junction của 11 phim cũ và runtime Amazon không đổi. B01 determinism vẫn là **NEEDS_REVIEW**. Chưa làm Phase 5–6.

## 0. Checkpoint
`_checkpoints/v3_candidate_20261208_p3/` lưu trạng thái sau Phase 3: 112 file, `RESTORE.md`. Đã thử phục hồi và kiểm tra sha256: khớp hết.

## 1. Yellowstone style: kết luận
- Nguồn chính là `film.json gfx.palette`: paper #efe6d4, ink #1c2427, accent #b4522a, water #2f7d93, plant #5f8f3e. Bộ màu này khớp với HANDOVER và với hằng số trong `BankV2.jsx`/`Yellow.jsx`.
- **Sửa lại nhận định ở Phase 3:** không có ai sửa tay. Chỉ có `src/style.json` bị cũ (accent #6FAEDB, thiếu water). Mọi hero của Yellowstone tự ghi cứng màu, nên không MOV nào bị ảnh hưởng.
- `status` giờ báo trường hợp này là **STALE_STYLE**. Chưa ghi lại `style.json` và không đổi MOV nào. Muốn đồng bộ thì chạy `write_gfx`; không cần render lại.
- Phim 19 cũng STALE_STYLE (đã biết từ trước). Không sửa, theo yêu cầu.

## 2. Lệnh mới (giao diện `doc.py` cũ giữ nguyên)
| Lệnh | Vào | Ra |
|---|---|---|
| `doc.py <prj> status [--json]` | film.json, narration, timeline, overlays, MOV, style, XML, QC_REPORT, approvals.json, HANDOVER | `05_Renders/status.json` kèm bảng tóm tắt. Với `--json` thì chỉ in ra, không ghi file |
| `doc.py <prj> job <id>` | overlays.json (row), words, style, registry, source của component, `06_Graphics/jobs/<id>.creative.json` | `06_Graphics/jobs/JOB_<id>.json`. Exit 1 nếu thiếu dữ liệu |
| `doc.py <prj> runjob <id> [--dry-run] [--force] [--preview] [--no-sheet] [--from STEP]` | JOB_<id>.json | MOV `.vN`, `<id>.state.json`, log `06_Graphics/jobs/logs/<id>_v<N>.log`, QA sheet, preview |
| `doc.py <prj> xmlcheck [file] [--json]` | `timeline*.xml` mới nhất, overlays.json | báo cáo ERROR/WARNING/INFO, exit 1 nếu có ERROR. **Chỉ đọc** |

### 2.1 `status` (`docpipe/status.py`)
- Gồm 11 phần: script, narration, timeline, footage, gfx_plan, style, gfx_render, audio, premiere, tech_qa, visual.
- Mỗi phần có một trong các trạng thái DONE / PENDING / BLOCKED / STALE / STALE_STYLE / FAILED / NEEDS_REVIEW, kèm lý do. Báo cáo còn có danh sách file thiếu, blocker (từ HANDOVER và các cờ NEEDS_) và `next` (phần đầu tiên chưa DONE).
- STALE dựa trên mtime: kết quả cũ hơn đầu vào. Ngoài ra gfx_render cũng là STALE khi plan chưa DONE.
- STALE_STYLE: `style.gfx(P)` khác `src/style.json`. So từng key, riêng font chỉ so họ font. Không chép gì.
- **visual** chỉ đọc từ `05_Renders/approvals.json`, không bao giờ tự PASS. Không có approval thì là NEEDS_REVIEW.
- premiere gọi `xmlcheck`; có ERROR thì là FAILED.

### 2.2 Job Manifest (`docpipe/jobs.py make`)
- **`engine`**: dữ kiện do engine tự tính. Gồm:
  - narration lines kèm words tính theo giờ của graphic;
  - start/end/duration, beats, cue (`cues_s`, `cue_detail`);
  - `locked_style` (palette, font, đường dẫn style.json), skill (`gfx_skills.json`), level;
  - component tìm theo thứ tự: src/custom → registry → Film.jsx;
  - source files (import tương đối, đệ quy), assets (staticFile) đối chiếu với `ASSET_REGISTRY`;
  - props;
  - render settings: 30 fps, 1920×1080, ProRes 4444 alpha, version Remotion/Chrome;
  - output `next_version`;
  - qa: các check, `qa_times`; visual_approval luôn là PENDING.
- **`creative`**: phần Claude quyết định, chép từ `<id>.creative.json`. Các key cho phép: animation, cues, fixes, style_frame, notes, limits, qa_times. Engine **không bao giờ tự đặt animation**.
- **`missing`**: thiếu start/end, word không có, asset không có, hero cấp 3 không có `creative.animation`. Gặp một trong các lỗi này thì exit 1, kèm thông báo rõ.
- **Ngữ nghĩa cue:**
  - chuỗi = đầu cụm từ;
  - dict `{"phrase", "anchor": "start" | "end" | "word", "word", "nth", "offset", "t", "label"}`.

  Ví dụ "can be decisive": start 11.89, `@decisive` 12.71, `@end` 13.15. Hai mốc đều đúng nhưng là hai ý đồ khác nhau. Nhãn ghi rõ điều đó: `"can be decisive"` và `"can be decisive @decisive"`.
- **Cue khóa (`t`)** giữ nguyên khi sinh lại manifest. Nếu lệch so với lời đọc thì chỉ báo WARNING drift, không tự sửa.

### 2.3 Runner (`docpipe/jobs.py run`)
- Các bước: validate → render → verify → qa → sheet → preview.
- Chỉ gọi lại công cụ đã có:
  - render: `python -m docpipe.gfx_engines render` (dùng `render_ov.mjs`);
  - verify: `gfx_engines.verify`;
  - qa: `qa_frames.mjs` rồi `gfx_qa.py check`;
  - sheet và preview: `gfx_qa.py sheet/proxy`.
- Không dùng LLM, không polling, không chấm thẩm mỹ. Log ghi vào file.
- **Fingerprint** (sha256): nội dung source, asset, font, `style.json`, giờ cue và beats, kind, props, duration, render settings và version engine.
  - Word không làm cue (ví dụ "the") có đổi thì fingerprint vẫn giữ nguyên.
- **Skip/resume:**
  - `<id>.state.json` lưu fingerprint, version và trạng thái từng bước.
  - Cùng fingerprint thì bỏ qua các bước đã ok. Nếu MOV bị mất thì render lại.
  - Fingerprint đổi thì thành `.vN` mới; file cũ không bao giờ bị ghi đè.
  - `--force` render bản mới, ghi cache là "forced".
- **Kết quả:** gồm các trường sau.
  - `stages`: mỗi bước là DONE / FAILED / PENDING / NOT_REQUESTED.
  - `technical`: TECHNICAL_PASS **chỉ khi** render, verify và qa đều ok; nếu không thì là TECHNICAL_FAIL hoặc INCOMPLETE.
  - `cache`: hit / partial / miss / miss (inputs changed) / forced.
  - `visual_approval`: PENDING.

### 2.4 XML validator (`docpipe/xmlcheck.py`)
- **ERROR:**
  - XML không parse được;
  - thiếu media;
  - end ≤ start hoặc out ≤ in;
  - out vượt quá độ dài media;
  - timebase lệch;
  - file id không được định nghĩa;
  - clip chồng nhau trên cùng một track;
  - **overflow UNPLANNED**: clip vượt cuối sequence mà plan không có, hoặc lệch plan quá 1 frame.
- **WARNING:**
  - **overflow UNDETERMINED**: khớp plan nhưng row không ghi `"overflow": "intended"`, hoặc không có plan để so;
  - V1 có khoảng trống > 1 frame, hoặc không bắt đầu ở frame 0;
  - length ≠ in/out mà không có Time Remap;
  - graphic đang dùng bản cũ trong khi đã có `.vN` mới hơn.
- **INFO:**
  - overflow INTENDED;
  - khoảng trống trên track graphic, text và audio;
  - clip có Time Remap;
  - số lượng clip và media.
- XML sạch không có nghĩa là Premiere import thành công; báo cáo luôn ghi câu này.

## 3. File đã đổi (đều chưa commit)
- Mới:
  - `docpipe/status.py`
  - `docpipe/jobs.py`
  - `docpipe/xmlcheck.py`
  - `docs/system/STABILIZATION_PHASE4.md`
- Sửa:
  - `doc.py`: thêm usage cho 4 lệnh và một nhánh dispatch.
  - `claude/skills/doc-pipeline/SKILL.md`: thêm 4 dòng lệnh.
  - `claude/skills/documentary-graphics/SKILL.md`: thêm 1 bullet hướng dẫn creative.json → job → runjob.
  - Hai skill đã cài trong `~/.claude/skills` được sửa giống hệt, vẫn khớp với bản repo.
- Trong bản sao test của Yellowstone (`_tests/01…`): thêm `06_Graphics/jobs/B01.creative.json` và `JOB_B01.json`. File gốc `test_B01v2` không bị đụng.
- Không thêm dependency, không thêm skill mới. `py_compile` OK.

## 4. Regression
| Test | Kết quả |
|---|---|
| **A. status**, chạy `--json` (không ghi file) trên 12 phim có film.json (11–20, Yellowstone, dự án test P2) | 12/12 chạy được. Phim 01–10 không có film.json nên bỏ qua. Jakarta: mọi phần DONE tới premiere; premiere DONE (0 ERROR, 1 WARNING overflow UNDETERMINED); tech_qa PENDING; visual NEEDS_REVIEW. Yellowstone và phim 19: STALE_STYLE. Dự án test P2: gfx_render STALE vì plan BLOCKED. **Phim 16: premiere FAILED**, do `timeline.xml` có G109 và G110 chồng nhau 1 frame trên V4. Đây là lỗi thật có từ trước; chỉ báo, không sửa |
| **B. manifest B01** | Row thật trong overlays không có start/end → báo MISSING rõ ràng. Dùng fixture 176.8–194.4: 17.6 s, 44 words, 3 lời đọc (0.27 / 6.05 / 14.12; job viết tay trước đây ghi 0.0 / 8.49 và thiếu a4_27). 5/6 cue khớp bản viết tay trong ±0.01 s; cue thứ 6 là trường hợp "can be decisive" ở trên. Palette khớp; 6 source; 12/12 asset có trong registry (CC0/PD) |
| **Cue semantics** | `@decisive` 12.71, `@end` 13.15, offset −0.2 hoạt động đúng. Cue khóa 12.71 và 4.4 giữ nguyên sau 2 lần sinh lại (drift 0.82 và 0.35 chỉ là WARNING). Word sai → MISSING |
| **C/E. runner** | Dry-run lập đúng kế hoạch. Asset thiếu → FAILED ngay ở validate, chưa render. Run 1: render ok, verify ok, **qa FAILED** (cố ý giấu `qa_frames.mjs`). Run 2: **chỉ chạy qa và sheet** → TECHNICAL_PASS, vẫn chỉ có MOV v1. Run 3: cache hit. `--preview`: chỉ chạy preview. Sửa comment trong JSX → v2. Dời word làm cue → miss. Dời word không làm cue → hit. Khôi phục → hit. `--force` → v2 "forced" |
| **D. xmlcheck** | Jakarta `timeline_v2`: 0 ERROR, 1 WARNING (G90 vượt cuối film 117 frame, khớp plan nhưng không ghi intended). Fixture hỏng: 4 ERROR. File cụt: lỗi parse. Overflow +60 frame lệch plan: UNPLANNED ERROR. Đánh dấu intended: INFO. Không có plan: UNDETERMINED WARNING. XML thật của Jakarta không bị đổi (mtime giữ 2026-12-07 09:03:52) |

**Ghi chú:** fingerprint đã đổi công thức giữa chừng: trước tính mọi word, giờ chỉ tính giờ cue và beats. State file của bản test được chuyển sang fingerprint mới (e8628253… → f8484b7c…); đầu vào không đổi nên không phải render lại.

## 5. Blocker
- B01 determinism: NEEDS_REVIEW.
- Yellowstone `src/style.json`: STALE_STYLE. Chạy `write_gfx` khi người dùng đồng ý; không cần render.
- Phim 19: STALE_STYLE (chưa sửa).
- Jakarta G90 overflow: người dùng chọn ghi `"overflow": "intended"` vào row, hoặc rút ngắn.
- Phim 16: G109/G110 chồng 1 frame trên V4. Cần rebuild timeline (timeline_vN mới), không sửa trực tiếp trong Premiere.
- Jakarta chưa có `QC_REPORT.md`.
- overlays thật của Yellowstone chưa có start/end, nên job B01 hiện dựa trên fixture.
- Premiere import không được xmlcheck kiểm chứng.
- Font UVN chưa rõ giấy phép.
- V3/Muse chưa commit. 11 phim cũ vẫn dùng runtime Amazon. Phase 5 cần `claude` → `/login`.
- MOV test B01 (1.9 GB) nằm trong scratchpad `ys_job/`. Có thể xóa khi người dùng đồng ý.

## 6. Token
Không đo tách riêng cho Phase 4. Session đã qua một lần nén context. Mốc cuối Phase 3: context 241k / 400k, hạn mức 5h dùng 20%.
