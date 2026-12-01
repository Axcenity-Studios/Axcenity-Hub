"""The guide list: search, the kind and topic filters, the three orders, 20 a page, hostile
query parameters falling back safely, hidden guides never found or counted, the HTMX part and
the plain form, a fixed number of queries, and the `seed_guide_demo` command."""

import re
from datetime import timedelta

import pytest
from django.core.management import CommandError, call_command
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from guides import services
from guides.models import Guide, Topic
from reports.moderation import Visibility
from tests.test_guides import grant_official, make_member, words

LIST = "guides:list"
HTMX = {"HX-Request": "true"}

pytestmark = pytest.mark.django_db


def put(author, title, *, topic="scripting", official=False, ago=timedelta(days=2), **extra):
    """A guide saved straight to the database (no daily limit), backdated by `ago`."""
    guide = Guide(author=author, title=title, topic=topic, slug=title.lower().replace(" ", "-"))
    guide.summary = extra.get("summary", f"About {title.lower()}.")
    guide.body = extra.get("body", "Wire **When touched** to **Spawn decal**.")
    guide.official = official
    guide.save()
    Guide.objects.filter(pk=guide.pk).update(created=timezone.now() - ago)
    return guide


def slugs(client, query="", **headers) -> list[str]:
    html = client.get(f"{reverse(LIST)}?{query}", headers=headers).content.decode()
    return re.findall(r'data-guide="([^"]+)"', html)


@pytest.fixture
def shelf():
    ada, staff = make_member("ada"), make_member("staff", is_staff=True)
    return {
        "first": put(staff, "First steps", topic="getting-started", official=True,
                     ago=timedelta(days=5)),
        "decals": put(ada, "decals on touch", ago=timedelta(days=3),
                      body="part.Touched:Connect(function(otherPart) end)"),
        "hills": put(ada, "Rolling hills", topic="terrain", ago=timedelta(days=1)),
    }  # fmt: skip


# ---------- Search, filters and sorts ----------


def test_newest_first_by_default_with_every_order(client, shelf):
    assert slugs(client) == ["rolling-hills", "decals-on-touch", "first-steps"]
    assert slugs(client, "sort=oldest") == ["first-steps", "decals-on-touch", "rolling-hills"]
    # By title, whatever its case.
    assert slugs(client, "sort=title") == ["decals-on-touch", "first-steps", "rolling-hills"]


def test_search_finds_every_word_in_titles_summaries_or_bodies(client, shelf):
    assert slugs(client, "q=HILLS") == ["rolling-hills"]
    assert slugs(client, "q=Touched+Connect") == ["decals-on-touch"]
    assert slugs(client, "q=about+steps") == ["first-steps"]
    assert slugs(client, "q=hills+Connect") == []


def test_the_kind_filter_separates_official_and_community_guides(client, shelf):
    assert slugs(client, "kind=official") == ["first-steps"]
    assert slugs(client, "kind=community") == ["rolling-hills", "decals-on-touch"]


def test_the_topic_filter_offers_every_topic_from_the_fixed_list(client, shelf):
    assert slugs(client, "topic=terrain") == ["rolling-hills"]
    assert slugs(client, "topic=animation") == []
    html = client.get(reverse(LIST)).content.decode()
    select = re.search(r'<select id="guide-list-topic".*?</select>', html, re.S)[0]
    assert re.findall(r'<option value="([^"]*)"', select) == ["", *Topic.values]
    assert "Scripting (Luau)" in select


@pytest.mark.parametrize(
    "query",
    [
        "kind=OFFICIAL", "kind=staff", "kind=official&kind=community", "topic=Terrain",
        "topic=<b>x</b>", "topic=1 OR 1=1", "sort=-created", "sort=author__password",
        "sort=title&sort=oldest", "page=0", "page=-1", "page=999", "page=1e3", "page=%00",
        "q=%00", "q=" + "a" * 500, "q=<script>alert(1)</script>", "unknown=1", "kind=",
    ],
)  # fmt: skip
def test_hostile_parameters_fall_back_and_are_never_echoed(shelf, query):
    client = Client(raise_request_exception=False)
    response = client.get(f"{reverse(LIST)}?{query}")
    assert response.status_code == 200, query
    html = response.content.decode()
    assert "<b>x</b>" not in html and "<script>alert(1)" not in html
    # The page's own words and links (the theme switch's return address is the site's).
    main = html[html.index('<main id="content"') :]
    assert "author__password" not in main
    found = re.findall(r'data-guide="([^"]+)"', html)
    assert set(found) <= {"first-steps", "decals-on-touch", "rolling-hills"}


def test_hidden_and_removed_guides_are_never_found_or_counted(client, shelf):
    Guide.objects.filter(pk=shelf["hills"].pk).update(state=Visibility.HIDDEN)
    Guide.objects.filter(pk=shelf["first"].pk).update(state=Visibility.REMOVED)
    html = client.get(f"{reverse(LIST)}?q=hills").content.decode()
    assert re.findall(r'data-guide="([^"]+)"', html) == []
    assert "No guides match" in html
    html = client.get(reverse(LIST)).content.decode()
    assert re.findall(r'data-guide="([^"]+)"', html) == ["decals-on-touch"]
    assert "data-guide-count>1<" in html


# ---------- Pages ----------


def test_twenty_a_page_and_the_pager_keeps_the_filters(client):
    ada = make_member()
    for n in range(23):
        put(ada, f"Guide {n:02}", topic="terrain", ago=timedelta(hours=n + 1))
    put(ada, "Elsewhere", topic="animation")
    assert len(slugs(client, "topic=terrain")) == 20
    assert slugs(client, "topic=terrain&page=2") == ["guide-20", "guide-21", "guide-22"]
    html = client.get(f"{reverse(LIST)}?topic=terrain").content.decode()
    assert "topic=terrain&amp;page=2" in html


def test_a_fixed_number_of_queries_however_many_guides(client):
    ada = make_member()
    counts = []
    for total in (3, 15):
        Guide.objects.all().delete()
        for n in range(total):
            put(make_member(f"m{total}-{n}") if n % 2 else ada, f"Guide {total} {n}")
        with CaptureQueriesContext(connection) as queries:
            client.get(reverse(LIST))
        counts.append(len(queries))
    assert counts[0] == counts[1]


# ---------- HTMX and the plain form ----------


def test_htmx_gets_the_lists_part_and_the_address(client, shelf):
    response = client.get(f"{reverse(LIST)}?topic=terrain", headers=HTMX)
    html = response.content.decode()
    assert "<html" not in html and 'id="guide-list"' in html
    assert response["HX-Push-Url"] == f"{reverse(LIST)}?topic=terrain"
    assert "HX-Request" in response["Vary"]
    assert 'hx-swap-oob="innerHTML:#guide-list-status"' in html and "1 guide" in html


def test_without_javascript_the_form_is_a_plain_get(client, shelf):
    html = client.get(reverse(LIST)).content.decode()
    controls = html[html.index("Search, filter and sort guides") - 400 :]
    assert 'method="get"' in controls and f'action="{reverse(LIST)}"' in controls


def test_the_empty_list_invites_the_first_guide(client):
    html = client.get(reverse(LIST)).content.decode()
    assert "data-empty" in html and "No guides yet" in html
    assert "Search, filter and sort guides" not in html  # nothing to search
    assert f'href="{reverse("account_login")}?next={reverse("guides:create")}"' in html


def test_an_official_guide_is_found_by_its_kind_from_the_list(client):
    holder = grant_official(make_member("staff", is_staff=True))
    guide = services.create_guide(holder, **words(official=True))
    assert slugs(client, "kind=official") == [guide.slug]


# ---------- seed_guide_demo ----------


def test_the_demo_seed_fills_two_pages_once(settings, client):
    settings.DEBUG = True
    call_command("seed_guide_demo", stdout=open("/dev/null", "w"))  # noqa: SIM115
    assert Guide.objects.count() == 24
    assert not Guide.objects.filter(official=True).exists()
    assert {g.topic for g in Guide.objects.all()} >= set(Topic.values) - {"publishing"}
    assert len(slugs(client)) == 20 and len(slugs(client, "page=2")) == 4
    call_command("seed_guide_demo", stdout=open("/dev/null", "w"))  # noqa: SIM115
    assert Guide.objects.count() == 24
    # Every demo member can still write today; nobody was made staff.
    from django.contrib.auth import get_user_model

    for person in get_user_model().objects.filter(username__in=["alice", "bob", "cara"]):
        assert services.limit_message(person) == ""
        assert not person.is_staff
    # The guides' Luau is the engine's real blocks' translation.
    body = Guide.objects.first().body
    assert "part.Touched:Connect(function(otherPart)" in body
    assert "workspace:SpawnDecal(" in body and "OnTriggerEnter" not in body


def test_the_demo_seed_runs_only_in_development(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_guide_demo")
    assert not Guide.objects.exists()
