"""The report pages' copy and messages, as data."""

# Reasons.
REASON_SPAM = "Spam or advertising"
REASON_ABUSE = "Harassment or abuse"
REASON_OFF_TOPIC = "Off-topic"
REASON_OTHER = "Something else"

# The report form.
TITLE = "Report {label}"
LEDE = (
    "Tell the moderators what's wrong. They see your report and the {label}; the author "
    "isn't told who reported it."
)
REASON_LABEL = "What's wrong?"
REASON_REQUIRED = "Choose what's wrong."
DETAILS_LABEL = "Details"
DETAILS_HELP = "Optional, unless you chose “Something else”. Plain text."
DETAILS_REQUIRED = "Say what's wrong, since you chose “Something else”."
DETAILS_TOO_LONG = "Keep the details to %(limit_value)d characters (it has %(show_value)d)."
SUBMIT = "Send report"
CANCEL = "Cancel"
REPORTING = "Reporting"

# The reporter's notification that their report arrived.
RECEIVED_NOTICE = (
    "Thanks for reporting the {label} “{title}”. A moderator will review it, and you'll hear "
    "here what they decide."
)

# Answers.
THANKS = "Thanks for the report. A moderator will look at this {label}."
ALREADY_TITLE = "Already reported"
ALREADY = "You've already reported this {label}. A moderator will look at it."
BACK = "Back to the {label}"


# ---------- Bug reports and feedback ----------

KIND_BUG = "Bug"
KIND_FEEDBACK = "Feedback"
PLATFORM_OTHER = "Other"
ENGINE = "Axcenity Engine"
ENGINE_HELP = "the engine itself, for the Axcenity team"

# The list.
BUGS_TITLE = "Reports"
BUGS_LEDE = (
    "Bug reports and feedback you've sent, and those about projects whose reports you "
    "handle. Only the person who sent a report, its project's Owners and Maintainers, and "
    "admins can see it."
)
BUGS_LABEL = "Reports"
NEW_BUG = "New report"
BUGS_COUNT = "{count} report"
BUGS_COUNT_PLURAL = "{count} reports"
BUGS_EMPTY_TITLE = "No reports yet"
BUGS_EMPTY_TEXT = (
    "Found a bug in the engine, or have an idea? Send a report: it goes to the Axcenity team, "
    "or to a project's Owners and Maintainers."
)
BUGS_NO_MATCH_TITLE = "No reports match"
BUGS_NO_MATCH_TEXT = "Try other words, or clear the search and filters."
BUGS_CONTROLS_LABEL = "Search, filter and sort reports"
BUGS_SEARCH_LABEL = "Search reports"
BUGS_SEARCH_PLACEHOLDER = "Title or description"
BUGS_PAGES_LABEL = "Report pages"
FILTER_STATUS = "Status"
STATUS_ANY = "Any status"
STATUS_OPEN = "Open (new, confirmed or in progress)"
FILTER_KIND = "Kind"
KIND_ANY = "Any kind"
FILTER_PROJECT = "About"
PROJECT_ANY = "Anything"
FILTER_ASSIGNED = "Assigned"
ASSIGNED_ANY = "Anyone"
ASSIGNED_ME = "To me"
ASSIGNED_NOBODY = "To nobody"
SORT_NEWEST = "Newest"
SORT_OLDEST = "Oldest"
SORT_UPDATED = "Recently updated"
UNASSIGNED = "Unassigned"
YOURS = "Yours"

# The form.
BUG_CREATE_TITLE = "New report"
BUG_CREATE_LEDE = (
    "Report a bug or send feedback. A bug needs the steps to reproduce it, the engine "
    "version and your platform, so whoever handles it can see it happen. The engine is in "
    "alpha: thank you for helping."
)
BUG_SUBMIT = "Send report"
BUG_CANCEL = "Cancel"
BUG_FORM_PROJECT = "About"
BUG_FORM_PROJECT_HELP = (
    "The Axcenity Engine goes to the Axcenity team; a project goes to its Owners and Maintainers."
)
BUG_FORM_PROJECT_INVALID = "Choose the engine or one of your projects."
BUG_FORM_KIND = "Kind"
BUG_KIND_INVALID = "Choose a bug or feedback."
BUG_FORM_TITLE = "Title"
BUG_FORM_TITLE_HELP = "A short summary: “Decals spawn at the origin after Touched”."
BUG_FORM_DESCRIPTION = "What happened"
BUG_FORM_DESCRIPTION_HELP = "For feedback, what you'd like and why. Plain text."
BUG_FORM_STEPS = "Steps to reproduce"
BUG_FORM_STEPS_HELP = "Required for a bug: numbered steps from opening the editor."
BUG_FORM_EXPECTED = "What you expected"
BUG_FORM_EXPECTED_HELP = "Optional."
BUG_FORM_VERSION = "Engine version"
BUG_FORM_VERSION_HELP = (
    "Required for a bug: as the editor's About box shows it, such as 0.4.0-alpha.2."
)
BUG_FORM_PLATFORM = "Platform"
BUG_FORM_PLATFORM_HELP = "Required for a bug."
BUG_FORM_PLATFORM_EMPTY = "Choose…"
BUG_TITLE_REQUIRED = "Give the report a title."
BUG_DESCRIPTION_REQUIRED = "Say what happened (or, for feedback, what you'd like)."
BUG_STEPS_REQUIRED = "List the steps that make the bug happen."
BUG_VERSION_REQUIRED = "Give the engine version the bug happens in."
BUG_VERSION_INVALID = "Write the version as its release names it, such as 0.4.0 or 0.4.0-alpha.2."
BUG_PLATFORM_REQUIRED = "Choose the platform the bug happens on."
BUG_TOO_LONG = "Keep this to %(limit_value)d characters (it has %(show_value)d)."
BUG_LIMIT_REACHED = (
    "You've sent {limit} reports in the last day, the most the Hub allows. You can send "
    "another in {wait}."
)
BUG_SENT = "Report sent. You'll see its progress here."

# A report's page.
BUG_BACK = "Back to reports"
BUG_ABOUT = "About"
BUG_SUBMITTED_BY = "Sent by"
BUG_DELETED_MEMBER = "A deleted member"
BUG_DETAILS = "Details"
BUG_STATUS = "Status"
BUG_ASSIGNEE = "Assigned to"
BUG_MANAGE = "Handle this report"
BUG_CHANGE_STATUS = "Change status"
BUG_NEW_STATUS = "New status"
BUG_STATUS_FINAL = "Closed is final: this report's status can't change again."
BUG_ASSIGN = "Assign"
BUG_ASSIGN_TO = "Assign to"
BUG_ASSIGN_NOBODY = "Nobody"
BUG_ACTIVITY = "Activity"
BUG_NO_ACTIVITY = "Nothing yet. Comments and changes show here."
BUG_COMMENT_LABEL = "Comment"
BUG_COMMENT_HELP = "Plain text. The person who sent the report and whoever handles it see it."
BUG_COMMENT_REQUIRED = "Write a comment first."
BUG_COMMENT_SUBMIT = "Comment"
BUG_COMMENTED = "Comment added."
BUG_ACTIVITY_STATUS = "changed the status from {old} to {new}"
BUG_ACTIVITY_ASSIGNED = "assigned it to {name}"
BUG_ACTIVITY_UNASSIGNED = "unassigned it"
BUG_STATUS_CHANGED = "Status changed to {status}."
BUG_ASSIGNED = "Assigned to {name}."
BUG_UNASSIGNED = "Unassigned."
BUG_STATUS_REFUSED = "A report that's {old} can't change to {new}."
BUG_STATUS_UNKNOWN = "Choose one of the statuses offered."
BUG_ASSIGNEE_REFUSED = "Only someone who handles this report's project can be assigned it."
BUG_NO_CHANGE = "Nothing changed."
BUG_REPORT_A_BUG = "Report a bug"
BUG_PROJECT_REPORTS = "Bug reports"

# ---------- Reference photos (reports.photos) ----------

PHOTOS_LABEL = "Photos"
PHOTOS_HELP = (
    "Optional: up to {count} screenshots or photos (PNG, JPEG or WebP, 5 MB each). Only the "
    "people who can see this report see them. The Hub keeps its own copy, without location or "
    "camera details."
)
PHOTOS_TITLE = "Photos"
PHOTO_ALT = "Photo {number} of {count}, attached by {name}"
PHOTO_ALT_DELETED = "Photo {number} of {count}"
PHOTO_OPEN = "Open photo {number} full size"
PHOTO_REFUSED = {
    "too_big": "{name}: choose an image of 5 MB or less.",
    "not_an_image": "{name} isn't an image the Hub can read. Use PNG, JPEG or WebP.",
    "wrong_format": "{name}: use a PNG, JPEG or WebP image.",
    "too_small": "{name}: use an image at least 32 pixels on each side.",
    "too_large": "{name}: use an image no more than 8,000 pixels on either side.",
    "bad_ratio": "{name}: use an image no more than 10 times as long as it is wide.",
}
PHOTOS_TOO_MANY = "Attach up to {limit} photos at a time."
PHOTOS_REPORT_FULL = (
    "This report has {count} of its {limit} photos already; attach no more than {left}."
)
PHOTOS_REPORT_FULL_NONE = "This report already has its {limit} photos. Describe the rest in words."
