"""The configuration in effect for each external service: what a superuser saved on the
Integrations page, else the environment's.

Read on every use (one small query), so a change applies at once in every process with
no restart and no cache to go stale. A saved value counts only when it's complete and its
secret is readable; otherwise the environment's applies, and the page says why.
"""

from dataclasses import dataclass

from django.conf import settings

from . import mail_providers as providers
from .models import EmailSettings, PterodactylSettings, TurnstileSettings

SITE = "site"
ENVIRONMENT = "environment"


@dataclass(frozen=True)
class Turnstile:
    """Turnstile's keys in effect and where they came from ("" when it's off)."""

    site_key: str
    secret_key: str
    source: str

    @property
    def enabled(self) -> bool:
        return bool(self.site_key and self.secret_key)


def turnstile() -> Turnstile:
    """The saved keys when both are saved and readable, else the environment's."""
    saved = TurnstileSettings.load()
    secret = saved.read_secret()
    if saved.site_key and secret:
        return Turnstile(saved.site_key, secret, SITE)
    site_key, secret_key = settings.TURNSTILE_SITE_KEY, settings.TURNSTILE_SECRET_KEY
    return Turnstile(site_key, secret_key, ENVIRONMENT if site_key and secret_key else "")


@dataclass(frozen=True)
class Smtp:
    """A saved provider's SMTP connection, its presets filled in."""

    provider: providers.Provider
    host: str
    port: int
    security: str
    username: str
    password: str

    def options(self) -> dict:
        """Keyword arguments for Django's SMTP backend."""
        return {
            "host": self.host,
            "port": self.port,
            "username": self.username,
            "password": self.password,
            "use_tls": self.security == providers.STARTTLS,
            "use_ssl": self.security == providers.SSL,
            "timeout": 10,
        }

    def __repr__(self) -> str:  # never the password, even in a traceback's locals
        return f"Smtp({self.provider.key!r}, {self.host!r}:{self.port})"


def resolve(saved: EmailSettings) -> Smtp | None:
    """`saved`'s SMTP connection, or None when it names the environment or is incomplete
    (no readable secret where one is needed, no host)."""
    provider = providers.PROVIDERS.get(saved.provider)
    if provider is None:
        return None
    secret = saved.read_secret()
    host = saved.host or provider.host
    if not host or (not secret and provider.key != providers.SMTP):
        return None
    username = saved.username or (secret if provider.username_is_secret else provider.username)
    return Smtp(
        provider=provider,
        host=host,
        port=saved.port or provider.port,
        security=saved.security or provider.security,
        username=username,
        password=secret,
    )


def smtp() -> Smtp | None:
    """The saved provider's connection, or None to use the environment's mailer."""
    return resolve(EmailSettings.load())


def from_email() -> str:
    """The From address: the saved one, else DEFAULT_FROM_EMAIL."""
    return EmailSettings.load().from_email or settings.DEFAULT_FROM_EMAIL


@dataclass(frozen=True)
class Pterodactyl:
    """The game-server panel in effect ("" fields when it's off) and where it came from."""

    url: str
    application_key: str
    client_key: str
    source: str

    @property
    def enabled(self) -> bool:
        return bool(self.url and self.application_key and self.client_key)

    def __repr__(self) -> str:  # never a key, even in a traceback's locals
        return f"Pterodactyl({self.url!r}, {self.source!r})"


def pterodactyl() -> Pterodactyl:
    """The saved panel when its address and both keys are saved and readable, else the
    environment's (`PTERODACTYL_*`)."""
    saved = PterodactylSettings.load()
    application, client = saved.read_secret(), saved.read_client_key()
    if saved.panel_url and application and client:
        return Pterodactyl(saved.panel_url.rstrip("/"), application, client, SITE)
    url = settings.PTERODACTYL_URL
    application, client = settings.PTERODACTYL_APPLICATION_KEY, settings.PTERODACTYL_CLIENT_KEY
    complete = bool(url and application and client)
    return Pterodactyl(url, application, client, ENVIRONMENT if complete else "")
