"""The Toolbox import (toolbox_import, `manage.py import_toolbox`): accounts, the dry run's
checks, the apply, tokens and rollback. Each test builds a fake Toolbox database in
`tmp_path` (tests/toolbox_db.py); see docs/architecture/toolbox-migration.md."""

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password

from catalog.models import SavedAsset
from toolbox_import.importer import run_import

from .toolbox_db import ToolboxDB

pytestmark = pytest.mark.django_db
User = get_user_model()


@pytest.fixture
def toolbox(tmp_path):
    return ToolboxDB(tmp_path / "toolbox.sqlite3")


@pytest.fixture
def hub_member():
    def make(username, email, *, verified=True, password="hub-pass"):
        user = User.objects.create_user(username=username, email=email, password=password)
        EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
        return user

    return make


def test_accounts_merge_only_on_an_email_verified_on_both_sides_carry_their_hashes_and_collisions_are_reported(
    toolbox, hub_member
):
    alice = hub_member("alice", "alice@example.com")
    bob = hub_member("bob", "bob@example.com")
    cara = hub_member("cara", "cara@example.com", verified=False)
    dave = hub_member("Dave", "dave@example.com")

    erin_hash = make_password("erin-toolbox-pass")
    ally = toolbox.user("ally", email=" Alice@Example.COM ", password=make_password("x"))
    toolbox.verified_email(ally, "ALICE@example.com")  # verified in the source: may merge
    bobby = toolbox.user("bobby", email="bob@example.com")  # never verified: must not merge
    cara_t = toolbox.user("cara_t", email="cara@example.com")
    toolbox.verified_email(cara_t, "cara@example.com")  # but the Hub's address isn't verified
    toolbox.user("dave")  # the Hub has "Dave"
    erin = toolbox.user("erin", password=erin_hash)
    toolbox.user("fay", email="fay@example.com")  # a new, unverified address
    brick = toolbox.asset("red_brick_03")
    for owner in (ally, bobby, cara_t, erin):
        toolbox.entry(owner, brick)

    report = run_import(toolbox.path)

    outcomes = {a["toolbox"]: (a["outcome"], a["hub"]) for a in report.accounts}
    assert outcomes == {
        "ally": ("merge", "alice"),
        "bobby": ("collision", ""),
        "cara_t": ("collision", ""),
        "dave": ("collision", ""),
        "erin": ("create", "erin"),
        "fay": ("create", "fay"),
    }
    assert len(report.collisions) == 3

    # An apply refuses while any collision stands, and writes nothing.
    users_before = User.objects.count()
    refused = run_import(toolbox.path, apply=True)
    assert refused.status == "failed"
    assert User.objects.count() == users_before
    assert not SavedAsset.objects.exists()

    # Resolved by the operator, one by one, it goes through.
    applied = run_import(
        toolbox.path, apply=True, skips={"bobby", "cara_t"}, renames={"dave": "dave_toolbox"}
    )
    assert applied.status == "applied", applied.lines()

    made = User.objects.get(username="erin")
    assert made.password == erin_hash
    assert check_password("erin-toolbox-pass", made.password)
    assert not (made.is_staff or made.is_superuser)

    alice.refresh_from_db()
    assert check_password("hub-pass", alice.password)  # a merge keeps the Hub's password
    assert User.objects.filter(email__iexact="alice@example.com").count() == 1
    assert SavedAsset.objects.filter(user=alice).count() == 1

    fay = User.objects.get(username="fay")
    assert fay.email == "fay@example.com"
    assert not EmailAddress.objects.get(user=fay).verified
    assert fay.profile.must_verify_email

    assert User.objects.filter(username="dave_toolbox").exists()
    for untouched in (bob, cara, dave):
        assert not SavedAsset.objects.filter(user=untouched).exists()
    assert not SavedAsset.objects.filter(user__username__in=["bobby", "cara_t"]).exists()


TABLES = [
    "users", "tags", "assets", "asset tags", "library entries", "status changes", "packs",
    "pack tags", "pack items", "download preferences", "API tokens",
]  # fmt: skip


def hub_is_empty() -> bool:
    """Nothing of an import is in the Hub: no account, row or record of a run."""
    from api.models import ApiToken
    from catalog.models import Asset, StatusChange, Tag
    from packs.models import Pack, PackItem
    from toolbox_import.models import ImportedRow, ImportRun

    return not any(
        model.objects.exists()
        for model in (
            User,
            EmailAddress,
            Tag,
            Asset,
            SavedAsset,
            StatusChange,
            Pack,
            PackItem,
            ApiToken,
            ImportRun,
            ImportedRow,
        )
    )


def test_the_dry_run_counts_and_checks_every_row_reports_each_mismatch_and_writes_nothing(
    toolbox,
):
    from toolbox_import.source import file_sha256

    kai = toolbox.user("kai", password=make_password("kai-pass"))
    lee = toolbox.user("lee")
    zed = toolbox.user("zed")  # left behind by the operator, with all that hangs off him
    stone = toolbox.tag("stone")
    brick = toolbox.asset("red_brick_03", tags=[stone])
    kai_entry = toolbox.entry(kai, brick)
    lee_entry = toolbox.entry(lee, brick)
    zed_entry = toolbox.entry(zed, brick)
    toolbox.status_change(kai_entry, by=zed)  # kai's: kept, its author gone (no one)
    toolbox.status_change(zed_entry, by=kai)  # on zed's entry: stays behind with it
    pack = toolbox.pack(kai, "Castle", tags=[stone])
    toolbox.item(pack, kai_entry)
    zed_pack = toolbox.pack(zed, "Ruins", tags=[stone])
    toolbox.item(zed_pack, zed_entry)
    toolbox.token(kai, "0" * 40)
    toolbox.token(zed, "1" * 40)
    # No download preferences at all: the table is still counted.
    before = file_sha256(toolbox.path)

    report = run_import(toolbox.path, skips={"zed"})

    assert report.status == "dry run"
    assert report.mismatches == [], report.lines()
    assert [c.table for c in report.counts] == TABLES  # every table, empty ones included
    counts = {c.table: (c.source, c.left_behind, c.imported) for c in report.counts}
    assert counts == {
        "users": (3, 1, 2),
        "tags": (1, 0, 1),
        "assets": (1, 0, 1),
        "asset tags": (1, 0, 1),
        "library entries": (3, 1, 2),
        "status changes": (2, 1, 1),
        "packs": (2, 1, 1),
        "pack tags": (2, 1, 1),
        "pack items": (2, 1, 1),
        "download preferences": (0, 0, 0),
        "API tokens": (2, 1, 1),
    }
    # A dry run writes nothing, not even a record of itself, and never touches the source.
    assert hub_is_empty()
    assert file_sha256(toolbox.path) == before

    # Put lee's entry in kai's pack. Its foreign keys are sound and the counts still add
    # up, so only the ownership check can catch it.
    toolbox.item(pack, lee_entry, position=1)
    before = file_sha256(toolbox.path)

    report = run_import(toolbox.path, skips={"zed"})

    counts = {c.table: (c.source, c.left_behind, c.imported) for c in report.counts}
    assert counts["pack items"] == (3, 1, 2)
    assert all(count.matches for count in report.counts)
    mismatches = "\n".join(report.mismatches)
    assert "missing" not in mismatches
    assert "belongs to another member" in mismatches
    assert hub_is_empty()
    assert file_sha256(toolbox.path) == before

    # Then an item whose entry doesn't exist at all.
    toolbox.item(pack, 999, position=2)
    before = file_sha256(toolbox.path)

    report = run_import(toolbox.path, skips={"zed"})

    counts = {c.table: (c.source, c.left_behind, c.imported) for c in report.counts}
    assert counts["pack items"] == (4, 1, 2)
    mismatches = "\n".join(report.mismatches)
    assert "packs_packitem row" in mismatches and "missing catalog_savedasset" in mismatches
    assert "pack items: 3 expected, 2 in the Hub" in mismatches
    assert "belongs to another member" in mismatches
    assert hub_is_empty()
    assert file_sha256(toolbox.path) == before


# ---------- Ordinary tests: the import's details ----------

import io  # noqa: E402
import logging  # noqa: E402
from datetime import UTC, datetime  # noqa: E402
from pathlib import Path  # noqa: E402

from django.core.management import CommandError, call_command  # noqa: E402
from django.db import connection  # noqa: E402

from api import tokens as api_tokens  # noqa: E402
from api.models import ApiToken  # noqa: E402
from catalog.models import Asset, StatusChange, Tag  # noqa: E402
from packs.models import Pack, PackItem  # noqa: E402
from toolbox_import import importer as importer_module  # noqa: E402
from toolbox_import.models import ImportedRow, ImportRun  # noqa: E402
from toolbox_import.rollback import RollbackRefused, rollback  # noqa: E402
from toolbox_import.source import SourceError, file_sha256  # noqa: E402

WHEN = datetime(2026, 11, 1, 10, 0, tzinfo=UTC)
KEY = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b"  # a Toolbox key: 40 hex characters


def dump() -> dict:
    """Every row of every table, to show a refused rollback changed nothing at all."""
    with connection.cursor() as cursor:
        out = {}
        for table in connection.introspection.table_names(cursor):
            cursor.execute(f'SELECT * FROM "{table}" ORDER BY 1')
            out[table] = cursor.fetchall()
        return out


def small_toolbox(toolbox):
    """kai: an entry with history, a tagged pack with an item, preferences and a token."""
    kai = toolbox.user("kai", password=make_password("kai-pass"))
    stone = toolbox.tag("stone")
    brick = toolbox.asset("red_brick_03", tags=[stone])
    entry = toolbox.entry(kai, brick, status="approved", rating=4, notes="Good grout.")
    toolbox.status_change(entry, by=kai, reason="Tiles well.")
    pack = toolbox.pack(
        kai, "Castle", visibility="unlisted", share_token="tok-castle", tags=[stone]
    )
    toolbox.item(pack, entry)
    toolbox.preferences(kai)
    toolbox.token(kai, KEY)
    return kai


def test_a_value_written_wrong_is_reported(toolbox, monkeypatch):
    small_toolbox(toolbox)
    run = importer_module.Importer.run

    def run_then_tamper(self):
        run(self)
        SavedAsset.objects.update(notes="tampered")

    monkeypatch.setattr(importer_module.Importer, "run", run_then_tamper)

    report = run_import(toolbox.path)

    assert any(
        m.startswith("library entries row") and "notes is 'tampered' in the Hub" in m
        for m in report.mismatches
    ), report.mismatches


def test_an_apply_carries_every_field_and_records_each_row(toolbox):
    small_toolbox(toolbox)

    report = run_import(toolbox.path, apply=True)

    assert report.status == "applied", report.lines()
    kai = User.objects.get(username="kai")
    entry = SavedAsset.objects.get(user=kai)
    assert (entry.status, entry.rating, entry.notes, entry.saved_at) == (
        "approved",
        4,
        "Good grout.",
        WHEN,
    )
    change = StatusChange.objects.get(entry=entry)
    assert (change.changed_by, change.reason, change.changed_at) == (kai, "Tiles well.", WHEN)
    pack = Pack.objects.get(owner=kai)
    assert (pack.slug, pack.visibility, pack.share_token) == ("castle", "unlisted", "tok-castle")
    assert (pack.created_at, pack.updated_at) == (WHEN, WHEN)
    assert [t.name for t in pack.tags.all()] == ["stone"]
    assert PackItem.objects.get(pack=pack).saved_asset == entry
    assert kai.download_preferences.resolution == "4K"
    assert kai.download_preferences.maps == ["diffuse", "normal"]
    assert [t.name for t in Asset.objects.get().tags.all()] == ["stone"]

    run = ImportRun.objects.get(pk=report.run_id)
    assert run.status == ImportRun.Status.APPLIED and run.report["status"] == "applied"
    created = set(run.rows.filter(action="created").values_list("model", flat=True))
    assert {
        "auth.User",
        "accounts.Profile",
        "catalog.Tag",
        "catalog.Asset",
        "catalog.Asset_tags",
        "catalog.SavedAsset",
        "catalog.StatusChange",
        "packs.Pack",
        "packs.Pack_tags",
        "packs.PackItem",
        "accounts.DownloadPreferences",
        "api.ApiToken",
    } <= created
    assert all(row.fingerprint for row in run.rows.filter(action="created"))


def test_existing_assets_and_tags_are_matched_and_clashing_slugs_and_links_renewed(
    toolbox, hub_member
):
    owner = hub_member("ada", "ada@example.com")
    Tag.objects.create(name="stone")
    hub_asset = Asset.objects.create(
        provider="polyhaven",
        external_id="red_brick_03",
        kind="texture",
        title="Hub's copy",
        license="CC0",
    )
    Pack.objects.create(owner=owner, title="Castle", slug="castle", share_token="tok-castle")
    small_toolbox(toolbox)

    report = run_import(toolbox.path, apply=True)

    assert report.status == "applied", report.lines()
    assert Asset.objects.count() == 1 and Tag.objects.count() == 1
    hub_asset.refresh_from_db()
    assert hub_asset.title == "Hub's copy"  # a match keeps the Hub's row as it is
    pack = Pack.objects.get(owner__username="kai")
    assert pack.slug != "castle" and pack.share_token not in ("tok-castle", None)
    notes = "\n".join(report.notes)
    assert "'castle' is taken" in notes and "share link clashed" in notes
    matched = ImportedRow.objects.filter(action="matched").values_list("model", flat=True)
    assert {"catalog.Asset", "catalog.Tag"} <= set(matched)


def test_copies_keep_their_original_and_left_behind_authors_and_originals_are_cleared(
    toolbox,
):
    kai = toolbox.user("kai")
    zed = toolbox.user("zed")
    brick = toolbox.asset("red_brick_03")
    entry = toolbox.entry(kai, brick)
    toolbox.status_change(entry, by=zed)
    zed_pack = toolbox.pack(zed, "Ruins")
    original = toolbox.pack(kai, "Castle")
    toolbox.pack(kai, "Castle copy", copied_from=original)
    toolbox.pack(kai, "Ruins copy", copied_from=zed_pack)

    report = run_import(toolbox.path, apply=True, skips={"zed"})

    assert report.status == "applied", report.lines()
    assert Pack.objects.get(title="Castle copy").copied_from == Pack.objects.get(title="Castle")
    assert Pack.objects.get(title="Ruins copy").copied_from is None
    assert StatusChange.objects.get().changed_by is None
    assert any("no longer names its original" in note for note in report.notes)


def test_staff_rights_never_come_across_and_demo_members_never_do(toolbox):
    toolbox.user("boss", is_staff=True, is_superuser=True)
    toolbox.user("demo_mira", password=make_password("toolbox-demo"))

    report = run_import(toolbox.path, apply=True)

    assert report.status == "applied", report.lines()
    boss = User.objects.get(username="boss")
    assert not (boss.is_staff or boss.is_superuser)
    assert not boss.groups.exists() and not boss.user_permissions.exists()
    assert any("boss had staff rights" in note for note in report.notes)
    assert not User.objects.filter(username="demo_mira").exists()


def test_an_operators_option_that_names_no_account_is_a_collision(toolbox):
    toolbox.user("kai")

    report = run_import(toolbox.path, renames={"kia": "kai2"}, skips={"zed"})

    assert "--rename names 'kia', which isn't a Toolbox account." in report.collisions
    assert "--skip names 'zed', which isn't a Toolbox account." in report.collisions


def test_a_username_the_hub_refuses_is_a_collision_until_renamed(toolbox):
    toolbox.user("ada.lovelace@home")  # Django allows these characters; the Hub doesn't
    toolbox.user("admin")  # reserved in the Hub
    toolbox.user("Twin")
    toolbox.user("twin")  # the Toolbox allowed both cases

    report = run_import(toolbox.path)

    outcomes = {a["toolbox"]: a["outcome"] for a in report.accounts}
    assert set(outcomes.values()) == {"collision"}
    renamed = run_import(
        toolbox.path,
        renames={"ada.lovelace@home": "ada", "admin": "toolbox_admin", "Twin": "twin_upper"},
    )
    assert renamed.collisions == []


def test_the_source_is_never_written(toolbox):
    small_toolbox(toolbox)
    before = file_sha256(toolbox.path)

    run_import(toolbox.path)
    run_import(toolbox.path, apply=True)

    assert file_sha256(toolbox.path) == before


def test_a_source_with_different_columns_is_refused_before_anything_is_read(toolbox):
    toolbox.sql('ALTER TABLE "packs_pack" ADD COLUMN "colour" varchar(10)')
    toolbox.sql('ALTER TABLE "catalog_asset" DROP COLUMN "author"')

    report = run_import(toolbox.path, apply=True)

    assert "packs_pack has a colour column the Hub doesn't keep." in report.mismatches
    assert "catalog_asset has no author column." in report.mismatches
    assert report.status == "failed" and report.counts == []
    assert not User.objects.exists()


def test_a_file_that_isnt_a_database_is_refused(tmp_path):
    with pytest.raises(SourceError):
        run_import(tmp_path / "missing.sqlite3")
    junk = tmp_path / "junk.sqlite3"
    junk.write_text("not a database " * 100)
    with pytest.raises(SourceError):
        run_import(junk)


# ---------- Tokens: hashed, never kept in plain text, and still working ----------


def test_a_toolbox_token_is_hashed_into_api_token_and_still_signs_in(toolbox, client):
    small_toolbox(toolbox)

    report = run_import(toolbox.path, apply=True)

    token = ApiToken.objects.get(user__username="kai")
    assert token.digest == api_tokens.digest(KEY)
    assert token.prefix == KEY[:6] and token.name == "Toolbox token"
    assert token.created == WHEN
    assert api_tokens.authenticate_key(KEY) == token
    response = client.get("/api/v1/projects/", HTTP_AUTHORIZATION=f"Token {KEY}")
    assert response.status_code == 200
    assert (
        client.get("/api/v1/projects/", HTTP_AUTHORIZATION=f"Token {KEY[:-1]}0").status_code == 401
    )
    record = ImportedRow.objects.get(model="api.ApiToken")
    assert record.source_key.startswith("user:")
    assert report.run_id


def test_a_token_key_is_nowhere_in_the_hub_the_report_the_output_or_the_logs(toolbox, caplog):
    small_toolbox(toolbox)
    out, err = io.StringIO(), io.StringIO()
    caplog.set_level(logging.DEBUG)

    call_command("import_toolbox", str(toolbox.path), stdout=out, stderr=err)
    call_command("import_toolbox", str(toolbox.path), "--apply", stdout=out, stderr=err)

    assert KEY not in repr(dump())  # every row of every table, records and report included
    assert KEY not in out.getvalue() + err.getvalue()
    assert KEY not in caplog.text
    assert KEY not in repr(list(ImportedRow.objects.values()))
    assert KEY not in repr(list(ImportRun.objects.values_list("report", flat=True)))


def test_an_error_that_quotes_a_key_is_reported_without_it(toolbox, monkeypatch):
    small_toolbox(toolbox)

    def fail(self):
        raise RuntimeError(f"could not store {KEY}")

    monkeypatch.setattr(importer_module.Importer, "api_tokens", fail)

    report = run_import(toolbox.path, apply=True)

    assert report.status == "failed"
    assert KEY not in repr(report.as_dict()) and KEY not in "\n".join(report.lines())
    assert "[token]" in report.as_dict()["error"]
    assert KEY not in repr(ImportRun.objects.get().report)


# ---------- Atomic: a failed apply leaves nothing, and can be tried again ----------


def imported_nothing() -> bool:
    return not any(
        model.objects.exists()
        for model in (
            User,
            EmailAddress,
            Tag,
            Asset,
            SavedAsset,
            StatusChange,
            Pack,
            PackItem,
            ApiToken,
            ImportedRow,
        )
    )


def test_an_unexpected_error_mid_import_leaves_nothing_but_a_failed_run_and_a_retry_works(
    toolbox, monkeypatch
):
    small_toolbox(toolbox)

    def fail(self):
        raise RuntimeError("disk full")

    monkeypatch.setattr(importer_module.Importer, "packs", fail)  # after users and entries

    report = run_import(toolbox.path, apply=True)

    assert report.status == "failed" and report.error == "RuntimeError: disk full"
    assert imported_nothing()
    failed = ImportRun.objects.get()
    assert failed.status == ImportRun.Status.FAILED
    assert failed.report["error"] == "RuntimeError: disk full"
    assert not failed.rows.exists()

    monkeypatch.undo()
    retry = run_import(toolbox.path, apply=True)

    assert retry.status == "applied", retry.lines()
    assert ImportRun.objects.filter(status=ImportRun.Status.APPLIED).count() == 1


def test_a_failed_check_or_collision_leaves_nothing_and_a_corrected_retry_works(
    toolbox, hub_member
):
    hub_member("kai", "kai@example.com")  # the Toolbox's kai collides
    small_toolbox(toolbox)

    report = run_import(toolbox.path, apply=True)

    assert report.status == "failed" and report.collisions
    assert User.objects.count() == 1 and not Pack.objects.exists()
    assert ImportRun.objects.get().report["collisions"] == report.collisions

    retry = run_import(toolbox.path, apply=True, renames={"kai": "kai_toolbox"})

    assert retry.status == "applied", retry.lines()
    assert Pack.objects.get().owner.username == "kai_toolbox"


def test_an_apply_is_refused_while_another_run_is_applied(toolbox):
    small_toolbox(toolbox)
    first = run_import(toolbox.path, apply=True)

    second = run_import(toolbox.path, apply=True)

    assert second.status == "failed"
    assert f"Run {first.run_id} is still applied" in second.error
    assert SavedAsset.objects.count() == 1


# ---------- Rollback ----------


def test_a_rollback_deletes_what_the_run_made_and_nothing_else(toolbox, hub_member):
    ada = hub_member("ada", "ada@example.com")
    Asset.objects.create(
        provider="polyhaven",
        external_id="red_brick_03",
        kind="texture",
        title="Hub's copy",
        license="CC0",
    )
    Tag.objects.create(name="stone")
    before = dump()
    small_toolbox(toolbox)
    report = run_import(toolbox.path, apply=True)

    deleted = rollback(report.run_id)

    assert deleted > 0
    after = dump()
    for table in ("toolbox_import_importrun", "toolbox_import_importedrow"):
        after.pop(table), before.pop(table)
    assert after == before  # the Hub is exactly as it was, matched rows included
    assert User.objects.filter(pk=ada.pk).exists()
    run = ImportRun.objects.get(pk=report.run_id)
    assert run.status == ImportRun.Status.ROLLED_BACK and run.rolled_back_at
    with pytest.raises(RollbackRefused, match="rolled back, not applied"):
        rollback(report.run_id)
    # Rolled back, the source can be applied again.
    assert run_import(toolbox.path, apply=True).status == "applied"


def refused_without_change(run_id: int, expected: str) -> None:
    before = dump()
    with pytest.raises(RollbackRefused) as refused:
        rollback(run_id)
    assert any(expected in problem for problem in refused.value.problems), refused.value.problems
    assert dump() == before


def test_a_rollback_is_refused_whole_once_a_migrated_member_has_used_the_hub(toolbox):
    small_toolbox(toolbox)
    run_id = run_import(toolbox.path, apply=True).run_id
    User.objects.filter(username="kai").update(last_login=WHEN)  # signed in

    refused_without_change(run_id, "auth.User")
    assert ImportRun.objects.get(pk=run_id).status == ImportRun.Status.APPLIED


def test_a_rollback_is_refused_when_hub_content_now_depends_on_an_imported_row(toolbox, hub_member):
    ada = hub_member("ada", "ada@example.com")
    small_toolbox(toolbox)
    run_id = run_import(toolbox.path, apply=True).run_id
    asset, tag, pack = Asset.objects.get(), Tag.objects.get(), Pack.objects.get()

    # A Hub member saved an imported asset: PROTECT.
    saved = SavedAsset.objects.create(user=ada, asset=asset)
    refused_without_change(run_id, "protects a row the import created")
    saved.delete()

    # A Hub member's own pack took an imported tag: its link isn't the run's to delete.
    own = Pack.objects.create(owner=ada, title="Mine", slug="mine")
    own.tags.add(tag)
    refused_without_change(run_id, "packs.Pack_tags")
    own.tags.clear()

    # A Hub member copied an imported pack: deleting it would change their copy.
    Pack.objects.filter(pk=own.pk).update(copied_from=pack)
    refused_without_change(run_id, f"Deleting would change packs.Pack {own.pk}")


def test_a_rollback_is_refused_for_a_run_that_doesnt_exist_or_failed(toolbox):
    with pytest.raises(RollbackRefused, match="no import run 99"):
        rollback(99)
    toolbox.user("kai")
    toolbox.user("KAI")
    failed = run_import(toolbox.path, apply=True)
    with pytest.raises(RollbackRefused, match="failed, not applied"):
        rollback(failed.run_id)


# ---------- The command ----------


def test_the_command_dry_runs_applies_and_rolls_back(toolbox):
    small_toolbox(toolbox)
    out = io.StringIO()

    call_command("import_toolbox", str(toolbox.path), stdout=out)
    assert "Status: dry run" in out.getvalue() and "Add --apply to import." in out.getvalue()
    assert not User.objects.exists()

    out = io.StringIO()
    call_command("import_toolbox", str(toolbox.path), "--apply", "--rename", "kai=kai2", stdout=out)
    assert "Status: applied" in out.getvalue()
    assert User.objects.filter(username="kai2").exists()
    run = ImportRun.objects.get(status="applied")

    out = io.StringIO()
    call_command("import_toolbox", "--rollback", str(run.pk), stdout=out)
    assert f"Run {run.pk} rolled back" in out.getvalue()
    assert not User.objects.exists()


def test_the_command_fails_loudly_when_it_cant_go_ahead(toolbox, tmp_path):
    toolbox.user("kai")
    toolbox.user("KAI")
    with pytest.raises(CommandError, match="dry run found problems"):
        call_command("import_toolbox", str(toolbox.path), stdout=io.StringIO())
    with pytest.raises(CommandError, match="can't be applied"):
        call_command("import_toolbox", str(toolbox.path), "--apply", stdout=io.StringIO())
    with pytest.raises(CommandError, match="no file"):
        call_command("import_toolbox", str(tmp_path / "nope.sqlite3"))
    with pytest.raises(CommandError, match="path"):
        call_command("import_toolbox")
    with pytest.raises(CommandError, match="nothing changed"):
        call_command("import_toolbox", "--rollback", "5", stderr=io.StringIO())


# ---------- The real Toolbox, when it's checked out ----------

REAL_TOOLBOX = Path.home() / "Documents" / "project-two-building-with-apis" / "db.sqlite3"


@pytest.mark.skipif(not REAL_TOOLBOX.is_file(), reason="the Toolbox's checkout isn't here")
def test_the_real_toolbox_database_dry_runs_clean_and_is_left_unchanged():
    before = file_sha256(REAL_TOOLBOX)

    report = run_import(REAL_TOOLBOX)

    assert report.ok, report.lines()
    assert all(count.matches for count in report.counts)
    assert file_sha256(REAL_TOOLBOX) == before
    assert not User.objects.exists()
