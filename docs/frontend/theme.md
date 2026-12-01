# Theme: colour, light and dark, fonts, branding and motion

All colour lives in `styles/source.css`, except the ambient glow's
(`styles/ambient.css`, below). `tests/test_theme.py`, `tests/test_shell.py`,
`tests/test_theme_switch.py` and `tests/test_ambient.py` enforce every rule
here. Ported from the Axcenity Toolbox's theme foundation; its type
colours are not part of the Hub.

## The palette

- `@theme static { --color-*: initial; }` drops Tailwind's palette, and the
  DaisyUI plugin's `themes: false` drops DaisyUI's themes. The only theme
  is `axcenity` (`<html data-theme="axcenity">`).
- **Utility colours** (the editor's palette, `crates/editor-kit/src/theme.rs`):
  `app`, `panel`, `surface`, `elevated`, `inset`, `control`,
  `control-hover`, `control-active`, `line`, `line-strong`, `fg`,
  `fg-strong`, `fg-secondary`, `fg-weak`, `fg-muted`. `white` and `black`
  exist but are never used directly.
- **Contrast tokens:** `ink` (white on dark, `#18181B` on light) for hover
  inversion, the focus ring and the current-page underline; `on-ink` for
  what sits on ink; `shade` for shadows and backdrops.
- Every hex value in the file is on an allow-list, and `rgb()`/`hsl()`
  aren't used at all.

## Content colours: code and node graphs only

Colour that belongs to what's shown, never to the chrome. They're used
only by the `.luau-*` rules (the Luau fallback, and the docs' code blocks
on `inset`) and on the canvas by
`static/reel/drawing/code.js` and `blocks.js` (tested).

- **`luau-keyword`, `-literal`, `-builtin`, `-number`, `-string`,
  `-comment`:** the editor's syntax colours
  (`crates/editor-kit/src/lua_syntax.rs`). Dark values are the editor's
  own. Light values are the editor's light ones, each mixed toward black
  in 2 % steps only if it needs to, until it reads at 4.5:1 on `inset` and
  `panel` (on the off-whites only `builtin` and `number` need a step).
- **`node-events`, `node-looks`, `node-title`:** block category headers
  (`theme.rs` `Hue` Amber and Violet), darkened as `Canvas::header` does
  until the white title reads at 4.5:1; the same in both schemes.
- **`block-events`, `-looks`, `-sensing` and their `-edge`s:** the Blocks
  view's category fills with the editor's Increase contrast (the `Hue`
  base mixed toward black until white reads at 4.5:1) and edges (the base
  at 78 %, the same way); **`block-field`, `block-field-text`,
  `block-shade`:** its typed fields (`INPUT_FIELD`, `INPUT_TEXT`) and the
  black its menus are shaded with. The same in both schemes.
- **`pin-object`, `-any`, `-text`, `-vector`, `-number`:** the block
  Graph view's pin colours, unchanged in light mode as in the editor. A
  pin is never the only sign of its meaning (its row is labelled), so
  pins aren't a contrast pair.

The tests derive each of these from the engine's values and rules rather
than trusting the numbers in the stylesheet.

## The one accent

The editor's selection blue: `#19A0FF` on dark, `#0B67B8` on light. It is
DaisyUI's `primary` and `accent` role and has exactly these uses:

- the primary button (`btn btn-primary`): Download, Download alpha, and
  `/download/`'s one button (Download for <system>, Choose your build, or
  Open GitHub Releases), and the license agreement's Agree and download
- the version badge's dot (`.badge-dot`, the only `var(--color-accent)`)
- the renderer wipe's scan line (`colors.accent`, drawn only by
  `drawing/renderer.js`)

Its hex values appear only on the token lines (tested). On dark the
primary button's text is `#171717`: white on `#19A0FF` is 2.8:1 and fails
AA. On light it's white (5.8:1).

## The ambient glow

Every page, the Toolbox's and the Hub's, has the Toolbox's backdrop: the
`.grid-bg` dots and big, loose drops of lava-lamp wax drifting behind the
page. `styles/ambient.css` (imported once by `source.css`) holds the rules;
`static/js/ambient.js` (every page, from `base.html`, after the shell's
`head` block so htmx is there) fills each `<div class="ambient"
data-ambient>` with drops, about one per 650 px of page, each with its own
shape, colours, size, path and speed. Only transforms animate; reduced
motion keeps the drops still.

- **Palettes:** one trio of vivid colours per section, `--drop-a/-b/-c` on
  `[data-drop="…"]`. The Toolbox's pages set it on `#content` from
  `active_nav`. The Hub's shells use `{% page_drop %}`
  (`shell_tags.PAGE_DROPS`, by URL namespace; `hub` otherwise); the
  entrance is `entrance` and the error page `error`. The colours are
  decoration only: they appear only on the palette lines and are never an
  editor, accent or asset-type colour (tested). A new section adds its
  trio to `ambient.css` and `PALETTES` in `test_ambient.py`.
- **On the Hub's pages** the layer is the first child of an
  `.ambient-host`, its own stacking context, so the layer (`z-index: -1`)
  paints over the host's dots and under the page without the page needing
  a z-index. The marketing shell's host wraps `<main>` and the footer (the
  footer has no fill of its own); the app shell's, the entrance's and the
  error page's is their `<main>`. The bars, rails and panels stay opaque
  and monochrome.
- **Light mode:** the drops multiply instead of screen, a touch more
  saturated (`saturate(1.35)`), at 0.18 opacity: clean pastel washes on
  the off-white rather than grey smudges.

## Contrast

`test_theme.py` reads every token's value in both modes from the
stylesheet and checks each real foreground/background pair:

- **Text, 4.5:1:** body and headline text, nav and footer links, pitch
  and badge text, the Soon label, footer headings, primary and quiet
  buttons at rest and hovered or focused, status colours, the Home's
  media captions and drawn editor, every Luau colour on `inset` and
  `panel`, node titles on their headers, and the loops' panes and menus.
- **Non-text, 3:1:** the focus ring on app, panel and surface, the badge
  dot, the primary button's edge, the current-page underline, the
  theme and menu icons, the workflow numerals' outline, the drawn
  terrain's lines, node wires, the terrain brush ring and the loops'
  pause button.

Further tests tie each pair to its CSS rule, and check that a page's text
colour classes are all from the tested set. **Adding a new colour pairing
means adding its row to `TEXT_PAIRS` or `NON_TEXT_PAIRS`.**

## Light and dark

- **The choice:** System, Light or Dark, in the `ax-theme` cookie
  (`config/theme.py`). Only those three exact strings are accepted, on
  every read and write; anything else counts as System and is never
  echoed into the page.
- **The cookie:** `SameSite=Lax`, `path=/`, one year
  (`COOKIE_MAX_AGE`), and `Secure` whenever `THEME_COOKIE_SECURE` is on
  (it follows `not DEBUG`, like the session and CSRF cookies). It isn't
  HttpOnly: it's a harmless display preference the page's own script
  writes.
- **First paint:** the server renders `<html data-scheme-choice="…">` and,
  for Light or Dark, `data-scheme`. For System, an inline `<head>` script
  (before the stylesheet) sets `data-scheme` from
  `matchMedia("(prefers-color-scheme: light)")` and follows it live. The
  script also resets any unknown choice to System. Without JavaScript,
  System is dark.
- **No unstyled flash:** Firefox runs deferred and module scripts without
  waiting for stylesheets, and a script that measures the page before the CSS
  arrives makes it paint raw HTML first. The same `<head>` script defines
  `axStyled(fn)`, which runs `fn` once the stylesheet's `onload` (or
  `onerror`) has fired; every script that measures at start-up begins through
  it (`home.js`, `ambient.js`, `docs.js`'s sidebar, the reel's `loops/main.js`).
  A new one must too.
- **The switch:** the nav's `#theme-toggle` (monitor, sun or moon icon)
  steps System → Light → Dark. `shell.js` switches at once and writes the
  cookie with the same attributes (`Secure` on HTTPS). Without
  JavaScript, the form POSTs `choice` (with CSRF) to `marketing:theme`.
  That view rejects unknown values with a 400 and only follows a
  same-site `next`.
- **Dark** is the default (the `@theme static` values; `static` emits every
  token as a variable, used or not, because the loops' canvas reads them). **Light** is
  `html[data-scheme="light"] { … }`: crisp off-whites (user request,
  2026-12-01; the old storm grey read as washed out): the canvas `app`
  `#F8FAFC`, panels and sidebars `#F1F5F9`, pure white only for raised
  things (`surface`, `elevated`: cards, popovers, the current row), slate
  lines and text (`fg` `#1E293B`, `line` `#E2E8F0`), the darker status
  colours and accent, and `--logo-filter: invert(1)` for the white
  wordmark. The DaisyUI greys may carry that faint cool slate (channels
  within 14), never a hue. The editor's drawn viewport stays dark
  ([media.md](media.md#the-engines-viewport)).
  There's no `prefers-color-scheme` media query in the CSS, so Light and
  Dark can override the OS.

## Fonts

Served from `static/fonts/`, never a CDN. Sources, pins and licences:
`static/fonts/SOURCES.md`.

| Use | Family | How |
|---|---|---|
| Body | Axcenity Sans (Text cut) | Default (`font-sans`) |
| Display headlines | Axcenity Sans (Display cut) 800, `-0.02em` | `.display` |
| Page headlines | Axcenity Sans (Display cut) 700, balanced | `.headline` |
| Micro-labels | JetBrains Mono, uppercase | `.micro` |

**Axcenity Sans** is the engine's own typeface (copied in from its
`assets/fonts/axcenity-sans/`; the engine repo is read-only). One variable
`woff2` holds every weight and both optical sizes: `font-optical-sizing:
auto` on `<html>` draws the Text cut at body sizes and the tighter Display
cut from 32 px, so headlines need less negative tracking than before. The
italic is a second file that loads only where italic is used. `base.html`
preloads the upright Axcenity Sans and JetBrains Mono Regular; every face
uses `font-display: block`, so nothing paints in a fallback and then jumps.
The loops draw in it too (`canvas.js` `FONTS`), as the editor does.

## Branding

- `static/brand/` holds `wordmark-white.png`, `mark-white.png` and
  `favicon-32.png`, copied from the engine's `assets/branding/`. The
  identity is black, white and grey only.
- The nav and footer show the wordmark as an `<img class="logo-img">`
  (inverted in light mode). `.mark` and `.word` are CSS-mask versions that
  take `currentColor`, with URLs from `--mark-url` and `--word-url` on
  `<html>`.

## Components

- **Buttons:** DaisyUI `btn`. `btn-primary` is the accent; `btn-quiet` is
  outlined (`line-strong`) with `fg-strong` text. Hover and focus invert
  fully: quiet goes to ink with on-ink text; primary goes to on-ink with
  ink text and an ink edge.
- **Focus:** one ring everywhere: `outline: 2px solid var(--color-ink);
  outline-offset: 2px`. `.btn:focus-visible` restates it over DaisyUI's.
- **1px panels:** `.panel` (panel fill, inset 1px `line`).
  `.grid-bg` is the faint ink dot grid.
- **Badge:** `.badge-pill` with `.badge-dot`. **Soon:** `.soon` with
  `.soon-tag`, both `fg-weak`.

## Motion

- **Easing:** `--ease-expo` (`cubic-bezier(0.16, 1, 0.3, 1)`, the
  `ease-expo` utility) is the only cubic-bezier in the file.
- **Hover gate:** every `:hover` selector starts `html[data-pointer]`.
  `shell.js` sets `data-pointer` only once the pointer has really moved
  (more than 4 px), so nothing flips under a still cursor on page load.
- **Primitives** (ported as reusable classes; Phase 2 uses them):
  - `.spotlight`: a 16 rem pool of ink (9 %, 6 % light) that follows the
    mouse; `shell.js` sets `data-spot`, `--spot-x` and `--spot-y`. Mouse
    only.
  - `.lift`: rises 4 px onto `--lift-shadow` with an ink edge; a 4 px
    `::after` keeps the hover once the element has risen.
  - `.blur-up`: rises out of a 10 px blur, `--stagger` × 40 ms late,
    fill `backwards`.
- **Reduced motion:** a blanket rule turns off every animation, transition
  and smooth scroll. The spotlight is hidden and never lit, and lift
  doesn't move. Every entry animation runs from a `from` state to the
  element's own style, so the content shows at rest. Every `animation:`
  names real keyframes (tested).
