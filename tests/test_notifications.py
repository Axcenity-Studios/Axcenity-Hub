"""Notifications (Phase 15B): reporters hear that their report arrived and what happened to
the content, never what happened to its author; the bell, the list and marking read."""

from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client
from django.utils import timezone

from forums.models import ForumPost
from moderation import services
from notifications import services as notifying
from notifications.models import Notification
from reports import services as reporting

User = get_user_model()
PASSWORD = "correct-horse-battery-staple-42"


def make_member(username="ada", **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    return user


def make_moderator(username="mo"):
    user = make_member(username, is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="moderate"))
    return User.objects.get(pk=user.pk)


def signed_in(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def texts(user) -> list[str]:
    return list(
        Notification.objects.filter(recipient=user).order_by("pk").values_list("text", flat=True)
    )


@pytest.fixture
def scene(db):
    olive = make_member("olive")
    post = ForumPost.objects.create(author=olive, title="Free robux", body="Click.")
    return {"olive": olive, "post": post, "mo": make_moderator(), "rita": make_member("rita")}


def test_a_reporter_hears_their_report_arrived(scene):
    reporting.report_content(scene["rita"], scene["post"], reason="spam")
    [note] = Notification.objects.filter(recipient=scene["rita"])
    assert note.kind == "report_received" and note.unread
    assert "Thanks for reporting the post “Free robux”" in note.text
    assert note.url == scene["post"].get_absolute_url()
    assert not Notification.objects.filter(recipient=scene["olive"]).exists()  # never the author


@pytest.mark.parametrize(
    ("action", "words", "linked"),
    [
        ("hide", "and hid it while they look into it.", False),
        ("remove", "and removed it for breaking the rules.", False),
        ("dismiss", "found it doesn't break the rules, so it stays up.", True),
    ],
)
def test_each_reporter_hears_what_a_moderator_decided(scene, action, words, linked):
    ola = make_member("ola")
    for reporter in (scene["rita"], ola):
        reporting.report_content(reporter, scene["post"], reason="spam")
    services.act_on_content(scene["mo"], scene["post"], action, "Reviewed")
    for reporter in (scene["rita"], ola):
        note = Notification.objects.filter(recipient=reporter, kind="report_update").get()
        assert words in note.text and "“Free robux”" in note.text
        assert bool(note.url) is linked
    assert not Notification.objects.filter(recipient=scene["olive"]).exists()


def test_a_hide_then_a_final_decision_tells_reporters_twice_and_later_ones_only_once(scene):
    rita, mo, post = scene["rita"], scene["mo"], scene["post"]
    reporting.report_content(rita, post, reason="spam")
    services.act_on_content(mo, post, "hide", "Looking")
    services.act_on_content(mo, post, "remove", "Spam")
    assert [t.split(", and ")[-1] for t in texts(rita)[1:]] == [
        "hid it while they look into it.",
        "removed it for breaking the rules.",
    ]
    services.act_on_content(mo, post, "restore", "Changed my mind")
    assert len(texts(rita)) == 3  # settled already: not told again


def test_reporters_never_hear_about_warnings_or_restrictions(scene):
    reporting.report_content(scene["rita"], scene["post"], reason="spam")
    services.warn(scene["mo"], scene["olive"], "Spam", content=scene["post"])
    services.restrict(scene["mo"], scene["olive"], "Spam", duration="week")
    assert len(texts(scene["rita"])) == 1
    for text in Notification.objects.values_list("text", flat=True):
        assert "warn" not in text.lower() and "restrict" not in text.lower()


def test_reporters_hear_when_content_is_hidden_automatically(scene):
    reporters = [make_member(name) for name in ("a", "b", "c")]
    for reporter in reporters:
        reporting.report_content(reporter, scene["post"], reason="spam")
    for reporter in reporters:
        assert "was hidden automatically after several members reported it" in texts(reporter)[-1]
    services.act_on_content(scene["mo"], scene["post"], "remove", "Spam")
    assert all("removed it" in texts(reporter)[-1] for reporter in reporters)


def test_a_deleted_reporter_is_skipped(scene):
    reporting.report_content(scene["rita"], scene["post"], reason="spam")
    scene["rita"].delete()
    services.act_on_content(scene["mo"], scene["post"], "hide", "Spam")
    assert not Notification.objects.filter(kind="report_update").exists()


def test_the_bell_counts_unread_and_the_list_marks_them_read(scene):
    rita = scene["rita"]
    client = signed_in(rita)
    body = client.get("/projects/").content.decode()
    assert "data-bell" in body and "data-bell-count" not in body
    reporting.report_content(rita, scene["post"], reason="spam")
    services.act_on_content(scene["mo"], scene["post"], "dismiss", "Fine")
    body = client.get("/projects/").content.decode()
    assert "data-bell-count>2<" in body and 'aria-label="Notifications, 2 unread"' in body
    page = client.get("/notifications/").content.decode()
    assert page.count("data-unread-item") == 2 and "data-mark-read" in page
    assert page.index("stays up") < page.index("Thanks for reporting")  # newest first
    client.post("/notifications/read/")
    assert notifying.unread_count(rita) == 0
    page = client.get("/notifications/").content.decode()
    assert "data-unread-item" not in page and "data-mark-read" not in page


def test_notifications_are_private_members_only_and_marking_needs_csrf(scene):
    reporting.report_content(scene["rita"], scene["post"], reason="spam")
    assert (
        "Thanks for reporting"
        not in signed_in(scene["olive"]).get("/notifications/").content.decode()
    )
    assert "/accounts/login/" in Client().get("/notifications/")["Location"]
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(scene["rita"])
    assert strict.post("/notifications/read/").status_code == 403
    assert notifying.unread_count(scene["rita"]) == 1
    assert signed_in(scene["rita"]).get("/notifications/read/").status_code == 405


def test_titles_are_escaped_and_long_ones_cut(scene):
    hostile = ForumPost.objects.create(author=scene["olive"], title="<script>x</script>", body=".")
    reporting.report_content(scene["rita"], hostile, reason="spam")
    page = signed_in(scene["rita"]).get("/notifications/").content.decode()
    assert "<script>x</script>" not in page and "&lt;script&gt;" in page
    note = notifying.notify(scene["rita"], "y" * 1000, kind="report_update")
    assert len(note.text) == Notification.TEXT_MAX


def test_the_list_pages_by_twenty_and_an_empty_list_says_so(scene):
    client = signed_in(scene["rita"])
    assert "Nothing yet" in client.get("/notifications/").content.decode()
    for n in range(21):
        notifying.notify(
            scene["rita"],
            f"Note {n}",
            kind="report_update",
            now=timezone.now() - timedelta(minutes=n),
        )
    first = client.get("/notifications/").content.decode()
    assert first.count("data-notification=") == 20 and "Page 1 of 2" in first
    assert client.get("/notifications/?page=2").content.decode().count("data-notification=") == 1
