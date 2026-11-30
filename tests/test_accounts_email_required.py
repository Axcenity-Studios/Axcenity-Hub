"""Signing in by username or email, and the email gate for accounts the Toolbox import made
(`Profile.must_verify_email`, accounts.middleware.EmailRequiredMiddleware, accounts:add_email).
See docs/architecture/accounts.md and docs/architecture/toolbox-migration.md."""

import re

import pytest
from allauth.account.models import EmailAddress, EmailConfirmationHMAC
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import MD5PasswordHasher
from django.core import mail
from django.http import HttpResponse
from django.test import Client, RequestFactory
from django.urls import reverse

from accounts.forms import login_key
from accounts.middleware import EmailRequiredMiddleware
from accounts.models import AuthAttempt, Profile
from api import tokens

pytestmark = pytest.mark.django_db
User = get_user_model()
PASSWORD = "toolbox-Passw0rd-not-secret"


def migrated(username="kai", email="", *, verified=False) -> User:
    """An account as the Toolbox import makes it: flagged, maybe with an unverified address."""
    user = User.objects.create_user(username, email, PASSWORD)
    Profile.objects.filter(user=user).update(must_verify_email=True)
    if email:
        EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def member(username="ada", email="ada@example.com") -> User:
    user = User.objects.create_user(username, email, PASSWORD)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    return user


def sign_in(client, login, password=PASSWORD):
    return client.post(reverse("account_login"), {"login": login, "password": password})


def flag(user) -> bool:
    return Profile.objects.get(user=user).must_verify_email


# ---------- Signing in by username or email ----------


def test_a_migrated_account_with_no_email_signs_in_by_username_and_toolbox_password(client):
    kai = migrated()

    response = sign_in(client, "kai")

    assert response.status_code == 302
    assert int(client.session["_auth_user_id"]) == kai.pk


def test_members_sign_in_by_email_or_username_and_wrong_passwords_are_refused():
    ada = member()
    for login in ("ada@example.com", "ADA@example.com", "ada", "Ada"):
        client = Client()
        assert sign_in(client, login).status_code == 302, login
        assert int(client.session["_auth_user_id"]) == ada.pk
    client = Client()
    assert sign_in(client, "ada", "wrong-Pass-1").status_code == 200
    assert "_auth_user_id" not in client.session


def test_a_username_and_its_email_count_as_one_account_for_the_sign_in_limits():
    member()
    migrated("kai")
    assert login_key(" Ada ") == login_key("ADA@example.com") == "ada@example.com"
    assert login_key("kai") == "kai"  # no email yet: its username is its key
    assert login_key("nobody") == "nobody"

    for login in ("ada", "ada@example.com"):
        sign_in(Client(), login, "wrong-Pass-1")
    scope = AuthAttempt.Scope.ACCOUNT
    keys = set(AuthAttempt.objects.filter(scope=scope).values_list("key", flat=True))
    assert len(keys) == 1 and AuthAttempt.objects.filter(scope=scope).count() == 2


def test_the_admins_own_form_still_signs_a_superuser_in_by_username(client):
    User.objects.create_superuser("root_admin", "root@example.com", PASSWORD)

    response = client.post(
        "/admin/login/?next=/admin/", {"username": "root_admin", "password": PASSWORD}
    )

    assert response.status_code == 302 and response["Location"] == "/admin/"
    assert client.get("/admin/").status_code == 200


class CountingHasher(MD5PasswordHasher):
    algorithm = "counting_md5_username"
    calls = 0

    def encode(self, password, salt):
        CountingHasher.calls += 1
        return super().encode(password, salt)


def test_a_failed_username_sign_in_hashes_once_whether_or_not_the_account_exists(settings):
    settings.PASSWORD_HASHERS = ["tests.test_accounts_email_required.CountingHasher"]
    member()
    migrated("kai")
    results = {}
    for login in ("nobody", "ada", "kai", "nobody@example.com", "ada@example.com"):
        CountingHasher.calls = 0
        response = sign_in(Client(), login, "wrong-Pass-1")
        results[login] = (CountingHasher.calls, response.status_code)
    assert set(results.values()) == {(1, 200)}, results


# ---------- The gate ----------


def test_a_migrated_member_is_sent_to_add_an_email_from_every_page(client):
    client.force_login(migrated())
    add = reverse("accounts:add_email")

    for path in ("/", "/projects/", "/toolbox/library/", reverse("accounts:profile")):
        response = client.get(path)
        assert response.status_code == 302 and response["Location"] == add, path
    response = client.post(reverse("projects:create"), {"name": "Sneaky"})
    assert response["Location"] == add
    htmx = client.get("/forums/", HTTP_HX_REQUEST="true")
    assert htmx.status_code == 204 and htmx["HX-Redirect"] == add
    assert client.get(add).status_code == 200


def test_the_gate_leaves_signing_out_the_confirmation_link_and_files_open(client):
    kai = migrated(email="kai@example.com")
    client.force_login(kai)
    key = EmailConfirmationHMAC(EmailAddress.objects.get(user=kai)).key

    assert client.get(reverse("account_logout")).status_code == 200
    assert client.get(reverse("account_confirm_email", args=[key])).status_code == 200
    assert client.get(reverse("account_email_verification_sent")).status_code == 200

    gate = EmailRequiredMiddleware(lambda request: HttpResponse("passed"))
    for path in ("/static/styles/app.css", "/media/avatars/kai.webp"):
        request = RequestFactory().get(path)
        request.user = kai
        assert gate(request).content == b"passed", path

    response = client.post(reverse("account_logout"))
    assert response.status_code == 302 and "_auth_user_id" not in client.session


def test_anonymous_visitors_and_other_members_never_meet_the_gate(client):
    assert client.get("/").status_code == 200
    assert client.get("/projects/")["Location"].startswith(reverse("account_login"))
    assert client.get(reverse("accounts:add_email"))["Location"].startswith(
        reverse("account_login")
    )
    client.force_login(member())
    assert client.get("/projects/").status_code == 200
    assert client.get(reverse("accounts:add_email"))["Location"] == reverse("account_email")


def test_the_api_signs_a_migrated_member_in_by_token_never_redirecting_to_the_email_page(
    client,
):
    kai = migrated()
    _, key = tokens.create_token(kai, "Engine")
    header = {"HTTP_AUTHORIZATION": f"Token {key}"}

    assert client.get("/api/v1/projects/", **header).status_code == 200
    client.force_login(kai)  # a session cookie as well changes nothing
    response = client.get("/api/v1/projects/", **header)
    assert response.status_code == 200 and response["Content-Type"] == "application/json"
    assert client.get("/api/v1/projects/").status_code == 401  # the session never signs in


def test_confirming_the_address_lifts_the_gate_and_a_bad_link_doesnt(client):
    kai = migrated(email="kai@example.com")
    client.force_login(kai)

    client.post(reverse("account_confirm_email", args=["not-a-real-key"]))
    assert flag(kai)
    assert client.get("/projects/")["Location"] == reverse("accounts:add_email")

    key = EmailConfirmationHMAC(EmailAddress.objects.get(user=kai)).key
    client.post(reverse("account_confirm_email", args=[key]))

    assert EmailAddress.objects.get(user=kai).verified
    assert not flag(kai)
    assert client.get("/projects/").status_code == 200


def test_a_verified_address_lifts_the_gate_however_it_was_verified(client):
    kai = migrated(email="kai@example.com", verified=True)
    client.force_login(kai)

    assert client.get("/projects/").status_code == 200
    assert not flag(kai)


# ---------- Adding the address ----------


def link_in(message) -> str:
    return re.search(r"http://testserver(/accounts/confirm-email/[^\s]+/)", message.body)[1]


def test_adding_an_address_stores_it_unverified_and_sends_one_link(client):
    kai = migrated()
    client.force_login(kai)

    response = client.post(reverse("accounts:add_email"), {"email": " Kai@Example.COM "})

    assert response.status_code == 302
    address = EmailAddress.objects.get(user=kai)
    assert (address.email, address.verified, address.primary) == ("kai@example.com", False, True)
    kai.refresh_from_db()
    assert kai.email == "kai@example.com" and flag(kai)
    assert [m.to for m in mail.outbox] == [["kai@example.com"]]
    page = client.get(reverse("accounts:add_email")).content.decode()
    assert "We&#x27;ve sent a verification link to kai@example.com" in page

    client.get(link_in(mail.outbox[0]))
    client.post(link_in(mail.outbox[0]))
    assert not flag(kai)


def test_a_new_address_replaces_an_unverified_one(client, settings):
    kai = migrated(email="old@example.com")
    client.force_login(kai)

    client.post(reverse("accounts:add_email"), {"email": "new@example.com"})

    assert list(EmailAddress.objects.filter(user=kai).values_list("email", flat=True)) == [
        "new@example.com"
    ]


def test_a_taken_address_reads_the_same_changes_nothing_and_tells_its_owner(client):
    member("ada", "ada@example.com")
    kai = migrated()
    client.force_login(kai)

    response = client.post(reverse("accounts:add_email"), {"email": "ADA@example.com"})

    assert response.status_code == 302
    assert not EmailAddress.objects.filter(user=kai).exists()
    kai.refresh_from_db()
    assert kai.email == ""
    assert [m.to for m in mail.outbox] == [["ada@example.com"]]
    assert "confirm-email" not in mail.outbox[0].body
    page = client.get(reverse("accounts:add_email")).content.decode()
    assert "We&#x27;ve sent a verification link to ada@example.com" in page


def test_a_bad_address_is_refused_and_changes_are_rate_limited(client):
    kai = migrated()
    client.force_login(kai)

    response = client.post(reverse("accounts:add_email"), {"email": "not an email"})
    assert response.status_code == 200 and not EmailAddress.objects.filter(user=kai).exists()

    statuses = [
        client.post(reverse("accounts:add_email"), {"email": f"kai{n}@example.com"}).status_code
        for n in range(12)
    ]
    assert statuses[:10] == [302] * 10
    assert statuses[10:] == [200, 200]  # allauth's manage_email limit: 10 a minute


def test_adding_an_address_needs_a_csrf_token():
    kai = migrated()
    client = Client(enforce_csrf_checks=True)
    client.force_login(kai)

    response = client.post(reverse("accounts:add_email"), {"email": "kai@example.com"})

    assert response.status_code == 403
    assert not EmailAddress.objects.filter(user=kai).exists()
