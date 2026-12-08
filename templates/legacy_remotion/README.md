# Legacy Remotion components (not used by new films)

V3 Native (08/12/2026): new films draw every graphic with a V3 family (`templates/remotion/src/families`) or a film's own
composition (`src/custom`). The old shared components were moved here, unchanged, so they can be read or restored:

- `src/Film.jsx` (title, end_text, lower, stamp, map, split_labels, records, bars)
- `src/Overlays.jsx` (define, stat, chapter, timeline, words, quote, list, checks, process)
- `src/legacy/` (Pagpag and Oymyakon one-offs)

Films 10-20 keep their own copies in `06_Graphics/remotion/src` and do not read these files. To restore the old dispatch in a
template copy: put these files back in `templates/remotion/src` and use the `index.jsx` saved in
`_checkpoints/v3_native_before_20261208/legacy_template/` (outside the repository).
