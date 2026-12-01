"""Guides: who may write what (TDD: only the permission's holders mark a guide official; only
its author changes it, everyone else a 404; three a day)."""

from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from accounts.limits import LimitReached
from guides import services
from guides.models import Guide
from reports.moderation import Visibility

User = get_user_model()
PASSWORD = "pw-correct-horse-42"

pytestmark = pytest.mark.django_db


def make_member(username="ada", *, verified: bool = True, **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def grant_official(user):
    """`user` with the permission to publish official guides (fetched again: Django caches
    a member's permissions on the object)."""
    user.user_permissions.add(
        Permission.objects.get(codename="publish_official", content_type__app_label="guides")
    )
    return User.objects.get(pk=user.pk)


def revoke_official(user):
    user.user_permissions.clear()
    return User.objects.get(pk=user.pk)


def signed_in(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def words(**extra) -> dict:
    return {
        "title": "Spawning decals on touch",
        "summary": "Wire When touched to Spawn decal, then read the Luau it makes.",
        "topic": "scripting",
        "body": "## Wire it\n\n```luau\npart.Touched:Connect(function(otherPart) end)\n```",
        **extra,
    }


def write(author, *, ago=timedelta(days=2), **extra) -> Guide:
    """A guide by `author`, backdated by `ago` so the daily limit leaves room for more."""
    guide = services.create_guide(author, **words(**extra))
    Guide.objects.filter(pk=guide.pk).update(created=timezone.now() - ago)
    guide.refresh_from_db()
    return guide


# ---------- Who may write what (TDD) ----------


def holder_marks_official_when_writing(db):
    holder = grant_official(make_member("staff", is_staff=True))
    assert write(holder, official=True).official


def member_cannot_mark_official_when_writing(db):
    member = make_member()
    with pytest.raises(PermissionDenied):
        services.create_guide(member, **words(official=True))
    assert not Guide.objects.exists()


def staff_without_the_permission_cannot_mark_official(db):
    staff = make_member("staff", is_staff=True)
    with pytest.raises(PermissionDenied):
        services.create_guide(staff, **words(official=True))
    assert not Guide.objects.exists()


def a_members_forged_official_field_is_ignored(db):
    member = make_member()
    response = signed_in(member).post(reverse("guides:create"), words(official="on"))
    assert response.status_code == 302
    assert Guide.objects.get().official is False


def holders_form_marks_official(db):
    holder = grant_official(make_member("staff", is_staff=True))
    response = signed_in(holder).post(reverse("guides:create"), words(official="on"))
    assert response.status_code == 302
    assert Guide.objects.get().official is True
    assert 'name="official"' in signed_in(holder).get(reverse("guides:create")).text
    assert 'name="official"' not in signed_in(make_member()).get(reverse("guides:create")).text


def holder_unmarks_official_when_editing(db):
    holder = grant_official(make_member("staff", is_staff=True))
    guide = write(holder, official=True)
    services.edit_guide(holder, guide, **words(official=False))
    guide.refresh_from_db()
    assert guide.official is False


def member_cannot_mark_official_when_editing(db):
    member = make_member()
    guide = write(member)
    with pytest.raises(PermissionDenied):
        services.edit_guide(member, guide, **words(title="Now official", official=True))
    guide.refresh_from_db()
    assert (guide.official, guide.title) == (False, words()["title"])


def an_official_guide_edited_without_the_permission_is_a_community_guide(db):
    author = grant_official(make_member("staff", is_staff=True))
    guide = write(author, official=True)
    author = revoke_official(author)
    response = signed_in(author).post(
        reverse("guides:edit", args=[guide.slug]), words(title="Rewritten", official="on")
    )
    assert response.status_code == 302
    guide.refresh_from_db()
    assert (guide.title, guide.official) == ("Rewritten", False)


def only_the_author_reaches_edit_and_delete(db):
    author = make_member("ada")
    guide = write(author)
    others = {
        "a visitor": Client(),
        "another member": signed_in(make_member("bob")),
        "staff who may publish official": signed_in(
            grant_official(make_member("staff", is_staff=True))
        ),
        "a superuser": signed_in(make_member("root", is_staff=True, is_superuser=True)),
    }
    for who, client in others.items():
        for name in ("guides:edit", "guides:delete"):
            url = reverse(name, args=[guide.slug])
            assert client.get(url).status_code == 404, (who, name, "GET")
            assert client.post(url, words(title="Taken over")).status_code == 404, (who, name)
    guide.refresh_from_db()
    assert guide.title == words()["title"]

    client = signed_in(author)
    assert client.get(reverse("guides:edit", args=[guide.slug])).status_code == 200
    assert client.get(reverse("guides:delete", args=[guide.slug])).status_code == 200
    client.post(reverse("guides:edit", args=[guide.slug]), words(title="Mine to change"))
    guide.refresh_from_db()
    assert guide.title == "Mine to change"
    client.post(reverse("guides:delete", args=[guide.slug]))
    assert not Guide.objects.exists()


def the_services_refuse_anyone_but_the_author(db):
    guide = write(make_member("ada"))
    other = grant_official(make_member("staff", is_staff=True, is_superuser=True))
    with pytest.raises(PermissionDenied):
        services.edit_guide(other, guide, **words(title="Taken over"))
    with pytest.raises(PermissionDenied):
        services.delete_guide(other, guide)
    guide.refresh_from_db()
    assert guide.title == words()["title"]


def three_guides_a_day(db):
    member = make_member()
    now = timezone.now()
    for n in range(3):
        services.create_guide(member, **words(title=f"Guide {n}"), now=now)
    with pytest.raises(LimitReached):
        services.create_guide(member, **words(title="A fourth"), now=now)
    assert Guide.objects.count() == 3
    # Another member's day is their own.
    services.create_guide(make_member("bob"), **words(), now=now)


def hidden_and_removed_guides_count_deleted_ones_dont(db):
    member = make_member()
    now = timezone.now()
    first, second, third = (
        services.create_guide(member, **words(title=f"Guide {n}"), now=now) for n in range(3)
    )
    Guide.objects.filter(pk=first.pk).update(state=Visibility.HIDDEN)
    Guide.objects.filter(pk=second.pk).update(state=Visibility.REMOVED)
    with pytest.raises(LimitReached):
        services.create_guide(member, **words(title="A fourth"), now=now)
    services.delete_guide(member, third)
    services.create_guide(member, **words(title="After deleting"), now=now)


def the_day_is_a_rolling_24_hours(db):
    member = make_member()
    now = timezone.now()
    oldest = services.create_guide(member, **words(title="Oldest"), now=now)
    for n in range(2):
        services.create_guide(member, **words(title=f"Guide {n}"), now=now)
    Guide.objects.filter(pk=oldest.pk).update(created=now - timedelta(hours=23, minutes=59))
    with pytest.raises(LimitReached):
        services.create_guide(member, **words(title="Too soon"), now=now)
    Guide.objects.filter(pk=oldest.pk).update(created=now - timedelta(hours=24, seconds=1))
    services.create_guide(member, **words(title="A day later"), now=now)


def the_page_says_so_and_writes_nothing_at_the_limit(db):
    member = make_member()
    for n in range(3):
        services.create_guide(member, **words(title=f"Guide {n}"))
    client = signed_in(member)
    assert "You can publish 3 guides a day." in client.get(reverse("guides:create")).text
    response = client.post(reverse("guides:create"), words(title="A fourth"))
    assert response.status_code == 200
    assert "You can publish 3 guides a day." in response.text
    assert Guide.objects.count() == 3


WHO_MAY_WRITE_WHAT = [
    holder_marks_official_when_writing,
    member_cannot_mark_official_when_writing,
    staff_without_the_permission_cannot_mark_official,
    a_members_forged_official_field_is_ignored,
    holders_form_marks_official,
    holder_unmarks_official_when_editing,
    member_cannot_mark_official_when_editing,
    an_official_guide_edited_without_the_permission_is_a_community_guide,
    only_the_author_reaches_edit_and_delete,
    the_services_refuse_anyone_but_the_author,
    three_guides_a_day,
    hidden_and_removed_guides_count_deleted_ones_dont,
    the_day_is_a_rolling_24_hours,
    the_page_says_so_and_writes_nothing_at_the_limit,
]


@pytest.mark.parametrize("case", WHO_MAY_WRITE_WHAT, ids=lambda case: case.__name__)
def test_who_may_write_what(case, db):
    case(db)


# ---------- The pages ----------

HTMX = {"HX-Request": "true"}


def make_moderator(username="mo"):
    user = make_member(username, is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="moderate"))
    return User.objects.get(pk=user.pk)


def test_a_guides_page_shows_its_words_its_kind_and_its_rendered_body(client):
    guide = write(make_member("ada"))
    html = client.get(guide.get_absolute_url()).content.decode()
    assert '<h1 id="guide-title"' in html and words()["title"] in html
    assert words()["summary"] in html
    assert "Scripting (Luau)" in html
    assert "data-community" in html and "data-official" not in html
    # The body's `##` is an h3 (`#` is an h2) under the page's one h1; its Luau is highlighted.
    assert html.count("<h1") == 1 and "<h3>Wire it</h3>" in html
    assert 'class="luau-' in html and 'data-language="luau"' in html
    # A visitor sees no Edit, Delete or Report.
    assert "data-edit" not in html and "data-report" not in html


def test_an_official_guide_wears_axcenitys_badge_everywhere(client):
    holder = grant_official(make_member("staff", is_staff=True))
    guide = write(holder, official=True)
    for url in (guide.get_absolute_url(), reverse("guides:list")):
        html = client.get(url).content.decode()
        assert "data-official" in html and 'class="mark gd-badge-mark"' in html, url
        assert "Written by Axcenity" in html


def test_the_author_sees_edit_and_delete_and_others_may_report(db):
    author, other = make_member("ada"), make_member("bob")
    guide = write(author)
    mine = signed_in(author).get(guide.get_absolute_url()).content.decode()
    assert "data-edit" in mine and "data-delete" in mine and "data-report" not in mine
    theirs = signed_in(other).get(guide.get_absolute_url()).content.decode()
    assert "data-edit" not in theirs
    assert f'href="{reverse("reports:create", args=["guide", guide.pk])}"' in theirs


def test_writing_a_guide_through_the_page(db):
    member = make_member()
    client = signed_in(member)
    page = client.get(reverse("guides:create")).content.decode()
    assert 'name="title"' in page and 'name="topic"' in page and 'name="body"' in page
    response = client.post(reverse("guides:create"), words())
    guide = Guide.objects.get()
    assert response["Location"] == guide.get_absolute_url()
    assert (guide.author, guide.topic, guide.official) == (member, "scripting", False)
    assert guide.slug == "spawning-decals-on-touch"


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("title", "", "Give your guide a title."),
        ("title", "x" * 121, "Keep the title to 120 characters or fewer."),
        ("summary", "", "Sum the guide up in one line."),
        ("summary", "One\nTwo", "Keep the summary to one line."),
        ("summary", "x" * 201, "Keep the summary to 200 characters or fewer."),
        ("topic", "", "Choose the guide&#x27;s topic."),
        ("topic", "cooking", "Choose one of the topics listed."),
        ("topic", "SCRIPTING", "Choose one of the topics listed."),
        ("body", "   ", "Write the guide."),
        ("body", "x" * 20_001, "Keep the guide to 20,000 characters or fewer."),
    ],
)
def test_the_form_refuses_unusable_words_and_saves_nothing(db, field, value, message):
    response = signed_in(make_member()).post(reverse("guides:create"), words(**{field: value}))
    assert response.status_code == 200
    assert message in response.content.decode()
    assert not Guide.objects.exists()


def test_what_members_write_is_escaped_on_every_page(client):
    guide = write(
        make_member(), title="<script>alert(1)</script>", summary="<img src=x onerror=alert(1)>"
    )
    for url in (guide.get_absolute_url(), reverse("guides:list")):
        html = client.get(url).content.decode()
        assert "<script>alert(1)" not in html and "<img src=x" not in html, url
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html, url


def test_an_unverified_member_is_sent_to_verify_and_writes_nothing(db):
    client = signed_in(make_member(verified=False))
    response = client.post(reverse("guides:create"), words())
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("accounts:verify_email"))
    assert not Guide.objects.exists()


def test_slugs_are_unique_never_new_and_kept_when_the_title_changes(db):
    ada = make_member("ada")
    first, second = write(ada), write(ada)
    assert (first.slug, second.slug) == ("spawning-decals-on-touch", "spawning-decals-on-touch-2")
    assert write(ada, title="New").slug == "new-2"
    assert write(ada, title="!!!").slug == "guide"
    services.edit_guide(ada, first, **words(title="Something else"))
    first.refresh_from_db()
    assert first.slug == "spawning-decals-on-touch" and first.edited_at is not None


def test_editing_through_the_page_keeps_the_address(db):
    author = make_member()
    guide = write(author)
    client = signed_in(author)
    page = client.get(reverse("guides:edit", args=[guide.slug])).content.decode()
    assert words()["summary"] in page
    response = client.post(reverse("guides:edit", args=[guide.slug]), words(title="Renamed"))
    assert response["Location"] == guide.get_absolute_url()
    assert "Edited" in client.get(guide.get_absolute_url()).content.decode()


def test_deleting_asks_first_and_an_account_takes_its_guides_with_it(db):
    author = make_member()
    guide = write(author)
    client = signed_in(author)
    page = client.get(reverse("guides:delete", args=[guide.slug])).content.decode()
    assert "It can&#x27;t be undone." in page and Guide.objects.exists()
    write(author)
    author.delete()
    assert not Guide.objects.exists()


def test_every_write_needs_a_csrf_token(db):
    author = make_member()
    guide = write(author)
    client = Client(enforce_csrf_checks=True)
    client.force_login(author)
    for url, data in (
        (reverse("guides:create"), words(title="Forged")),
        (reverse("guides:edit", args=[guide.slug]), words(title="Forged")),
        (reverse("guides:delete", args=[guide.slug]), {}),
    ):
        assert client.post(url, data).status_code == 403, url
    guide.refresh_from_db()
    assert guide.title != "Forged" and Guide.objects.count() == 1


def test_htmx_redirects_become_full_page_loads(db):
    author = make_member()
    guide = write(author)
    response = signed_in(author).post(
        reverse("guides:edit", args=[guide.slug]), words(title="Renamed"), headers=HTMX
    )
    assert response["HX-Redirect"] == guide.get_absolute_url()


# ---------- Moderation ----------


def test_hidden_and_removed_guides_are_staffs_only(db):
    author = make_member("ada")
    guide = write(author)
    viewers = {
        "a visitor": Client(),
        "another member": signed_in(make_member("bob")),
        "its author": signed_in(author),
    }
    staff = signed_in(make_member("staff", is_staff=True))
    for state in (Visibility.HIDDEN, Visibility.REMOVED):
        Guide.objects.filter(pk=guide.pk).update(state=state)
        for who, client in viewers.items():
            assert client.get(guide.get_absolute_url()).status_code == 404, (state, who)
            listed = client.get(reverse("guides:list") + "?q=decals").content.decode()
            assert guide.slug not in listed, (state, who)
        assert staff.get(guide.get_absolute_url()).status_code == 200
        listed = staff.get(reverse("guides:list")).content.decode()
        assert f'data-guide="{guide.slug}"' in listed and f'data-state="{state}"' in listed
        # The author can't edit or delete it while it's down, and nobody can report it.
        assert signed_in(author).get(reverse("guides:edit", args=[guide.slug])).status_code == 404
        reporter = signed_in(make_member(f"r-{state}"))
        assert reporter.get(reverse("reports:create", args=["guide", guide.pk])).status_code == 404


def test_a_guide_is_reported_reviewed_and_hidden_like_a_showcase(db):
    from moderation import services as moderation
    from reports.models import Report

    author = make_member("ada")
    guide = write(author)
    reporter = signed_in(make_member("bob"))
    url = reverse("reports:create", args=["guide", guide.pk])
    assert guide.title in reporter.get(url).content.decode()
    reporter.post(url, {"reason": "spam"})
    assert Report.objects.filter(guide=guide).count() == 1
    assert "data-reported" in reporter.get(guide.get_absolute_url()).content.decode()
    # Your own guide isn't yours to report.
    assert signed_in(author).get(url).status_code == 404

    moderator = make_moderator()
    client = signed_in(moderator)
    queue = client.get(reverse("moderation:queue")).content.decode()
    review = reverse("moderation:content", args=["guide", guide.pk])
    assert review in queue and "Guide" in queue
    page = client.get(review).content.decode()
    assert "data-guide-body" in page and "<h3>Wire it</h3>" in page
    assert review in client.get(guide.get_absolute_url()).content.decode()  # Moderate link

    moderation.act_on_content(moderator, guide, "hide", "spam")
    guide.refresh_from_db()
    assert guide.state == Visibility.HIDDEN
    assert Client().get(guide.get_absolute_url()).status_code == 404
    moderation.act_on_content(moderator, guide, "restore", "other")
    assert Client().get(guide.get_absolute_url()).status_code == 200


def test_the_admin_is_read_only(admin_client):
    guide = write(make_member())
    assert admin_client.get(reverse("admin:guides_guide_changelist")).status_code == 200
    assert admin_client.get(reverse("admin:guides_guide_add")).status_code == 403
    page = admin_client.get(reverse("admin:guides_guide_change", args=[guide.pk]))
    assert page.status_code == 200 and 'name="title"' not in page.content.decode()


def test_the_rail_and_the_footer_lead_to_guides(client):
    html = client.get(reverse("guides:list")).content.decode()
    rail = html[html.index('id="app-rail"') :]
    assert f'href="{reverse("guides:list")}" class="app-rail-link" aria-current="page"' in rail
    home = client.get(reverse("marketing:home")).content.decode()
    assert f'href="{reverse("guides:list")}"' in home
