"""The ambient glow behind every page (styles/ambient.css, static/js/ambient.js).

Big, loose drops of lava-lamp wax in each section's three colours: first on the
Toolbox's pages (user requests, 2026-11-05), then on every Hub page too (user request,
2026-12-01). The colours are decoration only and never an editor, accent or asset-type
colour; the chrome stays monochrome.
"""

import re

import pytest
from django.conf import settings
from django.urls import reverse

from marketing.templatetags.shell_tags import PAGE_DROPS
from tests.test_theme import ACCENT, EDITOR_PALETTE, LIGHT_PALETTE
from tests.toolbox.test_theme import LIGHT_TYPE_COLOURS, TYPE_COLOURS

AMBIENT_CSS = settings.BASE_DIR / "styles" / "ambient.css"
AMBIENT_JS = settings.BASE_DIR / "static" / "js" / "ambient.js"
LAYER = 'class="ambient" aria-hidden="true" data-ambient'

# One trio of vivid drop colours per section. They may be used nowhere else.
PALETTES = {
    # The Toolbox's pages.
    "home": {"#FF4FA3", "#FFC23D", "#2EE6C5"},
    "discover": {"#2ED8FF", "#B04DFF", "#FF5CC8"},
    "library": {"#FFD93D", "#FF6A4D", "#FF3D8B"},
    "packs": {"#9BF03B", "#2FC8FF", "#C15CFF"},
    "account": {"#FF5C8A", "#8F5CFF", "#3EE6E0"},
    "settings": {"#4DE1FF", "#FF7AD9", "#B8FF4D"},
    "attribution": {"#FFE14D", "#FF4D6D", "#4DFFB8"},
    # The Hub's sections.
    "hub": {"#3D8BFF", "#FF4FD8", "#FFB23D"},
    "docs": {"#4DFFD2", "#4D7CFF", "#C77DFF"},
    "projects": {"#FF8A3D", "#FFE04D", "#3DDCFF"},
    "forums": {"#7CFF6B", "#FF5CA8", "#5C7CFF"},
    "showcases": {"#FF3DB4", "#FFB84D", "#9D5CFF"},
    "reports": {"#FF9E4D", "#4DFFE6", "#E04DFF"},
    "moderation": {"#5CFFB0", "#5CA8FF", "#FFD45C"},
    "notifications": {"#FF6BD6", "#6BE4FF", "#D4FF6B"},
    "entrance": {"#6B8CFF", "#FF6BB5", "#6BFFC4"},
    "error": {"#FF7A4D", "#FF3D6E", "#8F5CFF"},
}
ALL_DROPS = set().union(*PALETTES.values())


@pytest.fixture(scope="module")
def css():
    return AMBIENT_CSS.read_text(encoding="utf-8")


def _hexes(text):
    return {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{3,8}\b", text)}


# ---------- Colour ----------


def test_the_hub_stylesheet_imports_the_glow_once():
    hub = (settings.BASE_DIR / "styles" / "source.css").read_text(encoding="utf-8")
    assert hub.count('@import "./ambient.css";') == 1


@pytest.mark.parametrize("section", PALETTES)
def test_every_section_has_its_palette(css, section):
    rule = re.search(rf'^\[data-drop="{section}"\]\s*\{{([^}}]*)\}}', css, flags=re.M)
    assert rule, f"no drop palette for {section}"
    assert _hexes(rule.group(1)) == PALETTES[section]
    for name in ("--drop-a:", "--drop-b:", "--drop-c:"):
        assert name in rule.group(1)


def test_the_drop_colours_appear_only_on_the_palette_lines(css):
    assert _hexes(css) == ALL_DROPS
    assert not re.search(r"\b(rgb|rgba|hsl|hsla|oklch|oklab)\(", css)
    for line in css.splitlines():
        if _hexes(line):
            assert line.startswith("[data-drop="), line


def test_the_drops_are_never_a_colour_with_a_meaning():
    meaningful = (
        EDITOR_PALETTE
        | set(LIGHT_PALETTE.values())
        | set(ACCENT.values())
        | set(TYPE_COLOURS.values())
        | set(LIGHT_TYPE_COLOURS.values())
    )
    assert not ALL_DROPS & {h.upper() for h in meaningful}


def test_light_mode_tints_the_glow(css):
    """Screen blending would wash the glow out on the light grey."""
    light = css.split('html[data-scheme="light"] {', 1)[1].split("\n}", 1)[0]
    assert (
        "& .ambient-drop { mix-blend-mode: multiply; filter: blur(var(--blur)) saturate(1.35); }"
        in light
    )
    assert "& .ambient { opacity: 0.18; }" in light


def test_reduced_motion_keeps_the_drops_still(css):
    reduced = css.split("@media (prefers-reduced-motion: reduce) {", 1)[1]
    assert ".ambient-blob, .ambient-blob > i { animation: none; }" in reduced


# ---------- The drops ----------


def test_ambient_drops_are_big_loose_lava_lamp_wax(css):
    """Each drop gets its own shape, colours, size, path, wobble, speed and phase from
    ambient.js, so nothing moves in step; the CSS animates transforms only. The user
    asked for bigger drops that move like water, then bigger, looser and faster, like
    a lava lamp (2026-11-05)."""
    script = AMBIENT_JS.read_text(encoding="utf-8")
    assert "Math.random()" in script
    props = ("--top", "--left", "--size", "--shape", "--from", "--to", "--drift", "--delay")
    for prop in (*props, "--wobble", "--wa", "--wb", "--hx", "--hy"):
        assert f'"{prop}"' in script, prop
    # Big: 620 px up to 1300 px across. One per band of page, more when the page grows.
    assert "var size = whole(620, Math.max(720, Math.min(1300, width * 0.8)));" in script
    assert "var BAND = 650;" in script
    # Faster: 18-34 s to rise or fall, a 5-9 s wobble; and a long way up and down.
    assert "var drift = whole(18, 34);" in script
    assert 'between(5, 9).toFixed(1) + "s"' in script
    assert '"--y" + i, Math.round(signed(180, 480))' in script
    # Like wax: tall and thin while it travels, wide and squat as it turns.
    for prop in ("--tall", "--thin", "--squat", "--flat"):
        assert f'"{prop}"' in script, prop
    # Works with and without htmx (the marketing pages have none), measuring only once the
    # stylesheet has loaded (axStyled), so Firefox never paints the page unstyled.
    assert "ResizeObserver" in script and "if (window.htmx) htmx.onLoad(whenStyled);" in script
    assert "window.axStyled(function () { setUp(root); })" in script
    assert 'addEventListener("DOMContentLoaded"' in script
    # Water keeps its volume: as a drop stretches one way it squashes the other.
    assert '"--wb", (2 - squash)' in script
    # A drop's body and two shells that follow its wobble a beat behind.
    assert script.count('layer("ambient-shell")') == 2 and 'layer("ambient-drop")' in script
    ambient = re.search(r"\.ambient \{([^}]*)\}", css).group(1)
    assert "inset: 0;" in ambient and "pointer-events: none;" in ambient
    blob = re.search(r"\.ambient-blob \{([^}]*)\}", css).group(1)
    assert "animation: ambient-drift var(--drift)" in blob
    body = re.search(r"\.ambient-blob > i \{([^}]*)\}", css).group(1)
    assert (
        "border-radius: var(--shape);" in body and "animation: ambient-wobble var(--wobble)" in body
    )
    drop = re.search(r"\.ambient-drop \{([^}]*)\}", css).group(1)
    assert "filter: blur(var(--blur));" in drop and "at var(--hx) var(--hy)" in drop
    assert "animation-delay: calc(var(--delay) - 0.5s);" in css
    assert "animation-delay: calc(var(--delay) - 1s);" in css
    drift = css.split("@keyframes ambient-drift {", 1)[1].split("} }", 1)[0]
    assert (
        "scale(var(--thin), var(--tall))" in drift and "scale(var(--flat), var(--squat))" in drift
    )
    for name in ("ambient-drift", "ambient-wobble"):
        keyframes = css.split(f"@keyframes {name} {{", 1)[1].split("} }", 1)[0]
        assert "transform:" in keyframes
        assert not re.search(r"\b(top|left|width|height|border-radius):", keyframes)


def test_the_hub_layer_sits_under_the_page(css):
    """On a Hub page the host is its own stacking context and the layer sits at -1, so
    it paints over the host's grid dots but under the page, which needs no z-index."""
    assert ".ambient-host { position: relative; isolation: isolate; }" in css
    assert ".ambient-host > .ambient { z-index: -1; }" in css


# ---------- Every shell ----------


def _host(html):
    """The data-drop of the element holding the page's one glow layer."""
    assert html.count(LAYER) == 1
    before = html.split("<div " + LAYER, 1)[0]
    opening = before[before.rindex("<") :]
    assert "ambient-host" in opening and "grid-bg" in opening, opening
    return re.search(r'data-drop="([^"]+)"', opening).group(1)


def test_every_page_loads_the_drops_once(client):
    html = client.get(reverse("marketing:home")).content.decode()
    head = html.split("</head>", 1)[0]
    assert head.count("js/ambient.js") == 1
    assert "toolbox/js/ambient.js" not in head


@pytest.mark.parametrize(
    ("name", "drop"),
    [
        ("marketing:home", "hub"),
        ("marketing:credits", "hub"),
        ("documentation:index", "docs"),
    ],
)
def test_the_marketing_shell_glows_behind_the_page_and_footer(client, name, drop):
    html = client.get(reverse(name)).content.decode()
    assert _host(html) == drop
    host = html.split(LAYER, 1)[1]
    assert host.index('id="content"') < host.index('id="site-footer"')
    # The nav stays outside, solid once the page scrolls, as the Toolbox's bars are.
    assert html.index('id="site-nav"') < html.index(LAYER)
    assert '<footer id="site-footer" class="border-t border-line">' in html


@pytest.mark.parametrize(
    ("name", "drop"),
    [
        ("accounts:profile", "account"),
        ("projects:list", "projects"),
        ("forums:list", "forums"),
    ],
)
def test_the_app_shell_glows_behind_the_page_not_the_rail(client, django_user_model, name, drop):
    client.force_login(django_user_model.objects.create_user("ada", "ada@example.com", "pw"))
    html = client.get(reverse(name)).content.decode()
    assert _host(html) == drop
    assert html.index('id="app-rail"') < html.index(LAYER)
    assert re.search(r'<main id="content"[^>]*class="app-main ambient-host grid-bg"', html)


def test_the_entrance_and_error_pages_glow(client):
    assert _host(client.get(reverse("account_login")).content.decode()) == "entrance"
    html = client.get(reverse("errors:preview", args=["404"])).content.decode()
    assert _host(html) == "error"


def test_each_section_namespace_has_a_palette():
    assert set(PAGE_DROPS.values()) <= set(PALETTES)
