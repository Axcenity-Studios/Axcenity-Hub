"""The automatic moderation rules (Phase 15B): mass reporting, content hidden after many
reporters, and repeat offenders (all test-first)."""

from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.utils import timezone

from accounts.access import AccountRestricted
from forums.models import ForumPost
from moderation import automatic, services
from moderation.models import ModerationAction
from reports import services as reporting
from reports.models import Report

User = get_user_model()
PASSWORD = "correct-horse-battery-staple-42"


def make_member(username="ada", *, verified: bool = True, **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def make_posts(author, count: int, prefix="Post") -> list[ForumPost]:
    return [
        ForumPost.objects.create(author=author, title=f"{prefix} {n}", body="Body")
        for n in range(count)
    ]


# ---------- Mass reporting (TDD) ----------


@pytest.mark.django_db
def test_filing_ten_reports_within_an_hour_restricts_the_reporter_for_a_day():
    olive = make_member("olive")
    posts = make_posts(olive, 12)
    rex, old, sam = make_member("rex"), make_member("old"), make_member("sam", is_staff=True)

    # Nine within the hour: nothing happens.
    for post in posts[:9]:
        reporting.report_content(rex, post, reason="spam")
    assert services.active_restriction(rex) is None

    # The tenth: restricted for a day, automatically, and the next report is refused.
    reporting.report_content(rex, posts[9], reason="spam")
    restriction = services.active_restriction(rex)
    assert restriction is not None
    assert restriction.automatic and restriction.actor_id is None
    assert restriction.actor_name == "Automatic"
    assert restriction.reason  # names the rule
    assert (
        restriction.until - restriction.created == automatic.MASS_RESTRICTION == timedelta(days=1)
    )
    with pytest.raises(AccountRestricted):
        reporting.report_content(rex, posts[10], reason="spam")
    assert Report.objects.filter(reporter=rex).count() == 10

    # Nine reports more than an hour old don't count towards the tenth.
    for post in posts[:9]:
        reporting.report_content(old, post, reason="spam")
    Report.objects.filter(reporter=old).update(created=timezone.now() - timedelta(minutes=61))
    reporting.report_content(old, posts[9], reason="spam")
    assert services.active_restriction(old) is None

    # Admins are never restricted automatically.
    for post in posts[:11]:
        reporting.report_content(sam, post, reason="spam")
    assert services.active_restriction(sam) is None
    reporters = [rex.pk, old.pk, sam.pk]
    restricted = ModerationAction.objects.filter(automatic=True, kind="restrict")
    assert restricted.filter(member_id__in=reporters).count() == 1


# ---------- Many reporters: hidden, and still on the queue (TDD) ----------


def make_moderator(username="mo"):
    from django.contrib.auth.models import Permission

    user = make_member(username, is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="moderate"))
    return User.objects.get(pk=user.pk)


@pytest.mark.django_db
def test_content_three_members_report_within_a_day_is_hidden_and_waits_for_a_moderator():
    olive = make_member("olive")
    hot, stale, decided = make_posts(olive, 3)
    a, b, c, d = (make_member(name) for name in "abcd")

    # Two reporters: still visible. The third, within 24 hours: hidden automatically.
    reporting.report_content(a, hot, reason="spam")
    reporting.report_content(b, hot, reason="abuse")
    hot.refresh_from_db()
    assert hot.state == "visible"
    reporting.report_content(c, hot, reason="spam")
    hot.refresh_from_db()
    assert hot.state == "hidden"
    entry = ModerationAction.objects.get(kind="hide", object_id=hot.pk)
    assert entry.automatic and entry.actor_id is None and entry.reason
    assert (entry.from_state, entry.to_state, entry.member_id) == ("visible", "hidden", olive.pk)
    # It stays on the queue with its three reports, for a moderator to remove or restore.
    [item] = [item for item in services.queue() if item.content.pk == hot.pk]
    assert item.count == 3
    assert services.available_actions(hot) == ["remove", "restore", "dismiss"]

    # Reports older than 24 hours don't count.
    reporting.report_content(a, stale, reason="spam")
    reporting.report_content(b, stale, reason="spam")
    Report.objects.filter(object_id=stale.pk).update(created=timezone.now() - timedelta(hours=25))
    reporting.report_content(c, stale, reason="spam")
    stale.refresh_from_db()
    assert stale.state == "visible"

    # Only reports since a moderator last decided count: restored, it needs three new ones.
    for reporter in (a, b, c):
        reporting.report_content(reporter, decided, reason="spam")
    services.act_on_content(make_moderator(), decided, "restore", "Not spam: a real question")
    reporting.report_content(d, decided, reason="spam")
    decided.refresh_from_db()
    assert decided.state == "visible"
    assert ModerationAction.objects.filter(automatic=True).count() == 2


# ---------- Repeat offenders (TDD) ----------


def hide_by_reports(post, reporters, *, now=None):
    """Three members report `post`, so it's hidden automatically (at `now`)."""
    for reporter in reporters:
        reporting.report_content(reporter, post, reason="spam", now=now)
    post.refresh_from_db()
    assert post.state == "hidden"


@pytest.mark.django_db
def test_three_automatic_hides_within_a_week_restrict_the_author_for_a_week():
    olive, oscar, sam = (
        make_member("olive"),
        make_member("oscar"),
        make_member("sam", is_staff=True),
    )
    trio = {name: [make_member(f"{name}{n}") for n in range(3)] for name in ("o", "s", "x")}

    # Two hidden, then one of them restored by a moderator: it no longer counts.
    first, restored, third, fourth = make_posts(olive, 4)
    hide_by_reports(first, trio["o"])
    hide_by_reports(restored, trio["o"])
    services.act_on_content(make_moderator(), restored, "restore", "A fair post")
    hide_by_reports(third, trio["o"])
    assert services.active_restriction(olive) is None

    # The third that counts: restricted for 7 days, automatically.
    hide_by_reports(fourth, trio["o"])
    restriction = services.active_restriction(olive)
    assert restriction is not None and restriction.automatic and restriction.actor_id is None
    assert restriction.reason
    assert restriction.until - restriction.created == automatic.REPEAT_RESTRICTION
    assert automatic.REPEAT_RESTRICTION == timedelta(days=7)

    # Hides more than 7 days old don't count.
    week_ago = timezone.now() - timedelta(days=8)
    old_one, old_two, new = make_posts(oscar, 3, prefix="Oscar")
    hide_by_reports(old_one, trio["s"], now=week_ago)
    hide_by_reports(old_two, trio["s"], now=week_ago)
    hide_by_reports(new, trio["s"])
    assert services.active_restriction(oscar) is None

    # An admin's content is hidden like anyone's, but they're never restricted automatically.
    for post in make_posts(sam, 3, prefix="Sam"):
        hide_by_reports(post, trio["x"])
    assert services.active_restriction(sam) is None
    assert ModerationAction.objects.filter(automatic=True, kind="restrict").count() == 1


# ---------- How automatic actions show ----------


def signed_in(user):
    from django.test import Client

    client = Client()
    client.force_login(user)
    return client


@pytest.mark.django_db
def test_automatic_actions_show_as_automatic_in_the_log_queue_and_standing():
    olive, mo = make_member("olive"), make_moderator()
    posts = make_posts(olive, 3)
    trio = [make_member(f"r{n}") for n in range(3)]
    for post in posts:
        hide_by_reports(post, trio)
    log = signed_in(mo).get("/moderation/log/").content.decode()
    assert "Automatic hid the post “Post 0”" in log and "Automatic restricted @olive" in log
    assert "reported by 3 different members within 24 hours" in log
    queue = signed_in(mo).get("/moderation/").content.decode()
    assert queue.count('data-state="hidden"') >= 3  # still waiting for a moderator
    standing = signed_in(olive).get("/moderation/standing/").content.decode()
    assert "Your post “Post 0” was hidden automatically" in standing
    assert "Your account was restricted automatically until" in standing
    assert "A moderator hid" not in standing and "A moderator restricted" not in standing


@pytest.mark.django_db
def test_a_moderator_lifts_an_automatic_restriction_like_any_other():
    olive, mo = make_member("olive"), make_moderator()
    trio = [make_member(f"r{n}") for n in range(3)]
    for post in make_posts(olive, 3):
        hide_by_reports(post, trio)
    assert services.active_restriction(olive).automatic
    services.lift(mo, olive, "Brigaded: the posts were fine")
    assert services.active_restriction(olive) is None


@pytest.mark.django_db
def test_reports_by_deleted_members_and_feedback_dont_count():
    olive = make_member("olive")
    [post] = make_posts(olive, 1)
    a, b, c = (make_member(name) for name in "abc")
    reporting.report_content(a, post, reason="spam")
    reporting.report_content(b, post, reason="spam")
    a.delete()
    reporting.report_content(c, post, reason="spam")
    post.refresh_from_db()
    assert post.state == "visible"  # two reporters left
    Report.objects.create(
        reporter=make_member("d"), kind=Report.Kind.FEEDBACK, reason="other", target=post
    )
    automatic.after_report(Report.objects.get(kind="feedback"))
    post.refresh_from_db()
    assert post.state == "visible"
