"""Members' API tokens: making, checking, rotating and revoking them.

A key is `axh_` and 43 random URL-safe characters (256 bits). Only its SHA-256 is stored
(`ApiToken.digest`), so neither the database nor any page can give it back: the member sees
it once, on the page that made it. `authenticate_key` is the one place a key is checked.
"""

import hashlib
import secrets
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

from accounts.limits import LimitReached, lock_member

from . import strings
from .models import ApiToken

KEY_PREFIX = "axh_"
PREFIX_LENGTH = len(KEY_PREFIX) + 6  # what the member sees: "axh_" and six more
# `last_used` is written at most this often per token, not on every request.
LAST_USED_EVERY = timedelta(minutes=1)


def digest(key: str) -> str:
    """The SHA-256 of `key`, as stored in `ApiToken.digest`."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def new_key() -> str:
    """A fresh random key."""
    return KEY_PREFIX + secrets.token_urlsafe(32)


def create_token(user, name: str) -> tuple[ApiToken, str]:
    """Make a token called `name` for `user`; returns it and its key, which is never stored.

    Raises LimitReached when the member already has `ApiToken.LIMIT_PER_MEMBER` tokens. The
    count and the insert run under the member's lock, so tokens made at once can't pass it.
    """
    key = new_key()
    with transaction.atomic():
        lock_member(user)
        if ApiToken.objects.filter(user=user).count() >= ApiToken.LIMIT_PER_MEMBER:
            raise LimitReached(strings.TOKEN_LIMIT)
        token = ApiToken.objects.create(
            user=user, name=name, prefix=key[:PREFIX_LENGTH], digest=digest(key)
        )
    return token, key


def rotate_token(user, pk: int) -> tuple[ApiToken, str] | None:
    """Give `user`'s token `pk` a new key; returns it and the key, or None when they have no
    such token (someone else's included).

    The token keeps its name and place in the list; its old key stops working at once, and
    `last_used` starts again (the new key hasn't been used).
    """
    key = new_key()
    with transaction.atomic():
        token = ApiToken.objects.select_for_update().filter(user=user, pk=pk).first()
        if token is None:
            return None
        token.prefix, token.digest, token.last_used = key[:PREFIX_LENGTH], digest(key), None
        token.save(update_fields=["prefix", "digest", "last_used"])
    return token, key


def revoke_token(user, pk: int) -> bool:
    """Delete `user`'s token `pk`; False when they have no such token (someone else's
    included). The key stops working at once."""
    deleted, _ = ApiToken.objects.filter(user=user, pk=pk).delete()
    return bool(deleted)


def authenticate_key(key: str, *, now: datetime | None = None) -> ApiToken | None:
    """The token whose key is `key`, with its user, or None.

    Records the use in `last_used` when it was last written more than `LAST_USED_EVERY`
    ago (one UPDATE a minute at most, not one a request). Doesn't check the user is active:
    the caller does (api.authentication).
    """
    token = ApiToken.objects.select_related("user").filter(digest=digest(key)).first()
    if token is None:
        return None
    now = timezone.now() if now is None else now
    if token.last_used is None or now - token.last_used >= LAST_USED_EVERY:
        ApiToken.objects.filter(pk=token.pk).update(last_used=now)
        token.last_used = now
    return token
