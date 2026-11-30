# Moving the Toolbox's data into the Hub (`toolbox_import`)

`manage.py import_toolbox` moves a standalone Toolbox database (its `db.sqlite3`) into the
Hub: accounts, library entries and their status history, assets and tags, packs, download
preferences and API tokens. The Hub's `catalog`, `packs` and `accounts.DownloadPreferences`
are the Toolbox's models with the same fields ([toolbox.md](toolbox.md)), so rows come
across as they are. Accounts sign in afterwards by username or email ([accounts.md](accounts.md#usernames-and-emails)).

## Runbook

```sh
uv run python manage.py import_toolbox ~/Documents/project-two-building-with-apis/db.sqlite3
uv run python manage.py import_toolbox <path> --rename old=new --skip name   # resolve collisions
uv run python manage.py import_toolbox <path> --apply                       # commit
uv run python manage.py import_toolbox --rollback <run>                     # undo, while safe
```

1. **Rehearse** on a copy of the Hub's database (a settings module that points
   `DATABASES["default"]["NAME"]` at the copy, as below), then on the real one: a dry run
   until it reports no collision and no mismatch.
2. **Apply** once. The Toolbox keeps running on its own database throughout: the import
   opens it read-only and never writes to it.
3. **Sign off**, then retire the standalone Toolbox. Until then both run side by side; a
   member who keeps using the standalone Toolbox after the apply isn't brought across again
   (one applied run at a time; roll back and apply again before anyone uses the Hub).

The command exits non-zero, printing the report, whenever it can't go ahead.

## Code

| Module | Does |
|---|---|
| `source.py` | Opens the file with SQLite's `mode=ro`; `check_schema` (every table and column the Hub keeps, both ways), `check_integrity` (`PRAGMA integrity_check`, `foreign_key_check`), `verified_emails` (allauth's table, when a source has one) |
| `plan.py` | `plan_accounts`: which Hub account each Toolbox account becomes (below) |
| `importer.py` | `run_import`: the import in one transaction, `left_behind`, `staged_delete` and `cascade` |
| `checks.py` | `verify`: counts, integrity and ownership, against what the import wrote |
| `rollback.py` | `rollback`: delete what a run created, only when provably safe |
| `report.py` | `Report`: what the command prints and `ImportRun.report` keeps; `redact` |
| `models.py` | `ImportRun` (an apply: status `applied`, `failed` or `rolled_back`, the report), `ImportedRow` (each Hub row a run created or matched, a created row's fingerprint) |

## Accounts

In order, for each Toolbox account:

1. **Skipped**: named by `--skip`, or a Toolbox demo member (`demo_mira`, `demo_otto`,
   `demo_juno`: their password is published, so they never arrive by import;
   `seed_toolbox_demo` makes the Hub's own). What they own stays behind with them.
2. **Merged** into a Hub account only when the email is verified on **both** sides: the
   source records it verified, and so does the Hub. The Hub account keeps its password,
   email and rights. Today's Toolbox never verifies an email, so it never merges.
3. **Collision**, reported and blocking the apply: an email matching a Hub account's that
   the Toolbox never verified, or that the Hub hasn't verified; a username the Hub has, in
   any case; one the Hub refuses (its validators, reserved names); two Toolbox accounts that
   would become one Hub account, username or address; an unknown name in `--rename` or
   `--skip`; a merged member's token past the limit of 10. The operator resolves each with
   `--rename` (exact Toolbox username) or `--skip`. Nothing merges without these rules.
4. **Created**: the same username (or the rename), the **same password hash**, active
   state and dates. Never staff, superuser, groups or permissions (noted when the Toolbox
   gave any). A Toolbox email becomes an unverified primary address, and
   `Profile.must_verify_email` is set: the member signs in with their Toolbox username and
   password, then must add and verify an email before using the Hub
   ([accounts.md](accounts.md#the-email-gate-for-imported-accounts)).

Emails are compared trimmed and lower-cased.

## Rows

- **Shared rows** are matched when the Hub has them: tags by name, assets by provider and
  id (the Hub's copy kept), a link between them by its two ends. Otherwise created.
- **A merged member's** existing library entry for the same asset is kept, and the Toolbox
  entry's items and history point at it (the report lists the Toolbox's values); their
  existing download preferences are kept. No row that existed before is ever changed.
- **Left behind**: every row with a required foreign key into a row that stays behind (an
  entry's status changes, a pack's tags and items). An optional one is cleared instead: a
  status change's author, the pack a pack was copied from (noted).
- **Packs** keep their slug and share token unless the Hub already uses it; then they get a
  new one, noted (the old link stops working). Times (`created_at`, `updated_at`,
  `saved_at`, …) keep the Toolbox's values.
- **API tokens** become `ApiToken` rows named "Toolbox token": the digest is the old key's
  SHA-256, the prefix its first six characters, so `Authorization: Token <old key>` keeps
  working against `/api/v1/`. The key itself is stored nowhere in the Hub: not in a row, the
  report, the output or the logs (`ImportedRow.source_key` is `user:<id>`, and `redact`
  turns any key an error message quotes into `[token]`).

## Checks

Every run, dry or not, runs the whole import in a transaction and checks what it wrote:

- **Schema and source integrity** first: a missing or extra table or column stops the run
  before anything is read; SQLite's own checks report a broken file or a dangling key.
- **Counts** for all 11 tables, empty ones included: source rows, minus those left behind,
  must all be in the Hub.
- **Integrity**: each created row holds its source row's values (keys mapped, the noted
  overrides allowed); a matched row is the same thing; created accounts have no staff
  rights; token digests match; on SQLite, the Hub's own `foreign_key_check`.
- **Ownership**, independent of the rest: a pack item's entry belongs to the pack's owner,
  in the Toolbox and in the Hub.

## Atomic applies

A dry run always rolls back and leaves no record. An apply commits only when there's no
collision, no mismatch and no error, and only one run may be applied at a time. Otherwise
everything rolls back, including the run's `ImportedRow`s, and an `ImportRun` with status
`failed` and its report is saved on its own afterwards. Fix the cause and apply again: a
failed run never blocks a retry.

## Rollback

`--rollback <run>` deletes exactly the rows the run created, and refuses the whole rollback
(nothing changes) unless it can prove that's safe:

- every created row is still there with the values it had when the run committed (its
  fingerprint). A migrated member who has signed in, or anything edited since, refuses it;
- deleting them, in reverse order a model at a time (`staged_delete`, so the import's own
  entries go before the assets they `PROTECT`), first in a savepoint that's always rolled
  back, reaches no row the run didn't create, changes none (`SET_NULL`), and isn't
  protected or restricted by one. A Hub member's saved asset, tag link or pack copy that
  depends on an imported row refuses it.

Matched rows (existing assets and tags, merged accounts) are never touched. The run is then
marked `rolled_back`, and the source can be applied again.

Rollback is for before sign-off, while migrated members haven't started using the Hub.

## Rehearsal (2026-11-30)

Against the Toolbox's `db.sqlite3` (SHA-256 `1375083c…`, unchanged by every run) and a copy
of the Hub's development database:

| Step | Result |
|---|---|
| Dry run | `test_user` created; the 3 demo members skipped. All 11 tables match: users 4/3 behind/1, tags 286, assets 51, asset tags 434, entries 62/53/9, status changes 57/53/4, packs 8/7/1, pack tags 24/23/1, items 49/45/4, preferences 0, tokens 1 |
| Apply | Run 1: 161 rows created, 632 matched; `test_user` has no email, so must add one |
| Apply again | Refused: run 1 still applied (saved as a failed run) |
| Rollback | 161 rows deleted; the copy's counts equal the development database's |

The standalone Toolbox's own suite (1302 tests) passed afterwards, its working tree clean.
`test_toolbox_import.py` dry-runs the real file whenever it's checked out.

A rehearsal settings module (outside the repository):

```python
from config.settings import *  # noqa: F403
DATABASES["default"]["NAME"] = "/path/to/hub-copy.sqlite3"
```

Run with `PYTHONPATH=<its folder> DJANGO_SETTINGS_MODULE=<its name>`, after `migrate`.
