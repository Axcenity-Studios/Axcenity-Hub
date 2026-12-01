"""The Toolbox's chrome on the Hub's pages, in headless Chromium: the app shell's sidebar
collapses to the icon strip and back (its tooltips, its choice kept across pages and shared
with the Toolbox), the scroll ruler follows the window on the app shell and the marketing
pages, and the faint mark sits behind the page. At 360, 1280 and 1600 px, dark and light.
Screenshots go to screenshots/chrome/."""

import os

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model

from forums.models import ForumPost

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.browser

PASSWORD = "a-Long-pass-7731"
WIDTH = "document.getElementById('app-rail').getBoundingClientRect().width"


def make_member(username: str):
    email = f"{username}@example.com"
    user = get_user_model().objects.create_user(username, email, PASSWORD)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    return user


def fill_forum(count=30):
    ada = make_member("ada")
    for n in range(count):
        ForumPost.objects.create(author=ada, title=f"Post {n}", body="Doors and Touched. " * 20)


def settled(page, width: float) -> None:
    page.wait_for_function(f"Math.abs({WIDTH} - {width}) < 1")


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_sidebar_collapses_to_its_icon_strip_and_remembers(open_home, scheme):
    fill_forum(3)
    page, errors = open_home(path="/forums/", width=1280, scheme=scheme)
    settled(page, 256)
    assert page.get_attribute("#rail-toggle", "aria-expanded") == "true"
    assert page.locator(".app-rail .side-watermark").count() == 1
    page.screenshot(path=f"screenshots/chrome/sidebar-open-{scheme}.png")

    page.click("#rail-toggle")
    settled(page, 56)
    assert page.get_attribute("#rail-toggle", "aria-expanded") == "false"
    # Each icon names itself in a tooltip once the pointer rests on it.
    page.mouse.move(10, 10)
    page.mouse.move(28, 300)
    page.hover('[data-rail-item="showcases"]')
    page.wait_for_function(
        "getComputedStyle(document.querySelector('[data-rail-item=\"showcases\"] .tip'))"
        ".opacity === '1'"
    )
    page.screenshot(path=f"screenshots/chrome/sidebar-collapsed-{scheme}.png")
    # Every row stays inside the strip (the current one and the hovered one too).
    assert page.evaluate(
        "[...document.querySelectorAll('.app-rail-link')]"
        ".every(row => row.getBoundingClientRect().right <= 56.5)"
    )

    # Kept on the next page, and in the Toolbox, which shares the choice.
    page.click('[data-rail-item="showcases"]')
    page.wait_for_url("**/showcases/")
    assert page.evaluate(WIDTH) == 56
    page.goto(page.url.replace("/showcases/", "/toolbox/discover/"))
    assert page.evaluate("document.documentElement.dataset.panel") == "collapsed"
    assert errors == []


def test_a_phone_gets_the_icon_strip_and_no_sideways_scroll(open_home):
    fill_forum(3)
    page, errors = open_home(path="/forums/", width=360)
    assert page.evaluate(WIDTH) == 56
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    assert page.locator("#scroll-ruler").is_hidden()
    page.click("#rail-toggle")
    settled(page, 256)
    page.screenshot(path="screenshots/chrome/sidebar-phone-open.png")
    assert errors == []


def test_the_ruler_follows_the_window_on_the_app_shell(open_home):
    fill_forum(30)
    page, errors = open_home(path="/forums/", width=1440, height=900)
    page.wait_for_selector("#scroll-ruler[data-placed]")
    assert page.locator("#scroll-ruler").is_visible()
    assert page.evaluate(
        "getComputedStyle(document.getElementById('scroll-ruler'))"
        ".getPropertyValue('--ruler-progress').trim()"
    ) in ("0", "0.0000")
    # Nothing in the column runs under the ruler.
    ruler = page.evaluate("document.getElementById('scroll-ruler').getBoundingClientRect().left")
    column = page.evaluate("document.querySelector('.app-column').getBoundingClientRect().right")
    assert column <= ruler
    page.mouse.wheel(0, 100000)
    page.wait_for_function(
        "parseFloat(getComputedStyle(document.getElementById('scroll-ruler'))"
        ".getPropertyValue('--ruler-progress')) > 0.99"
    )
    end = page.locator('[data-ruler-target="page-end"]')
    assert end.get_attribute("aria-current") == "true"
    page.click('[data-ruler-target="page-top"]', force=True)
    # Top is the column itself, which comes back to just under the site nav.
    page.wait_for_function(
        "Math.abs(document.querySelector('.app-column').getBoundingClientRect().top - 64) < 8"
    )
    page.screenshot(path="screenshots/chrome/ruler-app.png")
    assert errors == []


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_home_has_its_sections_on_the_ruler_where_there_is_room(open_home, scheme):
    page, errors = open_home(width=1600, height=900, scheme=scheme)
    page.wait_for_selector("#scroll-ruler[data-placed]")
    targets = page.eval_on_selector_all(
        "[data-ruler-target]", "links => links.map(l => l.dataset.rulerTarget)"
    )
    assert targets == ["hero", "features", "workflow", "facts", "toolbox", "community", "start"]
    page.click('[data-ruler-target="facts"]', force=True)
    page.wait_for_function(
        "Math.abs(document.getElementById('facts').getBoundingClientRect().top - 64) < 40"
    )
    page.wait_for_function(
        "document.querySelector('[data-ruler-target=\"facts\"]').getAttribute('aria-current')"
        " === 'true'"
    )
    page.screenshot(path=f"screenshots/chrome/ruler-home-{scheme}.png")
    assert errors == []

    # Narrower, the 1400px column leaves no room: no ruler.
    page, errors = open_home(width=1440, height=900, scheme=scheme)
    assert page.locator("#scroll-ruler").is_hidden()
