"""The project pages' copy and messages, as data."""

# Names and the limit.
NAME_TAKEN = "A project with this name already exists."
NAME_REQUIRED = "Give the project a name."
NAME_UNUSABLE = "Use at least one letter or digit, and not just “new”, “hooks” or “explore”."
LIMIT_REACHED = "You already own 5 projects, the most one member can. Delete one to create another."

# Teams: invitations, roles and the last Owner.
ROLES = {"owner": "Owner", "maintainer": "Maintainer", "viewer": "Viewer"}
ROLE_NOTES = {
    "owner": "Everything: the team, the repository, renaming and deleting.",
    "maintainer": "Edits the description and refreshes the repository's details.",
    "viewer": "Reads the project, its repository's details and its team.",
}
NO_SUCH_MEMBER = "No Hub member is called “{username}”."
INVITE_YOURSELF = "You're already in this project."
ALREADY_MEMBER = "{username} is already in this project."
ALREADY_INVITED = "{username} already has an invitation to this project."
ROLE_INVALID = "Choose Owner, Maintainer or Viewer."
MEMBER_AT_LIMIT = "{username} already owns 5 projects, the most one member can."
LAST_OWNER = (
    "A project needs at least one Owner. Make someone else an Owner first, or delete the project."
)
LAST_OWNER_ACCOUNT = (
    "This account is the only Owner of a project. Make someone else an Owner of it, or delete "
    "the project, before deleting the account."
)
INVITATION_GONE = "That invitation was cancelled or already answered."
TEAM = "Team"
REPORT_BUG = "Report a bug"
BUG_REPORTS = "Bug reports"
BUG_REPORTS_OPEN = "{count} open"
TEAM_LEDE = "Who works on this project, and what each role may do."
YOU = "You"
ROLES_TITLE = "Roles"
CHANGE_ROLE = "Change role"
REMOVE = "Remove"
LEAVE = "Leave project"
LEAVE_NOTE = "You'll lose access to this project. An Owner can invite you back."
LAST_OWNER_NOTE = (
    "You're this project's only Owner. Make someone else an Owner before you leave or step down."
)
INVITE_TITLE = "Invite members"
INVITE_LEDE = (
    "They'll see the invitation on their Projects page and can accept or decline it. "
    "Making someone an Owner gives them everything you can do."
)
INVITE = "Send invitation"
INVITE_MANY = "Send {count} invitations"
INVITING = "Inviting"
INVITING_LABEL = "People to invite"
INVITE_USERNAMES_HELP = "Separate several usernames with commas."
CHIP_REMOVE = "Remove {name} from the invitation"
CHIP_ADDED = "{name} added. {count} to invite."
CHIP_REMOVED = "{name} removed. {count} to invite."
SUGGEST_CHOSEN = "Added"
SUGGEST_STATES = {
    "available": "",
    "member": "Already in the team",
    "invited": "Already invited",
    "you": "You",
}
SUGGEST_NONE = "No Hub member's username or name starts with “{query}”."
SUGGEST_COUNT = "{count} members found. Use the arrow keys to choose one."
SUGGEST_HINT = (
    "Type at least two letters to find members, then choose each one. Add up to 10 at once."
)
PENDING_TITLE = "Pending invitations"
PENDING_ROW = "Invited as {role} by {inviter}"
CANCEL_INVITATION = "Cancel invitation"
INVITATIONS_TITLE = "Invitations"
INVITATION_ROW = "{inviter} invited you to join as {role}."
ACCEPT = "Accept"
DECLINE = "Decline"
SOMEONE = "An Owner"
NO_REPOSITORY_MEMBER = "No repository is linked yet. An Owner links it."
INVITE_INVALID = "Enter a username and choose a role."
INVITED = "Invited {names}. They'll see it on their Projects page."
INVITE_TOO_MANY = "Invite at most {limit} people at a time."
AND = "and"
ROLE_CHANGED = "Role changed."
MEMBER_REMOVED = "Member removed."
INVITATION_CANCELLED = "Invitation cancelled."
LEFT = "You left the project."
JOINED = "You joined the project."
DECLINED = "Invitation declined."

# Repository actions refused by the Hub's own rules.
PROJECT_HAS_REPOSITORY = "This project already has a repository. Unlink it to link another."
REPOSITORY_NAME_INVALID = (
    "Enter the repository as owner/name (for example axcenity-studios/space-game) or its "
    "GitHub address."
)
REPOSITORY_TAKEN = "This repository is already linked to a Hub project."
NO_REPOSITORY = "This project has no linked repository."
REPOSITORY_REPLACED = (
    "The name now belongs to a different repository on GitHub. Unlink it, then link the "
    "repository you mean."
)
WEBHOOKS_OFF = (
    "Webhooks aren't set up on this server, so details refresh when you open the project."
)

# Repository actions refused by what GitHub said, by projects.github.Reason.
REFUSED = {
    "no_github": "Link your GitHub account first, under Connected accounts.",
    "reconnect": (
        "GitHub no longer accepts your linked account. Reconnect it under Connected accounts."
    ),
    "insufficient": "GitHub says you don't have the permission this needs on the repository.",
    "no_access": (
        "GitHub didn't show you this repository: it doesn't exist, it's private, or your "
        "access was removed."
    ),
    "unverifiable": (
        "GitHub didn't report your permission on this repository, so the Hub can't allow this."
    ),
    "rate_limited": "GitHub's request limit for your account was reached. Try again later.",
    "unavailable": "GitHub couldn't be reached just now. Try again in a few minutes.",
}

# Pages.
LIST_TITLE = "Projects"
LIST_LEDE = (
    "Your engine projects in the Hub. Link each one to its GitHub repository and the Hub keeps "
    "the repository's details current."
)
LIST_COUNT = "{count} of {limit} projects"
NEW_PROJECT = "New project"
EMPTY_TITLE = "Start your first project."
EMPTY_LEDE = (
    "Create a project, then connect its GitHub repository in four short steps. Each step "
    "explains what to do as you reach it."
)
SETUP_LABEL = "Repository setup"
SETUP_COMPLETE = "Connected"
SETUP_PROGRESS = "{done} of {total}"
NO_REPOSITORY_YET = "No repository yet"
CREATE_TITLE = "New project"
CREATE_LEDE = "Give it a name. Next you'll connect its GitHub repository, step by step."
CREATE = "Create project"
EDIT_TITLE = "Edit project"
EDIT = "Edit"
SAVE = "Save changes"
CANCEL = "Cancel"
DELETE = "Delete project"
DELETE_TITLE = "Delete this project?"
DELETE_LEDE = (
    "This removes the project and its repository link from the Hub. Nothing on GitHub changes: "
    "remove the repository's webhook there yourself."
)
NO_DESCRIPTION = "No description yet."
CREATED = "Project created. Next, connect its GitHub repository."
SAVED = "Project saved."
DELETED = "Project deleted."

# The repository panel.
REPOSITORY = "Repository"
REPOSITORY_LINKED = "Repository linked. Next, add its webhook on GitHub."
REPOSITORY_UNLINKED = "Repository unlinked. Remove its webhook on GitHub too."
REPOSITORY_REFRESHED = "Repository details updated from GitHub."
REPOSITORY_UNLINK = "Unlink"
REPOSITORY_REFRESH = "Refresh from GitHub"
REPOSITORY_ON_GITHUB = "View on GitHub"
REPOSITORY_ARCHIVED = "Archived"
REPOSITORY_PRIVATE = "Private"
REPOSITORY_PUBLIC = "Public"
REPOSITORY_LIVE = "Live updates"
REPOSITORY_POLLED = "Hourly updates"
VISIBILITY = "Visibility"
DEFAULT_BRANCH = "Default branch"
LAST_PUSH = "Last push"
UPDATED = "Updated"
NEVER = "Never"
STALE_NOTICE = "Showing the details GitHub gave on {when}. {reason}"
RETRY_AFTER = "Try again after {when}."

# The setup checklist on a project's page (projects.setup). {placeholders} are filled in by
# the view.
SETUP_TITLE = "Set up your repository"
SETUP_DONE_TITLE = "Repository connected"
SETUP_DONE_NOTE = "GitHub tells the Hub about pushes, renames and deletions as they happen."
SETUP_OFF_NOTE = "Live updates aren't available on this Hub yet."
SETUP_SHOW = "Show steps"
SETUP_HIDE = "Hide steps"
STEP_STATES = {
    "done": "Done",
    "current": "Next",
    "attention": "Needs attention",
    "waiting": "Waiting",
    "off": "Not available",
}
STEPS = {
    "account": {
        "title": "Link your GitHub account",
        "icon": "chain",
        "current": (
            "The Hub checks your role on a repository with your own GitHub account. Linking "
            "asks GitHub for no extra permissions: only your public profile and public "
            "repositories."
        ),
        "attention": (
            "GitHub no longer accepts your linked account: it was revoked or has expired. "
            "Reconnect it to keep managing this repository."
        ),
        "done": "Linked as {login}.",
        "action": "Go to Connected accounts",
        "attention_action": "Reconnect on Connected accounts",
    },
    "repository": {
        "title": "Link a repository",
        "icon": "repo",
        "current": (
            "Choose a public repository you're an admin of on GitHub. A repository can belong "
            "to one Hub project."
        ),
        "waiting": "Link your GitHub account first.",
        "attention": "GitHub reports this repository was deleted. Unlink it, then link another.",
        "done": "{full_name} on GitHub.",
        "field": "GitHub repository",
        "placeholder": "owner/name",
        "help": "owner/name, or the repository's github.com address.",
        "action": "Link repository",
    },
    "webhook": {
        "title": "Add the webhook on GitHub",
        "icon": "hook",
        "current": (
            "A webhook makes GitHub tell the Hub about pushes, renames and deletions as they "
            "happen. Show this repository's settings, then add them on GitHub. The Hub checks "
            "you're still an admin of the repository first."
        ),
        "waiting": "Link a repository first.",
        "done": "Settings shown. You can show them again at any time.",
        "off": (
            "Live updates aren't turned on for this Hub yet, so GitHub can't send them. Your "
            "repository is still linked: its details refresh from GitHub when you open the "
            "project (at most hourly), or when you press Refresh from GitHub."
        ),
        "off_operator": (
            "Running this Hub yourself? Set GITHUB_WEBHOOK_SECRET in its .env and restart it to "
            "turn webhooks on."
        ),
        "show": "Show webhook settings",
        "show_again": "Show settings again",
        "hide": "Hide settings",
        "open_github": "Open GitHub's Add webhook page",
        "instructions": (
            "On GitHub, open the repository's Settings, then Webhooks, then Add webhook. Fill "
            "in these four fields, leave the rest as they are, and press Add webhook."
        ),
        "secret_note": (
            "This secret is for this repository's link only: don't share it. Unlinking and "
            "linking again gives a new address and secret."
        ),
        "local": (
            "GitHub can't reach {host}: it's this computer. Set HUB_PUBLIC_URL in the Hub's .env "
            "to an https:// address GitHub can reach, then restart it: the payload URL here "
            "will use that address."
        ),
    },
    "delivery": {
        "title": "Wait for GitHub's first delivery",
        "icon": "ping",
        "current": (
            "GitHub sends a ping as soon as the webhook is added. Reload this page to see "
            "whether it arrived."
        ),
        "waiting": "Add the webhook first.",
        "done": "First delivery {first}. Latest {last}.",
        "off": "Comes after the webhook, once live updates are turned on for this Hub.",
        "trouble": (
            "Nothing yet? On GitHub, open the webhook's Recent Deliveries tab. This step's help "
            "explains each response."
        ),
        "action": "Check again",
    },
}
# GitHub's Add webhook form, field by field: (GitHub's label, what to enter, copyable). The
# payload URL and secret come from the link (projects.services.webhook_settings).
WEBHOOK_FIELDS = [
    ("Payload URL", "{payload_url}", True),
    ("Content type", "application/json", False),
    ("Secret", "{secret}", True),
    ("Which events?", "Let me select individual events: Pushes and Repositories", False),
]
COPY = "Copy"
COPIED = "Copied"
COPY_FAILED = "Press Ctrl+C"
COPY_LABEL = "Copy {field}"

# Help on the setup checklist: each step's own (folded, unless it's the member's first
# repository and the step is current), and what to have ready before starting.
HELP_LABEL = "Help with this step"
HELP_BEFORE_TITLE = "Before you start"
HELP_BEFORE = [
    "A Hub account with a verified email address.",
    "A GitHub account.",
    "A public repository on GitHub that you're an admin of (you created it, or its owner made "
    "you an admin).",
]
HELP_STEPS = {
    "account": [
        "Press Go to Connected accounts (it's also a tab of Account settings), then Link GitHub.",
        "GitHub asks you to authorise Axcenity Hub. It asks for no extra permissions: the Hub "
        "can read only public information, and it can never change anything on GitHub.",
        "You come back to Connected accounts, showing your GitHub username.",
    ],
    "repository": [
        "Enter the repository as owner/name (for example "
        "axcenity-studios/space-game), or paste its github.com address.",
        "The Hub asks GitHub whether you're an admin of it. If you're not, or it's private, "
        "the Hub says so and links nothing.",
        "Each repository can belong to one Hub project, and each project has one repository.",
    ],
    "webhook": [
        "Press Show webhook settings. The Hub shows a payload URL and a secret "
        "made for this repository alone.",
        "Press Open GitHub's Add webhook page (or go to the repository's Settings, then "
        "Webhooks, then Add webhook).",
        "Copy the payload URL and the secret across, set Content type to application/json, "
        "choose “Let me select individual events”, tick Pushes and Repositories, and press "
        "Add webhook.",
    ],
    "delivery": [
        "GitHub sends a ping straight away. Reload this page: the last step turns Done and "
        "the repository shows Live updates.",
        "From then on, pushes, renames, archiving and deletion reach the Hub within seconds.",
    ],
}
HELP_ACCESS_TITLE = "What the Hub can and can't do"
HELP_ACCESS = [
    "It reads the repository's public details: its name, description, default branch, "
    "visibility and when it was last pushed to.",
    "It checks your role on the repository with GitHub before anything that depends on it. "
    "If an owner removes you, the Hub stops letting you act within a minute.",
    "It never writes to GitHub, never reads private repositories, and never sees your GitHub "
    "password. Your GitHub token is stored encrypted and deleted when you unlink.",
    "Without a webhook, the details refresh from GitHub when you open the project (at most "
    "hourly).",
]
HELP_TROUBLE_TITLE = "If a delivery fails"
HELP_TROUBLE_LEDE = (
    "On GitHub, open the repository's Settings, then Webhooks, choose the Hub's webhook and "
    "open Recent Deliveries. Each delivery shows the Hub's response:"
)
HELP_TROUBLE_HEAD = ("Response", "What it means", "What to do")
HELP_TROUBLE = [
    ("200 ok", "Received and applied.", "Nothing: it works."),
    (
        "202 ignored",
        "An event the Hub doesn't use.",
        "Nothing. Only Pushes and Repositories are needed.",
    ),
    (
        "400 malformed delivery",
        "The content type isn't JSON.",
        "Edit the webhook and set Content type to application/json.",
    ),
    (
        "403 signature missing or invalid",
        "The secret doesn't match.",
        "Show the webhook settings in the Hub again and paste the secret exactly. Relinking "
        "the repository gives a new secret.",
    ),
    (
        "404",
        "The payload URL isn't this repository's link.",
        "The repository was unlinked and linked again: paste the new payload URL.",
    ),
    (
        "409 delivery already received",
        "GitHub sent a delivery the Hub already has (Redeliver does this).",
        "Nothing: the Hub refuses repeats on purpose.",
    ),
    (
        "Couldn't connect",
        "GitHub couldn't reach the Hub.",
        "Check the payload URL: it must be the Hub's address on the internet.",
    ),
]
HELP_UNLINK = (
    "Unlinking makes the Hub forget the repository at once. It asks GitHub nothing, so it works "
    "even if you've lost access. Then delete the webhook on GitHub (Settings, Webhooks), since "
    "the Hub can't."
)


# ---------- Public projects, the directory and reviews (projects.reviews) ----------

PUBLIC_HELP = (
    "Anyone can see a public project's page and find it under Explore, signed out included, and "
    "members outside your team can review it and send it bug reports and feedback. Its "
    "repository is linked only while it's public on GitHub. The setup, the webhook and the "
    "team's controls stay yours."
)
VISIBILITY_LABELS = {True: "Public", False: "Private"}
MADE_PUBLIC = "The project is public. Anyone can see its page."
MADE_PRIVATE = "The project is private. Only its team can see it."

EXPLORE_TITLE = "Explore projects"
EXPLORE_LEDE = (
    "Public projects made with the Axcenity Engine (alpha). Open one to read about it, review "
    "it, or send its team a bug report or feedback."
)
EXPLORE_LINK = "Explore public projects"
EXPLORE_LABEL = "Public projects"
EXPLORE_SEARCH_LABEL = "Search public projects"
EXPLORE_SEARCH_PLACEHOLDER = "Name or description"
EXPLORE_PAGES_LABEL = "Public project pages"
EXPLORE_COUNT = "{count} public project"
EXPLORE_COUNT_PLURAL = "{count} public projects"
EXPLORE_EMPTY_TITLE = "No public projects yet"
EXPLORE_EMPTY_TEXT = (
    "When an Owner makes their project public, it shows up here. Owners do it from the "
    "project's Edit page."
)
EXPLORE_NO_MATCH_TITLE = "No projects match"
EXPLORE_NO_MATCH_TEXT = "Try other words, or clear the search."
SORT_NEWEST = "Newest"
SORT_NAME = "Name"
SORT_TOP_RATED = "Top rated"
SORT_MOST_REVIEWED = "Most reviewed"
PUBLIC_REPOSITORY = "Public repository"

# The public page.
PUBLIC_TAG = "Public project"
PUBLIC_LEDE_NOTE = "Made with the Axcenity Engine (alpha)."
NO_PUBLIC_REPOSITORY = "This project's source isn't public."
SEND_FEEDBACK = "Send feedback"
SIGN_IN_TO_HELP = "Sign in to review this project or send its team a bug report or feedback."
SIGN_IN = "Sign in"
REPORTS_PRIVATE_NOTE = (
    "Bug reports and feedback go to the project's Owners and Maintainers only. Reviews are public."
)

# Reviews.
REVIEWS_TITLE = "Reviews"
REVIEW_TITLE = "Review of {project} ({score}/5)"
REVIEW_COUNT = "{count} review"
REVIEW_COUNT_PLURAL = "{count} reviews"
REVIEW_AVERAGE = "{average} out of 5"
NO_REVIEWS = "No reviews yet."
REVIEW_FORM_TITLE = "Review this project"
REVIEW_EDIT_TITLE = "Your review"
REVIEW_SCORE_LABEL = "Rating"
REVIEW_SCORE_HELP = "1 star is poor, 5 is excellent."
REVIEW_STAR = {1: "1 star", 2: "2 stars", 3: "3 stars", 4: "4 stars", 5: "5 stars"}
REVIEW_BODY_LABEL = "Review"
REVIEW_BODY_HELP = "What works, what doesn't, and who it's for. Plain text, everyone can read it."
REVIEW_SUBMIT = "Post review"
REVIEW_UPDATE = "Save review"
REVIEW_POSTED = "Thanks. Your review is posted."
REVIEW_SAVED = "Your review is saved."
REVIEW_DELETE = "Delete review"
REVIEW_DELETE_CONFIRM = "Delete it"
REVIEW_DELETE_NOTE = "Your rating and review are removed from this project."
REVIEW_DELETED = "Your review is deleted."
REVIEW_EDITED = "edited"
REVIEW_YOURS = "Yours"
REVIEW_REPORT = "Report"
REVIEW_REPORTED = "Reported"
REVIEW_SCORE_REQUIRED = "Choose 1 to 5 stars."
REVIEW_BODY_REQUIRED = "Write a few words about the project."
REVIEW_TOO_LONG = "Keep this to %(limit_value)d characters (it has %(show_value)d)."
REVIEW_OWN_PROJECT = "You're in this project's team, so you can't review it."
REVIEW_NOT_PUBLIC = "Only public projects can be reviewed."
REVIEW_MODERATED = "A moderator took down your review of this project, so you can't post another."
REVIEW_LIMIT_REACHED = (
    "You've posted {limit} reviews in the last day, the most the Hub allows. You can post "
    "another in {wait}."
)
REVIEW_TEAM_NOTE = "Members outside the team review public projects. Your team sees them here."
