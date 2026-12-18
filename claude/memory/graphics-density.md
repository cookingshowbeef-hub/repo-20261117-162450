---
name: graphics-density
description: "Footage first + 12-22 graphics/film cap (updated 18/12/2026): max 6-10 custom L3/L4 heroes per 20-25 min film; never generate 40-50 MOVs (blows 5h quota & >200k context); old 2.5-3/min rate is retired"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7ee983ce-4097-40bb-ad30-b972c7a4ab37
  modified: 2026-12-18T08:10:00.000Z
---

**Footage first & practical cap (updated 18/12/2026):**
- Footage carries the story; a graphic exists **only** for what footage and words cannot show (location maps, subterranean/internal cutaways, quantitative scale/mechanisms, timelines). Stretches with clean footage are good.
- **Recommended ceiling for a 20–25 minute documentary:** **12–22 total graphics**, of which at most **6–10 are custom L3/L4 heroes** (`src/custom/<GID>_<kind>.jsx`); use built-in L1/L2 families for simple title/chapter/lower/words cards.
- **NEVER generate 40–50 MOV graphics** unless the user explicitly asks for it: on 18/12/2026 a 48-MOV film exhausted 100% of Claude's 5-hour quota even with Antigravity coding the JSX, because reviewing 48 graphics pushes session context past 200k–366k tokens (triggering 2× long-context pricing and repeated cache rebuilds).
- `doc.py <prj> lint` now prints a soft `review:` guardrail whenever a V3 film exceeds **24 total graphics** or **10 custom L3/L4 heroes**.
- *(Historical note: the Nov 2026 `2.5–3/min` = 50–60 cards target applied only to legacy 2D template cards on Pagpag/Aral V2 and is completely superseded by V3 Footage First.)* How: `docs/DO_HOA_V3.md` sections 0, 2, 3, 8.
