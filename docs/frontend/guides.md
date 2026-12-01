# The guide pages

Read this before changing `templates/guides/` or the `.gd-*` classes. The rules behind the
pages: [../architecture/guides.md](../architecture/guides.md). The list's controls and pager
are the shared ones ([lists.md](lists.md)); HTMX follows the forum's pattern
([forums.md](forums.md#htmx)). The pages sit in the app shell's Community area under the
rail's **Guides** item; the footer's Community column links here.

| Template | Page or part |
|---|---|
| `guides/list.html` | `/guides/`: Write a guide (signed in) or Sign in to write, the controls (search, Kind, Topic, Sort by), the live region `#guide-list-status`, the list's part |
| `guides/partials/guide_list.html` | `#guide-list`: the heading (`h2#guides-title`) and count, a row per guide (title link, its badge, topic, author, date, summary; the state tag for staff), the pager; or "No guides yet" (`data-empty`); or "No guides match" with Clear (`data-no-match`) |
| `guides/partials/badge.html` | The kind: **Official** (ink, Axcenity's mark, "Written by Axcenity" for screen readers and as its title) or **Community** (an outline, "Written by a member") |
| `guides/detail.html` | `/guides/<slug>/`: All guides; the bar (topic, badge, "Your guide", the state for staff); title (the page's only `h1`), summary, author, dates; the body (`data-guide-body`); Edit and Delete for its author, Report (or "Reported") for other members, Moderate for moderators |
| `guides/form.html` | Writing and editing: title, summary, topic, body (a monospace textarea), and Official guide only for holders of the permission; at the limit, its message above the form (`data-limit`) |
| `guides/confirm_delete.html` | Deleting, after the question |

Copy lives in `guides/strings.py`; the pages get it as `text`.

- **In place:** the list only (as every list). Writing, editing and deleting are full pages;
  an HTMX redirect becomes `HX-Redirect`. Without JavaScript the list's form is a plain GET.
- `forums.js` loads on the list: an error answer loads in full.
- **The body** is `guides.markdown.render`'s HTML in the docs' prose: `.doc-prose`,
  `.doc-code` (Luau in the editor's colours), `.doc-table` (scrolls sideways in its own box).
  It's the one `|safe` on these pages; everything else members write is escaped.
- The moderator's review page shows a guide's summary and rendered body
  (`moderation/content.html`, [moderation.md](moderation.md)).

## The `.gd-*` classes

Inside the projects' panels and the forum's rows and meta (`.pj-panel`, `.pj-bar`,
`.fm-rows`, `.fm-meta`, `.fm-post-body`); monochrome tokens only, the accent never used.

- `.gd-badge` (mono, upper case, a 1px outline), `.gd-badge-official` (ink, as a finished
  tag), `.gd-badge-mark` (Axcenity's mark as a `.mark` mask: it takes the badge's text colour
  in both themes).
- `.gd-topic`, `.gd-summary`.
- `.gd-prose` (the body's grid cell: `min-width: 0`, so a long Luau line or a wide table
  scrolls inside its box instead of widening the panel).
- `.gd-body-field` (the form's Markdown textarea: monospace, taller).
- Icons: `guide` (the rail, the list's heading, the page's bar), `user` (Community).

## Tests

`tests/test_guides.py` and `tests/test_guides_list.py` (markup, the badges, escaping, the
HTMX part, `Vary`). `tests/test_guides_browser.py` (`browser`): the list and an official
guide's page at 360 and 1280 px, dark and light (no sideways scroll, nothing past a panel), a
topic chosen in place, writing a community and an official guide through the form (a
`<script>` in the body stays text), and the list without JavaScript; screenshots in
`screenshots/guides/`.
