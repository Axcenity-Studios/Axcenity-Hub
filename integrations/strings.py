"""The Integrations page's words (templates/integrations/index.html, integrations.forms)."""

TITLE = "Integrations"
LEDE = (
    "Keys for the services the Hub calls: Cloudflare Turnstile, the email provider and the "
    "game-server panel. "
    "What you save here applies at once and wins over the server's environment variables; "
    "remove it to go back to them. Superusers only."
)
SECRETS_NOTE = (
    "Secrets are encrypted before they're stored and never shown again, here or anywhere. "
    "Leave a secret blank to keep the saved one."
)
KEYS_MISSING = (
    "Secrets can't be saved: SITE_SECRET_KEYS isn't set on the server. Set it (see "
    ".env.example), restart, and try again. Until then the environment's values apply."
)
REAUTH_NOTE = "Saving asks you to confirm it's you again after a few minutes."
REAUTH_AGAIN = "Confirm it's you again, then enter your changes once more. Nothing was saved."

SOURCE = "Using"
SOURCE_SITE = "Saved on this page"
SOURCE_ENVIRONMENT = "The server's environment variables"
SOURCE_OFF = "Not configured"
LAST_CHANGED = "Last changed"
LAST_CHANGED_BY = "{when} by {who}"
NEVER_CHANGED = "Never"
UNREADABLE = (
    "A secret is saved, but SITE_SECRET_KEYS can't read it (the key changed). Enter it "
    "again; until then the environment's values apply."
)
ON, OFF = "On", "Off"

TURNSTILE = "Cloudflare Turnstile"
TURNSTILE_TEXT = (
    "Checks that a person, not a script, sends the sign-up and password-reset forms. On "
    "when both keys are set. Get them from Cloudflare → Turnstile → Add widget, with this "
    "site's domain."
)
TURNSTILE_SITE_KEY = "Site key"
TURNSTILE_SITE_KEY_HELP = "Public: it's in the sign-up page."
TURNSTILE_SECRET_KEY = "Secret key"
TURNSTILE_REMOVE = "Remove the saved keys and use the server's"
TURNSTILE_SAVE = "Save Turnstile keys"
TURNSTILE_SAVED = "Turnstile keys saved."
TURNSTILE_REMOVED = "Saved Turnstile keys removed: the server's apply."
TURNSTILE_NEED_SITE_KEY = "Enter the site key, or tick Remove."
TURNSTILE_NEED_SECRET = "Enter the secret key."
TURNSTILE_TEST_KEYS = (
    "Cloudflare's test keys work on localhost: site 1x00000000000000000000AA, "
    "secret 1x0000000000000000000000000000000AA."
)

EMAIL = "Email"
EMAIL_TEXT = (
    "The provider that sends verification, password-reset and notification emails. Every "
    "provider here takes mail over SMTP; leave a connection field blank to use the "
    "provider's."
)
EMAIL_PROVIDER = "Provider"
EMAIL_HOST = "Host"
EMAIL_HOST_HELP = "Blank: the provider's. A host name only (smtp.example.com)."
EMAIL_PORT = "Port"
EMAIL_PORT_HELP = "Blank: 587."
EMAIL_SECURITY = "Security"
EMAIL_SECURITY_DEFAULT = "The provider's (STARTTLS)"
EMAIL_USERNAME = "Username"
EMAIL_USERNAME_HELP = "Blank for SendGrid (apikey) and Postmark (the token)."
EMAIL_SECRET = "Password, API key or token"
EMAIL_REMOVE_SECRET = "Remove the saved password or key"
EMAIL_FROM = "From address"
EMAIL_FROM_HELP = (
    "Blank: {default}. Your provider must allow it (a verified sender or domain). "
    "A name is fine: Axcenity Hub <noreply@example.com>."
)
EMAIL_SAVE = "Save email settings"
EMAIL_SAVED = "Email settings saved."
EMAIL_NEED_HOST = "Enter the SMTP server's host."
EMAIL_NEED_USERNAME = "{provider} needs a username."
EMAIL_NEED_SECRET = "Enter the {label}."
EMAIL_BAD_HOST = "Enter a host name only, such as smtp.example.com (no https://, no port)."
EMAIL_BAD_FROM = (
    "Enter an email address, optionally with a name: Axcenity Hub <noreply@example.com>."
)
EMAIL_SENDING = "Sending through"
EMAIL_ENVIRONMENT_MAILER = "The server's mailer ({backend})"
EMAIL_FROM_IN_USE = "From"
EMAIL_PROVIDERS = "What each provider needs"
EMAIL_PROVIDER_HOST = "Host"
EMAIL_PROVIDER_LOGIN = "Username"
EMAIL_PROVIDER_SECRET = "Secret"
EMAIL_PROVIDER_ASKED = "Yours"
EMAIL_PROVIDER_OPTIONAL = "If the server asks"
EMAIL_PROVIDER_TOKEN = "The token"

TEST = "Send a test email"
TEST_TEXT = "Sends one email to {address} through the settings in use now (save first)."
TEST_NO_ADDRESS = "Your account has no email address to send the test to."
TEST_SENT = "Sent a test email to {address} through {route}. Check the inbox (and spam)."
TEST_FAILED = (
    "The test email wasn't sent: {error}. Check the host, port, security, username and "
    "key, and that the From address is allowed."
)
TEST_SUBJECT = "Test email from the Axcenity Hub"
TEST_BODY = (
    "This is a test email from the Axcenity Hub's Integrations page.\n\n"
    "Sent through: {route}\nAsked for by: {who}\n\n"
    "If you got it, email works. Nothing else to do."
)

BAD_CHARACTERS = "This can't contain line breaks or control characters."
BAD_KEY = "Letters, digits and - _ . only."

PTERODACTYL = "Game-server panel"
PTERODACTYL_TEXT = (
    "The Pterodactyl panel behind Game servers. The Hub drives it through its API: members "
    "never sign in to the panel. Both keys come from a panel administrator: the Application "
    "API key (Admin → Application API, read and write on every resource) and that "
    "administrator's own Client API key (Account → API Credentials). The panel's Wings must "
    "list this site's address in allowed_origins for the console to connect."
)
PTERODACTYL_URL = "Panel address"
PTERODACTYL_URL_HELP = "The panel's own address, such as https://panel.example.com."
PTERODACTYL_APPLICATION_KEY = "Application API key"
PTERODACTYL_CLIENT_KEY = "Client API key"
PTERODACTYL_REMOVE = "Remove the saved panel and use the server's"
PTERODACTYL_SAVE = "Save panel settings"
PTERODACTYL_SAVED = "Panel settings saved."
PTERODACTYL_REMOVED = "Saved panel settings removed: the server's apply."
PTERODACTYL_NEED_URL = "Enter the panel's address, or tick Remove."
PTERODACTYL_BAD_URL = "Enter the panel's address only: http(s)://host[:port], no path."
PTERODACTYL_NEED_APPLICATION = "Enter the Application API key (it starts ptla_)."
PTERODACTYL_NEED_CLIENT = "Enter the Client API key (it starts ptlc_)."
PTERODACTYL_BAD_APPLICATION = "An Application API key starts ptla_."
PTERODACTYL_BAD_CLIENT = "A Client API key starts ptlc_."
PTERODACTYL_ADDRESS = "Panel"
