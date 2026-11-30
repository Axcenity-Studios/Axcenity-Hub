"""The pack API: /api/v1/packs/, /api/v1/packs/<id>/ and /api/v1/packs/<id>/export/
(the Toolbox's, Phase 17C).

Access rules (the PRD's pack rows, on the API, with the website's alongside):
- Every pack URL needs an API token, public packs included (401 otherwise, a browser
  session too); public packs stay open to everyone on the website.
- A private pack's detail and export are a 404 to another member's token, and work for
  the owner's.
- The list never holds another member's private or unlisted pack.
- POST, PUT, PATCH and DELETE are a 405 on every pack URL, and change nothing.
- The export is the website download's own document, built by the same function.
"""

import json
from datetime import UTC, datetime

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from catalog.models import SavedAsset
from packs.models import Pack
from packs.services import add_to_pack

pytestmark = pytest.mark.django_db


@pytest.fixture
def other(make_member):
    return make_member("other_member")


def _pack(owner, title, *, public=False, assets=()):
    pack = Pack.objects.create_pack(owner, title, "For a test.", "stone")
    for asset in assets:
        entry, _ = SavedAsset.objects.get_or_create(user=owner, asset=asset)
        add_to_pack(pack, entry)
    if public:
        pack.set_visibility("public")
    return pack


@pytest.fixture
def private_pack(member, make_asset):
    return _pack(member, "Private Kit", assets=[make_asset()])


@pytest.fixture
def public_pack(member, make_asset):
    return _pack(member, "Public Kit", public=True, assets=[make_asset(external_id="moss_01")])


def _session_client(user):
    client = Client()
    client.force_login(user)
    return client


@pytest.fixture
def readers(member, other, api_client_for):
    """Every caller with a token, by name: the owner and another member."""
    return {"owner": api_client_for(member), "other": api_client_for(other)}


def _api_urls(pack):
    return [
        reverse("api:pack_list"),
        reverse("api:pack_detail", args=[pack.pk]),
        reverse("api:pack_export", args=[pack.pk]),
    ]


# ---------------------------------------------------------------- signing in


@pytest.mark.parametrize("who", ["visitor", "wrong_key", "browser_session"])
def test_every_pack_url_needs_a_token_even_for_a_public_pack(public_pack, member, who):
    client = {
        "visitor": Client(),
        "wrong_key": Client(HTTP_AUTHORIZATION="Token axh_not-a-real-key"),
        "browser_session": _session_client(member),
    }[who]
    for url in [*_api_urls(public_pack), reverse("api:pack_list") + "?mine=1"]:
        response = client.get(url)
        assert response.status_code == 401, f"{who}: {url}"
        assert response["WWW-Authenticate"] == "Token"
        assert "Public Kit" not in response.content.decode()


def test_a_public_pack_stays_open_to_visitors_on_the_website(public_pack):
    visitor = Client()
    assert visitor.get(reverse("packs:public", args=[public_pack.slug])).status_code == 200
    assert visitor.get(reverse("packs:export", args=[public_pack.slug])).status_code == 200


# ---------------------------------------------------------------- the access table, row by row


def test_a_private_packs_export_is_404_to_another_member_and_works_for_the_owner(
    private_pack, member, other, api_client_for
):
    """Both export endpoints, the website download (by session) and the API's (by token):
    another member gets a 404, and the owner gets the manifest."""
    for owner, another, url in (
        (_session_client(member), _session_client(other), reverse("packs:export", args=[private_pack.slug])),
        (api_client_for(member), api_client_for(other), reverse("api:pack_export", args=[private_pack.pk])),
    ):  # fmt: skip
        assert another.get(url).status_code == 404, url
        response = owner.get(url)
        assert response.status_code == 200, url
        manifest = json.loads(response.content)
        assert manifest["format"] == "axcenity-pack"
        assert manifest["pack"]["slug"] == private_pack.slug


def test_a_private_pack_is_404_by_id_to_anyone_but_its_owner(readers, private_pack):
    for url in _api_urls(private_pack)[1:]:
        assert readers["other"].get(url).status_code == 404, url
        assert readers["owner"].get(url).status_code == 200, url


@pytest.mark.parametrize("who", ["owner", "other"])
def test_a_public_pack_works_for_every_token(readers, public_pack, who):
    for url in _api_urls(public_pack):
        assert readers[who].get(url).status_code == 200, f"{who}: {url}"


def test_a_pack_that_doesnt_exist_is_404(readers):
    for client in readers.values():
        assert client.get(reverse("api:pack_detail", args=[9999])).status_code == 404
        assert client.get(reverse("api:pack_export", args=[9999])).status_code == 404


def test_another_members_private_pack_looks_like_one_that_doesnt_exist(readers, private_pack):
    for name in ("api:pack_detail", "api:pack_export"):
        taken = readers["other"].get(reverse(name, args=[private_pack.pk]))
        missing = readers["other"].get(reverse(name, args=[private_pack.pk + 100]))
        assert (taken.status_code, taken.json()) == (missing.status_code, missing.json())


# ---------------------------------------------------------------- the list


def _titles(response):
    assert response.status_code == 200
    return {pack["title"] for pack in response.json()["results"]}


def test_the_list_is_public_packs_plus_the_callers_own(readers, member, other):
    _pack(member, "Mine Private")
    _pack(member, "Mine Public", public=True)
    _pack(other, "Theirs Private")
    _pack(other, "Theirs Public", public=True)
    url = reverse("api:pack_list")

    assert _titles(readers["owner"].get(url)) == {"Mine Private", "Mine Public", "Theirs Public"}
    assert _titles(readers["other"].get(url)) == {"Theirs Private", "Theirs Public", "Mine Public"}


def test_mine_lists_only_the_callers_own_packs(readers, member, other):
    _pack(member, "Mine Private")
    _pack(member, "Mine Public", public=True)
    _pack(other, "Theirs Public", public=True)
    url = reverse("api:pack_list") + "?mine=1"

    assert _titles(readers["owner"].get(url)) == {"Mine Private", "Mine Public"}


def test_the_list_pages_by_twelve_newest_change_first(member, readers):
    for number in range(14):
        _pack(member, f"Kit {number:02d}", public=True)
    url = reverse("api:pack_list")
    client = readers["other"]

    first = client.get(url).json()
    assert (first["count"], first["page"], first["num_pages"]) == (14, 1, 2)
    assert len(first["results"]) == 12
    assert first["results"][0]["title"] == "Kit 13"
    assert first["previous"] is None
    assert first["next"] == "http://testserver/api/v1/packs/?page=2"
    second = client.get(first["next"]).json()
    assert [pack["title"] for pack in second["results"]] == ["Kit 01", "Kit 00"]
    # A bad page is the first; one past the end is the last, as on the library API.
    assert client.get(url + "?page=abc").json()["page"] == 1
    assert client.get(url + "?page=99").json()["page"] == 2


def test_mine_keeps_itself_in_the_page_links(readers, member):
    for number in range(13):
        _pack(member, f"Kit {number:02d}")

    data = readers["owner"].get(reverse("api:pack_list") + "?mine=1").json()

    assert data["next"] == "http://testserver/api/v1/packs/?mine=1&page=2"


def test_a_listed_pack_says_where_to_read_see_and_export_it(readers, public_pack):
    data = readers["other"].get(reverse("api:pack_list")).json()["results"][0]

    assert set(data) == {
        "id", "slug", "title", "author", "description", "tags", "visibility", "item_count",
        "created_at", "updated_at", "url", "export_url", "page_url",
    }  # fmt: skip
    assert data["id"] == public_pack.pk
    assert data["slug"] == "public-kit"
    assert data["author"] == "demo_member"
    assert data["tags"] == ["stone"]
    assert data["visibility"] == "public"
    assert data["item_count"] == 1
    assert data["url"] == f"http://testserver/api/v1/packs/{public_pack.pk}/"
    assert data["export_url"] == f"http://testserver/api/v1/packs/{public_pack.pk}/export/"
    assert data["page_url"] == "http://testserver/toolbox/packs/public-kit/"


# ---------------------------------------------------------------- detail


def test_detail_lists_items_in_position_order_with_pack_item_and_asset_fields(
    member, make_asset, readers
):
    pack = _pack(
        member,
        "Ordered",
        public=True,
        assets=[make_asset(external_id="first_01"), make_asset(external_id="second_02")],
    )
    first, second = pack.ordered_items()
    first.position, second.position = 1, 0
    first.import_path = "props/first/"
    first.save()
    second.save()

    data = readers["other"].get(reverse("api:pack_detail", args=[pack.pk])).json()

    assert [item["asset"]["external_id"] for item in data["items"]] == ["second_02", "first_01"]
    item = data["items"][1]
    assert set(item) == {
        "id",
        "position",
        "preferred_variant",
        "import_path",
        "default_import_path",
        "asset",
    }
    assert item["import_path"] == "props/first/"
    assert item["default_import_path"] == "textures/first_01/"
    assert item["asset"]["provider"] == "polyhaven"
    assert item["asset"]["license"] == "CC0"


# ---------------------------------------------------------------- export


@pytest.fixture
def frozen(monkeypatch):
    moment = datetime(2026, 11, 5, 12, 0, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: moment)
    return moment


def test_the_api_export_is_built_by_the_website_downloads_own_function():
    """One builder, so the two documents can't drift apart."""
    from packs import api, views

    assert api.manifest_for is views.manifest_for


def _reordered_pack(member, make_asset, visibility):
    pack = _pack(
        member,
        f"Mixed {visibility}",
        assets=[
            make_asset(external_id="brick_01", title="Brick", attribution="By A, CC-BY"),
            make_asset(external_id="moss_02", kind="model", title="Moss", license="CC-BY 4.0"),
            make_asset(external_id="rain_03", provider="openverse", kind="sound", title="Rain"),
        ],
    )
    first, second, third = pack.ordered_items()
    first.position, second.position, third.position = 2, 0, 1
    first.import_path = "walls/brick/"
    for item in (first, second, third):
        item.save()
    if visibility != "private":
        pack.set_visibility(visibility)
    return pack


@pytest.mark.parametrize("visibility", ["public", "private", "unlisted"])
def test_the_website_download_and_the_api_export_are_the_same_manifest(
    member, make_asset, api_client_for, frozen, visibility
):
    """Item order, import paths, every asset's metadata and the source address match,
    whatever the pack's visibility, the owner reading each way."""
    pack = _reordered_pack(member, make_asset, visibility)
    website = [reverse("packs:export", args=[pack.slug])]
    if visibility == "unlisted":
        website.append(reverse("packs:shared_export", args=[pack.share_token]))

    api = api_client_for(member).get(reverse("api:pack_export", args=[pack.pk]))
    assert api.status_code == 200
    for url in website:
        site = _session_client(member).get(url)
        assert site.status_code == 200, url
        assert json.loads(site.content) == api.json(), url

    manifest = api.json()
    assert manifest["exported_at"] == "2026-11-05T12:00:00+00:00"
    assert manifest["pack"]["source_url"] == f"http://testserver{pack.reader_url}"
    items = manifest["items"]
    assert [item["name"] for item in items] == ["Moss", "Rain", "Brick"]
    assert items[2]["import_path"] == "walls/brick/"
    assert (items[0]["license"], items[2]["attribution"]) == ("CC-BY 4.0", "By A, CC-BY")


def test_the_public_api_export_matches_a_visitors_website_download(public_pack, readers, frozen):
    site = Client().get(reverse("packs:export", args=[public_pack.slug]))
    for client in readers.values():
        api = client.get(reverse("api:pack_export", args=[public_pack.pk]))
        assert json.loads(site.content) == api.json()
    assert api.json()["pack"]["source_url"] == "http://testserver/toolbox/packs/public-kit/"


def test_the_website_download_is_a_json_file_named_for_the_pack(public_pack):
    response = Client().get(reverse("packs:export", args=[public_pack.slug]))

    assert response["Content-Type"] == "application/json"
    assert response["Content-Disposition"] == 'attachment; filename="public-kit.axcenity-pack.json"'


# ---------------------------------------------------------------- read-only


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
@pytest.mark.parametrize("who", ["owner", "other"])
def test_the_pack_api_is_read_only(readers, public_pack, method, who):
    client = readers[who]
    body = json.dumps({"title": "Renamed", "visibility": "private"})
    for url in _api_urls(public_pack):
        response = getattr(client, method)(url, data=body, content_type="application/json")
        assert response.status_code == 405, f"{who} {method} {url}"
    public_pack.refresh_from_db()
    assert (public_pack.title, public_pack.is_public) == ("Public Kit", True)
    assert Pack.objects.count() == 1


def test_the_website_download_is_get_only(member_client, public_pack):
    response = member_client.post(reverse("packs:export", args=[public_pack.slug]))

    assert response.status_code == 405
