"""Public projects, the directory and reviews (Phase 18B): who sees a project's page (its team
any time, everyone else only while it's public, and never the members-only parts; test-first),
the repository shown only while public on GitHub, who changes visibility, reviews (one per
member, never by the team, public projects only, refused while restricted; test-first), the
day's limit, moderation and reporting, the directory, and bug reports from outside the team."""

from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from accounts.access import AccountRestricted, EmailNotVerified
from accounts.limits import LimitReached
from moderation import services as moderation
from projects import reviews, strings
from projects.models import Project, ProjectMembership, RepositoryLink, Review, Role
from reports import bugs
from reports.models import BugReport, Report

User = get_user_model()
PASSWORD = "correct-horse-battery-staple-42"
LOGIN = reverse("account_login")


def make_member(username="ada", *, verified: bool = True, **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def make_moderator(username="mo"):
    user = make_member(username, is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="moderate"))
    return User.objects.get(pk=user.pk)


def signed_in(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def link(project, *, private=False, deleted=False, **fields) -> RepositoryLink:
    return RepositoryLink.objects.create(
        project=project,
        github_id=fields.pop("github_id", 1296269),
        full_name="octocat/space-game",
        html_url="https://github.com/octocat/space-game",
        description="The game's source.",
        default_branch="main",
        private=private,
        deleted_on_github=deleted,
        fetched_at=timezone.now() - timedelta(days=3),  # stale: a member's view would refresh
        **fields,
    )


@pytest.fixture
def team(db):
    """A public project with an Owner, a Maintainer and a Viewer, a private one, and members
    outside both."""
    owner = make_member("olive")
    project = Project.objects.create_with_owner(owner, name="Space Game", is_public=True)
    private = Project.objects.create_with_owner(owner, name="Secret Game")
    maintainer, viewer = make_member("max"), make_member("vera")
    ProjectMembership.objects.create(project=project, user=maintainer, role=Role.MAINTAINER)
    ProjectMembership.objects.create(project=project, user=viewer, role=Role.VIEWER)
    ProjectMembership.objects.create(project=private, user=viewer, role=Role.VIEWER)
    return {
        "project": project,
        "private": private,
        "owner": owner,
        "maintainer": maintainer,
        "viewer": viewer,
        "outsider": make_member("otto"),
        "other": make_member("oona"),
    }


def page(client, project) -> tuple[int, str]:
    response = client.get(project.get_absolute_url())
    return response.status_code, response.content.decode()


# ---------- Who sees a project's page (TDD) ----------


@pytest.mark.parametrize("who", ["owner", "viewer"])
def test_the_team_sees_the_members_page_public_or_not(team, who):
    for project in (team["project"], team["private"]):
        status, html = page(signed_in(team[who]), project)
        assert status == 200
        assert "data-role-tag" in html
        assert "data-public-project" not in html


def test_a_private_project_is_a_404_to_members_outside_its_team(team):
    status, _ = page(signed_in(team["outsider"]), team["private"])
    assert status == 404


def test_a_private_project_sends_a_visitor_to_sign_in_whether_or_not_it_exists(team):
    for path in (team["private"].get_absolute_url(), "/projects/no-such-project/"):
        response = Client().get(path)
        assert response.status_code == 302
        assert response["Location"].startswith(LOGIN)


@pytest.mark.parametrize("who", ["outsider", None])
def test_a_public_project_shows_its_public_page_to_anyone(team, who):
    client = signed_in(team[who]) if who else Client()
    status, html = page(client, team["project"])
    assert status == 200
    assert 'data-public-project="space-game"' in html
    assert "Space Game" in html and "Public project" in html
    assert "alpha" in html


@pytest.mark.parametrize("who", ["outsider", None])
def test_the_public_page_never_shows_the_members_parts(team, who, settings):
    settings.GITHUB_WEBHOOK_SECRET = "s" * 64
    link(team["project"])
    client = signed_in(team[who]) if who else Client()
    response = client.get(team["project"].get_absolute_url() + "?webhook=show")
    html = response.content.decode()
    for members_only in (
        'id="setup"',
        "data-setup",
        "data-webhook-fields",
        "data-role-tag",
        reverse("projects:edit", args=["space-game"]),
        reverse("projects:delete", args=["space-game"]),
        reverse("projects:members", args=["space-game"]),
        reverse("projects:unlink_repository", args=["space-game"]),
        reverse("projects:refresh_repository", args=["space-game"]),
        "Bug reports ·",
    ):
        assert members_only not in html, members_only
    assert team["project"].repository.webhook_shown_at is None


def test_the_public_page_never_calls_github(team):
    """The network guard fails any call; a stale link is shown as stored."""
    stale = link(team["project"])
    for client in (Client(), signed_in(team["outsider"])):
        assert page(client, team["project"])[0] == 200
    stale.refresh_from_db()
    assert stale.fetched_at < timezone.now() - timedelta(days=2)


@pytest.mark.parametrize(
    "name",
    ["edit", "delete", "members", "member_search"],
)
def test_every_other_project_url_stays_the_teams(team, name):
    url = reverse(f"projects:{name}", args=["space-game"])
    assert signed_in(team["outsider"]).get(url).status_code == 404


@pytest.mark.parametrize(
    "name", ["link_repository", "unlink_repository", "refresh_repository", "leave"]
)
def test_posting_to_the_teams_urls_is_a_404(team, name):
    url = reverse(f"projects:{name}", args=["space-game"])
    assert signed_in(team["outsider"]).post(url).status_code == 404


def test_making_a_project_private_closes_its_page(team):
    client = signed_in(team["outsider"])
    assert page(client, team["project"])[0] == 200
    Project.objects.filter(pk=team["project"].pk).update(is_public=False)
    assert page(client, team["project"])[0] == 404


# ---------- The repository on the public page ----------


def test_a_public_repository_is_linked(team):
    link(team["project"])
    _, html = page(Client(), team["project"])
    assert 'data-repository="public"' in html
    assert 'href="https://github.com/octocat/space-game"' in html
    assert "octocat/space-game" in html


@pytest.mark.parametrize("state", [{"private": True}, {"deleted": True}])
def test_a_repository_that_isnt_public_is_never_shown(team, state):
    link(team["project"], **state)
    _, html = page(signed_in(team["outsider"]), team["project"])
    assert 'data-repository="none"' in html
    assert "octocat" not in html and "github.com" not in html
    assert strings.NO_PUBLIC_REPOSITORY.replace("'", "&#x27;") in html


def test_no_repository_says_the_source_isnt_public(team):
    _, html = page(Client(), team["project"])
    assert "data-no-public-repository" in html


# ---------- Who changes visibility ----------


def test_projects_are_private_by_default(team):
    project = Project.objects.create_with_owner(team["owner"], name="Another")
    assert project.is_public is False
    assert not Project.objects.public().filter(pk=project.pk).exists()


def test_an_owner_makes_a_project_public_and_private(team):
    client = signed_in(team["owner"])
    url = reverse("projects:edit", args=["secret-game"])
    assert 'name="is_public"' in client.get(url).content.decode()
    response = client.post(url, {"name": "Secret Game", "is_public": "on"}, follow=True)
    team["private"].refresh_from_db()
    assert team["private"].is_public
    assert strings.MADE_PUBLIC in response.content.decode()
    response = client.post(url, {"name": "Secret Game"}, follow=True)
    team["private"].refresh_from_db()
    assert not team["private"].is_public
    assert strings.MADE_PRIVATE in response.content.decode()


def test_a_maintainer_cant_change_visibility(team):
    client = signed_in(team["maintainer"])
    url = reverse("projects:edit", args=["space-game"])
    assert 'name="is_public"' not in client.get(url).content.decode()
    client.post(url, {"description": "Changed", "is_public": ""})
    team["project"].refresh_from_db()
    assert team["project"].is_public and team["project"].description == "Changed"


def test_creating_a_public_project(team):
    client = signed_in(team["outsider"])
    client.post(reverse("projects:create"), {"name": "Open Game", "is_public": "on"})
    assert Project.objects.get(name="Open Game").is_public


def test_the_team_page_shows_the_visibility(team):
    _, html = page(signed_in(team["viewer"]), team["project"])
    assert 'data-visibility="public"' in html
    _, html = page(signed_in(team["viewer"]), team["private"])
    assert 'data-visibility="private"' in html


def test_explore_is_a_reserved_name(team):
    project = Project(name="Explore")
    with pytest.raises(ValidationError) as caught:
        project.full_clean()
    assert "name" in caught.value.message_dict


# ---------- Reviews (TDD) ----------


def review(user, project, score=4, body="Fun to explore, a bit short.", **kwargs) -> Review:
    return reviews.save_review(user, project, score=score, body=body, **kwargs)[0]


def test_a_member_outside_the_team_reviews_a_public_project(team):
    made, created = reviews.save_review(team["outsider"], team["project"], score=5, body=" Great. ")
    assert created and made.score == 5 and made.body == "Great."
    assert made.edited_at is None


def test_one_review_per_member_posting_again_changes_it(team):
    first = review(team["outsider"], team["project"], score=2)
    second, created = reviews.save_review(team["outsider"], team["project"], score=4, body="Better")
    assert not created and second.pk == first.pk
    assert Review.objects.filter(author=team["outsider"]).count() == 1
    second.refresh_from_db()
    assert (second.score, second.body) == (4, "Better") and second.edited_at is not None


def test_the_database_holds_one_review_per_member(team):
    review(team["outsider"], team["project"])
    with pytest.raises(IntegrityError), transaction.atomic():
        Review.objects.create(project=team["project"], author=team["outsider"], score=3, body="x")


def test_the_database_holds_scores_to_one_to_five(team):
    for score in (0, 6):
        with pytest.raises(IntegrityError), transaction.atomic():
            Review.objects.create(
                project=team["project"], author=team["other"], score=score, body="x"
            )


@pytest.mark.parametrize("who", ["owner", "maintainer", "viewer"])
def test_the_team_cant_review_its_own_project(team, who):
    with pytest.raises(reviews.ReviewRefused, match="team"):
        review(team[who], team["project"])
    assert not Review.objects.exists()


def test_only_public_projects_are_reviewed(team):
    with pytest.raises(reviews.ReviewRefused, match="public"):
        review(team["outsider"], team["private"])


def test_restricted_and_unverified_members_cant_review(team):
    mo = make_moderator()
    moderation.restrict(mo, team["outsider"], "Spam reviews.", duration="day")
    with pytest.raises(AccountRestricted):
        review(team["outsider"], team["project"])
    with pytest.raises(EmailNotVerified):
        review(make_member("nova", verified=False), team["project"])
    assert not Review.objects.exists()


@pytest.mark.parametrize(
    ("score", "body", "field"),
    [(0, "Fine", "score"), (6, "Fine", "score"), (3, "   ", "body"), (3, "x" * 2001, "body")],
)
def test_reviews_are_validated(team, score, body, field):
    with pytest.raises(ValidationError) as caught:
        review(team["outsider"], team["project"], score=score, body=body)
    assert field in caught.value.message_dict
    assert not Review.objects.exists()


def test_five_new_reviews_a_day(team):
    projects = [
        Project.objects.create_with_owner(team["owner"], name=f"Game {n}", is_public=True)
        for n in range(6)
    ]
    for project in projects[:5]:
        review(team["outsider"], project)
    with pytest.raises(LimitReached, match="5 reviews"):
        review(team["outsider"], projects[5])
    # Changing one isn't a new review.
    review(team["outsider"], projects[0], score=1, body="Changed my mind.")
    # A day later the window has moved on.
    Review.objects.update(created=timezone.now() - timedelta(days=1, seconds=1))
    review(team["outsider"], projects[5])


def test_moderated_reviews_are_staffs_and_leave_the_average(team):
    mo = make_moderator()
    kept = review(team["other"], team["project"], score=4)
    hidden = review(team["outsider"], team["project"], score=1, body="Rubbish!!!")
    moderation.act_on_content(mo, hidden, "hide", "Abusive.")
    for client in (Client(), signed_in(team["outsider"]), signed_in(team["owner"])):
        html = client.get(team["project"].get_absolute_url()).content.decode()
        assert "Rubbish" not in html
        assert f'id="review-{kept.pk}"' in html
        assert '<strong aria-hidden="true">4.0</strong>' in html
    staff = page(signed_in(mo), team["project"])[1]
    assert "Rubbish" in staff and 'data-state="hidden"' in staff
    # Its author can't change it, delete it or post another.
    with pytest.raises(reviews.ReviewRefused, match="moderator"):
        review(team["outsider"], team["project"], body="Nicer words")
    url = reverse("projects:review_delete", args=["space-game"])
    assert signed_in(team["outsider"]).post(url).status_code == 404
    assert "data-review-refusal" in page(signed_in(team["outsider"]), team["project"])[1]


def test_deleting_your_review(team):
    mine = review(team["outsider"], team["project"])
    url = reverse("projects:review_delete", args=["space-game"])
    assert signed_in(team["other"]).post(url).status_code == 404
    with pytest.raises(PermissionDenied):
        reviews.delete_review(team["other"], mine)
    response = signed_in(team["outsider"]).post(url)
    assert response.status_code == 302
    assert not Review.objects.exists()


# ---------- The review pages ----------


def test_the_form_posts_a_review(team):
    client = signed_in(team["outsider"])
    html = page(client, team["project"])[1]
    assert "data-review-form" in html and 'name="score"' in html
    response = client.post(
        reverse("projects:review", args=["space-game"]), {"score": "5", "body": "Lovely."}
    )
    made = Review.objects.get()
    assert response.status_code == 302 and response["Location"].endswith(f"#review-{made.pk}")
    html = page(client, team["project"])[1]
    assert f'id="review-{made.pk}"' in html and "data-yours" in html
    assert strings.REVIEW_EDIT_TITLE in html and "data-review-delete" in html
    assert 'aria-label="5 stars"' in html


def test_the_form_shows_its_errors(team):
    client = signed_in(team["outsider"])
    response = client.post(
        reverse("projects:review", args=["space-game"]), {"score": "9", "body": ""}
    )
    html = response.content.decode()
    assert response.status_code == 200
    assert strings.REVIEW_SCORE_REQUIRED in html and strings.REVIEW_BODY_REQUIRED in html
    assert 'aria-invalid="true"' in html


def test_the_team_page_has_no_review_form(team):
    review(team["outsider"], team["project"])
    html = page(signed_in(team["owner"]), team["project"])[1]
    assert "data-reviews" in html and "data-team-note" in html
    assert "data-review-form" not in html
    response = signed_in(team["owner"]).post(
        reverse("projects:review", args=["space-game"]), {"score": "5", "body": "Mine is great"}
    )
    assert response.status_code == 302
    assert not Review.objects.filter(author=team["owner"]).exists()


def test_a_private_projects_review_url_is_a_404(team):
    url = reverse("projects:review", args=["secret-game"])
    assert signed_in(team["outsider"]).post(url, {"score": "5", "body": "Hi"}).status_code == 404


def test_visitors_are_asked_to_sign_in(team):
    html = page(Client(), team["project"])[1]
    assert "data-sign-in-to-review" in html and "data-review-form" not in html
    assert "data-report-bug" not in html
    response = Client().post(reverse("projects:review", args=["space-game"]), {"score": "5"})
    assert response.status_code == 302 and response["Location"].startswith(LOGIN)


def test_an_unverified_member_is_sent_to_verify(team):
    client = signed_in(make_member("nova", verified=False))
    response = client.post(
        reverse("projects:review", args=["space-game"]), {"score": "5", "body": "Hi"}
    )
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("accounts:verify_email"))
    assert not Review.objects.exists()


def test_reviews_are_escaped(team):
    review(team["outsider"], team["project"], body="<script>alert(1)</script>")
    html = page(Client(), team["project"])[1]
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_review_writes_need_csrf(team):
    client = Client(enforce_csrf_checks=True)
    client.force_login(team["outsider"])
    url = reverse("projects:review", args=["space-game"])
    assert client.post(url, {"score": "5", "body": "Hi"}).status_code == 403


# ---------- Reporting and moderating reviews ----------


def test_reviews_can_be_reported_by_others_including_the_team(team):
    target = review(team["outsider"], team["project"])
    url = reverse("reports:create", args=["review", target.pk])
    assert signed_in(team["outsider"]).get(url).status_code == 404  # your own
    for who in ("owner", "other"):
        response = signed_in(team[who]).post(url, {"reason": "spam"})
        assert response.status_code == 302
    assert Report.objects.filter(review=target).count() == 2
    assert "data-reported" in page(signed_in(team["owner"]), team["project"])[1]


def test_a_review_of_a_private_project_cant_be_reported(team):
    target = review(team["outsider"], team["project"])
    Project.objects.filter(pk=team["project"].pk).update(is_public=False)
    url = reverse("reports:create", args=["review", target.pk])
    assert signed_in(team["owner"]).get(url).status_code == 404


def test_moderators_see_and_act_on_a_reported_review(team):
    mo = make_moderator()
    target = review(team["outsider"], team["project"], body="Buy cheap gold at …")
    signed_in(team["owner"]).post(
        reverse("reports:create", args=["review", target.pk]), {"reason": "spam"}
    )
    client = signed_in(mo)
    html = client.get(reverse("moderation:queue")).content.decode()
    assert "Review" in html
    html = client.get(reverse("moderation:content", args=["review", target.pk])).content.decode()
    assert "Buy cheap gold" in html and "Review of Space Game (4/5)" in html
    client.post(
        reverse("moderation:act", args=["review", target.pk]),
        {"action": "remove", "reason": "Spam."},
    )
    target.refresh_from_db()
    assert target.state == "removed"


# ---------- The directory ----------


def explore(client=None, **params):
    return (client or Client()).get(reverse("projects:explore"), params)


def test_the_directory_lists_only_public_projects_to_anyone(team):
    html = explore().content.decode()
    assert 'data-project="space-game"' in html
    assert "secret-game" not in html
    assert "1 public project" in html


def test_the_directory_searches(team):
    Project.objects.create_with_owner(
        team["owner"], name="Lava Run", description="A platformer", is_public=True
    )
    html = explore(q="platformer").content.decode()
    assert 'data-project="lava-run"' in html and 'data-project="space-game"' not in html
    assert "data-no-match" in explore(q="nothing like it").content.decode()


def order(response) -> list[str]:
    html = response.content.decode()
    return [part.split('"', 1)[0] for part in html.split('data-project="')[1:]]


def test_the_directory_sorts(team):
    lava = Project.objects.create_with_owner(team["owner"], name="Lava Run", is_public=True)
    Project.objects.create_with_owner(team["owner"], name="Arctic", is_public=True)
    review(team["outsider"], team["project"], score=3)
    review(team["other"], team["project"], score=3)
    review(team["outsider"], lava, score=5)
    assert order(explore()) == ["arctic", "lava-run", "space-game"]  # newest first
    assert order(explore(sort="name")) == ["arctic", "lava-run", "space-game"][::1]
    assert order(explore(sort="rated")) == ["lava-run", "space-game", "arctic"]  # unrated last
    assert order(explore(sort="reviewed")) == ["space-game", "lava-run", "arctic"]


def test_hidden_reviews_dont_count_in_the_directory(team):
    mo = make_moderator()
    hidden = review(team["outsider"], team["project"], score=1)
    moderation.act_on_content(mo, hidden, "hide", "Abusive.")
    html = explore().content.decode()
    assert "0 reviews" in html and "data-rating" not in html


def test_the_directory_pages_and_survives_hostile_parameters(team):
    for n in range(25):
        Project.objects.create_with_owner(
            make_member(f"m{n}"), name=f"Game {n:02d}", is_public=True
        )
    first, second = explore(sort="name"), explore(sort="name", page="2")
    assert len(order(first)) == 24 and len(order(second)) == 2
    for params in ({"page": "-1"}, {"sort": "drop table"}, {"q": "\x00" * 500}, {"page": "9" * 40}):
        assert explore(**params).status_code == 200


def test_the_directory_answers_htmx_with_its_part(team):
    response = Client().get(reverse("projects:explore"), {"q": "space"}, HTTP_HX_REQUEST="true")
    html = response.content.decode()
    assert '<div id="project-list"' in html and "<html" not in html
    assert response["HX-Push-Url"] == "/projects/explore/?q=space"


def test_the_directory_marks_public_repositories_only(team):
    link(team["project"], private=True)
    assert "data-public-repository" not in explore().content.decode()
    RepositoryLink.objects.update(private=False)
    assert "data-public-repository" in explore().content.decode()


def test_the_directory_is_in_the_rail_and_on_the_projects_page(team):
    html = signed_in(team["owner"]).get(reverse("projects:list")).content.decode()
    assert "data-explore-link" in html
    html = explore(signed_in(team["owner"])).content.decode()
    assert f'href="{reverse("projects:explore")}" class="app-rail-link" aria-current="page"' in html


def test_the_empty_directory(db):
    assert "data-empty" in explore().content.decode()


# ---------- Bug reports and feedback from outside the team ----------

BUG = {
    "kind": "bug",
    "title": "Decals spawn at the origin",
    "description": "After Touched fires, the decal appears at 0, 0, 0.",
    "steps": "1. Add a Part\n2. Wire When touched → Spawn decal\n3. Press F5",
    "engine_version": "0.4.0-alpha.2",
    "platform": "linux",
}


def test_the_public_page_links_to_bug_reports_and_feedback(team):
    html = page(signed_in(team["outsider"]), team["project"])[1]
    assert "?about=space-game&amp;kind=bug" in html
    assert "?about=space-game&amp;kind=feedback" in html
    assert "data-reports-private" in html


def test_an_outsider_reports_a_bug_on_a_public_project(team):
    client = signed_in(team["outsider"])
    form = client.get(reverse("reports:bug_create"), {"about": "space-game", "kind": "feedback"})
    html = form.content.decode()
    assert '<option value="space-game" selected>Space Game</option>' in html
    assert 'value="feedback" required id="id_kind_1" checked' in html
    response = client.post(reverse("reports:bug_create"), {**BUG, "about": "space-game"})
    report = BugReport.objects.get()
    assert response.status_code == 302 and report.project == team["project"]
    # It reaches the project's Owners and Maintainers, and stays private.
    for who, seen in [("owner", True), ("maintainer", True), ("viewer", False), ("other", False)]:
        status = signed_in(team[who]).get(report.get_absolute_url()).status_code
        assert status == (200 if seen else 404), who


def test_an_outsider_cant_report_on_a_private_project(team):
    client = signed_in(team["outsider"])
    html = client.get(reverse("reports:bug_create"), {"about": "secret-game"}).content.decode()
    assert '<option value="secret-game"' not in html and "Secret Game" not in html
    client.post(reverse("reports:bug_create"), {**BUG, "about": "secret-game"})
    assert not BugReport.objects.exists()
    with pytest.raises(PermissionDenied):
        bugs.submit(team["outsider"], project=team["private"], **BUG)


def test_the_api_is_unchanged(team):
    """Public projects aren't in the API: it shows a member their own projects only."""
    assert not Project.objects.visible_to(team["outsider"]).exists()
