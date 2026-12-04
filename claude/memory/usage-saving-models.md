---
name: usage-saving-models
description: "Usage saving (03/12/2026): stage 1 Opus, stages 2-4 + subagents Sonnet 5.5; use full model ids because CLI aliases point to 5.0"
metadata:
  node_type: memory
  type: project
  originSessionId: 9c7f907d-3b07-4510-b326-6fa217184513
  modified: 2026-12-03T10:02:00.172Z
---

On 03/12/2026 the user approved three changes to cut Claude usage (from a Nate Herk video):
1. overnight.py picks a model per stage: stage 1 uses claude-opus-5-5, stages 2-3 use claude-sonnet-5-5.
2. ~/.claude/settings.json env sets CLAUDE_CODE_SUBAGENT_MODEL=claude-sonnet-5-5.
3. SKILL.md was cut from 31 KB to about 13 KB. The details moved to docs/NHAN_KICH_BAN.md, CHAY_TU_DONG.md, KE_HOACH_HINH.md and TIMELINE_VA_BAI_HOC.md.

**Why:** the user is on the Pro plan and Opus is the default there. Sonnet costs about 2.5x less than Opus. The skill was reloaded in every stage.

**How to apply:** always write full model ids. In CLI 2.1.238 the aliases `opus` and `sonnet` resolve to claude-opus-5 and claude-sonnet-5 (the 5.0 models). Never change the model in the middle of a session, because that breaks the cache. Keep SKILL.md short and put new detail in docs/. Related: [[stage-per-session]], [[sonnet-picks-broll]].
