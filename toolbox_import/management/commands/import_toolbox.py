"""manage.py import_toolbox: move a standalone Toolbox database into the Hub.

    import_toolbox PATH                      a dry run: the full import, checked, rolled back
    import_toolbox PATH --apply              the same, committed when every check passes
    import_toolbox PATH --rename old=new     a Toolbox account's new Hub username
    import_toolbox PATH --skip name          leave a Toolbox account and its rows behind
    import_toolbox --rollback RUN            delete what run RUN created, when that's safe

The source is opened read-only. The runbook: docs/architecture/toolbox-migration.md.
"""

from django.core.management.base import BaseCommand, CommandError

from toolbox_import.importer import run_import
from toolbox_import.rollback import RollbackRefused, rollback
from toolbox_import.source import SourceError


def rename(value: str) -> tuple[str, str]:
    old, sep, new = value.partition("=")
    if not sep or not old.strip() or not new.strip():
        raise ValueError
    return old.strip(), new.strip()


class Command(BaseCommand):
    help = "Import a standalone Toolbox database (a dry run unless --apply), or roll one back."

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?", help="The Toolbox's db.sqlite3.")
        parser.add_argument("--apply", action="store_true", help="Commit the import.")
        parser.add_argument(
            "--rename",
            action="append",
            default=[],
            type=rename,
            metavar="OLD=NEW",
            help="Give a Toolbox account a new username.",
        )
        parser.add_argument(
            "--skip",
            action="append",
            default=[],
            metavar="USERNAME",
            help="Leave a Toolbox account, and what it owns, behind.",
        )
        parser.add_argument(
            "--rollback", type=int, metavar="RUN", help="Delete what an applied run created."
        )

    def handle(self, *args, **options):
        if options["rollback"] is not None:
            if options["path"]:
                raise CommandError("--rollback takes a run number, not a path.")
            try:
                deleted = rollback(options["rollback"])
            except RollbackRefused as refused:
                for problem in refused.problems:
                    self.stderr.write(f"  - {problem}")
                raise CommandError(
                    f"Run {options['rollback']} wasn't rolled back; nothing changed."
                ) from refused
            self.stdout.write(f"Run {options['rollback']} rolled back: {deleted} rows deleted.")
            return
        if not options["path"]:
            raise CommandError("Give the Toolbox database's path, or --rollback RUN.")
        try:
            report = run_import(
                options["path"],
                apply=options["apply"],
                renames=dict(options["rename"]),
                skips=set(options["skip"]),
            )
        except SourceError as error:
            raise CommandError(str(error)) from error
        self.stdout.write("\n".join(report.lines()))
        if not report.ok:
            raise CommandError(
                "The import can't be applied as it stands; nothing was imported."
                if options["apply"]
                else "The dry run found problems; nothing was imported."
            )
        if not options["apply"]:
            self.stdout.write("\nDry run: nothing was imported. Add --apply to import.")
