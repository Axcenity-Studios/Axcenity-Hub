"""A fake standalone Toolbox database for the import's tests (tests/test_toolbox_import.py).

`ToolboxDB(path)` makes an SQLite file with the Toolbox's tables: the Hub's copies of its
models, created by Django's schema editor on a connection of their own, plus DRF's
`authtoken_token`. Its methods insert rows with plain SQL (foreign keys unchecked, so a test
can leave one dangling) and return the new row's id.
"""

import json
import sqlite3
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import connections
from django.db.backends.sqlite3.base import DatabaseWrapper

from accounts.models import DownloadPreferences
from catalog.models import Asset, SavedAsset, StatusChange, Tag
from packs.models import Pack, PackItem

WHEN = "2026-11-01 10:00:00"


class ToolboxDB:
    def __init__(self, path: Path):
        self.path = Path(path)
        settings = dict(connections["default"].settings_dict, NAME=str(self.path))
        connection = DatabaseWrapper(settings, alias="toolbox_source")
        models = (
            ContentType,
            Permission,
            Group,
            get_user_model(),
            Tag,
            Asset,
            SavedAsset,
            StatusChange,
            Pack,
            PackItem,
            DownloadPreferences,
        )
        with connection.schema_editor(atomic=False) as editor:
            for model in models:
                editor.create_model(model)
        connection.close()
        self.sql(
            'CREATE TABLE "authtoken_token" ("key" varchar(40) NOT NULL PRIMARY KEY, '
            '"created" datetime NOT NULL, "user_id" integer NOT NULL UNIQUE '
            'REFERENCES "auth_user" ("id"))'
        )

    def sql(self, statement: str, params=()) -> int:
        with sqlite3.connect(self.path) as db:
            cursor = db.execute(statement, params)
            return cursor.lastrowid

    def insert(self, table: str, **values) -> int:
        columns = ", ".join(f'"{name}"' for name in values)
        marks = ", ".join("?" for _ in values)
        params = [json.dumps(v) if isinstance(v, (list, dict)) else v for v in values.values()]
        return self.sql(f'INSERT INTO "{table}" ({columns}) VALUES ({marks})', params)

    # ---- rows ----

    def user(
        self,
        username: str,
        *,
        password: str = "!unusable",
        email: str = "",
        is_staff=False,
        is_superuser=False,
        is_active=True,
    ) -> int:
        return self.insert(
            "auth_user",
            username=username,
            password=password,
            email=email,
            first_name="",
            last_name="",
            is_staff=is_staff,
            is_superuser=is_superuser,
            is_active=is_active,
            date_joined=WHEN,
            last_login=None,
        )

    def verified_email(self, user_id: int, email: str, *, verified=True) -> int:
        """An allauth address row (today's Toolbox has none; a later one might)."""
        self.sql(
            'CREATE TABLE IF NOT EXISTS "account_emailaddress" ("id" integer PRIMARY KEY, '
            '"email" varchar(254), "verified" bool, "primary" bool, "user_id" integer)'
        )
        return self.insert(
            "account_emailaddress", email=email, verified=verified, primary=True, user_id=user_id
        )

    def tag(self, name: str) -> int:
        return self.insert("catalog_tag", name=name)

    def asset(
        self, external_id: str, *, provider="polyhaven", kind="texture", title="Red Brick", tags=()
    ) -> int:
        asset_id = self.insert(
            "catalog_asset",
            provider=provider,
            external_id=external_id,
            kind=kind,
            title=title,
            author="Rob Tuytel",
            thumbnail_url="",
            license="CC0",
            license_url="",
            attribution="",
            source_url="",
            variants=[{"label": "2K"}],
            fetched_at=WHEN,
        )
        for tag_id in tags:
            self.insert("catalog_asset_tags", asset_id=asset_id, tag_id=tag_id)
        return asset_id

    def entry(
        self, user_id: int, asset_id: int, *, status="to_review", rating=None, notes=""
    ) -> int:
        return self.insert(
            "catalog_savedasset",
            user_id=user_id,
            asset_id=asset_id,
            notes=notes,
            rating=rating,
            status=status,
            saved_at=WHEN,
        )

    def status_change(self, entry_id: int, *, by: int | None, status="approved", reason="") -> int:
        return self.insert(
            "catalog_statuschange",
            entry_id=entry_id,
            status=status,
            changed_by_id=by,
            reason=reason,
            via="site",
            changed_at=WHEN,
        )

    def pack(
        self,
        owner_id: int,
        title: str,
        *,
        slug: str | None = None,
        visibility="private",
        share_token=None,
        copied_from=None,
        tags=(),
    ) -> int:
        pack_id = self.insert(
            "packs_pack",
            owner_id=owner_id,
            title=title,
            slug=slug or title.lower(),
            description="",
            visibility=visibility,
            share_token=share_token,
            copied_from_id=copied_from,
            created_at=WHEN,
            updated_at=WHEN,
        )
        for tag_id in tags:
            self.insert("packs_pack_tags", pack_id=pack_id, tag_id=tag_id)
        return pack_id

    def item(self, pack_id: int, entry_id: int, *, position=0) -> int:
        return self.insert(
            "packs_packitem",
            pack_id=pack_id,
            saved_asset_id=entry_id,
            preferred_variant="2K",
            import_path="",
            position=position,
        )

    def preferences(self, user_id: int, *, resolution="4K") -> int:
        return self.insert(
            "accounts_downloadpreferences",
            user_id=user_id,
            resolution=resolution,
            texture_format="png",
            hdri_format="exr",
            model_format="gltf",
            sound_format="wav",
            maps=["diffuse", "normal"],
        )

    def token(self, user_id: int, key: str) -> None:
        self.insert("authtoken_token", key=key, created=WHEN, user_id=user_id)
