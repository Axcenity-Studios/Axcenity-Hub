"""Encryption at rest for secrets the Hub must keep, such as members' GitHub tokens.

Fernet (AES-128-CBC with an HMAC-SHA256 tag) with keys from the environment only, read on
every call so tests and rotation see the current value: `settings.GITHUB_TOKEN_KEYS` by
default, or the list a caller passes (the Integrations page's secrets use
`settings.SITE_SECRET_KEYS`). The first key encrypts; every key decrypts, so a new key goes
first and an old one stays listed until every row is re-encrypted. Nothing here logs a value
or puts one in an exception message.
"""

from collections.abc import Sequence

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings


class KeyMissing(RuntimeError):
    """No encryption key is configured (the key list is empty)."""


class Unreadable(ValueError):
    """A stored value can't be decrypted with any configured key (or isn't ciphertext)."""


def is_configured(keys: Sequence[str] | None = None) -> bool:
    """Whether at least one key is set (GITHUB_TOKEN_KEYS unless `keys` is given)."""
    return bool(settings.GITHUB_TOKEN_KEYS if keys is None else keys)


def _cipher(keys: Sequence[str] | None) -> MultiFernet:
    keys = list(settings.GITHUB_TOKEN_KEYS if keys is None else keys)
    if not keys:
        raise KeyMissing("no encryption key is set")
    try:
        return MultiFernet([Fernet(key) for key in keys])
    except (ValueError, TypeError):
        # Fernet's own message never contains the key, but say nothing about it either way.
        raise KeyMissing("an encryption key isn't a Fernet key") from None


def encrypt(plain: str, keys: Sequence[str] | None = None) -> str:
    """Encrypt `plain` with the first key (of GITHUB_TOKEN_KEYS, or `keys`); returns ASCII
    ciphertext."""
    return _cipher(keys).encrypt(plain.encode("utf-8")).decode("ascii")


def decrypt(stored: str, keys: Sequence[str] | None = None) -> str:
    """Decrypt a value `encrypt` produced, with whichever key (of GITHUB_TOKEN_KEYS, or
    `keys`) made it."""
    try:
        return _cipher(keys).decrypt(stored.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeError):
        raise Unreadable("the stored value can't be decrypted with the configured keys") from None
