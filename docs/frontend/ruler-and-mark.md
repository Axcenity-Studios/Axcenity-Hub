# The scroll ruler and the faint mark on the Hub's pages

Read this before changing the scroll ruler or the faint Axcenity mark behind a page outside the
Toolbox. Both are the Toolbox's ([toolbox-app.md](toolbox-app.md)); the Hub's app shell, its
marketing pages and the docs show them too (user request, 2026-12-01). The app shell's
collapsible sidebar is in [app-shell.md](app-shell.md).

## The faint mark

`<div class="hero-atmosphere"><i class="mark hero-mark"></i></div>`, toolbox.css's layer:
Axcenity's mark, large and faint, at the top right of the page, drawing itself in on load.

- **Where:** first in the `.ambient-host` after the glow: the marketing shell's wrapper
  (`templates/marketing/shell.html`, so Home, Download, Credits and the docs) and the app
  shell's `<main>` (`data-surface="work"`: the Toolbox's smaller one).
- **Stacking:** `.ambient-host > .hero-atmosphere { z-index: -1 }`, above the glow and below
  the content, whose panels cover it as the Toolbox's do. On Home it starts below the hero's
  film, which fills the window (`top: 100svh`).
- Monochrome (`--color-ink` at a few per cent); decoration only, `aria-hidden`.

## The scroll ruler

`{% scroll_ruler %}` (`marketing/templatetags/shell_tags.py`) renders
`templates/partials/scroll_ruler.html`: the Toolbox's section index and scale
(`toolbox/partials/ruler_entry.html`, `ruler_scale.html`), fixed down the right edge.
`static/toolbox/js/scroll-ruler.js` places the entries, fills the scale as the page scrolls,
marks the section in view and jumps smoothly; each entry is a plain `#anchor`, so it works
without JavaScript.

- **What scrolls:** the Toolbox's `#content` scrolls by itself; on the Hub's pages the window
  does. The script reads whichever one scrolls (`view()`), so one script serves both.
- **Entries:** a view may give `ruler_sections`, (id, label) pairs; otherwise Top and End
  (`content.RULER`). Home lists its sections (`content.HOME_RULER`); a docs page lists Top,
  its article's `h2` headings and End (`documentation.views.ruler_sections`); the app shell
  has Top (`#page-top`, the column) and End (`#page-end`, an empty marker at its foot).
  `scroll-ruler` is one of the docs' reserved ids (`documentation.library.PAGE_IDS`).
- **When it shows:** the app shell's from 80rem (`hidden xl:flex`), where `.app-main` keeps a
  6rem gutter for it on the right, as the Toolbox's `.content-gutter` does. The marketing
  pages' content is a 1400px column, so theirs shows from 99rem
  (`.scroll-ruler-wide`), once the window leaves room beside it.
- The script loads in the app shell's `head` and at the end of the marketing shell's body
  (marketing pages fill `head` themselves).

## Tests

`tests/test_hub_chrome.py` (the mark, the ruler on each kind of page, every entry's target
present, Home's and a docs page's own entries, when each shows) and
`tests/test_hub_chrome_browser.py` (`browser`: the ruler following the window and jumping, on
the app shell at 1440px and Home at 1600px, and absent at 1440px on Home). The Toolbox's own:
`tests/toolbox/`.
