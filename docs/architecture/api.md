# The REST API

`/api/v1/`, namespace `api`: a read-only, versioned API for the engine
(and members' scripts), built on Django REST Framework. Phase 17 adds the
Toolbox's asset endpoints under the same rules.

| Module | Holds |
|---|---|
| `api/models.py` | `ApiToken`: a member's token by the SHA-256 of its key, its name, `prefix`, `created`, `last_used` |
| `api/tokens.py` | `create_token` (the limit), `rotate_token`, `revoke_token`, `authenticate_key` (the one place a key is checked), `digest`, `new_key` |
| `api/authentication.py` | `HashedTokenAuthentication`: the `Authorization: Token <key>` header |
| `api/reauth.py` | The fresh check before a token is made |
| `api/views.py` | The endpoints, and `RefusalThrottleMixin` |
| `api/serializers.py`, `api/pagination.py` | What a project says; pages |

## Endpoints

| URL | Name | Answers |
|---|---|---|
| `GET /api/v1/projects/` | `api:project_list` | The caller's projects (any role), by name then id: `count`, `next`, `previous`, `results` (each `name`, `slug`, `description`, `role`, `created`, `updated`, `url`, `web_url`) |
| `GET /api/v1/projects/<slug>/` | `api:project_detail` | One of them, plus `repository` (or `null`: `full_name`, `html_url`, `description`, `default_branch`, `private`, `archived`, `pushed_at`, `deleted_on_github`, `fetched_at`) and `members` (`username`, `role`, `created`, in joining order) |

Anything else a caller sends:
- **No token, or a wrong one:** 401 with `WWW-Authenticate: Token`.
- **A project the caller isn't in:** 404 (an invitation doesn't count).
- **A write:** 405.
- **A page past the end:** 404.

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

## Adding an endpoint

Read through the same queryset the web page uses. List the serializer's
fields explicitly. Mix in `RefusalThrottleMixin`, keep it read-only unless
the plan says otherwise, and give it a case in `tests/test_api.py`'s 401 test (the security walks find
`api:*` URLs by themselves).
