# The Toolbox apps (`/toolbox/…`)

The Axcenity Toolbox's apps, ported from its repository and running on Hub accounts:
`providers/` (the asset APIs' clients, plain Python), `catalog/` (Discover, the library,
download defaults) and `packs/` (packs, the builder, the gallery, attribution, exports and
the demo seed). The templates, shell, styles and scripts are in
[../frontend/toolbox-app.md](../frontend/toolbox-app.md). `/toolbox/` is the Toolbox's own
main page; the marketing site's nav, footer and Home banner all lead there.

The standalone Toolbox keeps running from its own repository until the move is signed
off; its models, fields and relationships are kept here unchanged so its data moves across
as it is: `manage.py import_toolbox` ([toolbox-migration.md](toolbox-migration.md)).

## What lives where

| Path | Holds |
|---|---|
| `providers/` | ambientCG, Poly Haven and Openverse clients. The original `search()` and `get_details()` are unchanged; the Toolbox's `search_records()` and `fetch_record()` sit beside them. Every request goes through `http.get_json()`; every failure is a `ProviderError` whose message is safe to show. `cache.use_cache()` gets Django's cache from `catalog.apps` |
| `catalog/models.py` | `Asset` (one provider asset, shared), `Tag`, `SavedAsset` (a member's library entry: status, rating, notes), `StatusChange` (who set a status, when and why) |
| `catalog/discover.py`, `preview.py`, `library.py`, `files.py`, `filters.py`, `licenses.py`, `tags.py` | Discover's shelves and drawer, saving and browsing the library, files and bundles, the filter chips, licenses in plain words, tag tidying |
| `catalog/views.py` | Discover, the library, an entry, saving, updating, removing, and the Toolbox Settings page (`SettingsView`, `DownloadPreferencesView`) |
| `packs/models.py` | `Pack` (owner, slug, visibility, share token, tags) and `PackItem` (an owner's `SavedAsset`, its variant, position and import path) |
| `packs/services.py` | Adding to packs, ordering, copying, Find more, and `set_pack_visibility` (the publishing gate, below) |
| `packs/manifest.py`, `credits.py`, `downloads.py`, `attribution.py`, `gallery.py`, `hero.py`, `suggestions.py` | The export manifest, credits, the files a download fetches, the Attribution center, the gallery, the orbit hero, suggestions |
| `packs/demo.py`, `demo_assets.json`, `management/commands/` | The demo seed (`seed_toolbox_demo`) and its offline snapshot; `capture_demo_assets` rewrites the snapshot (online, by hand) |
| `accounts/models.py` | `DownloadPreferences` (a member's resolution, formats and maps), in the Hub's `accounts` app so its table keeps the Toolbox's name, `accounts_downloadpreferences` |

## URLs

`config/urls.py` includes `catalog.urls` and `packs.urls` under `toolbox/`, after the
Hub's own apps and before marketing's catch-all.

| URL | Name | Who |
|---|---|---|
| `/toolbox/` | `packs:home` | Anyone: the orbit hero and the public gallery (`?q=`, `type`, `sort`, `page`) |
| `/toolbox/discover/`, `/discover/<kind>/<provider>/`, `/discover/asset/<provider>/<id>/` | `catalog:discover`, `discover_shelf`, `discover_asset` | Anyone: search, a shelf (HTMX), a result's drawer or page |
| `/toolbox/library/`, `/library/<pk>/`, `/save/`, `/<pk>/update/`, `/<pk>/remove/` | `catalog:library`, `entry`, `save`, `update`, `remove` | Members, their own entries only (others 404) |
| `/toolbox/settings/`, `/settings/downloads/` | `catalog:settings`, `catalog:download_preferences` | Members: the theme and download defaults (POST saves the posted group) |
| `/toolbox/packs/`, `/packs/new/`, `/packs/<pk>/edit/` and its writes | `packs:list`, `create`, `builder`, `details`, `visibility`, … | Members, their own packs only (others 404) |
| `/toolbox/packs/picker/`, `/packs/<pk>/add/` | `packs:picker`, `picker_add` | Members: Add to pack |
| `/toolbox/packs/<slug>/`, `/export/`, `/files/` | `packs:public`, `export`, `files` | Anyone for a public pack; the owner otherwise (404) |
| `/toolbox/packs/link/<token>/…` | `packs:shared`, `shared_export`, `shared_files`, `shared_attribution` | Anyone with an unlisted pack's link |
| `/toolbox/packs/<slug>/copy/`, `/items/<pk>/save/` (and `link/<token>/…`) | `packs:copy`, `save_item`, `shared_copy`, `shared_save_item` | Members who can read the pack |
| `/toolbox/attribution/`, `/attribution/packs/<slug>/` | `packs:attribution`, `attribution_pack` | Anyone: the license guide, a readable pack's attribution |
| `/toolbox/attribution/packs/`, `/attribution/assets/`, `/assets/<pk>/` | `packs:attribution_packs`, `attribution_assets`, `attribution_asset` | Members, their own |

The public names are on `test_accounts_security.py`'s `PUBLIC` list; every other Toolbox
URL sends a visitor to the Hub's sign-in and back (`?next=`), an HTMX request through
`HX-Redirect`.

## Rules

- **Accounts are the Hub's.** Members-only views use `LoginRequiredMixin`, so sign-in is
  allauth's (by email or username) and `LOGIN_URL` is `account_login`. Toolbox accounts
  and their data come across with `import_toolbox` ([toolbox-migration.md](toolbox-migration.md)). The Toolbox's own sign-up,
  sign-in, profile, token and theme views are not ported.
- **404, never 403**, for anything the caller doesn't own: every write looks its object up
  through the member's own entries or packs.
- **Publishing is a contribution.** `packs.services.set_pack_visibility(user, pack, visibility)`
  calls `accounts.access.ensure_can_contribute` before a pack goes public or unlisted, so an
  unverified or restricted member can't show a pack to anyone. `PackVisibilityView` answers
  as `VerifiedEmailRequiredMixin` does: the verification email again and the verify page
  (back to the builder), or the member's standing with the reason; an HTMX request gets
  `HX-Redirect`. Going private is always allowed. Saving assets and building private packs
  need sign-in only.
- **The export format is fixed.** `packs.manifest.build_manifest()` is the only builder;
  `tests/toolbox/golden/pack_manifest.json` is the standalone Toolbox's export byte for
  byte, so packs made before the port still import.
- **No test reaches a provider.** The Hub's network guard covers the Toolbox's tests too.
- **Provider logging:** failures log their details under the `providers` logger
  (`config/settings.py` sends it to the console); members see only the `ProviderError`.

## Demo members

`manage.py seed_toolbox_demo` loads `demo_mira`, `demo_otto` and `demo_juno`, 43 assets,
53 library entries and 7 packs from `packs/demo_assets.json`, never asking a provider. It
refuses to run unless `DEBUG` is on. A missing demo member is made with a verified
`<username>@example.com` and the published password `toolbox-demo`; an account that
already has the name keeps its password, email and rights. No migration makes them, and
they get no staff, superuser, group or permission. Running it again adds nothing and
puts the demo packs back.

## The API

The Toolbox's library and pack endpoints are on the Hub's `/api/v1/` (`catalog/api.py`,
`catalog/serializers.py`, `packs/api.py`, `packs/serializers.py`), signed in by the Hub's
API token like every endpoint there, imported Toolbox tokens included. Their fields,
paging and rules: [api.md](api.md#the-toolboxs-library-and-packs).

## Not here yet

The Toolbox's console scripts (`asset_search.py`, `library_client.py`) stay in its
repository; pointed at `/api/v1/` with a Hub token, they read the same shapes.
