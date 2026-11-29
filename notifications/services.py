"""Sending and reading notifications."""

from datetime import datetime

from django.utils import timezone

from .models import Notification


def notify(recipient, text: str, *, kind: str, url: str = "", now: datetime | None = None):
    """Tell `recipient` something (`text`, cut to Notification.TEXT_MAX), linking to `url`
    (a same-site path) if given. Nothing for a deleted or missing recipient."""
    if recipient is None:
        return None
    limit = Notification.TEXT_MAX
    text = text if len(text) <= limit else text[: limit - 1] + "…"
    return Notification.objects.create(
        recipient=recipient, kind=kind, text=text, url=url, created=now or timezone.now()
    )


def unread_count(user) -> int:
    """How many of `user`'s notifications are unread (0 for a visitor)."""
    if not getattr(user, "is_authenticated", False):
        return 0
    return Notification.objects.filter(recipient=user, read_at__isnull=True).count()


def mark_all_read(user, *, now: datetime | None = None) -> int:
    """Mark every unread notification of `user`'s as read; returns how many."""
    return Notification.objects.filter(recipient=user, read_at__isnull=True).update(
        read_at=now or timezone.now()
    )
