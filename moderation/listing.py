"""What the moderation log offers (config.listing): search in the names, the target and the
reason, a filter by action, and two orders."""

from config.listing import Choice, Filter, Listing, Sort, Words

from . import strings
from .models import ModerationAction

KIND = Filter(
    "kind",
    strings.FILTER_KIND,
    strings.KIND_ANY,
    tuple(
        Choice(
            kind.value,
            strings.VERBS[kind.value].capitalize(),
            lambda actions, now, kind=kind.value: actions.filter(kind=kind),
        )
        for kind in ModerationAction.Kind
    ),
)

LOG = Listing(
    search_fields=("actor_name", "member_name", "target_label", "reason"),
    sorts=(
        Sort("newest", strings.SORT_NEWEST, ("-created", "-pk")),
        Sort("oldest", strings.SORT_OLDEST, ("created", "pk")),
    ),
    filters=(KIND,),
    words=Words(search=strings.LOG_SEARCH, placeholder=strings.LOG_SEARCH_PLACEHOLDER),
)
