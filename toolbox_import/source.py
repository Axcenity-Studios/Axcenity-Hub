"""Reading a standalone Toolbox database, read-only.

The file is opened with SQLite's `mode=ro`, so nothing here can write to it: the
standalone Toolbox keeps running on it, unchanged, until cut-over. Before anything is read,
`check_schema` compares its tables and columns with the Hub's copies of the Toolbox's
models (they must be the same fields) and `check_integrity` asks SQLite whether the file is
sound and every foreign key points somewhere.
"""

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from django.contrib.auth import get_user_model

from accounts.models import DownloadPreferences
from catalog.models import Asset, SavedAsset, StatusChange, Tag
from packs.models import Pack, PackItem


class SourceError(Exception):
    """The Toolbox database can't be read at all. `str()` says why."""


# DRF's token table (rest_framework.authtoken), which the Hub doesn't install.
TOKEN_TABLE = "authtoken_token"
TOKEN_COLUMNS = ("key", "created", "user_id")
# allauth's address table: absent from today's Toolbox, which never verifies an email.
# When a source has it, its verified rows are the only emails that count as verified.
EMAIL_TABLE = "account_emailaddress"


@dataclass(frozen=True)
class Table:
    """One source table the import reads: its name and the columns it must have."""

    key: str  # what the report calls it
    name: str
    columns: tuple[str, ...]


def _model_table(key: str, model) -> Table:
    columns = tuple(field.column for field in model._meta.local_concrete_fields)
    return Table(key, model._meta.db_table, columns)


def _link_table(key: str, field) -> Table:
    through = field.remote_field.through
    return _model_table(key, through)


def tables() -> tuple[Table, ...]:
    """Every source table the import reads, in import order, with its expected columns."""
    user = get_user_model()
    return (
        _model_table("users", user),
        _model_table("tags", Tag),
        _model_table("assets", Asset),
        _link_table("asset tags", Asset._meta.get_field("tags")),
        _model_table("library entries", SavedAsset),
        _model_table("status changes", StatusChange),
        _model_table("packs", Pack),
        _link_table("pack tags", Pack._meta.get_field("tags")),
        _model_table("pack items", PackItem),
        _model_table("download preferences", DownloadPreferences),
        Table("API tokens", TOKEN_TABLE, TOKEN_COLUMNS),
    )


def file_sha256(path: Path) -> str:
    """The SHA-256 of the file at `path`."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Source:
    """A Toolbox database opened read-only."""

    def __init__(self, path: Path):
        self.path = Path(path)
        if not self.path.is_file():
            raise SourceError(f"There's no file at {self.path}.")
        uri = f"file:{quote(str(self.path.resolve()))}?mode=ro"
        try:
            self.connection = sqlite3.connect(uri, uri=True)
            self.connection.row_factory = sqlite3.Row
            self.connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
        except sqlite3.DatabaseError as error:
            raise SourceError(f"{self.path} isn't a readable SQLite database ({error}).") from error

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "Source":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def table_names(self) -> set[str]:
        rows = self.connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        return {row[0] for row in rows}

    def columns(self, table: str) -> list[str]:
        return [row[1] for row in self.connection.execute(f'PRAGMA table_info("{table}")')]

    def rows(self, table: Table) -> list[dict]:
        """Every row of `table`, its expected columns only, in primary-key order."""
        columns = ", ".join(f'"{column}"' for column in table.columns)
        order = '"key"' if table.name == TOKEN_TABLE else '"id"'
        query = f'SELECT {columns} FROM "{table.name}" ORDER BY {order}'
        return [dict(row) for row in self.connection.execute(query)]

    def count(self, table: Table) -> int:
        return self.connection.execute(f'SELECT count(*) FROM "{table.name}"').fetchone()[0]

    def verified_emails(self) -> dict[int, set[str]]:
        """Each source user's verified addresses, lower-cased, from allauth's table when the
        source has one; empty otherwise (the Toolbox never verifies an email)."""
        if EMAIL_TABLE not in self.table_names():
            return {}
        verified: dict[int, set[str]] = {}
        query = f'SELECT user_id, email FROM "{EMAIL_TABLE}" WHERE verified'
        for user_id, email in self.connection.execute(query):
            verified.setdefault(user_id, set()).add(normalize_email(email))
        return verified

    def user_rights(self) -> set[int]:
        """Source users with any group or permission (never carried into the Hub)."""
        names = self.table_names()
        found: set[int] = set()
        for table in ("auth_user_groups", "auth_user_user_permissions"):
            if table in names:
                found |= {
                    row[0] for row in self.connection.execute(f'SELECT user_id FROM "{table}"')
                }
        return found


def normalize_email(email: str | None) -> str:
    """An address as the Hub compares it: trimmed and lower-cased ("" for none)."""
    return (email or "").strip().lower()


def check_schema(source: Source) -> list[str]:
    """What differs between the source's tables and the Hub's models: a missing table, or a
    column one side has and the other doesn't. Empty when they match."""
    problems = []
    present = source.table_names()
    for table in tables():
        if table.name not in present:
            problems.append(f"The source has no {table.name} table ({table.key}).")
            continue
        have, want = set(source.columns(table.name)), set(table.columns)
        for column in sorted(want - have):
            problems.append(f"{table.name} has no {column} column.")
        for column in sorted(have - want):
            problems.append(f"{table.name} has a {column} column the Hub doesn't keep.")
    return problems


def check_integrity(source: Source) -> list[str]:
    """SQLite's own checks on the source: the file is sound, and every foreign key points to
    a row that exists. Empty when both pass."""
    problems = []
    result = [row[0] for row in source.connection.execute("PRAGMA integrity_check")]
    if result != ["ok"]:
        problems.extend(f"SQLite integrity check: {line}" for line in result)
    for table, rowid, parent, _ in source.connection.execute("PRAGMA foreign_key_check"):
        problems.append(f"{table} row {rowid} points to a missing {parent} row.")
    return problems
