"""In-app notifications: a short message to one member, with an optional link, read or not.

The text is written when the notification is made, so it says what was true then (a post's
title as it was). The Hub tells reporters what happened to their reports (moderation); other
areas may notify through `notifications.services.notify`.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Notification(models.Model):
    TEXT_MAX = 400

    class Kind(models.TextChoices):
        REPORT_RECEIVED = "report_received", "Report received"
        REPORT_UPDATE = "report_update", "Report update"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    text = models.CharField(max_length=TEXT_MAX)
    # A same-site path to what it's about, or empty (content that's gone or hidden).
    url = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(default=timezone.now, editable=False)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created", "-pk"]
        indexes = [models.Index(fields=["recipient", "read_at"], name="notification_unread")]

    def __str__(self) -> str:
        return self.text

    @property
    def unread(self) -> bool:
        return self.read_at is None
