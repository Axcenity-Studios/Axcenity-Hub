"""Demo abuse reports for trying the moderation queue on a development server.

    uv run python manage.py seed_moderation_demo

Runs `seed_forum_demo` and `seed_showcase_demo` first (their posts, comments and showcases,
and `seed_team_demo`'s members; each idempotent), then has the demo members report some of
that content, so the queue has posts, comments and showcases waiting, some with several
reports and reasons:

- the 5 newest demo posts: 1 to 3 reports each;
- 2 comments and 2 showcases: 1 report each.

A member never reports their own content, and reports a given item once (as the report page
allows). It records no moderation action and makes nobody a moderator: moderating needs an
admin with the `moderation.moderate` permission, such as a superuser from `createsuperuser`.
It refuses to run unless DEBUG is on and never changes what exists: running it again adds
nothing. Nothing is deleted.
"""

import io

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from forums.models import Comment, ForumPost
from projects.management.commands.seed_team_demo import MEMBERS
from reports.models import Report
from showcases.models import Showcase

R = Report.Reason
# The reasons given, in turn, for each item's reports.
REASONS = (R.SPAM, R.OFF_TOPIC, R.ABUSE, R.SPAM, R.OTHER)
DETAILS = {R.OTHER: "Copied from another member's showcase without credit."}


class Command(BaseCommand):
    help = "Create demo abuse reports for trying the moderation queue (development only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "seed_moderation_demo runs only with DEBUG on (a development server)."
            )
        quiet = io.StringIO()  # their own progress isn't this command's
        call_command("seed_forum_demo", stdout=quiet)
        call_command("seed_showcase_demo", stdout=quiet)
        User = get_user_model()
        people = list(User.objects.filter(username__in=MEMBERS).order_by("username"))
        demo = [p.pk for p in people]
        items = [
            *[(post, 1 + n % 3) for n, post in enumerate(
                ForumPost.objects.filter(author__in=demo).order_by("-created", "-pk")[:5]
            )],
            *[(comment, 1) for comment in Comment.objects.filter(author__in=demo).order_by("pk")[:2]],
            *[(showcase, 1) for showcase in
              Showcase.objects.filter(author__in=demo).order_by("-created", "-pk")[:2]],
        ]  # fmt: skip
        made = 0
        with transaction.atomic():
            for index, (content, wanted) in enumerate(items):
                reporters = [p for p in people if p.pk != content.author_id]
                for n in range(wanted):
                    reporter = reporters[(index + n) % len(reporters)]
                    reason = REASONS[(index + n) % len(REASONS)]
                    _, created = Report.objects.get_or_create(
                        reporter=reporter,
                        kind=Report.Kind.ABUSE,
                        content_type=ContentType.objects.get_for_model(type(content)),
                        object_id=content.pk,
                        defaults={"reason": reason, "details": DETAILS.get(reason, "")},
                    )
                    made += created
        self.stdout.write(
            f"Created {made} reports" if made else "Reports already exist: left as they are"
        )
