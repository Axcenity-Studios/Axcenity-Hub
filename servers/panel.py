"""The game-server panel (Pterodactyl) over its HTTP API: the only module that calls it.

Two keys, both a panel administrator's (`integrations.config.pterodactyl`):

- the **Application API** (`/api/application/…`, the `ptla_` key) manages panel users and
  lists whose servers are whose;
- the **Client API** (`/api/client/…`, the `ptlc_` key) reads a server's state and usage,
  sends power signals and console commands, and hands out the console's socket token.

The administrator's Client API key reaches every server, so the Hub must check that the
member owns a server before calling any `client_*` function here (`servers.services`).
Members never get a key or sign in to the panel.

Every failure (no panel configured, a timeout, a refused key, a 5xx, a body that isn't the
JSON we expect) raises `PanelError`; a server or user the panel doesn't have raises
`PanelNotFound`. Nothing here logs a key, and errors never carry one.
"""

from dataclasses import dataclass

import requests

from integrations import config

# (connect, read) seconds: a page waits at most this long for the panel.
TIMEOUT = (3.05, 8)
HEADERS = {"Accept": "application/json", "User-Agent": "axcenity-hub"}
POWER_SIGNALS = ("start", "stop", "restart", "kill")


class PanelError(Exception):
    """The panel couldn't be reached or refused the request. `reason` is one of
    "unconfigured", "unreachable", "refused" (401/403), "invalid" (422), "failed"."""

    def __init__(self, reason: str, status: int | None = None):
        super().__init__(reason)
        self.reason = reason
        self.status = status


class PanelNotFound(PanelError):
    """The panel has no such user or server (a 404)."""

    def __init__(self):
        super().__init__("not_found", 404)


@dataclass(frozen=True)
class Connection:
    url: str
    key: str


def _connection(kind: str) -> Connection:
    panel = config.pterodactyl()
    if not panel.enabled:
        raise PanelError("unconfigured")
    return Connection(
        panel.url, panel.application_key if kind == "application" else panel.client_key
    )


def enabled() -> bool:
    """Whether a panel is configured (address and both keys)."""
    return config.pterodactyl().enabled


def _request(kind: str, method: str, path: str, *, params=None, payload=None) -> dict | None:
    """One call to the panel's `kind` ("application" or "client") API. Returns the JSON body,
    or None for a 204. Raises PanelNotFound for a 404 and PanelError for anything else."""
    connection = _connection(kind)
    headers = {**HEADERS, "Authorization": f"Bearer {connection.key}"}
    try:
        response = requests.request(
            method,
            f"{connection.url}/api/{kind}/{path}",
            params=params,
            json=payload,
            headers=headers,
            timeout=TIMEOUT,
            allow_redirects=False,
        )
    except requests.RequestException:
        raise PanelError("unreachable") from None
    if response.status_code == 404:
        raise PanelNotFound
    if response.status_code in (401, 403):
        raise PanelError("refused", response.status_code)
    if response.status_code == 422:
        raise PanelError("invalid", 422)
    if response.status_code == 204:
        return None
    if not 200 <= response.status_code < 300:
        raise PanelError("failed", response.status_code)
    try:
        body = response.json()
    except ValueError:
        raise PanelError("failed", response.status_code) from None
    if not isinstance(body, dict):
        raise PanelError("failed", response.status_code)
    return body


def _attributes(body: dict | None) -> dict:
    attributes = (body or {}).get("attributes")
    if not isinstance(attributes, dict):
        raise PanelError("failed")
    return attributes


# ---------- Application API: users and who owns what ----------


def find_user(external_id: str) -> dict | None:
    """The panel user with this external id, or None."""
    try:
        return _attributes(_request("application", "GET", f"users/external/{external_id}"))
    except PanelNotFound:
        return None


def find_user_by_email(email: str) -> dict | None:
    """The panel user with this email address, or None."""
    body = _request("application", "GET", "users", params={"filter[email]": email})
    for item in (body or {}).get("data") or []:
        attributes = item.get("attributes") if isinstance(item, dict) else None
        if isinstance(attributes, dict) and attributes.get("email", "").lower() == email.lower():
            return attributes
    return None


def create_user(*, external_id: str, username: str, email: str, first: str, last: str,
                password: str) -> dict:  # fmt: skip
    """Make a panel user. `password` is random and never shown: members don't sign in there."""
    payload = {
        "external_id": external_id,
        "username": username,
        "email": email,
        "first_name": first,
        "last_name": last,
        "password": password,
    }
    return _attributes(_request("application", "POST", "users", payload=payload))


def update_user(user_id: int, *, external_id: str, username: str, email: str, first: str,
                last: str) -> dict:  # fmt: skip
    """Bring a panel user's details in line with the member's."""
    payload = {
        "external_id": external_id,
        "username": username,
        "email": email,
        "first_name": first,
        "last_name": last,
    }
    return _attributes(_request("application", "PATCH", f"users/{user_id}", payload=payload))


def user_servers_with_user(user_id: int) -> tuple[dict, list[dict]]:
    """A panel user (their attributes) and the servers they own (the Application API's
    attributes for each), in one call."""
    body = _request("application", "GET", f"users/{user_id}", params={"include": "servers"})
    user = _attributes(body)
    servers = (user.get("relationships") or {}).get("servers") or {}
    result = []
    for item in servers.get("data") or []:
        attributes = item.get("attributes") if isinstance(item, dict) else None
        if isinstance(attributes, dict) and isinstance(attributes.get("identifier"), str):
            result.append(attributes)
    return user, result


# ---------- Client API: one server (only after checking the member owns it) ----------


def client_server(identifier: str) -> dict:
    """A server's details: name, limits, allocations, whether it's installing or suspended."""
    return _attributes(_request("client", "GET", f"servers/{identifier}"))


def client_resources(identifier: str) -> dict:
    """A server's state ("running", "offline", …) and its usage now."""
    return _attributes(_request("client", "GET", f"servers/{identifier}/resources"))


def client_power(identifier: str, signal: str) -> None:
    """Send `signal` (start, stop, restart or kill) to a server."""
    if signal not in POWER_SIGNALS:
        raise PanelError("invalid")
    _request("client", "POST", f"servers/{identifier}/power", payload={"signal": signal})


def client_command(identifier: str, command: str) -> None:
    """Type `command` into a running server's console."""
    _request("client", "POST", f"servers/{identifier}/command", payload={"command": command})


def client_console(identifier: str) -> dict:
    """The console's socket address and a short-lived token for it ({"socket", "token"})."""
    data = (_request("client", "GET", f"servers/{identifier}/websocket") or {}).get("data")
    if not isinstance(data, dict) or not data.get("socket") or not data.get("token"):
        raise PanelError("failed")
    return {"socket": str(data["socket"]), "token": str(data["token"])}
