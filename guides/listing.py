"""What the guide list offers (config.listing): search in titles, summaries and bodies, a
kind filter (official or community), a topic filter from the fixed list, and three orders."""

from django.db.models.functions import Lower

from config.listing import Choice, Filter, Listing, Sort, Words

from . import strings
from .models import Topic

# Every order ends in the pk: guides that tie keep one order across pages.
SORTS = (
    Sort("newest", strings.SORT_NEWEST, ("-created", "-pk")),
    Sort("oldest", strings.SORT_OLDEST, ("created", "pk")),
    Sort("title", strings.SORT_TITLE, (Lower("title"), "title", "pk")),
)


def _topic(value: str):
    return lambda guides, now: guides.filter(topic=value)


FILTERS = (
    Filter(
        "kind",
        strings.FILTER_KIND,
        strings.KIND_ANY,
        (
            Choice(
                "official", strings.KIND_OFFICIAL, lambda guides, now: guides.filter(official=True)
            ),
            Choice(
                "community",
                strings.KIND_COMMUNITY,
                lambda guides, now: guides.filter(official=False),
            ),
        ),
    ),
    Filter(
        "topic",
        strings.FILTER_TOPIC,
        strings.TOPIC_ANY,
        tuple(Choice(topic.value, topic.label, _topic(topic.value)) for topic in Topic),
    ),
)

GUIDES = Listing(
    search_fields=("title", "summary", "body"),
    sorts=SORTS,
    filters=FILTERS,
    per_page=20,
    words=Words(
        controls=strings.CONTROLS_LABEL,
        search=strings.SEARCH_LABEL,
        placeholder=strings.SEARCH_PLACEHOLDER,
        pages=strings.PAGES_LABEL,
    ),
)
