# The Toolbox's pages: shell, templates, styles and scripts

The Toolbox's pages under `/toolbox/…` (its main page, the gallery, at `/toolbox/` itself) keep the standalone Toolbox's editor-style shell
and look, on the Hub's document and theme. Server side (apps, URLs, rules):
[../architecture/toolbox.md](../architecture/toolbox.md). Tests: `tests/toolbox/`.

## Files

| Path | Holds |
|---|---|
| `templates/toolbox/base.html` | The Toolbox's shell: the Hub's site nav, the sidebar (activity bar and side panel) beside the content stage (glow, mark, content, footer, scroll ruler) and status bar. Extends the Hub's `base.html` |
| `templates/toolbox/partials/` | The shell's partials (`icon.html`, `page_header.html`, `empty_state.html`, `loader.html`, `ruler_*.html`, `provider_status.html`, `saved_count.html`, …). Separate from the Hub's `templates/partials/`: the two icon sets differ |
| `catalog/templates/catalog/`, `packs/templates/packs/` | The pages and their HTMX `partials/` |
| `catalog/templatetags/toolbox_shell.py` | `page_icon` (a section's icon), `provider_status_list` and `member_saved_count` (the status bar, run only on Toolbox pages) |
| `catalog/templatetags/catalog_extras.py` | The pages' filters |
| `static/toolbox/js/` | `shell.js`, `motion.js`, `scroll-ruler.js`, `card-actions.js`, `entry-drawer.js`, `entry-files.js`, `bundle-download.js`, `pack-sort.js`, `sound-preview.js`, `password-toggle.js` |
| `styles/toolbox.css` | The Toolbox's styles, imported once by `styles/source.css` |

## The shell on the Hub's document

- `base.html` gives every shell the theme, fonts, stylesheet and the Hub's `shell.js`.
  The Toolbox's shell fills its `html_attrs` (`data-panel-start`), `body_attrs`
  (`hx-boost="true"`), `font_preloads` (empty: the Hub's one variable font has every weight), `full_title`
  ("… · Axcenity Toolbox"), `head` (its pre-paint panel script, htmx, its
  scripts) and `body` blocks.
- **Layout, top to bottom:** the Hub's site nav (`partials/site_nav.html`, the same bar
  as every marketing page: wordmark, Engine, Features, Toolbox, Docs, Community, theme,
  bell, Sign in or Account center, Download), then the Toolbox's sidebar (Discover, Library, Packs,
  Attribution; the page's own panel; Settings at its foot) beside the content, then the
  status bar. There is no second top bar. The nav is in the flow and always solid here
  (`#app #site-nav`); its links come from `content.site_nav()` through the
  `site_nav_context` tag, and its Toolbox link is current on every `catalog` and `packs`
  page (`Link.section` takes a tuple). Both bars stay in place on the main page too; its
  cover fills the window beneath the nav (`--cover-offset: 5.5rem`). Signing out is in
  Account settings (the Hub's app shell). The sidebar has no Account row: the account is the
  site nav's (Sign in, or Account center at the top right).
- **Navigation is boosted:** links and forms swap `<body>`, so the document and scripts
  stay loaded. `toolbox/js/shell.js` loads a page in full when its versioned assets
  differ. The site nav (`hx-boost="false"` on its wrapper) loads the Hub's pages whole.
- **The theme switch** is the site nav's: it posts to `marketing:theme` with `next`
  without JavaScript, and the Hub's `shell.js` steps it; the Toolbox's `shell.js` only handles the
  Settings page's Appearance chips and re-syncs both after a swap, so a click never steps
  twice.
- **The CSRF header** sits on `#app` (`hx-headers`), so it always comes from the newest page.
- **Settings** (`/toolbox/settings/`): Appearance (System, Light, Dark) and the download
  defaults, one form per group of chips, each posting on change; the side panel links to
  the Hub's Account settings.

## Styles

- `toolbox.css` holds only Toolbox selectors. The Hub's `source.css` owns the palette,
  both schemes' shared tokens, fonts, buttons (the primary is the Hub's accent), the logo
  primitives (`.display`, `.headline`, `.micro`, `.mark`, `.word`) and the theme switch's
  icons; `toolbox.css` redefines none of them.
- Rules that would reach Hub pages are scoped to the shell: `#app .input`,
  `#app .textarea`, `#app .grid-bg` (the finer 20 px dots), `#app #content`'s view-transition
  name. `[data-surface]` only matches the Toolbox's `<main>`.
- **Colour:** the chrome is monochrome. The four asset types (`--color-texture`, `-hdri`,
  `-model`, `-sound`, in `toolbox.css`'s `@theme`, with on-light values under
  `html[data-scheme="light"]`) mean type and nothing else. Each page's glow
  (`data-drop` on `#content`, from `active_nav`) is the only other colour; the glow is
  the Hub's, shared by every page (`styles/ambient.css`,
  [theme.md](theme.md#the-ambient-glow)). `toolbox.css` keeps only its stage
  (`.content-stage`) and the showcase surface's stronger glow.
- Hover styles wait for `html[data-pointer]` (the Hub's hover gate) except the Toolbox's
  own orbit and card hovers, as in the standalone Toolbox.

## Scripts

All load once in the shell's `head`, deferred and versioned (`versioned_static`), and
listen on the document so boosted swaps keep working. `scroll-ruler.js` also serves the Hub's
own pages, where the window scrolls instead of `#content`
([ruler-and-mark.md](ruler-and-mark.md)). The Hub's app shell reuses the sidebar's classes and
its `ax-panel` choice ([app-shell.md](app-shell.md)). `motion.js` marks
`html[data-busy]` while htmx works (the status bar's mark is the loader) and
`html[data-swap="fragment"]` for in-place swaps. Under reduced motion nothing moves.
