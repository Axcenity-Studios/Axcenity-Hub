"""The Toolbox's chrome on the Hub's pages, without a browser: the app shell's collapsible
sidebar (its toggle, the state set before first paint, the section's watermark), the faint
mark behind the page, and the scroll ruler on the app shell, the marketing pages and the docs
(every entry's target exists; Home's and a docs page's own sections). The Toolbox's sidebar
has no Account row. Browser checks: test_hub_chrome_browser.py."""

import re

import pytest
from django.test import Client
from django.urls import reverse

from accounts.templatetags.app_shell import rail_watermark
from marketing import content

pytestmark = pytest.mark.django_db


def ruler_targets(html: str) -> list[str]:
    ruler = html[
        html.index('id="scroll-ruler"') : html.index("</nav>", html.index('id="scroll-ruler"'))
    ]
    return re.findall(r'data-ruler-target="([^"]+)"', ruler)


@pytest.mark.parametrize(
    "url",
    ["/", "/credits/", "/docs/", "/docs/learn/scripting/", "/forums/", "/guides/"],
)
def test_every_page_has_the_ruler_and_the_mark_and_every_entry_has_its_target(url):
    # (Download shares the marketing shell; it asks GitHub, so Credits stands for it.)
    html = Client().get(url).content.decode()
    assert html.count('id="scroll-ruler"') == 1, url
    assert 'class="hero-atmosphere"' in html and 'class="mark hero-mark"' in html, url
    targets = ruler_targets(html)
    assert len(targets) >= 2, url
    for target in targets:
        assert f'id="{target}"' in html, (url, target)
    assert "toolbox/js/scroll-ruler.js" in html


def test_home_lists_its_sections_and_docs_their_headings():
    home = Client().get("/").content.decode()
    assert ruler_targets(home) == [target for target, _ in content.HOME_RULER]
    page = Client().get("/docs/learn/scripting/").content.decode()
    targets = ruler_targets(page)
    assert targets[0] == "content" and targets[-1] == "site-footer"
    headings = re.findall(r'<h2 id="([^"]+)"', page)
    assert targets[1:-1] == headings and headings


def test_the_marketing_ruler_waits_for_room_beside_the_column_and_the_apps_for_80rem():
    assert 'class="scroll-ruler scroll-ruler-wide"' in Client().get("/").content.decode()
    assert 'class="scroll-ruler hidden xl:flex"' in Client().get("/forums/").content.decode()


def test_the_app_shells_sidebar_is_collapsible_like_the_toolboxs():
    html = Client().get(reverse("forums:list")).content.decode()
    head = html[: html.index("</head>")]
    # The state is set before first paint from the choice shared with the Toolbox.
    assert 'localStorage.getItem("ax-panel")' in head
    assert '<button type="button" id="rail-toggle"' in html
    assert 'aria-controls="app-rail"' in html and 'data-collapse="Collapse sidebar"' in html
    # Each item has its tooltip for the icon strip, and the section's watermark is drawn.
    assert '<span class="tip" aria-hidden="true">Forums</span>' in html
    assert 'class="side-watermark"' in html
    # Community's one section is the title already: no repeated heading.
    assert 'class="app-rail-heading' not in html


def test_the_watermark_is_the_current_items_icon():
    rail = [{"items": [{"icon": "star", "current": False}, {"icon": "chat", "current": True}]}]
    assert rail_watermark(rail) == "chat"
    assert rail_watermark([{"items": [{"icon": "star", "current": False}]}]) == ""


def test_the_toolbox_sidebar_leaves_the_account_to_the_site_nav():
    html = Client().get(reverse("catalog:discover")).content.decode()
    sidebar = html.split('id="side-panel"', 1)[1].split("</aside>", 1)[0]
    assert 'aria-label="Account"' not in sidebar and "/accounts/" not in sidebar
    assert 'aria-label="Settings"' in sidebar
