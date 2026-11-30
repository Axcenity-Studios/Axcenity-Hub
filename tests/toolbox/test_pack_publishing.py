"""Publishing a pack is a contribution: the Hub's gate (accounts.access) applies.

A pack made public (in the gallery) or unlisted (behind its share link) is shown to
other people, so only a member with a verified email and no moderator's restriction
may publish one (packs.services.set_pack_visibility). Keeping a pack private, building
it and saving assets need sign-in only, as in the standalone Toolbox.
"""

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.urls import reverse

from accounts.access import AccountRestricted, EmailNotVerified
from moderation import services as moderation
from packs.models import Pack
from packs.services import set_pack_visibility

pytestmark = pytest.mark.django_db

HTMX = {"HX-Request": "true"}


@pytest.fixture
def unverified(make_member):
    return make_member("unverified_member", verified=False)


@pytest.fixture
def restricted(make_member):
    moderator = make_member("moderator_member")
    moderator.is_staff = True
    moderator.save()
    moderator.user_permissions.add(Permission.objects.get(codename="moderate"))
    moderator = type(moderator).objects.get(pk=moderator.pk)
    member = make_member("restricted_member")
    moderation.restrict(moderator, member, "Spamming the gallery", duration="week")
    return member


def _pack(owner, visibility=Pack.Visibility.PRIVATE):
    pack = Pack.objects.create_pack(owner, f"{owner.username} kit")
    pack.set_visibility(visibility)
    return pack


def _post(client, pack, visibility, **extra):
    return client.post(
        reverse("packs:visibility", args=[pack.pk]), {"visibility": visibility}, **extra
    )


# ---------------------------------------------------------------- the service


@pytest.mark.parametrize("visibility", [Pack.Visibility.PUBLIC, Pack.Visibility.UNLISTED])
def test_an_unverified_member_cannot_publish(unverified, visibility):
    pack = _pack(unverified)
    with pytest.raises(EmailNotVerified):
        set_pack_visibility(unverified, pack, visibility)
    pack.refresh_from_db()
    assert pack.visibility == Pack.Visibility.PRIVATE and not pack.share_token


@pytest.mark.parametrize("visibility", [Pack.Visibility.PUBLIC, Pack.Visibility.UNLISTED])
def test_a_restricted_member_cannot_publish(restricted, visibility):
    pack = _pack(restricted)
    with pytest.raises(AccountRestricted):
        set_pack_visibility(restricted, pack, visibility)
    pack.refresh_from_db()
    assert pack.visibility == Pack.Visibility.PRIVATE


def test_anyone_may_take_their_pack_private(unverified, restricted):
    for owner in (unverified, restricted):
        pack = _pack(owner, Pack.Visibility.PUBLIC)  # published before the gate held them
        set_pack_visibility(owner, pack, Pack.Visibility.PRIVATE)
        pack.refresh_from_db()
        assert pack.visibility == Pack.Visibility.PRIVATE


def test_a_verified_member_publishes(member):
    pack = _pack(member)
    set_pack_visibility(member, pack, Pack.Visibility.PUBLIC)
    assert Pack.objects.public().filter(pk=pack.pk).exists()


# ---------------------------------------------------------------- the builder's switch


def test_an_unverified_member_is_sent_to_verify_and_back_to_the_builder(client, unverified):
    pack = _pack(unverified)
    client.force_login(unverified)
    response = _post(client, pack, "public")
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:verify_email"))
    assert f"next={reverse('packs:builder', args=[pack.pk])}".replace("/", "%2F") in response.url
    assert len(mail.outbox) == 1  # the verification email, sent again
    pack.refresh_from_db()
    assert pack.visibility == Pack.Visibility.PRIVATE


def test_an_htmx_switch_redirects_the_whole_window(client, unverified):
    pack = _pack(unverified)
    client.force_login(unverified)
    response = _post(client, pack, "unlisted", headers=HTMX)
    assert response["HX-Redirect"].startswith(reverse("accounts:verify_email"))
    pack.refresh_from_db()
    assert pack.visibility == Pack.Visibility.PRIVATE and not pack.share_token


def test_a_restricted_member_is_sent_to_their_standing(client, restricted):
    pack = _pack(restricted)
    client.force_login(restricted)
    response = _post(client, pack, "public", headers=HTMX)
    assert response["HX-Redirect"] == reverse("moderation:standing")
    pack.refresh_from_db()
    assert pack.visibility == Pack.Visibility.PRIVATE


def test_an_unverified_member_still_builds_and_keeps_packs_private(client, unverified):
    client.force_login(unverified)
    created = client.post(reverse("packs:create"), {"title": "Rough kit"})
    pack = Pack.objects.get(owner=unverified)
    assert created.status_code == 302
    assert client.get(reverse("packs:builder", args=[pack.pk])).status_code == 200
    assert _post(client, pack, "private", headers=HTMX).status_code == 200


def test_a_verified_member_publishes_through_the_switch(member_client, member):
    pack = _pack(member)
    response = _post(member_client, pack, "public", headers=HTMX)
    assert response.status_code == 200
    assert "Anyone can view and export it." in response.content.decode()
