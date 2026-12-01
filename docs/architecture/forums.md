# Forums

Read this before touching `forums/`: posts, their comments and ratings, who may change them,
the posting limits, and the services every write goes through. The pages and their HTMX:
[../frontend/forums.md](../frontend/forums.md). Reporting and the moderation states:
[reports.md](reports.md).

| Module | Does |
|---|---|
| `models.py` | `ForumPost` (author, title ≤ 120, plain-text body ≤ 10,000, `created`, `edited_at`, `state`), newest first; `Comment` (post, author, body ≤ 2,000, `created`, `state`), oldest first; `Rating` (post, user, score 1–5; one per member per post and the score's range are database constraints). Querysets: `authored_by(user)`, `visible_to(user)` and `published()` (from `reports.moderation`), and `ForumPost…with_stats(user)` (`comment_count`, `rating_count`, `rating_average`); `Attachment` (post, kind `image` or `file`, the cleaned `name`, `file` and `thumb` in private storage, `size`), oldest first |
| `attachments.py` | Photos and text files on posts: `prepare` (the checks below), `clean_name`, `text_language`, `PER_POST`, `FILE_MAX_BYTES`, `TEXT_EXTENSIONS` |
| `signals.py` | A deleted attachment (with its post or account) deletes its files |
| `services.py` | `create_post` and `edit_post` (with `attachments` and, editing, `remove`), `delete_post`, `add_comment`, `delete_comment`, `rate_post`, `clear_rating`: the rules below, whichever way a write arrives |
| `listing.py` | `POSTS`: the list's search fields, sorts and filters ([lists.md](lists.md#the-forums-list-forumslistingpy)) |
| `forms.py` | `PostForm` (with `AttachmentsField`, and Remove boxes when editing a post that has attachments), `CommentForm`: trimmed, blank refused, lengths in plain words (`strings.py`) |
| `views.py` | Thin views; `PostListView` (`config.listing.ListingMixin`), `AuthorPostMixin` and `AuthorCommentMixin` (the 404s), `PostedPostMixin` (only a published post takes comments and ratings), `HtmxAwareMixin` (redirects and `Vary`) |
| `management/commands/seed_forum_demo.py` | 45 backdated demo posts with comments and ratings, for trying the list (development only, idempotent) |
| `admin.py` | Read-only: looking up posts and comments, with their state. Changing others' content, or its state, is moderation's ([moderation.md](moderation.md)) |
| `strings.py` | Every word on the pages, as data |

## Who may do what

| Action | Who | Everyone else |
|---|---|---|
| Read the list and a post | Anyone, signed in or not | — |
| Publish (`forums:create`) | A verified member | Signed out: sign in. Unverified: `accounts:verify_email` |
| Edit (`forums:edit`) | The post's author, verified | **404** |
| Delete (`forums:delete`) | The post's author, verified or not | **404** |
| Comment (`forums:comment_create`) | A verified member, on a published post | Signed out: sign in. Unverified: verify. A hidden post: **404** |
| Delete a comment (`forums:comment_delete`) | The comment's author, verified or not | **404** |
| Rate (`forums:rate`) | A verified member who didn't write the post, on a published post | The author: "You can't rate your own post." A hidden post: **404** |
| Report (`reports:create`) | A verified member, someone else's published post or comment | **404** ([reports.md](reports.md)) |

- **One lookup decides ownership:** the edit and delete views find the post only through
  `ForumPost.objects.authored_by(request.user)` (`AuthorPostMixin`), which is empty for a
  signed-out visitor. Another member, a staff member or superuser who isn't the author, and a
  signed-out visitor all get the same 404 as for a post that doesn't exist, never a 403 and
  never a sign-in redirect, so the URL reveals nothing. The lookup runs before sign-in or
  verification checks.
- **The services check again:** `edit_post` and `delete_post` raise `PermissionDenied` for
  anyone but the author (the views never reach them for anyone else).
- **The verification gate** ([accounts.md](accounts.md)): `create_post` and `edit_post` call
  `ensure_can_contribute`; their views mix in `VerifiedEmailRequiredMixin`. Deleting your own
  post is never gated.
- `edit_post` sets `edited_at`; the pages show "Edited".
- A member's posts, comments and ratings are deleted with their account
  (`on_delete=CASCADE`); a post's comments, ratings and reports go with it.
- Bodies are plain text: escaped, with line breaks kept (`linebreaks`). No Markdown, no HTML.
  A `TextField`'s `max_length` binds only forms, so each body also has a
  `MaxLengthValidator`, and the services' `full_clean` refuses an over-long one.

## Hidden and removed content

Posts and comments have a moderation `state` ([reports.md](reports.md#moderation-states)).
Every read goes through `visible_to(request.user)`: the list (its search, filters and
counts only narrow that), a post's page, its
comments, the comment URL, and the author-only lookups (so an author's own hidden post is a
404 to them as well). Every interaction goes through `published()`: commenting, rating and
reporting need visible content under a visible post, for staff too. A post's ratings are
shown only with the post. No view has a rule of its own.

## Ratings

1 to 5 stars, one per member per post: rating again changes it (`update_or_create`, which
on a race to create reads the winner's row back), and Clear deletes it. The post's author
can't rate it (`RatingRefused`). The pages show the average to one decimal place ("4.0 out
of 5") and the count. The view takes only the strings `"1"` to `"5"` (not `"٣"`, which
`isdigit` accepts) and `"clear"`.

## The posting limits

| Limit | Constant | Counts |
|---|---|---|
| 5 posts in 24 hours | `POST_LIMIT`, `POST_WINDOW` | The member's posts, hidden and removed ones too (deleted ones don't exist) |
| 5 comments in a minute | `COMMENT_LIMIT`, `COMMENT_WINDOW` | The member's comments, likewise |

Rolling windows, not calendar days: a row exactly one window old no longer counts. Each
creation runs in one transaction: `lock_member`, `next_allowed` (the time the window frees a
place, or None), then insert, so simultaneous requests can't slip a sixth past
([projects.md](projects.md#the-five-project-limit-concurrency-safe)). The refusal is
`LimitReached` with the wait in words ("You can comment again in 42 seconds."); the new-post
page and the comment form show it as a form error and keep the draft. The services take
`now=` for tests.

## Attachments

A post may carry photos and text files (user request, 2026-12-01): at most `PER_POST` (4),
together.

| Rule | Where |
|---|---|
| **Photos**: judged by their bytes (PNG, JPEG or WebP, whatever the name), then the bug reports' checks and remaking: ≤ 5 MB, 32 to 8,000 px a side, at most 10:1, stored as the Hub's own WebPs (a display copy ≤ 2,400 px and a thumbnail ≤ 480 px), upright, no metadata | `attachments.prepare` → `reports.photos.check`, `process` |
| **Files**: a name ending `.md`, `.markdown`, `.luau`, `.lua` or `.txt`; ≤ 256 KB; UTF-8 with no NUL; not empty. Stored as sent, under a random `.txt` name (never the member's) | `attachments.prepare` |
| Every refusal names the file; nothing is written for a refused post (a form error, the daily limit) | `AttachmentsField`, `services.create_post` |
| Names are shown, never used as paths: the last part of either kind of path, control and format characters dropped, ≤ 100 characters keeping the extension | `attachments.clean_name` |
| Four at most: on writing (the form, then the service); on editing, the post's own minus those ticked Remove plus the new, counted under the post's row lock. Removing another post's attachment is ignored | `services._check_count`, `edit_post` |
| Saved in the post's transaction; if it fails, the files written are deleted. Removals come last, so nothing after them can fail | `services._attach`, `_discard` |
| Kept in `STORAGES["private"]` (as bug report photos), never under `MEDIA_ROOT` | `photos.private_storage` |
| Sent by `AttachmentView` (`/forums/<pk>/files/<id>/`, `…/thumb/` for photos) only to those who may see the post: the post through `visible_to`, then the file among its own; a hidden or removed post's files are staff's only; anything else 404. Photos `image/webp` inline; files only as `text/plain; charset=utf-8` downloads (`Content-Disposition: attachment`), with `nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private` | `views.AttachmentView` |
| A text file's preview on the page: its first 200 lines, Luau and Lua highlighted (`documentation.highlight`), everything else escaped | `views.file_preview` |
| Deleted with the attachment, its post or its author's account | `signals.delete_attachment_files` |

## Later phases

15 lets admins act on others' content and set its state through moderation.

## Tests

`tests/test_forums.py`, `tests/test_forums_comments.py`, `tests/test_forums_list.py`,
`tests/test_reports.py`; `tests/test_forums_browser.py` and
`tests/test_forums_list_browser.py` (`browser`). See
[../TESTING.md](../TESTING.md).
