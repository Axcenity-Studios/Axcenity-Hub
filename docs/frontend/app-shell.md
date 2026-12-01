# The app shell and the entrance

Read this before changing signed-in pages, the sign-in pages or allauth's templates.
The security rules behind them: [../architecture/accounts.md](../architecture/accounts.md).

## Two layouts beside the marketing shell

Both extend `templates/base.html` (theme, fonts, stylesheet, `shell.js`). The app shell also
loads htmx 2 (`{% htmx_script %}`); its pages add scripts in the `app_head` block
([forums.md](forums.md#htmx)).

| Template | For | Holds |
|---|---|---|
| `app/shell.html` | Community and the Account Center: public projects, forums, showcases, guides; Account settings, your projects, reports, notifications, moderation | The site nav (`partials/site_nav.html` in `.app-site-nav`: sticky and solid, as in the Toolbox), `.app-frame` with the area's collapsible sidebar (`#app-rail`) and `<main class="app-main">` (the glow, the faint mark, the scroll ruler: [ruler-and-mark.md](ruler-and-mark.md)), which holds one centred `.app-column` (60rem) |
| `app/entrance.html` | Sign in, sign up, reset, the two-factor step, re-authentication | A slim `.app-bar` (wordmark, theme switch), not the site nav, and one `.entrance-panel` on the grid backdrop |

## Two areas

Every app-shell page is in one of two areas; the site nav marks its link current (a `Link`'s
`area`, matched against `nav_area`), and the rail shows that area's items only.

| Area | Site nav link | Pages | Rail |
|---|---|---|---|
| **Community** (public) | Community | `forums:*`, `showcases:*`, `guides:*`, `projects:explore`, a project's public page, and the writing beside them (`projects:review`, `projects:review_delete`, `reports:create`) | Community: Projects (the directory), Forums, Showcases, Guides |
| **Account Center** (members) | Account center (signed in only; Sign in otherwise) | Everything else: Account settings, your projects and their team pages, reports, notifications, moderation | Workspace (Your projects, Reports); Moderation (moderators); Account (Account settings, Connected accounts, API tokens, Notifications), then **Sign out** |

`app_shell.area_of(view_name)` decides from `strings.COMMUNITY_NAMESPACES` and
`strings.COMMUNITY_VIEWS`; a view can say so itself with `app_area` in its context, as
`projects.views.public_context` does (`projects:detail` renders the team's page or the public
one). `{% app_area %}` gives the page's area to the template.

- **Sidebar** (`<aside id="app-rail" class="app-rail">`): the Toolbox's, collapsible
  (user request, 2026-12-01). It reuses toolbox.css's classes (`.act`, `.act-row`,
  `.act-icon`, `.act-label`, `.tip`, `.sidebar-title`, `.panel-toggle`, `.when-open`,
  `.side-watermark`): open, 16rem, each icon beside its label under its section's heading;
  collapsed, the 3.5rem icon strip, each icon naming itself in a tooltip. The top row holds the
  toggle (`#rail-toggle`, `aria-expanded`, its tooltip from `data-collapse`/`data-expand`) and
  the area's title (`strings.RAIL_TITLES`); Community's one section has no heading of its own.
  The state is `html[data-panel]`, set before first paint by the shell's head script from
  `localStorage` `ax-panel` (shared with the Toolbox: collapsing one collapses both), else open
  (collapsed below 768 px); `static/js/shell.js` toggles and saves it, and turns the slide on
  only after the first frame. Without JavaScript a phone gets the strip. The window scrolls, so
  the sidebar sticks under the site nav, as tall as the window. In its bottom right corner the current item's
  icon is a watermark (`{% rail_watermark rail %}`): bled off the corner, a ~1.25 px hairline at
  5 % ink (6 % light), dissolving toward its top left through a radial mask (user request,
  2026-12-01). Sections come from `{% app_rail %}`
  (`accounts/templatetags/app_shell.py`) for the page's area (above): Community's one
  section, or the Account Center's **Workspace**, **Moderation** (Queue with the queue's
  length, Log) for moderators only, and **Account** for a signed-in member, then,
  at its foot, **Sign out**, a POST form with its CSRF token (never a link). `page_key` names a
  view's page from its name (`strings.PAGES`; every `mfa_*` page is two_factor; every page of
  a namespace in `strings.RAIL_NAMESPACES`, such as `projects:*`, `forums:*`, `showcases:*`, `guides:*` or `reports:*`, is its item; `reports:create`,
  reporting content, belongs to none); `rail_key`
  makes every account tab the Account settings item, except those in `strings.RAIL_OWN_TABS`
  (Connected accounts, API tokens), and in Community makes a project's page the directory's.
- **Bell** (`.app-bell`): in the site nav for a signed-in member, on every page, before the
  theme switch; to `/notifications/`, with the unread count ([moderation.md](moderation.md)).
- **Standing banner**: below the messages, a restricted or recently warned member sees
  `.mod-notice` linking to their standing ([moderation.md](moderation.md)).
- **Column** (`.app-column`): every page, the messages included, sits in one column centred
  in the space beside the rail. allauth's pages put their parts straight in it; their forms,
  panels and text keep a 46rem measure.
- **Template context:** the shell sets `copy` (accounts' strings) for the whole page, so a
  page with its own copy passes it under another name (the project pages use `text`).
- **`{% member as me %}`**: the signed-in member for the shell (name, username, email, photo
  URL or initial, bio, "Member since", email verified, two-factor on, GitHub `linked`,
  `attention` or `""`), worked out once per request. It never writes and never asks GitHub
  (GitHub's state is the stored `needs_reconnect`). `partials/avatar.html` draws a photo or
  the initial on a tile (`.app-avatar`, round, `--avatar` is its size).

## Account settings

Profile, Email, Password, Two-factor, Connected accounts and API tokens are tabs of one page.
`accounts/base.html` fills the shell's `before_content` block with the header (`.ac-head`):
the photo, name, handle and "Member since", the three states (`.ac-status`, each a link to
its tab; "on" is a filled dot, never a colour), and the tabs (`.ac-tabs`, from
`strings.ACCOUNT_TABS` through `{% account_tabs %}`; on a phone they scroll in their own
strip and the states become rows). The Hub's pages extend it; allauth's reach it through
`allauth/layouts/manage.html`.

| Tab | Template | Holds |
|---|---|---|
| Profile | `accounts/profile.html` | The form (photo, display name, bio; multipart) beside a preview as others see it, with username and join date |
| Email | `accounts/email.html` | The address, its state and use, resend; "What we send" (`strings.EMAIL_SENDS`) |
| Password | `account/password_change.html` (allauth's, overridden) | The form beside "A good password" (the validators in words) |
| Two-factor | `mfa/index.html` (allauth's, overridden) | The authenticator app and recovery codes as numbered steps (`.pj-step`), each with its state tag and actions; allauth's activate, deactivate and codes pages keep its own templates |
| Connected accounts | `accounts/connections.html` | The GitHub panel (`data-github-state`), then "What linking does" (`strings.GITHUB_WHAT`) |
| API tokens | `accounts/tokens.html` | The member's tokens (`.pj-table.ac-tokens`, rows centred on one line: name, first characters, dates, Rotate and Revoke), the New token form, and a `curl` example (`.ac-code`). A new or rotated key is shown once on `accounts/token_created.html` (`.ac-key`: its label above it, the key from the left edge, a copy button from `js/projects.js`; a notice before "I've copied it"); `accounts/token_rotate.html` confirms a rotation with its warning |

The bodies reuse the projects' parts (`.pj-panel`, `.pj-bar`, `.pj-facts`, `.pj-steps`,
`.pj-tag`). `{% fill copy.X key=value %}` fills copy with `{placeholders}`. Photos are
validated and remade by `accounts/avatars.py` ([../architecture/accounts.md](../architecture/accounts.md)).
- **Messages**: `partials/messages.html`, a polite live region, in both layouts.
- Copy lives in `accounts/strings.py`; templates read it with `{% account_copy as copy %}`.

## allauth's pages

allauth renders through layouts and "elements"; the Hub overrides them all in
`templates/allauth/`:

- `layouts/entrance.html` → `app/entrance.html`; `layouts/manage.html` →
  `app/shell.html`; `layouts/base.html` → the entrance.
- `elements/*.html`: headings (`.app-title`, `.app-heading`), paragraphs, panels
  (`.app-panel`), tables, alerts, badges, forms (`.app-form` with `.app-actions`) and
  buttons. A button is `btn-primary` when allauth tags it `prominent` (or `primary`
  without `outline`), or when it's an untagged submit; otherwise `btn-quiet`.
- `elements/fields.html` and the Hub's own forms use `partials/form_fields.html` (each field
  through `partials/form_field.html`, which a page can include for one field): form
  errors (`.app-form-errors`), each field with its label, errors and help, checkboxes
  inline, the **honeypot** (`website`) inside `.app-honeypot` (off-screen, `aria-hidden`,
  `tabindex=-1`), and the **Turnstile** widget when the form's `turnstile_site_key` is
  set. Cloudflare's `api.js` is the one script loaded from another site: Cloudflare
  requires it, so it can't be vendored. It's absent unless Turnstile is configured.
- `socialaccount/`: a cancelled or failed GitHub link (`login_cancelled.html`,
  `authentication_error.html`) and allauth's link messages (`messages/*.txt`), in the
  Hub's words: GitHub is linked, never signed in with. Copy in `accounts/strings.py`.
- Connected accounts (`accounts/connections.html`) marks its panel with
  `data-github-state` (`ok`, `needs_reconnect`, `unavailable` or `none`).
- The TOTP QR code (`.app-qr`) carries its own white paper (`accounts.adapter.MFAAdapter`),
  so it scans in either scheme without a fixed colour in the chrome.

## Classes

| Class | What |
|---|---|
| `.app-column`, `.app-page`, `.app-page-head`, `.app-title`, `.app-lede` | The centred column, a page and its header |
| `.app-site-nav`, `.app-frame`, `.app-rail*` | The sticky site nav's wrapper, the frame, the rail (and its Sign out button) |
| `.app-avatar`, `.app-avatar-initial` | A photo or initial |
| `.ac-head`, `.ac-id`, `.ac-status`, `.ac-stat`, `.ac-tabs`, `.ac-tab` | Account settings' header and tabs |
| `.ac-split`, `.ac-body`, `.ac-photo`, `.ac-preview`, `.ac-facts`, `.ac-points` | The tabs' bodies: a panel and its aside, the photo row, the preview, facts, points with icon tiles |
| `.app-panel`, `.app-heading`, `.app-rows`, `.app-list` | 1px panels and their content |
| `.app-field`, `.app-field-check`, `.app-help`, `.app-field-errors` | Fields on `inset`, ring `line-strong`, focus ring ink |
| `.app-badge`, `.app-mono`, `.app-link`, `.app-notice`, `.app-message` | Small parts |

Everything is monochrome: errors are `fg-strong` with an ink ring and a "!" marker,
never a colour. Every `:hover` is behind the hover gate. The nav's Sign in links to
`account_login`; signed in, it reads **Account center** (Account settings).

## Tests

`test_accounts.py` (the rail, the tabs and their current items, the header's states, the
sign-out form; entrance layout), `test_accounts_photos.py` (the photo), `test_projects.py`
(project pages in the shell, Projects current), `test_accounts_browser.py` (sign in through
the form, rail, menu and every tab at 360 and 1280 px, dark and light, centred, no sideways
scroll, a photo uploaded; screenshots in `screenshots/accounts/`).
