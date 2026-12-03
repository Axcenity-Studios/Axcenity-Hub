"""The Integrations page's forms. Secrets are password fields that never render a value; a
blank one keeps the saved secret. `save(user)` encrypts, stamps who and when, and stores."""

import re
from email.utils import parseaddr

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
    validate_email,
)
from django.utils import timezone
from django.utils.html import escape

from accounts import crypto

from . import mail_providers as providers
from . import strings
from .models import EmailSettings, PterodactylSettings, TurnstileSettings

CONTROL = re.compile(r"[\x00-\x1f\x7f]")
HOST = re.compile(
    r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*$"
)
PANEL_KEY = re.compile(r"^[A-Za-z0-9_]+$")
PANEL_URL = re.compile(r"^https?://[^/?#\s@]+$")
TURNSTILE_KEY = RegexValidator(r"^[A-Za-z0-9_.-]+$", strings.BAD_KEY)


def no_control_characters(value: str) -> None:
    """Refuse line breaks and control characters (no header or protocol injection)."""
    if CONTROL.search(value):
        raise ValidationError(strings.BAD_CHARACTERS)


def keys_ready() -> bool:
    """Whether SITE_SECRET_KEYS is set, so secrets can be saved."""
    return crypto.is_configured(settings.SITE_SECRET_KEYS)


class SecretField(forms.CharField):
    """A secret: a password input that never shows the saved value."""

    def __init__(self, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("max_length", 500)
        kwargs.setdefault("validators", [no_control_characters])
        kwargs.setdefault(
            "widget",
            forms.PasswordInput(
                render_value=False,
                attrs={"autocomplete": "new-password", "spellcheck": "false"},
            ),
        )
        super().__init__(**kwargs)


class IntegrationForm(forms.ModelForm):
    """Shared: refuse a new secret when there's no key to encrypt it with, and stamp saves."""

    secret_field = ""

    def clean(self):
        data = super().clean()
        if data.get(self.secret_field) and not keys_ready():
            raise ValidationError(strings.KEYS_MISSING, code="keys_missing")
        return data

    def stamp(self, row, user) -> None:
        row.updated_by = user
        row.updated_at = timezone.now()


class TurnstileForm(IntegrationForm):
    secret_field = "secret_key"
    secret_key = SecretField(label=strings.TURNSTILE_SECRET_KEY, max_length=200,
                             validators=[TURNSTILE_KEY])  # fmt: skip
    remove = forms.BooleanField(required=False, label=strings.TURNSTILE_REMOVE)

    class Meta:
        model = TurnstileSettings
        fields = ["site_key"]
        labels = {"site_key": strings.TURNSTILE_SITE_KEY}
        help_texts = {"site_key": strings.TURNSTILE_SITE_KEY_HELP}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["site_key"].validators.append(TURNSTILE_KEY)
        self.fields["site_key"].widget.attrs.update(autocomplete="off", spellcheck="false")

    def clean(self):
        data = super().clean()
        if data.get("remove"):
            return data
        if not data.get("site_key") and "site_key" not in self.errors:
            self.add_error("site_key", strings.TURNSTILE_NEED_SITE_KEY)
        if not data.get("secret_key") and not self.instance.read_secret():
            self.add_error("secret_key", strings.TURNSTILE_NEED_SECRET)
        return data

    def save(self, user) -> TurnstileSettings:
        row = super().save(commit=False)
        if self.cleaned_data["remove"]:
            row.site_key = ""
            row.set_secret("")
        elif self.cleaned_data["secret_key"]:
            row.set_secret(self.cleaned_data["secret_key"])
        self.stamp(row, user)
        row.save()
        return row


class EmailForm(IntegrationForm):
    secret_field = "secret"
    security = forms.ChoiceField(
        label=strings.EMAIL_SECURITY,
        required=False,
        choices=[("", strings.EMAIL_SECURITY_DEFAULT), *providers.SECURITY_CHOICES],
    )
    secret = SecretField(label=strings.EMAIL_SECRET)
    remove_secret = forms.BooleanField(required=False, label=strings.EMAIL_REMOVE_SECRET)

    class Meta:
        model = EmailSettings
        fields = ["provider", "host", "port", "security", "username", "from_email"]
        labels = {
            "provider": strings.EMAIL_PROVIDER,
            "host": strings.EMAIL_HOST,
            "port": strings.EMAIL_PORT,
            "username": strings.EMAIL_USERNAME,
            "from_email": strings.EMAIL_FROM,
        }
        help_texts = {
            "host": strings.EMAIL_HOST_HELP,
            "port": strings.EMAIL_PORT_HELP,
            "username": strings.EMAIL_USERNAME_HELP,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["port"].validators += [MinValueValidator(1), MaxValueValidator(65535)]
        self.fields["username"].validators.append(no_control_characters)
        # Help text is rendered unescaped (partials/form_field.html): escape the addresses.
        self.fields["from_email"].help_text = escape(strings.EMAIL_FROM_HELP).format(
            default=escape(settings.DEFAULT_FROM_EMAIL)
        )
        for name in ("host", "username", "from_email"):
            self.fields[name].widget.attrs.update(autocomplete="off", spellcheck="false")

    def clean_host(self) -> str:
        host = self.cleaned_data["host"].strip()
        if host and not HOST.match(host):
            raise ValidationError(strings.EMAIL_BAD_HOST)
        return host

    def clean_from_email(self) -> str:
        value = self.cleaned_data["from_email"].strip()
        if not value:
            return ""
        no_control_characters(value)
        name, address = parseaddr(value)
        try:
            validate_email(address)
        except ValidationError:
            raise ValidationError(strings.EMAIL_BAD_FROM) from None
        return value

    def clean(self):
        data = super().clean()
        provider = providers.PROVIDERS.get(data.get("provider", ""))
        if provider is None:  # the environment's: nothing else is needed
            return data
        if provider.key == providers.SMTP and not data.get("host") and "host" not in self.errors:
            self.add_error("host", strings.EMAIL_NEED_HOST)
        if provider.needs_username and not data.get("username"):
            self.add_error("username", strings.EMAIL_NEED_USERNAME.format(provider=provider.label))
        kept = self.instance.read_secret() and not data.get("remove_secret")
        if provider.key != providers.SMTP and not (data.get("secret") or kept):
            self.add_error("secret", strings.EMAIL_NEED_SECRET.format(label=provider.secret_label))
        return data

    def save(self, user) -> EmailSettings:
        row = super().save(commit=False)
        if self.cleaned_data["remove_secret"]:
            row.set_secret("")
        if self.cleaned_data["secret"]:
            row.set_secret(self.cleaned_data["secret"])
        self.stamp(row, user)
        row.save()
        return row


class PterodactylForm(IntegrationForm):
    """The game-server panel: its address and two keys. Saving needs all three (a blank key
    keeps the saved one); Remove clears them and the environment's apply again."""

    secret_field = "application_key"
    application_key = SecretField(label=strings.PTERODACTYL_APPLICATION_KEY, max_length=200)
    client_key = SecretField(label=strings.PTERODACTYL_CLIENT_KEY, max_length=200)
    remove = forms.BooleanField(required=False, label=strings.PTERODACTYL_REMOVE)

    class Meta:
        model = PterodactylSettings
        fields = ["panel_url"]
        labels = {"panel_url": strings.PTERODACTYL_URL}
        help_texts = {"panel_url": strings.PTERODACTYL_URL_HELP}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["panel_url"].widget.attrs.update(autocomplete="off", spellcheck="false")

    def clean_panel_url(self) -> str:
        url = self.cleaned_data["panel_url"].strip().rstrip("/")
        if url and not PANEL_URL.match(url):
            raise ValidationError(strings.PTERODACTYL_BAD_URL)
        return url

    def _check_key(self, name: str, prefix: str, message: str) -> None:
        value = self.cleaned_data.get(name, "")
        if value and (not value.startswith(prefix) or not PANEL_KEY.match(value)):
            self.add_error(name, message)

    def clean(self):
        data = super().clean()
        if data.get("client_key") and not keys_ready():
            raise ValidationError(strings.KEYS_MISSING, code="keys_missing")
        if data.get("remove"):
            return data
        self._check_key("application_key", "ptla_", strings.PTERODACTYL_BAD_APPLICATION)
        self._check_key("client_key", "ptlc_", strings.PTERODACTYL_BAD_CLIENT)
        if not data.get("panel_url") and "panel_url" not in self.errors:
            self.add_error("panel_url", strings.PTERODACTYL_NEED_URL)
        if not data.get("application_key") and not self.instance.read_secret():
            self.add_error("application_key", strings.PTERODACTYL_NEED_APPLICATION)
        if not data.get("client_key") and not self.instance.read_client_key():
            self.add_error("client_key", strings.PTERODACTYL_NEED_CLIENT)
        return data

    def save(self, user) -> PterodactylSettings:
        row = super().save(commit=False)
        if self.cleaned_data["remove"]:
            row.panel_url = ""
            row.set_secret("")
            row.set_client_key("")
        else:
            if self.cleaned_data["application_key"]:
                row.set_secret(self.cleaned_data["application_key"])
            if self.cleaned_data["client_key"]:
                row.set_client_key(self.cleaned_data["client_key"])
        self.stamp(row, user)
        row.save()
        return row
