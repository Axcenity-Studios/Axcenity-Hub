"""Guides in headless Chromium: the list and a guide's page at 360 and 1280 px, dark and light,
with no sideways scroll (a long Luau line and a wide table scroll inside their own boxes);
choosing a topic swaps the list in place with the address following; writing a guide through
the form; the list's form without JavaScript. Screenshots go to screenshots/guides/."""

import os
from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.utils import timezone

from guides.models import Guide

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.browser

PASSWORD = "a-Long-pass-7731"
ROWS = "document.querySelectorAll('#guide-list [data-guide]').length"
BODY = """## Wire the blocks

Connect **When touched** to **Spawn decal**, then press **F5**.

```luau
local part = script.Parent
part.Touched:Connect(function(otherPart) workspace:SpawnDecal(otherPart.Position, "a-very-long-decal-name-that-runs-past-a-phone") end)
```

| Block | Luau | Where it runs | Notes on the long column that keeps going |
|---|---|---|---|
| When touched | `part.Touched:Connect` | Server | Fires for every part that touches it |
"""


def make_member(username: str, **extra):
    email = f"{username}@example.com"
    user = get_user_model().objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    return user


def fill() -> Guide:
    """Five guides by ada and an official one by staff, a day apart; three about scripting.
    Returns the official one."""
    ada = make_member("ada")
    staff = make_member("staff", is_staff=True)
    topics = ["scripting", "terrain", "scripting", "animation", "scripting"]
    for n, topic in enumerate(topics):
        guide = Guide.objects.create(
            author=ada, title=f"Guide {n}", slug=f"guide-{n}", topic=topic,
            summary=f"What guide {n} teaches.", body=BODY,
        )  # fmt: skip
        Guide.objects.filter(pk=guide.pk).update(created=timezone.now() - timedelta(days=2 + n))
    return Guide.objects.create(
        author=staff, title="Your first place", slug="your-first-place", topic="getting-started",
        summary="Make a place and test it with F5.", body=BODY, official=True,
    )  # fmt: skip


def sign_in(page, username="grace") -> None:
    page.fill("input[name=login]", f"{username}@example.com")
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")


def fits(page, width: int) -> None:
    """No sideways scroll, and nothing past a panel's edge."""
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert page.evaluate(
        "[...document.querySelectorAll('.pj-panel, .doc-code, .doc-table, .gd-badge')]"
        ".every(box => box.getBoundingClientRect().right <= innerWidth + 0.5)"
    )


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("width", [360, 1280])
def test_the_list_filters_by_topic_in_place_and_a_guide_fits(open_home, width, scheme):
    official = fill()
    page, errors = open_home(path="/guides/", width=width, scheme=scheme)
    page.wait_for_function(f"{ROWS} === 6")
    fits(page, width)
    page.screenshot(path=f"screenshots/guides/list-{width}-{scheme}.png", full_page=True)

    page.evaluate(
        "window.__noReload = 1; window.__loads = 0;"
        "document.addEventListener('htmx:load', () => window.__loads++)"
    )
    page.select_option("#guide-list-topic", "scripting")
    page.wait_for_url("**/guides/?topic=scripting")
    page.wait_for_function(f"{ROWS} === 3")
    assert page.inner_text("#guide-list-status") == "3 guides"
    assert page.evaluate("window.__noReload") == 1

    page.select_option("#guide-list-topic", "getting-started")
    page.wait_for_function(f"{ROWS} === 1")
    page.click(f'[data-guide="{official.slug}"] a')
    page.wait_for_url(f"**{official.get_absolute_url()}")
    fits(page, width)
    assert page.inner_text("[data-official]").startswith("OFFICIAL")
    # The Luau is in the editor's colours, and the long line scrolls inside its box.
    assert page.locator(".luau-keyword").count() > 0
    page.screenshot(path=f"screenshots/guides/detail-{width}-{scheme}.png", full_page=True)
    assert errors == []


def test_a_member_writes_a_guide_through_the_form(open_home):
    make_member("grace")
    page, errors = open_home(path="/accounts/login/?next=/guides/new/", width=1280)
    sign_in(page)
    page.wait_for_url("**/guides/new/")
    assert page.locator("#id_official").count() == 0
    page.fill("#id_title", "Decals on touch")
    page.fill("#id_summary", "Wire two blocks and read their Luau.")
    page.select_option("#id_topic", "blocks")
    page.fill("#id_body", BODY + "\n<script>window.__pwned = 1</script>\n")
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/guides/decals-on-touch/")
    assert page.evaluate("window.__pwned") is None
    assert "<script>window.__pwned = 1</script>" in page.inner_text("[data-guide-body]")
    assert page.inner_text("[data-community]").startswith("COMMUNITY")
    assert errors == []


def test_staff_with_the_permission_write_an_official_guide(open_home):
    staff = make_member("grace", is_staff=True)
    staff.user_permissions.add(Permission.objects.get(codename="publish_official"))
    page, errors = open_home(path="/accounts/login/?next=/guides/new/", width=1280)
    sign_in(page)
    page.wait_for_url("**/guides/new/")
    page.fill("#id_title", "Your first place")
    page.fill("#id_summary", "Make a place and test it.")
    page.select_option("#id_topic", "getting-started")
    page.fill("#id_body", BODY)
    page.check("#id_official")
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/guides/your-first-place/")
    assert page.locator("[data-official]").count() == 1
    assert errors == []


def test_the_list_works_without_javascript(open_home):
    fill()
    page, errors = open_home(path="/guides/", width=1280, java_script_enabled=False)
    page.select_option("#guide-list-topic", "terrain")
    page.click(".ls-controls button[type=submit]")
    page.wait_for_url("**/guides/?**topic=terrain**")
    assert page.locator("#guide-list [data-guide]").count() == 1
