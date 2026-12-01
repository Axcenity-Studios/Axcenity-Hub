"""A guide's Markdown (guides.markdown), the safety boundary between a member's text and the
page: raw HTML, images and unsafe links never reach it (TDD); Luau highlighting, headings,
tables and code."""

import re
from html.parser import HTMLParser

import pytest

from guides.markdown import render

# What a rendered guide may contain: these tags, with these attributes only.
ALLOWED = {
    "p": set(),
    "h2": set(), "h3": set(), "h4": set(), "h5": set(), "h6": set(),
    "a": {"href", "rel"},
    "strong": set(), "em": set(), "s": set(), "code": set(), "br": set(), "hr": set(),
    "pre": {"tabindex", "aria-label"},
    "div": {"class", "data-language", "role", "tabindex", "aria-label"},
    "span": {"class"},
    "ul": set(), "ol": {"start"}, "li": set(), "blockquote": set(),
    "table": set(), "thead": set(), "tbody": set(), "tr": set(),
    "th": {"style"}, "td": {"style"},
}  # fmt: skip
ALIGN = re.compile(r"\Atext-align:(left|center|right)\Z")
# A link the page may keep: the web, email, or one of the Hub's own paths.
SAFE_HREF = re.compile(r"\A(?:https?://|mailto:|/(?![/\\]))[^\s\x00-\x1f]*\Z", re.I)


class Page(HTMLParser):
    """The tags, attributes and visible words of a rendered guide."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.hrefs, self.words = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "a":
            self.hrefs.append(dict(attrs).get("href"))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_data(self, data):
        self.words.append(data)

    @property
    def text(self) -> str:
        return " ".join("".join(self.words).split())


def read(html: str) -> Page:
    page = Page()
    page.feed(html)
    page.close()
    return page


# (Markdown, words that must still be readable, the link that must be kept or None)
CASES = [
    ("<script>alert(1)</script>", "<script>alert(1)</script>", None),
    ("<img src=x onerror=alert(1)>", "<img src=x onerror=alert(1)>", None),
    ('Hi <b onmouseover="steal()">there</b>', 'Hi <b onmouseover="steal()">there</b>', None),
    ('<div onclick="steal()">\n\nblock\n\n</div>', "block", None),
    ('<iframe src="https://evil.example/"></iframe>', "<iframe", None),
    ("<!-- hidden --> shown", "<!-- hidden --> shown", None),
    ("[click](javascript:alert(1))", "click", None),
    ("[click](JaVaScRiPt:alert(1))", "click", None),
    ("[click](java&#x09;script:alert(1))", "click", None),
    ("[click](&#106;avascript:alert(1))", "click", None),
    ("[click](<java script:alert(1)>)", "click", None),
    ("[click](data:text/html;base64,PHNjcmlwdD4=)", "click", None),
    ("[click](vbscript:msgbox(1))", "click", None),
    ("[click](file:///etc/passwd)", "click", None),
    ("[click](//evil.example/path)", "click", None),
    ("[click](/\\evil.example)", "click", None),
    ("[click](../../admin/)", "click", None),
    ("[click](#top)", "click", None),
    ("<javascript:alert(1)>", "javascript:alert(1)", None),
    ("[click][r]\n\n[r]: javascript:alert(1)", "click", None),
    ('[click](https://example.com "x\\" onmouseover=\\"steal()")', "click", "https://example.com"),
    ("![a diagram](https://evil.example/x.png)", "a diagram", None),
    ("![tracker](https://evil.example/x.png?onerror=alert(1))", "tracker", None),
    ("![x](javascript:alert(1))", "x", None),
    ("[![a picture](https://evil.example/x.png)](https://example.com/)", "a picture",
     "https://example.com/"),
    ("```html\n</code></pre><script>alert(1)</script>\n```", "<script>alert(1)</script>", None),
    ("```luau\nprint(\"</span><script>alert(1)</script>\")\n```", "<script>alert(1)</script>", None),
    ("`<script>`", "<script>", None),
    # The links a guide may keep.
    ("[the docs](https://example.com/docs)", "the docs", "https://example.com/docs"),
    ("[plain web](http://example.com/)", "plain web", "http://example.com/"),
    ("[mail us](mailto:team@example.com)", "mail us", "mailto:team@example.com"),
    ("[scripting](/docs/learn/scripting/)", "scripting", "/docs/learn/scripting/"),
    ("[shouting](HTTPS://EXAMPLE.COM/)", "shouting", "HTTPS://EXAMPLE.COM/"),
    ("<https://example.com/auto>", "https://example.com/auto", "https://example.com/auto"),
]  # fmt: skip


@pytest.mark.parametrize(("markdown", "words", "kept"), CASES)
def test_raw_html_images_and_unsafe_links_never_reach_the_page(markdown, words, kept):
    html = render(markdown)
    page = read(html)

    for tag, attrs in page.tags:
        assert tag in ALLOWED, f"<{tag}> reached the page: {html}"
        assert set(attrs) <= ALLOWED[tag], f"<{tag} {attrs}> reached the page: {html}"
        if "style" in attrs:
            assert ALIGN.match(attrs["style"]), html
    for href in page.hrefs:
        assert href and SAFE_HREF.match(href), f"unsafe link {href!r}: {html}"
    assert page.hrefs == ([kept] if kept else []), html
    for tag, attrs in page.tags:
        if tag == "a" and not attrs["href"].startswith("/"):
            assert set(attrs.get("rel", "").split()) >= {"nofollow", "noopener", "ugc"}, html
    # Whatever was refused, its words are still there to read.
    assert words in page.text, html


# ---------- What a guide may use ----------


def test_headings_sit_under_the_pages_title():
    html = render("# One\n\n## Two\n\n###### Six")
    assert "<h2>One</h2>" in html and "<h3>Two</h3>" in html and "<h6>Six</h6>" in html
    assert "<h1" not in html


def test_luau_is_highlighted_in_the_editors_colours_and_other_code_is_plain_text():
    html = render(
        "```luau\npart.Touched:Connect(function(otherPart)\n"
        '    workspace:SpawnDecal("x")\nend)\n```'
    )
    assert '<div class="doc-code" data-language="luau">' in html
    assert 'aria-label="Luau code"' in html
    assert '<span class="luau-keyword">function</span>' in html
    assert '<span class="luau-string">&quot;x&quot;</span>' in html
    plain = render("```python\nprint('hi')\n```")
    assert 'data-language="python"' in plain and "luau-" not in plain
    assert 'aria-label="Code"' in plain
    # A language that isn't a word isn't repeated into the page.
    odd = render('```x"onmouseover=1\ncode\n```')
    assert "data-language" not in odd and "onmouseover" not in odd.split("<code>")[0]


def test_tables_strikethrough_lists_and_quotes():
    html = render("| a | b |\n|:-|-:|\n| 1 | 2 |\n\n~~old~~\n\n- one\n- two\n\n> quoted")
    assert '<div class="doc-table" role="region" tabindex="0" aria-label="Table"><table>' in html
    assert '<th style="text-align:left">a</th>' in html
    assert "<s>old</s>" in html and "<li>one</li>" in html and "<blockquote>" in html


def test_an_image_reads_as_its_description_and_a_link_without_rel_stays_on_the_hub():
    assert render("![the hall at night](https://example.com/x.png)") == (
        "<p>[Image: the hall at night]</p>\n"
    )
    assert render("![](https://example.com/x.png)") == "<p></p>\n"
    assert render("[docs](/docs/)") == '<p><a href="/docs/">docs</a></p>\n'
