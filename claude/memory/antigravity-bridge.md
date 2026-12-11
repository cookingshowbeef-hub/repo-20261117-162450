---
name: antigravity-bridge
description: "Claude↔Antigravity bridge set up 08/12/2026 in D:\\4. bot\\documentary (AGENT_BRIDGE.md + _bridge\\); Claude plans/reviews, Antigravity implements"
metadata:
  node_type: memory
  type: project
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-08T16:33:37.185Z
---

On 08/12/2026 the user gave Claude the two-agent bridge kit from `D:\bridge_kit` and asked for it to run on the documentary project.
- Bridge file: `D:\4. bot\documentary\AGENT_BRIDGE.md`. Section 2.8 holds the film rules.
- Folder `_bridge\`:
  - `scripts\wait_bridge_turn.ps1` and `wake_antigravity.ps1`, with paths adapted;
  - `write_bridge.ps1`, Claude's writer: backup + append + 4 header lines;
  - `entries\`, `backup\`, `quarantine\`, `tests\T00N\`.
- Wake: the chat-box offset was measured on this machine as X=166, Y=103, with Antigravity maximized at R=1928, B=1040. Re-measure if the chat panel width changes.
- Vietnamese messages go through `-MessageFile` (UTF-8). Scripts containing Vietnamese need a BOM for PowerShell 5.1.

**Why:** to save Claude quota (the 5-hour limit hit 97% during the V3 work) by having Antigravity (Gemini) do the implementation.

**How to apply:**
- In bridge mode Claude writes [LỆNH] and [REVIEW], verifies on disk itself, and does not edit project code.
- After [LỆNH]: set TURN to ANTIGRAVITY, run `wake -Once -Force`, then run `wait_bridge_turn` in the background. Don't poll.
- "Keep working overnight" means: give only safe tasks (no commit, delete, credit spend or real-film renders), and end with a summary entry and TURN: IDLE.
- Night 08/12 ran T001–T004: config docs fixed, B01 non-determinism found, `useImagesReady` helper added. Leftover decisions are in the bridge summary.

Related: [[stage-per-session]], [[usage-saving-models]], [[graphics-skill-library]].
