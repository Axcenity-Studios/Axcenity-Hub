# Guides

Read this before touching `guides/`: guides, who may write and change them, the Official
mark and its permission, the three-a-day limit, and the Markdown boundary. The pages:
[../frontend/guides.md](../frontend/guides.md). The list's search, filters and pages:
[lists.md](lists.md#the-guide-list-guideslistingpy). Reporting and the moderation states:
[reports.md](reports.md).

| Module | Does |
|---|---|
| `models.py` | `Topic` (the fixed list: getting-started, building, scripting, blocks, rendering, terrain, animation, assets, publishing); `Guide` (author, title ≤ 120, `slug`, summary ≤ 200, `topic`, Markdown `body` ≤ 20,000, `official`, `created`, `edited_at`, `state`), newest first; its `Meta` declares the `guides.publish_official` permission. Querysets: `authored_by(user)`, `visible_to(user)`, `published()`. `rendered_body()` |
| `markdown.py` | `render(text)`, the boundary below; `safe_href(href)` |
| `services.py` | `create_guide`, `edit_guide`, `delete_guide`, `may_mark_official`, `limit_message`, `slug_candidates`: the rules below, whichever way a write arrives |
| `listing.py` | `GUIDES`: search, the kind and topic filters, three sorts, 20 a page |
| `forms.py` | `GuideForm`: the `official` box only for `may_mark_official`; a summary on one line |
| `views.py` | Thin views; `AuthorGuideMixin` (the 404s); reuses the forum's `HtmxAwareMixin`, `person`, `count_words`, `mark_invalid` |
| `management/commands/seed_guide_demo.py` | 24 backdated community guides by the team demo's members (development only, idempotent; no official ones) |
| `admin.py` | Read-only: looking up guides. Acting on them is moderation's ([moderation.md](moderation.md)) |
| `strings.py` | Every word on the pages, as data |

## Who may do what

| Action | Who | Everyone else |
|---|---|---|
| Browse the list and open a guide | Anyone, signed in or not | Hidden and removed guides: **404** (staff see them) |
| Write (`guides:create`) | A verified, unrestricted member, three a day | Signed out: sign in. Unverified: `accounts:verify_email`. Restricted: their standing |
| Mark official, writing or editing | Holders of `guides.publish_official` (superusers hold every permission) | The box isn't on their form; the service raises `PermissionDenied`. Being staff isn't enough |
| Edit (`guides:edit`) | The guide's author, verified and unrestricted | **404** |
| Delete (`guides:delete`) | The guide's author, verified or not | **404** |
| Report (`reports:create`, kind `guide`) | A verified member, someone else's published guide | **404** ([reports.md](reports.md)) |

- **One lookup decides ownership:** the edit and delete views find the guide only through
  `visible_to(user).authored_by(user)` (`AuthorGuideMixin`), before sign-in or verification
  run, so another member, staff who aren't the author (even holders of the permission) and a
  signed-out visitor all get the same 404 as for a slug that doesn't exist. The services check
  again (`PermissionDenied`).
- **Official stays trustworthy:** `official` is set only by the services. An edit by someone
  without the permission (an author who has lost it) saves the guide as a community guide, so
  the current words of every official guide were saved by a holder. A forged `official` field
  from anyone else is ignored (their form has no such field). Grant the permission in the
  admin, to a member or a group (Users → user permissions: "Can publish official guides").
- **The gate:** `create_guide` and `edit_guide` call `ensure_can_contribute`; their views mix
  in `VerifiedEmailRequiredMixin`. Deleting your own guide is never gated.
- A member's guides are deleted with their account; a guide's reports go with it.

## The three-a-day limit

`GUIDE_LIMIT` (3) within `GUIDE_WINDOW` (24 hours, rolling): the member's guides, hidden and
removed ones too (deleted ones don't exist), staff's too. `create_guide` runs it like every
windowed limit ([forums.md](forums.md#the-posting-limits)): one transaction, `lock_member`,
`next_allowed`, then the insert. The refusal is `LimitReached` ("You can publish 3 guides a
day. You can publish again in 3 hours, 12 minutes."); `limit_message` lets the write page say
so first. `now=` is for tests.

## The Markdown boundary (`markdown.py`)

A guide's body is members' text that becomes part of the page, so `render` is a security
boundary. It reuses the docs' choices ([../frontend/documentation.md](../frontend/documentation.md))
with stricter links and no images:

- markdown-it-py: CommonMark, tables and strikethrough, **raw HTML off** (any `<tag>` is
  text; a raw-HTML token, should one appear, is escaped).
- **Links:** markdown-it's own check is off, so every link (inline, reference, autolink)
  reaches `safe_href`, judged on the address as markdown-it normalised it (entities decoded,
  spaces and controls percent-encoded). Kept: `http://` or `https://` with a host, `mailto:`,
  and the Hub's own paths (`/…`, never `//host`, `/\host` or their encoded forms). Anything
  else (`javascript:` in any disguise, `data:`, `vbscript:`, `file:`, relative and `#`
  links) renders as its words. A kept link carries only `href` (a title is dropped); one
  leaving the Hub gets `rel="nofollow noopener ugc"`.
- **Images:** never shown; each reads as "[Image: its description]".
- **Headings** move down a level (`#` is an `<h2>`, `######` stays `<h6>`): the title is the
  page's only `<h1>`.
- **Code:** fences go through the docs' `highlight()`: `luau` and `lua` in the editor's
  colours, anything else escaped. A fence's language is repeated into `data-language` only
  when it's a plain word.
- The HTML is made when the guide is shown, never stored, so a change here covers every guide.

## Slugs

`/guides/<slug>/` comes from the title when it's published (`slugify`, cut to fit, `guide`
when nothing is left) and stays when the title changes. A taken one is numbered (`decals-2`,
up to `SLUG_ATTEMPTS`), then given a random suffix; `new` is reserved for the write page. The
unique index decides between simultaneous ones.

## Tests

`tests/test_guides_markdown.py` (the boundary, test-first; what a guide may use),
`tests/test_guides.py` (who may write what, test-first; the pages, the gate, slugs,
moderation, reporting, the admin), `tests/test_guides_list.py`,
`tests/test_guides_browser.py` (`browser`). See [../TESTING.md](../TESTING.md).
