"""Moderating: the rules every moderation action goes through.

Only moderators act (`can_moderate`: an active admin with the `moderation.moderate`
permission; superusers have every permission). Every action writes one ModerationAction in
the same transaction as the change it records, so the log never misses one:

- on content (a post, comment, showcase, review or guide): hide, remove or restore it (its `state`), or
  dismiss the reports waiting on it, changing nothing else;
- on a member's account: warn, restrict (for a while, or until lifted) and lift.

A member is restricted while their latest Restrict or Lift is a Restrict still in force
(`active_restriction`); restricted members can't contribute (accounts.access). Reports
waiting for review are the abuse reports on an item made since the last content action on
it (`pending_reports`); a report is never changed.
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from django.contrib.auth.models import AbstractBaseUser
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F, Model, OuterRef, Q, QuerySet, Subquery
from django.utils import dateformat, timezone

from reports.models import Report
from reports.moderation import Visibility
from reports.targets import TARGETS, target_kind

from . import strings
from .models import ModerationAction

Kind = ModerationAction.Kind

# How long a restriction lasts: (value, label, length; None is until lifted).
DURATIONS: dict[str, tuple[str, timedelta | None]] = {
    "day": ("1 day", timedelta(days=1)),
    "week": ("7 days", timedelta(days=7)),
    "month": ("30 days", timedelta(days=30)),
    "indefinite": ("Until lifted", None),
}

# A content action and the state it leaves the content in (dismissing changes nothing).
CONTENT_STATES = {
    Kind.HIDE: Visibility.HIDDEN,
    Kind.REMOVE: Visibility.REMOVED,
    Kind.RESTORE: Visibility.VISIBLE,
}


class ModerationRefused(Exception):
    """An action the rules refuse; `str()` is the message for the page."""


def can_moderate(user) -> bool:
    """Whether `user` may moderate: active, an admin (staff), with `moderation.moderate`."""
    return bool(
        getattr(user, "is_authenticated", False)
        and user.is_active
        and user.is_staff
        and user.has_perm("moderation.moderate")
    )


def _ensure_moderator(user) -> None:
    if not can_moderate(user):
        raise PermissionDenied("Only moderators may moderate.")


def _clean_reason(reason: str) -> str:
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(strings.REASON_REQUIRED, "missing")
    if len(reason) > ModerationAction.REASON_MAX:
        raise ValidationError(
            strings.REASON_TOO_LONG.format(limit=ModerationAction.REASON_MAX, count=len(reason)),
            "too_long",
        )
    return reason


def label_of(content: Model) -> str:
    """How the log names `content`: its title, or a comment's opening words."""
    text = " ".join(TARGETS[target_kind(content)].title(content).split())
    limit = ModerationAction.LABEL_MAX
    return text if len(text) <= limit else text[: limit - 1] + "…"


def content_model(kind: str) -> type[Model] | None:
    """The model of a reportable kind (`post`, `comment`, `showcase`, `review`, `guide`), or
    None."""
    target = TARGETS.get(kind)
    return target.queryset().model if target else None


def kind_of_model(model: type[Model] | None) -> str:
    """The reportable kind (`post`, `comment`, `showcase`, `review`, `guide`) of a model, or
    ""."""
    for kind, target in TARGETS.items():
        if model is not None and target.queryset().model is model:
            return kind
    return ""


def find_content(kind: str, pk: int) -> Model:
    """Any `kind` content by pk, whatever its state (a moderator sees it all). Raises the
    model's DoesNotExist, or LookupError for an unknown kind."""
    model = content_model(kind)
    if model is None:
        raise LookupError(kind)
    found = model.objects.select_related("author")
    if kind == "comment":
        found = found.select_related("post")
    return found.get(pk=pk)


# How the log names the Hub's automatic rules (moderation.automatic) as an actor.
AUTOMATIC = "Automatic"


def _record(actor, kind: str, *, member, reason: str, content=None, now=None, **fields):
    """Write one log entry. `actor` None is the Hub's automatic rules."""
    return ModerationAction.objects.create(
        kind=kind,
        actor=actor,
        actor_name=actor.get_username() if actor else AUTOMATIC,
        automatic=actor is None,
        member=member,
        member_name=member.get_username() if member else "",
        content_type=ContentType.objects.get_for_model(type(content)) if content else None,
        object_id=content.pk if content else None,
        target_label=label_of(content) if content else member.get_username(),
        reason=reason,
        created=now or timezone.now(),
        **fields,
    )


def record_automatic(kind: str, *, member, reason: str, content=None, now=None, **fields):
    """Write a log entry for the Hub's automatic rules (moderation.automatic): no actor."""
    return _record(None, kind, member=member, reason=reason, content=content, now=now, **fields)


def pending_reports(content: Model) -> QuerySet:
    """The abuse reports on `content` made since a moderator's last content action on it:
    those still waiting for a moderator. Automatic actions (moderation.automatic) aren't a
    moderator's decision, so they leave the reports waiting."""
    reports = Report.objects.filter(
        kind=Report.Kind.ABUSE,
        content_type=ContentType.objects.get_for_model(type(content)),
        object_id=content.pk,
    )
    last = (
        ModerationAction.objects.about_content(content)
        .filter(kind__in=ModerationAction.CONTENT_KINDS, automatic=False)
        .order_by("-created", "-pk")
        .values_list("created", flat=True)
        .first()
    )
    return reports.filter(created__gt=last) if last else reports


# Decisions that settle a report: after one, earlier reporters have had their outcome.
FINAL = frozenset({Kind.REMOVE, Kind.RESTORE, Kind.DISMISS})


def reporters_awaiting_outcome(content: Model) -> list:
    """The members whose abuse reports on `content` haven't had a final decision yet (made
    since a moderator last removed, restored or dismissed it), each once. Deleted reporters
    are left out."""
    reports = Report.objects.filter(
        kind=Report.Kind.ABUSE,
        content_type=ContentType.objects.get_for_model(type(content)),
        object_id=content.pk,
        reporter__isnull=False,
    )
    last = (
        ModerationAction.objects.about_content(content)
        .filter(kind__in=FINAL, automatic=False)
        .order_by("-created", "-pk")
        .values_list("created", flat=True)
        .first()
    )
    if last:
        reports = reports.filter(created__gt=last)
    seen, people = set(), []
    for report in reports.select_related("reporter").order_by("created", "pk"):
        if report.reporter_id not in seen:
            seen.add(report.reporter_id)
            people.append(report.reporter)
    return people


def tell_reporters(content: Model, outcome: str, reporters, *, now=None) -> None:
    """Notify each of `reporters` what happened to `content` (`outcome`: a content action, or
    "automatic"). Reporters learn only what happened to the content, never whether its author
    was warned or restricted. The link is to the content while it's visible."""
    from notifications.models import Notification
    from notifications.services import notify

    kind = target_kind(content)
    text = strings.TOLD[outcome].format(label=TARGETS[kind].label, title=label_of(content))
    url = content.get_absolute_url() if content.state == Visibility.VISIBLE else ""
    for reporter in reporters:
        notify(reporter, text, kind=Notification.Kind.REPORT_UPDATE, url=url, now=now)


def act_on_content(
    moderator, content: Model, action: str, reason: str, *, now: datetime | None = None
) -> ModerationAction:
    """Hide, remove or restore `content`, or dismiss the reports waiting on it, as
    `moderator`, recording why.

    Raises PermissionDenied for anyone but a moderator; ModerationRefused for an unknown
    action, content already in that state, or nothing to dismiss; ValidationError for a
    missing or over-long reason.
    """
    _ensure_moderator(moderator)
    reason = _clean_reason(reason)
    try:
        action = Kind(action)
    except ValueError:
        raise ModerationRefused(strings.REFUSED_UNKNOWN_ACTION) from None
    if action not in ModerationAction.CONTENT_KINDS:
        raise ModerationRefused(strings.REFUSED_UNKNOWN_ACTION)
    label = TARGETS[target_kind(content)].label
    with transaction.atomic():
        # Re-read under its row lock, so two moderators can't both change it.
        content = type(content).objects.select_for_update().get(pk=content.pk)
        before = content.state
        reporters = reporters_awaiting_outcome(content)
        if action == Kind.DISMISS:
            if not pending_reports(content).exists():
                raise ModerationRefused(strings.REFUSED_NOTHING_TO_DISMISS.format(label=label))
            after = before
        else:
            after = CONTENT_STATES[action]
            if before == after:
                raise ModerationRefused(
                    strings.REFUSED_ALREADY.format(
                        label=label, state=Visibility(after).label.lower()
                    )
                )
            content.state = after
            content.save(update_fields=["state"])
        entry = _record(
            moderator,
            action,
            member=content.author,
            content=content,
            reason=reason,
            now=now,
            from_state=before,
            to_state=after,
        )
        tell_reporters(content, action, reporters, now=now)
        return entry


def _ensure_may_act_on(moderator, member) -> None:
    if member.pk == moderator.pk:
        raise ModerationRefused(strings.REFUSED_SELF)
    if member.is_staff or member.is_superuser:
        raise ModerationRefused(strings.REFUSED_STAFF)


def warn(
    moderator,
    member: AbstractBaseUser,
    reason: str,
    *,
    content: Model | None = None,
    now: datetime | None = None,
) -> ModerationAction:
    """Warn `member`, optionally about one piece of their `content`. Raises PermissionDenied
    for anyone but a moderator, ModerationRefused for the moderator themselves or an admin,
    and ValidationError for an unusable reason."""
    _ensure_moderator(moderator)
    reason = _clean_reason(reason)
    _ensure_may_act_on(moderator, member)
    with transaction.atomic():
        return _record(moderator, Kind.WARN, member=member, content=content, reason=reason, now=now)


def active_restriction(member, *, now: datetime | None = None) -> ModerationAction | None:
    """The Restrict that holds `member` now, or None: their latest Restrict or Lift, if it's
    a Restrict that hasn't run out."""
    if not getattr(member, "pk", None):
        return None
    latest = (
        ModerationAction.objects.about_member(member)
        .filter(kind__in=[Kind.RESTRICT, Kind.LIFT])
        .order_by("-created", "-pk")
        .first()
    )
    return latest if latest is not None and latest.in_force(now) else None


def when(moment: datetime) -> str:
    """A moment as the pages say it: "6 December 2026, 14:05", in the site's time zone."""
    return dateformat.format(timezone.localtime(moment), "j F Y, H:i")


def restriction_message(member, *, now: datetime | None = None) -> str:
    """What a restricted member is told when the gate refuses them, or "" when `member`
    isn't restricted."""
    restriction = active_restriction(member, now=now)
    if restriction is None:
        return ""
    if restriction.until is None:
        return strings.RESTRICTED_INDEFINITELY
    return strings.RESTRICTED_UNTIL.format(until=when(restriction.until))


def restrict(
    moderator,
    member: AbstractBaseUser,
    reason: str,
    *,
    duration: str,
    now: datetime | None = None,
) -> ModerationAction:
    """Restrict `member` for `duration` (a key of DURATIONS), replacing any restriction they
    have. Raises PermissionDenied for anyone but a moderator, ModerationRefused for the
    moderator themselves, an admin or an unknown duration, and ValidationError for an
    unusable reason."""
    _ensure_moderator(moderator)
    reason = _clean_reason(reason)
    _ensure_may_act_on(moderator, member)
    if duration not in DURATIONS:
        raise ModerationRefused(strings.REFUSED_UNKNOWN_DURATION)
    now = now or timezone.now()
    length = DURATIONS[duration][1]
    with transaction.atomic():
        return _record(
            moderator,
            Kind.RESTRICT,
            member=member,
            reason=reason,
            now=now,
            until=now + length if length else None,
        )


def lift(
    moderator, member: AbstractBaseUser, reason: str, *, now: datetime | None = None
) -> ModerationAction:
    """Lift `member`'s restriction. Raises PermissionDenied for anyone but a moderator,
    ModerationRefused when they aren't restricted, and ValidationError for an unusable
    reason."""
    _ensure_moderator(moderator)
    reason = _clean_reason(reason)
    now = now or timezone.now()
    with transaction.atomic():
        if active_restriction(member, now=now) is None:
            raise ModerationRefused(
                strings.REFUSED_NOT_RESTRICTED.format(name=member.get_username())
            )
        return _record(moderator, Kind.LIFT, member=member, reason=reason, now=now)


def available_actions(content: Model) -> list[str]:
    """The content actions a moderator may take on `content` now, in the form's order."""
    actions = [
        action
        for action in (Kind.HIDE, Kind.REMOVE, Kind.RESTORE)
        if content.state != CONTENT_STATES[action]
    ]
    if pending_reports(content).exists():
        actions.append(Kind.DISMISS)
    return [action.value for action in actions]


# ---------- The queue ----------


def waiting_reports() -> QuerySet:
    """Every abuse report still waiting for a moderator: made since a moderator's last
    content action on its target (or with none yet). Automatic actions don't count."""
    last = (
        ModerationAction.objects.filter(
            content_type=OuterRef("content_type"),
            object_id=OuterRef("object_id"),
            kind__in=ModerationAction.CONTENT_KINDS,
            automatic=False,
        )
        .order_by("-created", "-pk")
        .values("created")[:1]
    )
    return (
        Report.objects.filter(kind=Report.Kind.ABUSE)
        .annotate(last_action=Subquery(last))
        .filter(Q(last_action__isnull=True) | Q(created__gt=F("last_action")))
    )


def waiting_count() -> int:
    """How many items (posts, comments, showcases) have reports waiting: the queue's
    length, in one query."""
    return waiting_reports().order_by().values("content_type", "object_id").distinct().count()


@dataclass
class QueueItem:
    """One item on the queue: the content, its kind, and its waiting reports."""

    kind: str
    content: Model
    reports: list = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.reports)

    @property
    def first(self) -> datetime:
        return self.reports[0].created

    @property
    def latest(self) -> datetime:
        return self.reports[-1].created

    @property
    def reasons(self) -> list[tuple[str, int]]:
        """Each reason given, with how many gave it, the most given first."""
        counts = Counter(report.get_reason_display() for report in self.reports)
        return counts.most_common()


def queue() -> list[QueueItem]:
    """The items with reports waiting, the longest waiting first (by their oldest waiting
    report). A fixed number of queries: the reports, then one per kind of content."""
    grouped: dict[tuple[int, int], list[Report]] = {}
    for report in waiting_reports().order_by("created", "pk"):
        grouped.setdefault((report.content_type_id, report.object_id), []).append(report)
    found: dict[tuple[int, int], tuple[str, Model]] = {}
    for kind, target in TARGETS.items():
        model = target.queryset().model
        type_id = ContentType.objects.get_for_model(model).pk
        ids = [object_id for (ct, object_id) in grouped if ct == type_id]
        if not ids:
            continue
        rows = model.objects.select_related("author__profile").filter(pk__in=ids)
        if kind == "comment":
            rows = rows.select_related("post")
        for row in rows:
            found[(type_id, row.pk)] = (kind, row)
    items = [
        QueueItem(found[key][0], found[key][1], reports)
        for key, reports in grouped.items()
        if key in found
    ]
    return sorted(items, key=lambda item: (item.first, item.reports[0].pk))
