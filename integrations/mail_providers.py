"""The email providers the Integrations page offers, as SMTP presets.

Every provider here takes mail over SMTP with STARTTLS on port 587, so the Hub needs no
provider SDK and sends through Django's own SMTP backend. A preset fills in what the
provider fixes (its host, and the username where it's fixed); the form asks for the rest.
A host, port or security the superuser enters wins over the preset's (Mailgun's EU host,
say). "smtp" is any other server (Amazon SES, Resend, Zoho, your own).
"""

from dataclasses import dataclass

ENVIRONMENT = "environment"
SMTP = "smtp"

# How the connection is secured: STARTTLS (587), implicit TLS (465) or none (a local relay).
STARTTLS, SSL, PLAIN = "starttls", "ssl", "none"
SECURITY_CHOICES = [
    (STARTTLS, "STARTTLS (port 587)"),
    (SSL, "SSL/TLS (port 465)"),
    (PLAIN, "None (a local relay only)"),
]


@dataclass(frozen=True)
class Provider:
    """One email provider: its SMTP defaults and what the form asks for."""

    key: str
    label: str
    host: str = ""
    port: int = 587
    security: str = STARTTLS
    # The username the provider fixes ("apikey" for SendGrid), or "" when the form asks.
    username: str = ""
    # Postmark: the server token is both the username and the password.
    username_is_secret: bool = False
    # Whether the form must have a username (a fixed or token one never needs it).
    needs_username: bool = False
    secret_label: str = "Password"
    help: str = ""


PROVIDERS: dict[str, Provider] = {
    provider.key: provider
    for provider in [
        Provider(
            "sendgrid",
            "SendGrid",
            host="smtp.sendgrid.net",
            username="apikey",
            secret_label="API key",
            help="An API key with the Mail Send permission (SendGrid → Settings → API Keys). "
            "The From address must be a verified sender.",
        ),
        Provider(
            "mailgun",
            "Mailgun",
            host="smtp.mailgun.org",
            needs_username=True,
            secret_label="SMTP password",
            help="The domain's SMTP login (postmaster@your-domain) and its password. "
            "A domain in the EU region uses the host smtp.eu.mailgun.org.",
        ),
        Provider(
            "postmark",
            "Postmark",
            host="smtp.postmarkapp.com",
            username_is_secret=True,
            secret_label="Server API token",
            help="The server's API token (Postmark → Servers → API Tokens): it's both the "
            "username and the password. The From address must be a confirmed sender.",
        ),
        Provider(
            "brevo",
            "Brevo",
            host="smtp-relay.brevo.com",
            needs_username=True,
            secret_label="SMTP key",
            help="Your SMTP login and an SMTP key (Brevo → SMTP & API).",
        ),
        Provider(
            SMTP,
            "Another SMTP server",
            help="Any provider's SMTP settings: Amazon SES, Resend, Zoho or your own server. "
            "The host is required; the username and password only if the server asks.",
        ),
    ]
}

PROVIDER_CHOICES = [(ENVIRONMENT, "The server's settings (environment variables)")] + [
    (provider.key, provider.label) for provider in PROVIDERS.values()
]
