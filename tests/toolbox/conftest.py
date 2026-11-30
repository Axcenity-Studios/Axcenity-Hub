"""Fixtures for the Toolbox's ported tests (catalog, packs, providers).

The Hub's own conftest (tests/conftest.py) still runs for every test here: the cache
is cleared and the network guard is on. These add what the Toolbox's suite expects:
a member, a signed-in client, an API client by token (`api_client_for`,
`member_api`), `responses` that must all be used, and stored Assets.

A member here is a Hub account: a username, an email and a verified address, so the
contribution gate (accounts.access) lets them publish a pack as well as save assets.
"""

import pytest
import responses
from allauth.account.models import EmailAddress
from django.test import Client


@pytest.fixture
def mocked_responses():
    """A `responses` mock that also fails the test if a registered URL goes unused."""
    with responses.RequestsMock(assert_all_requests_are_fired=True) as rsps:
        yield rsps


@pytest.fixture
def password():
    return "demo-Passw0rd-not-secret"


@pytest.fixture
def make_member(django_user_model, password):
    """Make a Hub member: `username`, `<username>@example.com`, verified unless told not."""

    def make(username: str, *, verified: bool = True):
        user = django_user_model.objects.create_user(
            username=username, email=f"{username}@example.com", password=password
        )
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=verified)
        return user

    return make


@pytest.fixture
def member(make_member):
    return make_member("demo_member")


@pytest.fixture
def member_client(client, member):
    client.force_login(member)
    return client


@pytest.fixture
def api_client_for(db):
    """A client signed in to `/api/v1/` with a new API token of `user`'s (no cookies)."""
    from api.tokens import create_token

    def make(user, **client_options) -> Client:
        _, key = create_token(user, "Tests")
        return Client(HTTP_AUTHORIZATION=f"Token {key}", **client_options)

    return make


@pytest.fixture
def member_api(api_client_for, member):
    """The member's API client, by token."""
    return api_client_for(member)


@pytest.fixture
def make_asset(db):
    """Build a stored Asset with sensible defaults; keyword arguments override them."""
    from catalog.models import Asset

    def make(provider="polyhaven", external_id="red_brick_03", kind="texture", **fields):
        values = {
            "title": "Red Brick 03",
            "author": "Rob Tuytel",
            "thumbnail_url": f"https://cdn.polyhaven.com/thumbs/{external_id}.png",
            "license": "CC0",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "attribution": '"Red Brick 03" by Rob Tuytel, from Poly Haven, CC0 1.0',
            "source_url": f"https://polyhaven.com/a/{external_id}",
        }
        values.update(fields)
        return Asset.objects.create(provider=provider, external_id=external_id, kind=kind, **values)

    return make
