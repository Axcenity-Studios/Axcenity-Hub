"""Template tags for the Toolbox's shell (templates/toolbox/base.html). Its versioned static
URLs come from the Hub's `shell_tags.versioned_static`."""

from django import template

register = template.Library()


# Tags rather than a context processor, so only the Toolbox's pages run these.


@register.simple_tag
def provider_status_list() -> list:
    """Each provider's last known status, for the status bar (catalog.discover)."""
    from catalog.discover import provider_statuses

    return provider_statuses()


@register.simple_tag(takes_context=True)
def member_saved_count(context) -> int | None:
    """The signed-in member's own saved count, for the status bar; None for a visitor."""
    from catalog.models import SavedAsset

    user = context.get("user")
    if not (user and user.is_authenticated):
        return None
    return SavedAsset.objects.for_user(user).count()


# Each section's icon (the same one as its sidebar entry), drawn large and faint as the
# page's watermark and on the page header's icon tile. The main page has none: its
# orbit fills the first screen.
PAGE_ICONS = {
    "discover": "search",
    "library": "library",
    "packs": "pack",
    "attribution": "license",
    "account": "user",
    "settings": "gear",
}


@register.filter
def page_icon(active_nav: str | None) -> str:
    """The icon name for the section `active_nav`, or "" when it has none."""
    return PAGE_ICONS.get(active_nav or "", "")
