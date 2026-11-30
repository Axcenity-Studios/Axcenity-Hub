"""Which Hub account each Toolbox account becomes: `plan_accounts()`.

The rules, in order, for each Toolbox account:

1. **Skip** it when the operator said so (`--skip`), or when it's one of the Toolbox's demo
   members (packs.demo.DEMO_USERS): their password is published, so no import brings them
   in; `seed_toolbox_demo` makes the Hub's own.
2. **Merge** it into a Hub account only when its email is verified on both sides: the
   source records the address as verified (today's Toolbox never does, so it never merges)
   and the Hub account's address is verified. The Hub account keeps its password, email
   and rights.
3. Any other email match is a **collision**: a Toolbox email the source never verified, or
   a Hub address that isn't verified. So is a username the Hub has in any case, one it
   refuses (its validators or reserved names), and two Toolbox accounts that would become
   the same Hub account or share an address.
4. Otherwise **create** it, under its own username or the operator's `--rename`.

Emails are compared trimmed and lower-cased (source.normalize_email).
"""

from dataclasses import dataclass, replace

from allauth.account.adapter import get_adapter
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from packs.demo import DEMO_USERS

from .source import normalize_email


class Outcome:
    CREATE = "create"
    MERGE = "merge"
    SKIP = "skip"
    COLLISION = "collision"


@dataclass(frozen=True)
class Decision:
    """What happens to one Toolbox account."""

    source_id: int
    username: str  # the Toolbox's
    outcome: str
    hub_username: str = ""  # the Hub account's (made or merged into)
    hub_user_id: int | None = None  # the Hub account merged into
    email: str = ""  # normalized; "" when it has none
    email_verified: bool = False  # verified in the source
    reason: str = ""

    @property
    def imported(self) -> bool:
        return self.outcome in (Outcome.CREATE, Outcome.MERGE)


def _collision(decision: Decision, reason: str) -> Decision:
    return replace(
        decision, outcome=Outcome.COLLISION, hub_username="", hub_user_id=None, reason=reason
    )


def _decide(row: dict, verified: set[str], renames: dict[str, str], skips: set[str]) -> Decision:
    user_model = get_user_model()
    username = row["username"]
    email = normalize_email(row["email"])
    base = Decision(
        row["id"],
        username,
        Outcome.CREATE,
        email=email,
        email_verified=bool(email) and email in verified,
    )

    if username in skips:
        return replace(base, outcome=Outcome.SKIP, reason="left behind (--skip)")
    if username in DEMO_USERS:
        return replace(
            base,
            outcome=Outcome.SKIP,
            reason="a Toolbox demo member, never imported (seed_toolbox_demo)",
        )

    if email:
        addresses = EmailAddress.objects.filter(email__iexact=email)
        hub_verified = addresses.filter(verified=True).select_related("user").first()
        if hub_verified and base.email_verified:
            return replace(
                base,
                outcome=Outcome.MERGE,
                hub_user_id=hub_verified.user_id,
                hub_username=hub_verified.user.get_username(),
                reason="email verified in both",
            )
        if (
            hub_verified
            or addresses.exists()
            or user_model.objects.filter(email__iexact=email).exists()
        ):
            if not base.email_verified:
                return _collision(
                    base,
                    f"its email {email} matches a Hub account's, but the Toolbox never verified it",
                )
            return _collision(
                base, f"its email {email} matches a Hub account whose address isn't verified"
            )

    hub_username = renames.get(username, username)
    if user_model.objects.filter(username__iexact=hub_username).exists():
        return _collision(base, f"the username {hub_username!r} is taken in the Hub")
    try:
        get_adapter().clean_username(hub_username, shallow=True)
    except ValidationError as error:
        return _collision(
            base, f"the Hub refuses the username {hub_username!r}: {' '.join(error.messages)}"
        )
    return replace(base, hub_username=hub_username)


def plan_accounts(
    users: list[dict],
    *,
    verified_emails: dict[int, set[str]],
    renames: dict[str, str],
    skips: set[str],
) -> list[Decision]:
    """A Decision for every Toolbox account (`users`: the source's auth_user rows).

    `verified_emails` holds each source user's addresses the source verified;
    `renames` (Toolbox username -> Hub username) and `skips` (Toolbox usernames) are the
    operator's answers to collisions, matched exactly: the Toolbox's usernames are
    case-sensitive, so "Twin" and "twin" can be two accounts. Reads the Hub, never writes
    to it.
    """
    decisions = [
        _decide(row, verified_emails.get(row["id"], set()), renames, skips) for row in users
    ]

    # Two Toolbox accounts that would land on one Hub account, one username or one address.
    def clashing(key) -> set[int]:
        seen: dict = {}
        for decision in decisions:
            value = key(decision)
            if value:
                seen.setdefault(value, []).append(decision.source_id)
        return {source_id for ids in seen.values() if len(ids) > 1 for source_id in ids}

    shared = (
        clashing(lambda d: d.hub_user_id if d.outcome == Outcome.MERGE else None)
        | clashing(lambda d: d.hub_username.lower() if d.outcome == Outcome.CREATE else None)
        | clashing(lambda d: d.email if d.imported else None)
    )
    return [
        _collision(
            d, "another Toolbox account would become the same Hub account, username or email"
        )
        if d.source_id in shared
        else d
        for d in decisions
    ]
