"""The REST API (/api/v1/): token sign-in, what each member sees, and the token pages."""

import re
import threading
from datetime import timedelta
from html import unescape

import pytest
from allauth.account.internal.flows.login import AUTHENTICATION_METHODS_SESSION_KEY
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.limits import LimitReached
from api import reauth
from api import strings as api_strings
from api.models import ApiToken
from api.tokens import authenticate_key, create_token, new_key, revoke_token, rotate_token
from projects.models import Project, ProjectInvitation, ProjectMembership, Role

User = get_user_model()
PASSWORD = "a-Long-pass-7731"


def make_member(username="ada", *, verified=True) -> User:
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def api_get(path: str, key: str | None = None):
    headers = {"Authorization": f"Token {key}"} if key else {}
    return Client().get(path, headers=headers)


def create_token_through_the_pages(client, name="Laptop") -> str:
    """Make a token as a member does: ask, re-authenticate with the password, read the key
    off the page that made it."""
    response = client.post(reverse("accounts:token_create"), {"name": name})
    assert response.status_code == 302, response.status_code
    response = client.post(response["Location"], {"password": PASSWORD})
    assert response.status_code == 201, response.status_code
    return re.search(r"data-token-key[^>]*>([^<]+)<", response.content.decode())[1]


# ---------- TDD 2: a token works only as the key shown once ----------


@pytest.mark.django_db
def test_a_token_works_only_as_the_key_shown_once_and_stops_the_moment_its_revoked(client):
    member = make_member()
    client.force_login(member)
    key = create_token_through_the_pages(client)
    projects = reverse("api:project_list")

    # The key signs API requests...
    assert api_get(projects, key).status_code == 200

    # ...but the Hub never stored it, and never shows it again.
    token = ApiToken.objects.get(user=member)
    stored = " ".join(str(value) for value in ApiToken.objects.values().get().values())
    assert key not in stored and key[len(token.prefix) :] not in stored
    assert key not in client.get(reverse("accounts:tokens")).content.decode()

    # Revoked, it's refused on the very next request.
    response = client.post(reverse("accounts:token_revoke", args=[token.pk]))
    assert response.status_code == 302
    assert api_get(projects, key).status_code == 401
    assert not ApiToken.objects.exists()


# ---------- TDD 1: the API shows a member exactly what the web app shows them ----------


@pytest.fixture
def projects_around_ada(db):
    """Ada owns Alpha and is a Viewer in Bravo; Carol has only invited her to Charlie; Delta
    has nothing to do with her."""
    ada, bob, carol = make_member("ada"), make_member("bob"), make_member("carol")
    Project.objects.create_with_owner(ada, name="Alpha")
    bravo = Project.objects.create_with_owner(bob, name="Bravo")
    ProjectMembership.objects.create(project=bravo, user=ada, role=Role.VIEWER)
    charlie = Project.objects.create_with_owner(carol, name="Charlie")
    ProjectInvitation.objects.create(project=charlie, invitee=ada, role=Role.MAINTAINER)
    Project.objects.create_with_owner(carol, name="Delta")
    return ada


@pytest.mark.django_db
def test_the_api_shows_a_member_exactly_the_projects_the_web_app_shows_them(projects_around_ada):
    ada = projects_around_ada
    _, key = create_token(ada, "Laptop")
    web = Client()
    web.force_login(ada)

    listed = api_get(reverse("api:project_list"), key).json()["results"]
    for project in Project.objects.all():
        page = web.get(reverse("projects:detail", args=[project.slug])).status_code
        api = api_get(reverse("api:project_detail", args=[project.slug]), key)
        # The same answer on both: the project, or a 404 (never a 403).
        assert api.status_code == page, project.name
        assert (project.slug in [p["slug"] for p in listed]) == (page == 200), project.name
        if page == 200:
            assert api.json()["role"] == project.role_of(ada), project.name
    assert [p["slug"] for p in listed] == ["alpha", "bravo"]
    assert [p["role"] for p in listed] == ["owner", "viewer"]


# ---------- Signing in to the API ----------


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name",
    [
        "api:project_list", "api:project_detail", "api:library_list", "api:library_entry",
        "api:pack_list", "api:pack_detail", "api:pack_export",
    ],
)  # fmt: skip
def test_requests_without_a_valid_token_are_refused_with_a_401(name):
    from catalog.models import Asset, SavedAsset
    from packs.models import Pack

    member = make_member()
    Project.objects.create_with_owner(member, name="Alpha")
    asset = Asset.objects.create(provider="polyhaven", external_id="red_brick_03", title="Brick")
    entry = SavedAsset.objects.create(user=member, asset=asset)
    pack = Pack.objects.create_pack(member, "Kit")
    pack.set_visibility("public")
    kwargs = {
        "api:project_detail": {"slug": "alpha"},
        "api:library_entry": {"pk": entry.pk},
        "api:pack_detail": {"pk": pack.pk},
        "api:pack_export": {"pk": pack.pk},
    }.get(name, {})
    path = reverse(name, kwargs=kwargs)
    for key in [None, "axh_not-a-real-key", ""]:
        response = api_get(path, key)
        assert response.status_code == 401, key
        assert response["WWW-Authenticate"] == "Token"
    # A browser session isn't a way in: the API reads no cookies.
    browser = Client()
    browser.force_login(member)
    assert browser.get(path).status_code == 401
    # Nor is any other scheme.
    assert Client().get(path, headers={"Authorization": "Bearer x"}).status_code == 401


@pytest.mark.django_db
def test_an_inactive_members_token_is_refused():
    member = make_member()
    _, key = create_token(member, "Laptop")
    assert api_get(reverse("api:project_list"), key).status_code == 200
    User.objects.filter(pk=member.pk).update(is_active=False)
    response = api_get(reverse("api:project_list"), key)
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid token."}


@pytest.mark.django_db
def test_a_deleted_members_tokens_go_with_them():
    member = make_member()
    _, key = create_token(member, "Laptop")
    member.delete()
    assert not ApiToken.objects.exists()
    assert api_get(reverse("api:project_list"), key).status_code == 401


@pytest.mark.django_db
def test_the_api_is_read_only():
    member = make_member()
    Project.objects.create_with_owner(member, name="Alpha")
    _, key = create_token(member, "Laptop")
    headers = {"Authorization": f"Token {key}"}
    client = Client(enforce_csrf_checks=True)
    for path in [reverse("api:project_list"), reverse("api:project_detail", args=["alpha"])]:
        for method in [client.post, client.put, client.patch, client.delete]:
            response = method(path, {}, content_type="application/json", headers=headers)
            assert response.status_code == 405, (path, method)
    assert Project.objects.count() == 1


# ---------- Throttling ----------


def test_the_throttle_rates_are_set():
    from django.conf import settings

    rates = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    assert rates == {"anon": "20/minute", "user": "120/minute"}


@pytest.mark.django_db
def test_refused_requests_are_throttled_per_address_wrong_keys_included():
    member = make_member()
    _, key = create_token(member, "Laptop")
    path = reverse("api:project_list")
    # Twenty refusals from one address, with no token or a guessed one...
    for i in range(20):
        assert api_get(path, None if i % 2 else f"axh_guess-{i}").status_code == 401
    # ...then it waits, whatever it sends next.
    for guess in [None, "axh_guess-again"]:
        response = api_get(path, guess)
        assert response.status_code == 429
        assert int(response["Retry-After"]) > 0
    # A member's own token still works: their allowance is their own.
    assert api_get(path, key).status_code == 200


@pytest.mark.django_db
def test_a_members_requests_are_throttled_per_member_and_not_shared():
    ada, bob = make_member("ada"), make_member("bob")
    _, ada_key = create_token(ada, "Laptop")
    _, bob_key = create_token(bob, "Laptop")
    path = reverse("api:project_list")
    assert all(api_get(path, ada_key).status_code == 200 for _ in range(120))
    assert api_get(path, ada_key).status_code == 429
    # Ada's second token shares her allowance; Bob has his own.
    _, ada_other = create_token(ada, "Desktop")
    assert api_get(path, ada_other).status_code == 429
    assert api_get(path, bob_key).status_code == 200


# ---------- Pages and order ----------


def viewer_of(member, count: int) -> None:
    owner = make_member("owner")
    for i in range(count):
        project = Project.objects.create_with_owner(owner, name=f"Project {i:03d}")
        ProjectMembership.objects.create(project=project, user=member, role=Role.VIEWER)


@pytest.mark.django_db
def test_projects_come_twenty_a_page_in_a_stable_order_by_name():
    ada = make_member()
    viewer_of(ada, 25)
    _, key = create_token(ada, "Laptop")
    path = reverse("api:project_list")
    first = api_get(path, key).json()
    assert first["count"] == 25 and len(first["results"]) == 20 and first["previous"] is None
    second = api_get(first["next"].replace("http://testserver", ""), key).json()
    assert len(second["results"]) == 5 and second["next"] is None
    names = [p["name"] for p in first["results"] + second["results"]]
    assert names == sorted(names) == [f"Project {i:03d}" for i in range(25)]
    # Asked again, page by page, the order doesn't move.
    assert api_get(path, key).json()["results"] == first["results"]
    assert api_get(path + "?page=99", key).status_code == 404


@pytest.mark.django_db
def test_page_size_can_be_asked_for_up_to_a_hundred():
    ada = make_member()
    viewer_of(ada, 101)
    _, key = create_token(ada, "Laptop")
    path = reverse("api:project_list")
    assert len(api_get(path + "?page_size=5", key).json()["results"]) == 5
    assert len(api_get(path + "?page_size=500", key).json()["results"]) == 100
    for bad in ["0", "-1", "lots"]:
        assert len(api_get(path + f"?page_size={bad}", key).json()["results"]) == 20, bad


# ---------- What a project says, and doesn't ----------


@pytest.mark.django_db
def test_a_project_shows_its_team_of_members_not_its_invitations(projects_around_ada):
    ada = projects_around_ada
    bravo = Project.objects.get(slug="bravo")
    ProjectInvitation.objects.create(
        project=bravo, invitee=User.objects.get(username="carol"), role=Role.VIEWER
    )
    _, key = create_token(ada, "Laptop")
    members = api_get(reverse("api:project_detail", args=["bravo"]), key).json()["members"]
    assert [(m["username"], m["role"]) for m in members] == [("bob", "owner"), ("ada", "viewer")]


@pytest.mark.django_db
def test_neither_endpoint_exposes_the_hubs_bookkeeping_or_anyones_email(settings):
    from projects.models import RepositoryLink
    from projects.webhooks import secret_for

    settings.GITHUB_WEBHOOK_SECRET = "a-root-secret-for-the-test"
    ada, zed = make_member("ada"), make_member("zed")
    project = Project.objects.create_with_owner(ada, name="Alpha")
    link = RepositoryLink.objects.create(
        project=project, github_id=1296269, full_name="octocat/Hello-World",
        html_url="https://github.com/octocat/Hello-World", default_branch="main",
        etag='W/"etag-value-123"', linked_by=zed,
    )  # fmt: skip
    _, key = create_token(ada, "Laptop")

    listed = api_get(reverse("api:project_list"), key)
    detail = api_get(reverse("api:project_detail", args=["alpha"]), key)
    assert set(listed.json()["results"][0]) == {
        "name", "slug", "description", "role", "created", "updated", "url", "web_url",
    }  # fmt: skip
    body = detail.json()
    assert set(body) == {
        "name", "slug", "description", "role", "created", "updated", "url", "web_url",
        "repository", "members",
    }  # fmt: skip
    assert set(body["repository"]) == {
        "full_name", "html_url", "description", "default_branch", "private", "archived",
        "pushed_at", "deleted_on_github", "fetched_at",
    }  # fmt: skip
    assert set(body["members"][0]) == {"username", "role", "created"}
    for response in [listed, detail]:
        text = response.content.decode()
        for secret in [
            str(link.hook_id), link.hook_id.hex, "etag-value-123", "zed", "@example.com",
            secret_for(link.hook_id), "hook_id", "etag", "linked_by", "email", "secret",
            "webhook",
        ]:  # fmt: skip
            assert secret not in text, secret


@pytest.mark.django_db
def test_a_project_without_a_repository_says_so():
    ada = make_member()
    Project.objects.create_with_owner(ada, name="Alpha")
    _, key = create_token(ada, "Laptop")
    body = api_get(reverse("api:project_detail", args=["alpha"]), key).json()
    assert body["repository"] is None
    assert body["web_url"] == "http://testserver/projects/alpha/"


# ---------- Tokens: the limit, last used ----------


def create_tokens_at_once(user, count: int) -> list[object]:
    """Make `count` tokens for `user`, each from its own thread and connection, released
    together; each result is (token, key) or the exception raised."""
    barrier = threading.Barrier(count)
    results: list[object] = [None] * count

    def attempt(index: int) -> None:
        try:
            barrier.wait()
            results[index] = create_token(user, f"Token {index}")
        except Exception as error:  # noqa: BLE001 (the result under test)
            results[index] = error
        finally:
            connection.close()

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


@pytest.mark.django_db(transaction=True)
def test_a_member_has_at_most_ten_tokens_even_when_made_at_once():
    ada, bob = make_member("ada"), make_member("bob")
    for i in range(3):
        create_token(bob, f"Bob {i}")
    results = create_tokens_at_once(ada, 14)
    refused = [r for r in results if isinstance(r, LimitReached)]
    assert len(refused) == 4 and all(str(r) == api_strings.TOKEN_LIMIT for r in refused)
    assert all(isinstance(r, (tuple, LimitReached)) for r in results), results
    assert ApiToken.objects.filter(user=ada).count() == 10
    assert ApiToken.objects.filter(user=bob).count() == 3  # Bob's don't count against her
    # Revoking one makes room for one.
    revoke_token(ada, ApiToken.objects.filter(user=ada).first().pk)
    create_token(ada, "Again")
    with pytest.raises(LimitReached):
        create_token(ada, "Too many")


@pytest.mark.django_db
def test_last_used_is_written_at_most_once_a_minute():
    ada = make_member()
    token, key = create_token(ada, "Laptop")
    assert token.last_used is None
    start = timezone.now()

    def stored():
        return ApiToken.objects.get(pk=token.pk).last_used

    authenticate_key(key, now=start)
    assert stored() == start
    with CaptureQueriesContext(connection) as queries:
        authenticate_key(key, now=start + timedelta(seconds=59))
    assert stored() == start
    assert not [q for q in queries if q["sql"].startswith("UPDATE")]
    authenticate_key(key, now=start + timedelta(seconds=60))
    assert stored() == start + timedelta(seconds=60)
    # Through the API too: a request records it.
    ApiToken.objects.update(last_used=None)
    api_get(reverse("api:project_list"), key)
    assert stored() is not None


def test_keys_are_long_random_and_marked():
    keys = {new_key() for _ in range(50)}
    assert len(keys) == 50
    assert all(k.startswith("axh_") and len(k) == 47 for k in keys)


# ---------- The token pages ----------


@pytest.mark.django_db
def test_the_token_pages_and_the_new_key_are_never_stored_by_the_browser(client):
    member = make_member()
    client.force_login(member)
    assert "no-store" in client.get(reverse("accounts:tokens"))["Cache-Control"]
    response = client.post(reverse("accounts:token_create"), {"name": "Laptop"})
    response = client.post(response["Location"], {"password": PASSWORD})
    assert response.status_code == 201
    assert "no-store" in response["Cache-Control"] and "private" in response["Cache-Control"]
    key = re.search(r"data-token-key[^>]*>([^<]+)<", response.content.decode())[1]
    # The key is in the page's body only: no redirect, no URL, no cookie.
    assert key not in response.get("Location", "") and key not in str(response.cookies)


@pytest.mark.django_db
def test_signing_in_isnt_a_fresh_check_each_token_needs_its_own(client):
    make_member()
    client.post(reverse("account_login"), {"login": "ada@example.com", "password": PASSWORD})
    response = client.post(reverse("accounts:token_create"), {"name": "Laptop"})
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("account_reauthenticate"))
    assert not ApiToken.objects.exists()
    assert client.post(response["Location"], {"password": PASSWORD}).status_code == 201
    # A second token, a moment later, asks again.
    response = client.post(reverse("accounts:token_create"), {"name": "Desktop"})
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("account_reauthenticate"))
    assert ApiToken.objects.count() == 1
    assert client.post(response["Location"], {"password": PASSWORD}).status_code == 201
    assert ApiToken.objects.count() == 2


@pytest.mark.django_db
def test_a_wrong_password_makes_no_token(client):
    client.force_login(make_member())
    response = client.post(reverse("accounts:token_create"), {"name": "Laptop"})
    client.post(response["Location"], {"password": "wrong-password-1"})
    assert not ApiToken.objects.exists()


@pytest.mark.django_db
def test_a_stale_reauthentication_doesnt_count(client):
    client.force_login(make_member())
    response = client.post(reverse("accounts:token_create"), {"name": "Laptop"})
    client.post(response["Location"], {"password": PASSWORD})  # token 1, spends it
    session = client.session
    session[reauth.USED_SESSION_KEY] = 0  # pretend it wasn't spent...
    records = session[AUTHENTICATION_METHODS_SESSION_KEY]
    for record in records:
        record["at"] -= 301  # ...but made over five minutes ago
    session[AUTHENTICATION_METHODS_SESSION_KEY] = records
    session.save()
    response = client.post(reverse("accounts:token_create"), {"name": "Desktop"})
    assert response.status_code == 302 and ApiToken.objects.count() == 1


@pytest.mark.django_db
def test_with_two_factor_on_only_the_app_counts_not_the_password(client):
    from tests.test_accounts_mfa import code_for, enrol

    make_member()
    secret = enrol(client)  # signs in, re-authenticates with the password, turns on the app
    response = client.post(reverse("accounts:token_create"), {"name": "Laptop"})
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("mfa_reauthenticate"))
    # The password re-authentication enrolling used (or a new one) doesn't count.
    client.post(reverse("account_reauthenticate"), {"password": PASSWORD})
    response = client.post(reverse("accounts:token_create"), {"name": "Laptop"})
    assert response["Location"].startswith(reverse("mfa_reauthenticate"))
    assert not ApiToken.objects.exists()
    # The app's code does, and replays the request.
    response = client.post(response["Location"], {"code": code_for(secret)})
    assert response.status_code == 201
    assert ApiToken.objects.filter(name="Laptop").count() == 1


@pytest.mark.django_db
def test_an_eleventh_token_is_refused_on_the_page_before_asking_to_reauthenticate(client):
    member = make_member()
    for i in range(10):
        create_token(member, f"Token {i}")
    client.force_login(member)
    response = client.post(reverse("accounts:token_create"), {"name": "One more"})
    assert response.status_code == 400
    assert api_strings.TOKEN_LIMIT in unescape(response.content.decode())
    assert ApiToken.objects.count() == 10


@pytest.mark.django_db
def test_a_token_needs_a_name(client):
    client.force_login(make_member())
    for name in ["", "   ", "x" * 61]:
        response = client.post(reverse("accounts:token_create"), {"name": name})
        assert response.status_code == 400, name
    assert not ApiToken.objects.exists()


@pytest.mark.django_db
def test_the_list_shows_names_and_first_characters_escaped(client):
    member = make_member()
    token, key = create_token(member, "<script>alert(1)</script>")
    client.force_login(member)
    html = client.get(reverse("accounts:tokens")).content.decode()
    assert "<script>alert(1)" not in html and "&lt;script&gt;" in html
    assert f"{token.prefix}…" in html and key not in html
    assert "Never" in html


@pytest.mark.django_db
def test_only_the_owner_can_revoke_a_token():
    ada, bob = make_member("ada"), make_member("bob")
    token, key = create_token(ada, "Laptop")
    client = Client()
    client.force_login(bob)
    assert client.post(reverse("accounts:token_revoke", args=[token.pk])).status_code == 404
    assert client.post(reverse("accounts:token_revoke", args=[999])).status_code == 404
    assert api_get(reverse("api:project_list"), key).status_code == 200
    client.force_login(ada)
    assert client.get(reverse("accounts:token_revoke", args=[token.pk])).status_code == 405
    assert client.post(reverse("accounts:token_revoke", args=[token.pk])).status_code == 302
    assert client.post(reverse("accounts:token_revoke", args=[token.pk])).status_code == 404


@pytest.mark.django_db
def test_the_token_writes_need_a_csrf_token():
    member = make_member()
    token, _ = create_token(member, "Laptop")
    client = Client(enforce_csrf_checks=True)
    client.force_login(member)
    assert client.post(reverse("accounts:token_create"), {"name": "x"}).status_code == 403
    assert client.post(reverse("accounts:token_revoke", args=[token.pk])).status_code == 403
    assert ApiToken.objects.count() == 1


@pytest.mark.django_db
def test_the_admin_lists_tokens_but_cant_make_or_show_them(admin_client):
    member = make_member()
    token, key = create_token(member, "Laptop")
    html = admin_client.get(reverse("admin:api_apitoken_change", args=[token.pk])).content
    assert key.encode() not in html and token.digest.encode() not in html
    assert admin_client.get(reverse("admin:api_apitoken_add")).status_code == 403


# ---------- Rotating a token ----------


def rotate_through_the_pages(client, token) -> str:
    """Rotate as a member does: confirm, re-authenticate with the password, read the new key."""
    response = client.post(reverse("accounts:token_rotate", args=[token.pk]))
    assert response.status_code == 302, response.status_code
    assert response["Location"].startswith(reverse("account_reauthenticate"))
    response = client.post(response["Location"], {"password": PASSWORD})
    assert response.status_code == 200, response.status_code
    assert "no-store" in response["Cache-Control"]
    html = response.content.decode()
    assert "data-token-rotated" in html and "The old key has stopped working" in html
    return re.search(r"data-token-key[^>]*>([^<]+)<", html)[1]


@pytest.mark.django_db
def test_rotating_gives_a_token_a_new_key_and_the_old_one_stops_at_once(client):
    member = make_member()
    token, old_key = create_token(member, "Laptop")
    path = reverse("api:project_list")
    assert api_get(path, old_key).status_code == 200
    client.force_login(member)

    # The confirmation says what happens to everything using the old key.
    page = unescape(client.get(reverse("accounts:token_rotate", args=[token.pk])).content.decode())
    assert "The old key stops working the moment you rotate" in page
    assert "until you update it with the new key" in page
    assert old_key not in page

    new_key = rotate_through_the_pages(client, token)
    assert new_key != old_key and new_key.startswith("axh_")
    assert api_get(path, old_key).status_code == 401
    assert api_get(path, new_key).status_code == 200
    # Same token, same name and place; only its key (and so its prefix) changed.
    rotated = ApiToken.objects.get()
    assert (rotated.pk, rotated.name) == (token.pk, "Laptop")
    assert rotated.prefix == new_key[: len(rotated.prefix)] != token.prefix
    stored = " ".join(str(value) for value in ApiToken.objects.values().get().values())
    assert new_key not in stored
    assert new_key not in client.get(reverse("accounts:tokens")).content.decode()


@pytest.mark.django_db
def test_rotating_restarts_last_used():
    member = make_member()
    token, key = create_token(member, "Laptop")
    api_get(reverse("api:project_list"), key)
    assert ApiToken.objects.get().last_used is not None
    rotate_token(member, token.pk)
    assert ApiToken.objects.get().last_used is None


@pytest.mark.django_db
def test_rotating_needs_its_own_fresh_check(client):
    member = make_member()
    client.force_login(member)
    create_token_through_the_pages(client)  # spends one re-authentication
    token = ApiToken.objects.get()
    response = client.post(reverse("accounts:token_rotate", args=[token.pk]))
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("account_reauthenticate"))
    assert ApiToken.objects.get().digest == token.digest
    # A wrong password rotates nothing.
    client.post(response["Location"], {"password": "wrong-password-1"})
    assert ApiToken.objects.get().digest == token.digest


@pytest.mark.django_db
def test_only_the_owner_can_rotate_a_token():
    ada, bob = make_member("ada"), make_member("bob")
    token, key = create_token(ada, "Laptop")
    client = Client()
    client.force_login(bob)
    assert client.get(reverse("accounts:token_rotate", args=[token.pk])).status_code == 404
    assert client.post(reverse("accounts:token_rotate", args=[token.pk])).status_code == 404
    assert client.get(reverse("accounts:token_rotate", args=[999])).status_code == 404
    assert rotate_token(bob, token.pk) is None
    assert api_get(reverse("api:project_list"), key).status_code == 200
    csrf = Client(enforce_csrf_checks=True)
    csrf.force_login(ada)
    assert csrf.post(reverse("accounts:token_rotate", args=[token.pk])).status_code == 403
    assert ApiToken.objects.get().digest == token.digest


@pytest.mark.django_db
def test_the_new_key_page_warns_the_key_goes_once_you_click_ive_copied_it(client):
    client.force_login(make_member())
    response = client.post(reverse("accounts:token_create"), {"name": "Laptop"})
    html = unescape(client.post(response["Location"], {"password": PASSWORD}).content.decode())
    assert "Once you click “I've copied it”, you won't be able to see this key again" in html
    assert html.index("data-token-done-warning") < html.index("I've copied it</a>")


@pytest.mark.django_db
def test_the_list_offers_rotate_and_revoke_for_each_token(client):
    member = make_member()
    token, _ = create_token(member, "Laptop")
    client.force_login(member)
    html = client.get(reverse("accounts:tokens")).content.decode()
    assert f'href="{reverse("accounts:token_rotate", args=[token.pk])}"' in html
    assert f'action="{reverse("accounts:token_revoke", args=[token.pk])}"' in html
    assert "it gets a new key and the old one stops working at once" in unescape(html)
