"""What a superuser saves on the Integrations page: one row per service, always pk 1.

Secrets are kept only as ciphertext (`accounts.crypto` with `settings.SITE_SECRET_KEYS`).
They never leave the server: the forms never render them, and nothing logs them. A row
records who changed it last and when. No row means nothing was saved: the environment's
values apply (`integrations.config`).
"""

from django.conf import settings
from django.db import models

from accounts import crypto

from . import mail_providers as providers

SINGLETON = 1


class Integration(models.Model):
    """A service's saved settings: its secret (encrypted) and who changed it last."""

    secret_ciphertext = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(null=True, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        abstract = True

    @classmethod
    def load(cls):
        """The saved row, or a blank unsaved one when nothing has been saved yet."""
        return cls.objects.filter(pk=SINGLETON).first() or cls(pk=SINGLETON)

    @property
    def has_secret(self) -> bool:
        """Whether a secret is stored (readable or not)."""
        return bool(self.secret_ciphertext)

    def read_secret(self) -> str:
        """The stored secret, "" when none, or "" when the keys can't read it (a changed
        SITE_SECRET_KEYS): an unreadable secret counts as none, and the page says so."""
        if not self.secret_ciphertext:
            return ""
        try:
            return crypto.decrypt(self.secret_ciphertext, settings.SITE_SECRET_KEYS)
        except (crypto.Unreadable, crypto.KeyMissing):
            return ""

    @property
    def secret_unreadable(self) -> bool:
        """A secret is stored, but the configured keys can't read it."""
        return self.has_secret and not self.read_secret()

    def set_secret(self, plain: str) -> None:
        """Store `plain` encrypted ("" removes the secret). Raises crypto.KeyMissing when
        SITE_SECRET_KEYS is empty."""
        self.secret_ciphertext = crypto.encrypt(plain, settings.SITE_SECRET_KEYS) if plain else ""


class TurnstileSettings(Integration):
    """Cloudflare Turnstile's site key (public: it's in the page) and secret key."""

    site_key = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = "Turnstile settings"
        verbose_name_plural = "Turnstile settings"

    def __str__(self) -> str:
        return "Turnstile settings"

    @property
    def saved(self) -> bool:
        """Both keys are saved and the secret is readable."""
        return bool(self.site_key and self.read_secret())


class EmailSettings(Integration):
    """The email provider: a preset (`integrations.providers`) or any SMTP server, its
    connection, its login (the secret is the password, API key or token) and the From
    address. Blank connection fields take the preset's values."""

    provider = models.CharField(
        max_length=20, choices=providers.PROVIDER_CHOICES, default=providers.ENVIRONMENT
    )
    host = models.CharField(max_length=253, blank=True)
    port = models.PositiveIntegerField(null=True, blank=True)
    security = models.CharField(
        max_length=10, choices=providers.SECURITY_CHOICES, blank=True, default=""
    )
    username = models.CharField(max_length=254, blank=True)
    from_email = models.CharField(max_length=254, blank=True)

    class Meta:
        verbose_name = "Email settings"
        verbose_name_plural = "Email settings"

    def __str__(self) -> str:
        return "Email settings"
