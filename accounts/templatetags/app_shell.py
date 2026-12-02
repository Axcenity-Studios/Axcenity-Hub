"""The app shell's areas and rail, Account settings' tabs and header (templates/app/shell.html,
templates/accounts/base.html)."""

from allauth.mfa.models import Authenticator
from allauth.socialaccount.models import SocialAccount
from django import template
from django.urls import reverse
from django.utils import dateformat, timezone

from accounts import strings
from accounts.access import has_verified_email
from accounts.adapter import GITHUB
from accounts.models import Profile

register = template.Library()

ACCOUNT_PAGES = {key for key, *_ in strings.ACCOUNT_TABS}


def page_key(view_name: str) -> str:
    """Which page a view is: an account tab's key (allauth's two-factor pages are all
    two_factor), a rail item's key for a namespace (projects:* is projects), or ""."""
    if view_name in strings.PAGES:
        return strings.PAGES[view_name]
    namespace = view_name.split(":", 1)[0] if ":" in view_name else ""
    if namespace in strings.RAIL_NAMESPACES:
        return strings.RAIL_NAMESPACES[namespace]
    return "two_factor" if view_name.startswith("mfa_") else ""


def rail_key(view_name: str, area: str = strings.AREA_ACCOUNT) -> str:
    """The rail item a view belongs to: every account tab is Account settings, except those
    with an item of their own; in Community, a project's page is the directory's."""
    key = page_key(view_name)
    if key in ACCOUNT_PAGES and key not in strings.RAIL_OWN_TABS:
        return "account"
    if area == strings.AREA_COMMUNITY and key == "projects":
        return "explore"
    return key


def area_of(view_name: str) -> str:
    """The area a view's page is in: Community for its namespaces and views
    (`strings.COMMUNITY_NAMESPACES`, `strings.COMMUNITY_VIEWS`), else the Account Center."""
    namespace = view_name.split(":", 1)[0] if ":" in view_name else ""
    if namespace in strings.COMMUNITY_NAMESPACES or view_name in strings.COMMUNITY_VIEWS:
        return strings.AREA_COMMUNITY
    return strings.AREA_ACCOUNT


def current_area(context) -> str:
    """The page's area: what its view set as `app_area` (a project's page knows which page it
    rendered), else its view's (`area_of`)."""
    area = context.get("app_area")
    if area in (strings.AREA_COMMUNITY, strings.AREA_ACCOUNT):
        return area
    return area_of(current_view(context))


def current_view(context) -> str:
    match = getattr(context.get("request"), "resolver_match", None)
    return match.view_name if match else ""


def items(entries, current: str) -> list[dict]:
    return [
        {"key": key, "label": label, "href": reverse(name), "icon": icon, "current": key == current}
        for key, label, name, icon in entries
    ]


@register.simple_tag(takes_context=True)
def app_area(context) -> str:
    """The page's area, "community" or "account": the site nav marks its link current."""
    return current_area(context)


@register.simple_tag(takes_context=True)
def app_rail(context) -> list[dict]:
    """The rail's sections for the page's area, each a heading and its items, each item with
    its URL and whether it's the current page. Community: its one section. The Account
    Center: Workspace; Moderation for moderators, its Queue item with the queue's length as
    `count`; Site for superusers (Integrations); then Account for a signed-in member."""
    from integrations.access import can_manage  # integrations needs accounts
    from moderation.services import can_moderate, waiting_count  # moderation needs accounts

    area = current_area(context)
    current = rail_key(current_view(context), area)
    if area == strings.AREA_COMMUNITY:
        sections = [(strings.RAIL_COMMUNITY_HEADING, items(strings.RAIL_COMMUNITY, current))]
        return [{"heading": heading, "items": entries} for heading, entries in sections]
    user = context.get("user")
    sections = [(strings.RAIL_HUB_HEADING, items(strings.RAIL_HUB, current))]
    if can_moderate(user):
        moderation = items(strings.RAIL_MODERATION, current)
        moderation[0]["count"] = waiting_count()  # the queue's length
        sections.append((strings.RAIL_MODERATION_HEADING, moderation))
    if can_manage(user):
        sections.append((strings.RAIL_SITE_HEADING, items(strings.RAIL_SITE, current)))
    if getattr(user, "is_authenticated", False):
        sections.append((strings.RAIL_HEADING, items(strings.RAIL_ACCOUNT, current)))
    return [{"heading": heading, "items": entries} for heading, entries in sections]


@register.simple_tag
def rail_watermark(rail: list[dict]) -> str:
    """The icon of `rail`'s current item (`app_rail`'s sections), drawn large and faint low
    in the open sidebar as the Toolbox's section icon is; "" when the page is none of them."""
    for section in rail:
        for item in section["items"]:
            if item["current"]:
                return item["icon"]
    return ""


@register.simple_tag(takes_context=True)
def account_tabs(context) -> list[dict]:
    """Account settings' tabs, the current page's marked."""
    return items(strings.ACCOUNT_TABS, page_key(current_view(context)))


def github_state(user) -> str:
    """ "linked", "attention" (GitHub refused the token, or none is stored) or "" (no link),
    from what the Hub last recorded: the header never asks GitHub."""
    account = (
        SocialAccount.objects.filter(user=user, provider=GITHUB)
        .select_related("github_link")
        .first()
    )
    if account is None:
        return ""
    link = getattr(account, "github_link", None)  # the reverse one-to-one, or None
    return "attention" if link is None or link.needs_reconnect else "linked"


@register.simple_tag(takes_context=True)
def member(context) -> dict | None:
    """The signed-in member as the shell shows them: name, photo or initial, and the state
    of their account (email, two-factor, GitHub). Worked out once per request."""
    request, user = context.get("request"), context.get("user")
    if not getattr(user, "is_authenticated", False):
        return None
    cached = getattr(request, "_hub_member", None)
    if cached is not None:
        return cached
    # Never written here: a member made before profiles existed gets one on the Profile page.
    profile = Profile.objects.filter(user=user).first() or Profile(user=user)
    summary = {
        "name": profile.name,
        "username": user.get_username(),
        "email": user.email,
        "initial": profile.initial,
        "photo": profile.avatar.url if profile.avatar else "",
        "bio": profile.bio,
        "since": strings.MEMBER_SINCE.format(
            date=dateformat.format(timezone.localtime(user.date_joined), "F Y")
        ),
        "verified": has_verified_email(user),
        "two_factor": Authenticator.objects.filter(
            user=user, type=Authenticator.Type.TOTP
        ).exists(),
        "github": github_state(user),
    }
    if request is not None:
        request._hub_member = summary
    return summary


@register.simple_tag
def fill(text: str, **values) -> str:
    """Copy with {placeholders} filled in: {% fill copy.CODES_LEFT unused=3 %}."""
    return text.format(**values)


@register.simple_tag
def account_copy():
    """The account pages' copy (accounts/strings.py), for templates: {% account_copy as copy %}."""
    return strings
