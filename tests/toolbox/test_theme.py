"""The Toolbox's colours (styles/toolbox.css): the four asset types.

The Hub's stylesheet (styles/source.css) owns the theme itself: the palette reset, the
one DaisyUI theme, every shared token in dark and light, the buttons and the logo. Its
rules are tested in tests/test_theme.py. toolbox.css adds only the type tokens (dark
and on-light) and redefines nothing the Hub sets. Each page's glow is the Hub's
(styles/ambient.css, tests/test_ambient.py).
"""

import re

import pytest
from django.conf import settings

SOURCE_CSS = settings.BASE_DIR / "styles" / "toolbox.css"

# The editor's dark palette (Axcenity Engine, crates/editor/src/theme.rs).
EDITOR_PALETTE = {
    "#171717",  # app_bg
    "#1E1E1E",  # panel
    "#242424",  # surface
    "#292929",  # elevated
    "#191919",  # inset
    "#2A2A2A",  # control
    "#323232",  # control_hover
    "#3A3A3A",  # control_active
    "#303030",  # border
    "#424242",  # border_strong
    "#E8E8EA",  # text
    "#FAFAFA",  # text_strong
    "#A1A1AA",  # text_secondary
    "#8E8E96",  # text_weak
    "#63636B",  # text_muted
    "#4CC38A",  # success
    "#E5B454",  # warning
    "#F07178",  # error
}
TYPE_COLOURS = {"texture": "#F2A15A", "hdri": "#6C8CFF", "model": "#4CC38A", "sound": "#A48AFF"}
# The Hub's light theme (styles/source.css), which the type colours must stay readable on.
LIGHT_PALETTE = {
    "app": "#F8FAFC",
    "panel": "#F1F5F9",
    "surface": "#FFFFFF",
    "elevated": "#FFFFFF",
    "inset": "#EEF2F6",
    "control": "#E2E8F0",
    "control-hover": "#D8DFE8",
    "control-active": "#CBD5E1",
    "line": "#E2E8F0",
    "line-strong": "#CBD5E1",
    "fg": "#1E293B",
    "fg-strong": "#0F172A",
    "fg-secondary": "#334155",
    "fg-weak": "#475569",
    "fg-muted": "#94A3B8",
    "shade": "#2B2D31",
    "ink": "#18181B",
}
LIGHT_STATUS = {"success": "#145A36", "warning": "#6B4800", "error": "#931F1F"}
# The engine's on-light accents for the four types (4.5:1 on white).
LIGHT_TYPE_COLOURS = {
    "texture": "#A8460B",
    "hdri": "#3451D1",
    "model": "#1C7547",
    "sound": "#6741D9",
}
ALLOWED = (
    EDITOR_PALETTE
    | set(TYPE_COLOURS.values())
    | {"#FFFFFF", "#000000"}
    | set(LIGHT_PALETTE.values())
    | set(LIGHT_STATUS.values())
    | set(LIGHT_TYPE_COLOURS.values())
)


@pytest.fixture(scope="module")
def css():
    return SOURCE_CSS.read_text(encoding="utf-8")


def test_every_colour_is_in_the_axcenity_palette(css):
    stray = {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{3,8}\b", css)} - ALLOWED
    assert not stray, f"colours outside the axcenity palette: {sorted(stray)}"
    assert not re.search(r"\b(rgb|rgba|hsl|hsla|oklch|oklab)\(", css)


@pytest.mark.parametrize(("kind", "hex_value"), TYPE_COLOURS.items())
def test_type_colours_are_design_tokens(css, kind, hex_value):
    theme = css.split("@theme {", 1)[1].split("}", 1)[0]
    assert f"--color-{kind}: {hex_value};" in theme


def test_the_hub_stylesheet_imports_the_toolbox_once():
    hub = (settings.BASE_DIR / "styles" / "source.css").read_text(encoding="utf-8")
    assert hub.count('@import "./toolbox.css";') == 1


SHARED_TOKENS = (
    "app", "panel", "surface", "elevated", "inset", "control", "control-hover",
    "control-active", "line", "line-strong", "fg", "fg-strong", "fg-secondary", "fg-weak",
    "fg-muted", "ink", "on-ink", "shade", "primary", "primary-content", "accent",
    "base-100", "base-200", "base-300", "base-content", "success", "warning", "error",
)  # fmt: skip


@pytest.mark.parametrize("token", SHARED_TOKENS)
def test_the_toolbox_redefines_no_shared_token(css, token):
    """The Toolbox's pages wear the Hub's theme: its own colours are type only."""
    assert not re.search(rf"--color-{token}:", css)


def test_the_toolbox_brings_no_theme_or_plugin_of_its_own(css):
    assert "@plugin" not in css and '@import "tailwindcss"' not in css
    assert "--color-*: initial;" not in css


@pytest.fixture(scope="module")
def light_block(css):
    block = css.split('html[data-scheme="light"] {', 1)[1]
    return block.split("\n}", 1)[0]


@pytest.mark.parametrize(("kind", "hex_value"), LIGHT_TYPE_COLOURS.items())
def test_light_mode_has_on_light_type_colours(light_block, kind, hex_value):
    assert f"--color-{kind}: {hex_value};" in light_block


def _luminance(hex_value: str) -> float:
    channels = [int(hex_value[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(a: str, b: str) -> float:
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_light_mode_is_crisp_not_a_mid_grey():
    """Off-white surfaces (user request, 2026-12-01: the storm grey read as washed out)."""
    for token in ("app", "panel", "surface", "elevated", "inset"):
        assert _luminance(LIGHT_PALETTE[token]) > 0.85, token


@pytest.mark.parametrize("background", ["app", "panel", "surface", "inset"])
def test_light_mode_text_keeps_its_contrast_on_the_off_whites(background):
    surface = LIGHT_PALETTE[background]
    for token in ("fg", "fg-strong", "fg-secondary", "fg-weak"):
        assert _contrast(LIGHT_PALETTE[token], surface) >= 4.5, (token, background)
    for status, hex_value in LIGHT_STATUS.items():
        assert _contrast(hex_value, surface) >= 4.5, (status, background)
    # The type colours are only ever icons, which need 3:1.
    for kind, hex_value in LIGHT_TYPE_COLOURS.items():
        assert _contrast(hex_value, surface) >= 3, (kind, background)


def test_every_block_in_the_stylesheet_is_closed_once(css):
    """A stray line once closed @layer components early, and Tailwind refused the file."""
    depth = 0
    for number, line in enumerate(re.sub(r"/\*.*?\*/", "", css, flags=re.S).splitlines(), 1):
        depth += line.count("{") - line.count("}")
        assert depth >= 0, f"source.css closes a block that isn't open near line {number}"
    assert depth == 0
