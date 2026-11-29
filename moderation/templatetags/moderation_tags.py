"""Moderation in other pages: the app shell's standing banner, and the Moderate link that
moderators see on posts, comments and showcases."""

from datetime import timedelta

from django import template
from django.urls import reverse
from django.utils import timezone

from moderation import services, strings
from moderation.models import ModerationAction

register = template.Library()

# A warning shows in the banner for this long.
WARNING_NOTICE = timedelta(days=7)


@register.simple_tag(takes_context=True)
def standing_notice(context) -> dict | None:
    """The banner for a signed-in member who's restricted, or was warned within
    WARNING_NOTICE: what to say, and the link to their standing. None otherwise, and on the
    standing page itself."""
    request, user = context.get("request"), context.get("user")
    if not getattr(user, "is_authenticated", False):
        return None
    match = getattr(request, "resolver_match", None)
    if match and match.view_name == "moderation:standing":
        return None
    if message := services.restriction_message(user):
        return {"kind": "restricted", "text": message, "url": reverse("moderation:standing")}
    warning = (
        ModerationAction.objects.about_member(user)
        .filter(kind=ModerationAction.Kind.WARN, created__gt=timezone.now() - WARNING_NOTICE)
        .order_by("-created")
        .values_list("created", flat=True)
        .first()
    )
    if warning is None:
        return None
    return {
        "kind": "warned",
        "text": strings.WARNED_RECENTLY.format(when=services.when(warning)),
        "url": reverse("moderation:standing"),
    }


@register.simple_tag(takes_context=True)
def moderate_url(context, content) -> str:
    """Where a moderator reviews `content` (a post, comment or showcase); "" for anyone else."""
    if not services.can_moderate(context.get("user")):
        return ""
    kind = services.kind_of_model(type(content))
    return reverse("moderation:content", args=[kind, content.pk]) if kind else ""


@register.simple_tag
def moderation_copy():
    """Moderation's copy, for other apps' templates: {% moderation_copy as mod %}."""
    return strings
