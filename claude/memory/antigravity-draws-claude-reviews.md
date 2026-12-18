---
name: antigravity-draws-claude-reviews
description: "Updated 16/12/2026 (v4.5): Claude Opus now runs Stage 3a autonomously end-to-end (parallel subagent JSX coding via gfxpack -> checkgfx -> visual QA on reviewpack -> runjob MOVs, no mid-stage pause); Antigravity bridge kept as optional mode"
metadata:
  node_type: memory
  type: feedback
  originSessionId: c07ccbe7-c4d4-4903-9d2e-9e5170324e6a
  modified: 2026-12-16T07:45:00.000Z
---

On 16/12/2026 (**v4.5**), the user upgraded Stage 3a from the V4 bridge split (09/12/2026) to **100% Claude-autonomous Stage 3a by default**:
- **Claude Opus (`claude-opus-5-5`)** owns **3a Đồ họa** end-to-end without calling Antigravity or pausing mid-stage for Round-1 user approval.
- **3b Dựng** remains a separate **Sonnet (`claude-sonnet-5-5`)** session (build, music, audio, `review` -> DaVinci Resolve FCPXML by default; draws nothing).

**How to preserve T010 / Film 24 quality (and never repeat Film 22 Panama's flat Sonnet self-pass):**
- Keep internal role separation inside Stage 3a: the main **Opus** session acts as **Graphics Director & Visual Reviewer** (`style lock gfx`, `overlay_spec.py`, `04_Scripts_Code/heroes/Gnn.md`, `overlays`, `gfxbrief`), then runs `doc.py <prj> gfxpack --workers 4` and dispatches **3–4 parallel Claude subagents (`Agent` tool)** to code `src/custom/<GID>_<kind>.jsx` (0 Chrome/Webpack inside subagents).
- Opus runs one unified `doc.py <prj> checkgfx <ids>` + `reviewpack` (+ `runjob <id> --draft` for multi-beat scenes) and **visually inspects every `reviewpack/board_*.jpg` composited on real B-roll** against all 10 Design QA checks, Vietnamese diacritics, and factual/location rules. Anything flat or flawed is fixed and re-checked before Opus records batch `job ... --design-qa PASS --checks all=pass` and renders all production `.mov` files via `runjob`.
- **Full automation unlocked:** Both `chain` and `tools/overnight.py` now run all four stages `["1", "2", "3a", "3b"]` seamlessly through to `05_Renders/review/timeline.fcpxml` (DaVinci Resolve default; or `premiere/timeline.xml` if `editor=premiere`).
- **Optional Antigravity bridge (updated 18/12/2026 — MANDATORY 2-session split `3a-1` / `3a-2`):** When the user chooses Antigravity for Stage 3a, NEVER wait >5 min inside a single Opus session (prompt cache expires and re-bills 200k+ Opus tokens every round). Run **3a-1** (Opus, <45k ctx: write `overlay_spec.py` + `heroes/*.md` + 1 single `[LỆNH]`, wake Antigravity, then CLOSE session) and **3a-2** (brand-new fresh Sonnet/Opus session, <30k ctx: read ONLY `reviewpack/board_*.jpg` — never individual `Gnn_on_footage.jpg` — batch `--design-qa PASS`, and let Antigravity run `runjob` for `.mov` renders).

Related: [[antigravity-bridge]], [[usage-saving-models]], [[stage-per-session]], [[v3-default-routing]].
