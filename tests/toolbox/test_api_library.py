"""The library API: /api/v1/library/ and /api/v1/library/<id>/ (the Toolbox's, Phase 17C).

Access rules:
- Requests without a valid API token are refused (401) and change nothing; a browser
  session is no way in (the API reads no cookies), so there's no CSRF to check.
- Every entry is looked up among the caller's own: another member's entry, or one that
  doesn't exist, is the same 404 for GET, PATCH, PUT and DELETE, and nothing changes.
- The list only ever holds the caller's entries.

Provider functions are replaced with monkeypatch, never reached over HTTP.
"""

import json

import pytest
from django.test import Client
from django.urls import reverse

from catalog.models import Asset, SavedAsset
from providers import PROVIDERS, ProviderError, polyhaven

pytestmark = pytest.mark.django_db


@pytest.fixture
def other_member(make_member):
    return make_member("other_member")


@pytest.fixture
def fetches(monkeypatch):
    """Replace every provider's fetch_record(); the list records each (provider, ID) asked for."""
    from tests.toolbox.test_library_save import full_record

    calls = []
    for source in PROVIDERS:

        def fake(external_id, key=source.KEY):
            calls.append((key, external_id))
            return full_record(provider=key, external_id=external_id)

        monkeypatch.setattr(source, "fetch_record", fake)
    return calls


def entry_url(entry):
    return reverse("api:library_entry", args=[entry.pk])


def send(client, method, url, data=None):
    """One API request with a JSON body, as a script would send it (none for GET)."""
    if method == "get":
        return client.get(url)
    body = json.dumps(data) if data is not None else ""
    return getattr(client, method)(url, data=body, content_type="application/json")


# ---------------------------------------------------------------- ownership


@pytest.mark.parametrize(
    "method, data",
    [
        ("get", None),
        ("patch", {"notes": "mine now", "rating": 1, "status": "rejected"}),
        ("patch", {"status_reason": "mine now"}),
        ("put", {"notes": "mine now", "rating": 1, "status": "rejected"}),
        ("delete", None),
    ],
)
def test_another_members_entry_is_404_and_unchanged(
    member_api, other_member, make_asset, method, data
):
    theirs = SavedAsset.objects.create(
        user=other_member, asset=make_asset(), notes="private", rating=5, status="approved"
    )

    response = send(member_api, method, entry_url(theirs), data)

    assert response.status_code == 404
    assert "private" not in response.content.decode()
    theirs.refresh_from_db()
    assert (theirs.notes, theirs.rating, theirs.status) == ("private", 5, "approved")
    assert not theirs.status_changes.exists()


@pytest.mark.parametrize("method", ["get", "patch", "put", "delete"])
def test_another_members_entry_and_a_missing_one_get_the_same_answer(
    member_api, other_member, make_asset, method
):
    """Knowing an id tells a caller nothing: someone else's entry looks exactly like one
    that doesn't exist."""
    theirs = SavedAsset.objects.create(user=other_member, asset=make_asset())
    data = {"notes": "x", "rating": 1, "status": "approved"}

    taken = send(member_api, method, entry_url(theirs), data)
    missing = send(member_api, method, reverse("api:library_entry", args=[theirs.pk + 100]), data)

    assert (taken.status_code, taken.json()) == (missing.status_code, missing.json())
    assert taken.status_code == 404


def test_the_entry_endpoint_reads_only_the_callers_entries(member, other_member, make_asset):
    """The lookup is the queryset itself, not a check after it: the view's queryset never
    holds another member's row."""
    from catalog.api import LibraryEntryAPI

    mine = SavedAsset.objects.create(user=member, asset=make_asset())
    SavedAsset.objects.create(user=other_member, asset=make_asset(external_id="theirs"))
    view = LibraryEntryAPI()
    view.request = type("Request", (), {"user": member})()

    assert list(view.get_queryset()) == [mine]


def test_a_create_cant_reach_another_members_entry(member_api, other_member, make_asset, fetches):
    theirs = SavedAsset.objects.create(user=other_member, asset=make_asset(), notes="private")

    response = send(
        member_api,
        "post",
        reverse("api:library_list"),
        {"provider": "polyhaven", "external_id": "red_brick_03", "id": theirs.pk, "notes": "x"},
    )

    assert response.status_code == 201
    assert response.json()["id"] != theirs.pk
    theirs.refresh_from_db()
    assert theirs.notes == "private"
    assert SavedAsset.objects.filter(asset=theirs.asset).count() == 2


# ---------------------------------------------------------------- create


def test_create_for_an_asset_already_in_the_library_is_400_and_changes_nothing(
    member_api, member, make_asset, fetches
):
    mine = SavedAsset.objects.create(
        user=member, asset=make_asset(), notes="keep me", rating=4, status="testing"
    )

    response = send(
        member_api,
        "post",
        reverse("api:library_list"),
        {"provider": "polyhaven", "external_id": "red_brick_03", "notes": "new", "rating": 1},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Already in your library."}
    assert fetches == []
    assert SavedAsset.objects.filter(user=member).count() == 1
    mine.refresh_from_db()
    assert (mine.notes, mine.rating, mine.status) == ("keep me", 4, "testing")


def test_create_with_a_provider_failure_is_502_with_its_message_and_saves_nothing(
    member, monkeypatch, api_client_for
):
    message = "Poly Haven didn't answer in time. Try again in a moment."

    def failing(external_id):
        raise ProviderError(message)

    monkeypatch.setattr(polyhaven, "fetch_record", failing)
    client = api_client_for(member, raise_request_exception=False)

    response = send(
        client,
        "post",
        reverse("api:library_list"),
        {"provider": "polyhaven", "external_id": "red_brick_03", "notes": "hello"},
    )

    assert response.status_code == 502
    assert response.json() == {"detail": message}
    assert not Asset.objects.exists()
    assert not SavedAsset.objects.exists()


def test_create_for_a_new_asset_fetches_it_once_and_stores_the_review(member_api, member, fetches):
    response = send(
        member_api,
        "post",
        reverse("api:library_list"),
        {
            "provider": "polyhaven",
            "external_id": "red_brick_03",
            "notes": "line one\r\nline two",
            "rating": 4,
            "status": "testing",
        },
    )

    assert response.status_code == 201
    assert fetches == [("polyhaven", "red_brick_03")]
    entry = SavedAsset.objects.get(user=member)
    assert (entry.notes, entry.rating, entry.status) == ("line one\nline two", 4, "testing")
    body = response.json()
    assert body["id"] == entry.pk
    assert body["asset"]["external_id"] == "red_brick_03"
    assert body["asset"]["tags"] == ["mossy stone", "rock"]
    assert body["community"] == {"average": 4.0, "count": 1}
    assert "provider" not in body and "external_id" not in body


def test_create_with_only_provider_and_id_starts_as_to_review_unrated(member_api, fetches):
    response = send(
        member_api,
        "post",
        reverse("api:library_list"),
        {"provider": "polyhaven", "external_id": "red_brick_03"},
    )

    assert response.status_code == 201
    body = response.json()
    assert (body["notes"], body["rating"], body["status"]) == ("", None, "to_review")
    assert body["community"] is None


def test_create_for_an_asset_stored_by_another_member_reuses_it_without_fetching(
    member_api, member, other_member, make_asset, fetches
):
    asset = make_asset()
    SavedAsset.objects.create(user=other_member, asset=asset)

    response = send(
        member_api,
        "post",
        reverse("api:library_list"),
        {"provider": "polyhaven", "external_id": "red_brick_03"},
    )

    assert response.status_code == 201
    assert fetches == []
    assert SavedAsset.objects.get(user=member).asset == asset
    assert Asset.objects.count() == 1


@pytest.mark.parametrize(
    "data, field",
    [
        ({"provider": "sketchfab", "external_id": "x"}, "provider"),
        ({"external_id": "x"}, "provider"),
        ({"provider": "polyhaven"}, "external_id"),
        ({"provider": "polyhaven", "external_id": ""}, "external_id"),
        ({"provider": "polyhaven", "external_id": "x" * 201}, "external_id"),
        ({"provider": "polyhaven", "external_id": "x", "rating": 6}, "rating"),
        ({"provider": "polyhaven", "external_id": "x", "rating": 0}, "rating"),
        ({"provider": "polyhaven", "external_id": "x", "status": "done"}, "status"),
        ({"provider": "polyhaven", "external_id": "x", "notes": "n" * 10_001}, "notes"),
    ],
)
def test_create_with_bad_values_is_400_before_any_provider_call(member_api, fetches, data, field):
    response = send(member_api, "post", reverse("api:library_list"), data)

    assert response.status_code == 400
    assert field in response.json()
    assert fetches == []
    assert not SavedAsset.objects.exists()


def test_a_body_that_isnt_json_is_refused(member_api, fetches):
    response = member_api.post(
        reverse("api:library_list"), {"provider": "polyhaven", "external_id": "x"}
    )

    assert response.status_code == 415
    assert fetches == []
    assert not SavedAsset.objects.exists()


# ---------------------------------------------------------------- list


@pytest.fixture
def library(member, other_member, make_asset):
    """A small library for the member (plus one entry of another member's)."""
    from catalog.models import Tag

    brick, moss = Tag.objects.create(name="brick"), Tag.objects.create(name="moss")
    rows = [
        ("Red Brick", "polyhaven", "texture", 5, "approved", [brick]),
        ("Mossy Rock", "ambientcg", "texture", None, "testing", [moss]),
        ("Brick Wall", "ambientcg", "texture", 3, "to_review", [brick, moss]),
        ("Forest HDRI", "polyhaven", "hdri", 4, "to_review", []),
        ("Rain Loop", "openverse", "sound", None, "rejected", []),
    ]
    entries = []
    for number, (title, provider, kind, rating, status, tags) in enumerate(rows):
        asset = make_asset(provider=provider, external_id=f"asset_{number}", kind=kind, title=title)
        asset.tags.set(tags)
        entries.append(
            SavedAsset.objects.create(
                user=member, asset=asset, rating=rating, status=status, notes=f"note {title}"
            )
        )
    # Another member rates the HDRI, so the community sort differs from the rating sort.
    SavedAsset.objects.create(user=other_member, asset=entries[3].asset, rating=5)
    SavedAsset.objects.create(
        user=other_member, asset=make_asset(external_id="theirs", title="Their Brick"), rating=5
    )
    return entries


@pytest.mark.parametrize(
    "query",
    [
        "",
        "q=brick",
        "type=texture&provider=ambientcg",
        "status=to_review&status=testing",
        "tag=brick&tag=moss",
        "min_rating=4",
        "sort=title",
        "sort=rating",
        "sort=community",
        "sort=oldest",
        "sort=nonsense&type=nonsense",
    ],
)
def test_list_returns_the_same_entries_in_the_same_order_as_the_library_page(
    member_client, member_api, library, query
):
    page = member_client.get(f"{reverse('catalog:library')}?{query}")
    api = member_api.get(f"{reverse('api:library_list')}?{query}")

    assert api.status_code == 200
    website_ids = [entry.pk for entry in page.context["entries"]]
    assert [row["id"] for row in api.json()["results"]] == website_ids
    assert api.json()["count"] == page.context["results"].page.paginator.count


def test_list_holds_only_the_callers_entries_with_their_review(member_api, library):
    body = member_api.get(reverse("api:library_list")).json()

    assert body["count"] == 5
    assert "Their Brick" not in json.dumps(body)
    hdri = next(row for row in body["results"] if row["asset"]["title"] == "Forest HDRI")
    assert (hdri["notes"], hdri["rating"], hdri["status"]) == ("note Forest HDRI", 4, "to_review")
    assert hdri["community"] == {"average": 4.5, "count": 2}


def test_an_entry_says_exactly_these_fields(member_api, library):
    row = member_api.get(reverse("api:library_list")).json()["results"][0]

    assert set(row) == {
        "id", "asset", "notes", "rating", "status", "status_change", "saved_at", "community",
    }  # fmt: skip
    assert set(row["asset"]) == {
        "provider", "external_id", "kind", "title", "author", "thumbnail_url", "license",
        "license_url", "attribution", "source_url", "tags", "variants", "fetched_at",
    }  # fmt: skip


def test_list_pages_by_12_with_tidy_api_links(member_api, member, make_asset):
    for number in range(14):
        SavedAsset.objects.create(user=member, asset=make_asset(external_id=f"a{number}"))
    url = reverse("api:library_list")

    first = member_api.get(f"{url}?sort=title&type=nonsense").json()
    second = member_api.get(f"{url}?sort=title&page=2").json()
    past_the_end = member_api.get(f"{url}?page=99").json()

    assert url == "/api/v1/library/"
    assert (first["count"], first["page"], first["num_pages"]) == (14, 1, 2)
    assert len(first["results"]) == 12
    assert first["previous"] is None
    assert first["next"] == f"http://testserver{url}?sort=title&page=2"
    assert len(second["results"]) == 2
    assert second["previous"] == f"http://testserver{url}?sort=title"
    assert second["next"] is None
    assert past_the_end["page"] == 2


def test_list_for_an_empty_library(member_api):
    body = member_api.get(reverse("api:library_list")).json()

    assert body == {
        "count": 0,
        "page": 1,
        "num_pages": 1,
        "next": None,
        "previous": None,
        "results": [],
    }


# ---------------------------------------------------------------- one entry


@pytest.fixture
def mine(member, make_asset):
    return SavedAsset.objects.create(
        user=member, asset=make_asset(), notes="first", rating=2, status="testing"
    )


def test_get_reads_one_entry(member_api, mine):
    body = member_api.get(entry_url(mine)).json()

    assert body["id"] == mine.pk
    assert (body["notes"], body["rating"], body["status"]) == ("first", 2, "testing")
    assert body["asset"]["title"] == "Red Brick 03"
    assert body["community"] == {"average": 2.0, "count": 1}


def test_patch_changes_only_the_fields_sent(member_api, mine):
    response = send(member_api, "patch", entry_url(mine), {"rating": 5})

    assert response.status_code == 200
    assert response.json()["community"] == {"average": 5.0, "count": 1}
    mine.refresh_from_db()
    assert (mine.notes, mine.rating, mine.status) == ("first", 5, "testing")


def test_patch_can_clear_the_rating(member_api, mine):
    response = send(member_api, "patch", entry_url(mine), {"rating": None})

    assert response.status_code == 200
    mine.refresh_from_db()
    assert mine.rating is None


def test_put_changes_notes_rating_and_status(member_api, mine):
    response = send(
        member_api,
        "put",
        entry_url(mine),
        {"notes": "second", "rating": 3, "status": "approved"},
    )

    assert response.status_code == 200
    mine.refresh_from_db()
    assert (mine.notes, mine.rating, mine.status) == ("second", 3, "approved")


@pytest.mark.parametrize("method", ["patch", "put"])
def test_asset_fields_in_an_update_are_ignored(member_api, mine, method):
    response = send(
        member_api,
        method,
        entry_url(mine),
        {
            "notes": "changed",
            "id": 999,
            "saved_at": "2000-01-01T00:00:00Z",
            "provider": "openverse",
            "external_id": "other",
            "title": "Hijacked",
            "asset": {"title": "Hijacked", "license": "none", "external_id": "other"},
            "community": {"average": 5, "count": 99},
        },
    )

    assert response.status_code == 200
    mine.refresh_from_db()
    assert mine.notes == "changed"
    assert mine.pk == response.json()["id"]
    assert mine.saved_at.year != 2000
    asset = Asset.objects.get()
    assert (asset.title, asset.license, asset.external_id) == (
        "Red Brick 03",
        "CC0",
        "red_brick_03",
    )
    assert response.json()["community"] == {"average": 2.0, "count": 1}


@pytest.mark.parametrize(
    "data, field",
    [({"rating": 6}, "rating"), ({"rating": 0}, "rating"), ({"status": "done"}, "status")],
)
def test_bad_update_values_are_400_and_save_nothing(member_api, mine, data, field):
    response = send(member_api, "patch", entry_url(mine), data)

    assert response.status_code == 400
    assert field in response.json()
    mine.refresh_from_db()
    assert (mine.notes, mine.rating, mine.status) == ("first", 2, "testing")


def test_delete_removes_the_entry_and_leaves_the_shared_asset(member_api, other_member, mine):
    SavedAsset.objects.create(user=other_member, asset=mine.asset)

    response = member_api.delete(entry_url(mine))

    assert response.status_code == 204
    assert not SavedAsset.objects.filter(pk=mine.pk).exists()
    assert Asset.objects.filter(pk=mine.asset_id).exists()
    assert SavedAsset.objects.filter(user=other_member).count() == 1


def test_delete_takes_the_entry_out_of_the_members_packs(member_api, member, mine):
    from packs.models import Pack, PackItem
    from packs.services import add_to_pack

    pack = Pack.objects.create_pack(member, "Kit")
    add_to_pack(pack, mine)

    assert member_api.delete(entry_url(mine)).status_code == 204
    assert not PackItem.objects.filter(pack=pack).exists()


def test_the_entry_endpoints_documentation_says_delete_also_leaves_your_packs(member_api, mine):
    description = member_api.options(entry_url(mine)).json()["description"]

    assert "DELETE removes the entry from your library and from every one of your packs" in (
        " ".join(description.split())
    )


def test_an_entry_that_doesnt_exist_is_404(member_api):
    assert member_api.get(reverse("api:library_entry", args=[9999])).status_code == 404


# ---------------------------------------------------------------- signing in


@pytest.mark.parametrize(
    "method, name",
    [
        ("get", "api:library_list"),
        ("post", "api:library_list"),
        ("get", "api:library_entry"),
        ("patch", "api:library_entry"),
        ("put", "api:library_entry"),
        ("delete", "api:library_entry"),
    ],
)
@pytest.mark.parametrize("who", ["visitor", "wrong_key", "browser_session"])
def test_requests_without_a_valid_token_are_refused_and_change_nothing(
    member, make_asset, fetches, method, name, who
):
    entry = SavedAsset.objects.create(user=member, asset=make_asset(), notes="kept")
    url = reverse(name, args=[entry.pk] if name == "api:library_entry" else [])
    client = Client(enforce_csrf_checks=True)
    if who == "wrong_key":
        client = Client(HTTP_AUTHORIZATION="Token axh_not-a-real-key")
    elif who == "browser_session":
        # Even with the page's CSRF token: the API reads no cookies.
        client.force_login(member)
        client.get(reverse("accounts:profile"))
        client.defaults["HTTP_X_CSRFTOKEN"] = client.cookies["csrftoken"].value

    data = None if method == "get" else {"provider": "polyhaven", "external_id": "x", "notes": "no"}
    response = send(client, method, url, data)

    assert response.status_code == 401
    assert response["WWW-Authenticate"] == "Token"
    assert "kept" not in response.content.decode()
    entry.refresh_from_db()
    assert entry.notes == "kept"
    assert SavedAsset.objects.count() == 1
    assert fetches == []


WRITES = [
    ("post", "api:library_list", {"provider": "polyhaven", "external_id": "new_one"}, 201),
    ("patch", "api:library_entry", {"notes": "changed"}, 200),
    ("put", "api:library_entry", {"notes": "changed", "rating": 3, "status": "approved"}, 200),
    ("delete", "api:library_entry", None, 204),
]


@pytest.mark.parametrize("method, name, data, ok", WRITES)
def test_a_write_signed_with_a_token_needs_no_csrf_token(
    member, mine, fetches, api_client_for, method, name, data, ok
):
    script = api_client_for(member, enforce_csrf_checks=True)
    url = reverse(name, args=[mine.pk] if name == "api:library_entry" else [])

    assert send(script, method, url, data).status_code == ok


def test_a_token_reads_only_its_own_members_library(other_member, mine, make_asset, api_client_for):
    SavedAsset.objects.create(user=other_member, asset=make_asset(external_id="theirs"))
    script = api_client_for(other_member)

    body = script.get(reverse("api:library_list")).json()

    assert [row["asset"]["external_id"] for row in body["results"]] == ["theirs"]
    assert script.get(entry_url(mine)).status_code == 404
