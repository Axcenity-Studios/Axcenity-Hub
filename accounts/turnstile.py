"""Cloudflare Turnstile: a check that a person, not a script, sent a form.

It supplements the server-side protections (the honeypot and the rate limits) and never
replaces them: those run whatever Turnstile says. It's on when both keys are set: the ones
a superuser saved on the Integrations page, else TURNSTILE_SITE_KEY and
TURNSTILE_SECRET_KEY from the environment (`integrations.config.turnstile`); off otherwise,
as in development by default. When it's on, it fails closed: a missing, refused or
unverifiable token (Cloudflare down, a timeout, a bad reply) refuses the form.
"""

import requests

SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
SCRIPT_URL = "https://challenges.cloudflare.com/turnstile/v0/api.js"
# The form field Cloudflare's widget fills in.
RESPONSE_FIELD = "cf-turnstile-response"
# Cloudflare's documented maximum token length.
MAX_TOKEN_LENGTH = 2048
TIMEOUT = 5  # seconds


def keys():
    """The keys in effect and where they came from (`integrations.config.Turnstile`)."""
    from integrations.config import turnstile  # integrations builds on accounts

    return turnstile()


def is_enabled() -> bool:
    """True when both Turnstile keys are configured."""
    return keys().enabled


def verify(token: str, remote_ip: str = "", *, secret: str | None = None) -> bool:
    """Ask Cloudflare whether `token` is a valid, unused Turnstile response, with `secret`
    (the secret key in effect when not given).

    False for an empty or over-long token, with no secret key, and for any failure to get a
    clear yes (network errors, timeouts, non-200 replies, malformed JSON): it fails closed.
    """
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return False
    secret = keys().secret_key if secret is None else secret
    if not secret:
        return False
    data = {"secret": secret, "response": token}
    if remote_ip:
        data["remoteip"] = remote_ip
    try:
        response = requests.post(SITEVERIFY_URL, data=data, timeout=TIMEOUT)
        if response.status_code != 200:
            return False
        return response.json().get("success") is True
    except (requests.RequestException, ValueError, AttributeError):
        return False
