---
name: covered-footage-rule
description: 10/12/2026 user rule — footage under opaque graphics is dropped by the engine; no cuts during graphic in/out; long opaque windows = a review prompt, not a quota
metadata:
  node_type: memory
  type: feedback
  originSessionId: c07ccbe7-c4d4-4903-9d2e-9e5170324e6a
  modified: 2026-12-10T10:18:02.151Z
---

On film 22 (Panama, `timeline_v3` at 3:54), the user disliked the result: footage kept cutting under opaque graphics, and a cut landed right as a graphic faded in. It felt like constant transitions. They asked for the pipeline to drop footage under graphics that cover it, or flag it for review.

**Done by T015** (Antigravity coded, Claude reviewed):
- `edit.py` builds the opaque windows from the real render alpha (`resolve.overlay_coverage`, cached in `05_Renders/coverage.json`), so `full_kinds` alone no longer decides.
- Shots under those windows become plates.
- `guard_cuts` keeps cuts out of ±0.6 s around every graphic's fade.
- `lint` warns when an opaque window runs > 30 s or when coverage is > 40% of the film.

**Why:** cuts hidden under graphics were wasted, and the slivers at the graphic edges read as jittery editing.

**How to apply:**
- Since 2026-12-11 (user) 30 s / 40% are no longer a budget or quota, only prompts for Claude to review the directing. Opaque alpha is not the same as lost footage: `plate: "baked"` graphics are reported apart. V3 films get `directing` + `review:` lines in `lint`.
- After `build`, read the `covered:` line and put any review items in the handover.
- The first coverage scan of heavy ProRes takes minutes; later runs read the cache.
- Docs: `docs/DO_HOA_V3.md` §3 and `docs/KE_HOACH_HINH.md`.

Related: [[antigravity-draws-claude-reviews]], [[graphics-density]].
