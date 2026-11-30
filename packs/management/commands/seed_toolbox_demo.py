"""Load the Toolbox's demo members, libraries and packs, offline (packs.demo.seed_demo()).

    uv run python manage.py seed_toolbox_demo

Development only: it refuses to run unless DEBUG is on, because the demo password is
published. Safe to run again: it adds only what's missing and puts the demo packs back.
The demo members get no staff, superuser, group or permission.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from packs.demo import DEMO_PASSWORD, seed_demo


class Command(BaseCommand):
    help = (
        "Load the Toolbox's demo members, their libraries and public packs from the offline "
        "snapshot (development only)."
    )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_toolbox_demo runs only with DEBUG on (a development server).")
        report = seed_demo()
        self.stdout.write(
            f"Created {report.users} users, {report.assets} assets, {report.entries} library "
            f"entries, {report.packs} packs and {report.items} pack items "
            "(anything already there was kept)."
        )
        emails = ", ".join(f"{name}@example.com" for name in report.usernames)
        self.stdout.write(
            self.style.SUCCESS(f"Sign in as {emails}, each with the password {DEMO_PASSWORD}.")
        )
