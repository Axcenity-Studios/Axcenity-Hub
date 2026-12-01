"""Writing guides: the rules every way in goes through.

- **Who writes:** verified, unrestricted members (`ensure_can_contribute`), on writing and
  editing; deleting your own guide is never gated.
- **Official:** only members holding `guides.publish_official` (`may_mark_official`) may
  make a guide official, writing or editing; asking without it raises PermissionDenied. An
  edit by someone without it (an author who has lost it) makes the guide a community guide,
  so the words of every official guide were saved by a holder.
- **Ownership:** the views find a guide through `authored_by` (anyone else gets a 404); the
  services check it again (PermissionDenied).
- **Three a day:** within any 24 hours, counted under the member's creation lock
  (accounts.limits), so simultaneous requests can't slip a fourth past it. Hidden and removed
  guides count; deleted ones don't.
"""

import uuid
from datetime import datetime, timedelta

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.text import slugify

from accounts.access import ensure_can_contribute
from accounts.limits import LimitReached, lock_member, next_allowed, wait_words

from . import strings
from .models import PUBLISH_OFFICIAL, Guide

# The publishing limit: a database count within a rolling window (accounts.limits).
GUIDE_LIMIT, GUIDE_WINDOW = 3, timedelta(days=1)
# How many numbered slugs (`title-2`, `title-3`, …) to try before a random suffix.
SLUG_ATTEMPTS = 20


def may_mark_official(user) -> bool:
    """Whether `user` may mark a guide official: active members holding
    `guides.publish_official` (superusers hold every permission). Being staff isn't enough."""
    return bool(getattr(user, "is_authenticated", False) and user.has_perm(PUBLISH_OFFICIAL))


def _check_official(user, official: bool) -> None:
    if official and not may_mark_official(user):
        raise PermissionDenied("Only members who may publish official guides may mark one.")


def slug_candidates(title: str):
    """The addresses a guide called `title` may take, in order: the title slugified (or
    `guide` when nothing of it is left), then numbered ones, then random ones."""
    base = slugify(title)[: Guide.SLUG_MAX - 9].strip("-") or "guide"
    if base not in Guide.RESERVED_SLUGS:
        yield base
    for n in range(2, SLUG_ATTEMPTS + 2):
        yield f"{base}-{n}"
    while True:
        yield f"{base}-{uuid.uuid4().hex[:8]}"


def limit_message(author, *, now: datetime | None = None) -> str:
    """The publishing limit's message if `author` can't publish now, "" if they can. For the
    page only: `create_guide` decides, under the lock."""
    now = now or timezone.now()
    until = next_allowed(
        Guide.objects.filter(author=author), limit=GUIDE_LIMIT, window=GUIDE_WINDOW, now=now
    )
    if until is None:
        return ""
    return strings.GUIDE_LIMIT_REACHED.format(limit=GUIDE_LIMIT, wait=wait_words(until, now))


def create_guide(
    author,
    *,
    title: str,
    summary: str,
    topic: str,
    body: str,
    official: bool = False,
    now: datetime | None = None,
) -> Guide:
    """Publish a guide by `author`; `official` only for those who may (`may_mark_official`).

    Raises EmailNotVerified or AccountRestricted for a member who may not contribute,
    PermissionDenied for `official` without the permission, LimitReached when they've
    published GUIDE_LIMIT guides within GUIDE_WINDOW, and ValidationError for unusable words
    or topic. `now` is for tests.
    """
    ensure_can_contribute(author)
    _check_official(author, official)
    guide = Guide(author=author, title=title, summary=summary, topic=topic, body=body)
    guide.official = official
    guide.full_clean(exclude=["slug"])
    now = now or timezone.now()
    with transaction.atomic():
        lock_member(author)
        if message := limit_message(author, now=now):
            raise LimitReached(message)
        # The slug's unique index decides between two guides of the same title.
        for slug in slug_candidates(title):
            guide.slug = slug
            try:
                with transaction.atomic():
                    guide.save()
                break
            except IntegrityError:
                continue
    return guide


def edit_guide(
    user, guide: Guide, *, title: str, summary: str, topic: str, body: str, official: bool = False
) -> Guide:
    """Change `guide`'s words and topic, marking when; its address stays the same. Only its
    author may (PermissionDenied otherwise: the views 404 first). `official` as for
    `create_guide`; an edit without the permission leaves the guide a community guide.
    Raises EmailNotVerified or AccountRestricted, and ValidationError for unusable words."""
    if not guide.is_author(user):
        raise PermissionDenied("Only a guide's author may edit it.")
    ensure_can_contribute(user)
    _check_official(user, official)
    guide.title, guide.summary, guide.topic, guide.body = title, summary, topic, body
    guide.official = official
    guide.full_clean(exclude=["slug"])
    guide.edited_at = timezone.now()
    guide.save()
    return guide


def delete_guide(user, guide: Guide) -> str:
    """Delete `guide`, returning its title. Only its author may (PermissionDenied otherwise;
    the views 404 first). Needs no verified email."""
    if not guide.is_author(user):
        raise PermissionDenied("Only a guide's author may delete it.")
    title = guide.title
    guide.delete()
    return title
