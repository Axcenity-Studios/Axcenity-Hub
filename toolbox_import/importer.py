"""Moving a Toolbox database into the Hub: `run_import()`.

A dry run and an apply take the same path. The whole import runs inside one transaction and
every check runs against what it wrote (toolbox_import.checks). A dry run always rolls the
transaction back. An apply commits only when no account collides, every check passes and
nothing raised; otherwise it rolls back too, so a failed apply leaves no imported row, and
its `ImportRun` is then saved on its own with status "failed" and the report. Fix the cause
and apply again.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC
from pathlib import Path

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.db import models, transaction
from django.db.models.deletion import Collector
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from accounts.models import DownloadPreferences, Profile
from api import tokens
from api.models import ApiToken
from catalog.models import Asset, SavedAsset, StatusChange, Tag
from packs.models import Pack, PackItem, new_share_token

from .models import ImportedRow, ImportRun
from .plan import Decision, Outcome, plan_accounts
from .report import Report
from .source import Source, check_integrity, check_schema, file_sha256, tables

TOKEN_NAME = "Toolbox token"

# Each table's foreign keys: the column and the table it points into.
FOREIGN_KEYS: dict[str, dict[str, str]] = {
    "asset tags": {"asset_id": "assets", "tag_id": "tags"},
    "library entries": {"user_id": "users", "asset_id": "assets"},
    "status changes": {"entry_id": "library entries", "changed_by_id": "users"},
    "packs": {"owner_id": "users", "copied_from_id": "packs"},
    "pack tags": {"pack_id": "packs", "tag_id": "tags"},
    "pack items": {"pack_id": "packs", "saved_asset_id": "library entries"},
    "download preferences": {"user_id": "users"},
    "API tokens": {"user_id": "users"},
}


def models_by_table() -> dict[str, type[models.Model]]:
    """The Hub model each source table goes into."""
    return {
        "users": get_user_model(),
        "tags": Tag,
        "assets": Asset,
        "asset tags": Asset.tags.through,
        "library entries": SavedAsset,
        "status changes": StatusChange,
        "packs": Pack,
        "pack tags": Pack.tags.through,
        "pack items": PackItem,
        "download preferences": DownloadPreferences,
        "API tokens": ApiToken,
    }


def source_key(table: str, row: dict) -> str:
    """How the import names a source row. A token is named by its owner: its primary key
    is the key itself, which never leaves the source."""
    if table == "API tokens":
        return f"user:{row['user_id']}"
    return str(row["id"])


def label(model: type[models.Model]) -> str:
    """A model's label as `ImportedRow.model` stores it ("catalog.Asset_tags")."""
    return model._meta.label


def convert(field: models.Field, raw):
    """A source column's raw SQLite value as the Hub field holds it."""
    if raw is None:
        return None
    if isinstance(field, models.DateTimeField):
        value = parse_datetime(raw) if isinstance(raw, str) else raw
        if value is not None and timezone.is_naive(value):
            value = value.replace(tzinfo=UTC)
        return value
    if isinstance(field, models.JSONField):
        return json.loads(raw) if isinstance(raw, str) else raw
    if isinstance(field, models.BooleanField):
        return bool(raw)
    return raw


def fingerprint(model: type[models.Model], pk: int) -> str:
    """The SHA-256 of a stored row's values (missing rows hash as None)."""
    values = model._base_manager.filter(pk=pk).values().first()
    encoded = json.dumps(values, sort_keys=True, default=str)
    return hashlib.sha256(encoded.encode()).hexdigest()


@dataclass
class SourceData:
    """Everything read from the source, once."""

    rows: dict[str, list[dict]]
    verified_emails: dict[int, set[str]]
    rights: set[int]

    @property
    def token_keys(self) -> frozenset[str]:
        return frozenset(row["key"] for row in self.rows["API tokens"])


def read(source: Source) -> SourceData:
    """Every table the import reads, with the source's verified emails and rights."""
    return SourceData(
        rows={table.key: source.rows(table) for table in tables()},
        verified_emails=source.verified_emails(),
        rights=source.user_rights(),
    )


def left_behind(data: SourceData, decisions: list[Decision]) -> dict[str, set[str]]:
    """The source rows that stay behind, by table: an account that isn't imported, and every
    row with a required foreign key into a row that stays behind (an entry's status changes,
    a pack's items and tags, an item holding a left-behind entry). An optional key (who made
    a status change, the pack a pack was copied from) is cleared instead."""
    gone = {"users": {str(d.source_id) for d in decisions if not d.imported}}
    model_for = models_by_table()
    for table in tables():
        if table.key == "users":
            continue
        required = {
            column: parent
            for column, parent in FOREIGN_KEYS.get(table.key, {}).items()
            if not _column_nullable(model_for[table.key], column)
        }
        gone[table.key] = {
            source_key(table.key, row)
            for row in data.rows[table.key]
            if any(
                str(row[column]) in gone.get(parent, set()) for column, parent in required.items()
            )
        }
    return gone


def _column_nullable(model, column: str) -> bool:
    return next(f.null for f in model._meta.local_concrete_fields if f.column == column)


class Unmappable(Exception):
    """A row's required foreign key points to a row that didn't come across."""


class Importer:
    """Writes the source's rows into the Hub and remembers what became of each.

    `maps[table][source key]` is the Hub row's primary key; `actions` says whether it was
    created or matched; `overrides` holds the values a created row deliberately doesn't
    share with its source row (a renamed account, a pack's new slug).
    """

    def __init__(self, data: SourceData, decisions: list[Decision]):
        self.data = data
        self.decisions = decisions
        self.models = models_by_table()
        self.behind = left_behind(data, decisions)
        self.maps: dict[str, dict[str, int]] = {table.key: {} for table in tables()}
        self.actions: dict[str, dict[str, str]] = {table.key: {} for table in tables()}
        self.overrides: dict[str, dict[str, dict]] = {table.key: {} for table in tables()}
        self.extra: list[tuple[type[models.Model], int]] = []  # created alongside (profiles)
        self.collisions: list[str] = []
        self.notes: list[str] = []

    # ---- recording ----

    def _record(self, table: str, key: str, pk: int, action: str, overrides=None) -> None:
        self.maps[table][key] = pk
        self.actions[table][key] = action
        if overrides:
            self.overrides[table][key] = overrides

    def mapped(self, table: str, source_pk) -> int | None:
        if source_pk is None:
            return None
        return self.maps[table].get(str(source_pk))

    # ---- building rows ----

    def values(self, table: str, row: dict) -> dict:
        """The Hub field values for a source row, foreign keys mapped (Unmappable when a
        required one can't be)."""
        model = self.models[table]
        out = {}
        for field in model._meta.local_concrete_fields:
            if field.primary_key:
                continue
            raw = row[field.column]
            if field.column in FOREIGN_KEYS.get(table, {}):
                target = self.mapped(FOREIGN_KEYS[table][field.column], raw)
                if target is None and raw is not None and not field.null:
                    raise Unmappable(f"{table} row {source_key(table, row)}: {field.column}={raw}")
                out[field.attname] = target
            else:
                out[field.attname] = convert(field, raw)
        return out

    def create(self, table: str, row: dict, **overrides) -> models.Model:
        model = self.models[table]
        values = self.values(table, row)
        values.update(overrides)
        instance = model(**values)
        instance.save()
        # auto_now and auto_now_add fields take the source's times, not the import's.
        stamped = {
            field.attname: values[field.attname]
            for field in model._meta.local_concrete_fields
            if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False)
        }
        if stamped:
            model._base_manager.filter(pk=instance.pk).update(**stamped)
        self._record(
            table, source_key(table, row), instance.pk, ImportedRow.Action.CREATED, overrides
        )
        return instance

    def rows(self, table: str):
        """The source rows of `table` that come across."""
        behind = self.behind.get(table, set())
        return [row for row in self.data.rows[table] if source_key(table, row) not in behind]

    # ---- the import ----

    def run(self) -> None:
        self.users()
        self.tags()
        self.assets()
        self.links("asset tags", "asset_id", "tag_id")
        self.entries()
        self.each("status changes")
        self.packs()
        self.links("pack tags", "pack_id", "tag_id")
        self.each("pack items")
        self.preferences()
        self.api_tokens()

    def users(self) -> None:
        rows = {row["id"]: row for row in self.data.rows["users"]}
        for decision in self.decisions:
            row = rows[decision.source_id]
            if decision.outcome == Outcome.MERGE:
                self._record(
                    "users", str(row["id"]), decision.hub_user_id, ImportedRow.Action.MATCHED
                )
                continue
            if decision.outcome != Outcome.CREATE:
                continue
            overrides = {
                "username": decision.hub_username,
                "email": decision.email,
                "is_staff": False,
                "is_superuser": False,
            }
            user = self.create("users", row, **overrides)
            if row["is_staff"] or row["is_superuser"] or row["id"] in self.data.rights:
                self.notes.append(
                    f"{row['username']} had staff rights, groups or permissions in the "
                    "Toolbox; the Hub account has none."
                )
            profile = Profile.objects.get_or_create(user=user)[0]
            profile.must_verify_email = not decision.email_verified
            profile.save(update_fields=["must_verify_email"])
            self.extra.append((Profile, profile.pk))
            if decision.email:
                address = EmailAddress.objects.create(
                    user=user,
                    email=decision.email,
                    primary=True,
                    verified=decision.email_verified,
                )
                self.extra.append((EmailAddress, address.pk))

    def tags(self) -> None:
        for row in self.rows("tags"):
            existing = Tag.objects.filter(name=row["name"]).first()
            if existing:
                self._record("tags", str(row["id"]), existing.pk, ImportedRow.Action.MATCHED)
            else:
                self.create("tags", row)

    def assets(self) -> None:
        for row in self.rows("assets"):
            existing = Asset.objects.filter(
                provider=row["provider"], external_id=row["external_id"]
            ).first()
            if existing:
                self._record("assets", str(row["id"]), existing.pk, ImportedRow.Action.MATCHED)
            else:
                self.create("assets", row)

    def links(self, table: str, owner: str, other: str) -> None:
        """A many-to-many table: an existing link is matched, a missing one made."""
        through = self.models[table]
        for row in self.rows(table):
            try:
                values = self.values(table, row)
            except Unmappable:
                continue  # the counts report it
            existing = through.objects.filter(
                **{owner: values[owner], other: values[other]}
            ).first()
            if existing:
                self._record(table, str(row["id"]), existing.pk, ImportedRow.Action.MATCHED)
            else:
                self.create(table, row)

    def entries(self) -> None:
        for row in self.rows("library entries"):
            try:
                values = self.values("library entries", row)
            except Unmappable:
                continue
            existing = SavedAsset.objects.filter(
                user_id=values["user_id"], asset_id=values["asset_id"]
            ).first()
            if existing:
                self._record(
                    "library entries", str(row["id"]), existing.pk, ImportedRow.Action.MATCHED
                )
                self.notes.append(
                    f"Library entry {row['id']} (status {row['status']}, rating "
                    f"{row['rating'] or 'none'}, notes {row['notes']!r}) matched the Hub "
                    f"member's own entry {existing.pk}, which is kept as it is."
                )
            else:
                self.create("library entries", row)

    def each(self, table: str) -> None:
        """Create every row of `table` whose required foreign keys came across."""
        for row in self.rows(table):
            try:
                self.create(table, row)
            except Unmappable:
                continue

    def packs(self) -> None:
        for row in self.rows("packs"):
            overrides: dict = {"copied_from_id": None}  # set once every pack exists
            if Pack.objects.filter(slug=row["slug"]).exists():
                overrides["slug"] = Pack.objects.free_slug(row["title"])
                self.notes.append(
                    f"Pack {row['id']}'s slug {row['slug']!r} is taken in the Hub; it's "
                    f"{overrides['slug']!r} now."
                )
            token = row["share_token"]
            if token and Pack.objects.filter(share_token=token).exists():
                overrides["share_token"] = new_share_token()
                self.notes.append(
                    f"Pack {row['id']}'s share link clashed with a Hub pack's; it has a new "
                    "one, so the old link no longer opens it."
                )
            try:
                self.create("packs", row, **overrides)
            except Unmappable:
                continue
        for row in self.rows("packs"):
            pk = self.mapped("packs", row["id"])
            original = self.mapped("packs", row["copied_from_id"])
            if pk is not None:
                overrides = self.overrides["packs"].get(str(row["id"]), {})
                if original is not None:
                    Pack.objects.filter(pk=pk).update(copied_from_id=original)
                    overrides.pop("copied_from_id", None)
                elif row["copied_from_id"] is not None:
                    self.notes.append(
                        f"Pack {row['id']} was copied from pack {row['copied_from_id']}, "
                        "which isn't imported; it no longer names its original."
                    )
                if overrides:
                    self.overrides["packs"][str(row["id"])] = overrides
                else:
                    self.overrides["packs"].pop(str(row["id"]), None)

    def preferences(self) -> None:
        for row in self.rows("download preferences"):
            user_id = self.mapped("users", row["user_id"])
            existing = DownloadPreferences.objects.filter(user_id=user_id).first()
            if existing:
                self._record(
                    "download preferences", str(row["id"]), existing.pk, ImportedRow.Action.MATCHED
                )
                self.notes.append(
                    f"Download preferences {row['id']} matched the Hub member's own, which "
                    "are kept as they are."
                )
            else:
                self.create("download preferences", row)

    def api_tokens(self) -> None:
        for row in self.rows("API tokens"):
            user_id = self.mapped("users", row["user_id"])
            if user_id is None:
                continue
            if ApiToken.objects.filter(user_id=user_id).count() >= ApiToken.LIMIT_PER_MEMBER:
                self.collisions.append(
                    f"Toolbox user {row['user_id']}'s API token would pass the Hub's limit "
                    f"of {ApiToken.LIMIT_PER_MEMBER} tokens; revoke one of theirs first."
                )
                continue
            key = row["key"]
            token = ApiToken.objects.create(
                user_id=user_id,
                name=TOKEN_NAME,
                prefix=key[: tokens.PREFIX_LENGTH - len(tokens.KEY_PREFIX)],
                digest=tokens.digest(key),
            )
            ApiToken.objects.filter(pk=token.pk).update(
                created=convert(ApiToken._meta.get_field("created"), row["created"])
            )
            self._record(
                "API tokens", source_key("API tokens", row), token.pk, ImportedRow.Action.CREATED
            )

    # ---- the record ----

    def created(self) -> list[tuple[type[models.Model], int]]:
        """Every Hub row the import created, alongside rows included."""
        found = [
            (self.models[table], pk)
            for table, actions in self.actions.items()
            for key, action in actions.items()
            if action == ImportedRow.Action.CREATED
            for pk in [self.maps[table][key]]
        ]
        return found + self.extra

    def record(self, run: ImportRun) -> None:
        """Save an ImportedRow for every row created or matched, with each created row's
        fingerprint. Anything else a delete of the created rows would reach now (a row a
        signal made alongside) is recorded as created too: it exists only because of them."""
        created = self.created()
        known = {(label(model), pk) for model, pk in created}
        for model, pk in cascade(created).rows:
            if (label(model), pk) not in known:
                created.append((model, pk))
                known.add((label(model), pk))
        rows = []
        created_keys = {
            (label(self.models[table]), self.maps[table][key]): key
            for table, actions in self.actions.items()
            for key, action in actions.items()
            if action == ImportedRow.Action.CREATED
        }
        for model, pk in created:
            rows.append(
                ImportedRow(
                    run=run,
                    model=label(model),
                    hub_pk=pk,
                    source_key=created_keys.get((label(model), pk), ""),
                    action=ImportedRow.Action.CREATED,
                    fingerprint=fingerprint(model, pk),
                )
            )
        for table, actions in self.actions.items():
            for key, action in actions.items():
                if action == ImportedRow.Action.MATCHED:
                    rows.append(
                        ImportedRow(
                            run=run,
                            model=label(self.models[table]),
                            source_key=key,
                            hub_pk=self.maps[table][key],
                            action=action,
                        )
                    )
        ImportedRow.objects.bulk_create(rows)


@dataclass
class Cascade:
    """What deleting some rows would reach: every row deleted with them, every row a
    SET_NULL would change, and the rows a PROTECT or RESTRICT would refuse."""

    rows: list[tuple[type[models.Model], int]]
    updated: list[tuple[type[models.Model], int]]
    blocked: list[tuple[type[models.Model], int]]


def staged_delete(targets: list[tuple[type[models.Model], int]]) -> Cascade:
    """Delete `targets` in reverse order, one model at a time, and say what each delete
    reached (Django's Collector with `force_collection`, so no row hides in a fast delete).

    Reverse order deletes what depends on a row before the row itself (a library entry
    before the asset it PROTECTs), so only a row outside `targets` can block a delete. A
    blocked stage is skipped and reported.
    """
    from django.db.models.deletion import ProtectedError, RestrictedError

    stages: list[tuple[type[models.Model], list[int]]] = []
    for model, pk in reversed(targets):
        if stages and stages[-1][0] is model:
            stages[-1][1].append(pk)
        else:
            stages.append((model, [pk]))
    reach = Cascade([], [], [])
    for model, pks in stages:
        objs = list(model._base_manager.filter(pk__in=pks))
        if not objs:
            continue  # deleted with an earlier stage
        collector = Collector(using="default", force_collection=True)
        try:
            collector.collect(objs)
        except (ProtectedError, RestrictedError) as error:
            blocking = (
                error.protected_objects
                if isinstance(error, ProtectedError)
                else error.restricted_objects
            )
            reach.blocked.extend((type(obj), obj.pk) for obj in blocking)
            continue
        reach.rows.extend(
            (m, obj.pk) for m, instances in collector.data.items() for obj in instances
        )
        for queryset in collector.fast_deletes:  # none with force_collection; kept to be sure
            reach.rows.extend((queryset.model, pk) for pk in queryset.values_list("pk", flat=True))
        for batches in collector.field_updates.values():
            for batch in batches:
                reach.updated.extend((type(obj), obj.pk) for obj in batch)
        collector.delete()
    return reach


class _Undo(Exception):
    pass


def cascade(targets: list[tuple[type[models.Model], int]]) -> Cascade:
    """What deleting `targets` would reach, without deleting anything: staged_delete() in a
    savepoint that's always rolled back."""
    try:
        with transaction.atomic():
            reach = staged_delete(targets)
            raise _Undo
    except _Undo:
        return reach


class _Discard(Exception):
    """Roll the import's transaction back (a dry run, or an apply that can't go ahead)."""


def run_import(
    path: Path,
    *,
    apply: bool = False,
    renames: dict[str, str] | None = None,
    skips: set[str] | None = None,
) -> Report:
    """Import the Toolbox database at `path`: a dry run unless `apply`.

    `renames` gives Toolbox accounts a new Hub username (Toolbox username -> new one);
    `skips` leaves Toolbox accounts, and everything they own, behind. Both are the
    operator's answer to a collision. Raises SourceError when the file can't be read at
    all; everything else is in the returned Report.
    """
    from . import checks  # the checks read the importer's maps

    path = Path(path)
    report = Report(source=str(path), dry_run=not apply)
    data = None
    with Source(path) as source:
        report.source_sha256 = file_sha256(path)
        report.mismatches.extend(check_schema(source))
        if not report.mismatches:  # the tables can be read
            report.mismatches.extend(check_integrity(source))
            data = read(source)
    if data is None:
        return _finish(report, apply, None)
    report.secrets = data.token_keys

    decisions = plan_accounts(
        data.rows["users"],
        verified_emails=data.verified_emails,
        renames=renames or {},
        skips=skips or set(),
    )
    report.accounts = [
        {"toolbox": d.username, "outcome": d.outcome, "hub": d.hub_username, "reason": d.reason}
        for d in decisions
    ]
    report.collisions.extend(
        f"{d.username}: {d.reason}" for d in decisions if d.outcome == Outcome.COLLISION
    )
    usernames = {row["username"] for row in data.rows["users"]}
    for option, names in (("--rename", renames or {}), ("--skip", skips or set())):
        report.collisions.extend(
            f"{option} names {name!r}, which isn't a Toolbox account."
            for name in sorted(names)
            if name not in usernames
        )
    try:
        with transaction.atomic():
            run = None
            if apply:
                if still := ImportRun.objects.filter(status=ImportRun.Status.APPLIED).first():
                    report.error = (
                        f"Run {still.pk} is still applied. Roll it back "
                        f"(--rollback {still.pk}) before applying again."
                    )
                    raise _Discard
                run = ImportRun.objects.create(
                    source=str(path),
                    source_sha256=report.source_sha256,
                    status=ImportRun.Status.APPLIED,
                )
            importer = Importer(data, decisions)
            importer.run()
            report.collisions.extend(importer.collisions)
            report.notes.extend(importer.notes)
            counts, mismatches = checks.verify(data, decisions, importer)
            report.counts = counts
            report.mismatches.extend(mismatches)
            if not apply or not report.ok:
                raise _Discard
            importer.record(run)
            report.status = "applied"
            report.run_id = run.pk
            run.finished = timezone.now()
            run.report = report.as_dict()
            run.save(update_fields=["finished", "report"])
    except _Discard:
        pass
    except Exception as error:  # anything unexpected: nothing of the import stays
        report.error = f"{type(error).__name__}: {error}"
    return _finish(report, apply, report.run_id)


def _finish(report: Report, apply: bool, run_id: int | None) -> Report:
    if not apply:
        report.status = "dry run"
    elif run_id is None:
        report.status = "failed"
        run = ImportRun.objects.create(
            source=report.source,
            source_sha256=report.source_sha256,
            status=ImportRun.Status.FAILED,
            finished=timezone.now(),
        )
        report.run_id = run.pk
        run.report = report.as_dict()
        run.save(update_fields=["report"])
    return report
