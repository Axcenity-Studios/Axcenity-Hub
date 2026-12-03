"""Game servers' words (templates/servers/, servers.views)."""

TITLE = "Game servers"
LEDE = (
    "Your Axcenity game servers. Start and stop them, watch their console and send them "
    "commands, all from here with your Hub account."
)
COUNT = "{count} server"
COUNT_PLURAL = "{count} servers"
EMPTY_TITLE = "No game servers yet"
EMPTY_TEXT = (
    "When a server is set up for your account, it appears here. Your panel account is "
    "linked to this Hub account, so there's nothing to sign in to."
)
OFF_TITLE = "Game servers aren't set up on this site"
OFF_TEXT = "A superuser connects the game-server panel on the Integrations page."
DOWN_TITLE = "The game-server panel isn't answering"
DOWN_TEXT = "Your servers are safe; try again in a minute."
REFUSED_TEXT = (
    "The game-server panel refused the Hub's keys. A superuser checks them on the "
    "Integrations page."
)
LINK_FAILED = (
    "Your panel account couldn't be set up: the panel refused your details (another panel "
    "account may use your email address). A superuser can link it in the admin."
)

STATE = "Status"
ADDRESS = "Address"
CPU = "CPU"
MEMORY = "Memory"
DISK = "Disk"
UPTIME = "Up"
NO_ADDRESS = "No address"
UNLIMITED = "No limit"
UNKNOWN = "—"
OF = "{used} of {limit}"
STATES = {
    "running": "Running",
    "starting": "Starting",
    "stopping": "Stopping",
    "offline": "Offline",
    "installing": "Installing",
    "suspended": "Suspended",
    "unknown": "Unknown",
}
OPEN = "Open"
BACK = "All game servers"

POWER = "Power"
POWER_LABELS = {"start": "Start", "restart": "Restart", "stop": "Stop", "kill": "Kill"}
POWER_HELP = "Kill ends it at once without saving; use it only when Stop doesn't work."
POWER_SENT = "{signal} sent to {name}."
POWER_REFUSED = "That isn't something a server can be told."
BUSY = "The server is installing or suspended, so it can't be started or sent commands."

CONSOLE = "Console"
CONSOLE_CONNECTING = "Connecting to the console…"
CONSOLE_NO_SCRIPT = "The live console needs JavaScript. Power and commands work without it."
COMMAND = "Command"
COMMAND_HELP = "Typed into the server's console, as on its own terminal."
COMMAND_SEND = "Send"
COMMAND_SENT = "Sent to the console: {command}"
COMMAND_EMPTY = "Type a command first."
COMMAND_TOO_LONG = "Commands are at most {limit} characters."
COMMAND_OFFLINE = "Start the server before sending it commands."

FAILED = "The game-server panel didn't do that: {reason}. Try again in a minute."
REASONS = {
    "unconfigured": "it isn't set up",
    "unreachable": "it isn't answering",
    "refused": "it refused the Hub's keys",
    "invalid": "it refused the request",
    "failed": "it failed",
    "not_found": "it doesn't have that server",
}
