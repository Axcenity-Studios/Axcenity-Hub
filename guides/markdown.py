"""Rendering a guide's Markdown: a safety boundary, since members write it.

- markdown-it-py runs CommonMark plus tables and strikethrough with **raw HTML off**: any
  `<tag>` in a guide is shown as text. (Should a raw-HTML token ever appear, it's escaped.)
- **No images:** an image renders as its description, in words.
- **Links** reach `safe_href`, the one gate (markdown-it's own check is switched off so that
  nothing skips it): only `http://`, `https://`, `mailto:` and the Hub's own paths (`/docs/…`;
  never `//host` or `/\\host`) are kept; a refused link renders as its words. A kept link
  carries only its `href`; one leaving the Hub gets `rel="nofollow noopener ugc"`.
- **Headings** move down a level (`#` is an `<h2>`): the guide's title is the page's `<h1>`.
- **Code** blocks fenced `luau` or `lua` are highlighted in the editor's colours, as in the
  docs (documentation.highlight); any other language is escaped text.

The HTML is made each time a guide is shown, never stored, so a fix here covers every guide.
"""

import re

from django.utils.html import escape
from markdown_it import MarkdownIt
from markdown_it.token import Token

from documentation import highlight

from . import strings

# A link a guide may keep, judged on the address as markdown-it normalised it (entities
# decoded, spaces and controls percent-encoded): the web, email, or a path on the Hub.
_SAFE_HREF = re.compile(
    r"\A(?:https?://[^/\s]|mailto:[^\s]|/(?![/\\]|%5c|%2f))[^\s\x00-\x1f\x7f]*\Z", re.I
)
# A fence's language, as the page may name it.
_LANGUAGE = re.compile(r"\A[a-z0-9+#.-]{1,20}\Z")
# Links that leave the Hub: the guide's author vouches for them, the Hub doesn't.
EXTERNAL_REL = "nofollow noopener ugc"


def safe_href(href: str) -> bool:
    """Whether a guide may link to `href` (as markdown-it normalised it)."""
    return bool(_SAFE_HREF.match(href))


def _markdown() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False})
    md.enable(["table", "strikethrough"])
    # Every link reaches safe_href, which is stricter; nothing slips past it.
    md.validateLink = lambda url: True
    rules = md.add_render_rule
    rules("link_open", _render_link_open)
    rules("link_close", _render_link_close)
    rules("image", _render_image)
    rules("fence", _render_fence)
    rules("code_block", _render_fence)
    rules("table_open", _render_table_open)
    rules("table_close", lambda self, tokens, idx, options, env: "</table></div>\n")
    rules("html_block", lambda self, tokens, idx, options, env: escape(tokens[idx].content))
    rules("html_inline", lambda self, tokens, idx, options, env: escape(tokens[idx].content))
    return md


def _render_link_open(self, tokens, idx, options, env):
    href = tokens[idx].attrGet("href") or ""
    if not safe_href(href):
        tokens[idx].meta["refused"] = True
        return ""
    rel = "" if href.startswith("/") else f' rel="{EXTERNAL_REL}"'
    return f'<a href="{escape(href)}"{rel}>'


def _render_link_close(self, tokens, idx, options, env):
    # The matching opener is the nearest unclosed link_open before this token.
    depth = 0
    for token in reversed(tokens[:idx]):
        if token.type == "link_close":
            depth += 1
        elif token.type == "link_open":
            if depth == 0:
                return "" if token.meta.get("refused") else "</a>"
            depth -= 1
    return ""


def _render_image(self, tokens, idx, options, env):
    alt = "".join(child.content for child in tokens[idx].children or ()).strip()
    return escape(strings.IMAGE_REFUSED.format(alt=alt)) if alt else ""


def _render_fence(self, tokens, idx, options, env):
    token = tokens[idx]
    language = (token.info or "").strip().split(" ")[0].lower()
    if not _LANGUAGE.match(language):
        language = ""
    luau = language in highlight.LUAU_LANGUAGES
    label = strings.LUAU_CODE_LABEL if luau else strings.CODE_LABEL
    data = f' data-language="{escape(language)}"' if language else ""
    return (
        f'<div class="doc-code"{data}><pre tabindex="0" aria-label="{label}"><code>'
        f"{highlight.highlight(token.content, language)}</code></pre></div>\n"
    )


def _render_table_open(self, tokens, idx, options, env):
    return (
        f'<div class="doc-table" role="region" tabindex="0" aria-label="{strings.TABLE_LABEL}">'
        "<table>\n"
    )


def _shift_headings(tokens: list[Token]) -> None:
    for token in tokens:
        if token.type in ("heading_open", "heading_close"):
            token.tag = f"h{min(int(token.tag[1]) + 1, 6)}"


_MD = _markdown()


def render(text: str) -> str:
    """A guide's Markdown body as HTML that's safe to put in a page (see the module's
    rules: no raw HTML, no images, only safe links)."""
    tokens = _MD.parse(text)
    _shift_headings(tokens)
    return _MD.renderer.render(tokens, _MD.options, {})
