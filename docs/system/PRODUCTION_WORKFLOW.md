# Quy trình sản xuất thật (kịch bản → DaVinci Resolve FCPXML)

Tên chặng lấy từ `claude/skills/doc-pipeline/SKILL.md` (bảng "Một chặng = một session") và `docs/QUY_TRINH.md` (mục 0–9). Mỗi chặng = một session mới, kết thúc bằng `05_Renders/HANDOVER.md` (≤20 dòng, có `## Chờ người dùng`). Skill chung cho mọi chặng: `doc-pipeline`.

```mermaid
flowchart LR
  I[0. Nhận kịch bản<br/>intake] --> S1[1. Kịch bản + giọng<br/>Sonnet]
  S1 --> S2[2. Hình<br/>Sonnet]
  S2 --> S3a[3a. Đồ họa V3<br/>Opus + subagent Sonnet<br/>hoặc 3a-1/3a-2 Antigravity]
  S3a --> S3b[3b. Dựng + nhạc + DaVinci FCPXML<br/>Sonnet]
  S3b --> S4[4. Góp ý<br/>mỗi vòng 1 session]
  S4 -->|timeline_vN| S4
```

## Chặng 0 — Nhận kịch bản / tạo dự án (QUY_TRINH §0, `docs/NHAN_KICH_BAN.md`)
| Mục | Nội dung |
|---|---|
| Mục đích | tạo thư mục phim từ template với style, giọng, ngôn ngữ đã chốt |
| Vào | file kịch bản (thường ở ROOT), file style tùy chọn |
| Ra | thư mục `04...\NN. <Tên>/`, `film.json`, `style.json`, `PHIEU_PHIM.md`, `phieu_phim.json`, `06_Graphics/remotion` (junction node_modules) |
| Script | `doc.py intake <script> --save phieu.json` (chỉ đọc) → Claude viết Art Direction → `doc.py intake --check phieu.json` → `doc.py new --intake phieu.json` (`docpipe/intake.py`, `newproject.py`; Art Direction vào `gfx_skills.json` status proposal) |
| AI | session người dùng; 2 vòng AskUserQuestion (memory `film-intake-card`) — chặng duy nhất được hỏi |
| Xong khi | thư mục phim có đủ file template, style đặt |
| Lỗi | thiếu font → `doc.py fonts get`; giọng → `doc.py voices check <id>` |

## Chặng 1 — Kịch bản + giọng (QUY_TRINH §1–2) · Sonnet 5.5
| Mục | Nội dung |
|---|---|
| Đọc | `PHIEU_PHIM.md`, kịch bản, style, QUY_TRINH §0–2, `film.json` phim mẫu |
| Ra | `Narration.md`, `film.json` (sections, hold_after), `FACT_CHECK.md`, `01_Voice/lines/*` + `.words.json`, `01_Voice/narration.json`, `05_Renders/timeline.json` |
| Lệnh | `doc.py <prj> style set ...` (nếu brief), `voice`, `timeline`, `script` |
| Tool | AI33 (ElevenLabs/Vbee) TTS, faster-whisper (CUDA float16) |
| Bắt đầu | dự án đã tạo; HANDOVER rỗng |
| Xong khi | có `narration.json` và `timeline.json` |
| QA | số section `Narration.md` = `film.json sections` (voice dừng nếu lệch); fact-check |
| Lỗi/resume | voice bỏ qua dòng đã có file; chạy lại `voice [ids]` cho dòng hỏng |

## Chặng 2 — Hình (QUY_TRINH §3) · Sonnet 5.5
| Mục | Nội dung |
|---|---|
| Đọc | HANDOVER, `media_spec.py`, `narration.json` (id + câu), `docs/PICKER_SONNET.md` |
| Ra | `02_B-Roll/local/{index.json,clips.tsv,sheets/*}`, `02_B-Roll/MISSING_NAS_BROLL.md`, `02_B-Roll/candidates/<set>/`, `picks.json`, `02_B-Roll/pexels|pixabay/*`, `03_Images/commons/*`, `sheets/usable.md` |
| Lệnh | **(1) Quét NAS trước:** `nas scan ["<folder>"...]` → agent Sonnet `pick lk:<id>="mô tả"` → `nas gaps --handover` (xuất `MISSING_NAS_BROLL.md` cho người dùng tải bổ sung); **(2) Stock miễn phí (chạy đêm lấp tạm / không dùng NAS / người dùng yêu cầu bù):** `search <set>` (nền), `tools/mini_sheets.py`, `commons`, `pick`, `fetch`, `freesound` |
| AI | subagent Sonnet nhìn mini sheet (≤48 ô) và chọn; phiên chính không xem ảnh |
| Dự phòng | thiếu b-roll → clip AI Muse qua REST API (`doc.py <prj> muse make`, dùng `HNMUSE_API_KEY` chạy được cả ban ngày lẫn chạy đêm, tối đa 6/phim, 16:9→1080p); thiếu key → `## Chờ người dùng` |
| Xong khi | `picks.json` đủ hình cho mọi khối; `usable.md` |
| Lỗi/resume | `seen.json` nhớ ứng viên đã xem; log ở `05_Renders/logs/` |

## Chặng 3a — Đồ họa V3 tự hành (`DO_HOA_V3.md` §0, 2, 3, 8) · Opus 5.5
| Mục | Nội dung |
|---|---|
| Đọc | HANDOVER chặng 2, `FACT_CHECK.md`, `KE_HOACH_HINH.md`, `DO_HOA_V3.md`, `doc.py <prj> gfxbrief` |
| Skill | `documentary-graphics` (+ gfx-*), `doc-gfx-styles`, `remotion-*` |
| Lệnh (thứ tự) | `style lock gfx` → viết `overlay_spec.py` + `04_Scripts_Code/heroes/Gnn.md` → `overlays` → `gfxbrief` → `gfxpack --workers 4` (giao 3–4 subagent `Agent` code `src/custom/<GID>_<kind>.jsx` song song, 0 Chrome trong subagent) → 1 lệnh `checkgfx` → `reviewpack` (+ `runjob --draft` cho cảnh nhiều beat) → Opus mở xem `reviewpack/board_*.jpg` trên B-roll thật, sửa nếu chưa đạt → `job ... --design-qa PASS --checks all=pass` → `runjob` xuất đủ `.mov` |
| Ra | `05_Renders/overlays.json`, `06_Graphics/styleframes/*.png`, `06_Graphics/jobs/*.design_qa.json`, `06_Graphics/render/ov/*.mov` |
| Xong khi | `gfx_render DONE` và `gfx_quality DONE` (mọi đồ họa đã có `.mov` và `design QA PASS`; không dừng giữa chặng chờ người dùng) |

## Chặng 3b — Dựng + Nhạc + Timeline (QUY_TRINH §4, 7, 8) · Sonnet 5.5
| Mục | Nội dung |
|---|---|
| Đọc | HANDOVER chặng 3a, `narration.json`, `picks.json`, `docs/KE_HOACH_HINH.md`, spec phim mẫu |
| Lệnh (thứ tự) | `visuals.py` + `gen_template.py` → `script_template.md`; `lint` → `build` (timeline+overlays+edit); `music make` / `music lib`; viết `audio_spec.py`; `audio final`; `review` (mặc định DaVinci Resolve `.fcpxml`; hoặc `premiere` + `xmlcheck` khi `editor=premiere`) |
| Ra | `edit.json`, `07_Audio/final_mix.wav`, `05_Renders/review/timeline[_vN].fcpxml` + `grade.cube` (hoặc `05_Renders/premiere/timeline[_vN].xml`) |
| Xong khi | `timeline*.fcpxml` mới nhất parse minidom OK, 0 file thiếu (hoặc `xmlcheck` 0 ERROR khi `editor=premiere`) |
| Lỗi | `music make` bị chặn ngân sách (`BUDGET:`, exit 2, chưa trừ credit) → `music lib`; Suno bị lọc → ghi Chờ người dùng; render chạy nền một lần, không poll |

## Chặng 4 — Góp ý (QUY_TRINH §8–9, `TIMELINE_VA_BAI_HOC.md`) · Sonnet 5.5, mỗi vòng một session
| Mục | Nội dung |
|---|---|
| Vào | lời góp ý hoặc `.edl` marker (Resolve), `REVIEW_NOTES.md` |
| Lệnh | `notes <file.edl>` / `pull`, sửa spec, `build`, `review` (hoặc `premiere` khi `editor=premiere`) |
| Ra | `timeline_vN.fcpxml` mới; bản cũ giữ nguyên (không sửa trực tiếp trong NLE) |
| Xong khi | có `timeline_vN` mới |

## Ngoài chặng
- `render` / `patch` (§8b): render engine dự phòng — không dùng cho bản cuối.
- `qc` → `QC_REPORT.md`; `credits` → `CREDITS.md`.
- Chạy tự động: session điều phối (`chain`) và `tools/overnight.py` (`08. Chạy đêm/queue.json`), mỗi lượt một chặng, dòng cuối `STAGE_DONE` / `STAGE_BLOCKED: <lý do>`.

## Model theo chặng (memory `usage-saving-models`)
Chặng 1, Chặng 3a (đạo diễn + điều phối subagent code đồ họa + tự duyệt) + sửa engine: Opus 5.5 (`claude-opus-5-5`). Chặng 2, 3b, 4 + mọi subagent: Sonnet 5.5 (`claude-sonnet-5-5`; id đầy đủ vì alias CLI `sonnet` = 5.0). Không đổi model giữa session (mất cache).
