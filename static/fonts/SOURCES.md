# Font sources

Every font here is licensed under the SIL Open Font License 1.1. Each
family's licence text sits next to it as `<Family>-OFL.txt`.

| File | Family | Use | Source | Licence |
|---|---|---|---|---|
| `AxcenitySans-Variable.woff2` | Axcenity Sans (variable: weight 100–900, optical size 14–32) | Body text and headings (`--font-sans`, `--font-display`) | Axcenity Engine repo, pinned below | `AxcenitySans-OFL.txt` |
| `AxcenitySans-Italic-Variable.woff2` | Axcenity Sans Italic (the same axes) | Italic text, loaded only where used | Axcenity Engine repo, pinned below | `AxcenitySans-OFL.txt` |
| `JetBrainsMono-Regular.ttf`, `JetBrainsMono-Bold.ttf` | JetBrains Mono | Uppercase micro-labels | Axcenity Engine repo, `assets/fonts/` (engine commit `4e9ca2255c20a72d9059c2f86bb450275abc55e3`) | `JetBrainsMono-OFL.txt` |

## Axcenity Sans

The engine's own typeface: Inter's proportions, spacing and coverage, with
stem tops cut at the angle of the Axcenity mark, octagon dots and the mark's
single-storey a. One variable font holds both optical sizes: the browser
draws its **Text** cut at body sizes and its tighter **Display** cut for
headings (`font-optical-sizing: auto`).

- **Repository:** the Axcenity Engine, `assets/fonts/axcenity-sans/`
- **Commit:** `e3a9b6d1b66f178c5189bad46cf16bec00c702f0` (2026-12-01), the
  latest commit touching that folder when it was copied on 2026-12-01
- **Files copied from that commit:**
  - `variable/AxcenitySans[opsz,wght].woff2`, saved here as
    `AxcenitySans-Variable.woff2` (brackets removed for clean static URLs),
    SHA-256 `0a64699684efca210a67632ecc09c755bd75fdd8521faee6ded4e5fd9d4a32ef`
  - `variable/AxcenitySans-Italic[opsz,wght].woff2`, saved here as
    `AxcenitySans-Italic-Variable.woff2`, SHA-256
    `b6175d0ca3d588a8d5cf2a2d75ffd928fa4566463b2d57d30d018cfb318a352a`
  - `OFL.txt`, saved here as `AxcenitySans-OFL.txt`
- **Copyright:** Copyright 2016 The Inter Project Authors
  (https://github.com/rsms/inter); Copyright 2026 The Axcenity Sans Project
  Authors. Axcenity Sans is a Modified Version of Inter, which reserves no
  font name.
- **Licence:** SIL Open Font License, Version 1.1. Used unmodified apart from
  the file names. It can be bundled and redistributed with this software, but
  not sold on its own.

To update it, copy the same files from a newer engine commit (the engine
repo is read-only from here: never edit them there by hand, its
`scripts/fonts/axcenity-sans/build.py` builds them), then update the commit
and the SHA-256 values above and in `tests/test_shell.py`.
