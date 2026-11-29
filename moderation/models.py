"""The moderation log: every action a moderator takes, append-only.

A ModerationAction records who acted (`actor`, or `automatic` for the Hub's own rules), on what (content: a post, comment or
showcase; or a member's account), the member it concerns (`member`: the content's author,
or the account warned or restricted), why (`reason`) and when (`created`). The log is the
only record of warnings and restrictions: a member is restricted while their latest
Restrict or Lift is a Restrict still in force (moderation.services).

Append-only: a recorded action can't be saved over, updated or deleted through the app
(the model, its querysets and the admin all refuse). It refers to accounts and content by
id, with their names copied in at the time, and nothing cascades into it: deleting an
account or a post leaves the log as it was written.
"""

from datetime import datetime

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils import timezone

from reports.moderation import Visibility


class AppendOnlyError(Exception):
    """The moderation log is append-only: a recorded action is never changed or deleted."""


class ModerationActionQuerySet(models.QuerySet):
    """The log's rows: read and appended to, never updated or deleted in bulk."""

    def update(self, **kwargs):
        raise AppendOnlyError("The moderation log is never updated.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise AppendOnlyError("The moderation log is never updated.")

    def delete(self):
        raise AppendOnlyError("The moderation log is never deleted from.")

    def about_content(self, content) -> "ModerationActionQuerySet":
        """The actions recorded on `content` (a post, comment or showcase)."""
        return self.filter(
            content_type=ContentType.objects.get_for_model(type(content)), object_id=content.pk
        )

    def about_member(self, member) -> "ModerationActionQuerySet":
        """The actions concerning `member`: their content and their account."""
        return self.filter(member_id=member.pk)


class ModerationAction(models.Model):
    REASON_MAX = 1_000
    LABEL_MAX = 200

    class Kind(models.TextChoices):
        HIDE = "hide", "Hid"
        REMOVE = "remove", "Removed"
        RESTORE = "restore", "Restored"
        DISMISS = "dismiss", "Dismissed the reports on"
        WARN = "warn", "Warned"
        RESTRICT = "restrict", "Restricted"
        LIFT = "lift", "Lifted the restriction on"

    CONTENT_KINDS = frozenset({Kind.HIDE, Kind.REMOVE, Kind.RESTORE, Kind.DISMISS})
    MEMBER_KINDS = frozenset({Kind.WARN, Kind.RESTRICT, Kind.LIFT})

    kind = models.CharField(max_length=10, choices=Kind.choices)
    # Accounts by id, never cascaded or nulled: the names beside them are as they were.
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.DO_NOTHING,
        db_constraint=False,
        null=True,
        related_name="+",
    )
    actor_name = models.CharField(max_length=150)
    # Taken by the Hub's automatic rules (moderation.automatic), not a moderator: no actor.
    automatic = models.BooleanField(default=False)
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.DO_NOTHING,
        db_constraint=False,
        null=True,
        related_name="+",
    )
    member_name = models.CharField(max_length=150)
    # The content acted on (empty for an action on an account alone), by id: a post deleted
    # later leaves its actions, and `target_label` says what it was.
    content_type = models.ForeignKey(
        ContentType, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    object_id = models.PositiveBigIntegerField(null=True, blank=True)
    target_label = models.CharField(max_length=LABEL_MAX)
    # A content action's state before and after.
    from_state = models.CharField(max_length=10, choices=Visibility.choices, blank=True)
    to_state = models.CharField(max_length=10, choices=Visibility.choices, blank=True)
    reason = models.TextField(max_length=REASON_MAX, validators=[MaxLengthValidator(REASON_MAX)])
    # A restriction's end (empty: until lifted).
    until = models.DateTimeField(null=True, blank=True)
    created = models.DateTimeField(default=timezone.now, editable=False)

    objects = ModerationActionQuerySet.as_manager()

    class Meta:
        ordering = ["-created", "-pk"]
        permissions = [("moderate", "Can moderate members and their content")]
        indexes = [
            models.Index(fields=["member", "kind", "created"], name="modaction_member_kind"),
            models.Index(fields=["content_type", "object_id"], name="modaction_content"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=["hide", "remove", "restore", "dismiss", "warn",
                                             "restrict", "lift"]),
                name="moderation_action_kind_valid",
            ),
        ]  # fmt: skip

    def __str__(self) -> str:
        return f"{self.actor_name} {self.get_kind_display().lower()} {self.target_label}"

    def save(self, *args, **kwargs):
        """Saves a new action only: a recorded one is never saved over."""
        if not self._state.adding:
            raise AppendOnlyError("A recorded moderation action never changes.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AppendOnlyError("A recorded moderation action is never deleted.")

    @property
    def is_content_action(self) -> bool:
        return self.kind in self.CONTENT_KINDS

    def in_force(self, now: datetime | None = None) -> bool:
        """For a restriction: whether it hasn't run out by `now` (one until lifted never
        does). Whether it has been lifted is the log's later entries' (services)."""
        now = now or timezone.now()
        return self.kind == self.Kind.RESTRICT and (self.until is None or self.until > now)
