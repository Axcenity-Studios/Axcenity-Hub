"""Restricted accounts (Phase 15): blocked from every create action while the restriction
is in force, through the services and the pages (test-first); the gate's other sides."""

import itertools
from datetime import timedelta
from io import BytesIO

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.access import AccountRestricted
from forums import services as forums
from forums.models import Comment, ForumPost, Rating
from guides import services as guides
from guides.models import Guide
from moderation import services
from projects import services as projects
from projects.models import Project
from reports import bugs
from reports import services as reporting
from reports.models import BugReport, Report
from showcases import images
from showcases import services as showcases
from showcases.models import Like, Showcase

User = get_user_model()
PASSWORD = "correct-horse-battery-staple-42"
names = itertools.count(1)


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


def make_member(username="ada", *, verified: bool = True, **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def make_moderator(username="mo"):
    user = make_member(username, is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="moderate"))
    return User.objects.get(pk=user.pk)


def signed_in(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def image_file() -> SimpleUploadedFile:
    out = BytesIO()
    Image.new("RGB", (1280, 720), "#3366aa").save(out, "PNG")
    return SimpleUploadedFile("shot.png", out.getvalue(), content_type="image/png")


@pytest.fixture
def others(db):
    """Someone else's post and showcase, to comment on, rate, like and report."""
    olive = make_member("olive")
    post = ForumPost.objects.create(author=olive, title="Door scripts", body="How?")
    showcase = showcases.create_showcase(
        olive, title="A lit hall", description="Reflections.", image=images.process(image_file())
    )
    return {"post": post, "showcase": showcase}


# ---------- Every create action is blocked while restricted (TDD) ----------

GUIDE = {"title": "Decals", "summary": "On touch.", "topic": "scripting", "body": "Wire it."}

# Each create action: (by its service, by its page, what it creates).
ACTIONS = {
    "post": (
        lambda user, o: forums.create_post(user, title="Hello", body="World"),
        lambda client, o: client.post(reverse("forums:create"), {"title": "Hi", "body": "All"}),
        ForumPost.objects.count,
    ),
    "comment": (
        lambda user, o: forums.add_comment(user, o["post"], body="Try Touched"),
        lambda client, o: client.post(
            reverse("forums:comment_create", args=[o["post"].pk]), {"body": "Try Touched"}
        ),
        Comment.objects.count,
    ),
    "rate": (
        lambda user, o: forums.rate_post(user, o["post"], 4),
        lambda client, o: client.post(reverse("forums:rate", args=[o["post"].pk]), {"score": "4"}),
        Rating.objects.count,
    ),
    "showcase": (
        lambda user, o: showcases.create_showcase(
            user, title="Graybox", description="Before.", image=images.process(image_file())
        ),
        lambda client, o: client.post(
            reverse("showcases:create"),
            {"title": "Graybox", "description": "Before.", "image": image_file(), "tags": ""},
        ),
        Showcase.objects.count,
    ),
    "like": (
        lambda user, o: showcases.like(user, o["showcase"]),
        lambda client, o: client.post(
            reverse("showcases:like", args=[o["showcase"].slug]), {"action": "like"}
        ),
        Like.objects.count,
    ),
    "guide": (
        lambda user, o: guides.create_guide(user, **GUIDE),
        lambda client, o: client.post(reverse("guides:create"), GUIDE),
        Guide.objects.count,
    ),
    "project": (
        lambda user, o: projects.create_project(user, name=f"Space Game {next(names)}"),
        lambda client, o: client.post(
            reverse("projects:create"), {"name": f"Space Game {next(names)}", "description": ""}
        ),
        Project.objects.count,
    ),
    "bug report": (
        lambda user, o: bugs.submit(
            user, project=None, kind="feedback", title="Idea", description="Dock the Console."
        ),
        lambda client, o: client.post(
            reverse("reports:bug_create"),
            {"about": "engine", "kind": "feedback", "title": "Idea", "description": "Dock it."},
        ),
        BugReport.objects.count,
    ),
    "content report": (
        lambda user, o: reporting.report_content(user, o["post"], reason="spam"),
        lambda client, o: client.post(
            reverse("reports:create", args=["post", o["post"].pk]), {"reason": "spam"}
        ),
        Report.objects.count,
    ),
}


@pytest.mark.django_db
@pytest.mark.parametrize("action", ACTIONS)
def test_a_restricted_member_creates_nothing_until_the_restriction_is_lifted_or_runs_out(
    action, others
):
    by_service, by_page, created = ACTIONS[action]
    moderator, rex = make_moderator(), make_member("rex")
    services.restrict(moderator, rex, "Spamming the forums", duration="week")
    before = created()

    # Restricted: the service refuses, and the page sends them to their standing.
    with pytest.raises(AccountRestricted):
        by_service(rex, others)
    response = by_page(signed_in(rex), others)
    assert response.status_code == 302
    assert response["Location"] == reverse("moderation:standing")
    assert created() == before

    # Lifted: allowed again.
    services.lift(moderator, rex, "Appeal accepted")
    by_service(rex, others)
    assert created() == before + 1

    # Run out (a day's restriction two days ago): allowed, through the page too.
    ola = make_member("ola")
    services.restrict(
        moderator, ola, "Spamming", duration="day", now=timezone.now() - timedelta(days=2)
    )
    response = by_page(signed_in(ola), others)
    assert response.status_code == 302
    assert response["Location"] != reverse("moderation:standing")
    assert created() == before + 2


# ---------- The gate's other sides ----------


@pytest.fixture
def rex(db):
    """A member restricted for a week, with their own post, comment, rating and like."""
    moderator, rex = make_moderator(), make_member("rex")
    return {"moderator": moderator, "rex": rex}


def restrict(moderator, member, duration="week"):
    return services.restrict(moderator, member, "Spamming the forums", duration=duration)


def test_the_create_pages_send_a_restricted_member_to_their_standing_saying_why(rex, others):
    restriction = restrict(rex["moderator"], rex["rex"])
    client = signed_in(rex["rex"])
    for url in (
        "/forums/new/",
        "/showcases/new/",
        "/guides/new/",
        "/projects/new/",
        "/reports/bugs/new/",
        f"/reports/post/{others['post'].pk}/",
    ):
        response = client.get(url)
        assert response.status_code == 302 and response["Location"] == "/moderation/standing/", url
    body = client.get("/forums/new/", follow=True).content.decode()
    assert f"Your account is restricted until {services.when(restriction.until)}" in body
    assert "Spamming the forums" in body


def test_an_htmx_request_from_a_restricted_member_loads_their_standing_in_full(rex, others):
    restrict(rex["moderator"], rex["rex"])
    response = signed_in(rex["rex"]).post(
        reverse("forums:comment_create", args=[others["post"].pk]),
        {"body": "Hi"},
        headers={"HX-Request": "true"},
    )
    assert response["HX-Redirect"] == "/moderation/standing/"
    assert not Comment.objects.exists()


def test_an_unverified_restricted_member_is_asked_to_verify_first(rex):
    unverified = make_member("una", verified=False)
    restrict(rex["moderator"], unverified)
    response = signed_in(unverified).post(reverse("forums:create"), {"title": "Hi", "body": "x"})
    assert response["Location"].startswith(reverse("accounts:verify_email"))


def test_a_restriction_that_begins_mid_request_is_still_refused_by_the_service(rex, monkeypatch):
    from accounts import access

    real, calls = access.restriction_message, []

    def late(user):  # the page's check passes; the service's, a moment later, doesn't
        calls.append(user)
        return "" if len(calls) == 1 else real(user)

    monkeypatch.setattr(access, "restriction_message", late)
    restrict(rex["moderator"], rex["rex"])
    response = signed_in(rex["rex"]).post(reverse("forums:create"), {"title": "Hi", "body": "x"})
    assert response.status_code == 302 and response["Location"] == "/moderation/standing/"
    assert not ForumPost.objects.exists() and len(calls) == 2


def test_a_restricted_member_still_reads_and_deletes_their_own_contributions(rex, others):
    member = rex["rex"]
    post = forums.create_post(member, title="Mine", body="Body")
    comment = forums.add_comment(member, others["post"], body="Mine too")
    forums.rate_post(member, others["post"], 3)
    showcases.like(member, others["showcase"])
    restrict(rex["moderator"], member)
    client = signed_in(member)
    for url in ("/forums/", others["post"].get_absolute_url(), "/showcases/", "/projects/"):
        assert client.get(url).status_code == 200, url
    assert client.post(reverse("forums:comment_delete", args=[comment.pk])).status_code == 302
    assert client.post(reverse("forums:delete", args=[post.pk])).status_code == 302
    assert not Comment.objects.exists() and not ForumPost.objects.filter(author=member).exists()
    # The rate and like pages are gated whole, as for an unverified member: taking a rating
    # or like back goes through the services, which never gate it.
    rate = client.post(reverse("forums:rate", args=[others["post"].pk]), {"score": "clear"})
    assert rate["Location"] == "/moderation/standing/"
    forums.clear_rating(member, others["post"])
    showcases.unlike(member, others["showcase"])
    assert not Rating.objects.exists() and not Like.objects.exists()


def test_a_restricted_member_cant_edit_invite_or_comment_on_reports_either(rex):
    from projects import teams

    member = rex["rex"]
    post = forums.create_post(member, title="Mine", body="Body")
    project = projects.create_project(member, name="Space Game")
    report = bugs.submit(member, project=None, kind="feedback", title="Idea", description="x")
    make_member("dan")
    restrict(rex["moderator"], member)
    for act in (
        lambda: forums.edit_post(member, post, title="Spam", body="Spam"),
        lambda: teams.invite(member, project, "dan", "viewer"),
        lambda: bugs.comment(member, report, "Spam"),
    ):
        with pytest.raises(AccountRestricted):
            act()
    client = signed_in(member)
    assert client.get(reverse("forums:edit", args=[post.pk]))["Location"] == "/moderation/standing/"
    response = client.post(reverse("reports:bug_comment", args=[report.pk]), {"body": "Spam"})
    assert response["Location"] == "/moderation/standing/"


def test_the_restriction_message_names_its_end_or_says_until_lifted(rex):
    from accounts.access import restriction_message

    member = rex["rex"]
    assert restriction_message(member) == ""
    restriction = restrict(rex["moderator"], member, duration="day")
    assert services.when(restriction.until) in restriction_message(member)
    restrict(rex["moderator"], member, duration="indefinite")
    assert "until a moderator lifts it" in restriction_message(member)
