"""Public projects and report photos in headless Chromium (Phases 18A and 18B): a visitor
opens the directory and a public project's page; a member outside the team posts a review,
then sends a bug report with a photo whose thumbnail loads on the report's page. At 360 and
1280 px, dark and light, with no sideways scroll. Screenshots go to screenshots/public/."""

import os

import pytest
from PIL import Image

from projects.models import Project, ProjectMembership, RepositoryLink, Review, Role
from reports.models import BugReport

from .test_reports_browser import fits, make_member, sign_in

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.browser


@pytest.fixture(autouse=True)
def private_storage(settings, tmp_path):
    settings.STORAGES = {
        **settings.STORAGES,
        "private": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
            "OPTIONS": {"location": tmp_path / "private", "base_url": None},
        },
    }


def fill() -> Project:
    """Olive's public Space Game (Max maintains it), a public repository, one review by Oona,
    and Otto, who isn't in the team."""
    olive, max_ = make_member("olive"), make_member("max")
    project = Project.objects.create_with_owner(
        olive,
        name="Space Game",
        description="A low-gravity platformer: When touched → Spawn decal on every landing.",
        is_public=True,
    )
    ProjectMembership.objects.create(project=project, user=max_, role=Role.MAINTAINER)
    Project.objects.create_with_owner(olive, name="Lava Run", is_public=True)
    RepositoryLink.objects.create(
        project=project,
        github_id=1,
        full_name="olive/space-game",
        html_url="https://github.com/olive/space-game",
        default_branch="main",
    )
    Review.objects.create(
        project=project,
        author=make_member("oona"),
        score=4,
        body="Floaty in the best way. The decals on landing sell it.",
    )
    make_member("otto")
    return project


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("width", [360, 1280])
def test_a_visitor_browses_public_projects(open_home, width, scheme):
    fill()
    shots = f"screenshots/public/{{}}-{width}-{scheme}.png"
    page, errors = open_home(path="/projects/explore/", width=width, scheme=scheme)
    assert page.locator("[data-public-projects] [data-project]").count() == 2
    fits(page, width)
    page.screenshot(path=shots.format("explore"), full_page=True)

    page.click("text=Space Game")
    page.wait_for_url("**/projects/space-game/")
    assert page.locator("[data-review]").count() == 1
    assert page.locator("[data-sign-in-to-review]").is_visible()
    assert page.locator("#setup").count() == 0
    fits(page, width)
    page.screenshot(path=shots.format("public"), full_page=True)
    assert errors == []


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("width", [360, 1280])
def test_an_outsider_reviews_and_reports_with_a_photo(open_home, width, scheme, tmp_path):
    fill()
    shot = tmp_path / "shot.png"
    Image.new("RGB", (800, 450), "#3366aa").save(shot)
    shots = f"screenshots/public/{{}}-{width}-{scheme}.png"
    page, errors = open_home(
        path="/accounts/login/?next=/projects/space-game/", width=width, scheme=scheme
    )
    sign_in(page, "otto")
    page.wait_for_url("**/projects/space-game/")

    page.check("[data-review-form] input[name=score][value='5']")
    page.fill("[data-review-form] textarea[name=body]", "Tight controls and a lovely sky.")
    page.click("[data-review-form] button[type=submit]")
    page.wait_for_url("**/projects/space-game/#review-*")
    assert page.locator("[data-review][data-yours]").count() == 1
    assert Review.objects.filter(author__username="otto", score=5).exists()
    fits(page, width)
    page.screenshot(path=shots.format("reviewed"), full_page=True)

    page.click("[data-report-bug]")
    page.wait_for_url("**/reports/bugs/new/**")
    page.fill("input[name=title]", "Decals float above the ground")
    page.fill("textarea[name=description]", "They hover a few studs up after landing.")
    page.fill("textarea[name=steps]", "1. Jump\n2. Land")
    page.fill("input[name=engine_version]", "0.4.0-alpha.2")
    page.select_option("select[name=platform]", "linux")
    page.set_input_files("input[name=photos]", str(shot))
    fits(page, width)
    page.click("[data-bug-form] button[type=submit]")
    page.wait_for_url("**/reports/bugs/*/")
    report = BugReport.objects.get(title="Decals float above the ground")
    assert report.photos.count() == 1
    thumb = page.locator("[data-photos] img").first
    thumb.scroll_into_view_if_needed()
    page.wait_for_function(
        "document.querySelector('[data-photos] img').complete"
        " && document.querySelector('[data-photos] img').naturalWidth > 0"
    )
    fits(page, width)
    page.screenshot(path=shots.format("report-photo"), full_page=True)
    assert errors == []
