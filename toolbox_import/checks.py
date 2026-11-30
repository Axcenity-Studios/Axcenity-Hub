"""The import's checks, run against what it wrote, inside its transaction: `verify()`.

Three independent kinds, each reporting every problem it finds by name:

- **Counts**, for every table, empty ones included: the source's rows, minus those left
  behind with an account that isn't imported, must all be in the Hub.
- **Integrity**: every created Hub row holds its source row's values (foreign keys mapped;
  the deliberate differences the import notes, such as a pack's new slug, allowed for), a
  matched row is the same thing (the same asset, the same member's entry), a created
  account keeps its password hash and gets no staff rights, and a token's digest is its
  key's SHA-256. On SQLite, the Hub's own foreign keys are checked too.
- **Ownership**: a pack item's library entry belongs to the pack's owner, in the Toolbox
  and in the Hub. A foreign key can be perfectly sound and still point at another member's
  entry, so this runs whatever the other two find.
"""

from django.db import connection

from api import tokens

from .importer import FOREIGN_KEYS, Importer, SourceData, convert, source_key
from .models import ImportedRow
from .plan import Decision, Outcome
from .report import Count
from .source import tables

# What makes a matched row the same thing as its source row.
IDENTITY: dict[str, tuple[str, ...]] = {
    "tags": ("name",),
    "assets": ("provider", "external_id"),
    "asset tags": ("asset_id", "tag_id"),
    "library entries": ("user_id", "asset_id"),
    "pack tags": ("pack_id", "tag_id"),
    "download preferences": ("user_id",),
}


def verify(data: SourceData, decisions: list[Decision], importer: Importer):
    """The counts for every table and every mismatch the checks find."""
    counts = count_rows(data, importer)
    mismatches = [
        f"{count.table}: {count.expected} expected, {count.imported} in the Hub."
        for count in counts
        if not count.matches
    ]
    mismatches += check_rows(data, decisions, importer)
    mismatches += check_ownership(data, importer)
    mismatches += check_hub_foreign_keys()
    return counts, mismatches


def _existing(model, pks) -> set[int]:
    return set(model._base_manager.filter(pk__in=set(pks)).values_list("pk", flat=True))


def count_rows(data: SourceData, importer: Importer) -> list[Count]:
    counts = []
    for table in tables():
        mapped = importer.maps[table.key]
        existing = _existing(importer.models[table.key], mapped.values())
        counts.append(
            Count(
                table=table.key,
                source=len(data.rows[table.key]),
                left_behind=len(importer.behind[table.key]),
                imported=sum(1 for pk in mapped.values() if pk in existing),
            )
        )
    return counts


def _expected(table: str, row: dict, importer: Importer) -> dict:
    """The values a created Hub row should hold for `row`."""
    model = importer.models[table]
    expected = {}
    for field in model._meta.local_concrete_fields:
        if field.primary_key:
            continue
        raw = row[field.column]
        if field.column in FOREIGN_KEYS.get(table, {}):
            expected[field.attname] = importer.mapped(FOREIGN_KEYS[table][field.column], raw)
        else:
            expected[field.attname] = convert(field, raw)
    expected.update(importer.overrides[table].get(source_key(table, row), {}))
    return expected


def _compare(table: str, key: str, hub: dict, expected: dict, fields) -> list[str]:
    return [
        f"{table} row {key}: {name} is {hub.get(name)!r} in the Hub, "
        f"{expected.get(name)!r} expected."
        for name in fields
        if hub.get(name) != expected.get(name)
    ]


def check_rows(data: SourceData, decisions: list[Decision], importer: Importer) -> list[str]:
    problems = []
    merged = {str(d.source_id): d.hub_user_id for d in decisions if d.outcome == Outcome.MERGE}
    for table in tables():
        model = importer.models[table.key]
        mapped = importer.maps[table.key]
        stored = {
            values["id"]: values
            for values in model._base_manager.filter(pk__in=set(mapped.values())).values()
        }
        for row in data.rows[table.key]:
            key = source_key(table.key, row)
            if key not in mapped or mapped[key] not in stored:
                continue  # the counts report it
            hub = stored[mapped[key]]
            action = importer.actions[table.key][key]
            if table.key == "users" and action == ImportedRow.Action.MATCHED:
                if hub["id"] != merged.get(key):
                    problems.append(f"users row {key}: merged into the wrong Hub account.")
                continue
            if table.key == "API tokens":
                expected = {
                    "user_id": importer.mapped("users", row["user_id"]),
                    "digest": tokens.digest(row["key"]),
                    "created": convert(model._meta.get_field("created"), row["created"]),
                }
                problems += _compare(table.key, key, hub, expected, expected)
                continue
            expected = _expected(table.key, row, importer)
            if action == ImportedRow.Action.MATCHED:
                problems += _compare(table.key, key, hub, expected, IDENTITY[table.key])
            else:
                problems += _compare(table.key, key, hub, expected, expected)
            if table.key == "users" and (hub["is_staff"] or hub["is_superuser"]):
                problems.append(f"users row {key}: the Hub account has staff rights.")
    return problems


def check_ownership(data: SourceData, importer: Importer) -> list[str]:
    """Every pack item's entry belongs to the pack's owner, in the source and in the Hub."""
    from packs.models import PackItem

    problems = []
    owners = {row["id"]: row["owner_id"] for row in data.rows["packs"]}
    entry_users = {row["id"]: row["user_id"] for row in data.rows["library entries"]}
    for row in data.rows["pack items"]:
        entry_user = entry_users.get(row["saved_asset_id"])
        if entry_user is not None and entry_user != owners.get(row["pack_id"]):
            problems.append(
                f"pack items row {row['id']} (Toolbox): its library entry "
                f"{row['saved_asset_id']} belongs to another member than pack "
                f"{row['pack_id']}'s owner."
            )
    items = PackItem.objects.filter(pk__in=importer.maps["pack items"].values()).values_list(
        "pk", "pack_id", "pack__owner_id", "saved_asset__user_id"
    )
    for pk, pack_id, owner_id, entry_user in items:
        if entry_user != owner_id:
            problems.append(
                f"pack item {pk} (Hub): its library entry belongs to another member than "
                f"pack {pack_id}'s owner."
            )
    return problems


def check_hub_foreign_keys() -> list[str]:
    """SQLite's foreign-key check on the Hub's database (PostgreSQL enforces them itself)."""
    if connection.vendor != "sqlite":
        return []
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA foreign_key_check")
        return [
            f"Hub {table} row {rowid} points to a missing {parent} row."
            for table, rowid, parent, _ in cursor.fetchall()
        ]
