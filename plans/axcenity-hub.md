# Plan: Axcenity Hub

> Source PRD: [prd/axcenity-hub.md](../prd/axcenity-hub.md). Story numbers below refer to its User Stories.
> Supporting notes: [prototypes/home-direction.md](../prototypes/home-direction.md) (chosen Home direction and fixes),
> [docs/research/external-services.md](../docs/research/external-services.md) (external services).
> Ticked boxes are done. Phases 1–6C are the first slice (public marketing site and documentation). Each phase lists its
> TDD behaviors (at most three, built test-first with the `tdd` skill); everything else in a phase is built and
> tested normally, with tests written alongside the code.

## Architectural decisions

Durable decisions that apply across all phases:

- **Tooling:** uv only (no pip, Node or npm). Tailwind + DaisyUI via django-tailwind-cli. pytest + pytest-django;
  browser smoke tests use pytest-playwright behind a `browser` marker. Ruff for lint and format.
- **Apps:** `config` (settings, root URLs). `marketing`: public signed-out pages (Home, Toolbox overview, Download).
  `documentation`: the engine docs and API reference (Phases 6B–6C). `accounts`: Profile, auth glue, GitHub linking. `projects`: Project, ProjectMembership, repository link, webhooks.
  `forums`: ForumPost, Comment, Rating. `showcases`: Showcase, Tag. `reports`: BugReport, Report.
  `moderation`: ModerationAction, warnings and restrictions. `api`: the DRF surface. Ported Toolbox apps keep their
  own names (`catalog`, `packs`, `providers`) in Phase 17.
- **URLs** (all named and app-namespaced): `/` `marketing:home`, `/toolbox/` `marketing:toolbox`, `/download/`
  `marketing:download`, `/docs/` `documentation:index`, `/docs/<path>/` `documentation:page` (the snapshot's file
  path, lower-cased, without `.md`: `/docs/learn/scripting/`, `/docs/api/classes/part/`), `/docs/search/`
  `documentation:search`, `/accounts/…` (allauth), `/projects/<slug>/…`, `/forums/…`, `/showcases/…`, `/reports/…`,
  `/moderation/…`, `/api/v1/…`. Projects and showcases use slugs; forum posts and reports use pks.
- **Models and relationships:** User (Django's) 1–1 Profile. User 1–N Project (owner). User N–N Project through
  ProjectMembership (role: Owner, Maintainer, Viewer). Showcase N–N Tag. ForumPost 1–N Comment; Rating per
  user per post (unique together). BugReport with a status field and an allowed-transition table. Report
  (feedback or abuse) generic over its target. ModerationAction records actor, target, action and reason, and is
  append-only.
- **Documentation source:** the engine repository's `documentation/` folder is the single source of truth. The Hub
  serves a committed snapshot of it (copied by `sync_engine_docs`, provenance in `SOURCE.json`), never edits the
  pages, and never fetches them at request time. Fixes to the docs' text are made in the engine and re-synced.
- **Auth:** django-allauth (accounts, GitHub social login, MFA). Members-only views use `LoginRequiredMixin`;
  anything the caller can't see returns **404, never 403**. Every write is CSRF protected, HTMX included.
- **Limits:** creation and posting limits are enforced as database count checks in model and service logic.
  Cache-backed throttles (allauth's) need a shared cache in production.
- **Secrets:** read from environment variables only, never stored in the database or admin.
- **Database:** SQLite in development and tests; PostgreSQL for production (pending confirmation that MySQL isn't
  a course requirement). Case-insensitive uniqueness is enforced explicitly.
- **Theme:** the ported axcenity tokens (dark and light), monochrome chrome, a single accent `#19A0FF` (darker on
  light) used only for the primary button, the reel's progress and scan line, and the badge dot. Easing
  `cubic-bezier(0.16, 1, 0.3, 1)`.
- **Shells:** a marketing shell (Phase 1) and an editor-style app shell (Phase 8).
- **Reel contract:** native ES modules, one per scene, each a pure `render(ctx, t, size)` with its own start and
  duration; play, pause and scrub only set the clock (this is the Remotion porting seam).
- **Media manifest:** every image or video on the site is declared in the marketing content module with its kind
  (`capture` or `illustrative`), provenance, source pixel dimensions and intended display dimensions.

---

## Phase 1: Skeleton, theme and marketing shell

**User stories**: 16, 17, 69

### What to build

A runnable Django project in the Toolbox's layout, with the axcenity theme foundation ported (tokens, fonts,
1px panels, buttons, focus, hover gate, motion primitives, reduced motion), the marketing shell (a sticky nav that's
transparent over the hero and solid on scroll; a theme switch for System, Light or Dark that's applied before first
paint; a four-column footer), and a bare Home page at `/`. Set up the test layout: the `tests/` folder, the autouse
network guard, the `browser` marker, and the ported theme tests. Start the layered docs that CLAUDE.md points to
(FRONTEND, ARCHITECTURE and TESTING indexes, plus a theme topic file). Sign in is hidden or marked coming soon, never
a dead link.

### TDD behaviors

None: setup and a port of the Toolbox's theme, whose tests already exist.

### Acceptance criteria

- [x] `uv sync` then `manage.py tailwind runserver` serves `/` with the marketing shell in dark and light
- [x] Theme choice persists and applies before first paint (no flash); System follows the OS
- [x] Only axcenity tokens exist (Tailwind and DaisyUI palettes off); the ported theme tests pass
- [x] The nav is transparent at the top and solid after scrolling; on phones it collapses with no horizontal scroll
- [x] `uv run pytest -m "not browser"` is green; any attempt to reach the network fails the test; Ruff is clean
- [x] Docs indexes and the theme topic file exist and match the code

---

## Phase 2: Home content

**User stories**: 2–8, 10–15, 29, 71

### What to build

All Home sections from the Cinematic direction, driven by a content module (copy, links, media manifest): the hero
copy with the version badge and CTAs; the rotating headline in a box sized to its longest phrase at each breakpoint;
sticky-scroll feature pillars (the media stage swaps per pillar on desktop; inline media on phones); the workflow strip
with outlined numerals; the stat band; the Toolbox banner; the coming-soon community row; the final CTA. Expo-out scroll
reveals. Under reduced motion, everything appears in its final state. Download links to the engine's GitHub Releases
list; Docs links to the engine's documentation. Media slots may hold Phase 5's final assets or provisional assets
already shaped like them; Phase 5 makes them final.

### TDD behaviors

None: copy and data; the link and media checks are tests in their own right, with no code to drive.

### Acceptance criteria

- [x] Every section renders from the content module; no copy is hard-coded in the template
- [x] The rotating headline never moves content below it at any breakpoint (switching between one-line and two-line phrases)
- [x] Sticky media swaps per pillar on desktop; inline media on phones; no horizontal scroll at 360 px
- [x] Reduced motion (OS setting) shows the final states with no reveal or rotation animation
- [x] Tests: `/` returns 200; every link in the content module resolves (internal URLs reverse; external URLs are well-formed); every referenced media file exists
- [x] Copy says alpha, Luau, free and open source, and Windows, macOS and Linux; nothing claims a feature the engine lacks

---

## Phase 3: Reel engine and Scene 1

**User stories**: 1, 19, 24–28, 30–32, 70, 72

### What to build

The reel's timeline and player around its first scene: the master clock with a ~18 s scene table and seek; expo-out
and spring helpers; HiDPI canvas setup (devicePixelRatio capped at 2) with resize handling; controls (play/pause,
scrubber with four scene ticks, Space and ←/→, fade on hover or focus, always visible on touch); autoplay only while
≥30% visible, pausing off screen and when the tab is hidden; reduced motion shows the lockup frame and a Play button;
a visually hidden text description and an aria-hidden canvas; compact mode below ~640 px. Scene 1 (0–4 s): kinetic
type, then Viewport, Explorer and Properties panels snapping into an undocked multi-monitor layout with springs,
styled from the editor's real theme and panel names. Scenes 2–4 are inert slots in the table. Add the Playwright
smoke tests.

**Split point (if this phase proves difficult):** 3A covers the timeline, controls, accessibility, reduced motion,
visibility pausing and smoke tests, with a trivial test scene. 3B covers Scene 1 and compact mode.

### TDD behaviors

None: the behaviors are visible only through the planned Playwright smoke tests, so writing them first gains little, and the PRD rules out JavaScript unit tests.

### Acceptance criteria

- [x] Scrubbing to any time renders that exact frame (pure function of time); play/pause/scrub never desync
- [x] Space toggles, ←/→ jump scene boundaries; controls are labelled buttons and a range input
- [x] Reduced motion: no autoplay, the lockup frame is shown, and Play starts it
- [x] Pauses off screen and in hidden tabs (no requestAnimationFrame work while paused)
- [ ] Crisp on DPR 2; holds ~60 fps on a mid-range laptop at 1440p; compact mode is readable at 360 px
- [x] Scene 1 palette, panel names and layout match the engine editor (checked against the editor theme source)
- [x] Browser tests (about 5): mounts with no console errors; play/pause toggles; arrow keys jump; reduced motion shows the lockup without autoplay; no horizontal scroll at phone width
- [x] `docs/frontend/reel.md` documents the scene contract, the timeline, compact mode and playback rules, and the FRONTEND index points to it

---

## Phase 4: Reel Scenes 2–6 and logo lockup

**User stories**: 18, 20–23

### What to build

Re-scoped on 2026-11-23 at the user's request: the back half of the reel held still, so it gains the Toolbox and
the Animation pane and runs about 26 s, moving throughout with short holds. Each scene starts exactly where the last
one ended. Scene 2 (4–8 s): the Toolbox opens from the Assets pane, searches textures for "rock", and a result is
dragged onto the Pad, which takes the texture while the Console reports the download. Scene 3 (8–12 s): the
Animation pane keys a Wave clip on the default humanoid's bones with Record on, then plays it back as the character
waves. Scene 4 (12–16 s): a wipe inside the viewport from graybox to lit PBR, using the real renderer capture as the
lit end and a grey room drawn over the capture's layout as the other (until a same-camera graybox capture exists),
with a scan line in the accent colour. Scene 5 (16–20 s): Raise / Lower brushes hills up from flat ground, then
Scatter paints foliage over them. Scene 6 (20–24 s): When touched → Spawn decal blocks (the engine's real block names)
wired by the pointer, with their real Luau translation (`part.Touched:Connect(function(otherPart) …
workspace:SpawnDecal(…))`) typing out below in the editor's real syntax colours. 24–26 s: the workspace gives way to
the Axcenity logo lockup. The loop's final frame flows into its first with no visible reset. Each scene has a compact
layout.

### TDD behaviors

None: the scenes are visual; Phase 3's smoke tests cover them.

### Acceptance criteria

- [x] The full loop plays about 26 s (six scenes and the outro) with no visible jump at the wrap point
- [x] Every scene keeps the workspace moving with only short holds, and starts exactly where the last one ended
- [x] Scene 4's lit end is the real capture and never upscales it past its source resolution
- [x] Toolbox and Animation pane labels, node styling, block names and Luau highlighting match the engine sources; the reel's text and description say Luau
- [x] Every scene is a pure function of time and passes the existing smoke tests; compact layouts are readable at 360 px
- [x] Scene modules follow the documented contract (start, duration, render) so a Remotion port is mechanical

---

## Phase 5: Feature media

**User stories**: 9, 10, 73

### What to build

Final media for every Home slot (and the shared media pipeline Phase 6 reuses). Renderer: the 2560×1440 ray-traced
capture from the engine showcase project. Editor: an animated recreation of the docking workspace built from the
editor's UI code. Blocks + Luau: an animated node-and-code recreation. Terrain: a finished, animated illustrative
recreation of sculpting and scattering. The existing terrain capture is excluded, by user decision, until one with
decent trees and textures exists. Each asset gets responsive derivatives (WebP or AVIF with a fallback, sized
for 1× and 2× of its display size) and an entry in the media manifest.

### TDD behaviors

None: the media is visual, and the manifest check is a check on data, not code to drive.

### Acceptance criteria

- [x] **No placeholder media anywhere:** no "capture pending" boxes, grey blocks, lorem, or test-reference images (the 480×270 engine references are never used)
- [x] Every media item's manifest entry records kind (`capture` or `illustrative`), provenance (scene or project, command and settings, or source code it recreates), source pixel dimensions and intended display dimensions per breakpoint
- [x] A test checks every manifest entry: the file exists, its real pixel size matches the recorded source size, and display size × 2 never exceeds the source size (no upscaling on 2× screens)
- [x] Real captures and illustrative recreations are distinguishable (a consistent caption or badge: "Engine capture" vs "Illustrative") and both look finished and on-brand
- [x] Media stays sharp and correctly framed at 360, 768, 1280, 1440 and 2560 px wide, in dark and light, on 1× and 2× screens (checked by screenshots taken in one parametrised browser test at those widths and reviewed by eye; these aren't pixel comparisons, and they don't count toward the ~5 reel smoke tests)
- [x] Images use `srcset`/`sizes` with intrinsic width and height (no layout shift); below-the-fold media lazy-loads; animated recreations pause off screen and respect reduced motion
- [x] Captions and alt text are accurate; nothing illustrative is labelled as an engine capture

---

## Phase 6: Toolbox page

**User stories**: 33–36

### What to build

`/toolbox/` in the marketing shell: a hero line, the three core features (Discover across ambientCG, Poly Haven and
Openverse; private library; engine-ready packs), two or three real screenshots captured by running the Toolbox
locally, a "run it locally" block with its uv commands, and a GitHub link. It uses the Toolbox's panel styling
inside for continuity. The screenshots go through Phase 5's media pipeline and rules.

### TDD behaviors

None: a content page that reuses Phase 5's media checks.

### Acceptance criteria

- [x] Toolbox appears in the main nav and the Home banner links to it
- [x] The screenshots are real captures of the running Toolbox with manifest entries; they meet every Phase 5 media criterion
- [x] The run-locally commands match the Toolbox README; the GitHub link resolves
- [x] Tests: 200, links resolve, media manifest checks pass

---

## Phase 6B: Documentation site

**User stories**: 6, 74–77, 79

### What to build

A `documentation` app serving the engine's guide at `/docs/` in the marketing shell, so the Hub no longer sends
readers to GitHub to learn the engine. Content comes from the engine repository's `documentation/` folder (its
GitBook source: `SUMMARY.md`, the Learn chapters, the reference pages, and seven diagrams). The engine repo is
read-only, so a `sync_engine_docs` management command copies that folder into a committed snapshot under
`documentation/content/` and records the engine commit and date in `documentation/content/SOURCE.json`. Pages are
rendered from the snapshot only: no request reads the engine repo or GitHub.

- **Rendering:** markdown-it-py (CommonMark plus tables, raw HTML off) with front-matter parsing for
  `description`, `icon`, `status` and `samples`. Fenced `luau` and `lua` blocks are highlighted server-side with
  Pygments in the editor's Luau syntax colours (the tokens Phase 4 adds for the reel, scoped to code blocks and
  covered by the theme tests). Every code block gets a copy button (small vanilla JS; the code reads fine without it).
- **Links:** relative `.md` links (with `../` and `#anchor`) are rewritten to Hub URLs, images to static paths,
  and external links are left as they are. A link to a page that isn't in the snapshot fails the build check.
- **Layout:** three columns on wide screens: a left sidebar built from `SUMMARY.md` (its sections as collapsible
  groups, the current page marked), the article at a readable measure (about 70ch), and an "On this page" rail
  from the h2 and h3 headings, each with a permalink anchor. Breadcrumbs above the title; previous and next links
  in `SUMMARY.md` order below it. Below 1024 px the sidebar becomes a disclosure at the top and the rail is
  hidden. Tables and code scroll inside their own box, never the page.
- **Page header:** the title, the front-matter description as the lede, a "Partly built" or "Experimental" badge
  from `status`, an "Alpha" notice consistent with the rest of the site, and a "View source on GitHub" link to the
  file at the snapshot's commit. `samples` show as "Try it in the editor" with each sample's name.
- **Landing (`/docs/`):** the engine docs' README as an intro, then one panel per `SUMMARY.md` section (Before
  you start, the four Learn groups, Architecture, Scripting, Systems, Assets and projects, Tools, API reference)
  listing its pages with their descriptions, styled like Home's panels.
- **Diagrams:** the seven engine diagrams (1200 px wide) are copied to static, entered in the media manifest as
  `illustrative` with the engine file as provenance, captioned from their alt text with a "Diagram" label, and
  shown no wider than their source size.
- **Site links:** the nav's Docs link, Home's "Read the docs" CTA, the footer's Docs and Getting started links
  point at `/docs/` pages. GitHub stays reachable from each page's "View source" link and the footer.

The API reference pages render through the same pipeline in this phase as plain pages; Phase 6C gives them
their dedicated layout and search.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Link rewriting: a relative `.md` link (sibling, `../` parent, with or without `#anchor`) becomes the right Hub
   URL; an image link becomes its static path; a link to a missing page is reported, not silently kept.
2. The navigation tree from `SUMMARY.md`: sections, nesting and order, with previous and next following that
   order; a page that `SUMMARY.md` doesn't list is reported as an orphan.
3. `sync_engine_docs` against a fake engine tree in `tmp_path`: it copies Markdown and images, writes
   `SOURCE.json` with the commit, never writes to the source tree, and a second run with no engine changes
   changes nothing.

### Acceptance criteria

- [x] Every page `SUMMARY.md` lists returns 200 at its `/docs/…` URL, with `<title>` "Page · Axcenity Docs" and the front-matter description as its meta description
- [x] Every internal link and image in the snapshot resolves (a test walks them all); no request reads the engine repo or the network
- [x] Sidebar, breadcrumbs, "On this page", heading anchors and previous/next work, and the docs layout needs no JavaScript (the copy button and the mobile disclosure are progressive)
- [x] Luau code is highlighted in the editor's syntax colours; the new colours pass the theme tests' contrast checks in dark and light
- [x] Status badges, the Alpha notice and the "View source on GitHub" link (at the snapshot commit) appear on every page; provenance (engine commit and date) is shown in the docs footer
- [x] The seven diagrams are in the media manifest as `illustrative`, captioned "Diagram", never upscaled
- [x] The nav, Home CTA and footer docs links point at `/docs/`; the shell's link tests still pass
- [x] One browser smoke test: a long API page at 375 px has no horizontal page scroll, and the copy button copies
- [x] `docs/frontend/documentation.md` explains the layout and how to re-sync; ARCHITECTURE lists the app, its URLs and the snapshot rule

---

## Phase 6C: API reference

**User stories**: 58 (documentation), 75, 78

### What to build

The generated API reference (`documentation/api/`: about 140 classes, 45 data types and services, the enums,
libraries and globals) as a browsable reference rather than long plain pages.

- **API home (`/docs/api/`):** Classes, Data types, Enums, Libraries and Globals as tabs or panels, each a
  server-rendered list of names with their one-line descriptions, plus a filter box that narrows the list as you
  type (vanilla JS; without JavaScript the full list shows).
- **Class and type pages:** the page parsed into its members: the constructor signature, then a summary table of
  Properties, Events and Methods (name, type or signature, first sentence) linking to each member's anchor.
  "Inherits from Instance" links to Instance, with the inherited members in a collapsed group. Signatures render
  as code with type names linked to their own pages. The right rail lists members by kind.
- **Enums:** one anchor per enum, its items as a compact chip list; `Enum.Material` links straight to its anchor.
- **Search (`/docs/search/?q=`):** a GET form in the docs header searching page titles, descriptions, headings
  and API member names over an in-memory index built from the snapshot. Exact name matches rank first ("Part"
  finds Part before MeshPart), then titles, headings, members and descriptions. Results show the page, the
  matched member or heading and a snippet, 20 per page with Django's paginator. Empty, too-long or
  whitespace-only queries show the search page with a message, never an error.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Parsing an API page into a class with its signature and its members grouped by kind (property, event, method),
   each with its anchor, and the inheritance link.
2. Search ranking and query handling: exact name, then title, heading, member, description; the query is trimmed and
   length-limited, and an empty query returns no results without error.

### Acceptance criteria

- [x] Every class, type, enum, library and global listed in `SUMMARY.md` has a page with its member table, and every member anchor resolves
- [x] Type names in signatures link to their pages wherever such a page exists
- [x] The API home lists every entry with JavaScript off; the filter narrows it with JavaScript on
- [x] Search returns the expected first result for a fixed set of queries (`Part`, `Touched`, `TweenService`, `Enum.Material`, `task.wait`), paginates, and handles empty and over-long queries
- [x] No horizontal page scroll at 375 px on the longest class page (covered by Phase 6B's smoke test pointed at it)
- [x] `docs/frontend/documentation.md` covers the API layout and search

---

## Phase 7: Download page

**User stories**: 37–40

### What to build

`/download/` backed by the GitHub REST releases-list endpoint for the engine repository. It picks the newest
non-draft release (prereleases included, marked alpha), groups assets by OS, highlights the visitor's platform, and
shows version, date, sizes and GitHub's per-asset SHA-256 digests. Uses ETag conditional requests and about an hour
of caching. When GitHub fails it falls back to cached data, then to a plain link to GitHub Releases. Home's
Download CTA switches to this page.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Release selection picks the newest non-draft release, includes prereleases and marks them alpha.
2. Failures fall back in order: a 5xx, timeout, 403 or 429 serves cached data, then the plain GitHub link, and never an error page.
3. A 304 reply to a request that sent the stored ETag reuses the cached data.

### Acceptance criteria

- [x] Tests use `responses` fixtures trimmed from a real release payload: OS grouping, newest non-draft selection, alpha marking, digest display
- [x] A 304 response reuses the cache; a 5xx, timeout, or 403/429 rate limit serves cached data or the GitHub link, never an error page
- [x] OS detection highlights the right build and every build stays reachable
- [x] No test reaches the network

---

## Phase 8: Accounts, security and two-factor sign-in

**User stories**: 41–43, 45

### What to build

django-allauth registration, login, logout and password reset, plus a Profile, introducing the editor-style app
shell for signed-in pages. Harden it from the start: session and cookie settings; CSRF everywhere; password-reset
token behaviour; an email verification policy; authentication throttling; account-enumeration protection; secure
production settings; and two-factor sign-in (allauth MFA: authenticator-app TOTP with recovery codes). A honeypot
and server-side limits protect signup and reset. Cloudflare Turnstile is added on signup, password reset and any
anonymous form, to supplement the server-side protections, never replace them. Email uses the console backend in
development and locmem in tests.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. The email-verification gate: unverified users can sign in but can't post, create or report.
2. Usernames and emails are unique regardless of case.

### Acceptance criteria

- [x] Every item below has tests
- [x] **Sessions and cookies:** HttpOnly session cookie; Secure session and CSRF cookies in production; SameSite=Lax; the session rotates on login and privilege change; sessions expire after a documented idle and absolute age; logout invalidates the session server-side
- [x] **CSRF:** every state-changing view rejects requests without a valid token, HTMX included; no `csrf_exempt` outside the webhook endpoint (Phase 10)
- [x] **Password reset:** tokens are single-use, expire after a documented window (≤ 1 hour), and are invalidated by any password change; the reset page doesn't leak the token through referrers
- [x] **Email verification:** a documented policy. Default: unverified accounts can sign in but can't post, create projects or submit reports until verified; tests enforce it
- [x] **Throttling:** failed logins, signups, reset requests and MFA attempts are rate-limited per IP and per account; the limit holds under the production cache (shared cache documented), and the database-count limits still apply if the cache is cleared
- [x] **Enumeration protection:** login, signup and reset give identical responses and timing-safe behaviour whether or not the account or email exists
- [x] **Two-factor:** users can enrol TOTP, get one-time recovery codes, sign in with either, and disable 2FA only after re-authentication; an MFA step can't be skipped by navigating directly
- [x] **Production settings:** `manage.py check --deploy` passes under production settings (HSTS, SSL redirect, secure cookies, `X-Frame-Options`, content-type nosniff, referrer policy, `DEBUG` off, `ALLOWED_HOSTS` set, secret key from the environment)
- [x] **Unauthenticated access:** a test walks every members-only URL and asserts an anonymous request is redirected to login (or gets a 404 for object URLs), never served content
- [x] **Turnstile:** verified server-side with the official test keys; when Turnstile fails or is unreachable, the server-side protections still block abuse; it's never the only check
- [x] Unique, validated registration (case-insensitive username and email uniqueness)

---

## Phase 9: GitHub account linking

**User stories**: 44

### What to build

Connect a GitHub account to an existing Hub account through allauth's GitHub provider (OAuth App with no scopes
by default; a GitHub App if private repos are confirmed). Covers OAuth state validation, encrypted token storage,
and handling of revoked and expired tokens.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Tokens are encrypted at rest: the stored value is never the plain token, it decrypts with the environment key, and unlinking deletes it.
2. A 401 from GitHub marks the link as needing reconnection instead of crashing the page.

### Acceptance criteria

- [x] No test drives real OAuth (SocialAccount rows are created directly; token endpoints are mocked)
- [x] **OAuth state:** a callback with a missing, mismatched or reused `state` is rejected and links nothing
- [x] **Token storage:** GitHub tokens are encrypted at rest with a key from the environment, never logged, never shown in the admin or API, and deleted on unlink
- [x] **Revoked or expired tokens:** a 401 from GitHub marks the link as needing reconnection, prompts the user, and never crashes a page; refresh tokens (GitHub App) are rotated and stored encrypted
- [x] One GitHub account can link to only one Hub account; unlinking requires re-authentication

---

## Phase 10: Projects and repository integration

**User stories**: 46–48, 52–53

### What to build

Create projects (slug URLs) and link a GitHub repository. Includes the 5-projects-per-user limit, case-insensitive
unique names, rate-limit-aware GitHub API calls, signed webhooks keeping repository info current, duplicate-link
prevention, and a check that GitHub permission is still valid before every repo-dependent operation.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Webhook verification accepts only a valid `X-Hub-Signature-256` and rejects unsigned, mis-signed and replayed deliveries.
2. A sixth project is rejected (the first count-based limit; later limits follow its pattern).
3. Repository permission is rechecked before repo-dependent actions; downgraded or removed access blocks them.

### Acceptance criteria

- [x] Every rule below has tests
- [x] The 6th project is rejected; names are unique case-insensitively; owners can edit and delete, others get 404
- [x] Unverified accounts can't create projects (the Phase 8 email-verification gate)
- [x] **Rate limits:** GitHub calls read `X-RateLimit-*` and `Retry-After`, back off, use ETags, and are budgeted per user; exhaustion shows cached data with a clear notice, never an error page
- [x] **Webhooks:** payloads are verified with `X-Hub-Signature-256` (HMAC-SHA256, constant-time compare) using a secret from the environment; unsigned, mis-signed or replayed deliveries (duplicate `X-GitHub-Delivery`) are rejected; the endpoint is the only CSRF-exempt view
- [x] **Duplicate linking:** a repository can be linked to only one Hub project; a second attempt is refused with a clear message
- [x] **Permission revalidation:** before every repo-dependent operation, the user's current repository permission is checked against GitHub (with a short cache); downgraded or removed access blocks the operation, and the Hub never grants more than GitHub does
- [x] GitHub outages degrade gracefully (cached data, retry later); mocked failure tests cover 401, 403, 404, 5xx and timeouts

---

## Phase 11: Project teams

**User stories**: 49–51

### What to build

ProjectMembership with Owner, Maintainer and Viewer roles. Owners invite members and assign roles; only owners
manage memberships and permissions; Viewers get read-only access to what they're granted.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. The role matrix (Owner, Maintainer, Viewer) against each action, with a 404 where access is denied.
2. A project always keeps at least one Owner.

### Acceptance criteria

- [x] Tests: role matrix per action (view, edit, manage members, delete, rename)
- [x] Non-members and insufficient roles get 404 for private resources
- [x] A project always keeps at least one Owner; ownership transfer is explicit
- [x] Invites are accepted or declined by the invitee only

---

## Phase 12A: Forum posts and ownership

**User stories**: 54 (posts), 59

### What to build

Create, view, edit and delete forum posts. Only the author can edit or delete (admins later through moderation).
The email-verification gate from Phase 8 applies.

### TDD behaviors

None: CRUD where others get a 404 follows the ownership pattern that Phases 10–11 already settle.

### Acceptance criteria

- [x] Tests: CRUD, ownership (others get 404 on edit and delete), validation, unverified users blocked
- [x] HTMX partial updates for edit and delete with CSRF

---

## Phase 12B: Comments, ratings, limits and moderation hooks

**User stories**: 54 (comments, ratings), 55

### What to build

Comments and ratings on posts, the posting limits (5 new posts per day, 5 comments per minute) as database count
checks, and hooks moderation will use (reporting a post or comment, hidden or removed states that Phase 15's
actions set). This phase introduces the `Report` model (feedback or abuse, generic over its target) in the
`reports` app; Phase 14 adds BugReport and report management on top of it.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Time-windowed limits: the sixth comment within a minute is rejected, and one after the window passes is allowed.
2. Hidden or removed content is invisible to non-admins in every list and detail view.

### Acceptance criteria

- [x] Tests: the 6th post in a day and the 6th comment in a minute are rejected with a clear message
- [x] Unverified accounts can't comment, rate or report (the Phase 8 email-verification gate)
- [x] One rating per user per post (changeable, not stackable); authors can't rate their own posts
- [x] Users can report a post or comment; hidden or removed content is invisible to non-admins

---

## Phase 12C: Search, filtering, sorting and pagination

**User stories**: 58

### What to build

Server-side search, filters, sorting and pagination for forum lists, using a shared pattern that later lists
(projects, showcases, reports) reuse.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Invalid or hostile query parameters (a bad page, an unknown sort, a non-numeric filter) fall back safely instead of erroring.

### Acceptance criteria

- [x] Tests: search terms, each filter, each sort order, page boundaries, invalid parameters handled safely
- [x] HTMX updates the list without a full reload; URLs are shareable (state in the query string)

*(12A–12C may be merged back into one phase if the forum turns out small.)*

---

## Phase 13: Showcases and tags

**User stories**: 56–57

### What to build

Publish, edit, delete and interact with showcases, limited to 1 new showcase per day, with many-to-many tags,
browsing by tag, and the shared list pattern from 12C. Showcase media goes through Django's storage setting.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Image uploads are rejected for the wrong type, oversized files and out-of-range dimensions.

### Acceptance criteria

- [x] Tests: the daily limit, ownership (others get 404 on edit and delete), tag filtering, pagination
- [x] Unverified accounts can't publish showcases (the Phase 8 email-verification gate)
- [x] Uploaded images are validated (type, size, dimensions) and processed with Pillow

---

## Phase 14: Bug reports and report management

**User stories**: 60–63

### What to build

Validated, rate-limited bug reports (BugReport) and feedback (12B's Report) with supporting information. Project
owners and admins review, assign, comment on and update them. Status changes follow a permitted-transition table.
Access is restricted to the relevant project's authorities and admins.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Status changes follow the permitted-transition table; every allowed and forbidden change is tested.
2. Access is limited to the project's authorities, admins and the submitter; everyone else gets a 404.

### Acceptance criteria

- [x] Tests: every allowed and forbidden status transition; the access matrix (outsiders get 404); required-field validation
- [x] The 6th bug report a user submits in a day is rejected with a clear message (a database count check)
- [x] Unverified accounts can't submit reports (the Phase 8 email-verification gate)

---

## Phase 15: Moderation

**User stories**: 64–66

### What to build

Admin tools to review reported content, issue warnings, hide or remove content (through 12B's hooks) and restrict
accounts. Every action writes an append-only ModerationAction.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. ModerationAction is append-only: it can't be edited or deleted through the app, and every action records the actor, target, reason and time.
2. Restricted accounts are blocked from every create action.

### Acceptance criteria

- [x] Tests: only authorised admins can act; every action is recorded with actor, target, reason and time; records can't be edited or deleted through the app
- [x] Restricted accounts can't post, comment, rate, publish showcases, create projects or submit reports while restricted

---

## Phase 15B: Automatic moderation, reporter notifications and the action panel

**User stories**: 60, 64–65

### What to build

Added on 2026-11-29 at the user's request, after Phase 15. Automatic rules run after every
content report: a member filing 10 reports within an hour is restricted for a day; content
3 different members report within 24 hours is hidden and stays on the queue for a
moderator; a member with 3 items auto-hidden within 7 days (not counting any restored) is
restricted for 7 days. Each is logged as an Automatic action that moderators can reverse;
admins are never restricted automatically. Reporters get in-app notifications (a bell with
an unread count, and a notifications page) when their report arrives and when the content is
hidden, removed, restored or found fine, never about the author's warnings or restrictions.
The review page's action panel becomes tiles with icons, and warning the author joins it as
"Also warn the author", revealing a reason menu and a note, in the same submit.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Mass reporting: the 10th report within an hour restricts the reporter for a day; admins are exempt.
2. Many reporters: content 3 members report within 24 hours (since a moderator's last decision) is hidden and stays on the queue.
3. Repeat offenders: 3 automatic hides within 7 days, not counting restored ones, restrict the author for 7 days.

### Acceptance criteria

- [x] Tests: each rule's threshold, window and exemptions; automatic actions are logged as Automatic, keep the item on the queue, and can be reversed
- [x] Reporters are told when their report arrives and what happened to the content, never what happened to its author; the bell counts unread notifications and the list marks them read
- [x] The action panel shows an icon tile per action; "Also warn the author" reveals the reason menu, and the action and warning are recorded together or not at all

---

## Phase 16: REST API

**User stories**: 67 (projects)

### What to build

A versioned DRF API (`/api/v1/`) exposing project information for the engine, with token authentication and the
same permission rules as the web views. Asset endpoints arrive in Phase 17, once the Toolbox's assets live in the
Hub.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. The API shows a user exactly what the web app would show them, and a 404 otherwise.

### Acceptance criteria

- [x] Tests: unauthenticated requests are refused; users see only what they could see in the web app (404 otherwise); throttling on
- [x] Tokens are never returned after creation; tokens can be revoked

---

## Phase 17: Toolbox port

**User stories**: 68, 67 (assets)

Split into 17A, 17B and 17C (decided 2026-11-30): the Toolbox is ~24k lines of Python, ~93 templates and 48 test
files, and its data migration and account merging deserve their own phase.

### What to build (all three)

Bring the Toolbox's `catalog`, `packs` and `providers` apps into the Hub under `/toolbox/…`, keeping every existing
feature and its data. Follow an explicit migration strategy that preserves the existing models and records, and
integrate Hub authentication without breaking existing Toolbox accounts. The standalone Toolbox stays fully working
until the migration is complete and signed off.

**Signing in with Toolbox credentials** (decided 2026-11-30): Toolbox accounts have a username and password only (its
sign-up never asked for email), while the Hub signs in by email. The Hub's sign-in accepts a username or an email. A
migrated account with no verified email signs in with its Toolbox username and password, then must add and verify an
email before using the Hub. A Toolbox account whose email matches a Hub account's verified email is merged into it;
any other username or email clash is reported, not merged.

The Toolbox repository now lives at `~/Documents/project-two-building-with-apis` and the engine at
`~/Documents/Axcenity-Engine` (`CLAUDE.md` and `AXCENITY_ENGINE_DIR`'s default still name the old
`~/Documents/VSCode Projects/` folder).

---

## Phase 17A: Port the Toolbox apps

### What to build

`catalog`, `packs` and `providers` (and the Toolbox's download preferences) in the Hub under `/toolbox/…`, on Hub
accounts, with the Toolbox's styles, its test suite and its demo seed.

### TDD behaviors

None of its own: the ported test suite is the specification.

### Acceptance criteria

- [x] **Feature parity:** Discover, library, packs, gallery, attribution and exports behave as in the standalone Toolbox
- [x] **Providers:** the ambientCG, Poly Haven and Openverse integrations keep their existing `search()` and `get_details()` behaviour and error handling
- [x] **Packs:** pack export and import formats stay byte-for-byte compatible with what the engine imports; packs made before the port still import
- [x] **Tests:** the Toolbox's test suite is ported and passes in the Hub unchanged in intent; the network guard stays on
- [x] **Demo accounts:** the Toolbox's `seed_demo` members (published demo password) are never created by migrations or in a production release; wherever they are seeded they stay regular members with no staff, superuser, group or permission (tested)

Built 2026-11-30. The Toolbox's account, sign-in, token and theme views are replaced by the Hub's. Making a
pack public or unlisted goes through the Hub's contribution gate (verified, not restricted).

---

## Phase 17B: Data migration and accounts

### What to build

A management command that moves a Toolbox database into the Hub's, with a dry run, row-count and integrity checks
and a rollback path, and the username-then-email sign-in for migrated accounts.

### TDD behaviors

Built test-first with the `tdd` skill; the rest of the phase is built and tested normally.

1. Accounts are matched by verified email: existing password hashes carry over, and collisions are reported instead of merged.
2. The migration dry run checks row counts and integrity and reports mismatches.

### Acceptance criteria

- [x] **Data and models:** existing Toolbox models are kept (same fields and relationships). A documented, rehearsed migration moves existing data (users, library entries, packs, preferences, API tokens) into the Hub's database, with a dry run, row-count and integrity checks, and a rollback path
- [x] **Accounts:** existing Toolbox users can sign in to the Hub with their existing credentials (password hashes carried over); accounts are matched or merged by verified email without duplicates or lost data; collisions are reported, not silently merged
- [x] Migrated Toolbox API tokens are hashed into `ApiToken` (Phase 16) and keep working
- [x] **No regressions in the standalone Toolbox** while the migration runs: its repository and test suite stay green, and both run side by side until cut-over is signed off

Built 2026-11-30 (`toolbox_import`, `manage.py import_toolbox`; runbook and rehearsal in
`docs/architecture/toolbox-migration.md`). Decided while building: accounts merge only when
the email is verified in the source **and** the Hub (today's Toolbox never verifies one, so
every email match is a collision the operator resolves with `--rename` or `--skip`); the
Toolbox's demo members are never imported; a rollback is refused whole unless the full
delete cascade reaches only rows the run created, unchanged since. Sign-in takes a username
or an email for everyone, and allauth's backend is the only one.

---

## Phase 17C: Asset API and the entry point

### What to build

The Toolbox's library and pack endpoints under `/api/v1/` on Phase 16's token auth, and the marketing `/toolbox/`
page as the way into the live tool.

### TDD behaviors

None of its own: Phase 16's visibility rule and the Toolbox's API tests cover it.

Carried over from 17A: the Toolbox's `catalog/api.py`, `packs/api.py` and serializers, its tests
(`test_api_library.py`, `test_api_packs.py`) and the API halves removed from `test_status_history.py`
(`via="api"`), `test_pack_share.py`, `test_pack_public.py` and `test_pack_copy.py`.

### Acceptance criteria

- [x] **API:** `/api/v1/` gains asset endpoints (library and packs) under Phase 16's token auth and permission rules, with tests
- [x] The marketing `/toolbox/` overview page becomes the entry point to the live tool (done after 17A at the
  user's request: the overview and its "run it locally" section are gone, and `/toolbox/` is the Toolbox's
  own main page, `packs:home`, which the nav, footer and Home banner lead to)

Built 2026-11-30 (`catalog/api.py`, `packs/api.py`, routed in `api/urls.py`). Decided while
building: every endpoint needs a token, public packs included (visitors read them on the
website); the library keeps its writes and packs stay read-only; the Toolbox's response
shapes and paging (12 a page) are kept, so its scripts need only the new address. At the
user's request: entries are looked up through the caller's own queryset (another member's id
is the same 404 as a missing one); API status changes use the drawer's history methods
(`via="api"`, no duplicate for an unchanged status, reasons kept, nobody else's history
touched); the API export is `manifest_for`, the website download's own function, and a test
compares the two for public, private and unlisted packs.

---

## Phase 18: Public projects and report photos

**User stories**: 80–84

Requested 2026-11-30, after the Phase 14 report pages were reviewed. Split in two: the photos (18A) change only
the report pages; public projects (18B) open a members-only area to visitors and add a new kind of content.

---

## Phase 18A: Reference photos on bug reports

### What to build

Optional photos on a bug report or feedback and on each comment in its timeline: up to 4 per post, at most 24 per
report. Each is checked by its bytes (PNG, JPEG or WebP, ≤ 5 MB, sides 32 to 8,000 px, at most 10:1), then
re-encoded by Pillow as a WebP display copy and a thumbnail (upright, no metadata). Files live in private storage
(`STORAGES["private"]`, outside `MEDIA_ROOT`) and are served by a view that finds the report through
`BugReport.objects.visible_to`, so anyone who can't see the report gets a 404. Files go with their report.

### TDD behaviors

1. A report's photos are served only to those who can see the report; everyone else gets a 404 (the Phase 14 access matrix).
2. An upload is refused by its bytes (type, size, dimensions, count), and a refused report or comment writes no files.

### Acceptance criteria

- [x] Photos attach when sending a report and when commenting; the page shows them as thumbnails that open the full image
- [x] The access matrix holds for every photo URL (submitter, Owner, Maintainer, admin see them; a Viewer, an outsider and a visitor get 404)
- [x] Stored files are fresh WebPs with no EXIF or location data, never under `MEDIA_ROOT`, and are deleted with their report, its project or the comment's report
- [x] Refusals (type judged by bytes, size, dimensions, a fifth photo, the report's 24th-plus) are form errors, and nothing is written
- [x] `docs/architecture/reports.md` and `docs/frontend/reports.md` describe the photos

Built 2026-11-30 (`reports/photos.py`, `BugPhoto`, `BugPhotoView`; `STORAGES["private"]` under
`PRIVATE_MEDIA_ROOT`). A comment still needs words; photos are optional on both.

---

## Phase 18B: Public projects, the directory and reviews

### What to build

A project's Owners can mark it public (`Project.is_public`, private by default). A public project's page opens to
everyone, signed out included: its name, description, its repository link only while GitHub reports the repository
public and not deleted, its reviews, and the ways to send a bug report, feedback or a review. It never shows the
setup, the webhook, team controls, or calls GitHub. A directory at `/projects/explore/` lists public projects with
search, sorts (newest, name, top rated, most reviewed) and pages.

Reviews (`projects.Review`): 1–5 stars and a written review, one per member per public project (editable,
deletable by its author), verified and unrestricted members outside the project's team, five new reviews a day.
They're moderated content (`state`, reportable as `review`, on the moderation queue). Any verified member may send
a bug report or feedback about a public project; those stay private as in Phase 14. The API is unchanged.

### TDD behaviors

1. Who sees a project's page: its team any time; everyone else only while it's public, and never the members-only parts.
2. Reviews: one per member per project, never by its team, only on a public project, refused while restricted.

### Acceptance criteria

- [x] Only Owners change a project's visibility; projects are private by default and existing projects stay private
- [x] A private project is a 404 to non-members (a sign-in redirect for visitors) at every URL; a public one shows only the public page's parts, with no GitHub call
- [x] The repository link shows only while the repository is public and not deleted on GitHub
- [x] The directory lists only public projects, with search, each sort, pages and invalid parameters handled safely
- [x] Reviews: the rules above with tests; hidden and removed reviews are invisible to all but staff and drop out of the average; moderators can act on reported reviews
- [x] Bug reports and feedback about a public project from outsiders reach its Owners and Maintainers, and stay private
- [x] Docs describe public projects, the directory and reviews

Built 2026-11-30 (`projects/reviews.py`, `projects/listing.py`, `Review`; rules in
`docs/architecture/public-projects.md`). Decided while building: `explore` joins the reserved
slugs; the bug form lists the member's own projects and adds a public one only when opened
about it (`?about=`), so the list stays short; the team can report an abusive review of their
project; a moderated review blocks its author from posting another there; reviews send no
notifications and the API is unchanged.

---

## Phase 19: Community and the Account Center

**User stories**: 85–90

Requested 2026-12-01: every app page sat in one shell labelled "Account center", so a visitor reading the forums
was shown an account page. Split in two: the areas (19A) only reorganise existing pages; guides (19B) add a new
kind of members' content.

---

## Phase 19A: Two areas in the app shell

### What to build

The app shell marks one of two areas in the site nav (Community, and the Account Center only for a signed-in
member), and shows that area's rail. **Community**: Projects (the public directory and public project pages),
Forums, Showcases (Guides arrive in 19B); writing pages there (new post, new showcase, a review, reporting content)
stay in Community. **Account Center**: Your projects and their team pages, Reports, Moderation (moderators), and
Account: Account settings, Connected accounts, API tokens and Notifications. A page's area comes from its view
(namespaces and named views listed as data), except a project's page, whose view says which page it rendered. The
footer's Community column links the directory instead of "soon".

### TDD behaviors

1. Which area a page is in: Community for the public pages and the writing pages beside them, the Account Center
   for everything else; a project's public page is Community, its team page the Account Center.

### Acceptance criteria

- [x] Community pages mark Community in the site nav and show only Community's rail; a signed-out visitor sees no Account Center link and nothing of the Account Center's rail
- [x] Account Center pages mark the Account Center and show its rail; Connected accounts and API tokens are rail items of their own, still tabs of Account settings
- [x] A project's public page is Community; its team page is the Account Center
- [x] The top bar fits a 360 px phone without horizontal scroll
- [x] Docs (`docs/frontend/app-shell.md`) describe the two areas

Built 2026-12-01. Decided while building (user review): the app shell's own top bar gave way to
the site nav, as the Toolbox's had, so every page shares one bar: its Community link marks
Community, and "Account" became "Account center"; the bell joined the site nav, and Sign out
moved to the foot of the Account Center's rail. The sign-in pages keep their slim bar. A
Firefox flash of unstyled HTML on returning to Home was fixed by making start-up layout reads
wait for the stylesheet (`axStyled`, `docs/frontend/theme.md`).

---

## Phase 19B: Guides

### What to build

A `guides` app at `/guides/` in Community: a list (search, kind (official or community), topic, sorts newest,
oldest and title, pages), a guide's page, and writing, editing and deleting your own. A guide is a title, a summary,
a topic from a fixed list and a Markdown body rendered safely (raw HTML off, no images, links only to http(s),
mailto and the Hub's own paths, Luau highlighted). Staff holding `guides.publish_official` may mark their guide
official; it shows Axcenity's badge. Guides are moderated content: reportable as `guide`, on the moderation queue,
hidden and removed ones seen by staff only. Verified, unrestricted members write at most three guides a day.

### TDD behaviors

1. The Markdown boundary: raw HTML, images and unsafe link schemes never reach the page.
2. Who may write what: only the permission's holders mark a guide official; only its author changes it (others 404); the daily limit.

### Acceptance criteria

- [x] Guides list, page, write, edit and delete work, with and without JavaScript; the list's parameters are handled safely
- [x] Official and community guides are labelled; only the permission marks one official
- [x] Rendering refuses raw HTML, images and `javascript:`-style links; Luau is highlighted
- [x] Guides are reportable and moderated (hide, remove, restore, dismiss) like showcases; hidden and removed ones are invisible to all but staff
- [x] Guides is in Community's rail; docs describe the app (`docs/architecture/guides.md`, `docs/frontend/guides.md`)

Built 2026-12-01 (`guides/`, `guides/markdown.py`; rules in `docs/architecture/guides.md`).
Decided while building: guides are addressed by slug, like showcases; the topics follow the
docs' Learn section; links keep only `http(s)://`, `mailto:` and single-slash Hub paths
(relative and `#` links are refused too), and external ones get `rel="nofollow noopener ugc"`;
a body's headings move down a level under the title's `h1`; an edit by someone without the
permission makes an official guide a community one; the daily limit applies to staff too;
`seed_guide_demo` adds 24 community guides (no official ones, since no demo member holds the
permission).

---

## Phase 19C: The Toolbox's chrome and forum attachments

**User stories**: 91–94

Requested 2026-12-01, after 19B: the Community and Account Center sidebar collapses like the
Toolbox's; the Toolbox's scroll ruler and faint mark on the Hub's other pages; no Account row
in the Toolbox's sidebar; photos and text files on forum posts.

### What to build

The app shell's rail becomes the Toolbox's sidebar (both areas): an icon strip with tooltips
collapsed, icons and labels open, a toggle, the choice saved and shared with the Toolbox, the
section's icon faint in the open sidebar. The scroll ruler and the faint mark on the app shell,
the marketing pages and the docs (Home's sections and a docs page's headings on its ruler).
The Toolbox's sidebar loses its Account row. Forum posts take up to four photos and text files,
kept privately and sent only to those who may see the post.

### TDD behaviors

None: the chrome reuses the Toolbox's tested pieces, and the attachments reuse the bug
reports' photo rules and the posts' visibility rule; both get ordinary tests.

### Acceptance criteria

- [x] Community and Account Center pages have the Toolbox's collapsible sidebar; the choice is kept across pages and shared with the Toolbox; a phone gets the icon strip with no sideways scroll
- [x] The scroll ruler and faint mark show on the app shell, the marketing pages and the docs without covering content; every ruler entry has its target
- [x] The Toolbox's sidebar has no Account row; the site nav carries the account
- [x] Forum posts take up to four photos (PNG, JPEG, WebP; remade, no metadata) and text files (.md, .luau, .lua, .txt; ≤ 256 KB; UTF-8), on writing and editing (with remove), with and without JavaScript
- [x] Attachments are sent only to those who may see the post; text only as a plain-text download; refused uploads name the file and write nothing
- [x] Docs describe it (`docs/frontend/ruler-and-mark.md`, `docs/frontend/app-shell.md`, `docs/architecture/forums.md`)

Built 2026-12-01. Decided while building: the marketing pages' ruler shows from 99rem, where
their 1400px column leaves room (the app shell's from 80rem with a gutter); Community's one
section heading is dropped (it repeated the sidebar's title); attachments are on posts only
(not comments); a file's preview is its first 200 lines; moderators see a reported post's
attachments.

---

## Phase 20: Integrations for superusers

**User stories**: 95–96

Requested 2026-12-02, after 19C: a superuser manages the site's external API keys
(Cloudflare Turnstile, SendGrid or another email provider) from the Hub instead of only
through environment variables.

### What to build

An Integrations page in the Account Center (Site → Integrations), for active superusers only,
behind a fresh re-authentication. Turnstile's site and secret keys; an email provider (SendGrid,
Mailgun, Postmark, Brevo or any SMTP server) with its key and a From address; a test email to
yourself. Secrets are encrypted with `SITE_SECRET_KEYS` and never shown again. Saved values win
over the environment's, and removing them falls back. The default mailer reads the saved
provider on each send, so a change applies without a restart.

### TDD behaviors

None: the page reuses the token page's re-authentication and `accounts.crypto`; ordinary tests
cover access, precedence, every preset and the mailer.

### Acceptance criteria

- [x] Only active superusers reach `/integrations/` (anyone else 404, a visitor signs in), and only after a fresh re-authentication; an expired one never replays a POST
- [x] Turnstile keys saved there turn it on at once and win over `TURNSTILE_*`; removing them falls back
- [x] An email provider saved there sends every email (SendGrid, Mailgun, Postmark, Brevo, any SMTP), with its From address; switching back uses the environment's mailer
- [x] Secrets are encrypted at rest, never rendered, logged or echoed in errors; an unreadable one falls back and the page says so; production without `SITE_SECRET_KEYS` saves none
- [x] A superuser can send themself a test email and is told how it went
- [x] Docs describe it (`docs/architecture/integrations.md`, `ARCHITECTURE.md`, `.env.example`)

Built 2026-12-02. Decided while building: every provider is reached over SMTP (no SDK, no new
dependency); the page itself, not only a save, needs the re-authentication, so a secret is never
parked in the session; GitHub's OAuth App stays environment-only for now.

## Phase 21: Game servers through a headless Pterodactyl panel

**User stories**: 97–99

Requested 2026-12-03, after 20: the Axcenity game servers (the engine's `axcenity-server`
egg) run on a Pterodactyl panel, and members use them from the Hub with their Hub account
instead of the panel's own pages.

### What to build

Game servers in the Account Center (Workspace → Game servers), for members with a verified
email address. Each member's servers on the panel as cards, a server's page with power, the
live console and a command line, and the panel's address and keys on the Integrations page.
The Hub calls the panel's API with one administrator's keys and checks ownership itself.

### TDD behaviors

1. A member reaches only the servers the panel says they own: anyone else's is a 404 on
   every URL, and the Client API is never called for it.
2. A member's panel account is made once (external id `hub-<pk>`), adopted by email but never
   an administrator's, and kept in step with the member.
3. Every panel failure (not configured, refused keys, timeouts, 5xx, bad bodies) is a notice,
   never an error page or a key.

### Acceptance criteria

- [x] `/servers/` lists the member's servers with state, address, uptime and usage; links their panel account on first visit
- [x] A server's page sends power signals and commands, and shows the live console through Wings (a fresh token on expiry); it all works as plain forms without JavaScript, except the live console
- [x] Anyone else's server, or an identifier that isn't the panel's form, is a 404 on every URL with no Client API call
- [x] The panel's address and both keys can be saved (encrypted, never shown) on the Integrations page, winning over `PTERODACTYL_*`; removing them falls back
- [x] Every panel failure shows a notice and no key; a server's environment is never shown
- [x] Docs describe it (`docs/architecture/servers.md`, `integrations.md`, `ARCHITECTURE.md`, `TESTING.md`, `.env.example`)

Built 2026-12-03 and tried against a real Pterodactyl 1.15.3 panel and Wings 1.13.6 running
the engine's egg: linking, the list, the live console, a command and a restart. Decided while
building: one administrator Client key with the Hub's own ownership check (Pterodactyl's API
can't make Client keys for other users); servers are made on the panel; Wings needs the Hub's
origin in `allowed_origins`.

## Phase 22: Hosting on a VPS

**User stories**: none new (the maintainer's)

Requested 2026-12-08: Paul has an OVH VPS for the Hub and the game servers.

### What to build

Scripts that set up one Ubuntu 24.04 VPS in order (base and firewall, certificates,
Pterodactyl's panel, Wings, the Axcenity egg and the Hub's keys, the Hub), plus updating and
backing up, and the runbook around them. `STATIC_ROOT` for `collectstatic`.

### TDD behaviors

None: shell scripts, checked by a test of what they write and a dry run.

### Acceptance criteria

- [x] `deploy/vps/` sets up the Hub at its own HTTPS name under gunicorn and nginx, with production settings written once (fresh secrets) and `check --deploy` passing
- [x] The panel and Wings come up on HTTPS with the game ports, the egg and the Hub's keys, and Wings allows the Hub's origin
- [x] Updating the Hub and backing up everything that can't be made again are one script each
- [x] `docs/hosting.md` is the runbook: DNS, order, checks, a member's first server, moving from the test box, upkeep, security, troubleshooting
- [ ] Run end to end on the VPS (Paul, with the runbook)

Written 2026-12-08. `60-hub.sh` was dry-run in a clean Ubuntu 24.04 container and
`50-axcenity-egg.sh` against the LAN test panel; the rest follows commands already used on
that box.

