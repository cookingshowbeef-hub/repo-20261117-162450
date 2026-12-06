---
name: project-4k-2997
description: "New films are 4K 29.97 fps projects (3840x2160, NTSC); old films 01-10 stay 1080p 30; replaces the old \"1080p only\" rule"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1cb5ea29-1039-4a87-9dfd-76d85e60a9f1
  modified: 2026-12-03T02:58:59.984Z
---

From 2026-12-03 every new film is a 4K 29.97 fps project: film.json `"render": {"width": 3840, "height": 2160, "fps": 29.97}` (engine template does this; 29.97 = exactly 30000/1001). Everything else adapts to 4K (graphics rendered at 2x scale, 4K stock/Commons sizes, vignette/plates/HUD at 4K, Premiere text sizes scaled). Films made before (01-10) stay 1080p 30 and are not re-done.

**Why:** the user asked on 2026-12-03 ("từ giờ trở đi các project sẽ là project 4k 29.97 fps, các phần khác linh động làm để chuẩn theo 4k"). This replaces the 2026-11-11 rule "render 1080p only, 4K only when asked" (that was about slow ffmpeg 4K renders; the user now exports from Premiere themselves).

**How to apply:** don't fall back to 1080p for new films; film-specific Remotion jsx must take seconds from `useVideoConfig().fps`, never `const FPS = 30`. Related: [[premiere-for-new-films]], [[user-footage-library-first]], [[shared-sfx-library]]
