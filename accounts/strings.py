"""The account pages' copy (the app shell's rail, notices and messages), as data."""

PROFILE_SAVED = "Profile saved."
VERIFICATION_SENT = "We've sent a new verification link. Check your inbox."
VERIFICATION_WAIT = (
    "A verification link was sent a moment ago. Check your inbox, or try again in a few minutes."
)
VERIFY_TO_CONTRIBUTE = (
    "Verify your email address before you post, create a project or send a report. "
    "Everything else works while you wait."
)
UNVERIFIED_NOTICE = "Your email address isn't verified yet."
TWO_FACTOR_ON = "On: an authenticator app"
TWO_FACTOR_OFF = "Off"

# The app shell frames two areas, each with its own rail, and the site nav marks its link
# (marketing.content: Community, and "Account center" for a signed-in member): Community (the
# public pages, and the writing beside them) and the Account Center (everything that needs an
# account).
AREA_COMMUNITY, AREA_ACCOUNT = "community", "account"
# Community's pages: every view of these namespaces, and these views. A project's public page
# says so itself (its view sets `app_area`); everything else is the Account Center.
COMMUNITY_NAMESPACES = {"forums", "showcases", "guides"}
COMMUNITY_VIEWS = {
    "projects:explore",
    "projects:review",
    "projects:review_delete",
    "reports:create",
}

# The rails: sections of (key, label, URL name, icon), in order. Every Account settings page
# is the "account" item, except Connected accounts and API tokens, which have their own.
RAIL_COMMUNITY_HEADING = "Community"
RAIL_COMMUNITY = [
    ("explore", "Projects", "projects:explore", "star"),
    ("forums", "Forums", "forums:list", "chat"),
    ("showcases", "Showcases", "showcases:list", "image"),
    ("guides", "Guides", "guides:list", "guide"),
]
RAIL_HEADING = "Account"
RAIL_HUB_HEADING = "Workspace"
RAIL_HUB = [
    ("projects", "Your projects", "projects:list", "folder"),
    ("reports", "Reports", "reports:bug_list", "flag"),
    ("servers", "Game servers", "servers:list", "server"),
]
# Moderators only (moderation.services.can_moderate).
RAIL_MODERATION_HEADING = "Moderation"
RAIL_MODERATION = [
    ("moderation", "Queue", "moderation:queue", "shield"),
    ("moderation_log", "Log", "moderation:log", "history"),
]
# Superusers only (integrations.access.can_manage).
RAIL_SITE_HEADING = "Site"
RAIL_SITE = [
    ("integrations", "Integrations", "integrations:index", "ping"),
]
RAIL_ACCOUNT = [
    ("account", "Account settings", "accounts:profile", "user"),
    ("connections", "Connected accounts", "socialaccount_connections", "link"),
    ("tokens", "API tokens", "accounts:tokens", "key"),
    ("notifications", "Notifications", "notifications:list", "bell"),
]
# Account settings' tabs that are rail items of their own.
RAIL_OWN_TABS = {"connections", "tokens"}
# Account settings' tabs: (key, label, URL name, icon), in order.
ACCOUNT_TABS = [
    ("profile", "Profile", "accounts:profile", "user"),
    ("email", "Email", "account_email", "mail"),
    ("password", "Password", "account_change_password", "lock"),
    ("two_factor", "Two-factor", "mfa_index", "shield"),
    ("connections", "Connected accounts", "socialaccount_connections", "link"),
    ("tokens", "API tokens", "accounts:tokens", "key"),
]
# Which page a view is, by its view name (allauth's pages included; every mfa_* page is
# two_factor).
PAGES = {
    "accounts:profile": "profile",
    "account_email": "email",
    "accounts:verify_email": "email",
    "accounts:add_email": "email",
    "account_change_password": "password",
    "account_set_password": "password",
    "socialaccount_connections": "connections",
    "accounts:tokens": "tokens",
    "accounts:token_create": "tokens",
    "accounts:token_rotate": "tokens",
    # Reporting someone's post, comment, showcase, review or guide belongs to no rail item.
    "reports:create": "",
    "moderation:log": "moderation_log",
    # A member's own standing belongs to no rail item.
    "moderation:standing": "",
    "projects:explore": "explore",
    "projects:review": "explore",
    "projects:review_delete": "explore",
}
# Every page of these URL namespaces belongs to a rail item.
RAIL_NAMESPACES = {
    "projects": "projects",
    "forums": "forums",
    "showcases": "showcases",
    "guides": "guides",
    "reports": "reports",
    "moderation": "moderation",
    "notifications": "notifications",
    "integrations": "integrations",
    "servers": "servers",
}
RAIL_LABEL = "Menu"
# The sidebar's title, per area, and its toggle's words (as the Toolbox's).
RAIL_TITLES = {AREA_COMMUNITY: "Community", AREA_ACCOUNT: "Account center"}
RAIL_TOGGLE = "Toggle sidebar"
RAIL_COLLAPSE = "Collapse sidebar"
RAIL_EXPAND = "Expand sidebar"
SEE_STANDING = "See your standing"
SIGN_OUT = "Sign out"
SIGN_IN = "Sign in"

# Account settings' header: who's signed in and the state of their account at a glance.
SETTINGS_LABEL = "Account settings"
MEMBER_SINCE = "Member since {date}"
STATUS_EMAIL = "Email"
STATUS_TWO_FACTOR = "Two-factor"
STATUS_GITHUB = "GitHub"
GITHUB_LINKED_SHORT = "Linked"
GITHUB_NOT_LINKED_SHORT = "Not linked"
GITHUB_RECONNECT_SHORT = "Reconnect"
TWO_FACTOR_ON_SHORT = "On"
TWO_FACTOR_OFF_SHORT = "Off"
PHOTO_ALT = "Profile photo of {name}"

# Profile.
PROFILE_TITLE = "Profile"
PROFILE_LEDE = "What other members see beside your posts and projects."
PROFILE_EDIT = "Edit profile"
PROFILE_SAVE = "Save profile"
PROFILE_PREVIEW = "Preview"
PROFILE_PREVIEW_TAG = "As others see you"
PROFILE_NO_BIO = "No bio yet."
PHOTO_TITLE = "Photo"
PHOTO_NONE = "No photo yet: your initial is shown instead."
ACCOUNT_DETAILS = "Account"
USERNAME = "Username"
USERNAME_NOTE = "Usernames can't be changed yet."
JOINED = "Joined"
EMAIL = "Email"
VERIFIED = "Verified"
NOT_VERIFIED = "Not verified"
TWO_FACTOR = "Two-factor sign-in"
MANAGE = "Manage"

# Email.
EMAIL_TITLE = "Email"
EMAIL_LEDE = "Where we send verification links and password resets."
EMAIL_ADDRESS = "Your address"
EMAIL_STATUS = "Status"
EMAIL_USED_FOR = "Used for"
EMAIL_USED_FOR_VALUE = "Signing in, verification, password resets"
EMAIL_ONE_ADDRESS = (
    "Each account has one email address, and no two accounts share one. "
    "Changing your address isn't available yet."
)
EMAIL_SENDS_TITLE = "What we send"
EMAIL_SENDS = [
    (
        "mail",
        "Verification links",
        "To confirm this address is yours: when you sign up, and whenever you ask for another.",
    ),
    (
        "key",
        "Password reset links",
        "Only when someone asks to reset this account's password. Each link works once, "
        "within an hour.",
    ),
    ("check", "Nothing else", "No newsletters and no marketing."),
]
RESEND = "Send the verification link again"
VERIFY_TITLE = "Verify your email"
CONTINUE = "Continue"

# Adding an email (accounts:add_email): an account the Toolbox import made, until it has a
# verified address (accounts.middleware.EmailRequiredMiddleware).
ADD_EMAIL_TITLE = "Add your email"
ADD_EMAIL_LEDE = (
    "Your Toolbox account has moved to the Hub. Add an email address and verify it to "
    "carry on: it's where the Hub sends verification links and password resets."
)
ADD_EMAIL_FIELD = "Email address"
ADD_EMAIL_SUBMIT = "Send me a verification link"
ADD_EMAIL_CHANGE = "Use a different address"
ADD_EMAIL_NONE = "No address yet."
ADD_EMAIL_SENT = "We've sent a verification link to {email}. Open it to finish."
ADD_EMAIL_TOO_MANY = "Too many attempts. Wait a minute, then try again."
ADD_EMAIL_HELP = (
    "Until it's verified, the Hub shows you only this page. You can still sign out, and "
    "your API tokens keep working."
)

# Password (templates/account/password_change.html). The rules are the validators in
# settings.AUTH_PASSWORD_VALIDATORS, in words.
PASSWORD_TITLE = "Password"
PASSWORD_LEDE = "Change the password you sign in with. You stay signed in on this browser."
PASSWORD_FORM = "Change password"
PASSWORD_SAVE = "Change password"
PASSWORD_RULES_TITLE = "A good password"
PASSWORD_RULES = [
    "At least 8 characters: a few unrelated words make a long one easy to remember.",
    "Not like your username or email address.",
    "Not a commonly used password, and not only numbers.",
    "Not one you use on another site.",
]
PASSWORD_AFTER = "Changing it signs your account out of every other browser."

# Two-factor (templates/mfa/index.html; allauth's other two-factor pages keep their words).
TWO_FACTOR_TITLE = "Two-factor sign-in"
TWO_FACTOR_LEDE = (
    "Ask for a code from your phone as well as your password, so a stolen password alone "
    "can't open your account."
)
TWO_FACTOR_METHODS = "Sign-in methods"
TOTP_TITLE = "Authenticator app"
TOTP_ON = "Active: signing in asks for the six-digit code your app shows."
TOTP_OFF = (
    "Not set up. Any authenticator app works: scan a QR code with it, then enter the code it shows."
)
TOTP_ACTIVATE = "Activate"
TOTP_DEACTIVATE = "Deactivate"
CODES_TITLE = "Recovery codes"
CODES_ON = (
    "{unused} of {total} codes left. Each one signs you in once, for when your phone isn't "
    "with you. Keep them somewhere safe."
)
CODES_OFF = "Made when you activate an authenticator app."
CODES_LEFT = "{unused} left"
CODES_NONE = "None yet"
CODES_VIEW = "View"
CODES_DOWNLOAD = "Download"
CODES_GENERATE = "Generate new codes"
STATE_ON = "On"
STATE_OFF = "Off"

# GitHub linking (socialaccount_connections, accounts.adapter.SocialAccountAdapter).
CONNECTIONS_TITLE = "Connected accounts"
CONNECTIONS_LEDE = (
    "Link your GitHub account so you can connect your engine repositories to Hub projects. "
    "GitHub is never used to sign in: you always sign in with your email."
)
GITHUB = "GitHub"
GITHUB_ACCOUNT = "Account"
GITHUB_STATUS = "Status"
GITHUB_STATE_OK = "Linked"
GITHUB_STATE_NEEDS_RECONNECT = "Needs reconnecting"
GITHUB_STATE_UNAVAILABLE = "Linked (GitHub couldn't be reached just now)"
GITHUB_RECONNECT_PROMPT = (
    "GitHub no longer accepts this link: it was revoked or has expired. Reconnect to "
    "keep using it, or unlink it."
)
GITHUB_UNAVAILABLE_NOTE = "We'll check again next time. Nothing has changed on your account."
GITHUB_NOT_LINKED = "No GitHub account is linked."
GITHUB_ACCESS_NOTE = (
    "The Hub asks GitHub for no extra permissions: only your public profile and public "
    "repositories. Your GitHub token is stored encrypted and deleted when you unlink."
)
GITHUB_WHAT_TITLE = "What linking does"
GITHUB_WHAT = [
    (
        "folder",
        "Connects repositories to projects",
        "Link a repository to a Hub project and the Hub keeps its details current.",
    ),
    (
        "shield",
        "Checks your role first",
        "Before anything that depends on a repository, the Hub asks GitHub what you may do "
        "with it.",
    ),
    (
        "lock",
        "Never a way to sign in",
        "You always sign in with your email. GitHub only links.",
    ),
]
GITHUB_CONNECT = "Link GitHub"
GITHUB_RECONNECT = "Reconnect GitHub"
GITHUB_UNLINK = "Unlink GitHub"
GITHUB_UNLINK_NOTE = "You'll be asked for your password (or two-factor code) first."
GITHUB_OFF = "GitHub linking isn't available on this server yet."
GITHUB_NOT_SIGN_IN = (
    "GitHub isn't a way to sign in to the Hub. Sign in with your email, then link GitHub "
    "from Connected accounts."
)
GITHUB_LINKED_ELSEWHERE = (
    "That GitHub account is already linked to another Hub account. Unlink it there first."
)
GITHUB_ONE_ACCOUNT = (
    "Your Hub account already has a GitHub account linked. Unlink it before linking another."
)
# allauth's pages when a link doesn't finish (templates/socialaccount/).
GITHUB_LINK_FAILED_TITLE = "GitHub wasn't linked"
GITHUB_LINK_FAILED = (
    "The link didn't finish, so nothing was linked. The request may have expired or come "
    "from another browser. Start again from Connected accounts."
)
GITHUB_LINK_CANCELLED_TITLE = "Linking cancelled"
GITHUB_LINK_CANCELLED = "You cancelled on GitHub, so nothing was linked."
GITHUB_BACK = "Back to Connected accounts"
# allauth's messages (templates/socialaccount/messages/).
GITHUB_LINKED = "GitHub account linked."
GITHUB_RECONNECTED = "GitHub account reconnected."
GITHUB_UNLINKED = "GitHub account unlinked. Its token has been deleted from the Hub."

# ---------- API tokens (accounts:tokens) ----------
TOKENS_TITLE = "API tokens"
TOKENS_LEDE = (
    "A token lets the engine, or a script of yours, read your projects through the Hub's API. "
    "Treat each one like a password."
)
TOKENS_LIST = "Your tokens"
TOKENS_EMPTY = "You have no API tokens yet."
TOKEN_NAME = "Name"
TOKEN_PREFIX = "Token"
TOKEN_CREATED_ON = "Created"
TOKEN_LAST_USED = "Last used"
TOKEN_NEVER_USED = "Never"
TOKEN_REVOKE = "Revoke"
TOKEN_ROTATE = "Rotate"
TOKENS_ROTATE_NOTE = (
    "If a key may have leaked, rotate its token: it gets a new key and the old one stops "
    "working at once."
)
TOKEN_ROTATE_TITLE = "Rotate this token?"
TOKEN_ROTATE_LEDE = (
    "Rotating gives the token a new key, shown to you once. Its name stays the same."
)
TOKEN_ROTATE_WARNING = (
    "The old key stops working the moment you rotate. Every application, script or editor "
    "still using it will be refused by the API until you update it with the new key."
)
TOKEN_ROTATE_CONFIRM = "Rotate token"
TOKEN_CURRENT_KEY = "Current key"
TOKEN_CANCEL = "Cancel"
TOKEN_REVOKED = "Token revoked. Anything using it can no longer reach the API."
TOKEN_NEW = "New token"
TOKEN_CREATE = "Create token"
TOKEN_REAUTH_NOTE = (
    "You'll confirm it's you first, every time: with your authenticator app when two-factor "
    "is on, otherwise with your password."
)
TOKEN_ROTATE_REAUTH_NOTE = (
    "You'll confirm it's you first: with your authenticator app when two-factor is on, "
    "otherwise with your password."
)
TOKEN_USE_TITLE = "Using a token"
TOKEN_USE_TEXT = "Send it in the Authorization header of each request to the API:"
TOKEN_CREATED_TITLE = "Your new token"
TOKEN_CREATED_LEDE = (
    "Copy it now: it won't be shown again. The Hub keeps only a fingerprint of it, so if you "
    "lose it, revoke it and make another."
)
TOKEN_DONE = "I've copied it"
TOKEN_DONE_WARNING = (
    "Once you click “I've copied it”, you won't be able to see this key again: the Hub "
    "can't show it a second time."
)
TOKEN_ROTATED_TITLE = "Your token's new key"
TOKEN_ROTATED_LEDE = (
    "The old key has stopped working. Copy the new one now and update every application, "
    "script or editor that used the old one: until you do, the API refuses them."
)
COPY = "Copy"
COPIED = "Copied"
COPY_FAILED = "Couldn't copy"
