---
name: stage-per-session
description: Doc films must run one pipeline stage per session (script+voice / pictures / build / each EDL round) with a HANDOVER.md
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1d05ea34-c362-4d7c-b3aa-7f09501ae93b
  modified: 2026-11-17T00:53:56.357Z
---

Run each doc-pipeline stage in its own new session, handing over through `05_Renders/HANDOVER.md`; never carry a whole film through one session.

**Why:** film 13 (China, 17 Nov 2026) ran end to end in one session and used roughly 70–110% of a Pro 5-hour window (context grew to 373k tokens). The target is ≤25% per film. The user asked for the skill to enforce the split.

**How to apply:** at the end of a stage, write HANDOVER.md and stop. Stage sessions never ask blocking questions (no AskUserQuestion, no `offer` cards): an unanswered question froze the whole chain (user, 2 Dec 2026). Open items go under `## Chờ người dùng` in HANDOVER.md. To chain stages, the session talking to the user acts as an orchestrator: it starts each stage with start_session (user_asked, fresh, use_worktree false) and moves on when it gets each stage's report. It stops after stage 3 or on a blocker. A stage the user opened alone leaves a non-blocking own_initiative card. Credits need no asking (user OK'd); `music make` enforces a per-film AI33 budget. For overnight runs the user chose `tools/overnight.py` (queue in `08. Chạy đêm - Overnight/queue.json`, one `claude -p` per stage, waits out usage limits) over the in-app orchestrator (2 Dec 2026). The stage table is in the doc-pipeline SKILL.md ("Một chặng = một session"). See [[doc-pipeline-engine]].

The skill is installed as a copy at `C:\Users\Admin\.claude\skills\doc-pipeline\SKILL.md` (17 Nov 2026). The source of truth is the engine copy in `claude/skills/doc-pipeline`; re-copy after editing it.
