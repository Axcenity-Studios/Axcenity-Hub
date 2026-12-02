"""The fresh check before a member makes an API token.

A token signs API requests without two-factor, so making one asks for a new
re-authentication every time, stricter than allauth's `reauthentication_required`:

- Signing in doesn't count; only a re-authentication does (allauth records those with
  `reauthenticated`), within allauth's `ACCOUNT_REAUTHENTICATION_TIMEOUT`.
- A member with two-factor on must re-authenticate with it (their app or a recovery code);
  a password alone doesn't count. Others use their password (or an emailed code).
- Each re-authentication makes one token: the next token needs a newer one.

allauth keeps its records in the session (`get_authentication_records`) and replays the
suspended POST once the member has re-authenticated (`suspend_request`).
"""

import time

from allauth.account import app_settings
from allauth.account.internal.flows.login import get_authentication_records
from allauth.account.internal.flows.reauthentication import suspend_request
from allauth.mfa.utils import is_mfa_enabled
from django.http import HttpRequest, HttpResponseRedirect
from django.urls import reverse

# The time of the re-authentication the member's last token used.
USED_SESSION_KEY = "api_token_reauthentication_used"


def accepted_methods(user) -> frozenset[str]:
    """The re-authentication methods that count for `user`: "mfa" only when two-factor is on."""
    return frozenset({"mfa"}) if is_mfa_enabled(user) else frozenset({"password", "code", "mfa"})


def recent_reauthentication(request: HttpRequest, *, now: float | None = None) -> float | None:
    """When the member last re-authenticated in a way that counts, if that's within
    allauth's REAUTHENTICATION_TIMEOUT; otherwise None. Signing in doesn't count. The
    Integrations page uses this as is; a token also needs it unused
    (`fresh_reauthentication`)."""
    now = time.time() if now is None else now
    accepted = accepted_methods(request.user)
    times = [
        record["at"]
        for record in get_authentication_records(request, request.user)
        if record.get("reauthenticated") and record.get("method") in accepted
    ]
    if not times:
        return None
    latest = max(times)
    if now - latest >= app_settings.REAUTHENTICATION_TIMEOUT:
        return None
    return latest


def fresh_reauthentication(request: HttpRequest, *, now: float | None = None) -> float | None:
    """When the member re-authenticated in a way that counts, if that's recent enough and
    no token has used it yet; otherwise None."""
    latest = recent_reauthentication(request, now=now)
    if latest is None or latest <= request.session.get(USED_SESSION_KEY, 0):
        return None
    return latest


def use(request: HttpRequest, at: float) -> None:
    """Spend the re-authentication made at `at` on one token."""
    request.session[USED_SESSION_KEY] = at


def ask(request: HttpRequest) -> HttpResponseRedirect:
    """Send the member to re-authenticate (two-factor's page when it's on), keeping this
    POST for allauth to replay afterwards."""
    page = "mfa_reauthenticate" if is_mfa_enabled(request.user) else "account_reauthenticate"
    return suspend_request(request, reverse(page))
