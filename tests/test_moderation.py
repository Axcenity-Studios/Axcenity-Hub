"""Moderation (Phase 15): the append-only log (test-first), who may moderate, each action,
the queue, the pages and their refusals."""

from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, RequestFactory
from django.utils import timezone

from forums.models import ForumPost
from moderation import services
from moderation.models import AppendOnlyError, ModerationAction
from reports.models import Report
from reports.moderation import Visibility

User = get_user_model()
PASSWORD = "correct-horse-battery-staple-42"
NOW = timezone.now().replace(microsecond=0) - timedelta(hours=1)


def make_member(username="ada", *, verified: bool = True, **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def make_moderator(username="mo"):
    user = make_member(username, is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="moderate"))
    return User.objects.get(pk=user.pk)  # a fresh copy: permissions are cached per object


def signed_in(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def make_post(author, title="Free robux here", **fields) -> ForumPost:
    return ForumPost.objects.create(author=author, title=title, body="Click the link.", **fields)


def report(reporter, content, reason=Report.Reason.SPAM) -> Report:
    return Report.objects.create(reporter=reporter, reason=reason, target=content)


# ---------- The append-only log (TDD) ----------


def take(kind: str, moderator, author, post):
    """Take one action of `kind`, set up so that it's allowed, and return it."""
    reason = f"Reason for {kind}"
    if kind in ("hide", "remove"):
        return services.act_on_content(moderator, post, kind, reason, now=NOW)
    if kind == "restore":
        ForumPost.objects.filter(pk=post.pk).update(state=Visibility.HIDDEN)
        return services.act_on_content(moderator, post, kind, reason, now=NOW)
    if kind == "dismiss":
        report(make_member("rita"), post)
        return services.act_on_content(moderator, post, kind, reason, now=NOW)
    if kind == "warn":
        return services.warn(moderator, author, reason, now=NOW)
    if kind == "restrict":
        return services.restrict(moderator, author, reason, duration="week", now=NOW)
    services.restrict(moderator, author, "First", duration="week", now=NOW - timedelta(minutes=5))
    return services.lift(moderator, author, reason, now=NOW)


def recorded(action) -> dict:
    """Everything a log entry holds, read back from the database."""
    row = ModerationAction.objects.filter(pk=action.pk).values().get()
    row.pop("id")
    return row


@pytest.mark.django_db
@pytest.mark.parametrize("kind", ModerationAction.Kind.values)
def test_every_action_is_recorded_with_its_actor_target_reason_and_time_and_never_changes(kind):
    moderator, author = make_moderator(), make_member("spammer")
    post = make_post(author)
    on_content = kind in ("hide", "remove", "restore", "dismiss")

    action = take(kind, moderator, author, post)

    # Recorded: who acted, on what, about whom, why and when.
    row = recorded(action)
    assert row["kind"] == kind
    assert (row["actor_id"], row["actor_name"]) == (moderator.pk, "mo")
    assert (row["member_id"], row["member_name"]) == (author.pk, "spammer")
    if on_content:
        assert action.content_type.model_class() is ForumPost
        assert action.object_id == post.pk
        assert row["target_label"] == "Free robux here"
    else:
        assert (row["content_type_id"], row["object_id"]) == (None, None)
        assert row["target_label"] == "spammer"
    assert row["reason"] == f"Reason for {kind}"
    assert row["created"] == NOW

    # Never changed or deleted, whichever way the app might try.
    entry = ModerationAction.objects.get(pk=action.pk)
    entry.reason = "Rewritten"
    with pytest.raises(AppendOnlyError):
        entry.save()
    with pytest.raises(AppendOnlyError):
        ModerationAction.objects.filter(pk=action.pk).update(reason="Rewritten")
    with pytest.raises(AppendOnlyError):
        ModerationAction.objects.bulk_update([entry], ["reason"])
    with pytest.raises(AppendOnlyError):
        ModerationAction.objects.update_or_create(pk=action.pk, defaults={"reason": "Rewritten"})
    with pytest.raises(AppendOnlyError):
        entry.delete()
    with pytest.raises(AppendOnlyError):
        ModerationAction.objects.filter(pk=action.pk).delete()
    with pytest.raises(AppendOnlyError):
        ModerationAction.objects.all().delete()
    request = RequestFactory().get("/admin/")
    request.user = make_member("root", is_staff=True, is_superuser=True)
    model_admin = admin.site._registry[ModerationAction]
    assert not model_admin.has_add_permission(request)
    assert not model_admin.has_change_permission(request, entry)
    assert not model_admin.has_delete_permission(request, entry)

    # Deleting the accounts and the content (with the author) leaves the entry as written.
    author.delete()
    moderator.delete()
    assert not ForumPost.objects.filter(pk=post.pk).exists()
    assert recorded(action) == row


# ---------- Who may moderate ----------


def make_comment(author, post, body="Nice decal"):
    from forums.models import Comment

    return Comment.objects.create(author=author, post=post, body=body)


@pytest.mark.django_db
def test_only_active_admins_with_the_moderate_permission_may_moderate():
    from django.contrib.auth.models import AnonymousUser

    inactive = make_moderator("ivan")
    inactive.is_active = False
    inactive.save()
    assert not services.can_moderate(AnonymousUser())
    assert not services.can_moderate(make_member("ada"))
    assert not services.can_moderate(make_member("sam", is_staff=True))  # staff, no permission
    assert not services.can_moderate(inactive)
    assert services.can_moderate(make_moderator())
    assert services.can_moderate(make_member("root", is_staff=True, is_superuser=True))


@pytest.mark.django_db
@pytest.mark.parametrize(
    "act",
    [
        lambda who, author, post: services.act_on_content(who, post, "hide", "Spam"),
        lambda who, author, post: services.warn(who, author, "Spam"),
        lambda who, author, post: services.restrict(who, author, "Spam", duration="day"),
    ],
    ids=["hide", "warn", "restrict"],
)
def test_the_services_refuse_anyone_but_a_moderator_and_record_nothing(act):
    from django.core.exceptions import PermissionDenied

    author = make_member("spammer")
    post = make_post(author)
    for who in (make_member("ada"), make_member("sam", is_staff=True)):
        with pytest.raises(PermissionDenied):
            act(who, author, post)
    assert not ModerationAction.objects.exists()
    post.refresh_from_db()
    assert post.state == Visibility.VISIBLE


@pytest.fixture
def scene(db):
    """A moderator, a spammer's post, a comment and a showcase, each reported once."""
    from showcases import images
    from showcases import services as showcases
    from tests.test_moderation_restrictions import image_file

    moderator, author, rita = make_moderator(), make_member("spammer"), make_member("rita")
    post = make_post(author)
    comment = make_comment(author, make_post(rita, title="Door scripts"))
    showcase = showcases.create_showcase(
        author, title="A lit hall", description="Spam.", image=images.process(image_file())
    )
    for content in (post, comment, showcase):
        report(rita, content)
    return {
        "moderator": moderator,
        "author": author,
        "rita": rita,
        "post": post,
        "comment": comment,
        "showcase": showcase,
    }


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def moderation_urls(scene) -> list[tuple[str, str]]:
    """Every moderation URL a moderator uses (not the member's own standing): method, URL."""
    from django.urls import reverse

    urls = [("get", reverse("moderation:queue")), ("get", reverse("moderation:log"))]
    for name in ("member", "warn", "restrict", "lift"):
        urls.append(
            ("get" if name == "member" else "post", reverse(f"moderation:{name}", args=["spammer"]))
        )
    for kind in ("post", "comment", "showcase"):
        pk = scene[kind].pk
        urls.append(("get", reverse("moderation:content", args=[kind, pk])))
        urls.append(("post", reverse("moderation:act", args=[kind, pk])))
    return urls


def test_every_moderation_page_sends_a_visitor_to_sign_in_and_is_a_404_for_others(scene):
    data = {"action": "hide", "reason": "Spam", "duration": "day"}
    staff = make_member("sam", is_staff=True)  # an admin without the permission
    for method, url in moderation_urls(scene):
        response = getattr(Client(), method)(url, data)
        assert response.status_code == 302 and "/accounts/login/" in response["Location"], url
        for who in (scene["rita"], staff, scene["author"]):
            assert getattr(signed_in(who), method)(url, data).status_code == 404, (who, url)
    assert not ModerationAction.objects.exists()
    scene["post"].refresh_from_db()
    assert scene["post"].state == Visibility.VISIBLE


def test_a_moderator_reaches_every_moderation_page(scene):
    client = signed_in(scene["moderator"])
    for method, url in moderation_urls(scene):
        if method == "get":
            assert client.get(url).status_code == 200, url
    superuser = signed_in(make_member("root", is_staff=True, is_superuser=True))
    assert superuser.get("/moderation/").status_code == 200


def test_unknown_kinds_missing_content_and_members_are_404s_for_a_moderator(scene):
    client = signed_in(scene["moderator"])
    for url in (
        "/moderation/user/1/",
        "/moderation/bugs/1/",
        f"/moderation/post/{scene['post'].pk + 999}/",
        "/moderation/members/nobody/",
        "/moderation/members/nobody/warn/",
    ):
        method = client.post if url.endswith("warn/") else client.get
        assert method(url, {"reason": "x"}).status_code == 404, url


def test_every_moderation_post_needs_a_csrf_token(scene):
    client = Client(enforce_csrf_checks=True)
    client.force_login(scene["moderator"])
    for method, url in moderation_urls(scene):
        if method == "post":
            data = {"action": "hide", "reason": "Spam", "duration": "day"}
            assert client.post(url, data).status_code == 403, url
            assert client.post(url, data, headers={"HX-Request": "true"}).status_code == 403
    assert not ModerationAction.objects.exists()


def test_the_get_pages_refuse_posts_and_the_action_urls_refuse_gets(scene):
    client = signed_in(scene["moderator"])
    pk = scene["post"].pk
    assert client.get(f"/moderation/post/{pk}/act/").status_code == 405
    assert client.get("/moderation/members/spammer/restrict/").status_code == 405


# ---------- Acting on content ----------


@pytest.mark.parametrize("kind", ["post", "comment", "showcase"])
def test_hiding_removing_and_restoring_set_the_state_others_see(scene, kind):
    content, moderator = scene[kind], scene["moderator"]
    model = type(content)
    for action, state in (("hide", "hidden"), ("restore", "visible"), ("remove", "removed")):
        entry = services.act_on_content(moderator, content, action, f"Because {action}")
        content.refresh_from_db()
        assert content.state == state
        assert (entry.from_state, entry.to_state)[1] == state
        shown = model.objects.visible_to(scene["rita"]).filter(pk=content.pk).exists()
        assert shown is (state == "visible")
        assert model.objects.visible_to(moderator).filter(pk=content.pk).exists()


def test_the_same_state_twice_and_dismissing_nothing_are_refused(scene):
    moderator, post = scene["moderator"], scene["post"]
    with pytest.raises(services.ModerationRefused, match="already visible"):
        services.act_on_content(moderator, post, "restore", "Fine")
    services.act_on_content(moderator, post, "hide", "Spam")
    with pytest.raises(services.ModerationRefused, match="already hidden"):
        services.act_on_content(moderator, post, "hide", "Spam again")
    with pytest.raises(services.ModerationRefused, match="no reports waiting"):
        services.act_on_content(moderator, post, "dismiss", "Nothing")
    for action in ("warn", "delete", "", "HIDE"):
        with pytest.raises(services.ModerationRefused):
            services.act_on_content(moderator, post, action, "Spam")
    assert ModerationAction.objects.count() == 1


@pytest.mark.parametrize("reason", ["", "   \n\t ", "x" * 1001])
def test_every_action_needs_a_reason_of_at_most_a_thousand_characters(scene, reason):
    from django.core.exceptions import ValidationError

    moderator, author, post = scene["moderator"], scene["author"], scene["post"]
    for act in (
        lambda: services.act_on_content(moderator, post, "hide", reason),
        lambda: services.warn(moderator, author, reason),
        lambda: services.restrict(moderator, author, reason, duration="day"),
    ):
        with pytest.raises(ValidationError):
            act()
    assert not ModerationAction.objects.exists()
    services.warn(moderator, author, "  " + "x" * 1000 + "  ")
    assert ModerationAction.objects.get().reason == "x" * 1000


def test_dismissing_leaves_the_content_and_its_reports_as_they_were(scene):
    post = scene["post"]
    entry = services.act_on_content(scene["moderator"], post, "dismiss", "Not spam")
    post.refresh_from_db()
    assert post.state == "visible"
    assert (entry.from_state, entry.to_state) == ("visible", "visible")
    assert Report.objects.filter(object_id=post.pk, content_type=entry.content_type).count() == 1


def test_a_comment_is_labelled_by_its_opening_words_and_long_titles_are_cut(scene):
    entry = services.act_on_content(scene["moderator"], scene["comment"], "hide", "Spam")
    assert entry.target_label == "Nice decal"
    long = make_post(scene["author"], title="x" * 120)
    make_comment(scene["author"], long, body="word " * 100)
    assert len(services.label_of(make_comment(scene["author"], long, body="y" * 500))) == 200


# ---------- Warnings and restrictions ----------


def test_moderators_cant_warn_or_restrict_themselves_or_admins(scene):
    moderator = scene["moderator"]
    for target in (
        moderator,
        make_member("sam", is_staff=True),
        make_member("root", is_superuser=True),
    ):
        for act in (
            lambda target=target: services.warn(moderator, target, "No"),
            lambda target=target: services.restrict(moderator, target, "No", duration="day"),
        ):
            with pytest.raises(services.ModerationRefused):
                act()
    assert not ModerationAction.objects.exists()


@pytest.mark.parametrize(
    ("duration", "length"),
    [("day", timedelta(days=1)), ("week", timedelta(days=7)), ("month", timedelta(days=30))],
)
def test_a_restriction_lasts_its_duration_and_no_longer(scene, duration, length):
    moderator, author = scene["moderator"], scene["author"]
    entry = services.restrict(moderator, author, "Spam", duration=duration, now=NOW)
    assert entry.until == NOW + length
    assert services.active_restriction(author, now=NOW + length - timedelta(seconds=1)) == entry
    assert services.active_restriction(author, now=NOW + length) is None


def test_until_lifted_holds_until_lifted_and_a_new_restriction_replaces_the_old(scene):
    moderator, author = scene["moderator"], scene["author"]
    services.restrict(moderator, author, "Spam", duration="indefinite", now=NOW)
    assert services.active_restriction(author, now=NOW + timedelta(days=3650)).until is None
    shorter = services.restrict(
        moderator, author, "Calmer", duration="day", now=NOW + timedelta(hours=1)
    )
    assert services.active_restriction(author, now=NOW + timedelta(hours=2)) == shorter
    assert services.active_restriction(author, now=NOW + timedelta(days=2)) is None


def test_lifting_needs_a_restriction_in_force_and_unknown_durations_are_refused(scene):
    moderator, author = scene["moderator"], scene["author"]
    with pytest.raises(services.ModerationRefused, match="isn't restricted"):
        services.lift(moderator, author, "Nothing to lift")
    services.restrict(
        moderator, author, "Spam", duration="day", now=timezone.now() - timedelta(days=2)
    )
    with pytest.raises(services.ModerationRefused):
        services.lift(moderator, author, "Ran out already")
    for duration in ("", "year", "DAY", "1"):
        with pytest.raises(services.ModerationRefused):
            services.restrict(moderator, author, "Spam", duration=duration)
    assert ModerationAction.objects.count() == 1


def test_a_warning_may_name_the_content_it_is_about(scene):
    entry = services.warn(scene["moderator"], scene["author"], "Spam", content=scene["post"])
    assert (entry.object_id, entry.target_label, entry.member_id) == (
        scene["post"].pk,
        "Free robux here",
        scene["author"].pk,
    )


# ---------- The queue ----------


def test_the_queue_holds_reported_content_until_any_action_and_new_reports_bring_it_back(scene):
    moderator = scene["moderator"]
    keys = lambda: [(item.kind, item.content.pk) for item in services.queue()]  # noqa: E731
    assert keys() == [
        ("post", scene["post"].pk),
        ("comment", scene["comment"].pk),
        ("showcase", scene["showcase"].pk),
    ]
    assert services.waiting_count() == 3
    services.act_on_content(moderator, scene["post"], "dismiss", "Fine")
    services.act_on_content(moderator, scene["comment"], "hide", "Spam")
    assert keys() == [("showcase", scene["showcase"].pk)]
    services.warn(moderator, scene["author"], "Careful", content=scene["showcase"])
    assert services.waiting_count() == 1  # a warning isn't a decision on the showcase
    report(make_member("ola"), scene["post"])
    assert keys() == [("showcase", scene["showcase"].pk), ("post", scene["post"].pk)]


def test_a_queue_item_counts_its_waiting_reports_and_their_reasons(scene):
    post = scene["post"]
    report(make_member("ola"), post)
    report(make_member("ben"), post, reason=Report.Reason.ABUSE)
    item = next(item for item in services.queue() if item.kind == "post")
    assert item.count == 3
    assert item.reasons == [("Spam or advertising", 2), ("Harassment or abuse", 1)]


def test_the_queue_takes_a_fixed_number_of_queries(scene):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    def count():
        with CaptureQueriesContext(connection) as queries:
            services.queue()
        return len(queries)

    few = count()
    for n in range(5):
        report(make_member(f"r{n}"), make_post(scene["author"], title=f"Spam {n}"))
    assert count() == few


def test_the_queue_page_lists_each_item_with_its_reports_and_pages_by_twenty(scene):
    client = signed_in(scene["moderator"])
    body = client.get("/moderation/").content.decode()
    assert body.count("data-review") == 3
    assert "Free robux here" in body and "Spam or advertising" in body
    for n in range(20):
        report(scene["rita"], make_post(scene["author"], title=f"Spam {n}"))
    first = client.get("/moderation/").content.decode()
    assert first.count("data-review") == 20 and "Page 1 of 2" in first
    assert client.get("/moderation/?page=2").content.decode().count("data-review") == 3
    for bad in ("x", "-1", "99", "2&page=1"):
        assert client.get(f"/moderation/?page={bad}").status_code == 200


def test_an_empty_queue_says_so(db):
    body = signed_in(make_moderator()).get("/moderation/").content.decode()
    assert "Nothing to review" in body and "data-empty" in body


# ---------- Reviewing content ----------


def test_the_review_page_shows_the_content_its_reports_and_the_actions_open_to_it(scene):
    from django.urls import reverse

    client, post = signed_in(scene["moderator"]), scene["post"]
    url = reverse("moderation:content", args=["post", post.pk])
    body = client.get(url).content.decode()
    assert "Click the link." in body and "data-waiting" in body
    for value in ("hide", "remove", "dismiss"):
        assert f'value="{value}"' in body
    assert 'value="restore"' not in body
    services.act_on_content(scene["moderator"], post, "remove", "Spam")
    body = client.get(url).content.decode()
    assert 'value="restore"' in body and 'value="remove"' not in body
    assert 'value="dismiss"' not in body and "data-waiting" not in body and "Reviewed" in body
    assert "data-public-link" not in body  # a removed post's page is a 404 for its readers
    assert "mo removed the post “Free robux here”" in body


def test_acting_through_the_page_records_it_and_comes_back_with_a_message(scene):
    from django.urls import reverse

    client, comment = signed_in(scene["moderator"]), scene["comment"]
    url = reverse("moderation:act", args=["comment", comment.pk])
    response = client.post(url, {"action": "hide", "reason": "Spam link"}, follow=True)
    assert response.redirect_chain[-1][0] == reverse(
        "moderation:content", args=["comment", comment.pk]
    )
    assert "Hid the comment." in response.content.decode()
    comment.refresh_from_db()
    assert comment.state == "hidden"
    entry = ModerationAction.objects.get()
    assert (entry.actor_name, entry.reason, entry.kind) == ("mo", "Spam link", "hide")


@pytest.mark.parametrize(
    "data",
    [
        {"action": "hide", "reason": ""},
        {"action": "hide"},
        {"action": "restore", "reason": "Not offered: it's visible"},
        {"action": "nuke", "reason": "Spam"},
        {"reason": "Spam"},
        {"action": "hide", "reason": "x" * 1001},
    ],
)
def test_an_invalid_action_renders_the_page_with_its_error_and_changes_nothing(scene, data):
    from django.urls import reverse

    client, post = signed_in(scene["moderator"]), scene["post"]
    response = client.post(reverse("moderation:act", args=["post", post.pk]), data)
    assert response.status_code == 200
    body = response.content.decode()
    assert 'aria-invalid="true"' in body
    assert not ModerationAction.objects.exists()
    post.refresh_from_db()
    assert post.state == "visible"


def test_warning_from_the_review_page_names_the_content(scene):
    from django.urls import reverse

    client, showcase = signed_in(scene["moderator"]), scene["showcase"]
    url = reverse("moderation:act", args=["showcase", showcase.pk])
    data = {"warn": "on", "warn_reason": "other", "warn_note": "Please post your own work"}
    response = client.post(url, data, follow=True)
    assert "Warned spammer." in response.content.decode()
    entry = ModerationAction.objects.get()
    assert (entry.kind, entry.object_id, entry.member_name) == ("warn", showcase.pk, "spammer")
    assert entry.reason == "Something else: Please post your own work"
    showcase.refresh_from_db()
    assert showcase.state == "visible"  # a warning alone leaves the content as it is
    assert client.post(url, {"warn": "on", "warn_reason": "other"}).status_code == 200
    assert ModerationAction.objects.count() == 1


def test_an_admins_content_has_no_warn_form(scene):
    from django.urls import reverse

    admin_post = make_post(make_member("sam", is_staff=True), title="Rules")
    body = (
        signed_in(scene["moderator"])
        .get(reverse("moderation:content", args=["post", admin_post.pk]))
        .content.decode()
    )
    assert "data-warn-toggle" not in body and "data-act-form" in body


# ---------- A member's page ----------


def test_the_member_page_warns_restricts_and_lifts(scene):
    client, author = signed_in(scene["moderator"]), scene["author"]
    body = client.get("/moderation/members/SPAMMER/").content.decode()  # any case
    assert "In good standing" in body and "data-lift-form" not in body
    response = client.post(
        "/moderation/members/spammer/warn/",
        {"warn_reason": "abuse", "warn_note": "Stop"},
        follow=True,
    )
    assert "Warned spammer." in response.content.decode()
    response = client.post(
        "/moderation/members/spammer/restrict/",
        {"duration": "indefinite", "reason": "Kept on"},
        follow=True,
    )
    body = response.content.decode()
    assert "Restricted spammer until lifted." in body
    assert "Restricted until lifted" in body and "data-lift-form" in body
    assert services.active_restriction(author) is not None
    response = client.post("/moderation/members/spammer/lift/", {"reason": "Appealed"}, follow=True)
    assert "Lifted spammer&#x27;s restriction." in response.content.decode()
    assert services.active_restriction(author) is None
    assert list(ModerationAction.objects.order_by("pk").values_list("kind", flat=True)) == [
        "warn",
        "restrict",
        "lift",
    ]


@pytest.mark.parametrize(
    ("url", "data"),
    [
        ("restrict", {"duration": "year", "reason": "Spam"}),
        ("restrict", {"reason": "Spam"}),
        ("restrict", {"duration": "day", "reason": ""}),
        ("warn", {"reason": "   "}),
        ("lift", {"reason": "Nothing to lift"}),
    ],
)
def test_a_refused_member_action_renders_the_page_with_its_error(scene, url, data):
    response = signed_in(scene["moderator"]).post(f"/moderation/members/spammer/{url}/", data)
    assert response.status_code == 200
    body = response.content.decode()
    assert 'aria-invalid="true"' in body or "isn&#x27;t restricted" in body
    assert not ModerationAction.objects.exists()


def test_the_member_page_offers_no_forms_for_yourself_or_an_admin(scene):
    client = signed_in(scene["moderator"])
    make_member("sam", is_staff=True)
    for name, marker in (("mo", "data-self"), ("sam", "data-admin")):
        body = client.get(f"/moderation/members/{name}/").content.decode()
        assert marker in body and "data-warn-form" not in body and "data-restrict-form" not in body
        assert client.post(f"/moderation/members/{name}/warn/", {"reason": "x"}).status_code == 200
    assert not ModerationAction.objects.exists()


# ---------- The log ----------


def test_the_log_lists_every_action_newest_first_and_searches_and_filters(scene):
    moderator = scene["moderator"]
    services.act_on_content(moderator, scene["post"], "hide", "Robux spam")
    services.warn(moderator, scene["author"], "Second time")
    client = signed_in(moderator)
    body = client.get("/moderation/log/").content.decode()
    assert body.index("mo warned @spammer") < body.index("mo hid the post “Free robux here”")
    only = client.get("/moderation/log/?kind=hide").content.decode()
    assert "mo hid the post" in only and "mo warned" not in only
    found = client.get("/moderation/log/?q=robux").content.decode()
    assert "Robux spam" in found and "Second time" not in found
    assert "data-no-match" in client.get("/moderation/log/?q=nothing-like-it").content.decode()
    oldest = client.get("/moderation/log/?sort=oldest").content.decode()
    assert oldest.index("mo hid") < oldest.index("mo warned")
    for hostile in ("?kind=drop", "?sort=reason", "?page=-1", "?kind=hide&kind=warn"):
        assert client.get("/moderation/log/" + hostile).status_code == 200


def test_the_log_answers_htmx_with_its_part_and_links_only_to_what_still_exists(scene):
    moderator = scene["moderator"]
    services.act_on_content(moderator, scene["post"], "hide", "Spam")
    client = signed_in(moderator)
    part = client.get("/moderation/log/?kind=hide", headers={"HX-Request": "true"})
    assert part["HX-Push-Url"] == "/moderation/log/?kind=hide"
    assert part.content.decode().lstrip().startswith("{#") is False
    assert "data-content-link" in part.content.decode()
    scene["author"].delete()  # takes the post with it
    body = client.get("/moderation/log/").content.decode()
    assert "data-content-link" not in body and "data-member-link" not in body
    assert "(since deleted)" in body and "Free robux here" in body


def test_reasons_and_labels_are_escaped_everywhere(scene):
    moderator = scene["moderator"]
    hostile = make_post(scene["author"], title="<script>alert(1)</script>")
    report(scene["rita"], hostile)
    services.act_on_content(moderator, hostile, "hide", "<b>bold</b>")
    services.warn(moderator, scene["author"], "<img src=x onerror=alert(1)>")
    client = signed_in(moderator)
    for url in (
        "/moderation/",
        f"/moderation/post/{hostile.pk}/",
        "/moderation/log/",
        "/moderation/members/spammer/",
    ):
        body = client.get(url).content.decode()
        assert "<script>alert" not in body and "<b>bold</b>" not in body, url
        assert "<img src=x" not in body, url
    standing = signed_in(scene["author"]).get("/moderation/standing/").content.decode()
    assert "<b>bold</b>" not in standing and "&lt;b&gt;bold&lt;/b&gt;" in standing


# ---------- The member's own standing ----------


def test_a_members_standing_shows_what_was_recorded_and_why_without_who_or_dismissals(scene):
    moderator, author = scene["moderator"], scene["author"]
    services.act_on_content(moderator, scene["post"], "hide", "Robux links")
    services.act_on_content(moderator, scene["comment"], "dismiss", "Fine really")
    services.warn(moderator, author, "Last warning", content=scene["showcase"])
    services.restrict(moderator, author, "Repeated spam", duration="week")
    body = signed_in(author).get("/moderation/standing/").content.decode()
    assert "A moderator hid your post “Free robux here”." in body
    assert "A moderator warned you about your showcase “A lit hall”." in body
    assert "A moderator restricted your account until" in body
    assert "Repeated spam" in body and "data-restricted" in body
    assert "Fine really" not in body and "dismiss" not in body.lower()
    assert ">mo<" not in body and "mo hid" not in body
    clean = signed_in(scene["rita"]).get("/moderation/standing/").content.decode()
    assert "In good standing" in clean and "Nothing recorded" in clean


def test_the_shell_tells_a_restricted_or_recently_warned_member_and_links_their_standing(scene):
    moderator, author = scene["moderator"], scene["author"]
    client = signed_in(author)
    assert "data-standing-notice" not in client.get("/projects/").content.decode()
    services.warn(moderator, author, "Careful", now=timezone.now() - timedelta(days=8))
    assert "data-standing-notice" not in client.get("/projects/").content.decode()
    services.warn(moderator, author, "Careful")
    body = client.get("/projects/").content.decode()
    assert 'data-standing-notice="warned"' in body and "/moderation/standing/" in body
    services.restrict(moderator, author, "Spam", duration="indefinite")
    body = client.get("/forums/new/", follow=True).content.decode()
    assert "Your account is restricted until a moderator lifts it" in body
    body = client.get("/projects/").content.decode()
    assert 'data-standing-notice="restricted"' in body


# ---------- Other pages ----------


def test_the_rail_shows_moderation_and_the_queues_length_to_moderators_only(scene):
    body = signed_in(scene["moderator"]).get("/projects/").content.decode()
    assert 'href="/moderation/"' in body and "data-rail-count>3<" in body
    assert 'href="/moderation/log/"' in body
    for who in (scene["rita"], make_member("sam", is_staff=True)):
        assert 'href="/moderation/"' not in signed_in(who).get("/projects/").content.decode()
    current = signed_in(scene["moderator"]).get("/moderation/log/").content.decode()
    assert 'href="/moderation/log/" class="app-rail-link" aria-current="page"' in current


def test_moderators_see_a_moderate_link_on_posts_comments_and_showcases(scene):
    post, showcase = scene["post"], scene["showcase"]
    comment = make_comment(scene["rita"], post)
    others = (Client(), signed_in(scene["rita"]), signed_in(make_member("sam", is_staff=True)))
    for url, link in (
        (post.get_absolute_url(), f"/moderation/post/{post.pk}/"),
        (post.get_absolute_url(), f"/moderation/comment/{comment.pk}/"),
        (showcase.get_absolute_url(), f"/moderation/showcase/{showcase.pk}/"),
    ):
        assert link in signed_in(scene["moderator"]).get(url).content.decode()
        for client in others:
            assert "data-moderate-link" not in client.get(url).content.decode()


def test_the_admin_lists_the_log_read_only(scene):
    services.warn(scene["moderator"], scene["author"], "Spam")
    client = signed_in(make_member("root", is_staff=True, is_superuser=True))
    assert client.get("/admin/moderation/moderationaction/").status_code == 200
    entry = ModerationAction.objects.get()
    page = client.get(f"/admin/moderation/moderationaction/{entry.pk}/change/")
    assert page.status_code == 200 and 'name="_save"' not in page.content.decode()
    assert (
        client.post(
            f"/admin/moderation/moderationaction/{entry.pk}/delete/", {"post": "yes"}
        ).status_code
        == 403
    )
    assert ModerationAction.objects.filter(pk=entry.pk).exists()


# ---------- seed_moderation_demo ----------


def test_the_demo_seed_fills_the_queue_once_and_makes_nobody_a_moderator(db, settings):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    settings.DEBUG = True
    call_command("seed_moderation_demo", stdout=open("/dev/null", "w"))  # noqa: SIM115
    reports = Report.objects.count()
    kinds = {item.kind for item in services.queue()}
    assert reports == 13 and kinds == {"post", "comment", "showcase"}
    assert len(services.queue()) == 9
    assert all(r.reporter_id != r.target.author_id for r in Report.objects.all())  # never their own
    call_command("seed_moderation_demo", stdout=open("/dev/null", "w"))  # noqa: SIM115
    assert Report.objects.count() == reports
    assert not ModerationAction.objects.exists()
    assert not User.objects.filter(is_staff=True).exists()
    assert not User.objects.filter(user_permissions__codename="moderate").exists()
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_moderation_demo")


# ---------- The action tiles and "Also warn the author" (Phase 15B) ----------


def test_the_action_panel_offers_tiles_with_icons_and_a_warn_toggle_with_a_reason_menu(scene):
    from django.urls import reverse

    body = (
        signed_in(scene["moderator"])
        .get(reverse("moderation:content", args=["post", scene["post"].pk]))
        .content.decode()
    )
    for value in ("hide", "remove", "dismiss"):
        assert f'data-choice="{value}"' in body
    assert body.count('class="mod-choice-icon"') == 3
    assert "data-warn-toggle" in body and 'name="warn_reason"' in body
    for label in ("Spam or advertising", "Harassment or abuse", "Off-topic", "Something else"):
        assert label in body
    assert "data-warn-form" not in body  # one form now


def test_one_submit_acts_and_warns(scene):
    from django.urls import reverse

    client, post = signed_in(scene["moderator"]), scene["post"]
    response = client.post(
        reverse("moderation:act", args=["post", post.pk]),
        {"action": "remove", "reason": "Scam link", "warn": "on", "warn_reason": "spam"},
        follow=True,
    )
    assert "Removed the post. Warned spammer." in response.content.decode()
    kinds = list(ModerationAction.objects.order_by("pk").values_list("kind", "reason"))
    assert kinds == [("remove", "Scam link"), ("warn", "Spam or advertising")]


@pytest.mark.parametrize(
    ("data", "error"),
    [
        ({}, "Choose an action, warn the author, or both."),
        ({"reason": "Spam"}, "Choose an action, warn the author, or both."),
        ({"warn": "on"}, "Choose what the warning is for."),
        ({"warn": "on", "warn_reason": "nonsense"}, "Choose what the warning is for."),
        ({"warn": "on", "warn_reason": "other"}, "Say what the warning is for"),
        ({"action": "hide", "warn": "on", "warn_reason": "spam"}, "Give a reason"),
    ],
)
def test_an_incomplete_action_or_warning_shows_its_error_and_records_nothing(scene, data, error):
    from django.urls import reverse

    response = signed_in(scene["moderator"]).post(
        reverse("moderation:act", args=["post", scene["post"].pk]), data
    )
    body = response.content.decode()
    assert response.status_code == 200 and error in body.replace("&#x27;", "'")
    assert not ModerationAction.objects.exists()
    if data.get("warn"):
        assert 'name="warn" value="on" checked' in body  # kept open with its error


def test_the_action_and_the_warning_happen_together_or_not_at_all(scene, monkeypatch):
    from django.urls import reverse

    def refuse(*args, **kwargs):
        raise services.ModerationRefused("No")

    monkeypatch.setattr(services, "warn", refuse)
    post = scene["post"]
    response = signed_in(scene["moderator"]).post(
        reverse("moderation:act", args=["post", post.pk]),
        {"action": "hide", "reason": "Spam", "warn": "on", "warn_reason": "spam"},
    )
    assert response.status_code == 200
    post.refresh_from_db()
    assert post.state == "visible" and not ModerationAction.objects.exists()


def test_a_member_page_warning_uses_the_reason_menu(scene):
    client = signed_in(scene["moderator"])
    body = client.get("/moderation/members/spammer/").content.decode()
    assert 'name="warn_reason"' in body and 'name="warn_note"' in body
    client.post("/moderation/members/spammer/warn/", {"warn_reason": "off_topic"})
    assert ModerationAction.objects.get().reason == "Off-topic"
