"""The app shell's two areas: Community (the public pages) and the Account Center (what needs
an account). Each page names its area in the bar and shows that area's rail only."""

import re

import pytest
from django.contrib.auth.models import Permission
from django.test import Client
from django.urls import reverse

from accounts.templatetags.app_shell import area_of
from projects.models import Project, ProjectMembership, Role
from tests.test_projects_public import make_member, signed_in

COMMUNITY_RAIL = ["Projects", "Forums", "Showcases", "Guides"]
ACCOUNT_RAIL = [
    "Your projects",
    "Reports",
    "Account settings",
    "Connected accounts",
    "API tokens",
    "Notifications",
]


def rail_labels(html: str) -> list[str]:
    start = html.index('id="app-rail"')
    rail = html[start : html.index("</details>", start)]
    return re.findall(
        r'<a [^>]*class="app-rail-link"[^>]*>\s*<svg.*?</svg>\s*([^<]+?)\s*<', rail, re.S
    )


def nav(html: str) -> tuple[list[str], list[str]]:
    """The site nav's links (the wide row, then Sign in or the Account Center), and which
    are marked current."""
    start = html.index('id="site-nav"')
    bar = html[start : html.index("</header>", start)]
    bar = bar[: bar.index('class="nav-menu')]  # the phone menu repeats the links
    links = re.findall(r"<a [^>]*>([^<]+)</a>", bar)
    current = re.findall(r'aria-current="page">([^<]+)</a>', bar)
    return [label.strip() for label in links], [label.strip() for label in current]


def current_area(html: str) -> list[str]:
    return [label for label in nav(html)[1] if label in ("Community", "Account center")]


# ---------- Which area a page is in (TDD) ----------


@pytest.mark.parametrize(
    "view_name",
    [
        "forums:list",
        "forums:detail",
        "forums:create",
        "forums:comment_delete",
        "showcases:list",
        "showcases:create",
        "showcases:like",
        "guides:list",
        "guides:detail",
        "guides:create",
        "guides:edit",
        "guides:delete",
        "projects:explore",
        "projects:review",
        "reports:create",
    ],
)
def test_public_pages_and_the_writing_beside_them_are_community(view_name):
    assert area_of(view_name) == "community"


@pytest.mark.parametrize(
    "view_name",
    [
        "accounts:profile",
        "accounts:tokens",
        "accounts:token_rotate",
        "socialaccount_connections",
        "account_email",
        "account_change_password",
        "mfa_index",
        "projects:list",
        "projects:create",
        "projects:detail",
        "projects:members",
        "reports:bug_list",
        "reports:bug_detail",
        "moderation:queue",
        "notifications:list",
        "",
    ],
)
def test_everything_else_is_the_account_center(view_name):
    assert area_of(view_name) == "account"


@pytest.fixture
def project(db):
    owner = make_member("olive")
    project = Project.objects.create_with_owner(owner, name="Space Game", is_public=True)
    ProjectMembership.objects.create(project=project, user=make_member("vera"), role=Role.VIEWER)
    return project


def test_a_projects_public_page_is_community_and_its_team_page_the_account_center(project):
    outsider = signed_in(make_member("otto"))
    for client in (Client(), outsider):
        html = client.get(project.get_absolute_url()).content.decode()
        assert current_area(html) == ["Community"]
        assert rail_labels(html) == COMMUNITY_RAIL
    for member in ("olive", "vera"):
        user = project.memberships.get(user__username=member).user
        html = signed_in(user).get(project.get_absolute_url()).content.decode()
        assert current_area(html) == ["Account center"]
        assert rail_labels(html)[:2] == ["Your projects", "Reports"]


# ---------- What each area shows ----------


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name", ["forums:list", "showcases:list", "guides:list", "projects:explore"]
)
def test_a_visitor_sees_community_and_nothing_of_the_account_center(name):
    html = Client().get(reverse(name)).content.decode()
    # The same site nav as Home, the docs and the Toolbox, with Community current.
    assert nav(html)[0] == [
        "Engine",
        "Features",
        "Toolbox",
        "Docs",
        "Community",
        "Sign in",
        "Download",
    ]
    assert current_area(html) == ["Community"]
    assert 'class="app-bar"' not in html
    assert rail_labels(html) == COMMUNITY_RAIL
    assert "Account center" not in html and "Sign out" not in html
    assert reverse("accounts:tokens") not in html


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name", ["forums:list", "showcases:list", "guides:list", "projects:explore"]
)
def test_a_member_on_a_community_page_can_go_to_the_account_center(name):
    html = signed_in(make_member()).get(reverse(name)).content.decode()
    assert "Account center" in nav(html)[0]
    assert current_area(html) == ["Community"]
    assert rail_labels(html) == COMMUNITY_RAIL
    assert f'href="{reverse("accounts:profile")}" class="nav-sign-in"' in html
    # The bell is in the site nav; signing out is the Account Center's.
    assert "data-bell" in html and "Sign out" not in html


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name, current",
    [
        ("accounts:profile", "Account settings"),
        ("account_email", "Account settings"),
        ("socialaccount_connections", "Connected accounts"),
        ("accounts:tokens", "API tokens"),
        ("projects:list", "Your projects"),
        ("reports:bug_list", "Reports"),
        ("notifications:list", "Notifications"),
    ],
)
def test_account_center_pages_show_its_rail_with_their_item_current(name, current):
    html = signed_in(make_member()).get(reverse(name)).content.decode()
    assert current_area(html) == ["Account center"]
    assert rail_labels(html) == ACCOUNT_RAIL
    # Sign out, a POST form at the foot of the rail.
    rail = html[html.index('id="app-rail"') : html.index("</details>", html.index('id="app-rail"'))]
    assert f'<form method="post" action="{reverse("account_logout")}"' in rail
    rail = html[html.index('id="app-rail"') :]
    assert re.findall(r'aria-current="page">\s*<svg.*?</svg>\s*([^<]+?)\s*<', rail, re.S)[:1] == [
        current
    ]


@pytest.mark.django_db
def test_moderation_sits_in_the_account_center_for_moderators_only():
    moderator = make_member("mo", is_staff=True)
    moderator.user_permissions.add(Permission.objects.get(codename="moderate"))
    html = signed_in(moderator).get(reverse("moderation:queue")).content.decode()
    assert current_area(html) == ["Account center"]
    assert rail_labels(html)[2:4] == ["Queue", "Log"]
    community = signed_in(moderator).get(reverse("forums:list")).content.decode()
    assert reverse("moderation:queue") not in community.split('id="app-rail"', 1)[1]


@pytest.mark.django_db
def test_the_footer_links_the_project_directory():
    html = Client().get(reverse("marketing:home")).content.decode()
    footer = html[html.index("<footer") :]
    assert f'href="{reverse("projects:explore")}"' in footer
