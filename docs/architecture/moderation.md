# Moderation

Read this before touching `moderation/`, the contribution gate's restriction side, or
anything that changes a post's, comment's, showcase's, review's or guide's `state`. The states themselves and
who sees hidden content: [reports.md](reports.md#moderation-states). The pages:
[../frontend/moderation.md](../frontend/moderation.md).

| Module | Does |
|---|---|
| `models.py` | `ModerationAction` (the append-only log), its queryset (`about_content`, `about_member`), `AppendOnlyError`; the `moderation.moderate` permission |
| `services.py` | `can_moderate`; `act_on_content` (hide, remove, restore, dismiss); `warn`, `restrict`, `lift`; `active_restriction`, `restriction_message`; the queue (`waiting_reports`, `waiting_count`, `queue`, `pending_reports`); telling reporters (`reporters_awaiting_outcome`, `tell_reporters`); `record_automatic`; `available_actions`, `find_content`, `label_of`, `when`; `ModerationRefused`, `DURATIONS` |
| `automatic.py` | The automatic rules run after every content report (`after_report`): mass reporting, many reporters, repeat offenders; their thresholds as constants |
| `forms.py`, `views.py`, `listing.py`, `strings.py` | The pages and their forms; the log's `Listing`; the copy |
| `templatetags/moderation_tags.py` | `standing_notice` (the app shell's banner), `moderate_url` (the Moderate link on content), `moderation_copy` |
| `admin.py` | The log, read-only for everyone, superusers included |
| `management/commands/seed_moderation_demo.py` | 13 demo abuse reports on demo posts, comments and showcases (development only, idempotent; makes nobody a moderator) |

## Who moderates

`can_moderate(user)`: signed in, active, staff, and holding `moderation.moderate`
(superusers hold every permission). Grant it in the Django admin. Everyone else, other staff
included, gets a **404** on every moderation page and action (a signed-out visitor is sent to
sign in), before the URL's content or member is looked up; the services raise
`PermissionDenied` too. Seeing hidden content is still any staff member's
(`can_see_moderated`).

## The log (append-only)

Every action writes one `ModerationAction` in the same transaction as the change it
records: `kind`, the actor (or `automatic`, with no actor and the name "Automatic") and the
member it concerns (the content's author, or the account
acted on), the content (content type and id, empty for an account action), `target_label`,
the content's `from_state` and `to_state`, `reason` (1 to 1,000 characters, trimmed;
required), `until` (a restriction's end) and `created`.

| Way to change it | Refused by |
|---|---|
| `save()` over a recorded row, `update_or_create` | `ModerationAction.save` (`AppendOnlyError` unless `_state.adding`) |
| `delete()` on a row | `ModerationAction.delete` |
| `QuerySet.update`, `bulk_update`, `QuerySet.delete` | `ModerationActionQuerySet` |
| The admin | No add, change or delete permission, for superusers too; no bulk actions |

Accounts and content are referred to **by id, with their names copied in**: `actor` and
`member` are foreign keys with `DO_NOTHING` and no database constraint, and the content is a
content type and id with no `GenericRelation`. Nothing cascades into the log, so deleting a
moderator, a member or a post leaves every entry exactly as written. Read accounts through
`select_related` (a deleted one reads as `None`) or by the copied names; SQLite's and
PostgreSQL's ids are never reused.

## Acting on content

| Action | From | To | Also |
|---|---|---|---|
| Hide | visible or removed | hidden | "Taken down while under review" |
| Remove | visible or hidden | removed | "Taken down for breaking the rules" |
| Restore | hidden or removed | visible | |
| Dismiss | any | unchanged | Only while reports are waiting |

The same state twice, Dismiss with nothing waiting, and any other value are
`ModerationRefused` (the page's message). The content is re-read under its row lock, so two
moderators can't both change it. A comment's or showcase's state works the same way; a
hidden post hides its comments with it ([reports.md](reports.md#moderation-states)).

## The queue

An item (post, comment, showcase, review or guide) is **waiting** while it has abuse reports newer than a
moderator's last content action on it (`pending_reports`), or any reports if there's none.
Any moderator's content action, Dismiss included, takes it off; a new report brings it back.
Automatic actions and warnings don't (an auto-hidden item waits for a moderator to remove or
restore it). Reports are never changed.

## Automatic rules

`reports.services.report_content` runs `automatic.after_report` in the report's transaction,
under the reporter's lock. Each rule's action is a `ModerationAction` with `automatic` set, no
actor, and a reason naming the rule ("Automatic: …"); moderators reverse them like any other.
Admins (staff or superusers) are never restricted automatically, and nobody already restricted
is restricted again.

| Rule | When | Does |
|---|---|---|
| Mass reporting | A member's 10th abuse report within an hour (`MASS_REPORTS`, `MASS_WINDOW`) | Restricts the reporter for 1 day |
| Many reporters | 3 different members (`HIDE_REPORTERS`) have reported a visible item within 24 hours, counting only reports since a moderator last decided on it | Hides it; it stays on the queue; its waiting reporters are told |
| Repeat offenders | 3 of a member's items hidden automatically within 7 days (`REPEAT_HIDDEN`, `REPEAT_WINDOW`), not counting any a moderator restored since | Restricts the author for 7 days |

## Telling reporters

Reporters get in-app notifications (the `notifications` app): "Thanks for reporting…" when
the report arrives (`reports.services`), then one per decision on the content. Each goes to
the reporters still awaiting an outcome (`reporters_awaiting_outcome`: reports since a
moderator last removed, restored or dismissed it), so a Hide tells them it's being looked
into and the Remove or Restore that follows tells them again; after a final decision they
aren't told of later changes. Hide, Remove, Restore and Dismiss, and an automatic hide, each
have their words (`strings.TOLD`); restore and dismiss both read "doesn't break the rules,
so it stays up" and link to the content. **Reporters never learn whether the author was
warned or restricted**, and the author is never told who reported them.

`queue()` reads the waiting reports once (a subquery for each one's last action), groups them
by item, then loads each kind's items in one query: a fixed number of queries however long the
queue. It's ordered longest waiting first (each item's oldest waiting report), 20 a page.
`waiting_count()` is the rail's number, one query.

## Restrictions

A member is **restricted** while their latest Restrict or Lift is a Restrict that hasn't run
out (`active_restriction`): 1 day, 7 days, 30 days, or until lifted. There's no flag on the
account: the log decides, so nothing can drift from it. A new restriction replaces the old
one; Lift needs one in force. Moderators can't warn or restrict themselves or any admin
(staff or superuser): that's the Django admin's.

**What it blocks:** everything the email-verification gate blocks, through the same
`ensure_can_contribute` ([accounts.md](accounts.md#email-verification-policy)): posting,
editing, commenting, rating and liking; publishing and editing showcases and guides; creating projects,
inviting and linking repositories; reviewing projects; reporting content; sending and
commenting on bug reports.
Restricted members can still read, delete their own posts, comments, showcases and guides, leave
projects, accept invitations, and handle reports their role allows. The rate and like pages
are gated whole, so taking a rating or like back is refused there too (the services never
gate it).

`VerifiedEmailRequiredMixin` checks before the view runs and also catches `AccountRestricted`
from a service (a restriction that began mid-request): either way the member goes to
`moderation:standing` with the message, through `HX-Redirect` for an HTMX request.

## Warnings and standing

A warning's reason is chosen from the report reasons' menu (Spam or advertising, Harassment
or abuse, Off-topic, Something else), with an optional note (required for Something else);
the log keeps "Off-topic" or "Something else: …". On a review page it's "Also warn the
author" in the same form as the content action, and names the content; the action and the
warning are one transaction. Members see their
own standing at `/moderation/standing/`: any restriction with its reason and end, then every
entry about them except dismissals, never naming the moderator (automatic entries say so). The app shell shows a banner
while they're restricted, or for 7 days after a warning (`standing_notice`).

## Tests

`tests/test_moderation.py` (the append-only log, test-first; who moderates, every page's
404s, CSRF, each action and its refusals, reasons, durations, the queue and its queries, the
pages, the log's list, escaping, standing, the banner, the rail, Moderate links, the admin,
the seed). `tests/test_moderation_restrictions.py` (every create action blocked while
restricted and allowed once lifted or run out, test-first; the pages, HTMX, the order with
verification, a restriction mid-request, what restricted members may still do).
`tests/test_moderation_automatic.py` (the three rules, test-first; how automatic actions
show; deleted reporters and feedback). `tests/test_notifications.py` (what reporters are
told and never told, the bell, the list). `tests/test_moderation_browser.py` (`browser`).
