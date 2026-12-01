"""Reference photos on bug reports and their comments (Phase 18A): who may see them (the
Phase 14 access matrix, test-first), refusals judged by the bytes, nothing written when a post
is refused, the stored files (WebP, upright, no metadata, private storage only), the counts,
the pages, and files leaving with their report."""

from datetime import timedelta
from io import BytesIO
from pathlib import Path

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from projects.models import Project, ProjectMembership, Role
from reports import bugs, photos
from reports.models import BugActivity, BugPhoto, BugReport

User = get_user_model()
PASSWORD = "correct-horse-battery-staple-42"


@pytest.fixture(autouse=True)
def storage(settings, tmp_path) -> dict[str, Path]:
    """Private and public uploads in their own temporary folders."""
    roots = {"private": tmp_path / "private", "media": tmp_path / "media"}
    settings.MEDIA_ROOT = roots["media"]
    settings.STORAGES = {
        **settings.STORAGES,
        "private": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
            "OPTIONS": {"location": roots["private"], "base_url": None},
        },
    }
    return roots


def stored(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file()) if root.exists() else []


def make_member(username="ada", *, verified: bool = True, **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def signed_in(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def image_bytes(size=(320, 200), kind="PNG", mode="RGB", color="#3366aa", **save) -> bytes:
    out = BytesIO()
    Image.new(mode, size, color).save(out, kind, **save)
    return out.getvalue()


def upload(size=(320, 200), kind="PNG", name=None, **kwargs) -> SimpleUploadedFile:
    name = name or f"shot.{kind.lower()}"
    return SimpleUploadedFile(name, image_bytes(size, kind, **kwargs), f"image/{kind.lower()}")


def processed(count=1, size=(320, 200)) -> list[photos.Processed]:
    return [photos.process(upload(size)) for _ in range(count)]


BUG = {
    "kind": "bug",
    "title": "Decals spawn at the origin",
    "description": "After Touched fires, the decal appears at 0, 0, 0.",
    "steps": "1. Add a Part\n2. Wire When touched → Spawn decal\n3. Press F5",
    "engine_version": "0.4.0-alpha.2",
    "platform": "linux",
}


@pytest.fixture
def team(db):
    """A project with an Owner, a Maintainer and a Viewer; an admin; an outsider; and a
    report the Viewer sent with one photo."""
    owner = make_member("olive")
    project = Project.objects.create_with_owner(owner, name="Space Game")
    maintainer, viewer, other = make_member("max"), make_member("vera"), make_member("val")
    ProjectMembership.objects.create(project=project, user=maintainer, role=Role.MAINTAINER)
    ProjectMembership.objects.create(project=project, user=viewer, role=Role.VIEWER)
    ProjectMembership.objects.create(project=project, user=other, role=Role.VIEWER)
    report = bugs.submit(viewer, project=project, photos=processed(), **BUG)
    return {
        "project": project,
        "report": report,
        "photo": report.photos.get(),
        "owner": owner,
        "maintainer": maintainer,
        "submitter": viewer,
        "other_viewer": other,
        "admin": make_member("adam", is_staff=True),
        "outsider": make_member("otto"),
    }


# ---------- Who may see a photo (TDD) ----------

SEES = ["submitter", "owner", "maintainer", "admin"]
DOESNT = ["other_viewer", "outsider"]


@pytest.mark.parametrize("who", SEES)
@pytest.mark.parametrize("url_name", ["reports:bug_photo", "reports:bug_photo_thumb"])
def test_those_who_see_the_report_see_its_photos(team, who, url_name):
    photo = team["photo"]
    response = signed_in(team[who]).get(reverse(url_name, args=[team["report"].pk, photo.pk]))
    assert response.status_code == 200
    assert response["Content-Type"] == "image/webp"
    assert response["Cache-Control"] == "private, max-age=3600"
    assert response["Cross-Origin-Resource-Policy"] == "same-origin"
    body = b"".join(response.streaming_content)
    field = photo.thumb if url_name.endswith("thumb") else photo.image
    with field.open("rb") as handle:
        assert body == handle.read()


@pytest.mark.parametrize("who", DOESNT)
@pytest.mark.parametrize("url_name", ["reports:bug_photo", "reports:bug_photo_thumb"])
def test_everyone_else_gets_a_404(team, who, url_name):
    url = reverse(url_name, args=[team["report"].pk, team["photo"].pk])
    assert signed_in(team[who]).get(url).status_code == 404


@pytest.mark.parametrize("url_name", ["reports:bug_photo", "reports:bug_photo_thumb"])
def test_a_visitor_gets_a_404(team, url_name):
    url = reverse(url_name, args=[team["report"].pk, team["photo"].pk])
    assert Client().get(url).status_code == 404


def test_engine_report_photos_are_the_submitter_and_admins_only(team):
    report = bugs.submit(team["outsider"], project=None, photos=processed(), **BUG)
    url = report.photos.get().get_absolute_url()
    assert signed_in(team["outsider"]).get(url).status_code == 200
    assert signed_in(team["admin"]).get(url).status_code == 200
    assert signed_in(team["owner"]).get(url).status_code == 404


def test_a_photo_is_only_found_under_its_own_report(team):
    """Another report's photo under a report the member can see is still a 404."""
    mine = bugs.submit(team["outsider"], project=None, photos=processed(), **BUG)
    theirs = team["photo"]
    url = reverse("reports:bug_photo", args=[mine.pk, theirs.pk])
    assert signed_in(team["outsider"]).get(url).status_code == 404
    missing = reverse("reports:bug_photo", args=[mine.pk, 999_999])
    assert signed_in(team["outsider"]).get(missing).status_code == 404


def test_losing_the_role_loses_the_photos(team):
    url = team["photo"].get_absolute_url()
    client = signed_in(team["maintainer"])
    assert client.get(url).status_code == 200
    ProjectMembership.objects.filter(user=team["maintainer"]).update(role=Role.VIEWER)
    assert client.get(url).status_code == 404


def test_photos_are_read_only(team):
    url = team["photo"].get_absolute_url()
    assert signed_in(team["submitter"]).post(url).status_code == 405


def test_a_missing_file_is_a_404(team):
    photo = team["photo"]
    photo.image.storage.delete(photo.image.name)
    assert signed_in(team["submitter"]).get(photo.get_absolute_url()).status_code == 404


# ---------- What an upload must be (TDD) ----------


def refusal_code(file) -> str:
    with pytest.raises(ValidationError) as caught:
        photos.check(file)
    return caught.value.code


def test_type_is_judged_by_the_bytes():
    text = SimpleUploadedFile("shot.png", b"not an image at all", "image/png")
    assert refusal_code(text) == "not_an_image"
    gif = upload(kind="GIF", name="shot.png")
    assert refusal_code(gif) == "wrong_format"
    # A real PNG named and declared as something else is still a PNG.
    disguised = SimpleUploadedFile("notes.txt", image_bytes(), "text/plain")
    photos.check(disguised)


@pytest.mark.parametrize(
    ("size", "code"),
    [
        ((31, 200), "too_small"),
        ((200, 31), "too_small"),
        ((8001, 900), "too_large"),
        ((1001, 100), "bad_ratio"),
        ((100, 1001), "bad_ratio"),
    ],
)
def test_dimensions_are_refused(size, code):
    assert refusal_code(upload(size)) == code


@pytest.mark.parametrize("size", [(32, 32), (320, 32), (32, 320), (1000, 100)])
def test_the_edges_pass(size):
    file = upload(size)
    photos.check(file)
    assert file.tell() == 0


def test_size_in_bytes_is_refused(monkeypatch):
    file = upload()
    monkeypatch.setattr(photos, "MAX_BYTES", file.size - 1)
    assert refusal_code(file) == "too_big"
    monkeypatch.setattr(photos, "MAX_BYTES", file.size)
    photos.check(file)


def test_the_refusal_names_the_file():
    with pytest.raises(ValidationError) as caught:
        photos.check(SimpleUploadedFile("crash.png", b"nope", "image/png"))
    assert "crash.png" in caught.value.messages[0]


def test_a_truncated_file_is_refused_when_processed():
    data = image_bytes((400, 300), "PNG")
    truncated = SimpleUploadedFile("cut.png", data[: len(data) // 2], "image/png")
    with pytest.raises(ValidationError) as caught:
        photos.check(truncated)
        photos.process(truncated)
    assert caught.value.code == "not_an_image"


# ---------- The stored files ----------


def test_stored_files_are_webp_upright_without_metadata(team, storage):
    exif = Image.Exif()
    exif[0x0112] = 6  # orientation: rotate 90° to display
    exif[0x010F] = "Phone maker"  # camera make
    exif[0x0110] = "Phone model"
    source = SimpleUploadedFile(
        "photo.jpg", image_bytes((400, 200), "JPEG", exif=exif), "image/jpeg"
    )
    report = bugs.submit(
        team["owner"], project=team["project"], photos=[photos.process(source)], **BUG
    )
    photo = report.photos.get()
    for field in (photo.image, photo.thumb):
        with field.open("rb") as handle, Image.open(handle) as image:
            assert image.format == "WEBP"
            assert image.size[1] > image.size[0]  # turned upright
            assert not image.getexif()
            assert "exif" not in image.info and "xmp" not in image.info
    assert (photo.image_width, photo.image_height) == (200, 400)
    assert max(photo.thumb_width, photo.thumb_height) <= photos.THUMB_SIDE


def test_large_photos_are_scaled_down_never_up():
    big = photos.process(upload((3000, 1500)))
    with Image.open(big.display) as image:
        assert image.size == (photos.DISPLAY_SIDE, 1200)
    small = photos.process(upload((100, 50)))
    with Image.open(small.display) as image:
        assert image.size == (100, 50)


def test_transparency_is_kept():
    result = photos.process(upload(mode="RGBA", color=(0, 0, 0, 0)))
    with Image.open(result.display) as image:
        assert image.mode == "RGBA"


def test_files_are_private_never_under_media_root(team, storage):
    assert stored(storage["media"]) == []
    files = stored(storage["private"])
    assert len(files) == 2  # the photo and its thumbnail
    assert all(file.suffix == ".webp" for file in files)
    # No URL of its own: the only way to a photo is the view that checks who's asking.
    assert team["photo"].image.storage is photos.private


# ---------- Counts, and nothing written when refused (TDD) ----------


def test_more_than_four_at_once_is_refused(team, storage):
    before = stored(storage["private"])
    with pytest.raises(ValidationError) as caught:
        bugs.submit(team["owner"], project=team["project"], photos=processed(5), **BUG)
    assert "photos" in caught.value.message_dict
    assert stored(storage["private"]) == before


def test_a_report_holds_at_most_twenty_four(team, storage):
    report = team["report"]  # one photo already
    for _ in range(5):
        bugs.comment(team["owner"], report, "More context.", photos=processed(4))
    assert report.photos.count() == 21
    before = stored(storage["private"])
    with pytest.raises(ValidationError) as caught:
        bugs.comment(team["owner"], report, "And these.", photos=processed(4))
    assert "attach no more than 3" in caught.value.message_dict["photos"][0]
    assert stored(storage["private"]) == before
    assert BugActivity.objects.filter(body="And these.").count() == 0
    bugs.comment(team["owner"], report, "Three, then.", photos=processed(3))
    with pytest.raises(ValidationError) as caught:
        bugs.comment(team["owner"], report, "One more.", photos=processed(1))
    assert "already has its 24 photos" in caught.value.message_dict["photos"][0]


def test_the_daily_limit_writes_no_files(team, storage):
    for _ in range(bugs.REPORT_LIMIT):
        bugs.submit(team["outsider"], project=None, **BUG)
    before = stored(storage["private"])
    with pytest.raises(bugs.LimitReached):
        bugs.submit(team["outsider"], project=None, photos=processed(2), **BUG)
    assert stored(storage["private"]) == before


def test_a_failure_after_the_files_are_written_deletes_them(team, storage, monkeypatch):
    before = stored(storage["private"])

    def fail(*args, **kwargs):  # after the first photo's files are written
        raise RuntimeError("the database went away")

    monkeypatch.setattr(BugPhoto, "save", fail)
    with pytest.raises(RuntimeError):
        bugs.comment(team["owner"], team["report"], "Look.", photos=processed(2))
    assert stored(storage["private"]) == before


def test_the_form_refuses_a_fifth_photo_and_saves_nothing(team, storage):
    client = signed_in(team["owner"])
    before = stored(storage["private"])
    data = {**BUG, "about": team["project"].slug, "photos": [upload() for _ in range(5)]}
    response = client.post(reverse("reports:bug_create"), data)
    assert response.status_code == 200
    assert "Attach up to 4 photos at a time." in response.content.decode()
    assert stored(storage["private"]) == before
    assert BugReport.objects.count() == 1


def test_the_form_names_each_refused_file(team):
    client = signed_in(team["owner"])
    bad = SimpleUploadedFile("broken.png", b"nope", "image/png")
    tiny = upload((10, 10), name="tiny.png")
    data = {**BUG, "about": team["project"].slug, "photos": [bad, tiny, upload()]}
    page = client.post(reverse("reports:bug_create"), data).content.decode()
    assert "broken.png isn&#x27;t an image" in page
    assert "tiny.png: use an image at least 32 pixels" in page
    assert 'aria-invalid="true"' in page
    assert BugReport.objects.count() == 1


# ---------- The pages ----------


def test_sending_a_report_with_photos(team, storage):
    client = signed_in(team["owner"])
    data = {**BUG, "about": team["project"].slug, "photos": [upload(), upload((200, 400))]}
    response = client.post(reverse("reports:bug_create"), data)
    report = BugReport.objects.exclude(pk=team["report"].pk).get()
    assert response.status_code == 302
    assert response["Location"] == report.get_absolute_url()
    assert report.photos.filter(activity=None).count() == 2
    page = client.get(report.get_absolute_url()).content.decode()
    assert 'id="bug-photos"' in page
    for number, photo in enumerate(report.photos.all(), start=1):
        assert f'href="{photo.get_absolute_url()}"' in page
        assert f'src="{photo.thumb_url()}"' in page
        assert f'width="{photo.thumb_width}" height="{photo.thumb_height}"' in page
        assert f"Photo {number} of 2, attached by olive" in page


def test_a_report_without_photos_has_no_photos_section(team):
    report = bugs.submit(team["owner"], project=team["project"], **BUG)
    page = signed_in(team["owner"]).get(report.get_absolute_url()).content.decode()
    assert 'id="bug-photos"' not in page
    assert "data-photos" not in page


def test_the_forms_send_files(team):
    client = signed_in(team["owner"])
    for url in (reverse("reports:bug_create"), team["report"].get_absolute_url()):
        page = client.get(url).content.decode()
        assert 'enctype="multipart/form-data"' in page
        assert 'type="file" name="photos"' in page
        assert 'accept="image/png,image/jpeg,image/webp"' in page
        assert "multiple" in page


def test_commenting_with_photos(team):
    client = signed_in(team["maintainer"])
    url = reverse("reports:bug_comment", args=[team["report"].pk])
    response = client.post(url, {"body": "Here's what I see.", "photos": [upload(), upload()]})
    entry = BugActivity.objects.get(body="Here's what I see.")
    assert response.status_code == 302
    assert response["Location"].endswith(f"#activity-{entry.pk}")
    assert entry.photos.count() == 2
    page = client.get(team["report"].get_absolute_url()).content.decode()
    comment = page.split(f'id="activity-{entry.pk}"')[1].split("</article>")[0]
    assert comment.count("data-photo=") == 2
    assert "Photo 2 of 2, attached by max" in comment


def test_a_comment_still_needs_words(team):
    client = signed_in(team["maintainer"])
    url = reverse("reports:bug_comment", args=[team["report"].pk])
    page = client.post(url, {"body": "  ", "photos": [upload()]}).content.decode()
    assert "Write a comment first." in page
    assert team["report"].photos.count() == 1


def test_a_comment_over_the_report_limit_is_a_form_error(team, monkeypatch):
    monkeypatch.setattr(photos, "PER_REPORT", 2)
    client = signed_in(team["maintainer"])
    url = reverse("reports:bug_comment", args=[team["report"].pk])
    page = client.post(url, {"body": "Two more.", "photos": [upload(), upload()]}).content.decode()
    assert "attach no more than 1" in page
    assert not BugActivity.objects.filter(body="Two more.").exists()


def test_a_deleted_members_photos_say_so(team):
    report = team["report"]
    team["submitter"].delete()
    page = signed_in(team["owner"]).get(report.get_absolute_url()).content.decode()
    assert 'alt="Photo 1 of 1"' in page


def test_csrf_protects_sending_photos(team):
    client = Client(enforce_csrf_checks=True)
    client.force_login(team["owner"])
    url = reverse("reports:bug_comment", args=[team["report"].pk])
    assert client.post(url, {"body": "Hi", "photos": [upload()]}).status_code == 403


# ---------- Files leave with their report ----------


def test_deleting_a_report_deletes_its_files(team, storage):
    bugs.comment(team["owner"], team["report"], "Another.", photos=processed(1))
    assert len(stored(storage["private"])) == 4
    team["report"].delete()
    assert stored(storage["private"]) == []
    assert BugPhoto.objects.count() == 0


def test_deleting_the_project_deletes_its_report_files(team, storage):
    team["project"].delete()
    assert stored(storage["private"]) == []


def test_old_reports_keep_working_without_photos(team):
    """Reports from before Phase 18A have none; nothing about them changes."""
    report = BugReport.objects.create(project=team["project"], submitter=team["owner"], **BUG)
    BugReport.objects.filter(pk=report.pk).update(created=timezone.now() - timedelta(days=30))
    assert signed_in(team["owner"]).get(report.get_absolute_url()).status_code == 200
