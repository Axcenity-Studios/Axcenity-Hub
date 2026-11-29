# The moderation pages

Read this before changing `templates/moderation/`, the shell's standing banner, the Moderate
links or the `.mod-*` classes. The rules behind them:
[../architecture/moderation.md](../architecture/moderation.md). The pages sit in the app
shell; moderators get a **Moderation** rail section (Queue, with the queue's length, and
Log). A member's own standing belongs to no rail item.

| Template | Page or part |
|---|---|
| `moderation/queue.html` | `/moderation/`: a row per waiting item (its title is the link to review it; kind, state, author, the post a comment is on, the report count, each reason with ×n, how long it's waited), 20 a page (`partials/pager.html`, `?page=`); "Nothing to review" (`data-empty`) |
| `moderation/content.html` | `/moderation/<kind>/<pk>/`: the content whatever its state (a showcase's card image), its author linking to their page, "Open the post's page" while visible; **Reports** (each Waiting or Reviewed, reason, reporter, details); **Act on this post** (radios of the actions open to it, a reason); **Warn the author** (not for an admin's content or your own); **History** |
| `moderation/member.html` | `/moderation/members/<username>/`: standing (restricted until …, warnings), then Warn, Restrict (For: 1 day, 7 days, 30 days, until lifted) and, while restricted, Lift; for yourself or an admin a notice instead of the forms; **History** |
| `moderation/log.html`, `partials/log.html` | `/moderation/log/`: the shared list controls (search, Action, Sort by), the live region `#mod-log-status`, and the list's part `#mod-log` ([lists.md](lists.md)) |
| `moderation/partials/history.html` | Log entries: kind tag, "mo hid the post “…”" (and a restriction's end), the time, the reason, links to review the content and to the member while they exist, "(since deleted)" otherwise |
| `moderation/standing.html` | `/moderation/standing/`: "In good standing", or Restricted with the message and Why; History in the member's words ("A moderator hid your post “…”"), never the moderator's name or a dismissal |

Copy lives in `moderation/strings.py`; the pages get it as `text`.

- **Actions** are plain forms that post and come back to the page with a message ("Hid the
  post.", "Restricted spammer until 6 December 2026, 14:05."). An invalid or refused one
  renders the page again (200) with the error on its form, `aria-invalid` on the field, and
  the reason as typed. Lift's form also shows when it carries an error.
- **The banner** (`templates/app/shell.html`, `{% standing_notice as standing_banner %}`):
  `.app-notice.mod-notice` with `data-standing-notice="restricted"` or `"warned"`, the
  message and "See your standing"; not on the standing page itself.
- **Moderate links**: `{% moderate_url content as moderate_link %}` on a post
  (`forums/partials/post.html`), each comment (`forums/partials/comment.html`) and a showcase
  (`showcases/detail.html`), for moderators only (`data-moderate-link`).
- Everything is plain text: titles, bodies, reasons and report details are escaped, line
  breaks kept.

## The `.mod-*` classes

Inside the forum's rows and panels and the reports' handling panels (`.rp-manage`);
monochrome tokens only, the accent never used.

- `.mod-reason` (a report's reason, an outlined pill), `.mod-line` (a log entry's sentence),
  `.mod-image` (a showcase's card on the review page, never past its own width),
  `.mod-member-head` (photo beside name), `.mod-notice` (the banner: icon and text in a row),
  `.app-rail-count` (the rail's queue number).
- Icons: `shield` (Queue, the banner, Moderate), `history` (Log, History).

## Tests

`tests/test_moderation.py` (pages, messages, errors, the banner, the rail, Moderate links,
escaping). `tests/test_moderation_browser.py` (`browser`): a moderator opens the queue,
reviews a post, sees the form's errors, hides it, restricts its author from their page; the
author lands on their standing and sees the banner; at 360 and 1280 px, dark and light, no
sideways scroll; screenshots in `screenshots/moderation/`.
