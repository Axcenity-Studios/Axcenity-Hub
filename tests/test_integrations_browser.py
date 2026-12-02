"""The Integrations page in a real browser: a superuser confirms it's them, saves an email
provider, and the page fits a phone and a desktop with no console errors."""

import os

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model

# Playwright's sync API runs an event loop; the test's own ORM calls are safe here.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.browser

PASSWORD = "a-Long-pass-7731"
KEY = "SG.browserTestKey.notReal_123"


@pytest.mark.parametrize("width", [360, 1280])
def test_a_superuser_confirms_saves_a_provider_and_the_page_fits(open_home, width):
    user = get_user_model().objects.create_superuser("root", "root@example.com", PASSWORD)
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
    page, errors = open_home(path="/accounts/login/", width=width, height=800)
    page.fill("input[name=login]", "root@example.com")
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/accounts/profile/")

    # Signing in isn't enough: the page asks for the password again, then comes back.
    page.goto(page.url.split("/accounts/")[0] + "/integrations/")
    page.wait_for_url("**/accounts/reauthenticate/**")
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/integrations/")
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    # Every field fits inside its panel (Cloudflare's long test keys wrap).
    assert page.evaluate(
        "[...document.querySelectorAll('[data-integration]')].every(panel => {"
        "  const box = panel.getBoundingClientRect();"
        "  return [...panel.querySelectorAll('input, select, p')].every("
        "    el => el.getBoundingClientRect().right <= box.right + 0.5); })"
    )

    page.select_option("select[name=provider]", "sendgrid")
    page.fill("input[name=secret]", KEY)
    page.fill("input[name=from_email]", "Axcenity Hub <hub@example.com>")
    page.click("#email button[type=submit]")
    page.wait_for_url("**/integrations/#email")
    assert "SendGrid (smtp.sendgrid.net:587)" in page.inner_text("[data-route]")
    assert page.input_value("input[name=secret]") == ""  # never sent back
    assert KEY not in page.content()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert not errors
