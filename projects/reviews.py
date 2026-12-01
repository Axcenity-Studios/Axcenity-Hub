"""Reviews of public projects: the rules every way in goes through.

- **Who:** a verified, unrestricted member (accounts.access.ensure_can_contribute) who isn't
  in the project's team, in any role, about a project that's public now. Anything else is
  refused (`ReviewRefused`, its message for the page).
- **One each:** a member has at most one review per project (a database constraint).
  Posting again changes it: the score and words, and `edited_at`.
- **A day's limit:** at most `REVIEW_LIMIT` new reviews within `REVIEW_WINDOW` (changing one
  doesn't count), counted under the member's creation lock (accounts.limits), so
  simultaneous requests can't slip past it or both create a review.
- **Moderated:** a review a moderator hid or removed is the moderator's; its author can't
  change it, delete it, or post another on that project.
- **Deleting** is for the author, while the review is published; no verification needed.
"""

from datetime import datetime, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.access import ensure_can_contribute
from accounts.limits import LimitReached, lock_member, next_allowed, wait_words
from reports.moderation import Visibility

from . import strings
from .models import Project, Review

REVIEW_LIMIT, REVIEW_WINDOW = 5, timedelta(days=1)


class ReviewRefused(Exception):
    """A review the rules refuse; `str()` is the message for the page."""


def refusal(user, project: Project) -> str:
    """Why `user` can't review `project` now ("" when they can): for the page, which shows
    the reason instead of the form. Verification and restrictions are the views' own gate."""
    if not project.is_public:
        return strings.REVIEW_NOT_PUBLIC
    if project.role_of(user) is not None:
        return strings.REVIEW_OWN_PROJECT
    if Review.objects.filter(project=project, author=user).exclude(state=Visibility.VISIBLE):
        return strings.REVIEW_MODERATED
    return ""


def own_review(user, project: Project) -> Review | None:
    """`user`'s published review of `project`, if they have one."""
    if not getattr(user, "is_authenticated", False):
        return None
    return Review.objects.published().filter(project=project, author=user).first()


def limit_message(user, *, now: datetime | None = None) -> str:
    """The limit's message when `user` can't post a new review now, "" otherwise."""
    now = now or timezone.now()
    until = next_allowed(
        Review.objects.filter(author=user), limit=REVIEW_LIMIT, window=REVIEW_WINDOW, now=now
    )
    if until is None:
        return ""
    return strings.REVIEW_LIMIT_REACHED.format(limit=REVIEW_LIMIT, wait=wait_words(until, now))


def save_review(
    user, project: Project, *, score: int, body: str, now: datetime | None = None
) -> tuple[Review, bool]:
    """Post `user`'s review of `project`, or change the one they posted. Returns the review
    and whether it's new.

    Raises EmailNotVerified or AccountRestricted (accounts.access), ReviewRefused when the
    project isn't public, the member is in its team, or their review was moderated,
    ValidationError for a score outside 1 to 5 or empty or over-long words, and LimitReached
    for a new review past the day's limit.
    """
    ensure_can_contribute(user)
    now = now or timezone.now()
    body = (body or "").strip()
    with transaction.atomic():
        lock_member(user)
        # Re-read under the lock: the project may have gone private, or the member joined.
        project = Project.objects.select_for_update().get(pk=project.pk)
        if reason := refusal(user, project):
            raise ReviewRefused(reason)
        review = Review.objects.filter(project=project, author=user).first()
        created = review is None
        if created:
            review = Review(project=project, author=user)
        review.score, review.body = score, body
        if not body:
            raise ValidationError(
                {"body": ValidationError(strings.REVIEW_BODY_REQUIRED, "missing")}
            )
        if score not in Review.SCORES:
            raise ValidationError(
                {"score": ValidationError(strings.REVIEW_SCORE_REQUIRED, "invalid")}
            )
        review.full_clean(exclude=["project", "author"], validate_unique=False)
        if created:
            until = next_allowed(
                Review.objects.filter(author=user),
                limit=REVIEW_LIMIT,
                window=REVIEW_WINDOW,
                now=now,
            )
            if until is not None:
                raise LimitReached(
                    strings.REVIEW_LIMIT_REACHED.format(
                        limit=REVIEW_LIMIT, wait=wait_words(until, now)
                    )
                )
        else:
            review.edited_at = now
        review.save()
    return review, created


def delete_review(user, review: Review) -> None:
    """Delete `review` as `user`, its author, while it's published; PermissionDenied
    otherwise (the views 404 before that)."""
    with transaction.atomic():
        found = (
            Review.objects.published()
            .select_for_update()
            .filter(pk=review.pk, author_id=getattr(user, "pk", None))
            .first()
        )
        if found is None:
            raise PermissionDenied("Only a review's author may delete it.")
        found.delete()
