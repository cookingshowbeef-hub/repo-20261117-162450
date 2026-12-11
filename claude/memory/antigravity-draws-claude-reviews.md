---
name: antigravity-draws-claude-reviews
description: "From 09/12/2026, film graphics are made by Antigravity via the bridge; Claude (Opus) writes the brief and reviews; the maker never self-approves"
metadata:
  node_type: memory
  type: feedback
  originSessionId: c07ccbe7-c4d4-4903-9d2e-9e5170324e6a
  modified: 2026-12-09T15:04:19.250Z
---

On 09/12/2026 the user decided that film graphics follow this split:
- **Antigravity** makes the graphics (code, render, QA).
- **Claude** writes the [LỆNH] brief and reviews, using a higher model (Opus) than the Sonnet stage sessions.
- Stage 3 is split into **3a Đồ họa** (Opus session, bridge) and **3b Dựng** (Sonnet: build, music, audio, premiere; it draws nothing).

**Why:** on film 22 Panama, a Sonnet stage-3 session drew 34 flat, full-frame explainer scenes and marked its own design QA PASS. The user called them "minimalist". The T010 samples, which Antigravity coded from Claude's brief over 3 review rounds, were "thực ra rất ổn".

**How to apply:**
- Claude never codes or self-grades graphics in 3a. Design QA is recorded by the reviewer.
- Round 1 is 5–8 key samples on real Location Verified footage. The user approves them before round 2 and production MOVs.
- If Antigravity is unavailable, write it under `## Chờ người dùng`. Use lean_worker only with the user's OK.
- New films run only stages 1–2 overnight; `queue.json defaults.stages` = [1,2].
- Docs: `docs/DO_HOA_V3.md` §0 (brief checklist), the doc-pipeline SKILL stage table, `CHAY_TU_DONG.md`.
- Brief templates: `_bridge/entries/T010_lenh.md` and `T013_lenh.md`.

Related: [[antigravity-bridge]], [[usage-saving-models]], [[stage-per-session]], [[v3-default-routing]].
