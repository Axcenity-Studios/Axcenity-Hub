"""Moderation in headless Chromium: a moderator reviews the queue, hides a reported post and
restricts its author; the author sees the banner and their standing. At 360 and 1280 px,
dark and light, with no sideways scroll. Screenshots go to screenshots/moderation/."""

import os

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission

from forums.models import ForumPost
from moderation.models import ModerationAction
from reports.models import Report

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.browser

PASSWORD = "a-Long-pass-7731"


def make_member(username: str, **extra):
    email = f"{username}@example.com"
    user = get_user_model().objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    return user


def fill() -> ForumPost:
    """A moderator, a spammer's post reported twice, and a second reported post."""
    moderator = make_member("mo", is_staff=True)
    moderator.user_permissions.add(Permission.objects.get(codename="moderate"))
    spammer, rita, ola = make_member("spammer"), make_member("rita"), make_member("ola")
    post = ForumPost.objects.create(
        author=spammer,
        title="Free robux for anyone who follows this link, every single day of the week",
        body="Click the link.",
    )
    other = ForumPost.objects.create(author=spammer, title="Door scripts", body="Off topic.")
    Report.objects.create(reporter=rita, reason=Report.Reason.SPAM, target=post)
    Report.objects.create(reporter=ola, reason=Report.Reason.ABUSE, target=post)
    Report.objects.create(reporter=rita, reason=Report.Reason.OFF_TOPIC, target=other)
    return post


def sign_in(page, username: str) -> None:
    page.fill("input[name=login]", f"{username}@example.com")
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")


def fits(page, width: int) -> None:
    """No sideways scroll and nothing past a panel's edge."""
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert page.evaluate(
        "[...document.querySelectorAll('.pj-panel, .app-panel, .app-notice, select, textarea')]"
        ".every(box => box.getBoundingClientRect().right <= innerWidth + 0.5)"
    )


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("width", [360, 1280])
def test_a_moderator_hides_a_post_and_restricts_its_author_who_sees_their_standing(
    open_home, width, scheme
):
    post = fill()
    shots = f"screenshots/moderation/{{}}-{width}-{scheme}.png"
    page, errors = open_home(path="/accounts/login/?next=/moderation/", width=width, scheme=scheme)
    sign_in(page, "mo")
    page.wait_for_url("**/moderation/")
    assert page.locator("[data-review]").count() == 2
    fits(page, width)
    page.screenshot(path=shots.format("queue"), full_page=True)

    page.locator(f"[data-item=post-{post.pk}] [data-review]").click()
    page.wait_for_selector("[data-act-form]")
    fits(page, width)
    page.screenshot(path=shots.format("review"), full_page=True)
    page.click("[data-act-form] button[type=submit]")  # no action, no reason
    page.wait_for_selector("[data-act-form] [aria-invalid=true]")
    page.check("input[name=action][value=hide]")
    page.fill("[data-act-form] textarea[name=reason]", "Spam links to a scam site.")
    page.click("[data-act-form] button[type=submit]")
    page.wait_for_selector("text=Hid the post.")
    assert page.locator("[data-history] [data-action=hide]").count() == 1

    page.click("[data-author]")
    page.wait_for_selector("[data-restrict-form]")
    page.select_option("select[name=duration]", "week")
    page.fill("[data-restrict-form] textarea[name=reason]", "Second spam run this week.")
    page.click("[data-restrict-form] button[type=submit]")
    page.wait_for_selector("[data-lift-form]")
    fits(page, width)
    page.screenshot(path=shots.format("member"), full_page=True)
    assert list(ModerationAction.objects.values_list("kind", flat=True).order_by("pk")) == [
        "hide",
        "restrict",
    ]
    page.goto(page.url.split("/moderation/")[0] + "/moderation/")
    assert page.locator("[data-review]").count() == 1
    assert errors == []

    author, author_errors = open_home(
        path="/accounts/login/?next=/forums/new/", width=width, scheme=scheme
    )
    sign_in(author, "spammer")
    author.wait_for_url("**/moderation/standing/")
    author.wait_for_selector("[data-restriction-reason] >> text=Second spam run this week.")
    assert author.locator("text=A moderator hid your post").count() == 1
    fits(author, width)
    author.screenshot(path=shots.format("standing"), full_page=True)
    author.goto(author.url.split("/moderation/")[0] + "/projects/")
    author.wait_for_selector("[data-standing-notice=restricted]")
    fits(author, width)
    assert author_errors == []
