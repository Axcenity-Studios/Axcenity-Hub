"""Reporting content: the rules every report goes through.

A verified member may report content that isn't theirs, once per item: the database's
unique constraint (`one_abuse_report_per_member_per_target`) decides, so two requests at
once give one report and one AlreadyReported, never two reports or an error page.
"""

from datetime import datetime

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Model

from accounts.access import ensure_can_contribute
from accounts.limits import lock_member

from . import strings
from .models import Report


class AlreadyReported(Exception):
    """The member has already reported this content."""


def report_content(
    reporter, target: Model, *, reason: str, details: str = "", now: datetime | None = None
) -> Report:
    """Report `target` (a post, comment, showcase, review or guide) for abuse as `reporter`,
    then run the automatic moderation rules (moderation.automatic) in the same transaction.

    Raises EmailNotVerified for an unverified member (AccountRestricted for a restricted
    one), PermissionDenied for their own content, AlreadyReported for a second report of the
    same content, and ValidationError for an unknown reason or over-long details. `now` is
    for tests.
    """
    ensure_can_contribute(reporter)
    if getattr(target, "author_id", None) == reporter.pk:
        raise PermissionDenied("Members can't report their own content.")
    report = Report(
        reporter=reporter, kind=Report.Kind.ABUSE, reason=reason, details=details, target=target
    )
    # The uniqueness rule is the database's, below, so a race can't slip past a check here.
    report.full_clean(validate_constraints=False)
    from moderation.automatic import after_report  # moderation needs reports

    with transaction.atomic():
        lock_member(reporter)  # one member's reports are counted one at a time
        try:
            with transaction.atomic():
                report.save()
        except IntegrityError:
            raise AlreadyReported from None
        _tell_received(reporter, target, now)
        after_report(report, now=now)
    return report


def _tell_received(reporter, target: Model, now) -> None:
    """Notify the reporter that their report arrived."""
    from moderation.services import label_of
    from notifications.models import Notification
    from notifications.services import notify

    from .targets import TARGETS, target_kind

    label = TARGETS[target_kind(target)].label
    notify(
        reporter,
        strings.RECEIVED_NOTICE.format(label=label, title=label_of(target)),
        kind=Notification.Kind.REPORT_RECEIVED,
        url=target.get_absolute_url(),
        now=now,
    )


def has_reported(reporter, target: Model) -> bool:
    """Whether `reporter` has already reported `target` for abuse."""
    return reported_ids(reporter, type(target), [target.pk]) == {target.pk}


def reported_ids(reporter, model: type[Model], ids) -> set[int]:
    """Which of `model`'s `ids` `reporter` has reported for abuse (none for a visitor)."""
    if not getattr(reporter, "is_authenticated", False):
        return set()
    return set(
        Report.objects.filter(
            reporter=reporter,
            kind=Report.Kind.ABUSE,
            content_type=ContentType.objects.get_for_model(model),
            object_id__in=list(ids),
        ).values_list("object_id", flat=True)
    )
