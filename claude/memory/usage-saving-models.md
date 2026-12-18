---
name: usage-saving-models
description: "Usage saving (v4.5, updated 18/12/2026): Orchestrator + Stages 1, 2, 3b, 4 + subagents + 3a-2 bridge review = Sonnet 5.5; ONLY Stage 3a director (or 3a-1) = Opus 5.5; split 3a-1/3a-2 when using Antigravity to eliminate 5-min prompt-cache expiration"
metadata:
  node_type: memory
  type: project
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-18T08:10:00.000Z
---

On 18/12/2026 (after telemetry showed a 48-MOV film with Antigravity coding still hit 100% of Claude's 5-hour limit due to 5-min cache expirations on 200k–366k Opus sessions + Opus running Stage 0/Orchestrator/Stage 1), the user locked tighter model routing:
1. **Orchestrator (`chain`), Stage 1, Stage 2, Stage 3b, Stage 4, and all subagents** run on **`claude-sonnet-5-5`** (~2.5–5× cheaper on 5h quota than Opus).
2. **ONLY Stage 3a Graphics Director** (`3a` autonomous or `3a-1` directing) uses **`claude-opus-5-5`**, with `CLAUDE_CODE_SUBAGENT_MODEL=claude-sonnet-5-5` in `~/.claude/settings.json` for parallel `gfxpack` JSX coding subagents.
3. **Antigravity Bridge anti-cache-expiry rule:** NEVER leave a 100k–250k Opus session open waiting >5 min for Antigravity (Anthropic's 5-min prompt cache expires and re-bills 200k+ tokens at 1.25× Opus cache-create every round!). Always split into **3a-1** (Opus writes `overlay_spec.py` + 1 single `[LỆNH]`, then closes immediately, context < 45k) and **3a-2** (brand-new fresh Sonnet/Opus session, context < 30k, reads ONLY `reviewpack/board_*.jpg` — NEVER individual `Gnn_on_footage.jpg`/`Gnn_sheet.jpg` — records batch `--design-qa PASS`, and lets Antigravity run `runjob`).
4. Always write full model ids (`claude-sonnet-5-5`, `claude-opus-5-5`); CLI aliases still point to 5.0. Use `doc.py <prj> lines`, `pool`, `gfxbrief`, `fonts sync`, `search --all` instead of reading raw JSONs. Related: [[stage-per-session]], [[graphics-density]], [[antigravity-draws-claude-reviews]].
