"""The guide pages' copy and messages, as data."""

# The list.
TITLE = "Guides"
LEDE = (
    "How to build things with Axcenity Engine: official guides from Axcenity, and guides "
    "written by members."
)
NEW_GUIDE = "Write a guide"
SIGN_IN_TO_WRITE = "Sign in to write"
EMPTY_TITLE = "No guides yet"
EMPTY_TEXT = "Write the first one: how you built a level, a script or a tool with the engine."
NO_MATCH_TITLE = "No guides match"
NO_MATCH_TEXT = "Try other words, another topic, or clear the search and filters."
GUIDES_LABEL = "Guides"
GUIDES_COUNT = "{count} guide"
GUIDES_COUNT_PLURAL = "{count} guides"

# Finding guides: search, filters, sorting and pages (guides.listing).
CONTROLS_LABEL = "Search, filter and sort guides"
SEARCH_LABEL = "Search guides"
SEARCH_PLACEHOLDER = "Search titles, summaries and guides"
PAGES_LABEL = "Guide pages"
SORT_NEWEST = "Newest"
SORT_OLDEST = "Oldest"
SORT_TITLE = "Title"
FILTER_KIND = "Kind"
KIND_ANY = "Official and community"
KIND_OFFICIAL = "Official"
KIND_COMMUNITY = "Community"
FILTER_TOPIC = "Topic"
TOPIC_ANY = "Any topic"

# The badges.
OFFICIAL = "Official"
OFFICIAL_HINT = "Written by Axcenity"
COMMUNITY = "Community"
COMMUNITY_HINT = "Written by a member"

# A guide's page.
BACK = "All guides"
YOURS = "Your guide"
PUBLISHED = "Published {when}"
EDITED_AT = "Edited {when}"
GUIDE_ACTIONS = "Guide actions"
EDIT = "Edit"
DELETE = "Delete"
REPORT = "Report"
REPORTED = "Reported"

# Writing and editing.
CREATE_TITLE = "Write a guide"
CREATE_LEDE = (
    "Share how you built something with Axcenity Engine. Write in Markdown; fence Luau code "
    "with ```luau. You can publish three guides a day."
)
EDIT_TITLE = "Edit guide"
PUBLISH = "Publish"
SAVE = "Save"
CANCEL = "Cancel"
CREATED = "Guide published."
SAVED = "Guide saved."
TITLE_LABEL = "Title"
TITLE_HELP = "Up to 120 characters."
TITLE_REQUIRED = "Give your guide a title."
TITLE_TOO_LONG = "Keep the title to 120 characters or fewer."
SUMMARY_LABEL = "Summary"
SUMMARY_HELP = "One line on what the guide teaches, up to 200 characters."
SUMMARY_REQUIRED = "Sum the guide up in one line."
SUMMARY_TOO_LONG = "Keep the summary to 200 characters or fewer."
SUMMARY_ONE_LINE = "Keep the summary to one line."
TOPIC_LABEL = "Topic"
TOPIC_REQUIRED = "Choose the guide's topic."
TOPIC_INVALID = "Choose one of the topics listed."
BODY_LABEL = "Guide"
BODY_HELP = (
    "Markdown, up to 20,000 characters: headings, lists, tables, links and code blocks "
    "(```luau for Luau). HTML and images aren't shown; links go to web pages, email "
    "addresses or Hub pages (/docs/…)."
)
BODY_REQUIRED = "Write the guide."
BODY_TOO_LONG = "Keep the guide to 20,000 characters or fewer."
OFFICIAL_LABEL = "Official guide"
OFFICIAL_HELP = (
    "Badged as Axcenity's own. Only staff with permission to publish official guides see this."
)
GUIDE_LIMIT_REACHED = "You can publish {limit} guides a day. You can publish again in {wait}."

# Deleting.
DELETE_TITLE = "Delete guide"
DELETE_LEDE = "This deletes the guide. It can't be undone."
DELETE_CONFIRM = "Delete guide"
KEEP = "Keep it"
DELETED = "Guide deleted."

# The rendered body: a refused link keeps its words; a refused image its description.
IMAGE_REFUSED = "[Image: {alt}]"
CODE_LABEL = "Code"
LUAU_CODE_LABEL = "Luau code"
TABLE_LABEL = "Table"
