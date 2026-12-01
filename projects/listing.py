"""What the public project directory offers (config.listing): search in names and
descriptions, and four orders. Its queryset is `Project.objects.public().with_review_stats()`,
so "Top rated" and "Most reviewed" count published reviews only."""

from django.db.models import F

from config.listing import Listing, Sort, Words

from . import strings

# Every order ends in the pk: projects that tie keep one order across pages. Unrated
# projects sort after rated ones under "Top rated".
SORTS = (
    Sort("newest", strings.SORT_NEWEST, ("-created", "-pk")),
    Sort("name", strings.SORT_NAME, ("name", "pk")),
    Sort(
        "rated",
        strings.SORT_TOP_RATED,
        (F("review_average").desc(nulls_last=True), "-review_count", "-pk"),
    ),
    Sort("reviewed", strings.SORT_MOST_REVIEWED, ("-review_count", "-created", "-pk")),
)

PUBLIC_PROJECTS = Listing(
    search_fields=("name", "description"),
    sorts=SORTS,
    per_page=24,  # a grid of 2 or 3 across fills every row
    words=Words(
        search=strings.EXPLORE_SEARCH_LABEL,
        placeholder=strings.EXPLORE_SEARCH_PLACEHOLDER,
        pages=strings.EXPLORE_PAGES_LABEL,
    ),
)
