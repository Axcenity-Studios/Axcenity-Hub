"""Who set an entry's review status, when, where and why (user request, 2026-11-05).

Recorded the same way from the drawer and from the API (SavedAsset.save_review and
explain_status), and private like the rest of the review.
"""

import pytest
from django.test import Client
from django.urls import reverse

from providers import PROVIDERS

pytestmark = pytest.mark.django_db


@pytest.fixture
def entry(member, make_asset):
    from catalog.models import SavedAsset

    return SavedAsset.objects.create(user=member, asset=make_asset())


def _update(client, entry, data, **headers):
    headers.setdefault("HTTP_HX_REQUEST", "true")
    return client.post(reverse("catalog:update", args=[entry.pk]), data, **headers)


def test_saving_records_the_first_status_and_who_saved_it(member, make_asset, monkeypatch):
    from catalog.library import save_to_library
    from catalog.models import StatusChange

    make_asset(provider="polyhaven", external_id="red_brick_03")
    for provider in PROVIDERS:
        monkeypatch.setattr(provider, "fetch_record", lambda *a: pytest.fail("no fetch"))
    entry, created = save_to_library(member, "polyhaven", "red_brick_03")
    change = entry.status_changes.get()
    assert created and (change.status, change.changed_by, change.via) == (
        "to_review",
        member,
        "site",
    )
    # Saving it again records nothing new.
    save_to_library(member, "polyhaven", "red_brick_03")
    assert StatusChange.objects.count() == 1


def test_a_status_change_records_who_when_and_where(member_client, member, entry):
    response = _update(member_client, entry, {"status": "approved"})
    assert response.status_code == 200
    change = entry.status_changes.get()
    assert (change.status, change.changed_by, change.via, change.reason) == (
        "approved",
        member,
        "site",
        "",
    )
    html = response.content.decode()
    # The note and an empty reason box come back out of band.
    assert '<div id="entry-status-note" class="entry-status-note" hx-swap-oob="true">' in html
    assert "Approved" in html and "by you" in html
    assert 'id="entry-status-reason"' in html and 'placeholder="Why is it approved?' in html


def test_the_same_status_again_records_nothing(member_client, entry):
    _update(member_client, entry, {"status": "to_review"})
    _update(member_client, entry, {"rating": "4"})
    _update(member_client, entry, {"notes": "Tiles well."})
    assert not entry.status_changes.exists()


def test_a_reason_goes_on_the_latest_change(member_client, member, entry):
    _update(member_client, entry, {"status": "rejected"})
    response = _update(member_client, entry, {"status_reason": "  Seams   show at 4K.  "})
    assert response.status_code == 200
    change = entry.status_changes.get()
    assert change.reason == "Seams show at 4K."
    html = response.content.decode()
    assert "“Seams show at 4K.”" in html
    # Only the note comes back, so the box being typed in is left alone.
    assert 'id="entry-status-reason"' not in html
    # A new status starts without a reason, and the history keeps both.
    _update(member_client, entry, {"status": "testing"})
    assert list(entry.status_changes.values_list("status", "reason")) == [
        ("testing", ""),
        ("rejected", "Seams show at 4K."),
    ]


def test_a_reason_for_a_status_with_no_record_makes_one(member_client, member, entry):
    _update(member_client, entry, {"status_reason": "Waiting on the art lead."})
    change = entry.status_changes.get()
    assert (change.status, change.reason, change.changed_by) == (
        "to_review",
        "Waiting on the art lead.",
        member,
    )


def test_a_reason_over_the_limit_is_a_400_that_saves_nothing(member_client, entry):
    response = _update(member_client, entry, {"status_reason": "x" * 301})
    assert response.status_code == 400
    assert "A reason can be up to 300 characters." in response.content.decode()
    assert not entry.status_changes.exists()


def test_the_drawer_shows_who_set_it_why_and_the_history(member_client, entry):
    _update(member_client, entry, {"status": "testing"})
    _update(member_client, entry, {"status_reason": "Trying it in the dungeon level."})
    _update(member_client, entry, {"status": "approved"})
    html = member_client.get(reverse("catalog:entry", args=[entry.pk]), HTTP_HX_REQUEST="true")
    html = html.content.decode()
    note = html.split('id="entry-status-note"', 1)[1].split('id="entry-status-reason"', 1)[0]
    assert "Approved" in note and "by you" in note
    assert "History · 2 changes" in note
    assert "<q>Trying it in the dungeon level.</q>" in note


def test_an_entry_with_no_record_says_since_when(member_client, entry):
    html = member_client.get(reverse("catalog:entry", args=[entry.pk])).content.decode()
    assert "since you saved it on" in html and "History" not in html


def test_a_plain_reason_post_goes_back_to_the_entry(member_client, entry):
    response = member_client.post(
        reverse("catalog:update", args=[entry.pk]), {"status_reason": "ok"}
    )
    assert response.status_code == 302 and response["Location"] == reverse(
        "catalog:entry", args=[entry.pk]
    )


def test_another_members_entry_is_a_404_and_gains_no_reason(entry, django_user_model):
    other = Client()
    other.force_login(django_user_model.objects.create_user("other_member"))
    assert _update(other, entry, {"status_reason": "mine now"}).status_code == 404
    assert _update(other, entry, {"status": "approved"}).status_code == 404
    assert not entry.status_changes.exists()


def test_a_reason_needs_csrf(member, entry):
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(member)
    assert _update(strict, entry, {"status_reason": "no token"}).status_code == 403
    assert not entry.status_changes.exists()


# ---------------------------------------------------------------- the API


def _api(client, entry, data, method="patch"):
    return getattr(client, method)(
        reverse("api:library_entry", args=[entry.pk]), data, content_type="application/json"
    )


def _history(entry):
    return list(entry.status_changes.values_list("status", "reason", "via", "changed_by"))


def test_the_api_records_a_status_change_with_its_reason(member_api, member, entry):
    response = _api(member_api, entry, {"status": "approved", "status_reason": "Signed off."})
    assert response.status_code == 200
    change = entry.status_changes.get()
    assert (change.status, change.reason, change.via, change.changed_by) == (
        "approved",
        "Signed off.",
        "api",
        member,
    )
    body = response.json()
    assert body["status_change"]["by"] == member.username
    assert (
        body["status_change"]["reason"] == "Signed off." and body["status_change"]["via"] == "api"
    )
    assert "status_reason" not in body  # write-only


def test_the_api_can_explain_the_current_status_alone(member_api, entry):
    _api(member_api, entry, {"status": "rejected"})
    _api(member_api, entry, {"status_reason": "Wrong scale."})
    assert list(entry.status_changes.values_list("status", "reason")) == [
        ("rejected", "Wrong scale.")
    ]


@pytest.mark.parametrize("method", ["patch", "put"])
def test_the_same_status_again_through_the_api_records_nothing(member_api, member, entry, method):
    _api(member_api, entry, {"status": "testing", "status_reason": "First pass."})
    before = _history(entry)

    for _ in range(3):
        response = _api(member_api, entry, {"status": "testing", "notes": "again"}, method)
        assert response.status_code == 200

    # No duplicate record, and the reason given with the change is kept.
    assert _history(entry) == before == [("testing", "First pass.", "api", member.pk)]


def test_an_api_change_after_a_website_change_is_a_new_record_with_each_ones_via(
    member_client, member_api, member, entry
):
    # The drawer sends the status, then its reason from the reason's own form.
    _update(member_client, entry, {"status": "testing"})
    _update(member_client, entry, {"status_reason": "On the site."})
    _api(member_api, entry, {"status": "testing"})  # the same status: nothing new
    _api(member_api, entry, {"status": "approved", "status_reason": "  From   a script. "})

    assert _history(entry) == [
        ("approved", "From a script.", "api", member.pk),
        ("testing", "On the site.", "site", member.pk),
    ]


def test_an_api_reason_is_kept_until_the_status_changes_or_a_new_reason_replaces_it(
    member_api, entry
):
    _api(member_api, entry, {"status": "rejected", "status_reason": "Wrong scale."})
    _api(member_api, entry, {"rating": 2, "notes": "still no"})
    _api(member_api, entry, {"notes": "n", "rating": 1, "status": "rejected"}, "put")
    assert entry.status_changes.get().reason == "Wrong scale."

    _api(member_api, entry, {"status_reason": "Wrong scale and wrong colour."})
    assert entry.status_changes.get().reason == "Wrong scale and wrong colour."

    body = _api(member_api, entry, {"status": "approved"}).json()
    assert body["status_change"]["reason"] == ""
    assert entry.status_changes.count() == 2


def test_a_reason_over_the_limit_through_the_api_is_a_400_that_saves_nothing(member_api, entry):
    response = _api(member_api, entry, {"status": "approved", "status_reason": "x" * 301})
    assert response.status_code == 400
    assert "status_reason" in response.json()
    entry.refresh_from_db()
    assert entry.status == "to_review"
    assert not entry.status_changes.exists()


def test_saving_through_the_api_records_the_first_status_via_the_api(
    member_api, member, monkeypatch
):
    from tests.toolbox.test_library_save import full_record

    for source in PROVIDERS:
        monkeypatch.setattr(source, "fetch_record", lambda external_id: full_record())
    response = member_api.post(
        reverse("api:library_list"),
        {"provider": "polyhaven", "external_id": "red_brick_03", "status": "testing",
         "status_reason": "Trying it out."},
        content_type="application/json",
    )  # fmt: skip
    assert response.status_code == 201
    body = response.json()
    assert body["status_change"]["via"] == "api"
    assert body["status_change"]["reason"] == "Trying it out."
    from catalog.models import SavedAsset

    entry = SavedAsset.objects.get(user=member)
    assert _history(entry) == [("testing", "Trying it out.", "api", member.pk)]


def test_the_api_cannot_touch_another_members_history(member, make_member, api_client_for, entry):
    _api(api_client_for(member), entry, {"status": "testing", "status_reason": "Mine."})
    before = _history(entry)
    intruder = api_client_for(make_member("intruder"))

    for data in (
        {"status": "rejected", "status_reason": "Theirs now."},
        {"status_reason": "Theirs now."},
        {"status": "testing"},
    ):
        for method in ("patch", "put"):
            assert _api(intruder, entry, data, method).status_code == 404
    assert intruder.delete(reverse("api:library_entry", args=[entry.pk])).status_code == 404

    assert _history(entry) == before
    entry.refresh_from_db()
    assert entry.status == "testing"


def test_the_api_shows_no_status_change_before_one_is_recorded(member_api, entry):
    body = member_api.get(reverse("api:library_entry", args=[entry.pk])).json()
    assert body["status_change"] is None


def test_the_api_list_carries_each_status_change(member_api, entry):
    _api(member_api, entry, {"status": "testing"})
    results = member_api.get(reverse("api:library_list")).json()["results"]
    assert results[0]["status_change"]["status"] == "testing"


def test_the_drawer_says_when_the_api_set_it(member_client, member_api, entry):
    _api(member_api, entry, {"status": "approved"})
    html = member_client.get(reverse("catalog:entry", args=[entry.pk])).content.decode()
    assert "via the API" in html
