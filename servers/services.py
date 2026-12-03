"""Game servers for a member: their panel account, their servers, and acting on one.

The panel (Pterodactyl, `servers.panel`) holds the servers; the Hub decides who may see and
act on each. **A member reaches a server only if the panel says their panel user owns it**
(`owned`): every page and action asks the panel first, so a server moved to someone else
leaves the old owner's reach at once. Anything else is `NotOwned`, which the views answer
with a 404, as for a server that doesn't exist.

A member's panel user is made the first time they open Game servers (`link`), named after
them, with their verified email address, external id `hub-<pk>` and a random password
nobody is told: members never sign in to the panel. An existing panel user with the same
email address and no other external id is adopted instead (a server an admin set up before
the member arrived), but never a panel administrator. Each visit brings the panel user's
username, email and name back in line with the member's (`sync`).
"""

import re
import secrets
from dataclasses import dataclass

from django.db import IntegrityError, transaction

from accounts.limits import lock_member
from accounts.models import Profile

from . import panel, strings
from .models import PanelAccount

EXTERNAL_PREFIX = "hub-"
USERNAME_JUNK = re.compile(r"[^a-z0-9_.-]+")
IDENTIFIER = re.compile(r"^[0-9a-f]{8}$")
COMMAND_LIMIT = 200
WARNING, DANGER = 0.7, 0.9


class NotOwned(Exception):
    """The member doesn't own that server (or it doesn't exist)."""


def external_id(user) -> str:
    return f"{EXTERNAL_PREFIX}{user.pk}"


def panel_details(user) -> dict:
    """What the member's panel user should say: a username the panel accepts (lower case,
    letters, digits, `_ . -`, starting and ending with a letter or digit, unique through
    the member's pk), their email, and a first and last name (the panel needs both)."""
    base = USERNAME_JUNK.sub("_", user.get_username().lower()).strip("._-")[:40] or "member"
    profile = Profile.objects.filter(user=user).first()
    name = (profile.name if profile else "") or user.get_username()
    first, _, last = name.partition(" ")
    return {
        "external_id": external_id(user),
        "username": f"{base}-{user.pk}",
        "email": user.email,
        "first": first[:191] or "Member",
        "last": last[:191] or "Member",
    }


def link(user) -> PanelAccount:
    """The member's panel account, made (or adopted) on first use. Raises panel.PanelError
    when the panel can't be reached or refuses, and nothing is stored then."""
    account = PanelAccount.objects.filter(user=user).first()
    if account:
        return account
    details = panel_details(user)
    with transaction.atomic():
        lock_member(user)  # two tabs opening Game servers at once make one panel user
        account = PanelAccount.objects.filter(user=user).first()
        if account:
            return account
        found = panel.find_user(details["external_id"])
        if found is None and user.email:
            same_email = panel.find_user_by_email(user.email)
            if (
                same_email
                and not same_email.get("root_admin")
                and same_email.get("external_id") in (None, "")
            ):
                found = panel.update_user(int(same_email["id"]), **details)
        if found is None:
            found = panel.create_user(**details, password=secrets.token_urlsafe(32))
        try:
            with transaction.atomic():
                return PanelAccount.objects.create(user=user, panel_user_id=int(found["id"]))
        except (IntegrityError, KeyError, TypeError, ValueError):
            raise panel.PanelError("invalid") from None


def sync(user, account: PanelAccount, panel_user: dict) -> None:
    """Bring the panel user's username, email and name in line with the member's, when the
    member changed them in the Hub. Best effort: a refusal leaves the old details."""
    details = panel_details(user)
    current = {
        "external_id": panel_user.get("external_id"),
        "username": panel_user.get("username"),
        "email": panel_user.get("email"),
        "first": panel_user.get("first_name"),
        "last": panel_user.get("last_name"),
    }
    if current != details:
        try:
            panel.update_user(account.panel_user_id, **details)
        except panel.PanelError:
            pass


def owned_servers(user) -> list[dict]:
    """The servers the member's panel user owns, as the Application API describes them,
    after `sync`. Links the account first when needed."""
    account = link(user)
    try:
        panel_user, servers = panel.user_servers_with_user(account.panel_user_id)
    except panel.PanelNotFound:
        # The panel user was deleted on the panel's side: link afresh next time.
        account.delete()
        return []
    sync(user, account, panel_user)
    return servers


def owned(user, identifier: str) -> dict:
    """The member's server with this identifier, or NotOwned. The identifier is checked
    against the panel's form (8 hex digits) before the panel is asked anything."""
    if not IDENTIFIER.match(identifier or ""):
        raise NotOwned
    for server in owned_servers(user):
        if server["identifier"] == identifier:
            return server
    raise NotOwned


# ---------- What the pages show ----------


@dataclass(frozen=True)
class Meter:
    label: str
    used: str
    limit: str
    percent: int | None
    level: str  # "ok", "warn" or "bad"


@dataclass(frozen=True)
class Server:
    identifier: str
    name: str
    description: str
    state: str
    state_label: str
    address: str
    uptime: str
    meters: tuple[Meter, ...]
    busy: bool  # installing, transferring or suspended: no power or commands

    @property
    def running(self) -> bool:
        return self.state in ("running", "starting")


def size(value: float | None) -> str:
    """Bytes in words: 512 MiB, 1.5 GiB."""
    if value is None:
        return strings.UNKNOWN
    for unit, scale in (("GiB", 1024**3), ("MiB", 1024**2), ("KiB", 1024)):
        if value >= scale:
            number = value / scale
            return f"{number:.1f} {unit}" if number < 10 else f"{number:.0f} {unit}"
    return f"{value:.0f} B"


def duration(milliseconds: int | None) -> str:
    """An uptime in words: 3 d 4 h, 2 h 5 min, 45 s."""
    if not milliseconds:
        return ""
    seconds = int(milliseconds) // 1000
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    if days:
        return f"{days} d {hours} h"
    if hours:
        return f"{hours} h {minutes} min"
    if minutes:
        return f"{minutes} min"
    return f"{seconds} s"


def meter(label: str, used: float | None, limit: float, text) -> Meter:
    """A usage meter: `limit` 0 means none (no bar)."""
    if used is None:
        return Meter(
            label, strings.UNKNOWN, text(limit) if limit else strings.UNLIMITED, None, "ok"
        )
    if not limit:
        return Meter(label, text(used), strings.UNLIMITED, None, "ok")
    share = max(0.0, used / limit)
    level = "bad" if share >= DANGER else "warn" if share >= WARNING else "ok"
    return Meter(label, text(used), text(limit), min(100, round(share * 100)), level)


def address(details: dict | None) -> str:
    """The server's default address (`ip_alias` when the panel has one), or ""."""
    allocations = ((details or {}).get("relationships") or {}).get("allocations") or {}
    for item in allocations.get("data") or []:
        attributes = item.get("attributes") if isinstance(item, dict) else None
        if isinstance(attributes, dict) and attributes.get("is_default"):
            host = attributes.get("ip_alias") or attributes.get("ip") or ""
            port = attributes.get("port")
            return f"{host}:{port}" if host and port else ""
    return ""


def describe(owned_server: dict) -> Server:
    """A server as the pages show it: the Application API's record, plus its live state and
    usage from the Client API. A server the panel can't report on shows as Unknown."""
    identifier = owned_server["identifier"]
    limits = owned_server.get("limits") or {}
    try:
        details = panel.client_server(identifier)
        live = panel.client_resources(identifier)
    except panel.PanelError:
        details, live = None, None
    resources = (live or {}).get("resources") or {}
    state = str((live or {}).get("current_state") or "unknown")
    if owned_server.get("suspended") or (details or {}).get("is_suspended"):
        state = "suspended"
    elif (details or {}).get("is_installing") or owned_server.get("status") == "installing":
        state = "installing"
    busy = state in ("suspended", "installing") or bool((details or {}).get("is_transferring"))
    mib = 1024**2

    def percent(value: float) -> str:
        return f"{value:.0f}%"

    meters = (
        meter(strings.CPU, resources.get("cpu_absolute"), limits.get("cpu") or 0, percent),
        meter(
            strings.MEMORY, resources.get("memory_bytes"), (limits.get("memory") or 0) * mib, size
        ),
        meter(strings.DISK, resources.get("disk_bytes"), (limits.get("disk") or 0) * mib, size),
    )
    return Server(
        identifier=identifier,
        name=str(owned_server.get("name") or identifier),
        description=str(owned_server.get("description") or ""),
        state=state if state in strings.STATES else "unknown",
        state_label=strings.STATES.get(state, strings.STATES["unknown"]),
        address=address(details),
        uptime=duration(resources.get("uptime")) if state == "running" else "",
        meters=meters,
        busy=busy,
    )


# ---------- Acting on one of the member's servers ----------


def power(user, identifier: str, signal: str) -> dict:
    """Send `signal` to the member's server. NotOwned, or panel.PanelError."""
    server = owned(user, identifier)
    panel.client_power(identifier, signal)
    return server


def command(user, identifier: str, text: str) -> dict:
    """Type `text` into the member's server's console. NotOwned, or panel.PanelError."""
    server = owned(user, identifier)
    panel.client_command(identifier, text)
    return server


def console(user, identifier: str) -> dict:
    """The console's socket and a fresh token for the member's server."""
    owned(user, identifier)
    return panel.client_console(identifier)
