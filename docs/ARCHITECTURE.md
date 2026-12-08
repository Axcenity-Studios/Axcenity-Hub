# Architecture

Read this before adding models, URLs, views or services. **This page is an
index:** the rules below apply everywhere; topic files under
`docs/architecture/` get written as areas grow:

| Open… | Before you touch… |
|---|---|
| [architecture/github-releases.md](architecture/github-releases.md) | the GitHub release list behind `/download/`: choosing and validating the release, the cache, ETag, fallbacks and backoff |
| [architecture/accounts.md](architecture/accounts.md) | accounts and sign-in: the email-verification policy and gate, case-insensitive uniqueness, sessions, password reset, rate limits, enumeration, two-factor, Turnstile, production settings |
| [architecture/github-linking.md](architecture/github-linking.md) | linking a GitHub account: linking only (never sign-in), the OAuth App and its secrets, OAuth state, encrypted tokens and key rotation, revoked and expiring tokens, unlinking |
| [architecture/projects.md](architecture/projects.md) | projects, their teams and their repositories: roles and the permission table, invitations, the last Owner, locks, names, the concurrency-safe limit (`accounts/limits.py`), the no-scope permission check and its 60 s window, rate limits and budget, duplicate links, the webhook (per-link secrets, replays) |
| [architecture/public-projects.md](architecture/public-projects.md) | public projects: who sees a project's page, the repository shown only while public, the directory, reviews (one each, never the team's, the day's limit, moderation), bug reports from outside the team |
| [architecture/forums.md](architecture/forums.md) | forum posts, comments and ratings: who may do what; the author-only 404 lookups; hidden content in every query; the posting limits; the services and the verification gate |
| [architecture/showcases.md](architecture/showcases.md) | showcases, tags and likes: who may do what, the one-a-day limit, image uploads (the checks, processing, storage and files), slugs, tags |
| [architecture/guides.md](architecture/guides.md) | guides: who may write and change them, the Official mark and `guides.publish_official`, the three-a-day limit, the Markdown boundary (no raw HTML, no images, safe links only), slugs |
| [architecture/lists.md](architecture/lists.md) | search, filters, sorting and pages on any list: the query string, `config/listing.py`, how each bad parameter falls back, stable ordering, query counts, adding a list |
| [architecture/reports.md](architecture/reports.md) | the moderation states (`visible_to`, `published`, `can_see_moderated`) for any members' content; reporting a post or comment (the targets, the 404s, one report each in the database); bug reports and feedback (who sees and handles them, the transition table, assignees, the timeline, the daily limit) |
| [architecture/moderation.md](architecture/moderation.md) | moderating: who moderates (the permission), the append-only log, hiding, removing, restoring and dismissing, the queue, warnings, restrictions and what they block, a member's standing |
| [architecture/api.md](architecture/api.md) | the REST API (`/api/v1/`): its endpoints and fields, token sign-in, hashed tokens and the limit, the fresh check before making one, throttles, pages, adding an endpoint |
| [architecture/toolbox.md](architecture/toolbox.md) | the Toolbox's apps under `/toolbox/…` (`providers`, `catalog`, `packs`): what lives where, their URLs, Hub accounts, the publishing gate, the fixed export format, download defaults, the demo seed, what 17C adds |
| [architecture/integrations.md](architecture/integrations.md) | the Integrations page (superusers): Turnstile's, the email provider's and the game-server panel's keys, `SITE_SECRET_KEYS`, what wins over the environment, the mailer, the fresh re-authentication |
| [hosting.md](hosting.md) | putting the Hub and the game-server panel on one VPS: `deploy/vps/` (base, certificates, Pterodactyl and Wings, the egg and the Hub's keys, the Hub under gunicorn and nginx, updates, backups), the runbook and its checks |
| [architecture/servers.md](architecture/servers.md) | game servers: the Pterodactyl panel driven headless, its two administrator keys, members' panel accounts (linking, adopting, keeping in step), ownership on every request, the live console through Wings and its `allowed_origins`, failures as notices |
| [architecture/toolbox-migration.md](architecture/toolbox-migration.md) | moving a Toolbox database into the Hub (`toolbox_import`, `import_toolbox`): the runbook, account matching and collisions, the checks, atomic applies, rollback, the rehearsal |

## Layout

| Path | Holds |
|---|---|
| `config/` | Settings, root URLs, WSGI/ASGI, site-wide context processors, `theme.py` (the colour-scheme cookie), `errors.py` (every error page), `listing.py` (the shared list pattern: search, filters, sorting and pages from the query string, [architecture/lists.md](architecture/lists.md)) |
| `marketing/` | Public signed-out pages: Home, Download and Credits. `content.py` holds their copy, links and media manifest as data; `drawings.py` computes the drawn media; `media.py` cuts captures into derivatives (`manage.py make_media`); `github.py` is the one GitHub request (the engine's release list) and `releases.py` chooses the release, groups its builds and caches it; `legal.py` reflows the engine's LICENSE and NOTICE into prose for the download agreement ([frontend/download.md](frontend/download.md)); `credits.py` generates the crate and package lists for `/credits/` (`manage.py refresh_credits`, [frontend/credits.md](frontend/credits.md)) |
| `documentation/` | The engine docs at `/docs/`: `sync.py` (`sync_engine_docs`), `navigation.py`, `links.py`, `rendering.py`, `highlight.py`, `library.py` (the snapshot as served, and its build check), `api.py` (API pages as structure), `search.py` (the index and ranking), `diagrams.py`, `strings.py`. See [frontend/documentation.md](frontend/documentation.md) |
| `documentation/content/` | The committed snapshot of the engine's `documentation/` folder, with `SOURCE.json` (commit and tree). Only `sync_engine_docs` writes it |
| `accounts/` | Profiles and the sign-in policy around django-allauth: the verification gate (`access.py`), the signup-only verification stage, case-insensitive unique indexes, the rate-limit backstop, Turnstile, session lifetimes ([architecture/accounts.md](architecture/accounts.md)); GitHub linking: `GitHubLink`, `crypto.py`, `github.py` ([architecture/github-linking.md](architecture/github-linking.md)); `limits.py`, the lock behind every count-based limit and `next_allowed` for windowed ones |
| `projects/` | Projects, their teams and their GitHub repositories: `models.py` (roles and `PERMISSIONS`), `services.py` (the limit, linking, refreshing), `teams.py` (invitations, roles, the last Owner), `seed_team_demo` (demo members, development only), `github.py` (the member's repository calls and permission), `webhooks.py`, `reviews.py` and `listing.py` (public projects: [architecture/public-projects.md](architecture/public-projects.md)) ([architecture/projects.md](architecture/projects.md)) |
| `forums/` | Forum posts, comments, ratings and attachments: `models.py` (`ForumPost`, `Comment`, `Rating`, `Attachment`), `attachments.py` (photos and text files), `services.py` (writes and the posting limits), `listing.py` (the list's search, filters and sorts), `seed_forum_demo` (demo posts, development only), views answering HTMX with partials ([architecture/forums.md](architecture/forums.md)) |
| `showcases/` | Showcases, tags and likes: `models.py` (`Tag`, `Showcase`, `Like`), `images.py` (checking and remaking uploads), `services.py` (writes and the one-a-day limit), `listing.py` (search, tag and published filters, sorts), `seed_showcase_demo` (demo showcases, development only) ([architecture/showcases.md](architecture/showcases.md)) |
| `guides/` | Guides: `models.py` (`Guide`, `Topic`, the `publish_official` permission), `markdown.py` (the safe renderer), `services.py` (writes, the Official rule, three a day), `listing.py` (search, kind and topic filters, sorts), `seed_guide_demo` (development only) ([architecture/guides.md](architecture/guides.md)) |
| `reports/` | `moderation.py` (content states and who sees them), `Report` and its services, `targets.py` (what can be reported), the report page; `BugReport` and `BugActivity`, `bugs.py` (sending, the transition table, assigning, comments, the daily limit), `listing.py`, `seed_report_demo` (development only) ([architecture/reports.md](architecture/reports.md)) |
| `moderation/` | `ModerationAction` (the append-only log), `services.py` (who moderates, every action, restrictions, the queue, telling reporters), `automatic.py` (the automatic rules), the moderators' pages and the member's standing, `moderation_tags` (the shell's banner, Moderate links), `seed_moderation_demo` (development only) ([architecture/moderation.md](architecture/moderation.md)) |
| `notifications/` | In-app notifications: `Notification` (a member's message, link, read or not), `services.py` (`notify`, `unread_count`, `mark_all_read`), the list, the bell's tag. Reporters hear what happened to their reports ([architecture/moderation.md](architecture/moderation.md#telling-reporters)) |
| `api/` | The REST API at `/api/v1/` (Django REST Framework): `ApiToken` and `tokens.py` (hashed keys, the limit, `authenticate_key`), `authentication.py`, `reauth.py` (the fresh check before making a token), read-only views over the web pages' querysets ([architecture/api.md](architecture/api.md)) |
| `providers/`, `catalog/`, `packs/` | The Toolbox, ported: the asset APIs' clients (plain Python), Discover and the library, packs, the gallery, attribution, exports and `seed_toolbox_demo` (development only) ([architecture/toolbox.md](architecture/toolbox.md)) |
| `integrations/` | The Integrations page (`/integrations/`, superusers): `TurnstileSettings`, `EmailSettings`, `PterodactylSettings` (secrets encrypted), `mail_providers.py` (the SMTP presets), `config.py` (what's in effect: saved, else the environment's), `mail.py` (the default mailer) ([architecture/integrations.md](architecture/integrations.md)) |
| `servers/` | Game servers on the Pterodactyl panel: `panel.py` (the one module that calls it), `services.py` (panel accounts, ownership, what the pages show, power, commands, the console), `PanelAccount` ([architecture/servers.md](architecture/servers.md)) |
| `toolbox_import/` | `manage.py import_toolbox`: a Toolbox database into the Hub, read-only at the source, checked, atomic, with `ImportRun`/`ImportedRow` and a provable rollback ([architecture/toolbox-migration.md](architecture/toolbox-migration.md)) |
| `marketing/legal/` | The engine's `LICENSE` and `NOTICE`, copied in unchanged from `content.LEGAL_COMMIT`, and the generated `engine.json` (its crates) and `hub.json` (the Hub's packages). Only `credits.refresh` writes it (`manage.py refresh_credits`, or a test run when it's stale) |
| `marketing/media_sources/` | Captures as copied in (never served, never edited): the sources `make_media` reads |
| `templates/` | `base.html` (shared by every shell), `marketing/` (the marketing shell and its pages), `documentation/` (the docs layout and pages), `app/` (the app shell and the entrance), `allauth/` (allauth's layouts and elements), `accounts/`, `projects/`, `forums/` (pages and `partials/`, the HTMX answers), `showcases/`, `guides/`, `reports/`, `partials/` |
| `styles/source.css` | The Tailwind source; built into `static/css/tailwind.css` (git-ignored). It imports `styles/toolbox.css`, the Toolbox's styles ([frontend/toolbox-app.md](frontend/toolbox-app.md)) |
| `static/` | `js/`, `reel/` (the canvas kit and `reel/loops/`, the Home's animated recreations), `fonts/`, `brand/`, `marketing/media/` (the captures' derivatives, written by `make_media`, and the hero's film in `homestead/`) |
| `tests/` | Every test (see [TESTING.md](TESTING.md)) |



## Rules

- **Thin class-based views.** Logic goes in models and managers;
  cross-model workflows get a service module. Every public function in a
  deep module gets a docstring and type hints.
- **Every URL is named and app-namespaced** (`marketing:home`). The one exception is
  allauth's pages (`account_login`, `mfa_index`, ...): allauth reverses its own
  un-namespaced names. The Hub's account pages are `accounts:*`.
- **Access:** members-only views use `LoginRequiredMixin`; anything the
  caller can't see is a 404, never a 403. Every write is CSRF protected.
  Nothing is `csrf_exempt` except the repository webhook (`projects:webhook`), which
  authenticates each delivery by its signature instead, and the API's views (`api:*`), which
  read no cookies: they sign in by token only ([architecture/api.md](architecture/api.md)).
  Views that post, create or report use `accounts.access.VerifiedEmailRequiredMixin`,
  and their services call `ensure_can_contribute(user)`: unverified and restricted members
  are refused ([architecture/moderation.md](architecture/moderation.md#restrictions)).
- **HTMX** (django-htmx, `request.htmx`): a view answers an HTMX request with a partial and
  anything else with the page or a redirect, so every action works without JavaScript; it
  sends `Vary: HX-Request` and turns redirects into `HX-Redirect`. Writes are forms with
  their CSRF token ([frontend/forums.md](frontend/forums.md#htmx)).
- **Count-based limits** (5 projects; 5 posts a day and 5 comments a minute; 1 showcase a
  day; 3 guides a day; 5 bug reports a day) run in one transaction: `accounts.limits.lock_member(user)`, count (a
  window's: `next_allowed`), raise `LimitReached`, insert
  ([architecture/projects.md](architecture/projects.md#the-five-project-limit-concurrency-safe),
  [architecture/forums.md](architecture/forums.md#the-posting-limits)).
- **Lists** with search, filters, sorting or pages keep their state in the query string and
  read it through `config.listing` only: a visitor's value selects among declared sorts and
  choices, and never reaches the ORM as a field name or an ordering
  ([architecture/lists.md](architecture/lists.md)).
- **Members' content that moderation can hide** is read through `visible_to(user)` and
  interacted with through `published()` (`reports.moderation`), never filtered by hand
  ([architecture/reports.md](architecture/reports.md#moderation-states)).
- **New URLs are members-only by default:** `test_accounts_security.py` walks every
  URL, and anything not on its `PUBLIC` list must send an anonymous visitor to sign in.
- **Error pages** are the Hub's own for every status: `handler400`/`403`/`404`/`500` and
  `handler429` (allauth's rate limits) in `config/urls.py`, `CSRF_FAILURE_VIEW`, and
  `errors.ErrorPageMiddleware` for an empty 405. They render without context processors (no
  session or database, so a 500 renders even when the database failed), never echo what the
  visitor sent, and show Django's reason only under `DEBUG` ([FRONTEND.md](FRONTEND.md#error-pages)).
- **Secrets** come from environment variables, never the database, with one exception:
  the keys a superuser saves on the Integrations page (Turnstile, the email provider),
  stored encrypted with `SITE_SECRET_KEYS`, never rendered, and read only through
  `integrations.config` ([architecture/integrations.md](architecture/integrations.md)).
- **Untrusted input is validated against a fixed set** before use (the
  theme cookie is the first example: only `system`, `light`, `dark`).

## URLs

| URL | Name | View |
|---|---|---|
| `/` | `marketing:home` | `HomeView` |
| `/toolbox/`, `/toolbox/discover/…`, `/toolbox/library/…`, `/toolbox/settings/…`, `/toolbox/packs/…`, `/toolbox/attribution/…` | `packs:*`, `catalog:*` | The Toolbox's pages: the gallery, Discover and the license guide for anyone, the rest members only ([architecture/toolbox.md](architecture/toolbox.md#urls)) |
| `/download/agree/` | `marketing:download_agree` | `DownloadAgreeView`: the license agreement for `?file=<name>` (GET: terms and form; POST with CSRF and `agree=yes`: 303 to that file on GitHub). A file not in the current release is a 404 |
| `/credits/` | `marketing:credits` | `CreditsView`: the engine's NOTICE, every Rust crate and every Python package ([frontend/credits.md](frontend/credits.md)) |
| `/download/` | `marketing:download` | `DownloadView`: the engine's newest release from GitHub, its builds by system ([frontend/download.md](frontend/download.md)); varies on `User-Agent` and `Sec-CH-UA-Platform` |
| `/docs/` | `documentation:index` | `DocsIndexView`: the docs' README and a panel per section |
| `/docs/search/` | `documentation:search` | `DocsSearchView`: `?q=` search over the snapshot's index, `&page=` (20 a page) |
| `/docs/<path>/` | `documentation:page` | `DocsPageView`: a snapshot page by its lower-cased path without `.md` (`/docs/api/classes/part/`); a README is its folder; API pages get their own templates; unknown paths 404 |
| `/accounts/profile/` | `accounts:profile` | `ProfileView`: the member's own profile, its photo and its form (members only); the first tab of Account settings |
| `/accounts/verify-email/` | `accounts:verify_email` | `VerifyEmailView`: where the contribution gate sends an unverified member (`?next=`, same-site only) |
| `/accounts/add-email/` | `accounts:add_email` | `AddEmailView`: an account the Toolbox import made adds (or replaces) its address and resends the link; every other page sends it here until one is verified (other members go to `account_email`) ([architecture/accounts.md](architecture/accounts.md#the-email-gate-for-imported-accounts)) |
| `/accounts/email/` | `account_email` | `EmailView`: the address, its status and a resend button (replaces allauth's page) |
| `/accounts/tokens/` | `accounts:tokens` | `TokensView`: the member's API tokens (name, first characters, created, last used; never the key) and the form; never cached |
| `/accounts/tokens/new/`, `/tokens/<pk>/revoke/` | `accounts:token_create`, `accounts:token_revoke` | POST: make a token after a fresh re-authentication, answered with its key once (201, never cached); revoke one of your own (others 404) ([architecture/api.md](architecture/api.md#tokens)) |
| `/accounts/tokens/<pk>/rotate/` | `accounts:token_rotate` | `TokenRotateView`: one of your tokens (others 404). GET: the confirmation and its warning; POST: a new key after a fresh re-authentication, shown once; the old key stops working at once |
| `/accounts/3rdparty/` | `socialaccount_connections` | `ConnectionsView`: Connected accounts, the linked GitHub account's state (checked with GitHub), link, reconnect, and unlink (POST, after re-authentication); replaces allauth's page |
| `/accounts/github/login/` | `github_login` | `GitHubConnectView`: POST starts linking GitHub (never a sign-in); replaces allauth's view |
| `/accounts/github/login/callback/` | `github_callback` | allauth: GitHub's return; links only for the signed-in member (`SocialAccountAdapter`) |
| `/accounts/…` | `account_*`, `mfa_*`, `socialaccount_*` | allauth: sign in, sign up, sign out, confirm email, password change and reset, re-authenticate, two-factor (`/accounts/2fa/…`), a cancelled or failed link (`/accounts/3rdparty/login/…`) |
| `/projects/` | `projects:list` | `ProjectListView`: the member's invitations, every project they're in with their role, and the count of owned ones against the limit |
| `/projects/new/` | `projects:create` | `ProjectCreateView`: verified members, at most 5 projects each |
| `/projects/explore/` | `projects:explore` | `ProjectExploreView`: public projects, 24 a page; `?q=`, `&sort=` (newest, name, rated, reviewed), `&page=`; an HTMX request gets the list's part; public ([architecture/public-projects.md](architecture/public-projects.md)) |
| `/projects/<slug>/` | `projects:detail` | `ProjectDetailView`: the team gets the members' page: the setup checklist (Owners) and the repository (refetched when over an hour old, for Owners and Maintainers); `?webhook=show` shows the webhook's URL and secret to an Owner after an admin check, never cached. Anyone else gets a public project's public page (no GitHub call); a private one is a 404 to members outside the team, a sign-in for visitors |
| `/projects/<slug>/review/`, `/review/delete/` | `projects:review`, `projects:review_delete` | POST: post or change your review of a public project (verified, unrestricted, outside its team; 5 new a day); delete your own |
| `/projects/<slug>/edit/`, `/delete/` | `projects:edit`, `projects:delete` | Describe (Owners and Maintainers) or rename (Owners; the slug follows); delete after confirming (Owners) |
| `/projects/<slug>/repository/link/`, `/unlink/`, `/refresh/` | `projects:link_repository`, `projects:unlink_repository`, `projects:refresh_repository` | POST: link (Owners; needs admin on GitHub), unlink (Owners; GitHub not asked), refresh (Owners and Maintainers; needs read) |
| `/projects/<slug>/members/` | `projects:members` | `MembersView`: the team for any member; Owners' controls, pending invitations and invite form |
| `/projects/<slug>/members/invite/`, `/members/<pk>/role/`, `/members/<pk>/remove/`, `/invitations/<pk>/cancel/` | `projects:invite`, `projects:change_role`, `projects:remove_member`, `projects:cancel_invitation` | POST, Owners only (others 404): invite (verified), change a role, remove, cancel; the last Owner is kept |
| `/projects/<slug>/members/search/` | `projects:member_search` | `MemberSearchView`: GET `?q=`, Owners only (others 404): members to invite, as suggestions for the invite field; never cached |
| `/projects/<slug>/leave/` | `projects:leave` | POST, any member (not the last Owner) |
| `/projects/invitations/<pk>/accept/`, `/decline/` | `projects:accept_invitation`, `projects:decline_invitation` | POST, the invitee only (others 404) |
| `/projects/hooks/github/<hook_id>/` | `projects:webhook` | `GitHubWebhookView`: POST only, CSRF-exempt, signed deliveries ([architecture/projects.md](architecture/projects.md#webhooks)) |
| `/forums/` | `forums:list` | `PostListView`: the posts the visitor may see, 20 a page, with each one's comment count and average rating; `?q=`, `&sort=`, `&posted=`, `&comments=`, `&rating=`, `&page=` ([architecture/lists.md](architecture/lists.md)); an HTMX request gets the list's part; public |
| `/forums/new/` | `forums:create` | `PostCreateView`: verified members; up to 4 photos and text files |
| `/forums/<pk>/` | `forums:detail` | `PostDetailView`: a post, its rating and comments; public (hidden ones staff only). An HTMX request gets the post's part (Cancel) |
| `/forums/<pk>/edit/`, `/delete/` | `forums:edit`, `forums:delete` | The author only (anyone else, signed out included, 404): edit (verified) and delete, as full pages or in place through HTMX ([architecture/forums.md](architecture/forums.md)) |
| `/forums/<pk>/comments/`, `/rate/` | `forums:comment_create`, `forums:rate` | POST, verified members, a published post (404 otherwise): comment (5 a minute); rate 1–5 or `score=clear` (not your own post) |
| `/forums/<pk>/files/<id>/`, `…/thumb/` | `forums:attachment`, `forums:attachment_thumb` | `AttachmentView`: a post's photo (or its thumbnail) or text file, for anyone who may see the post (hidden ones staff only; anything else 404); text only as a plain-text download ([architecture/forums.md](architecture/forums.md#attachments)) |
| `/forums/comments/<pk>/` | `forums:comment` | A comment: through HTMX its part (Keep it); otherwise a redirect to it on its post; public |
| `/forums/comments/<pk>/delete/` | `forums:comment_delete` | The comment's author only (others 404): a confirmation page, or in place |
| `/showcases/` | `showcases:list` | `ShowcaseListView`: the showcases the visitor may see, 24 a page, as cards with their likes and tags; `?q=`, `&tag=`, `&posted=`, `&sort=`, `&page=` ([architecture/lists.md](architecture/lists.md)); an HTMX request gets the list's part; public |
| `/showcases/new/` | `showcases:create` | `ShowcaseCreateView`: verified members, one a day; an image upload ([architecture/showcases.md](architecture/showcases.md)) |
| `/showcases/<slug>/` | `showcases:detail` | `ShowcaseDetailView`: a showcase, its tags and likes; public (hidden ones staff only) |
| `/showcases/<slug>/edit/`, `/delete/` | `showcases:edit`, `showcases:delete` | The author only (anyone else, signed out included, 404): edit (verified; a new image optional) and delete, as full pages |
| `/showcases/<slug>/like/` | `showcases:like` | POST, verified members, a published showcase (404 otherwise), not your own: `action=like` or `unlike`; in place through HTMX |
| `/guides/` | `guides:list` | `GuideListView`: the guides the visitor may see, 20 a page, each with its badge (Official or Community) and topic; `?q=`, `&kind=` (official, community), `&topic=`, `&sort=` (newest, oldest, title), `&page=` ([architecture/lists.md](architecture/lists.md)); an HTMX request gets the list's part; public |
| `/guides/new/` | `guides:create` | `GuideCreateView`: verified, unrestricted members, three a day; Official only for holders of `guides.publish_official` ([architecture/guides.md](architecture/guides.md)) |
| `/guides/<slug>/` | `guides:detail` | `GuideDetailView`: a guide, its body rendered safely (`guides.markdown`); public (hidden ones staff only) |
| `/guides/<slug>/edit/`, `/delete/` | `guides:edit`, `guides:delete` | The author only (anyone else, signed out included, 404): edit (verified) and delete, as full pages |
| `/reports/bugs/` | `reports:bug_list` | `BugListView`: the bug reports and feedback the member may see (sent, or handled through a project's role; every one for admins), 20 a page; `?q=`, `&status=`, `&kind=`, `&about=`, `&assigned=`, `&sort=`, `&page=`; an HTMX request gets the list's part; members only |
| `/reports/bugs/new/` | `reports:bug_create` | `BugCreateView`: send a bug report or feedback about the engine, one of the member's projects or a public project (`?about=<slug>`, `&kind=`), with up to 4 photos; verified members, 5 a day |
| `/reports/bugs/<pk>/` | `reports:bug_detail` | `BugDetailView`: a report, its handling controls and timeline; its submitter, its project's Owners and Maintainers, and admins (anyone else 404, signed out included) ([architecture/reports.md](architecture/reports.md#bug-reports)) |
| `/reports/bugs/<pk>/status/`, `/assign/` | `reports:bug_status`, `reports:bug_assign` | POST, those who handle the report (others 404): a status along the transition table; an assignee who handles it, or nobody |
| `/reports/bugs/<pk>/comment/` | `reports:bug_comment` | POST, anyone who may see the report, verified; optional photos |
| `/reports/bugs/<pk>/photos/<photo>/`, `…/thumb/` | `reports:bug_photo`, `reports:bug_photo_thumb` | `BugPhotoView`: a report's photo or its thumbnail, for those who see the report (anyone else 404) ([architecture/reports.md](architecture/reports.md#photos)) |
| `/reports/<kind>/<pk>/` | `reports:create` | `ReportCreateView`: report someone else's published `post`, `comment`, `showcase`, `review` or `guide` (verified members; anything else 404) ([architecture/reports.md](architecture/reports.md)) |
| `/moderation/` | `moderation:queue` | `QueueView`: reported content waiting for a moderator, longest waiting first, 20 a page (`?page=`); moderators only (others 404) ([architecture/moderation.md](architecture/moderation.md)) |
| `/moderation/<kind>/<pk>/` | `moderation:content` | `ContentView`: a post, comment, showcase, review or guide whatever its state, its reports, history and actions; moderators only |
| `/moderation/<kind>/<pk>/act/` | `moderation:act` | POST, moderators: hide, remove, restore or dismiss (`action`, `reason`), and/or warn its author about it (`warn`, `warn_reason`, `warn_note`), in one transaction |
| `/moderation/members/<username>/` | `moderation:member` | `MemberView`: a member's standing and history (any case); moderators only |
| `/moderation/members/<username>/warn/`, `/restrict/`, `/lift/` | `moderation:warn`, `moderation:restrict`, `moderation:lift` | POST, moderators: warn (`warn_reason`, `warn_note`); restrict (`duration`: `day`, `week`, `month`, `indefinite`); lift |
| `/moderation/log/` | `moderation:log` | `LogView`: every action, 20 a page; `?q=`, `&kind=`, `&sort=`, `&page=`; an HTMX request gets the list's part; moderators only |
| `/moderation/standing/` | `moderation:standing` | `StandingView`: the member's own restriction, warnings and content taken down, with reasons; members only |
| `/notifications/` | `notifications:list` | `NotificationListView`: the member's own notifications, newest first, 20 a page; members only |
| `/api/v1/projects/` | `api:project_list` | `ProjectListAPI`: the caller's projects by token, 20 a page (`page_size` up to 100) ([architecture/api.md](architecture/api.md)) |
| `/api/v1/projects/<slug>/` | `api:project_detail` | `ProjectDetailAPI`: one of them with its repository and team; anyone else's 404 |
| `/api/v1/library/`, `/library/<pk>/` | `api:library_list`, `api:library_entry` | The Toolbox's library API (`catalog/api.py`): list (the library page's filters, 12 a page) and save; read, change or remove one of your entries (anyone else's 404) |
| `/api/v1/packs/`, `/packs/<pk>/`, `/packs/<pk>/export/` | `api:pack_list`, `api:pack_detail`, `api:pack_export` | The Toolbox's pack API (`packs/api.py`), read-only: public packs plus your own, one pack with its items, its manifest |
| `/notifications/read/` | `notifications:read` | POST: mark all of the member's notifications read |
| `/integrations/` | `integrations:index` | `IntegrationsView`: superusers only (others 404), after a fresh re-authentication; Turnstile's and the email provider's keys and what's in use, never a saved secret; never cached |
| `/integrations/turnstile/`, `/email/`, `/email/test/`, `/pterodactyl/` | `integrations:turnstile`, `integrations:email`, `integrations:email_test`, `integrations:pterodactyl` | POST, superusers: save (or remove) the Turnstile keys; save the email provider; send yourself a test email; save (or remove) the game-server panel's address and keys ([architecture/integrations.md](architecture/integrations.md)) |
| `/servers/` | `servers:list` | `ServerListView`: the member's game servers on the panel, as cards (verified members; links their panel account on first visit) ([architecture/servers.md](architecture/servers.md)) |
| `/servers/<identifier>/` | `servers:detail` | `ServerDetailView`: one of the member's servers: state, usage, power, the live console, the command line; anyone else's (or none) 404 |
| `/servers/<identifier>/power/`, `/command/` | `servers:power`, `servers:command` | POST, the server's owner (others 404): a power signal; a console command (JSON for the page's script) |
| `/servers/<identifier>/console/` | `servers:console` | GET, the server's owner: the console's socket and a short-lived token, never cached |
| `/errors/<kind>/` | `errors:preview` | A development server's preview of an error page (`400`, `403`, `csrf`, `404`, `405`, `429`, `500`); a 404 when `DEBUG` is off |
| `/media/<path>` | `media` | `config.media.development_media`: members' uploads (profile photos, showcase images) from `MEDIA_ROOT` on a development server; a 404 when `DEBUG` is off (production's web server serves the folder) |
| `/theme/` | `marketing:theme` | `ThemeView`: POST only, the no-JavaScript fallback for the theme switch |
| `/admin/` | `admin:*` | Django admin |

## Marketing pages

- Each view mixes in `MarketingPageMixin` (`marketing/views.py`), which
  adds the nav and footer content from `marketing/content.py`, and renders
  a template extending `marketing/shell.html`.
- `content.Link` is internal (`url_name`, optionally with a `fragment`
  such as `features`), external (`external`, an https URL) or `soon` (no
  target; rendered as a "Soon" label, never a link). It refuses any other
  combination. `content.all_links()` lists every link so the tests can
  check them. External links go only to the engine's repository.
- `content.Media` is one entry in the media manifest (`content.MEDIA`):
  its kind (`capture` or `illustrative`; a capture's `subject` is the
  engine or the Toolbox), caption, alt text, provenance,
  display sizes per breakpoint, and a source capture with its pixel size
  or a drawing template (optionally animated by a canvas loop). See
  [frontend/media.md](frontend/media.md).
- `marketing/media.py` (`widths_for`, `derivatives`, `build`) is the media
  pipeline; `manage.py make_media [--force]` runs it for every capture.
- Download links go to `/download/` (`marketing:download`). Engine links
  point at `github.com/Axcenity-Studios/Axcenity-Engine` (`github.ENGINE_REPO_URL`);
  the releases list is `/releases` (never `/releases/latest`: every release
  is a prerelease, so it 404s). Docs links go to `/docs/` (`documentation:index`,
  and `content.GETTING_STARTED`).
- `content.Link` takes `args` for a URL with arguments, and a `section`
  (a URL namespace) that marks it current anywhere in that section.

## The docs snapshot

- The engine repository's `documentation/` folder is the single source
  of truth. `manage.py sync_engine_docs` copies it from a commit into
  `documentation/content/`. The copy is atomic, checked against the
  commit's git tree, and checked by `Library.check()`.
- Pages render from the snapshot only: no request reads the engine
  repository, GitHub or the network. Text fixes are made in the engine
  and re-synced, never in the snapshot.
- Markdown rendering is a security boundary: raw HTML is off, and every
  link and image passes `links.resolve`'s allow-list. See
  [frontend/documentation.md](frontend/documentation.md).

## External APIs

- **GitHub** (Phase 7): `marketing/github.py` requests the engine's release
  list, unauthenticated, with a fixed `User-Agent`, a pinned API version, a
  timeout and `If-None-Match`. It never raises for an HTTP or network
  failure. `marketing/releases.py` caches the result in Django's cache
  (fresh for an hour, kept seven days as the fallback) and backs off after
  a failure. GitHub's data is untrusted input: every field is checked
  before use
  ([architecture/github-releases.md](architecture/github-releases.md)).
- **GitHub, as the member** (Phase 9): `accounts/github.py` checks a linked
  account's token (`GET /user`) and refreshes expiring ones, reusing
  `marketing/github.py`'s headers and timeout
  ([architecture/github-linking.md](architecture/github-linking.md)).
- **GitHub, as the member, for repositories** (Phase 10): `projects/github.py` reads
  `GET /repos/{owner}/{repo}` with the member's no-scope token: details and their permission
  (`permissions`), resolved before every repository-dependent action, with per-member
  backoff, an hourly budget and ETags ([architecture/projects.md](architecture/projects.md)).
- The cache is local memory in development. Production shares one (the
  database cache, or Redis): one list, one backoff and one set of rate limits
  for every process ([architecture/accounts.md](architecture/accounts.md)).

## Settings

`config/settings.py`: development defaults, and production when `DJANGO_DEBUG`
is off ([architecture/accounts.md](architecture/accounts.md#production-settings)).
`.env.example` lists every variable below (a test keeps it complete and value-free);
locally, copy it to `.env` (git-ignored) and run `uv run --env-file .env …`.

| Variable | Default | Effect |
|---|---|---|
| `DJANGO_DEBUG` | `true` | `DEBUG`; off is production: Secure cookies, SSL redirect, HSTS, shared cache, SMTP |
| `DJANGO_SECRET_KEY` | a development key | Required in production (50+ characters), or settings refuse to load |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated; required in production |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | none | Comma-separated `https://` origins whose form posts pass the CSRF check (`HUB_PUBLIC_URL` is added to them) |
| `DJANGO_BEHIND_PROXY`, `DJANGO_TRUSTED_PROXY_COUNT` | off, `1` | Production behind a TLS proxy: trust `X-Forwarded-Proto` and that many `X-Forwarded-For` hops |
| `DJANGO_REDIS_URL` | none | Production: Redis as the shared cache (otherwise the database cache) |
| `DJANGO_EMAIL_BACKEND` | console (dev), SMTP (production) | The environment's mailer: used unless a provider is saved on the Integrations page |
| `DJANGO_EMAIL_HOST`, `_PORT`, `_HOST_USER`, `_HOST_PASSWORD`, `_USE_TLS` | `localhost`, `587`, none, none, on | Production SMTP |
| `DJANGO_DEFAULT_FROM_EMAIL` | `Axcenity Hub <noreply@localhost>` | The sender, unless the Integrations page sets one |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | none | The GitHub OAuth App for account linking; off unless both and a token key are set |
| `GITHUB_WEBHOOK_SECRET` | none | The root secret for repository webhooks (each link's secret derives from it); webhooks are off (404) unless set |
| `HUB_PUBLIC_URL` | none | The Hub's address on the internet (scheme and host only): webhook payload URLs are built on it, its host is allowed, and it's a trusted CSRF origin (behind a tunnel or TLS proxy Django sees http while the browser posts from https); in development, a tunnel's address |
| `GITHUB_TOKEN_KEYS` | none | Comma-separated Fernet keys for GitHub tokens at rest (first encrypts); required in production when the app is set |
| `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` | none | Cloudflare Turnstile on signup and reset; off unless both are set (or saved on the Integrations page, which wins) |
| `SITE_SECRET_KEYS` | derived from the secret key (dev), none (production) | Comma-separated Fernet keys for the secrets saved on the Integrations page (first encrypts); production saves none without it |
| `DJANGO_MEDIA_ROOT` | `media/` in the repo (git-ignored) | Where members' uploads (profile photos, showcase images) are stored; production's web server serves it at `/media/` |
| `DJANGO_STATIC_ROOT` | `staticfiles/` in the repo (git-ignored) | Where `collectstatic` gathers the static files; production's web server serves it at `/static/` ([hosting.md](hosting.md)) |
| `DJANGO_PRIVATE_MEDIA_ROOT` | `private_media/` in the repo (git-ignored) | Bug report photos (`STORAGES["private"]`); never served by the web server, only by the Hub to those who see the report |
| `PTERODACTYL_URL`, `PTERODACTYL_APPLICATION_KEY`, `PTERODACTYL_CLIENT_KEY` | none | The game-server panel and a panel administrator's two keys; Game servers are off unless all three are set (or saved on the Integrations page, which wins) ([architecture/servers.md](architecture/servers.md)) |
| `AXCENITY_ENGINE_DIR` | `~/Documents/VSCode Projects/Axcenity-Engine` | The engine checkout `sync_engine_docs` and `refresh_credits` read (never at request time) |

`DOCS_SNAPSHOT_DIR` is `documentation/content/`; its `images/` are served
at `/static/docs/images/` (a `STATICFILES_DIRS` prefix).

Every cookie is `SameSite=Lax`. Tailwind and DaisyUI build through
django-tailwind-cli with DaisyUI's official plugin bundle
(`TAILWIND_CLI_DAISY_UI_SOURCE = "plugin"`); see [FRONTEND.md](FRONTEND.md).
