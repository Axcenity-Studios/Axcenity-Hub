# Integrations: the external services' keys

Read this before touching `integrations/`, Turnstile's keys or the mailer. Superusers
manage the keys of the services the Hub calls, at `/integrations/` (the Account Center's
**Site → Integrations**): Cloudflare Turnstile, the email provider and the game-server
panel ([servers.md](servers.md)).

## What lives where

| File | Holds |
|---|---|
| `models.py` | `TurnstileSettings`, `EmailSettings`, `PterodactylSettings` (a second secret, the Client API key, in `client_ciphertext`): one row each (pk 1), on the abstract `Integration` (the encrypted secret, `updated_by`, `updated_at`). `load()` returns the row or a blank unsaved one |
| `mail_providers.py` | The email presets (SendGrid, Mailgun, Postmark, Brevo, any SMTP server): host, port, security, a fixed username or a token one, the secret's name, help |
| `config.py` | What's in effect: `turnstile()`, `smtp()`, `from_email()`, `pterodactyl()` |
| `mail.py` | `EmailBackend`, `MAILERS["default"]`'s backend: the saved provider over SMTP, else the environment's mailer |
| `forms.py` | `TurnstileForm`, `EmailForm`, `PterodactylForm`: validation, encryption, who and when |
| `views.py`, `urls.py` | The page and its four POSTs; `access.py` has `can_manage` |

## Who

Active superusers only (`access.can_manage`). A signed-out visitor goes to sign in. Any
other member, staff and moderators included, gets a 404 on every URL. Each request, GET
included, needs a **recent re-authentication** (`api.reauth.recent_reauthentication`):
the password, or two-factor when it's on, within allauth's `REAUTHENTICATION_TIMEOUT`.
Signing in doesn't count. Once it's expired, the page sends the superuser to
re-authenticate with `?next=/integrations/` and **doesn't replay the POST**, which would
park the typed secret in the session. They re-enter it instead. Every response is
`never_cache`.

## Secrets

- Encrypted with `accounts.crypto` under **`SITE_SECRET_KEYS`** (Fernet, comma-separated:
  the first encrypts, every one decrypts, so a new key goes first during rotation).
  Development derives a key from `SECRET_KEY` when the variable is unset. Production
  never derives one: without the variable, the page shows a notice, refuses to save a
  secret, and the environment's values apply.
- A secret is never rendered: password inputs with `render_value=False`. A blank field
  keeps the saved secret, and a checkbox removes it. `Smtp.__repr__` leaves out the
  password, and logs record only who saved which service.
- A stored secret the keys can't read (the key changed) counts as none. The environment's
  values apply, and the page says the secret must be entered again.
- Inputs that reach a protocol refuse control characters: the secrets, the username and
  the From address (no header injection). Hosts must be bare host names.

## Precedence

Read on every use (one small query): a save applies at once in every process, with no
cache to go stale.

- **Turnstile:** the saved keys when both are saved and readable, else
  `TURNSTILE_SITE_KEY`/`TURNSTILE_SECRET_KEY`, else off. `accounts.turnstile.keys()`
  is the one reader. Removing the saved keys falls back to the environment.
- **Email:** `MAILERS["default"]` is `integrations.mail.EmailBackend` with the
  environment's mailer as its `fallback` option (`settings.ENVIRONMENT_MAILER`: the
  console in development, `DJANGO_EMAIL_*` SMTP in production). When it's made, it uses
  the saved provider when that's complete (a readable secret, except for plain SMTP, and a
  host), else the fallback. A connection field left blank takes the preset's value, and
  one that's entered wins (Mailgun's EU host, port 465 with SSL). Postmark's token is both
  the username and the password; SendGrid's username is `apikey`.
- **Game-server panel:** the saved address and both keys (`ptla_…` and `ptlc_…`, each
  checked for its prefix) when all three are saved and readable, else `PTERODACTYL_URL`,
  `PTERODACTYL_APPLICATION_KEY` and `PTERODACTYL_CLIENT_KEY`, else off. The address is an
  origin only (no path). `servers.panel` is the one reader. `Pterodactyl.__repr__` leaves
  out the keys.
- **From:** messages from `DEFAULT_FROM_EMAIL` go out from the saved From address instead.
  An explicit sender is left alone.

Every provider is reached over SMTP, so there's no provider SDK and no new dependency.
Django's test runner swaps `MAILERS` for locmem, so tests build `EmailBackend` directly
and fake `smtplib.SMTP` for the provider path.

## The test email

`POST /integrations/email/test/` sends one email to the superuser's own address through
the mailer in effect, then reports where it went. A failure names the error's class and
SMTP code (`SMTPAuthenticationError (535)`), never the server's reply text, which could
echo a credential.

## Adding a service

Add a model on `Integration`, a resolver in `config.py` that falls back to the
environment, and a form and panel. Point the service's code at the resolver, never at
`settings`. GitHub's OAuth App is still environment-only (`GITHUB_CLIENT_ID`/`_SECRET`,
read by allauth's app list).
