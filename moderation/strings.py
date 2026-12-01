"""Moderation's copy and messages, as data."""

# Refusals (the services' ModerationRefused messages).
REFUSED_SELF = "You can't warn or restrict your own account."
REFUSED_STAFF = "Admins can't be warned or restricted here: that's for the Django admin."
REFUSED_ALREADY = "This {label} is already {state}."
REFUSED_NOTHING_TO_DISMISS = "This {label} has no reports waiting for review."
REFUSED_NOT_RESTRICTED = "{name} isn't restricted."
REFUSED_UNKNOWN_ACTION = "Choose one of the actions offered."
REFUSED_UNKNOWN_DURATION = "Choose how long the restriction lasts."
REASON_REQUIRED = "Give a reason: it's kept in the moderation log."
REASON_TOO_LONG = "Keep the reason to {limit} characters (it has {count})."

# The restriction, as the gate says it.
RESTRICTED_UNTIL = (
    "Your account is restricted until {until}: you can read the Hub, but not post, comment, "
    "rate, publish or report."
)
RESTRICTED_INDEFINITELY = (
    "Your account is restricted until a moderator lifts it: you can read the Hub, but not "
    "post, comment, rate, publish or report."
)
WARNED_RECENTLY = "A moderator warned you on {when}."

# The automatic rules' reasons (moderation.automatic).
AUTO_MASS_REPORTS = "Automatic: filed {count} reports within an hour."
AUTO_MANY_REPORTERS = "Automatic: reported by {count} different members within 24 hours."
AUTO_REPEAT = (
    "Automatic: {count} of their posts, comments, showcases, reviews or guides were hidden "
    "within 7 days."
)

# What reporters are told (notifications), never whether the author was warned or restricted.
TOLD = {
    "hide": "A moderator reviewed the {label} you reported, “{title}”, and hid it while they look into it.",
    "remove": "A moderator reviewed the {label} you reported, “{title}”, and removed it for breaking the rules.",
    "restore": "A moderator reviewed the {label} you reported, “{title}”, and found it doesn't break the rules, so it stays up.",
    "dismiss": "A moderator reviewed the {label} you reported, “{title}”, and found it doesn't break the rules, so it stays up.",
    "automatic": "The {label} you reported, “{title}”, was hidden automatically after several members reported it. A moderator will review it.",
}

# Shared words.
MODERATION = "Moderation"
REASON_LABEL = "Reason"
REASON_HELP = "Required. Kept in the moderation log; the member sees it on their standing."
DELETED_CONTENT = "(since deleted)"
A_MODERATOR = "A moderator"
UNTIL_LIFTED = "until lifted"
ADMIN = "Admin"

# The queue.
QUEUE_TITLE = "Moderation queue"
QUEUE_LEDE = (
    "Posts, comments and showcases with reports waiting for a moderator, longest waiting "
    "first. Any action on an item, Dismiss included, takes it off the queue; a new report "
    "brings it back."
)
QUEUE_LABEL = "Waiting for review"
QUEUE_EMPTY_TITLE = "Nothing to review"
QUEUE_EMPTY_TEXT = "No reports are waiting. New ones show up here."
QUEUE_REPORTS = "{count} report"
QUEUE_REPORTS_PLURAL = "{count} reports"
QUEUE_FIRST = "Waiting since {when}"
QUEUE_REVIEW = "Review"
QUEUE_BY = "by {name}"
QUEUE_ON = "on “{title}”"
LOG_LINK = "Moderation log"
PAGE = "Page {number} of {total}"
PREVIOUS = "Previous"
NEXT = "Next"
PAGES = "Pages"

# Kinds of content, as the pages name them.
KIND_LABELS = {
    "post": "Post",
    "comment": "Comment",
    "showcase": "Showcase",
    "review": "Review",
    "guide": "Guide",
}

# Reviewing content.
CONTENT_TITLE = "Review this {label}"
BACK_TO_QUEUE = "Back to the queue"
VIEW_PUBLIC = "Open the {label}'s page"
STATE = "State"
AUTHOR = "Author"
POSTED = "Posted"
ON_POST = "On the post"
REPORTS_TITLE = "Reports"
REPORTS_NONE = "Nobody has reported this {label}."
REPORT_WAITING = "Waiting"
REPORT_REVIEWED = "Reviewed"
REPORTER_DELETED = "A deleted member"
ACT_TITLE = "Act on this {label}"
ACT_LABEL = "Action"
ACT_SUBMIT = "Record action"
ACT_NOTHING = "There's nothing to do: the {label} is visible and no reports are waiting."
# Each content action: its tile's title, description and icon.
ACTIONS = {
    "hide": ("Hide", "Take it down while you look into it. Only admins see it.", "eye-off"),
    "remove": ("Remove", "Take it down for breaking the rules. Only admins see it.", "trash"),
    "restore": ("Restore", "Show it again to everyone.", "restore"),
    "dismiss": ("Dismiss reports", "Leave it as it is: the reports need no action.", "check"),
}
ACTED = {
    "hide": "Hid the {label}.",
    "remove": "Removed the {label}.",
    "restore": "Restored the {label}.",
    "dismiss": "Dismissed the reports on the {label}.",
}
HISTORY_TITLE = "History"
HISTORY_NONE = "No moderation actions yet."
WARN_TOGGLE = "Also warn the author"
WARN_AUTHOR_HELP = "The warning names this {label} on {name}'s standing."
WARN_REASON_LABEL = "Warning reason"
WARN_REASON_CHOOSE = "Choose a reason"
WARN_REASON_REQUIRED = "Choose what the warning is for."
WARN_NOTE_LABEL = "Note to the author"
WARN_NOTE_HELP = "Optional, unless you chose “Something else”. They see it on their standing."
WARN_NOTE_REQUIRED = "Say what the warning is for, since you chose “Something else”."
WARN_NOTE_TOO_LONG = "Keep the note to %(limit_value)d characters (it has %(show_value)d)."
WARNING_TEXT = "{reason}: {note}"
ACT_CHOOSE = "Choose an action, warn the author, or both."
ACT_REASON_LABEL = "Reason for the action"

# A member.
MEMBER_TITLE = "{name}"
MEMBER_LEDE = "@{username} · Member since {date}"
MEMBER_STANDING = "Standing"
MEMBER_GOOD = "In good standing"
MEMBER_RESTRICTED = "Restricted until {until}"
MEMBER_RESTRICTED_INDEFINITELY = "Restricted until lifted"
MEMBER_WARNINGS = "Warnings"
MEMBER_ADMIN = "An admin: warnings and restrictions are for the Django admin."
MEMBER_SELF = "This is you: another moderator must act on your account."
WARN_TITLE = "Warn"
WARN_SUBMIT = "Warn {name}"
RESTRICT_TITLE = "Restrict"
RESTRICT_HELP = (
    "A restricted member can read the Hub, but not post, comment, rate, like, publish, create "
    "projects or report. A new restriction replaces the current one."
)
DURATION_LABEL = "For"
RESTRICT_SUBMIT = "Restrict {name}"
LIFT_TITLE = "Lift the restriction"
LIFT_SUBMIT = "Lift restriction"
WARNED = "Warned {name}."
RESTRICTED = "Restricted {name} {until}."
RESTRICTED_FOR = "until {until}"
LIFTED = "Lifted {name}'s restriction."
MODERATE_MEMBER = "Moderate {name}"

# The log.
LOG_TITLE = "Moderation log"
LOG_LEDE = (
    "Every moderation action, newest first: who acted, on what, and why. Entries are never "
    "changed or deleted."
)
LOG_LABEL = "Actions"
LOG_COUNT = "{count} action"
LOG_COUNT_PLURAL = "{count} actions"
LOG_EMPTY_TITLE = "No actions yet"
LOG_EMPTY_TEXT = "Actions taken from the queue and members' pages are recorded here."
LOG_NO_MATCH_TITLE = "No actions match"
LOG_NO_MATCH_TEXT = "Try other words, or clear the search and filters."
LOG_SEARCH = "Search the log"
LOG_SEARCH_PLACEHOLDER = "A member, moderator, title or reason"
FILTER_KIND = "Action"
KIND_ANY = "Any action"
SORT_NEWEST = "Newest first"
SORT_OLDEST = "Oldest first"
LOG_ENTRY = "{actor} {verb} {target}"
LOG_UNTIL = "until {until}"

# What each action did, as the log says it (verb, then its target).
VERBS = {
    "hide": "hid",
    "remove": "removed",
    "restore": "restored",
    "dismiss": "dismissed the reports on",
    "warn": "warned",
    "restrict": "restricted",
    "lift": "lifted the restriction on",
}

# The member's own standing.
STANDING_TITLE = "Your standing"
STANDING_LEDE = (
    "What the Hub's moderators have recorded about your account, and why. If you think a "
    "moderator got it wrong, send feedback from Reports."
)
STANDING_GOOD_TITLE = "In good standing"
STANDING_GOOD = "Your account isn't restricted: you can post, comment, rate, publish and report."
STANDING_RESTRICTED_TITLE = "Restricted"
STANDING_WHY = "Why"
STANDING_HISTORY = "History"
STANDING_NONE = "Nothing recorded. Thanks for keeping the Hub friendly."
STANDING_ENTRIES = {
    "hide": "A moderator hid your {label} “{target}”.",
    "remove": "A moderator removed your {label} “{target}”.",
    "restore": "A moderator restored your {label} “{target}”.",
    "warn": "A moderator warned you.",
    "warn_about": "A moderator warned you about your {label} “{target}”.",
    "restrict": "A moderator restricted your account {until}.",
    "lift": "A moderator lifted your restriction.",
    "hide_automatic": "Your {label} “{target}” was hidden automatically after several members reported it. A moderator will review it.",
    "restrict_automatic": "Your account was restricted automatically {until}.",
}

# Content pages.
MODERATE = "Moderate"
