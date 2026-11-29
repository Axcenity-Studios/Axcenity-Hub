"""The Hub's automatic moderation rules, run after every content report.

- **Mass reporting:** a member who files MASS_REPORTS abuse reports within MASS_WINDOW is
  restricted for MASS_RESTRICTION.
- **Many reporters:** content reported by HIDE_REPORTERS different members within
  HIDE_WINDOW (since a moderator last decided on it) is hidden, and stays on the queue for a
  moderator to remove or restore.
- **Repeat offenders:** a member with REPEAT_HIDDEN of their items hidden automatically
  within REPEAT_WINDOW (not counting those a moderator restored since) is restricted for
  REPEAT_RESTRICTION.

Each action is a ModerationAction marked `automatic`, with no actor and a reason that names
the rule, so moderators see it in the log and can reverse it. Admins (staff) are never
restricted automatically.
"""

from datetime import datetime, timedelta

from django.db.models import Exists, OuterRef
from django.utils import timezone

from reports.models import Report

from . import services, strings
from .models import ModerationAction

Kind = ModerationAction.Kind

MASS_REPORTS, MASS_WINDOW, MASS_RESTRICTION = 10, timedelta(hours=1), timedelta(days=1)
HIDE_REPORTERS, HIDE_WINDOW = 3, timedelta(hours=24)
REPEAT_HIDDEN, REPEAT_WINDOW, REPEAT_RESTRICTION = 3, timedelta(days=7), timedelta(days=7)


def after_report(report, *, now: datetime | None = None) -> None:
    """Run the automatic rules after `report` (an abuse report) was saved. Call it inside
    the report's transaction, under the reporter's lock."""
    if report.kind != Report.Kind.ABUSE:
        return
    now = now or timezone.now()
    _mass_reporting(report.reporter, now)
    if hidden := _many_reporters(report.target, now):
        _repeat_offender(hidden.member, now)


def restrict_automatically(member, length: timedelta, reason: str, now: datetime):
    """Restrict `member` for `length`, unless they're an admin or already restricted.
    Returns the log entry, or None."""
    if member.is_staff or member.is_superuser:
        return None
    if services.active_restriction(member, now=now) is not None:
        return None
    return services.record_automatic(
        Kind.RESTRICT, member=member, reason=reason, now=now, until=now + length
    )


def _mass_reporting(reporter, now: datetime) -> None:
    """Restrict a reporter who has filed MASS_REPORTS abuse reports within MASS_WINDOW."""
    recent = Report.objects.filter(
        reporter=reporter, kind=Report.Kind.ABUSE, created__gt=now - MASS_WINDOW
    ).count()
    if recent >= MASS_REPORTS:
        reason = strings.AUTO_MASS_REPORTS.format(count=recent)
        restrict_automatically(reporter, MASS_RESTRICTION, reason, now)


def _many_reporters(content, now: datetime):
    """Hide `content` once HIDE_REPORTERS different members have reported it within
    HIDE_WINDOW, counting only reports still waiting for a moderator. Returns the log entry,
    or None."""
    reporters = (
        services.pending_reports(content)
        .filter(created__gt=now - HIDE_WINDOW, reporter__isnull=False)
        .values("reporter")
        .distinct()
        .count()
    )
    if reporters < HIDE_REPORTERS:
        return None
    content = type(content).objects.select_for_update().get(pk=content.pk)
    if content.state != services.Visibility.VISIBLE:
        return None
    content.state = services.Visibility.HIDDEN
    content.save(update_fields=["state"])
    services.tell_reporters(
        content, "automatic", services.reporters_awaiting_outcome(content), now=now
    )
    return services.record_automatic(
        Kind.HIDE,
        member=content.author,
        content=content,
        reason=strings.AUTO_MANY_REPORTERS.format(count=reporters),
        now=now,
        from_state=services.Visibility.VISIBLE,
        to_state=services.Visibility.HIDDEN,
    )


def _repeat_offender(member, now: datetime):
    """Restrict `member` once REPEAT_HIDDEN of their items were hidden automatically within
    REPEAT_WINDOW, not counting any a moderator has restored since. Returns the log entry, or
    None."""
    restored = ModerationAction.objects.filter(
        content_type=OuterRef("content_type"),
        object_id=OuterRef("object_id"),
        kind=Kind.RESTORE,
        created__gte=OuterRef("created"),
    )
    hidden = (
        ModerationAction.objects.about_member(member)
        .filter(kind=Kind.HIDE, automatic=True, created__gt=now - REPEAT_WINDOW)
        .annotate(restored=Exists(restored))
        .filter(restored=False)
        .count()
    )
    if hidden < REPEAT_HIDDEN:
        return None
    reason = strings.AUTO_REPEAT.format(count=hidden)
    return restrict_automatically(member, REPEAT_RESTRICTION, reason, now)
