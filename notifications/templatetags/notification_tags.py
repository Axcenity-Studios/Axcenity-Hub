"""The app bar's bell: the signed-in member's unread count."""

from django import template

from notifications import services, strings

register = template.Library()


@register.simple_tag(takes_context=True)
def notification_bell(context) -> dict | None:
    """The bell's count and label for a signed-in member, None for a visitor."""
    user = context.get("user")
    if not getattr(user, "is_authenticated", False):
        return None
    count = services.unread_count(user)
    return {
        "count": count,
        "label": strings.BELL_UNREAD.format(count=count) if count else strings.BELL,
    }
