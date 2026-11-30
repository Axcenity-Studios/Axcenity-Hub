# The REST API

`/api/v1/`, namespace `api`: a versioned API for the engine (and members'
scripts), built on Django REST Framework. Projects and packs are read-only;
a member's Toolbox library can also be written to.
The Toolbox's endpoints follow the same rules: [below](#the-toolboxs-library-and-packs).

| Module | Holds |
|---|---|
| `api/models.py` | `ApiToken`: a member's token by the SHA-256 of its key, its name, `prefix`, `created`, `last_used` |
| `api/tokens.py` | `create_token` (the limit), `rotate_token`, `revoke_token`, `authenticate_key` (the one place a key is checked), `digest`, `new_key` |
| `api/authentication.py` | `HashedTokenAuthentication`: the `Authorization: Token <key>` header |
| `api/reauth.py` | The fresh check before a token is made |
| `api/views.py` | The project endpoints, and `RefusalThrottleMixin` |
| `api/serializers.py`, `api/pagination.py` | What a project says; pages |
| `api/urls.py` | Every route, the Toolbox's included |
| `catalog/api.py`, `catalog/serializers.py` | The library endpoints and what an entry and an asset say |
| `packs/api.py`, `packs/serializers.py` | The pack endpoints and what a pack and its items say |

## Endpoints

| URL | Name | Answers |
|---|---|---|
| `GET /api/v1/projects/` | `api:project_list` | The caller's projects (any role), by name then id: `count`, `next`, `previous`, `results` (each `name`, `slug`, `description`, `role`, `created`, `updated`, `url`, `web_url`) |
| `GET /api/v1/projects/<slug>/` | `api:project_detail` | One of them, plus `repository` (or `null`: `full_name`, `html_url`, `description`, `default_branch`, `private`, `archived`, `pushed_at`, `deleted_on_github`, `fetched_at`) and `members` (`username`, `role`, `created`, in joining order) |

| `GET`, `POST /api/v1/library/` | `api:library_list` | Your library ([below](#the-toolboxs-library-and-packs)) |
| `GET`, `PATCH`, `PUT`, `DELETE /api/v1/library/<pk>/` | `api:library_entry` | One of your entries |
| `GET /api/v1/packs/` | `api:pack_list` | Public packs plus your own |
| `GET /api/v1/packs/<pk>/`, `/export/` | `api:pack_detail`, `api:pack_export` | One pack with its items; its manifest |

Anything else a caller sends:
- **No token, or a wrong one:** 401 with `WWW-Authenticate: Token`.
- **A project the caller isn't in, or anyone else's entry or private pack:** 404 (an
  invitation doesn't count).
- **A write to projects or packs:** 405.
- **A project page past the end:** 404.

Replies are JSON only. DRF's browsable API is off, because its colours sit outside the theme.

## Same rules as the web app

Every view reads through the web pages' querysets
(`Project.objects.visible_to(user)`), so the API can't show more than
the web app does (`test_the_api_shows_a_member_exactly_the_projects_the_web_app_shows_them`).
`members` is the team's memberships; pending invitations aren't members.

Serializers list their fields explicitly. They never carry:
- the webhook's `hook_id` or secret;
- the `etag`;
- `linked_by`;
- the webhook times;
- anyone's email.

A test pins each reply's exact keys.

## Tokens

- **The key:** `axh_` plus 43 URL-safe characters (256 bits). Only its
  SHA-256 is stored, with its first ten characters (`prefix`) so members
  can tell their tokens apart. The key appears once, in the body of the
  201 page that made it. It is never put in a URL, a cookie or the
  database, and that page and the list are `never_cache` (`no-store`).
  There's no way to show it again; a lost key is rotated or revoked. The
  page warns that clicking "I've copied it" hides the key for good.
- **At most 10 per member** (`ApiToken.LIMIT_PER_MEMBER`). The count and
  insert run under `accounts.limits.lock_member`, so tokens made at once
  can't pass the limit. The page refuses an eleventh before asking to
  re-authenticate.
- **Rotating** (`rotate_token`, for a key that may have leaked) gives
  the same token a new key: same row, name and place in the list, a new
  digest and prefix, and `last_used` cleared. The old key fails on the
  next request. The confirmation page (GET) warns that every application
  using the old key is refused until it's updated. The POST needs the
  same fresh check as a new token, and shows the new key once (200).
- **Revoking deletes the row:** the key fails on the next request.
  Deleting an account deletes its tokens.
- **Inactive members' tokens are refused** (401, "Invalid token.").
- **`last_used`** is written at most once a minute per token
  (`LAST_USED_EVERY`), so a busy client doesn't write on every request.
- **The admin** lists tokens and can delete (revoke) them. It can't add
  them or see keys or digests.

### The fresh check

A token bypasses two-factor, so each new key (a new token or a rotated
one) needs its own fresh re-authentication (`api/reauth.py`). This is stricter than allauth's
`reauthentication_required`:

- **Signing in doesn't count.** Only allauth's records marked
  `reauthenticated` do, and only within `ACCOUNT_REAUTHENTICATION_TIMEOUT`
  (300 s).
- **Two-factor members need the second factor.** With two-factor on, only
  an `mfa` re-authentication counts (the authenticator app or a recovery
  code), and the member is sent straight to `mfa_reauthenticate`. Other
  members use their password, or an emailed code.
- **One re-authentication makes one token.** Its time is stored in the
  session (`api_token_reauthentication_used`), and the next token needs a
  newer one.

When the check fails, `reauth.ask` suspends the POST
(`suspend_request`). allauth replays it after the member re-authenticates,
and the replayed request creates the token and shows the key.

## Sign-in, CSRF and throttles

- **Token only** (`REST_FRAMEWORK` in `config/settings.py`). There's no
  session authentication, so the browser's cookies never sign in an API
  request, and the API has nothing for CSRF to protect. DRF marks its
  views `csrf_exempt`. The security walks accept that for `api:*` only, and
  check a signed-in browser gets a 401.
- **Throttles** run on the shared cache: `user` at 120 a minute per member
  (all their tokens together), and `anon` at 20 a minute per address.
  - DRF checks sign-in before throttles, so `RefusalThrottleMixin` counts
    each refused request (no token, or a wrong one) against `anon`. Past
    20 a minute, the address gets a 429 with `Retry-After` instead of a 401.
  - Behind a proxy, `NUM_PROXIES` follows `DJANGO_TRUSTED_PROXY_COUNT`.
  - Keys are 256-bit, so guessing one is out of reach anyway.
- **Pages** (`HubPagination`) hold 20 results. `?page_size=` asks for up
  to 100; a bad value gives 20. Order is stable: name, then id.

## The Toolbox's library and packs

Ported from the Toolbox's own API with its shapes, so its scripts only need the new
address and a Hub token. Unlike projects, both page by 12 with `count`, `page`,
`num_pages`, `next`, `previous` and `results`; a bad `page` is the first, one past the end
the last.

**Library** (`catalog/api.py`):
- **Lookup:** every entry is read through `entries_for(user)`
  (`SavedAsset.objects.for_user`), so another member's id is the same 404 as a missing one,
  for every method, and nothing changes.
- **The list** is `filter_library()`, the library page's own: the same parameters (`q`,
  `type`, `provider`, `status`, `tag`, `min_rating`, `sort`, `page`) give the same entries
  in the same order.
- **POST** takes `provider` and `external_id` (checked before any provider is called) and
  an optional review. It answers 201, a 400 for an asset you already have, or a 502 with
  the provider's safe message.
- **PATCH and PUT** change only `notes`, `rating`, `status` and the write-only
  `status_reason`; asset fields are ignored.
- **DELETE** removes the entry from your library and your packs; the shared Asset stays.
- **Status history** goes through the drawer's own `SavedAsset.save_review` and
  `explain_status`, marked `via="api"`. Sending the status it already has records
  nothing. A reason goes on the change it came with, or alone explains the current
  status. The drawer then says "via the API".
- **Fields:** an entry is `id`, `asset`, `notes`, `rating`, `status`, `status_change`,
  `saved_at` and `community`; an asset holds only the shared Asset's fields.

**Packs** (`packs/api.py`), read-only:
- **Lookup:** `Pack.objects.visible_to(user)`, as the pack pages: public packs plus your
  own (private and unlisted). `?mine=1` lists only yours, newest change first.
- **A pack** lists its items in position order, each with this pack's variant, import
  path and the Asset. Never the owner's notes, rating or status.
- **The export** is `packs.views.manifest_for`, the very function behind the website's
  download, so the two documents can't drift apart. A test compares them for public,
  private and unlisted packs.
- **Signing in:** a token is needed even for a public pack. Visitors read public packs on
  the website.

Imported members still adding an email use the API by token, writes included (the email
gate leaves `api:*` open).

## Adding an endpoint

Read through the same queryset the web page uses. List the serializer's
fields explicitly. Mix in `RefusalThrottleMixin`, keep it read-only unless
the plan says otherwise, and give it a case in `tests/test_api.py`'s 401 test (the security walks find
`api:*` URLs by themselves).
