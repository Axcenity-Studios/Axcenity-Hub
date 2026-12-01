"""Photos and text files on forum posts: what's accepted and refused (by the bytes and the
name), what's stored (the Hub's WebPs with no metadata, text as sent, in private storage),
four at most on creating and editing, removing, who may fetch each (the post's own rule:
hidden posts' files are staff's only), how a text file is sent (a plain-text download that
never runs), previews (Luau highlighted, everything escaped), names, and files leaving with
their post or account."""

from io import BytesIO
from pathlib import Path

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from PIL import Image

from accounts.limits import LimitReached
from forums import attachments, services
from forums.models import Attachment, ForumPost
from reports.moderation import Visibility

User = get_user_model()
PASSWORD = "pw-correct-horse-42"
HTMX = {"HX-Request": "true"}
LUAU = b"part.Touched:Connect(function(otherPart)\n    workspace:SpawnDecal(otherPart.Position)\nend)\n"

pytestmark = pytest.mark.django_db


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


def make_member(username="ada", *, verified=True, **extra):
    email = f"{username}@example.com"
    user = User.objects.create_user(username, email, PASSWORD, **extra)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def signed_in(user) -> Client:
    client = Client()
    client.force_login(user)
    return client


def photo(name="shot.jpg", size=(1200, 800), kind="JPEG", **save) -> SimpleUploadedFile:
    out = BytesIO()
    Image.new("RGB", size, "#3366aa").save(out, kind, **save)
    return SimpleUploadedFile(name, out.getvalue(), content_type=f"image/{kind.lower()}")


def text(name="decal.luau", data=LUAU) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, data, content_type="application/octet-stream")


def words(**extra) -> dict:
    return {"title": "Decals on touch", "body": "Here's my script and a screenshot.", **extra}


def publish(client, *files, **extra):
    return client.post(reverse("forums:create"), {**words(**extra), "attachments": list(files)})


def stored(roots) -> list[Path]:
    return sorted(p for p in roots["private"].rglob("*") if p.is_file())


# ---------- Accepted, and what's kept ----------


def test_a_post_carries_photos_and_text_files_kept_privately(storage):
    client = signed_in(make_member())
    exif = Image.Exif()
    exif[0x010F] = "Camera maker"  # Make
    response = publish(
        client,
        photo(exif=exif.tobytes()),
        text("decal.luau"),
        text("README.md", b"# Notes\n\n<script>alert(1)</script>\n"),
        text("notes.txt", "Héllo, wörld".encode()),
    )
    post = ForumPost.objects.get()
    assert response["Location"] == post.get_absolute_url()
    kinds = [(a.kind, a.name) for a in post.attachments.all()]
    assert kinds == [
        ("image", "shot.jpg"),
        ("file", "decal.luau"),
        ("file", "README.md"),
        ("file", "notes.txt"),
    ]
    # Nothing under MEDIA_ROOT; the photo is the Hub's WebP with no metadata; text as sent.
    assert not storage["media"].exists() or not any(storage["media"].rglob("*.*"))
    assert len(stored(storage)) == 5  # the photo's two files and three texts
    image = post.attachments.get(kind="image")
    with Image.open(image.file.open("rb")) as made:
        assert made.format == "WEBP" and not made.getexif()
    luau = post.attachments.get(name="decal.luau")
    assert luau.file.open("rb").read() == LUAU and luau.size == len(LUAU)
    assert luau.file.name.endswith(".txt")  # never the member's extension


def test_the_page_shows_thumbnails_downloads_and_safe_previews(client):
    author = make_member()
    post = services.create_post(
        author,
        **words(),
        attachments=[
            attachments.prepare(photo()),
            attachments.prepare(text()),
            attachments.prepare(text("README.md", b"# Notes\n<script>alert(1)</script>\n")),
        ],
    )
    html = client.get(post.get_absolute_url()).content.decode()
    image, luau, md = post.attachments.all()
    assert f'src="{image.thumb_url}"' in html and f'href="{image.get_absolute_url()}"' in html
    assert 'alt="A photo attached to the post: shot.jpg"' in html
    assert f'href="{luau.get_absolute_url()}" download' in html
    # Luau in the editor's colours; Markdown is shown as its text, never rendered or run.
    assert '<span class="luau-keyword">function</span>' in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html and "<script>alert(1)" not in html


# ---------- Refused ----------


@pytest.mark.parametrize(
    ("upload", "code"),
    [
        (text("tool.exe", b"MZ\x90\x00"), "wrong_type"),
        (text("page.html", b"<script>alert(1)</script>"), "wrong_type"),
        (text("logo.svg", b"<svg onload=alert(1)>"), "wrong_type"),
        (text("fake.png", b"not an image at all"), "wrong_type"),
        (text("anim.gif", b"GIF89a" + b"\x00" * 20), "wrong_type"),
        (text("big.md", b"x" * (attachments.FILE_MAX_BYTES + 1)), "too_big"),
        (text("latin.txt", "café".encode("latin-1")), "not_text"),
        (text("nul.lua", b"print(1)\x00"), "not_text"),
        (text("empty.md", b"  \n"), "empty"),
        (photo("huge.png", size=(8001, 100), kind="PNG"), "too_large"),
    ],
)
def test_refused_uploads_name_the_file_and_nothing_is_written(storage, upload, code):
    with pytest.raises(ValidationError) as refused:
        attachments.prepare(upload)
    assert refused.value.code == code
    response = publish(signed_in(make_member()), upload)
    assert response.status_code == 200
    assert upload.name in response.content.decode()
    assert not ForumPost.objects.exists() and stored(storage) == []


def test_a_photo_is_judged_by_its_bytes_whatever_its_name(db):
    assert attachments.prepare(photo("screenshot.md")).kind == "image"


def test_names_are_cleaned_never_used_as_paths():
    assert attachments.clean_name("../../etc/passwd.md") == "passwd.md"
    assert attachments.clean_name("C:\\Users\\ada\\decal.luau") == "decal.luau"
    assert attachments.clean_name("a\u202ecod.lua\x00") == "acod.lua"
    long = attachments.clean_name("x" * 300 + ".luau")
    assert len(long) == attachments.NAME_MAX and long.endswith(".luau")


# ---------- Four at most ----------


def test_four_at_most_on_writing(storage):
    response = publish(signed_in(make_member()), *[text(f"f{n}.md", b"# hi") for n in range(5)])
    assert "A post can have 4 photos and files at most." in response.content.decode()
    assert not ForumPost.objects.exists() and stored(storage) == []


def test_editing_adds_and_removes_within_four(storage):
    author = make_member()
    post = services.create_post(
        author,
        **words(),
        attachments=[attachments.prepare(text(f"f{n}.md", b"# hi")) for n in range(3)],
    )
    client = signed_in(author)
    url = reverse("forums:edit", args=[post.pk])
    page = client.get(url).content.decode()
    assert 'name="remove"' in page and 'enctype="multipart/form-data"' in page
    # Two more would make five.
    response = client.post(
        url, {**words(), "attachments": [text("a.md", b"a"), text("b.md", b"b")]}
    )
    assert "already has 3 of 4 photos and files" in response.content.decode()
    assert post.attachments.count() == 3 and len(stored(storage)) == 3
    # Removing one makes room; its file goes.
    first = post.attachments.first()
    response = client.post(
        url,
        {**words(), "remove": [first.pk], "attachments": [text("a.md", b"a"), text("b.md", b"b")]},
    )
    assert response.status_code == 302
    assert [a.name for a in post.attachments.all()] == ["f1.md", "f2.md", "a.md", "b.md"]
    assert len(stored(storage)) == 4


def test_removing_another_posts_attachment_is_ignored(db):
    ada, bob = make_member("ada"), make_member("bob")
    theirs = services.create_post(bob, **words(), attachments=[attachments.prepare(text())])
    mine = services.create_post(ada, **words())
    services.edit_post(ada, mine, **words(), remove=[theirs.attachments.get().pk])
    assert theirs.attachments.count() == 1


def test_the_in_place_edit_form_sends_files(db):
    author = make_member()
    post = services.create_post(author, **words())
    html = signed_in(author).get(reverse("forums:edit", args=[post.pk]), headers=HTMX)
    assert 'hx-encoding="multipart/form-data"' in html.content.decode()
    response = signed_in(author).post(
        reverse("forums:edit", args=[post.pk]), {**words(), "attachments": [text()]}, headers=HTMX
    )
    assert response.status_code == 200 and "decal.luau" in response.content.decode()


def test_a_refused_post_writes_no_files(storage, settings):
    author = make_member()
    for n in range(services.POST_LIMIT):
        services.create_post(author, **words(title=f"Post {n}"))
    with pytest.raises(LimitReached):
        services.create_post(author, **words(), attachments=[attachments.prepare(photo())])
    assert stored(storage) == []


# ---------- Fetching ----------


def test_a_text_file_is_only_ever_a_plain_text_download(client):
    post = services.create_post(
        make_member(), **words(), attachments=[attachments.prepare(text("my decal.luau"))]
    )
    response = client.get(post.attachments.get().get_absolute_url())
    assert response.status_code == 200
    assert b"".join(response.streaming_content) == LUAU
    assert response["Content-Type"] == "text/plain; charset=utf-8"
    assert response["Content-Disposition"] == "attachment; filename*=UTF-8''my%20decal.luau"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert "sandbox" in response["Content-Security-Policy"]
    assert response["Cache-Control"] == "private, max-age=300"


def test_photos_and_thumbnails_are_webp(client):
    post = services.create_post(
        make_member(), **words(), attachments=[attachments.prepare(photo())]
    )
    image = post.attachments.get()
    for url in (image.get_absolute_url(), image.thumb_url):
        response = client.get(url)
        assert response.status_code == 200 and response["Content-Type"] == "image/webp"


def test_a_hidden_posts_files_are_staffs_only_and_ids_never_cross_posts(client):
    author = make_member("ada")
    post = services.create_post(
        author, **words(), attachments=[attachments.prepare(photo()), attachments.prepare(text())]
    )
    other = services.create_post(make_member("bob"), **words())
    image, file = post.attachments.all()
    # Another post's id, or a file's thumbnail: a 404.
    assert client.get(reverse("forums:attachment", args=[other.pk, file.pk])).status_code == 404
    assert (
        client.get(reverse("forums:attachment_thumb", args=[post.pk, file.pk])).status_code == 404
    )
    ForumPost.objects.filter(pk=post.pk).update(state=Visibility.HIDDEN)
    for who in (client, signed_in(author), signed_in(make_member("cara"))):
        for url in (image.get_absolute_url(), image.thumb_url, file.get_absolute_url()):
            assert who.get(url).status_code == 404, url
    staff = signed_in(make_member("staff", is_staff=True))
    assert staff.get(file.get_absolute_url()).status_code == 200


def test_files_leave_with_their_post_and_their_authors_account(storage):
    author = make_member()
    client = signed_in(author)
    publish(client, photo(), text())
    post = ForumPost.objects.get()
    assert len(stored(storage)) == 3
    client.post(reverse("forums:delete", args=[post.pk]))
    assert stored(storage) == [] and not Attachment.objects.exists()
    publish(client, text())
    author.delete()
    assert stored(storage) == []


def test_attaching_needs_a_verified_member_and_a_csrf_token(storage):
    unverified = signed_in(make_member("una", verified=False))
    assert publish(unverified, text()).status_code == 302
    forged = Client(enforce_csrf_checks=True)
    forged.force_login(make_member("bob"))
    assert publish(forged, text()).status_code == 403
    assert stored(storage) == [] and not ForumPost.objects.exists()


def test_moderators_see_a_reported_posts_attachments(db):
    from django.contrib.auth.models import Permission

    post = services.create_post(make_member(), **words(), attachments=[attachments.prepare(text())])
    moderator = make_member("mo", is_staff=True)
    moderator.user_permissions.add(Permission.objects.get(codename="moderate"))
    page = signed_in(User.objects.get(pk=moderator.pk)).get(
        reverse("moderation:content", args=["post", post.pk])
    )
    assert "data-attachments" in page.content.decode()
    assert post.attachments.get().get_absolute_url() in page.content.decode()
