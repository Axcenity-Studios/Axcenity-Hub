"""Forum attachments in headless Chromium: a member posts with a photo and a Luau script
through the form, the thumbnail draws and the script's preview opens highlighted; editing in
place (HTMX, multipart) adds a Markdown file and removes the photo with no reload; at 360 and
1280 px nothing scrolls sideways. Screenshots go to screenshots/forums/."""

import os
from io import BytesIO

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from PIL import Image

from forums.models import ForumPost

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.browser

PASSWORD = "a-Long-pass-7731"
LUAU = (
    "part.Touched:Connect(function(otherPart)\n    workspace:SpawnDecal(otherPart.Position)\nend)\n"
)


@pytest.fixture(autouse=True)
def storage(settings, tmp_path):
    settings.STORAGES = {
        **settings.STORAGES,
        "private": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
            "OPTIONS": {"location": tmp_path / "private", "base_url": None},
        },
    }


def png() -> bytes:
    out = BytesIO()
    Image.new("RGB", (1200, 800), "#3366aa").save(out, "PNG")
    return out.getvalue()


@pytest.mark.parametrize("width", [360, 1280])
def test_posting_with_a_photo_and_a_script_then_editing_in_place(open_home, width):
    email = "grace@example.com"
    user = get_user_model().objects.create_user("grace", email, PASSWORD)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    page, errors = open_home(path="/accounts/login/?next=/forums/new/", width=width)
    page.fill("input[name=login]", email)
    page.fill("input[name=password]", PASSWORD)
    page.click("button[type=submit].btn-primary")
    page.wait_for_url("**/forums/new/")
    page.fill("#id_title", "Decals on touch")
    page.fill("#id_body", "My script and a screenshot.")
    page.set_input_files(
        "#id_attachments",
        files=[
            {"name": "shot.png", "mimeType": "image/png", "buffer": png()},
            {"name": "decal.luau", "mimeType": "text/plain", "buffer": LUAU.encode()},
        ],
    )
    page.click("button[type=submit].btn-primary")
    post = None
    page.wait_for_url("**/forums/*/")
    post = ForumPost.objects.get()
    page.wait_for_function(
        "[...document.querySelectorAll('.fm-photo img')].every(i => i.complete && i.naturalWidth > 0)"
    )
    page.click(".fm-file-preview > summary")
    assert page.locator(".fm-file-preview .luau-keyword").first.is_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.screenshot(path=f"screenshots/forums/attachments-{width}.png", full_page=True)

    # Edit in place: add a Markdown file, remove the photo; the page doesn't reload.
    page.evaluate("window.__noReload = 1")
    page.click("[data-edit]")
    page.wait_for_selector("#post[data-editing]")
    photo_id = post.attachments.get(kind="image").pk
    page.check(f"input[name=remove][value='{photo_id}']")
    page.set_input_files(
        "#id_attachments",
        files=[{"name": "NOTES.md", "mimeType": "text/markdown", "buffer": b"# Notes\n"}],
    )
    page.click("#post button[type=submit]")
    page.wait_for_selector("#post:not([data-editing]) [data-attachments]")
    assert page.evaluate("window.__noReload") == 1
    assert [a.name for a in post.attachments.all()] == ["decal.luau", "NOTES.md"]
    assert page.locator(".fm-photo").count() == 0
    assert errors == []
