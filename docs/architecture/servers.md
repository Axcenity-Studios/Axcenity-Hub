# Game servers: the Pterodactyl panel, driven headless

Read this before touching `servers/`, the panel's settings or `static/js/servers.js`.
Members run their Axcenity game servers from the Hub, at `/servers/` (the Account Center's
**Workspace → Game servers**). The servers live on a [Pterodactyl](https://pterodactyl.io)
panel (MIT) and its Wings nodes. The Hub drives the panel through its API: members never
see the panel, get a key, or sign in anywhere but the Hub.

## What lives where

| File | Holds |
|---|---|
| `servers/panel.py` | The only module that calls the panel: the Application API (users, who owns what) and the Client API (one server's details, usage, power, commands, the console's token). Every failure is a `PanelError` with a `reason`; a 404 is `PanelNotFound` |
| `servers/services.py` | The member's panel account (`link`, `sync`), ownership (`owned`, `owned_servers`), the pages' view of a server (`describe`, `Server`, `Meter`), and acting on one (`power`, `command`, `console`) |
| `servers/models.py` | `PanelAccount`: which panel user is which member |
| `servers/views.py`, `urls.py` | The list, a server's page, and the power, command and console URLs |
| `templates/servers/` | `list.html`, `detail.html`, `partials/` (meters, the panel notice) |
| `static/js/servers.js` | The live console, live state and usage, and commands without a reload |
| `integrations/` | `PterodactylSettings` and `config.pterodactyl()`: the panel's address and keys ([integrations.md](integrations.md)) |

## The panel's keys

Two keys, both a **panel administrator's**, set on the Integrations page (encrypted, never
shown) or in `PTERODACTYL_URL`, `PTERODACTYL_APPLICATION_KEY` and `PTERODACTYL_CLIENT_KEY`.
What's saved on the page wins. Game servers are off unless the address and both keys are
there.

- **Application API key** (`ptla_…`, Admin → Application API, read and write on every
  resource): makes panel users, lists each one's servers.
- **Client API key** (`ptlc_…`, that administrator's Account → API Credentials): a
  server's state and usage, power, commands, and the console's token. An administrator's
  Client key reaches **every** server, so the Hub never calls a `client_*` function
  before `services.owned` says the member owns that server.

Pterodactyl can't mint a Client key for another user through its API, which is why the Hub
works on members' behalf with one administrator key and does the ownership check itself.

## Members and their panel accounts

- **Who:** signed-in members with a verified email address (`MemberRequiredMixin`). An
  unverified member is sent to verify first. A restricted member keeps their servers: a
  restriction is about posting, not hosting.
- **Linking** (`services.link`, the first visit to `/servers/`): the panel user with
  external id `hub-<pk>`; else a panel user with the member's email address and no
  external id, adopted (a server an admin set up before the member arrived), **never a
  panel administrator**; else a new panel user. Its username is the member's, lower-cased
  to what the panel accepts, plus `-<pk>`. Its password is random and never shown. The
  member's lock (`accounts.limits.lock_member`) makes two tabs link one user.
- **Keeping in step** (`services.sync`): each visit to the list compares the panel user's
  username, email and name with the member's and updates the panel when they differ.
- **A panel user deleted on the panel:** the link is dropped and made afresh next visit.
- Servers are made and assigned on the panel (its admin area, or the Application API) to
  the member's panel user. The Hub doesn't make servers.

## Ownership

`services.owned(user, identifier)` checks the identifier against the panel's form (eight
lower-case hex digits) before anything else, then asks the panel which servers the
member's panel user owns, **on every request**. A server moved to someone else leaves the
old owner's reach at once. A server the member doesn't own, or that doesn't exist, is a
**404 on every URL**, and the Client API is never called for it.

## URLs

| URL | Name | What |
|---|---|---|
| `/servers/` | `servers:list` | The member's servers as cards: state, address (the allocation's alias when it has one), uptime, CPU, memory and disk against their limits |
| `/servers/<identifier>/` | `servers:detail` | One server: the same facts, power, the console and the command line. A panel failure is a 503 with the notice |
| `/servers/<identifier>/power/` | `servers:power` | POST `signal` (`start`, `restart`, `stop`, `kill`); others are refused without reaching the panel |
| `/servers/<identifier>/command/` | `servers:command` | POST `command` (1 to 200 characters, no control characters). With `Accept: application/json`: 204, or 400 with `message` (a stopped server: "start it first") |
| `/servers/<identifier>/console/` | `servers:console` | GET: `{"socket", "token"}` for the console, never cached |

## The console

The page fetches `servers:console`, then the **browser talks to the node (Wings)
directly** over its websocket: `auth` with the token, then `send logs`. It shows `console
output` (colour codes removed, at most 1000 lines), `status` and `stats` (the state tag
and the usage), and fetches a new token on `token expiring`. A dropped socket is retried
five times. Without JavaScript the page still has power and commands as plain forms.

The node checks the socket's `Origin`: **Wings must list the Hub's address in
`allowed_origins`** (`/etc/pterodactyl/config.yml`, then restart Wings). A Hub served over
HTTPS needs the node on HTTPS too (`wss://`), or the browser refuses the socket.

## Failures

Every panel failure becomes a notice, never an error page, and never shows a key:
`off` (not configured), `refused` (a 401 or 403: the keys), `link_failed` (the panel
refused the member's details, such as an email another panel user has) and `down` (a
timeout, a 5xx, a body that isn't the expected JSON). One server the panel can't report
on shows as Unknown in the list. Requests time out after 3 s to connect and 8 s to read.
A server's environment (which can hold an RCON password) is never shown.

## Tests

`tests/test_servers.py` fakes the panel with `responses`: ownership on every URL (TDD),
linking, adopting and syncing (TDD), each failure's notice (TDD), the pages, power,
commands, the console token, which key each API gets, and the Integrations page's panel
settings.
