"""Photos and text files on forum posts: what an upload must be, what the Hub keeps from it,
and where it's kept.

- **Photos** go through the bug reports' checks and remaking (reports.photos): PNG, JPEG or
  WebP judged by the bytes, at most 5 MB, re-encoded as the Hub's own WebPs (a display copy
  and a thumbnail), upright, with no metadata.
- **Files** are text only: a name ending in one of TEXT_EXTENSIONS (Markdown, Luau, Lua,
  plain text), at most FILE_MAX_BYTES, valid UTF-8 with no NUL bytes. They're stored as the
  bytes sent under a random name with no extension of the member's, and only ever sent back
  as a plain-text download (forums.views.AttachmentView), never rendered as HTML.
- A post has at most PER_POST of them, photos and files together.

Everything lives in the `private` storage (reports.photos.private), never under MEDIA_ROOT,
so no web server serves it: the view sends each file only to those who may see its post, so
a hidden post's files are hidden with it.
"""

import re
import unicodedata
import uuid
from dataclasses import dataclass
from pathlib import PurePosixPath, PureWindowsPath

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile

from reports import photos

from . import strings

PER_POST = 4
FILE_MAX_BYTES = 256 * 1024
NAME_MAX = 100
# The text files a post may carry, by the end of their name, and how a preview shows them.
TEXT_EXTENSIONS = {
    ".md": "markdown",
    ".markdown": "markdown",
    ".luau": "luau",
    ".lua": "lua",
    ".txt": "text",
}
ACCEPT = f"{photos.ACCEPT},{','.join(sorted(TEXT_EXTENSIONS))}"
PREVIEW_LINES = 200


def upload_to(instance, filename: str) -> str:
    return f"forums/{uuid.uuid4().hex}.{'webp' if instance.kind == 'image' else 'txt'}"


def thumb_upload_to(instance, filename: str) -> str:
    return f"forums/thumbs/{uuid.uuid4().hex}.webp"


def clean_name(raw: str) -> str:
    """A display name for an upload: its last path part (either kind of slash), without
    control or format characters, at most NAME_MAX characters (keeping the extension)."""
    name = PureWindowsPath(PurePosixPath(raw or "").name).name
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip()
    name = re.sub(r"\s+", " ", name) or "file"
    if len(name) > NAME_MAX:
        stem, dot, ext = name.rpartition(".")
        keep = f".{ext}" if dot and len(ext) <= 10 else ""
        name = name[: NAME_MAX - len(keep)] + keep
    return name


def text_language(name: str) -> str:
    """How a text file previews (`markdown`, `luau`, `lua`, `text`), by its name; "" if it
    isn't a text file a post may carry."""
    return TEXT_EXTENSIONS.get(PurePosixPath(name.lower()).suffix, "")


def file_refusal(code: str, name: str) -> ValidationError:
    return ValidationError(strings.FILE_REFUSED[code].format(name=name), code=code)


@dataclass(frozen=True)
class Prepared:
    """What the Hub keeps from one upload: a photo's two WebPs, or a text file's bytes."""

    kind: str  # "image" or "file"
    name: str
    content: ContentFile
    thumb: ContentFile | None = None


def prepare(upload) -> Prepared:
    """Check `upload` and make what the Hub stores from it. A photo (judged by its bytes,
    whatever its name) goes through reports.photos; anything else must be a text file of an
    allowed kind. Raises ValidationError naming the file."""
    name = clean_name(upload.name)
    upload.seek(0)
    head = upload.read(16)
    upload.seek(0)
    looks_like_image = head.startswith((b"\x89PNG", b"\xff\xd8\xff")) or (
        head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    )
    if looks_like_image:
        photos.check(upload)
        made = photos.process(upload)
        return Prepared("image", name, made.display, made.thumb)
    if not text_language(name):
        raise file_refusal("wrong_type", name)
    if upload.size > FILE_MAX_BYTES:
        raise file_refusal("too_big", name)
    data = upload.read(FILE_MAX_BYTES + 1)
    upload.seek(0)
    if len(data) > FILE_MAX_BYTES:
        raise file_refusal("too_big", name)
    if not data.strip():
        raise file_refusal("empty", name)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise file_refusal("not_text", name) from None
    if "\x00" in text:
        raise file_refusal("not_text", name)
    return Prepared("file", name, ContentFile(data, name="file.txt"))
