# Features: the tour at /features/

`/features/` (`marketing:features`, `FeaturesView`) tours what the engine does
**today**, then compares it with Roblox, Unity and Unreal.
`tests/test_features.py` enforces every rule here; the colour rules are in
[theme.md](theme.md), the frames in [media.md](media.md).

## Files

| Path | Holds |
|---|---|
| `marketing/content.py` | `FEATURES_HERO`, `FEATURES_SECTIONS` (`FeatureSection`), `FEATURES_MORE`, `COMPARISON` (`ComparisonRow`), `FEATURES_FINAL`, `FEATURES_RULER`, the samples `FEATURES_WEATHER_LUAU` and `FEATURES_ANIMATOR_LUAU`, and `MEDIA["weather"]` |
| `templates/marketing/features.html` | One partial per part from `templates/marketing/features/`: `hero.html`, `section.html` (once per feature), `more.html`, `compare.html`, `final.html` |
| `templates/marketing/media/weather.html` | The weather drawing (static, no loop) |

The page loads `home.js` (for the reveals; it skips the film, rotator and
pillars it doesn't find) and the loops' `main.js`, like Home.

## Sections, in order

`#overview` (badge, title, pitch, Download alpha, Compare engines, and a
jump list of the features), then one `#<slug>` per feature: `renderer`,
`weather`, `terrain`, `animator`, `scripting`, `editor`; then `#more`,
`#compare` and `#start`. The scroll ruler indexes them (`FEATURES_RULER`).

- **A feature** (`.ft-split`): the copy (number and label, title, body,
  `.ft-points`, an optional Luau sample in `.ft-code`, a docs link) beside
  its media frame (slot `section`), which swaps sides on every other feature
  from `lg` (`.ft-flip`). Coding styles adds Blocks, Graph and Luau as three
  `.panel` cards (`.ft-ways`).
- **More** (`.ft-grid`): one `.panel` card per remaining system.
- **Compare:** a `<table>` in `.ft-table` (it scrolls in its own frame on
  phones, so it's a focusable `region`), Axcenity's column raised on
  `surface` (`.ft-ours`); then "Where Axcenity is different" and "Where the
  others are ahead" (`.ft-verdict`, `.ft-cards`), and the note on sources and
  trademarks.

## Honesty

- **Only what the newest release ships** (`ENGINE_VERSION`, v0.3.0-alpha.1),
  checked against the engine's `documentation/` and `releases/history/` at
  that tag. Features only on the engine's main branch (lightning, weather
  volumes, environment presets, Render Movie, Tree Studio) aren't claimed
  (tested). When a new alpha ships, re-check and add them.
- **The samples are real API:** every property the weather sample sets is a
  `#### ` member of the docs snapshot's `Weather.md`, and every method the
  animator sample calls is one of `Animator.md`'s (tested). Logic uses
  **When touched → Spawn decal** and its real translation.
- **The comparison** says alpha, desktop-only export (no mobile, web or
  console) and where the others lead, dates its sources (December 2026) and
  names the trademarks. Re-check the other engines' terms when editing it.
- **Media:** the weather drawing is "Illustrative" (the engine has no weather
  capture yet); every drawn frame is a dark `.viewport`.
- Copy says Luau, never Lua, even for the engine's own **View as Lua** button.

## Classes

`.ft-jump`, `.ft-section`, `.ft-split`, `.ft-flip`, `.ft-copy`, `.ft-media`,
`.ft-points`, `.ft-code`, `.ft-ways`, `.ft-grid`, `.ft-cards`, `.ft-verdict`,
`.ft-table`, `.ft-ours`; the drawing's `.wx-*`. Lists keep their `mt-*`
utilities: no unlayered `margin` on them.
