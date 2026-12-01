"""Reading the app shell's sidebar (templates/app/shell.html) in tests: its items' labels, in
order, and which is current. Not a test module: other test files import it."""

import re

ITEM = (
    r'<(?:a|button) [^>]*class="act act-row app-rail-link"[^>]*>.*?<span class="act-label">([^<]+)'
)
CURRENT = r'<a [^>]*class="act act-row app-rail-link"[^>]*aria-current="page"[^>]*>.*?<span class="act-label">([^<]+)'


def rail(html: str) -> str:
    """The sidebar's markup, from its <aside> to its end."""
    start = html.index('id="app-rail"')
    return html[start : html.index("</aside>", start)]


def rail_labels(html: str) -> list[str]:
    """Every item's label, in order (Sign out, a button, is left out)."""
    return [
        label.strip() for label in re.findall(ITEM.replace("(?:a|button)", "a"), rail(html), re.S)
    ]


def rail_current(html: str) -> list[str]:
    """The label of the item marked current (one at most)."""
    return [label.strip() for label in re.findall(CURRENT, rail(html), re.S)]
