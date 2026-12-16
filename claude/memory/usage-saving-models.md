---
name: usage-saving-models
description: "Usage saving (v4.5): stages 1 + 3a Opus 5.5, stages 2, 3b, 4 + subagents Sonnet 5.5; full model ids because CLI aliases point to 5.0"
metadata:
  node_type: memory
  type: project
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-16T07:45:00.000Z
---

On 03/12/2026 (updated 16/12/2026 for v4.5) the user approved model routing to cut Claude usage while keeping top graphics quality:
1. overnight.py and chain mode pick a model per stage (`["1", "2", "3a", "3b"]`): stages 1 and 3a use `claude-opus-5-5`; stages 2 and 3b use `claude-sonnet-5-5`.
2. ~/.claude/settings.json env sets CLAUDE_CODE_SUBAGENT_MODEL=claude-sonnet-5-5 (so the 3–4 parallel JSX coding subagents spawned in Stage 3a via `gfxpack` run fast & light on Sonnet 5.5 while Opus 5.5 directs and visually reviews `reviewpack`).
3. SKILL.md was cut from 31 KB to about 13 KB. The details moved to docs/NHAN_KICH_BAN.md, CHAY_TU_DONG.md, KE_HOACH_HINH.md and TIMELINE_VA_BAI_HOC.md.

**Why:** the user is on the Pro plan and Opus is the default there. Sonnet costs about 2.5x less than Opus. The skill was reloaded in every stage.

**How to apply:** always write full model ids. In CLI 2.1.238 the aliases `opus` and `sonnet` resolve to claude-opus-5 and claude-sonnet-5 (the 5.0 models). Never change the model in the middle of a session, because that breaks the cache. Keep SKILL.md short and put new detail in docs/. Related: [[stage-per-session]], [[sonnet-picks-broll]].
