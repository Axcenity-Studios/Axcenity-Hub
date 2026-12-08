# Testing

```sh
uv run pytest -m "not browser"   # the fast suite; green before every commit
uv run pytest -m browser         # browser tests against the live server
uv run pytest                    # everything
```

All tests live in `tests/` and share one `tests/conftest.py`. pytest-django
reads `DJANGO_SETTINGS_MODULE` from `pyproject.toml`; `--strict-markers`
is on, so an unregistered marker fails.

## Test files

| File | Covers |
|---|---|
| `test_theme.py` | The palette, the accent, light mode, the contrast of every real colour pair (ported from the Toolbox), and the content colours (Luau, node headers, pins) derived from the engine's values |
| `test_shell.py` | The marketing shell: nav, phone menu, footer, links (internal ones resolve, fragments exist), branding, fonts, hover gate, motion, versioned static |
| `test_home.py` | The Home: section order, copy as data (visible prose only), the rotating headline, reveal and reduced-motion fallbacks, pillars, the media manifest (files, derivatives at their real sizes, no upscaling on 2× screens, `<picture>` markup), the Luau sample and its token kinds, drawings, honesty, and that the nav, footer and Toolbox banner lead to the Toolbox itself at `/toolbox/` |
| `test_theme_switch.py` | The theme cookie (validation, attributes), pre-paint script, switch markup, `ThemeView` and CSRF |
| `test_network_guard.py` | The network guard and its single browser-test opening |
| `test_browser_server.py` | `browser`: the live server is reachable at its own address and nowhere else |
| `test_hero.py` | The hero's film without a browser: its files and size budget, the video markup (sources in order with their codecs, poster, never autoplay), caption, pause button and `home.js`'s playing rules, and `BackdropVideo`'s refusals |
| `test_canvas.py` | The canvas kit as written: only the loops and their helpers remain, the determinism rules (loops and drawing helpers), tokens only, the accent only on the scan line, preloaded fonts, fidelity to the editor's default dock, Properties, Console, Toolbox and Animation words and Dark theme |
| `test_media.py` | The media pipeline (`media.build` against a fake source in `tmp_path`: widths, formats, sizes, idempotence, size mismatch), the loops as written (registration, contract, playback rules), their markup and fallbacks, and their fidelity to the engine's words |
| `test_home_browser.py` | `browser`: the workflow and stat motifs play in view, reset once fully off screen and play again on return; rest drawn under reduced motion; sit beside their numerals and titles with no overflow from 360 to 1280 px |
| `test_media_browser.py` | `browser`: every pillar's and section's media at 360, 768, 1280, 1440 and 2560 px, dark and light, 1× and 2× (16:10, a file or canvas sharp for the pixel ratio, no sideways scroll), saved to `screenshots/media/` for review by eye; loops play only on screen and pause with their button; reduced motion shows the still; each loop is a pure function of time and wraps seamlessly; the wipe's capture is never upscaled |
| `test_download.py` | The download page: choosing the release (drafts, prereleases marked alpha, stable), GitHub's failures falling back to the cache then the plain link, the 304 and ETag, freshness and backoff, the request's headers, untrusted fields (digests, download URLs, names, sizes, malformed lists), builds by system for every real release, system detection, the page (the highlighted build, every file reachable, sizes and SHA-256s, commands, stale and unavailable states, `Vary`, escaping, copy as data), the icons (every system and kind drawn and animated, decorative motifs on the button, panels, cards and tips), the tip cards filling a panel's last row, the from-source steps against the docs snapshot, a newly published release replacing the old one, and the license agreement (every link gated, the dialog, agreeing, refusals, files outside the release, CSRF, the terms against the engine's README and LICENSE when checked out, the full LICENSE and NOTICE shown word for word with the link to Credits, and `legal.reflow`'s headings, sections, sub-items and dividers) |
| `test_integrations.py` | The Integrations page: superusers only (others 404), a fresh re-authentication (never a replayed POST), secrets encrypted and never rendered, saved keys win over the environment and removing them falls back, an unreadable secret and key rotation, each email preset, malformed input (hosts, ports, header injection), the mailer (environment fallback, From address, the provider's SMTP server faked), the test email |
| `test_hosting.py` | The VPS scripts without running them: the `hub.env` that `60-hub.sh` writes names only variables the Hub reads (and quotes values with spaces), every template placeholder is one `lib.sh` fills in, every script is executable, strict and root-only, and nginx serves the collected static files and public uploads but never private ones |
| `test_servers.py` | Game servers against a faked panel (`responses`): another member's server a 404 on every URL with the Client API never called, identifiers checked first, a server moved away out of reach at once (TDD); one panel user made per member, adopted by email but never an administrator, usernames the panel accepts, kept in step, re-linked when deleted (TDD); every panel failure a notice with no key (TDD); the list and a server's page (address alias, uptime, usage, never the environment), meters, the rail, power, commands (refusals, a stopped server, JSON), the console token (never cached), each API's key, and the Integrations page's panel settings (precedence, encryption, prefixes, superusers only) |
| `test_mail.py` | The development mailer: a long link printed whole (no quoted-printable `=` breaks), the body decoded, headers, links listed once, OSC 8 hyperlinks only on a terminal |
| `test_credits.py` | Credits: licence spellings, authors without emails, the crate list from Cargo metadata against Cargo.lock (vendored, unbuilt, refusals), the Hub's packages by group with classifier and PyPI fills, `refresh` and the command against a fake engine repository (HEAD only, nothing written in it, idempotent, refusing uncommitted changes), `refresh(if_stale=True)` writing nothing for a commit that changes no credit, `bring_up_to_date` (refresh, report, refusals never raised), every package in uv.lock and every crate in the engine's Cargo.lock credited, and the page (every crate, package and font, licence groups, the NOTICE word for word with its dividers, the footer link, no subprocess) |
| `test_credits_browser.py` | `browser`: `/credits/` at 360 and 1280 px, dark and light, with no sideways scroll, a licence group opening, and the NOTICE's dividers drawn; screenshots in `screenshots/credits/` |
| `test_documentation.py` | The docs: link rewriting and its refusals, SUMMARY.md's tree, `sync` against a fake engine repository in `tmp_path` (atomicity, refusals, idempotence, determinism) and `tree_hash` against git on sha1 and sha256 repos, Luau highlighting on the editor's own test cases, rendering as a security boundary, heading ids, front matter, the committed snapshot (build check, tree hash, its commit in the engine when checked out, diagrams), every page's title and description, a walk of every link, anchor and image, the layout's markup, badges, provenance, routing, the site's docs links and the command |
| `test_documentation_api.py` | The API reference: parsing each page shape and its refusals, type names and linked signatures, every API page's member table and anchors, type links on every page, the class layout (lead, tables, inherited group, rail), the API home without JavaScript, search ranking and query handling, the fixed queries' first results, pagination, messages, escaping, the form, the index |
| `test_documentation_browser.py` | `browser`: the longest class page at 375 px has no sideways scroll (its summary tables and inherited group included), its sidebar is a closed disclosure, and the copy button copies a block's exact text; the API home's filter narrows its lists |
| `test_hero_browser.py` | `browser` (Playwright): the film plays its AV1 source with no console errors; the button pauses and plays it; reduced motion shows the poster, followed live; off-screen and hidden-tab pausing; it covers the hero at 360 to 2560 px with its caption above its button |
| `test_accounts.py` | Accounts: the contribution gate (TDD), case-insensitive uniqueness (TDD) and the index migration's duplicate check, the verification policy end to end through allauth's real signup, confirm and login views (`tests/gate_urls.py` adds a stand-in contribution view), registration rules, the admin's forms, the profile, the email and verify pages, the app shell, Account settings' rail item, tabs and header states, and entrance markup |
| `test_accounts_photos.py` | Profile photos: stored as the Hub's own 256 px WebP and shown, the initial without one, no metadata kept, refused for size, type, format and dimensions, a truncated image a form error, old files deleted on replace, remove and member deletion, `/media/` served under `DEBUG` only |
| `test_accounts_security.py` | Sessions and cookies (rotation, idle and absolute limits, server-side sign-out), CSRF on every URL (HTMX header too) and no `csrf_exempt`, password-reset tokens, rate limits on the dev and production caches and the database backstop, enumeration and hash counts, every members-only URL refusing an anonymous visitor, the honeypots, Turnstile (mocked siteverify, fail closed, never the only check) |
| `test_accounts_mfa.py` | Two-factor: enrolling (real TOTP codes from the secret), recovery codes once each, the code step that can't be skipped, rate limits on codes (cache and database), re-authentication before turning it off, session rotation |
| `test_accounts_github.py` | GitHub linking: tokens encrypted at rest and deleted on unlink (TDD), a 401 marking the link for reconnection (TDD), `check_link`'s other replies, refresh and rotation, key rotation, OAuth state (missing, unknown, another session's, reused), one account each way, linking only, the page's states, unlinking after re-authentication, no token in logs, sessions or the admin |
| `test_settings_production.py` | Production settings in a subprocess: `check --deploy --fail-level WARNING`, every security value, proxy and Redis options, refusal to start without a real secret key and hosts, or with a GitHub app but no (or a malformed) token key; `.env.example` lists every variable settings reads, with no values, and `.env` is git-ignored; development's security headers |
| `test_api.py` | The REST API: the API shows a member exactly the projects the web app does, invitations not counting (TDD); a token works only as the key shown once, hashed, and stops when revoked (TDD); 401s on every endpoint, the Toolbox's included (no token, wrong key, a browser session, another scheme), inactive and deleted members, read-only (405), throttles (refusals per address, wrong keys included; per member across tokens), pages of 20 up to 100 in a stable order, each reply's exact fields (no webhook id or secret, ETag, linker or email), the team without invitations, the ten-token limit (fourteen at once), `last_used` once a minute, `no-store`, the fresh check (signing in doesn't count, one per token, stale ones, two-factor needs the app), names, escaping, revoking (owner only, CSRF), rotating (the old key refused at once, the same row, its own fresh check, owner only, CSRF, `last_used` cleared), the warning before "I've copied it", the admin |
| `test_projects.py` | Projects: the five-project limit (TDD; one at a time and eight concurrent creations), the lock, names unique in any case (form, model and database), addresses, owners only (404 for others on every URL), the verification gate, CSRF on every project POST, the app shell, escaping |
| `test_projects_github.py` | Repositories: permission resolved before every action with its 60 s window (TDD), linking needs admin, owner/name parsing, one project per repository, no GitHub or a needs-reconnect link, every GitHub failure (401, 403, 404, 5xx, timeouts, malformed replies), expiring tokens, rate limits and backoff per member, the hourly budget, ETags and 304s, refreshing and a replaced repository, unlinking without GitHub, the pages and their notices, the webhook page, no token in logs |
| `test_errors.py` | The error pages: every status's words and handlers, the 404 for unknown addresses and others' projects (nothing echoed), the CSRF page (Django's reason under DEBUG only), a host the Hub doesn't serve (400), an empty 405 keeping `Allow`, the 500 and 429 with no database queries and the theme cookie, allauth's 429, the 403, the DEBUG-only preview, tokens only |
| `test_errors_browser.py` | `browser`: the 404, CSRF and 500 pages at 360 and 1280 px, dark and light, with no sideways scroll; screenshots in `screenshots/errors/` |
| `test_projects_setup.py` | The setup checklist: each step's state from the records (one current at a time, attention, off without webhooks and never complete then, the operator's hint in development only), the payload URL on `HUB_PUBLIC_URL`, the page at each stage, a real ping completing it, the webhook values with copy buttons and the local warning, the cards' progress, each step's help (every step and every webhook response, open by itself only on a first repository), the guide's URL gone and "guide" a usable name |
| `test_projects_browser.py` | `browser`: the empty list, each setup stage, the webhook values (the copy button copies), connected (the help open where it should be, the responses table fitting), the cards, the team pages (the invite field's suggestions by keyboard and pointer, chosen members as chips (removed and re-added) and two invited at once, role controls level with their buttons, an Owner inviting, the invitations panel and accepting, a Viewer's page), at 360 and 1280 px, dark and light: no sideways scroll, nothing spilling past its panel; screenshots in `screenshots/projects/` |
| `test_projects_teams.py` | Teams: the role matrix through the pages (TDD), a project always keeping an Owner (TDD; stepping down, removing, leaving, deleting the account, two Owners at once), invitations (invitee only, cancelling, refusals), the ownership limit on accepting and promotion (concurrent acceptances), re-checks inside the transaction, database constraints, the pages per role, the admin, CSRF, the migration both ways, finding members to invite (matching, states, Owners only, never emails, never cached), inviting several at once (partial refusals named, whole-batch refusals, parsing), the `seed_team_demo` command |
| `test_projects_public.py` | Public projects: who sees a project's page (TDD: the team any time, others only while public, visitors to sign in, never the members-only parts or a GitHub call); the repository only while public; visibility (Owners only, private by default, creating public); `explore` reserved; reviews (TDD: one each, never the team, public only, restricted and unverified refused), validation and constraints, five a day, moderated reviews and the average, deleting; the pages, errors, escaping, CSRF; reporting and moderating reviews; the directory (public only, search, sorts, hidden reviews uncounted, pages and hostile parameters, HTMX, public repository tag, the rail); bug reports and feedback from outside the team |
| `test_projects_public_browser.py` | `browser`: a visitor opens the directory and a public page; a member outside the team posts a review, then sends a bug report with a photo whose thumbnail loads; at 360 and 1280 px, dark and light, no sideways scroll; screenshots in `screenshots/public/` |
| `test_projects_webhooks.py` | Webhooks: only the link's valid signature, replays refused per link (TDD), GitHub's published test vector, per-link secrets never stored, 404s, 405, events (ping, rename, push, deleted, other repositories and kinds), malformed and oversized deliveries, escaping |
| `test_accounts_browser.py` | `browser`: a member signs in through the form; the app shell's rail, account menu and every Account settings tab at 360 and 1280 px, dark and light, centred, with no sideways scroll; a photo uploaded through the form and shown; sign-out returns Home; Connected accounts with a link needing reconnection fits the same widths; API tokens: the tab, making one through the real re-authentication page, its key shown once from the left edge with a copy button and the warning, the list after (each row's text and buttons on one centre line), rotating through the warning and re-authentication |
| `test_forums.py` | Forums: reading (public, newest first, escaping), publishing and validation (blank, whitespace, lengths), the verification gate (create and edit; deleting your own never), only the author edits or deletes (another member, an admin and a visitor each get a 404, as for a missing post; with and without HTMX), the services' own checks, editing and deleting as full pages and in place (partials, `autofocus`, `aria-invalid`, the live region out of band, `Vary`, `HX-Redirect`), CSRF on every forum POST with and without `HX-Request`, the app shell and htmx, the nav, the admin |
| `test_forums_comments.py` | Comments, ratings and limits: the comment limit's window (TDD), hidden and removed content invisible to all but staff in every list, count and page, every way to act on it a 404 (TDD), the post limit, simultaneous posts and comments held to the limit (threads), `wait_words`, commenting (full page and in place: focus, the live region, errors, the limit in the form), deleting a comment (only its author; others 404; confirm, Keep it), a deleted post's comments, one rating per member (changeable, clearable, database constraints), scores out of range (`"٣"` too), authors can't rate, the average to one decimal, the verification gate on commenting, rating and reporting, CSRF, the admin |
| `test_reports.py` | Reports: reporting a post or comment, once each (the page, the service, the database's conditional constraint, simultaneous duplicates), validation, your own content and unknown kinds a 404, sign-in, the Report and Reported links, reports going with their target and staying without their reporter, `reported_ids`, escaping, the admin |
| `test_forums_browser.py` | `browser`: the author edits (an error, Save, Cancel) and deletes (Keep it, confirm) by keyboard, in place, no reload, focus following each swap; another member rates, clears, comments (an error), deletes their comment (Keep it, confirm) and reports a comment; a deleted post takes its comments with it; every action without JavaScript; the post, report, list and new-post pages at 360 and 1280 px, dark and light; screenshots in `screenshots/forums/` |
| `test_forums_list.py` | The forum list: invalid and hostile query parameters falling back safely (TDD: bad pages, unknown sorts and filter values, repeated and unknown parameters, over-long, NUL and markup searches, nothing copied into links), search (every word, title or post, any case), each filter and sort, ties ordered by pk across pages, page boundaries, the pager's links, one URL per state, hidden posts never found or counted, two queries however many posts, the HTMX part (`HX-Push-Url`, `Vary`, the live region, focus after the pager only, history restores), the form without JavaScript, `Listing`'s refusals, `clean_page` and `clean_search`, the `seed_forum_demo` command |
| `test_showcases_images.py` | Showcase images (TDD): every refusal by type (judged by the bytes), size and dimensions with its code and message, the edges that pass, the upload rewound |
| `test_showcases.py` | Showcases: publishing (the page, validation, tags, escaping), the stored images (WebP, scaled down never up, upright, no metadata, transparency, a truncated file a form error), slugs, the one-a-day limit (window, hidden ones counting, the page's notice, simultaneous attempts, no files written when refused), the verification gate, only the author editing or deleting (everyone else a 404), a new image replacing the old files, deleting and account deletion taking the files, likes (once, own, in place, the database's rule), moderation states, reporting, CSRF, the admin, the rail and footer |
| `test_showcases_list.py` | The showcase list: the tag filter (narrowing, links, what's offered, unknown, other-case, repeated and hidden tags never narrowing or echoed), search, the published filter, each sort, 24 a page and its boundaries, the pager keeping the tag, four queries however many, the HTMX part, the plain form, the empty state, `OpenFilter`, the `seed_showcase_demo` command |
| `test_showcases_browser.py` | `browser`: the grid and a showcase's page at 360 and 1280 px, dark and light, a tag chosen in place, a card's tag link, liking by keyboard in place, publishing with a real file; screenshots in `screenshots/showcases/` |
| `test_guides_markdown.py` | A guide's Markdown (TDD): raw HTML, images and unsafe links never reach the page (every tag and attribute against an allowlist; `javascript:` in every disguise, `data:`, `//host`, `/\host`, relative and `#` links, titles, reference links, autolinks; refused words still readable; `rel` on external links); headings a level down, Luau highlighted and other code plain, tables, strikethrough, images as words |
| `test_guides.py` | Guides: who may write what (TDD: only holders of `guides.publish_official` mark one official, writing or editing, staff alone not enough, a forged field ignored, an edit without it a community guide; only the author edits or deletes, everyone else a 404, through the pages and the services; three a day, hidden and removed counting, a rolling 24 hours, the page's notice); the page (badges, the body, one `h1`), writing, validation, escaping, the gate, slugs, editing, deleting, CSRF, HTMX redirects; hidden and removed ones staff's only; reporting, the queue, the review page, hiding and restoring; the admin; the rail and footer |
| `test_guides_list.py` | The guide list: each sort (title whatever the case), search over titles, summaries and bodies, the kind and topic filters, hostile parameters falling back and never echoed, hidden guides never found or counted, 20 a page with the filters kept, a fixed number of queries, the HTMX part, the plain form, the empty state, the `seed_guide_demo` command |
| `test_guides_browser.py` | `browser`: the list and an official guide's page at 360 and 1280 px, dark and light (no sideways scroll; a long Luau line and a wide table scroll in their boxes), a topic chosen in place, writing a community and an official guide through the form (a `<script>` stays text), the list without JavaScript; screenshots in `screenshots/guides/` |
| `test_reports_bugs.py` | Bug reports: the permitted-transition table, every pair (TDD), the access matrix through every page and action for the submitter, Owner, Maintainer, admin, another Viewer, an outsider and a visitor, project and engine reports (TDD), a submitter who left, a role dropping; sending (engine, project, `?about=`, only your projects), required and invalid fields per kind, versions, trimming and escaping; the daily limit (the sixth refused, the window, both kinds, per member, the page's notice); the verification gate; assigning (who may be, engine admins, records once, hostile values, unassigned on losing the role, removal and leaving); the timeline, comments; the page per role, a final status, refused statuses' messages; deleted members and projects; 404s, POST only, CSRF; the project page's links, the rail, the admin, `seed_report_demo` |
| `test_reports_bugs_list.py` | The reports list: only what each member may see, About offering only what they see (unknown values never narrowing or echoed), status, kind and assigned filters, search, each order and ties, 20 a page, hostile parameters, the HTMX part, unique ids, empty and no-match states, a fixed number of queries |
| `test_reports_photos.py` | Report photos: who sees them, every photo URL through the access matrix (TDD); refusals judged by the bytes, the edges, each refused file named, nothing written when a post is refused or fails (TDD); stored WebPs upright with no metadata, scaled down never up, transparency, private storage only; four at a time and 24 a report; the forms, the pages and alt text, comments, CSRF; files deleted with their report or project |
| `test_reports_browser.py` | `browser`: an Owner filters the list in place, confirms, assigns and comments; the form's errors; at 360 and 1280 px, dark and light, no sideways scroll; screenshots in `screenshots/reports/` |
| `test_moderation.py` | Moderation: the append-only log, every action recorded with its actor, target, reason and time (TDD); who moderates; every moderation URL (sign in, 404 for members and staff without the permission, CSRF, methods); hiding, removing, restoring, dismissing and their refusals; the action tiles, acting and warning in one submit (together or not at all) and its errors, the reason menu; reasons; warnings; durations, replacing and lifting restrictions; the queue (waiting until any action, back on a new report, counts, reasons, a fixed number of queries, pages); the review, member and log pages (errors re-rendered, search, filters, HTMX, links to what still exists); escaping; the member's standing and the shell's banner; the rail; Moderate links; the admin; `seed_moderation_demo` |
| `test_moderation_restrictions.py` | Restrictions: every create action (post, comment, rate, showcase, like, guide, project, bug report, content report) refused through its service and page while restricted, allowed once lifted or run out (TDD); the create pages and their message, HTMX, verifying first, a restriction that begins mid-request, what a restricted member may still do, editing, inviting and commenting on reports, the message's wording |
| `test_moderation_automatic.py` | The automatic rules (TDD): mass reporting, content hidden after three reporters and kept on the queue, repeat offenders; how automatic actions show in the log, queue and standing; lifting one; deleted reporters and feedback not counting |
| `test_notifications.py` | Notifications: a report received, each decision told to each reporter (and a final one after a hide), never warnings or restrictions, automatic hides, deleted reporters skipped, the bell's count, the list (newest first, New, Mark all as read, 20 a page, empty), privacy, members only, CSRF, escaping |
| `test_moderation_browser.py` | `browser`: a moderator reviews the queue, sees a form's errors, picks a tile and ticks Also warn the author (its menu appears), hides and warns at once, and restricts the author; the author lands on their standing with the banner; a reporter follows the bell to the outcome and marks it read; at 360 and 1280 px, dark and light; screenshots in `screenshots/moderation/` |
| `test_forums_list_browser.py` | `browser`: typing searches in place with focus kept, sort and filters, "No posts match", Back restoring the list and its controls, the pager by keyboard (focus on the heading, in view), Clear, a copied address, and the form and pager with JavaScript off; at 360 and 1280 px, dark and light; screenshots in `screenshots/forums/list-*.png` |
| `test_forums_attachments.py` | Photos and text files on posts: what's kept (the Hub's WebPs with no metadata, text as sent under a random name, all in private storage), every refusal by the bytes and the name with nothing written, cleaned names, four at most writing and editing (remove, then add; another post's ignored), the in-place edit's multipart form, a refused post writing no files, the plain-text download's headers, WebP photos, hidden posts' files staff's only and ids never crossing posts, files leaving with their post and account, the gate and CSRF, the moderator's view |
| `test_forums_attachments_browser.py` | `browser`: posting with a photo and a Luau script through the form (the thumbnail drawn, the preview highlighted), then editing in place to add a Markdown file and remove the photo with no reload, at 360 and 1280 px; screenshots in `screenshots/forums/attachments-*.png` |
| `test_hub_chrome.py` | The Toolbox's chrome on the Hub's pages: the scroll ruler and faint mark on the marketing pages, the docs and the app shell (every entry's target present; Home's sections, a docs page's `h2`s; when each shows), the app shell's collapsible sidebar (toggle, pre-paint state, tooltips, the watermark), the Toolbox's sidebar without an Account row |
| `test_hub_chrome_browser.py` | `browser`: the sidebar collapsing to its strip and back (tooltips, no row past the strip, the choice kept across pages and shared with the Toolbox) in dark and light; a phone's strip; the ruler following the window on the app shell (1440 px) and on Home (1600 px), jumping to a section, absent at 1440 px on Home; screenshots in `screenshots/chrome/` |
| `test_toolbox_import.py` | The Toolbox import against fake Toolbox databases (`toolbox_db.py`, below): accounts (merging only on an email verified on both sides, hashes carried, every collision reported and blocking, exact `--rename`/`--skip`, demo members and staff rights never coming across); the dry run's counts for all 11 tables, integrity and ownership checks, each mismatch named, nothing written and the source unchanged; every field carried; matched and renewed rows; tokens (hashed, still signing in to `/api/v1/`, the key nowhere: database, report, output, logs); atomic failures and retries; rollback (exact, and refused whole with nothing changed); the command; a dry run of the real Toolbox file when it's checked out |
| `toolbox_db.py` | Not tests: `ToolboxDB(path)` builds a standalone Toolbox database (the models' tables plus DRF's `authtoken_token`) and inserts rows by plain SQL, foreign keys unchecked |
| `test_accounts_email_required.py` | Signing in by username or email (one rate-limit key per account, one hash per failed sign-in either way, the admin's form), and the email gate for imported accounts: every page, HTMX, what stays open (sign-out, confirmation, files, the API by token), anonymous visitors and other members, confirmation lifting it (and a bad link not), adding an address (stored, replaced, taken without saying so, rate-limited, CSRF) |
| `toolbox/` | The Toolbox's suite, ported with its apps ([architecture/toolbox.md](architecture/toolbox.md)): providers (`test_provider_regression.py` pins `search()` and `get_details()`; records, fetches, failures), Discover and its drawer and licenses, the library (page, filters, drawer, saving, status history, related, community rating, tags), downloads and settings, packs (builder, layout, copy, suggestions, public pages, share links, downloads, the export against the standalone Toolbox's golden manifest), the gallery and orbit hero, attribution, access control, the shell, motion, the scroll ruler, sound playback, the theme switch, `toolbox.css`'s colours (`test_theme.py`), the demo seed (offline, idempotent, development only, regular verified members), `test_pack_publishing.py`: publishing a pack needs a verified, unrestricted member; and the API (`member_api` and `api_client_for` sign in by token): `test_api_library.py` (ownership: another member's id is the same 404 as a missing one for every method, read off the queryset; create, update, delete, validation, the list matching the library page, 401s including a browser session) and `test_api_packs.py` (a token for every pack URL, visibility, the list, items, read-only, and the export equal to the website download for public, private and unlisted packs, from one function); `test_status_history.py`'s API half (`via="api"`, no duplicate for the same status, reasons kept, another member's history untouched) |

Add a row when you create a file. `tests/rails.py` (not a test module) reads the app shell's sidebar for any test: `rail_labels(html)`, `rail_current(html)`. `tests/toolbox/conftest.py` adds the Toolbox's fixtures
(`member` and `make_member`: Hub members with a verified email; `member_client`,
`member_api` and `api_client_for` (by API token),
`password`, `make_asset`, and `mocked_responses`, which fails a test whose registered
URL goes unused); the autouse fixtures below cover it too.

## Fixtures every test gets (autouse)

- **`_clear_cache`:** clears Django's cache before and after each test.
- **`network_guard`:** replaces `socket.getaddrinfo`, `gethostbyname`,
  `gethostbyname_ex`, `socket.socket.connect` and `connect_ex`. Any
  outbound connection raises `NetworkBlockedError`, a `RuntimeError` (not
  an `OSError`), so no client code can swallow it, and the test fails.
  There's no opt-out marker, and none may be added.
- **`_fast_password_hashing`:** MD5 hashing in tests, for speed only.

**Before collection**, `conftest.py` brings `marketing/legal/` up to date when it's stale
and says so in the run's header (hidden under `-q`):
[frontend/credits.md](frontend/credits.md#automatic-refresh).

## The test database

A SQLite **file** per test process (`DATABASES["default"]["TEST"]["NAME"]`, in the system
temp folder, removed after the run), not SQLite's shared in-memory database: that one fails
a waiting writer at once ("database table is locked") instead of queueing it, so it can't
show `accounts.limits.lock_member` working. A concurrency test uses
`django_db(transaction=True)`, one thread per attempt released together by a
`threading.Barrier`, and closes each thread's connection (`create_at_once` in
`test_projects.py`, `at_once` in `test_forums_comments.py`).

## Browser tests: the one opening

Browser tests (marked `browser`) use the **`browser_server`** fixture
instead of `live_server`:

- It fails any test not marked `browser`.
- It opens the guard for **exactly** the live server's `127.0.0.1:<port>`.
  `pyproject.toml`'s addopts bind the live server to that IP literal
  (`--liveserver=127.0.0.1`).
- Everything else stays blocked: `localhost` by name, other ports, and the
  internet. `NetworkGuard.allow()` refuses hostnames, non-loopback IPs and
  invalid ports.
- Every `browser` test is marked `django_db(transaction=True)` at
  collection (`pytest_collection_modifyitems`), so pytest-django sets up
  the **test** database for it. (Asked for lazily from inside the fixture,
  it came too late: a browser test run alone reached `db.sqlite3`.)
  `browser_server` also fails the test if the connection is ever the
  development database, and `test_browser_server.py` pins that.

### Playwright

- Install Chromium once: `uv run playwright install chromium`.
- Build the stylesheet first (`uv run python manage.py tailwind build`);
  the browser tests fail with that instruction if it's missing or older
  than `styles/source.css`.
- `open_home` (in `conftest.py`) opens Home (or `path=`, such as
  `"/download/"`) in a fresh context whose
  requests to anything but the live server are **aborted**, and collects
  console errors. Its init script counts `requestAnimationFrame` calls
  (`window.__frames`); `scheme="light"` or `"dark"` sets the theme cookie
  first. `CONTROL_VISIBILITY` lets a test hide and show the tab.
- Show a loop's moment with its `loop-seek` event (see
  [frontend/media.md](frontend/media.md)), and compare canvases inside
  the page (`test_media_browser.py`'s `snapshot` and `changed_share`)
  rather than shipping pixels to Python.
- The module sets `DJANGO_ALLOW_ASYNC_UNSAFE`: Playwright's sync API runs
  an event loop, and the live server's database teardown is synchronous.
- Seek the way the scrubber does (set the range, fire `input` then
  `change`). Wait on the figure's `data-state`, `data-motion`, `data-size`
  and `data-ready` rather than sleeping. Two `emulate_media` switches
  within one frame cancel out: wait for each to land.

## Git in tests

`test_documentation.py` builds throwaway engine repositories in
`tmp_path` with `git` itself, isolated from the machine's config
(`GIT_CONFIG_GLOBAL=/dev/null`, no system config, a fixed identity and
date, no signing). That's local only, so the network guard is unaffected.

## Mocking

External HTTP is mocked with `responses` (`@responses.activate`). Never
call a live API: the guard fails the test, and its error is a
`RuntimeError`, so the clients' failure handling (which catches
`requests` exceptions) can't swallow it
(`test_an_unmocked_request_fails_the_test_instead_of_being_swallowed`).

- GitHub replies are built from real payloads trimmed to the fields the
  Hub reads, in `tests/fixtures/github/` (`releases.json`: the engine's
  release list, with the ETag GitHub sent noted in `test_download.py`;
  `user.json`: `/user` for GitHub's public example account; `repository.json`: GitHub's
  documented example repository, which `repo_reply(role)` gives `permissions` for).
- Repository calls take `now=`, like the releases: step past the 60 s permission window or a
  backoff instead of sleeping. `github.forget_permission` drops a member's stored check.
- Webhook deliveries: sign the exact bytes with `webhooks.signature(webhooks.secret_for(link.hook_id), body)`.
- GitHub linking never drives real OAuth: make `SocialAccount` rows
  directly, or mock the token endpoint and `/user` around allauth's real
  callback ([architecture/github-linking.md](architecture/github-linking.md#tests)).
- Pass `now=` to `releases.current_release` to step through freshness and
  backoff instead of sleeping; the autouse cache clear resets both.
- Simulate failures with `responses`' `status=`, `headers=` (`Retry-After`,
  `X-RateLimit-*`) and `body=requests.Timeout(…)`.

## Access and CSRF tests

- CSRF: use `Client(enforce_csrf_checks=True)` and check that a POST
  without a token gets **403** and changes nothing (see
  `test_the_switch_requires_a_csrf_token`).
- Untrusted input: test the hostile values too (wrong case, unknown
  values, markup), and check that they're refused or ignored and never
  echoed.
- Members-only access: `test_every_members_only_url_sends_an_anonymous_visitor_to_sign_in`
  walks every URL; a new public page must be added to its `PUBLIC` set.
  Object URLs (later phases) must give a 404, never a 403.
- CSRF everywhere: `test_every_post_without_a_csrf_token_is_refused_htmx_included`
  posts to every URL without arguments without a token, signed out and in; URLs with a slug
  get their own walk (`test_every_project_post_without_a_csrf_token_is_refused`). The only
  exempt views are the webhook and the API's (`test_only_the_repository_webhook_is_csrf_exempt`);
  API URLs answer 401 in both walks, since they take a token and no cookies.
- Moderation states: set a row's `state` with `.update(state=…)` when the test isn't about
  moderating (`moderation.services.act_on_content` sets it and records the action), and check each viewer: a visitor, another member, the author and staff.
- Windowed limits: pass `now=` to the services and backdate rows with `.update(created=…)`
  instead of sleeping.
- Lists (`config.listing`): send the raw query string (`client.get(url + "?" + query)`), so
  repeated and malformed parameters arrive as written; use `Client(raise_request_exception=False)`
  when a crash should be a failed assertion; count queries with `CaptureQueriesContext` at two
  sizes; give `Selection.apply` a `now=` for the windowed filters.
- Contribution views: test the gate with an unverified member (see
  `tests/gate_urls.py` and `make_member(verified=False)` in `test_accounts.py`).

## Accounts in tests

- Make members with `User.objects.create_user` plus a verified (or not)
  `EmailAddress`; sign in through `reverse("account_login")` with the
  email when the flow matters, `client.force_login` otherwise.
- Email goes to locmem (`django.core.mail.outbox`). allauth's per-address
  verification cooldown lives in the cache: `cache.clear()` stands for
  minutes passing.
- allauth announces new authenticators `on_commit`: a test that needs that
  signal uses `django_db(transaction=True)`.
- Turnstile: set Cloudflare's test keys in `settings`, and mock
  `turnstile.SITEVERIFY_URL` with `responses`.
- Rate limits: the `any_cache` fixture repeats a test on the database
  cache (production's); `tight_limits` shrinks `throttle.LIMITS` so the
  database backstop is reached with the cache cleared before each try.

## Before finishing a phase

`uv run pytest` is green, and `uv run ruff check .` and
`uv run ruff format --check .` are clean. Ruff skips Markdown files.
