---
name: premiere-for-new-films
description: "Updated 16/12/2026 (v4.5): DaVinci Resolve is now the default NLE for new films ('editor': 'resolve', doc.py review -> 05_Renders/review/timeline.fcpxml); Adobe Premiere Pro kept as optional ('editor': 'premiere' / doc.py premiere)"
metadata:
  node_type: memory
  type: project
  originSessionId: a8358dd7-33c5-44d8-8f07-2e1635df3bd5
  modified: 2026-12-16T14:05:00.000Z
---

On 16/12/2026 (**v4.5**), the user switched the pipeline's default NLE back from Adobe Premiere Pro to **DaVinci Resolve**:
- `templates/code/film.json` and `docpipe/ctx.py` (`DEFAULTS`) now default to `"editor": "resolve"`.
- In Stage 3b (and Stage 4 rebuilds), run `python doc.py <prj> review` (or `resolve`), which writes `05_Renders/review/timeline.fcpxml` (and `timeline_v2.fcpxml`, `_v3`... without overwriting) + copies `grade.cube` into Resolve's `LUT/docpipe/` folder and validates FCPXML via `minidom.parse`.
- **Adobe Premiere Pro remains available as an optional NLE:** films 16–24 that already specify `"editor": "premiere"` in `film.json` stay untouched unless asked, and any film can still export Premiere FCP7 XML via `python doc.py <prj> premiere` (+ `xmlcheck`).

**Historical context (20/11/2026):** `docpipe/premiere.py` was built alongside `docpipe/resolve.py` so both NLE paths share the same cut, timing, keyframe, and ASCII media-staging helpers. Related: [[doc-pipeline-engine]], [[new-timeline-not-direct-edit]].
