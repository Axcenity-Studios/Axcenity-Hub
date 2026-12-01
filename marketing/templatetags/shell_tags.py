"""Template tags for the site's shells (templates/base.html)."""

import os

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def versioned_static(path: str) -> str:
    """The static URL for `path` with `?v=<when it last changed>`.

    A stylesheet or script keeps one URL, so a browser could go on using a
    cached copy after it changes. The version makes every change a new URL.
    A file the finders can't see gets its plain static URL.
    """
    url = static(path)
    found = finders.find(path)
    if not found:
        return url
    return f"{url}?v={int(os.path.getmtime(found))}"


@register.simple_tag
def site_nav_context() -> dict:
    """The site nav's links (content.site_nav()), for a shell whose view doesn't add them:
    the Toolbox's (templates/toolbox/base.html)."""
    from marketing import content

    return content.site_nav()


# Each Hub section's ambient glow palette (styles/ambient.css), by URL namespace.
# allauth's signed-in pages have no namespace and live under /accounts/.
PAGE_DROPS = {
    "documentation": "docs",
    "projects": "projects",
    "forums": "forums",
    "showcases": "showcases",
    "reports": "reports",
    "moderation": "moderation",
    "notifications": "notifications",
    "accounts": "account",
}


@register.simple_tag(takes_context=True)
def page_drop(context) -> str:
    """The glow palette for the page being rendered: its section's, else the Hub's."""
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    if match is None:
        return "hub"
    if match.namespace in PAGE_DROPS:
        return PAGE_DROPS[match.namespace]
    if not match.namespace and request.path.startswith("/accounts/"):
        return "account"
    return "hub"


@register.inclusion_tag("partials/scroll_ruler.html", takes_context=True)
def scroll_ruler(context, ruler_class: str = "", top: str = "page-top", end: str = "page-end"):
    """The Toolbox's scroll ruler for a Hub page (partials/scroll_ruler.html): the page's
    sections when its view gives `ruler_sections` ((id, label) pairs), else Top (`top`, the
    id of the page's first element) and End (`end`, its last). `ruler_class` says from what
    width it shows."""
    from marketing import content

    sections = context.get("ruler_sections") or [
        (top, content.RULER["top"]),
        (end, content.RULER["end"]),
    ]
    return {"ruler_class": ruler_class, "sections": sections, "words": content.RULER}
