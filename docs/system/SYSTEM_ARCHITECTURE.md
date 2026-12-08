# Kiến trúc hệ thống (as-built, 07/12/2026)

Hệ thống làm phim tài liệu lời dẫn AI kiểu Discovery/Netflix: **Claude Code (điều phối + viết) → engine `doc.py` (Python, deterministic) → Remotion/HyperFrames (đồ họa) → FCP7 XML cho Adobe Premiere** (phim cũ: FCPXML cho Resolve). Không render bản cuối bằng ffmpeg; người dùng xuất từ Premiere.

## 1. Thành phần

```mermaid
flowchart LR
  U[Người dùng: kịch bản + style] --> CC[Claude Code session<br/>skill doc-pipeline]
  CC -->|lệnh| DOC[doc.py + docpipe/*]
  CC -. thiết kế đồ họa .-> DG[skill documentary-graphics<br/>+ gfx-* + doc-gfx-styles]
  DOC --> AI33[AI33: ElevenLabs/Vbee TTS, Suno]
  DOC --> FW[faster-whisper: word timing]
  DOC --> STK[Pexels / Pixabay / Commons / Freesound]
  CC -. dự phòng .-> MUSE[Muse MCP: clip AI]
  DOC --> RM[Remotion 4.0.542]
  DOC -. thử nghiệm .-> HF[HyperFrames 0.10.17 + three]
  DOC --> XML[premiere/timeline_vN.xml]
  XML --> PR[Adobe Premiere: người dùng chỉnh, xuất]
  DOC --> CFG[(~/.docpipe: keys, fonts, voices)]
```

| Lớp | Thành phần | Quyết định gì |
|---|---|---|
| Điều phối | session Claude theo chặng, HANDOVER.md, `tools/overnight.py`, session điều phối (`docs/CHAY_TU_DONG.md`) | chặng nào chạy, model nào |
| Sáng tạo (AI) | Opus: lời dẫn, fact-check; Sonnet: chọn b-roll (PICKER_SONNET), viết spec, code composition | nội dung, chọn hình, thiết kế |
| Engine (script) | `doc.py` → `docpipe/*` | mọi phép tính thời gian, build, render, XML |
| Render | Remotion (chính), HyperFrames (thử nghiệm), adapter `docpipe/gfx_engines.py` | ra MOV alpha |
| NLE | Premiere (phim mới), Resolve (phim cũ) | người dùng chỉnh và xuất |

## 2. Data flow (file thật)

```mermaid
flowchart TD
  S[SCRIPT_SOURCE.txt / kịch bản ở ROOT] -->|chặng 1 Opus| N[04_Scripts_Code/Narration.md]
  N -->|doc.py voice| V[01_Voice/lines/*.wav + *.words.json<br/>01_Voice/narration.json]
  V -->|doc.py timeline| T[05_Renders/timeline.json]
  MS[media_spec.py] -->|search/commons/fetch| C[candidates + picks.json + commons/usable.md]
  C --> ST[script_template.md VISUAL codes]
  T --> ST
  ST -->|build/edit| E[05_Renders/edit.json]
  OS[overlay_spec.py beats] -->|overlays| O[05_Renders/overlays.json + counter.json]
  T --> O
  O -->|gfx| G[06_Graphics/render/ov/*.mov]
  AS[audio_spec.py cues] -->|music + audio final| A[07_Audio/final_mix.wav + audio_plan.json]
  E --> X
  G --> X
  A --> X
  V --> X[doc.py premiere → 05_Renders/premiere/timeline_vN.xml]
```

**Nguồn sự thật (source of truth)**
| Dữ liệu | File |
|---|---|
| Lời dẫn | `Narration.md` (mỗi dòng = 1 voice line `<section>_<nn>`) |
| Thời gian chữ | `01_Voice/lines/<id>.words.json` `[[word, start, end]...]` (faster-whisper) |
| Đồng hồ phim | `05_Renders/timeline.json` (sinh lại được) |
| Hình gán vào câu | `script_template.md` (sinh từ `gen_template.py`) → `edit.json` |
| Đồ họa: thời điểm | `overlay_spec.py` → `overlays.json` |
| Đồ họa: style | `style.json` (palette, fonts, design tokens) + `gfx_skills.json` (V3) |
| Âm thanh | `audio_spec.py` |
| Thiết lập phim | `film.json`, `PHIEU_PHIM.md` |
| Tiến độ | `05_Renders/HANDOVER.md` |

**Đồng bộ đồ họa với lời dẫn**: mỗi dòng OV trong `overlay_spec.py` khai báo *beats* — `"a3_13"` = đầu dòng, `"a3_13:a faint crackle"` = chữ đó (tìm trong `.words.json`, trừ 0,25 s), end = beat hoặc `"+5"`. `docpipe/overlays.py` đổi ra giây trên đồng hồ `timeline.json`, kiểm tra beat tồn tại/không chồng lấn/full_hold, và đổi `meta.animation_beats` ra giây tính từ đầu graphic (`p.v3`). Composition đọc `p.at` / `animation_beats` nên chuyển động khớp từng chữ. Âm thanh dùng cùng cơ chế qua `docpipe/cues.py` (`S_`, `E_`, `word`). Job Manifest của Lean Worker mang sẵn `word_cues_s`.

## 3. Kiến trúc đồ họa (Graphics V3)

```mermaid
flowchart TD
  SR[styles/*.json<br/>style registry] --> SJ[film style.json]
  FJ[film.json gfx.design] --> SJ
  SJ --> RES[lib/resolve.js<br/>Style Resolver → design tokens]
  ROUTER[documentary-graphics router<br/>SKILL_REGISTRY.json] --> GS[gfx_skills.json<br/>1 chính + ≤2 phụ]
  LEMO[doc-gfx-styles<br/>15 Lemo refs] --> GS
  GS --> PLAN[Design planning: overlay_spec meta,<br/>HERO_SPEC.md, style frame]
  TECH[docs/TECHNIQUE_REGISTRY.json<br/>20 kỹ thuật] --> PLAN
  PLAN --> COMP[Composition<br/>families/* hoặc custom/&lt;Phim&gt;.jsx<br/>dùng kit gkit/tkit/mkit/texkit]
  RES --> COMP
  FONTS[Font Registry<br/>~/.docpipe/public/fonts/FONTS.json] --> RES
  ASSET[ASSET_REGISTRY.json<br/>+ Geo Assets] --> COMP
  COMP --> ADP[docpipe/gfx_engines.py adapter]
  ADP --> RMT[Remotion render_ov.mjs]
  ADP -.-> HFR[HyperFrames + three]
  RMT --> QA[Visual QA: qa.js probe, qa_frames.mjs,<br/>tools/gfx_qa.py sheet/diff/check]
  HFR --> QA
  JOB[Job Manifest JOB_*.json] --> WK[Lean Graphics Worker<br/>Sonnet, không lịch sử]
  WK --> COMP
```

| Câu hỏi | Thành phần |
|---|---|
| **Ai quyết định style?** | `styles/<name>.json` (qua `doc.py style set`) → `style.json` của phim; với V3 thêm `gfx_skills.json` (look, font) do router ghi một lần/phim. `doc-gfx-styles` gợi ý tham chiếu Lemo ở bước intake |
| **Ai chọn kỹ thuật?** | Claude theo `documentary-graphics` §2: 2–5 kỹ thuật từ `TECHNIQUE_REGISTRY.json`, mỗi cái gắn một chữ lời dẫn |
| **Ai dựng composition?** | Claude viết `families/*` (graphic chuẩn, chọn biến thể qua `registry.json`) hoặc `src/custom/<Phim>.jsx` (hero cấp 3) bằng kit `gkit` (chữ, nhãn, nguồn), `tkit` (camera, kỹ thuật), `mkit` (cơ chế), `texkit` (giấy/texture) |
| **Ai render?** | `doc.py gfx` → `render_ov.mjs` (Remotion); HyperFrames qua `gfx_engines.py` khi được chọn rõ ràng |
| **Ai kiểm?** | `qa.js` (probe tràn chữ trong trình duyệt), `qa_frames.mjs` (QA_TIMES), `tools/gfx_qa.py`, `docpipe/gfxplan.py` (lint mật độ, thẻ chữ lặp lời); người dùng duyệt cuối |

**Thứ tự ưu tiên khi xung đột** (sau thắng trước):
1. Token trong code (`resolve.js` ghi rõ): `DEFAULT` ← `style.json design` (styles/<name>.json `gfx.design` + `film.json gfx.design`) ← `design.families[style_family]` ← `design.references[reference_id]` ← `overlay.tokens` (dòng OV).
2. Quy tắc làm việc (theo tài liệu, không có code ép): luật người dùng (1080p, giấy phép mở, không OpenAI image) > quyết định người dùng trong `HANDOVER.md`/`PHIEU_PHIM.md` > `gfx_skills.json` của phim > `rules`/`notes` của style > SKILL.md của skill > mặc định engine. Phân cấp hình (DO_HOA_V3 mục 10): B cutaway chính, A editorial phụ, C diorama cho hero. Thứ tự (2) là suy ra từ các tài liệu: **NOT_VERIFIED** là luật chính thức.

**Mức độ hoàn thiện từng khối**
| Khối | Trạng thái |
|---|---|
| Style Resolver, families (words/list/map/lower/chapter, 25 biến thể), overlay meta, gfxplan lint, Font Registry, gfx_qa | Đã build (V3, chưa commit) |
| Graphics Skill Library (router + 8 gfx-*) | 4 READY, 3 EXPERIMENTAL, 1 NOT_IMPLEMENTED |
| Motion Technique Library | 20 kỹ thuật + `tkit.jsx` |
| Component registry | `templates/remotion/src/families/registry.json` (families + common_supports) |
| Asset Registry | 9 asset (Thomé PD, Poly Haven CC0, NPS PD) — mới, ngoài repo |
| HyperFrames / three | TESTED (alpha, tất định, 4K); import Premiere NOT_VERIFIED |
| Job Manifest + Lean Worker | 1 lần thử (B01), chờ duyệt |
| Template V3 cho Jakarta | người dùng từ chối thiết kế; chưa dùng cho phim thật |

## 4. Session và context

| Thành phần | Nạp lúc start | Đọc khi cần |
|---|---|---|
| System prompt + danh sách tool MCP (vidiq, notion, resolve, footage-analyzer, youtube-research, muse, browser...) | ~64k (subagent) / ~95k (session app có nhiều connector) | — |
| `MEMORY.md` (index 22 memory, 3 KB) | có | file memory lẻ khi liên quan |
| Danh sách skill (mô tả 1 dòng) | có | `SKILL.md` khi skill được gọi (doc-pipeline 15,8 KB) |
| `HANDOVER.md` của phim | không | đầu mỗi chặng (bắt buộc) |
| `docs/*.md` | không | chỉ mục của chặng đang làm |
| `gfx_skills.json` | không | chặng đồ họa, thay cho đọc lại skill |
| Job Manifest | không | worker chỉ đọc file này (4 KB) |
| MCP deferred tools | tên có sẵn | schema nạp qua ToolSearch |

- **Main/orchestrator session**: chạy chuỗi chặng (`chain`), mỗi chặng mở session mới (memory `stage-per-session`). Session chặng không hỏi người dùng; ghi `## Chờ người dùng`.
- **Subagent**: Sonnet (`CLAUDE_CODE_SUBAGENT_MODEL=claude-sonnet-5-5`); chọn b-roll từ mini sheets; mỗi con một việc, trả ≤10 dòng.
- **Lean Graphics Worker**: subagent Sonnet không lịch sử, chỉ nhận `JOB_*.json` + một script `run_*.sh` làm hết render/QA/sheet/preview trong một lệnh nền.
- **Chạy không MCP** (`claude -p --strict-mcp-config --tools ...`): BLOCKED (OAuth CLI hết hạn).
- **Compaction**: tự động của Claude Code; quy trình né bằng cách giữ session ngắn (một chặng), không dựa vào compaction.
- **Resume**: đọc `HANDOVER.md` + chạy lại lệnh `doc.py` (idempotent, file cũ không bị ghi đè: `.vN`, `timeline_vN`).
