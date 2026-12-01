"""The features page (/features/): every section, its media, the comparison, and honesty.

Copy is data (content.FEATURES_*, COMPARISON), every frame is in the media manifest and
captioned for what it is, and the Luau samples use only members the engine documents.
"""

import json
import re

import pytest
from django.conf import settings
from django.urls import reverse
from django.utils.html import escape

from marketing import content

from .test_home import NOT_COPY, SHELL_LABELS, _copy, _visible

pytestmark = pytest.mark.django_db

URL = "/features/"
BLOCKS = [
    content.FEATURES_HERO,
    content.FEATURES_SECTIONS,
    content.FEATURES_MORE,
    content.COMPARISON,
    content.FEATURES_FINAL,
]
COPY = {text for block in BLOCKS for text in _copy(block)}
API = settings.BASE_DIR / "documentation" / "content" / "api" / "classes"


@pytest.fixture
def page(client):
    response = client.get(URL)
    assert response.status_code == 200
    return response.content.decode()


def _section(html: str, section_id: str) -> str:
    return html.split(f'<section id="{section_id}"', 1)[1].split("</section>", 1)[0]


# ---------- The page ----------


def test_it_is_a_public_page_in_the_nav(page):
    assert reverse("marketing:features") == URL
    assert "<title>Features · Axcenity</title>" in page
    assert page.count("<h1") == 1
    # The nav's Features link is this page, and marked as the current one here.
    assert re.search(
        r'<a href="/features/" class="nav-link"[^>]*aria-current="page">Features</a>', page
    )
    assert content.Link("Features", url_name="marketing:features") in content.NAV_LINKS


def test_every_section_is_there_in_order(page):
    order = [
        "overview",
        *[section.slug for section in content.FEATURES_SECTIONS],
        "more",
        "compare",
        "start",
    ]
    positions = [page.index(f'<section id="{section_id}"') for section_id in order]
    assert positions == sorted(positions)
    # The scroll ruler indexes the same sections.
    for section_id, _ in content.FEATURES_RULER:
        assert f'id="{section_id}"' in page, section_id


def test_the_jump_list_links_every_feature(page):
    jump = _section(page, "overview").split('class="ft-jump', 1)[1].split("</nav>", 1)[0]
    for section in content.FEATURES_SECTIONS:
        assert f'href="#{section.slug}"' in jump
        assert escape(section.label) in jump


def test_every_visible_word_is_content(page):
    stray = [chunk for chunk in _visible(page).chunks if chunk not in COPY | SHELL_LABELS]
    assert not stray, stray
    for text in COPY:
        in_attribute = escape(json.dumps(text, ensure_ascii=False)[1:-1])
        assert escape(text) in page or in_attribute in page, text


def test_the_code_on_the_page_is_the_samples_exactly(page):
    code = "".join(_visible(page).code)
    for section in content.FEATURES_SECTIONS:
        if section.code:
            assert section.code in code, section.slug


# ---------- Media ----------


def test_each_feature_shows_its_media_captioned_for_what_it_is(page):
    for section in content.FEATURES_SECTIONS:
        html = _section(page, section.slug)
        assert "slot" not in html
        assert (
            f'<figcaption class="media-cap micro">{escape(section.media.caption)}</figcaption>'
            in html
        )
        assert "section" in section.media.display, section.slug
        # A drawing of the editor is a dark viewport in both schemes; a capture is not.
        viewport = 'class="media viewport' in html
        assert viewport == bool(section.media.drawn), section.slug
        if section.media.loop:
            assert f'data-loop="{section.media.loop}"' in html


def test_the_weather_drawing_is_illustrative_and_shows_the_samples_values(page):
    weather = content.MEDIA["weather"]
    assert weather.kind == "illustrative" and weather.caption.startswith("Illustrative")
    html = _section(page, "weather")
    assert f'aria-label="{escape(weather.alt)}"' in html
    for name, value in weather.labels["rows"]:
        assert f"<dt>{name}</dt><dd>{value}</dd>" in html
        assert f"weather.{name} = " in content.FEATURES_WEATHER_LUAU
        assert value in content.FEATURES_WEATHER_LUAU.split(f"weather.{name} = ", 1)[1]


def test_the_page_loads_the_loops_and_the_reveals(page):
    assert re.search(r'<script type="module" src="/static/reel/loops/main\.js\?v=\d+">', page)
    assert re.search(r'<script src="/static/js/home\.js\?v=\d+" defer></script>', page)


# ---------- The Luau samples are the engine's real API ----------


def _members(cls: str) -> set[str]:
    return set(re.findall(r"^#### (\w+)", (API / f"{cls}.md").read_text(encoding="utf-8"), re.M))


def test_the_weather_sample_sets_only_real_weather_properties():
    sample = content.FEATURES_WEATHER_LUAU
    assert 'Instance.new("Weather")' in sample
    assert "weather.Parent = game.Lighting" in sample
    used = set(re.findall(r"^weather\.(\w+) = ", sample, re.M)) - {"Parent"}
    assert used and used <= _members("Weather"), used - _members("Weather")


def test_the_animator_sample_calls_only_real_animator_methods():
    used = set(re.findall(r"animator:(\w+)\(", content.FEATURES_ANIMATOR_LUAU))
    assert used and used <= _members("Animator"), used - _members("Animator")


def test_logic_uses_the_real_blocks_and_their_translation():
    scripting = next(s for s in content.FEATURES_SECTIONS if s.slug == "scripting")
    text = " ".join(_copy(scripting))
    assert "When touched → Spawn decal" in text
    assert "part.Touched:Connect(function(otherPart)" in text
    assert "workspace:SpawnDecal(" in text
    assert "OnTriggerEnter" not in text
    assert [way.title for way in scripting.ways] == ["Blocks", "Graph", "Luau"]


# ---------- The comparison ----------


def test_the_comparison_is_a_table_with_every_engine_and_row(page):
    compare = _section(page, "compare")
    engines = content.COMPARISON["engines"]
    assert engines[0] == "Axcenity Engine"
    assert compare.count('<th scope="col"') == len(engines) + 1
    rows = content.COMPARISON["rows"]
    assert compare.count('<th scope="row">') == len(rows)
    for row in rows:
        assert len(row.others) == len(engines) - 1, row.topic
        cells = [row.axcenity, *row.others]
        assert f'<th scope="row">{escape(row.topic)}</th>' in compare
        for cell in cells:
            assert f">{escape(cell)}</td>" in compare, (row.topic, cell)
    # It scrolls inside its own frame on phones, so the keyboard can reach it.
    assert re.search(r'<div class="ft-table panel mt-12" tabindex="0" role="region"', compare)


def test_the_comparison_is_honest_about_axcenity():
    rows = {row.topic: row for row in content.COMPARISON["rows"]}
    assert "Alpha" in rows["Maturity"].axcenity
    assert rows["Source code"].axcenity == "Open source, Apache 2.0"
    assert rows["Scripting"].axcenity == "Typed Luau"
    # Desktop only: no mobile, web or console export is claimed...
    games = rows["Games run on"].axcenity.lower()
    assert not any(word in games for word in ("mobile", "web", "console", "phone", "xr", "vr"))
    # ...and the page says so where the others lead.
    ahead = " ".join(item.body for item in content.COMPARISON["ahead"])
    assert "no mobile, web or console export" in ahead
    assert "trademarks of their owners" in content.COMPARISON["note"]


def test_the_page_says_alpha_and_luau_never_lua(page):
    text = " ".join(_visible(page).chunks)
    assert "alpha" in text.lower() and "Luau" in text
    assert not re.search(r"\bLua\b", text)


def test_no_main_only_feature_is_claimed():
    """Only what v0.3.0-alpha.1 ships: these exist on the engine's main branch alone."""
    text = " ".join(t for block in BLOCKS for t in _copy(block)) + content.FEATURES_WEATHER_LUAU
    for later in (
        "Lightning",
        "Weather Volume",
        "ApplyPreset",
        "TransitionToPreset",
        "Render Movie",
        "Tree Studio",
    ):
        assert later not in text, later


def test_not_copy_fields_stay_data():
    # The samples are code, checked above, not prose.
    assert "code" in NOT_COPY
