"""Reference photos on bug reports and their comments: what an upload must be, the files the
Hub keeps from it, and where they're kept.

An upload is checked before its pixels are decoded (`check`): its size in bytes, that Pillow
reads its header as PNG, JPEG or WebP (judged by the bytes, never the name or declared type),
and its dimensions. Then it's turned upright, scaled down and re-encoded as WebP twice
(`process`), so the stored files are images the Hub made, with no metadata (no location, no
camera) and none of the upload's bytes.

The files live in the `private` storage (settings.STORAGES, under PRIVATE_MEDIA_ROOT), never
under MEDIA_ROOT, so no web server serves them: `reports.views.BugPhotoView` sends each one to
those who may see its report. Through the storage setting, object storage later is a settings
change.
"""

import uuid
from dataclasses import dataclass
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.signals import setting_changed
from django.dispatch import receiver
from django.utils.functional import LazyObject, empty
from PIL import Image, ImageOps, UnidentifiedImageError

from . import strings

ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}
ACCEPT = "image/png,image/jpeg,image/webp"
MAX_BYTES = 5 * 1024 * 1024
MIN_SIDE = 32
MAX_SIDE = 8000
MAX_RATIO = 10  # a full-page screenshot is long; a strip of pixels isn't a reference
PER_POST = 4  # photos on one report, or on one comment
PER_REPORT = 24  # photos on a report and all its comments together

DISPLAY_SIDE = 2400  # opened full size: sharp on a 2x screen up to 1200 px wide
THUMB_SIDE = 480  # the timeline's thumbnails are at most 240 px: enough for 2x
QUALITY = 85


class _PrivateStorage(LazyObject):
    """settings.STORAGES["private"], looked up when first used and again after the setting
    changes (tests point it at a temporary folder)."""

    def _setup(self):
        self._wrapped = storages["private"]


private = _PrivateStorage()


def private_storage():
    """The storage the photos' file fields use (a callable, so migrations name it)."""
    return private


@receiver(setting_changed)
def _storage_changed(*, setting, **kwargs) -> None:
    if setting in {"STORAGES", "PRIVATE_MEDIA_ROOT"}:
        private._wrapped = empty


def upload_to(instance, filename: str) -> str:
    return f"bugs/{uuid.uuid4().hex}.webp"


def thumb_upload_to(instance, filename: str) -> str:
    return f"bugs/thumbs/{uuid.uuid4().hex}.webp"


def refusal(code: str, name: str) -> ValidationError:
    """An upload's refusal, naming the file so a member sending several knows which."""
    return ValidationError(strings.PHOTO_REFUSED[code].format(name=name), code=code)


def check(upload) -> None:
    """Raise ValidationError (its code a key of strings.PHOTO_REFUSED) unless `upload` is an
    allowed image of an allowed size. Leaves `upload` at its start."""
    name = upload.name or "That file"
    if upload.size > MAX_BYTES:
        raise refusal("too_big", name)
    upload.seek(0)
    try:
        with Image.open(upload) as image:  # reads the header only
            kind, (width, height) = image.format, image.size
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise refusal("not_an_image", name) from None
    finally:
        upload.seek(0)
    if kind not in ALLOWED_FORMATS:
        raise refusal("wrong_format", name)
    if min(width, height) < MIN_SIDE:
        raise refusal("too_small", name)
    if max(width, height) > MAX_SIDE:
        raise refusal("too_large", name)
    if max(width, height) > MAX_RATIO * min(width, height):
        raise refusal("bad_ratio", name)


@dataclass(frozen=True)
class Processed:
    """The two files the Hub keeps from one upload."""

    display: ContentFile
    thumb: ContentFile


def _webp(image: Image.Image, side: int, name: str) -> ContentFile:
    copy = image.copy()
    copy.thumbnail((side, side), Image.Resampling.LANCZOS)  # shrinks only, keeps proportions
    out = BytesIO()
    copy.save(out, "WEBP", quality=QUALITY, method=4)
    return ContentFile(out.getvalue(), name=name)


def process(upload) -> Processed:
    """The files the Hub stores from `upload`: upright (EXIF orientation applied), scaled
    down to DISPLAY_SIDE and THUMB_SIDE, re-encoded as WebP with no metadata. Call check()
    first. A file whose header passed but whose pixels don't decode (truncated) raises
    ValidationError too."""
    name = upload.name or "That file"
    upload.seek(0)
    try:
        with Image.open(upload) as opened:
            opened.seek(0)  # an animated image keeps its first frame
            image = ImageOps.exif_transpose(opened)
            transparent = image.mode in ("RGBA", "LA", "PA") or "transparency" in opened.info
            image = image.convert("RGBA" if transparent else "RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise refusal("not_an_image", name) from None
    finally:
        upload.seek(0)
    return Processed(
        display=_webp(image, DISPLAY_SIDE, "photo.webp"),
        thumb=_webp(image, THUMB_SIDE, "thumb.webp"),
    )
