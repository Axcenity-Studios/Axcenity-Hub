"""The sign-in entrance and the app shell in headless Chromium: a member signs in through
the real form, and nothing scrolls sideways from a phone to a desktop, in dark and light.

Each page may reach only the live server (browser_server); every other request is
aborted. They need the built stylesheet: `uv run python manage.py tailwind build`.
`open_home` is in tests/conftest.py.
"""

import os
from urllib.parse import urlsplit

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model

# Playwright's sync API runs an event loop in this thread; the database teardown
# that the live server needs is synchronous and harmless here.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.browser

PASSWORD = "a-Long-pass-7731"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    settings.DEBUG = True  # the development server serves the uploaded photo (config/media.py)


def photo() -> dict:
    """A 400 × 300 PNG, as Playwright uploads it."""
    from io import BytesIO

    from PIL import Image, ImageDraw

    image = Image.new("RGB", (400, 300), "#2a3d52")
    ImageDraw.Draw(image).ellipse((130, 70, 270, 230), fill="#e9c46a")
    out = BytesIO()
    image.save(out, "PNG")
    return {"name": "ada.png", "mimeType": "image/png", "buffer": out.getvalue()}


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("width", [360, 1280])
def test_a_member_signs_in_and_the_app_shell_fits_the_screen(open_home, width, scheme):
    user = get_user_model().objects.create_user("ada_lovelace", "ada@example.com", PASSWORD)
    EmailAddress.objects.create(user=user, email="ada@example.com", primary=True, verified=True)

    page, errors = open_home(path="/accounts/login/", width=width, height=800, scheme=scheme)
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.fill("input[name=login]", "ada@example.com")
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/accounts/profile/")

    # The sidebar, as the Toolbox's: the icon strip on a phone, open on a desktop. Every
    # account page is its one Account settings item; the page's own tab is current.
    phone = width < 768
    current = "Account settings"
    rail_width = "document.getElementById('app-rail').getBoundingClientRect().width"
    assert page.evaluate(rail_width) == (56 if phone else 256)
    assert page.get_attribute("#rail-toggle", "aria-expanded") == ("false" if phone else "true")
    assert (
        page.locator(".app-rail-link[aria-current=page] .act-label").text_content().strip()
        == current
    )
    assert page.locator(".ac-tab[aria-current=page]").inner_text().strip() == "Profile"
    # The tabs scroll in their own strip on a phone; the page never scrolls sideways.
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    # The column sits centred in the space beside the rail (inside the main area's padding,
    # which keeps the scroll ruler's gutter on the right from 1280 px).
    assert page.evaluate(
        "(() => { const el = document.querySelector('.app-main'), style = getComputedStyle(el);"
        "  const main = el.getBoundingClientRect();"
        "  const left = main.left + parseFloat(style.paddingLeft);"
        "  const right = main.right - parseFloat(style.paddingRight);"
        "  const col = document.querySelector('.app-column').getBoundingClientRect();"
        "  return Math.abs((col.left - left) - (right - col.right)) <= 1; })()"
    )

    # A photo: uploaded through the form, remade by the Hub, shown in the bar and header.
    page.set_input_files("input[name=photo]", files=[photo()])
    page.click("form.app-form button[type=submit]")
    page.wait_for_selector("img.app-avatar")
    page.wait_for_load_state("load")
    assert page.evaluate(
        "[...document.querySelectorAll('img.app-avatar')].every(img => img.complete && img.naturalWidth === 256)"
    )
    # Sign out sits at the foot of the Account Center's sidebar (an icon in the strip); the
    # site nav marks the Account Center; nothing pushes the page sideways.
    assert (
        page.locator("#site-nav a[aria-current=page]").first.inner_text() == "Account center"
        or phone
    )
    assert page.get_by_role("button", name="Sign out").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert page.evaluate(
        # The folded phone menu's links are laid out off to the side until it opens.
        "[...document.querySelectorAll('#site-nav a:not(.nav-menu a), #site-nav summary, .app-panel')]"
        ".filter(box => box.offsetParent)"
        ".every(box => box.getBoundingClientRect().right <= innerWidth + 0.5)"
    )
    page.screenshot(path=f"screenshots/accounts/profile-{width}-{scheme}.png", full_page=True)

    # Every other tab: its own tab current, centred, nothing sideways.
    for tab, name in [("Email", "email"), ("Password", "password"), ("Two-factor", "two-factor")]:
        if phone:
            page.locator(".ac-tab", has_text=tab).scroll_into_view_if_needed()
        page.locator(".ac-tab", has_text=tab).click()
        page.wait_for_load_state("load")
        assert page.locator(".ac-tab[aria-current=page]").inner_text().strip() == tab
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert page.evaluate(
            "[...document.querySelectorAll('.pj-panel .btn, .pj-tag')]"
            ".every(box => box.getBoundingClientRect().right <= innerWidth + 0.5)"
        )
        page.screenshot(path=f"screenshots/accounts/{name}-{width}-{scheme}.png", full_page=True)

    # Signing out returns to Home, signed out: the nav offers Sign in again.
    page.get_by_role("button", name="Sign out").click()
    page.wait_for_url(lambda url: urlsplit(url).path == "/")
    assert page.locator("#site-nav a.nav-sign-in").inner_text() == "Sign in" or width < 768
    assert errors == []


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("width", [360, 1280])
def test_connected_accounts_shows_a_link_needing_reconnection_and_fits_the_screen(
    open_home, settings, width, scheme
):
    from allauth.socialaccount.models import SocialAccount

    from accounts.models import GitHubLink

    settings.GITHUB_TOKEN_KEYS = ["eE5nY3VhTnJ0d1lCV0lQZ3VHWHZmS2F6c0p6Q0JxS0Q="]
    settings.GITHUB_CLIENT_ID, settings.GITHUB_CLIENT_SECRET = "Ov23liTestClientId", "secret"
    settings.SOCIALACCOUNT_PROVIDERS = {
        "github": {"SCOPE": [], "APPS": [{"client_id": "Ov23liTestClientId", "secret": "secret"}]}
    }
    user = get_user_model().objects.create_user("ada_lovelace", "ada@example.com", PASSWORD)
    EmailAddress.objects.create(user=user, email="ada@example.com", primary=True, verified=True)
    account = SocialAccount.objects.create(
        user=user, provider="github", uid="583231", extra_data={"login": "octocat"}
    )
    link = GitHubLink.objects.store(account, access_token="gho_not_a_real_token")
    link.needs_reconnect = True  # so the page never asks GitHub
    link.save()

    page, errors = open_home(path="/accounts/login/", width=width, height=800, scheme=scheme)
    page.fill("input[name=login]", "ada@example.com")
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/accounts/profile/")
    page.goto(page.url.replace("/accounts/profile/", "/accounts/3rdparty/"))

    panel = page.locator("[data-github-state=needs_reconnect]")
    assert "octocat" in panel.inner_text()
    assert page.get_by_role("button", name="Reconnect GitHub").is_visible()
    assert page.get_by_role("button", name="Unlink GitHub").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert page.evaluate(
        "[...document.querySelectorAll('.app-panel, .app-actions .btn')]"
        ".every(box => box.getBoundingClientRect().right <= innerWidth + 0.5)"
    )
    page.screenshot(path=f"screenshots/accounts/connections-{width}-{scheme}.png", full_page=True)
    assert errors == []


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("width", [360, 1280])
def test_a_member_makes_an_api_token_sees_its_key_once_and_the_tab_fits(open_home, width, scheme):
    from api.models import ApiToken
    from api.tokens import create_token

    user = get_user_model().objects.create_user("ada_lovelace", "ada@example.com", PASSWORD)
    EmailAddress.objects.create(user=user, email="ada@example.com", primary=True, verified=True)
    create_token(user, "Editor on my desktop")

    page, errors = open_home(path="/accounts/login/", width=width, height=800, scheme=scheme)
    page.fill("input[name=login]", "ada@example.com")
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/accounts/profile/")
    page.goto(page.url.replace("/accounts/profile/", "/accounts/tokens/"))
    assert page.locator(".ac-tab[aria-current=page]").inner_text().strip() == "API tokens"
    assert page.locator("[data-token]").count() == 1
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.screenshot(path=f"screenshots/accounts/tokens-{width}-{scheme}.png", full_page=True)

    # Making one asks for the password again, then shows the key once with a copy button.
    page.fill("input[name=name]", "Laptop")
    page.get_by_role("button", name="Create token").click()
    page.wait_for_url("**/accounts/reauthenticate/**")
    page.fill("input[name=password]", PASSWORD)
    page.locator("form[action$='/reauthenticate/'] button[type=submit]").click()
    page.wait_for_selector("[data-token-created]")
    key = page.locator("[data-token-key]").inner_text().strip()
    assert key.startswith("axh_") and len(key) == 47
    page.wait_for_selector(".pj-copy", state="visible")  # shown by js/projects.js
    # The key starts at the left edge, under its label, not after a label column.
    assert page.evaluate(
        "Math.abs(document.querySelector('[data-token-key]').getBoundingClientRect().left"
        " - document.querySelector('.ac-key-label').getBoundingClientRect().left) <= 1"
    )
    assert (
        "won't be able to see this key again"
        in page.locator("[data-token-done-warning]").inner_text()
    )
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert page.evaluate(
        "[...document.querySelectorAll('.app-panel, .pj-panel, .app-actions .btn')]"
        ".every(box => box.getBoundingClientRect().right <= innerWidth + 0.5)"
    )
    page.screenshot(path=f"screenshots/accounts/token-created-{width}-{scheme}.png", full_page=True)

    # Back on the list, it's there by its first characters; the key isn't.
    page.get_by_role("link", name="I've copied it").click()
    page.wait_for_selector("[data-token-count='2']")
    assert key not in page.content()
    assert ApiToken.objects.filter(user=user).count() == 2
    if width >= 640:
        # Each row's text and its Rotate and Revoke buttons share one centre line.
        assert page.evaluate(
            "[...document.querySelectorAll('[data-token]')].every(row => {"
            "  const centre = box => (box.top + box.bottom) / 2;"
            "  const range = document.createRange(); range.selectNodeContents(row.cells[2]);"
            "  const text = centre(range.getBoundingClientRect());"
            "  return [...row.querySelectorAll('.btn')].every("
            "    button => Math.abs(centre(button.getBoundingClientRect()) - text) <= 1.5);"
            "})"
        )
    page.screenshot(path=f"screenshots/accounts/tokens-two-{width}-{scheme}.png", full_page=True)

    # Rotating: a warning first, then the password again, then the new key once.
    page.get_by_role("link", name="Rotate Laptop").click()
    page.wait_for_selector("[data-rotate-warning]")
    assert (
        "until you update it with the new key" in page.locator("[data-rotate-warning]").inner_text()
    )
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.screenshot(path=f"screenshots/accounts/token-rotate-{width}-{scheme}.png", full_page=True)
    page.get_by_role("button", name="Rotate token").click()
    page.wait_for_url("**/accounts/reauthenticate/**")
    page.fill("input[name=password]", PASSWORD)
    page.locator("form[action$='/reauthenticate/'] button[type=submit]").click()
    page.wait_for_selector("[data-token-rotated]")
    new_key = page.locator("[data-token-key]").inner_text().strip()
    assert new_key.startswith("axh_") and new_key != key
    assert ApiToken.objects.filter(user=user).count() == 2
    assert errors == []
