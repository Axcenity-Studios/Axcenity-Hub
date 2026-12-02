"""The Integrations page (/integrations/): superusers save the keys for Cloudflare Turnstile
and the email provider. Superusers only (everyone else 404), after a fresh
re-authentication; secrets encrypted at rest and never rendered; saved values win over the
environment's and removing them falls back; the mailer sends through the saved provider."""

import smtplib

import pytest
import responses
from allauth.account.models import EmailAddress
from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.mail import EmailMessage
from django.test import Client
from django.urls import reverse
from django.utils.html import escape

from accounts import turnstile
from integrations import config, strings
from integrations.mail import EmailBackend
from integrations.models import EmailSettings, TurnstileSettings
from tests.rails import rail_labels

User = get_user_model()
PASSWORD = "a-Long-pass-7731"
SITE_KEY, SECRET = "0x4AAAAAAABkMYinukE8nzY", "0x4AAAAAAABkMYinukE8nzYsecretsecret"
ENV_SITE, ENV_SECRET = "0x4AAAAAAAenvSiteKey", "0x4AAAAAAAenvironmentSecret"
SENDGRID_KEY = "SG.aVeryRealLookingKey.withAnotherPart_123"
LOCMEM = {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}

INDEX = reverse("integrations:index")
TURNSTILE = reverse("integrations:turnstile")
EMAIL = reverse("integrations:email")
EMAIL_TEST = reverse("integrations:email_test")


def make_user(username: str, **flags) -> User:
    user = User.objects.create_user(username, f"{username}@example.com", PASSWORD, **flags)
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
    return user


def reauthenticate(client) -> None:
    response = client.post(reverse("account_reauthenticate"), {"password": PASSWORD})
    assert response.status_code == 302


@pytest.fixture
def admin(db):
    return make_user("root", is_superuser=True, is_staff=True)


@pytest.fixture
def admin_client(client, admin):
    client.force_login(admin)
    reauthenticate(client)
    return client


def save_turnstile(client, **data):
    return client.post(TURNSTILE, {"site_key": SITE_KEY, "secret_key": SECRET, **data})


def save_email(client, **data):
    return client.post(EMAIL, {"provider": "sendgrid", "secret": SENDGRID_KEY, **data})


# ---------- Who may see it ----------


def test_a_visitor_is_sent_to_sign_in_and_anyone_but_a_superuser_gets_a_404(client, db):
    assert reverse("account_login") in client.get(INDEX)["Location"]
    for name, flags in [("ada", {}), ("mod", {"is_staff": True})]:
        member = Client()
        member.force_login(make_user(name, **flags))
        reauthenticate(member)
        assert member.get(INDEX).status_code == 404, name
        for url in (TURNSTILE, EMAIL, EMAIL_TEST):
            assert member.post(url, {"site_key": SITE_KEY}).status_code == 404, (name, url)
    assert not TurnstileSettings.objects.exists()


def test_signing_in_isnt_enough_a_superuser_confirms_it_is_them_first(client, admin):
    client.force_login(admin)
    response = client.get(INDEX)
    assert response.status_code == 302
    assert response["Location"] == f"{reverse('account_reauthenticate')}?next=%2Fintegrations%2F"
    # A POST isn't parked in the session for later (it may hold a secret): nothing is saved.
    response = save_turnstile(client)
    assert response["Location"].startswith(reverse("account_reauthenticate"))
    assert not TurnstileSettings.objects.exists()
    assert SECRET not in str(dict(client.session))
    reauthenticate(client)
    page = client.get(INDEX)
    assert page.status_code == 200 and page["Cache-Control"].startswith("max-age=0")
    assert "Integrations" in rail_labels(page.content.decode())


def test_the_rail_shows_integrations_to_superusers_only(client, admin, db):
    member = make_user("ada")
    client.force_login(member)
    assert "Integrations" not in rail_labels(client.get(reverse("projects:list")).content.decode())
    client.force_login(admin)
    assert "Integrations" in rail_labels(client.get(reverse("projects:list")).content.decode())


def test_the_superusers_page_says_what_is_in_use_now(admin_client, settings):
    settings.TURNSTILE_SITE_KEY, settings.TURNSTILE_SECRET_KEY = ENV_SITE, ENV_SECRET
    page = admin_client.get(INDEX).content.decode()
    assert 'data-integration="turnstile" data-source="environment"' in page
    assert 'data-integration="email" data-source="environment"' in page
    assert strings.NEVER_CHANGED in page
    # The From field's help names the default address, escaped (not swallowed as a tag).
    assert "Blank: Axcenity Hub &lt;noreply@localhost&gt;." in page
    for provider in ("SendGrid", "Mailgun", "Postmark", "Brevo"):
        assert f'<th scope="row">{provider}</th>' in page
    assert ENV_SECRET not in page  # nor the environment's secret


# ---------- Turnstile ----------


def test_saved_turnstile_keys_are_encrypted_never_shown_and_turn_turnstile_on(admin_client, admin):
    response = save_turnstile(admin_client)
    assert response.status_code == 302 and response["Location"] == f"{INDEX}#turnstile"
    row = TurnstileSettings.objects.get()
    assert row.site_key == SITE_KEY and row.updated_by == admin and row.updated_at
    assert SECRET not in row.secret_ciphertext and row.read_secret() == SECRET
    assert turnstile.is_enabled() and turnstile.keys().source == config.SITE
    page = admin_client.get(INDEX).content.decode()
    assert SECRET not in page and SITE_KEY in page  # the site key is public
    assert 'data-source="site"' in page and "@root" in page
    signup = Client().get(reverse("account_signup")).content.decode()
    assert f'data-sitekey="{SITE_KEY}"' in signup


@responses.activate
def test_saved_keys_win_over_the_environment_and_removing_them_falls_back(admin_client, settings):
    settings.TURNSTILE_SITE_KEY, settings.TURNSTILE_SECRET_KEY = ENV_SITE, ENV_SECRET
    responses.add(responses.POST, turnstile.SITEVERIFY_URL, json={"success": True})
    save_turnstile(admin_client)
    assert turnstile.verify("XXXX.DUMMY.TOKEN.XXXX")
    assert f"secret={SECRET}" in responses.calls[-1].request.body
    response = admin_client.post(TURNSTILE, {"site_key": "", "secret_key": "", "remove": "on"})
    assert response.status_code == 302
    assert TurnstileSettings.objects.get().secret_ciphertext == ""
    assert turnstile.keys().source == config.ENVIRONMENT
    assert turnstile.verify("XXXX.DUMMY.TOKEN.XXXX")
    assert f"secret={ENV_SECRET}" in responses.calls[-1].request.body


def test_a_blank_secret_keeps_the_saved_one(admin_client):
    save_turnstile(admin_client)
    response = admin_client.post(TURNSTILE, {"site_key": "0x4AAAAAAAnewSiteKey", "secret_key": ""})
    assert response.status_code == 302
    row = TurnstileSettings.objects.get()
    assert row.site_key == "0x4AAAAAAAnewSiteKey" and row.read_secret() == SECRET


@pytest.mark.parametrize(
    "data, field",
    [
        ({"site_key": SITE_KEY, "secret_key": ""}, "secret_key"),  # nothing saved to keep
        ({"site_key": "", "secret_key": SECRET}, "site_key"),
        ({"site_key": "0x4AAA <script>", "secret_key": SECRET}, "site_key"),
        ({"site_key": SITE_KEY, "secret_key": "two\nlines"}, "secret_key"),
    ],
)
def test_incomplete_or_malformed_turnstile_keys_are_refused(admin_client, data, field):
    response = admin_client.post(TURNSTILE, data)
    assert response.status_code == 400
    assert response.context["turnstile_form"].errors[field]
    assert not TurnstileSettings.objects.exists()
    assert "two\nlines" not in response.content.decode()


def test_without_site_secret_keys_no_secret_is_saved_and_the_page_says_why(admin_client, settings):
    settings.SITE_SECRET_KEYS = []
    assert "data-keys-missing" in admin_client.get(INDEX).content.decode()
    response = save_turnstile(admin_client)
    assert response.status_code == 400 and escape(strings.KEYS_MISSING) in response.content.decode()
    assert not TurnstileSettings.objects.exists()


def test_a_secret_the_keys_cant_read_falls_back_to_the_environment(admin_client, settings):
    save_turnstile(admin_client)
    old_keys = list(settings.SITE_SECRET_KEYS)
    new_key = Fernet.generate_key().decode()
    settings.SITE_SECRET_KEYS = [new_key]  # the key changed
    settings.TURNSTILE_SITE_KEY, settings.TURNSTILE_SECRET_KEY = ENV_SITE, ENV_SECRET
    assert turnstile.keys() == config.Turnstile(ENV_SITE, ENV_SECRET, config.ENVIRONMENT)
    assert "data-unreadable" in admin_client.get(INDEX).content.decode()
    # Rotation: with the old key still listed after the new one, it reads again.
    settings.SITE_SECRET_KEYS = [new_key, *old_keys]
    assert turnstile.keys() == config.Turnstile(SITE_KEY, SECRET, config.SITE)


# ---------- Email ----------


def test_saving_sendgrid_fills_in_its_smtp_server_and_keeps_the_key_secret(admin_client):
    response = save_email(admin_client, from_email="Axcenity Hub <hub@example.com>")
    assert response.status_code == 302 and response["Location"] == f"{INDEX}#email"
    row = EmailSettings.objects.get()
    assert SENDGRID_KEY not in row.secret_ciphertext
    smtp = config.smtp()
    assert smtp.options() == {
        "host": "smtp.sendgrid.net",
        "port": 587,
        "username": "apikey",
        "password": SENDGRID_KEY,
        "use_tls": True,
        "use_ssl": False,
        "timeout": 10,
    }
    assert SENDGRID_KEY not in repr(smtp)
    assert config.from_email() == "Axcenity Hub <hub@example.com>"
    page = admin_client.get(INDEX).content.decode()
    assert SENDGRID_KEY not in page
    assert "data-route>SendGrid (smtp.sendgrid.net:587)" in page


@pytest.mark.parametrize(
    "data, expected",
    [
        ({"provider": "postmark", "secret": "pm-token"},
         {"host": "smtp.postmarkapp.com", "username": "pm-token", "password": "pm-token"}),
        ({"provider": "mailgun", "username": "postmaster@mg.example.com", "secret": "mg"},
         {"host": "smtp.mailgun.org", "username": "postmaster@mg.example.com"}),
        ({"provider": "brevo", "username": "me@example.com", "secret": "xsmtpsib-1"},
         {"host": "smtp-relay.brevo.com", "port": 587, "use_tls": True}),
        # Mailgun's EU region, over implicit TLS: what's entered wins over the preset.
        ({"provider": "mailgun", "username": "pm@mg.example.eu", "secret": "mg",
          "host": "smtp.eu.mailgun.org", "port": "465", "security": "ssl"},
         {"host": "smtp.eu.mailgun.org", "port": 465, "use_tls": False, "use_ssl": True}),
        # Any SMTP server: the host is required, a login isn't.
        ({"provider": "smtp", "host": "relay.internal", "port": "25", "security": "none"},
         {"host": "relay.internal", "port": 25, "username": "", "password": "", "use_tls": False}),
    ],
)  # fmt: skip
def test_each_provider_fills_in_what_it_fixes(admin_client, data, expected):
    response = admin_client.post(EMAIL, data)
    assert response.status_code == 302, response.context and response.context["email_form"].errors
    options = config.smtp().options()
    assert {key: options[key] for key in expected} == expected


@pytest.mark.parametrize(
    "data, field",
    [
        ({"provider": "sendgrid"}, "secret"),
        ({"provider": "mailgun", "secret": "mg"}, "username"),
        ({"provider": "smtp"}, "host"),
        ({"provider": "smtp", "host": "https://smtp.example.com"}, "host"),
        ({"provider": "smtp", "host": "smtp.example.com:587"}, "host"),
        ({"provider": "smtp", "host": "smtp.example.com", "port": "70000"}, "port"),
        ({"provider": "sendgrid", "secret": "k", "from_email": "hub@example.com\r\nBcc: x@evil.test"}, "from_email"),
        ({"provider": "sendgrid", "secret": "k", "from_email": "not an address"}, "from_email"),
        ({"provider": "carrier-pigeon"}, "provider"),
    ],
)  # fmt: skip
def test_incomplete_or_malformed_email_settings_are_refused(admin_client, data, field):
    response = admin_client.post(EMAIL, data)
    assert response.status_code == 400
    assert response.context["email_form"].errors[field]
    assert not EmailSettings.objects.exists()


def test_switching_back_to_the_environment_keeps_nothing_in_use(admin_client):
    save_email(admin_client)
    response = admin_client.post(EMAIL, {"provider": "environment", "remove_secret": "on"})
    assert response.status_code == 302
    assert config.smtp() is None and EmailSettings.objects.get().secret_ciphertext == ""


# ---------- The mailer ----------


class FakeSMTP:
    """smtplib.SMTP's surface Django's SMTP backend uses, recording every call."""

    instances: list["FakeSMTP"] = []

    def __init__(self, host, port, **kwargs):
        self.host, self.port, self.calls = host, port, []
        FakeSMTP.instances.append(self)

    def __getattr__(self, name):
        def record(*args, **kwargs):
            self.calls.append((name, args))
            return {} if name in ("sendmail", "send_message") else (250, b"ok")

        return record


def test_the_mailer_uses_the_environments_until_a_provider_is_saved(db):
    backend = EmailBackend(fallback=LOCMEM, alias="default")
    assert backend.source == config.ENVIRONMENT
    backend.send_messages([EmailMessage("Hi", "Body", None, ["ada@example.com"])])
    assert mail.outbox[-1].from_email == "Axcenity Hub <noreply@localhost>"


def test_the_saved_from_address_replaces_the_default_only(db):
    EmailSettings.objects.create(from_email="Axcenity Hub <hub@example.com>")
    backend = EmailBackend(fallback=LOCMEM, alias="default")
    backend.send_messages(
        [
            EmailMessage("Hi", "Body", None, ["ada@example.com"]),
            EmailMessage("Hi", "Body", "someone@example.com", ["ada@example.com"]),
        ]
    )
    assert [m.from_email for m in mail.outbox[-2:]] == [
        "Axcenity Hub <hub@example.com>",
        "someone@example.com",
    ]


def test_a_saved_provider_sends_through_its_smtp_server(db, monkeypatch):
    monkeypatch.setattr("django.core.mail.backends.smtp.smtplib.SMTP", FakeSMTP)
    FakeSMTP.instances.clear()
    row = EmailSettings(provider="sendgrid", from_email="hub@example.com")
    row.set_secret(SENDGRID_KEY)
    row.save()
    backend = EmailBackend(fallback=LOCMEM, alias="default")
    assert backend.source == config.SITE
    sent = backend.send_messages([EmailMessage("Hi", "Body", None, ["ada@example.com"])])
    assert sent == 1 and not mail.outbox  # not the environment's mailer
    (server,) = FakeSMTP.instances
    assert (server.host, server.port) == ("smtp.sendgrid.net", 587)
    names = [name for name, _ in server.calls]
    assert "starttls" in names and ("login", ("apikey", SENDGRID_KEY)) in server.calls
    assert any(name in ("sendmail", "send_message") for name in names)


# ---------- The test email ----------


def test_the_test_email_goes_to_the_superuser_through_the_mailer_in_use(admin_client):
    response = admin_client.post(EMAIL_TEST, follow=True)
    assert response.redirect_chain[-1][0] == f"{INDEX}#email"
    (message,) = mail.outbox
    assert message.to == ["root@example.com"] and message.subject == strings.TEST_SUBJECT
    assert "Sent a test email to root@example.com" in response.content.decode()


def test_a_failed_test_email_names_the_error_never_the_secret(admin_client, monkeypatch):
    save_email(admin_client)

    def refuse(*args, **kwargs):
        raise smtplib.SMTPAuthenticationError(
            535, b"Authentication failed: " + SENDGRID_KEY.encode()
        )

    monkeypatch.setattr("integrations.views.send_mail", refuse)
    page = admin_client.post(EMAIL_TEST, follow=True).content.decode()
    assert "SMTPAuthenticationError (535)" in page and SENDGRID_KEY not in page


def test_the_test_email_needs_an_address(admin_client, admin):
    User.objects.filter(pk=admin.pk).update(email="")
    page = admin_client.post(EMAIL_TEST, follow=True).content.decode()
    assert strings.TEST_NO_ADDRESS in page and not mail.outbox
