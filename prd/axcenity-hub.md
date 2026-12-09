# PRD — Axcenity Hub

Sources: the project proposal ("Web based application proposal", 11/7/2026),
a design interview (2026-11-23, 17 decisions), the external-services research
note, and the Home prototype outcome. Where this PRD and the proposal
disagree, this PRD wins (it records later, deliberate decisions).

## Problem Statement

Axcenity Engine has no central home. People considering the engine can't
see what it does or how it looks in action; people using it have no single
place for documentation, downloads, resources, project and team
management, bug reports or community discussion. The engine's existing
companion tool (Axcenity Toolbox) lives in a separate repo with nothing
pointing visitors to it. As a student project, the Hub must also show
solid Django practice: authentication, permissions, validated CRUD,
search/filter/pagination, business rules enforced server-side, an API, an
external API integration and automated tests.

## Solution

Axcenity Hub is a Django web app built in vertical slices.

**First slice (this PRD's immediate focus): the public marketing site.** A
cinematic, motion-rich landing page that sells the engine honestly: a
full-bleed animated showcase reel as the hero, a rotating headline, four
feature pillars, the engine's build/script/test/export workflow, open-source
and platform facts, a teaser for the Toolbox, a coming-soon preview of
community features, and clear Download and Docs calls to action. A
standalone Toolbox overview page sits in the main navigation. The site
looks like Axcenity (the editor's own palette, fonts and 1px panel
language) but feels distinct from the Toolbox: cinematic rather than
tool-like, with the editor's selection blue as its single accent.

**Later slices** deliver the proposal's application: an API-backed download
page, accounts, GitHub sign-in and repo linking, projects and teams,
forums, showcases, bug reports and report management, moderation, a REST
API, and eventually porting the Toolbox's apps into the Hub. Each later
slice builds its key business rules test-first.

## User Stories

### Visitors: marketing Home

1. As a visitor, I want the first screen to show the engine in motion, so that I immediately understand it's a real 3D engine with a modern editor.
2. As a visitor, I want a short rotating headline (build worlds, script in Luau, ray trace in real time, ship to every desktop), so that I grasp the engine's range in seconds.
3. As a visitor, I want the headline's rotation to never shift the page layout, so that the page feels polished.
4. As a visitor, I want to see the engine's version and that it's free, open source and in alpha, so that my expectations are honest.
5. As a visitor, I want a prominent Download button, so that I can get the engine right away.
6. As a visitor, I want a Docs button, so that I can learn before installing.
7. As a visitor, I want each key capability (ray-traced renderer, terrain and foliage, visual blocks plus Luau, dockable multi-monitor editor) presented with its own media, so that I can judge each one.
8. As a visitor, I want feature media to swap smoothly as I scroll past each pillar, so that the page feels cinematic.
9. As a visitor, I want feature media to be sharp on high-DPI screens, so that the engine doesn't look low quality.
10. As a visitor, I want illustrative visuals labelled as illustrative, so that I'm never misled about what the engine renders.
11. As a visitor, I want the build → script → test (F5) → export workflow shown at a glance, so that I understand how making a game works.
12. As a visitor, I want the platform and licence facts (Windows, macOS, Linux, Rust, free, alpha), so that I know whether it fits me.
13. As a visitor, I want a teaser for the Axcenity Toolbox, so that I discover the companion asset tool.
14. As a visitor, I want to see that forums, showcases and projects are coming, so that I know the community is planned.
15. As a visitor, I want a closing call to action and a full footer, so that I can act or navigate when I reach the end.
16. As a visitor, I want a slim sticky navigation that turns solid once I scroll, so that I can always move around without it covering the hero.
17. As a visitor, I want to choose light, dark or system theme, so that the site suits my preference.

### Visitors: the showcase reel

18. As a visitor, I want a reel of about 26 seconds that loops seamlessly with no visible reset and keeps moving throughout, each scene showing an editor feature in use (the Toolbox, the Animation pane, the renderer, terrain and logic) with only short holds, so that it reads as a polished product film.
19. As a visitor, I want the reel to show editor panels (Viewport, Hierarchy/Explorer, Inspector/Properties) snapping into an undocked multi-monitor layout, so that I see the editor's flexibility.
20. As a visitor, I want the reel to show a shader wipe from wireframe/graybox to lit PBR with ray-traced reflections and ambient occlusion, so that I see the renderer's quality.
21. As a visitor, I want the reel to show a terrain grid rising into hills and foliage scattering onto it, so that I see world-building tools.
22. As a visitor, I want the reel to show two logic blocks (When touched → Spawn decal) wiring up while the Luau they translate to (`part.Touched:Connect(function(otherPart) … workspace:SpawnDecal(…))`) types out beside them, so that I see visual scripting and code working together.
23. As a visitor, I want the reel to end on the Axcenity logo lockup, so that the brand lands.
24. As a visitor, I want the reel to look like the real editor (its palette, panel names and highlighting), so that what I see matches what I'll download.
25. As a visitor, I want play/pause and a scrubber with scene markers, so that I can study a moment.
26. As a keyboard user, I want Space to toggle play and ←/→ to jump between scenes, so that I can control the reel without a mouse.
27. As a screen-reader user, I want a short text description of the reel and properly labelled controls, so that I get the same information.
28. As a visitor who prefers reduced motion, I want the reel not to autoplay and to show its final logo frame with a Play button, so that motion is my choice.
29. As a visitor who prefers reduced motion, I want scroll reveals and the rotating headline to appear in their final state, so that the page is calm.
30. As a phone visitor, I want a compact reel layout with fewer panels and larger text, so that it stays readable on a small screen.
31. As a visitor, I want the reel to pause when it's off screen or the tab is hidden, so that it doesn't waste battery or CPU.
32. As a visitor, I want the reel to stay smooth (target 60 fps) and crisp on Retina displays, so that it feels high quality.

### Visitors: Toolbox page

33. As a visitor, I want a Toolbox page in the main navigation, so that I can learn about the companion tool.
34. As a visitor, I want the Toolbox page to explain finding free assets (ambientCG, Poly Haven, Openverse), saving them to a library and building engine-ready packs, with real screenshots, so that I understand its value.
35. As a developer, I want the Toolbox page to show how to run it locally and link to its repository, so that I can use it today.
36. As a visitor, I want the Toolbox page to share the Toolbox's panel look inside the Hub's marketing shell, so that the two products feel related.

### Visitors: download (later slice)

37. As a visitor, I want a download page that highlights the build for my operating system, so that I pick the right file.
38. As a visitor, I want to see the version, release date, file sizes and checksums, so that I can download confidently.
39. As a visitor, I want the download page to keep working when GitHub is down or rate-limited (cached data or a link to GitHub), so that I'm never stuck.
40. As a visitor, I want prerelease builds clearly marked as alpha, so that I know their stability.

### Accounts and GitHub (later slices)

41. As a new user, I want to register with unique, validated account details, so that I have my own Hub account.
42. As a user, I want to sign in, sign out and recover my password, so that I can access my account securely.
43. As a user, I want to manage my profile, so that others see accurate information.
44. As a developer, I want to connect my GitHub account, so that I can link my engine repositories.
45. As a user, I want signup and password reset protected from bots, so that the community stays clean.

### Projects and teams (later slices)

46. As a developer, I want to create a project and connect a GitHub repository, so that my engine work is organised in the Hub.
47. As a developer, I want to be stopped from owning more than 5 projects, so that limits are fair.
48. As a developer, I want project names to be unique across the Hub (case-insensitive), so that projects are unambiguous.
49. As a project owner, I want to invite members and assign Owner, Maintainer or Viewer roles, so that my team has the right access.
50. As a project owner, I want only owners to manage memberships and permissions, so that control stays with me.
51. As a Viewer, I want read-only access to only what I've been granted, so that private resources stay private.
52. As a developer, I want my GitHub repository permission verified before repo-dependent actions, so that the Hub never grants more than GitHub does.
53. As a developer, I want repository information to stay current through caching and webhooks, so that the Hub reflects my repos.

### Community (later slices)

54. As a registered user, I want to create, edit, delete, comment on and rate forum posts, so that I can share knowledge.
55. As a registered user, I want to be limited to 5 new posts per day and 5 comments per minute, so that the forums stay readable.
56. As a registered user, I want to publish, edit, delete and interact with showcases (at most 1 new one per day), so that I can show my work.
57. As a visitor, I want to find showcases by tag, so that I can browse what interests me.
58. As a visitor, I want to search, sort, filter and paginate projects, forums, showcases and documentation, so that I find things quickly.
59. As a user, I want to modify only my own content, so that others can't change my work.

### Bug reports and moderation (later slices)

60. As a registered user, I want to submit validated, rate-limited bug reports and feedback with supporting information, so that engine issues get fixed.
61. As a project owner or administrator, I want to review, assign, comment on and update reports, so that issues move forward.
62. As a project owner, I want report statuses to follow only permitted transitions, so that the workflow stays consistent.
63. As a user, I want access to reports restricted to the relevant project authorities and administrators, so that sensitive reports stay private.
64. As an administrator, I want to review content, issue warnings and restrict accounts, so that the community stays healthy.
65. As an administrator, I want every moderation action recorded, so that there's an audit trail.
66. As an administrator, I want administrative actions to require authorisation, so that only admins can moderate.

### Public projects and report photos (added 2026-11-30)

80. As a reporter, I want to attach up to four reference photos to a bug report or feedback, and to each comment on it, so that I can show the problem instead of only describing it.
81. As a reporter, I want my photos visible only to the people who can see the report, with their location and camera data stripped, so that attaching a screenshot never leaks anything.
82. As a project Owner, I want to mark my project public, so that people outside my team can find it, see its page, and send it bug reports, feedback and reviews.
83. As a visitor, I want to browse and search public projects and open their pages without signing in, seeing the repository link only when the repository itself is public, so that I can find work to try without being shown code that isn't public.
84. As a member outside a project's team, I want to leave a star rating and written review on a public project (one each, editable), and to send it bug reports and feedback, so that I can help projects I don't belong to.

### Community and the Account Center (added 2026-12-01)

85. As a visitor, I want the public parts of the Hub (public projects, forums, showcases and guides) gathered in one Community area that never calls itself an account page, so that I know I can read it all without signing in.
86. As a member, I want everything that needs my account (my profile and settings, connected accounts, API tokens, my projects, my bug reports, notifications) in one Account Center, apart from Community, so that my own things are in one place.
87. As a member, I want to move between Community and the Account Center from the top bar on any page, so that neither area is a dead end.
88. As a reader, I want official guides written by Axcenity alongside guides written by members, each clearly labelled, searchable and filtered by topic, so that I can learn from both and know which is which.
89. As a verified member, I want to write, edit and delete my own guides in Markdown with Luau code blocks, so that I can share how I built something.
90. As a moderator, I want guides to be reportable and moderated like the rest of members' content, and only staff with permission to publish official ones, so that "Official" stays trustworthy.

### The Toolbox's chrome and forum attachments (added 2026-12-01)

91. As a member, I want the Community and Account Center sidebar to collapse to an icon strip and open again, like the Toolbox's, remembering my choice, so that I can give the page more room.
92. As a visitor, I want the Toolbox's scroll ruler and its faint Axcenity mark on the Hub's other pages too, so that the whole site feels like one product and I can see where I am on a long page.
93. As a Toolbox user, I want my account only at the top right of the site nav, not repeated in the Toolbox's sidebar, so that the sidebar is about the Toolbox.
94. As a forum member, I want to attach photos and text files (Markdown, Luau or Lua scripts, plain text) to my posts, so that I can show a screenshot or share a script instead of pasting it.

### Integrations for superusers (added 2026-12-02)

95. As a superuser, I want to enter the site's Cloudflare Turnstile keys and its email provider's key (SendGrid or another) on a page in the Hub, so that I can set up or change them without editing the server's environment and restarting.
96. As a superuser, I want those secrets encrypted, never shown again and only changeable after I confirm it's me, plus a test email to check the setup, so that managing them from the browser stays safe.

### Game servers (added 2026-12-03)

97. As a member, I want to see my Axcenity game servers in the Hub, with whether each is running, its address and how much CPU, memory and disk it uses, so that I don't need a separate panel account.
98. As a member, I want to start, restart and stop my server, watch its console live and type commands into it from the Hub, so that I can run my game's server where I already work.
99. As a superuser, I want to connect the site's game-server panel with its keys on the Integrations page, so that game servers work without editing the server's environment.

### API and integrations (later slices)

67. As the Axcenity Engine, I want an authenticated REST API for project and asset information, so that the editor can later integrate with the Hub.
68. As a member, I want to use the Toolbox's asset search, library and packs inside the Hub with my Hub account, so that I don't need a second login.

### Maintainers

69. As the maintainer, I want fast tests that never touch the network, so that I can run them on every change.
70. As the maintainer, I want a small set of browser smoke tests for the reel, so that regressions in its JavaScript are caught.
71. As the maintainer, I want Home's copy and links kept as data, so that I can edit content without touching templates and tests can check every link and media file.
72. As the maintainer, I want the reel's scenes structured so they can be ported to Remotion for MP4 export, so that I can produce a video later.
73. As the maintainer, I want feature media slots that swap from stand-ins to real captures without code changes, so that I can drop in new footage.

### Documentation

74. As a visitor, I want the engine's guide (getting started, building worlds, bringing it to life, code, assets and shipping, and the reference pages) on the Hub itself, styled like the rest of the site, so that I can learn without leaving for GitHub.
75. As a developer, I want every class, data type, enum, library and global in the API reference, with its members, signatures and examples, so that I can script in Luau without guessing.
76. As a reader, I want a sidebar of every section, an "On this page" list, heading links and previous/next links, so that I always know where I am and can share a link to a section.
77. As a reader, I want Luau examples highlighted like the editor and easy to copy, so that I can paste them into a script.
78. As a developer, I want to search the documentation by page, heading or API member name, so that I can jump straight to `Touched` or `TweenService`.
79. As the maintainer, I want the docs copied from the engine repository with their source commit recorded and every link checked, so that the Hub's docs match the engine and never break silently.

## Implementation Decisions

### Platform and stack
- Django project in the same layout and conventions as the Toolbox: a config package, one app per area, thin class-based views, logic in models, managers and service modules, every URL named and namespaced, tests only in a top-level tests folder.
- uv is the only dependency tool. No Node, npm or bundler. Tailwind and DaisyUI come through django-tailwind-cli's standalone binary. Any JavaScript library would be a vendored static file; the first slice uses none.
- HTMX for partial updates in later slices. Django REST Framework for the API in a later slice.
- Database: SQLite for development and tests. Production target: PostgreSQL in place of the proposal's MySQL (the MySQL driver needs system C headers under uv, and MySQL's default case-insensitive collation silently changes uniqueness rules). Uniqueness that must be case-insensitive is enforced explicitly whichever database is used. Pending confirmation that MySQL isn't a course requirement.
- Secrets (GitHub, email, Turnstile keys) are read from environment variables, not edited in the admin; the admin may show whether each is configured.

### Theme and visual identity
- Port only the Toolbox's foundation: the single axcenity theme with dark and light sets (System, Light or Dark), the editor colour tokens (app, panel, surface, line, fg tiers, ink/on-ink/shade), Tailwind's and DaisyUI's default palettes switched off, Inter, JetBrains Mono and Plus Jakarta Sans, 1px panels, button and focus styles, the hover-gate, spotlight/lift and blur-up motion primitives, and reduced-motion handling. Port the theme tests that enforce these rules. Toolbox-only styles (asset-type colours, Discover, packs, drawers) are not ported.
- One accent colour: the editor's selection blue (#19A0FF dark; a darker blue on light). Used only for the primary button, the reel's progress and scan line, and the version-badge dot. All other chrome stays monochrome.
- Easing for every UI snap and reveal: cubic-bezier(0.16, 1, 0.3, 1).

### Shells
- Two base templates sharing the tokens: a marketing shell (built now) with a slim sticky top nav (wordmark; Engine, Features, Toolbox, Docs, Community; theme toggle; Sign in; Download) that's transparent over the hero and turns solid on scroll, full-bleed sections and a large footer; and an editor-style app shell (built in the first signed-in slice) for forums, projects and reports.
- Until accounts exist, Sign in is hidden or marked coming soon; it must never be a dead link.

### Marketing app and Home (Cinematic direction, chosen via prototype)
- A marketing app owns the public, signed-out pages: Home and Toolbox.
- Home sections in order: hero (full-bleed reel behind; version badge; headline "Axcenity Engine." plus the rotating line; one-line pitch; Download and Docs CTAs; reel controls bottom right); sticky-scroll feature pillars (text scrolls on the left, one large media stage on the right swaps per pillar; on phones each pillar's media sits inline); workflow strip with oversized outlined numerals; stat band (Free, Rust, 3 OS, Alpha); Toolbox banner; coming-soon community row (Forums, Showcases, Projects); giant final CTA; four-column footer.
- The rotating headline lives in a box sized to its longest phrase at each breakpoint, so changing between one-line and two-line phrases never moves content below.
- All Home copy, links and media references live in a Python content module that the template loops over.
- Download links to the engine repository's Releases list (not "latest": every release is a prerelease, so latest doesn't resolve). Docs links to the Hub's documentation site (`/docs/`); until that ships, it links to the engine repository's documentation folder.
- Feature media slots are picture/video slots with captions. Editor and Blocks + Luau slots are animated recreations built from the editor's real UI code (palette, panel names and layout, node styling, Luau highlighting), captioned illustrative. The Renderer slot uses the real 2560×1440 ray-traced capture from the purpose-built engine showcase scene (with its same-camera graybox capture as the before frame for the reel's Scene 2 wipe). The Terrain slot shows a crisp drawn stand-in: the existing terrain capture is deliberately excluded because its stylised trees and flat-colour ground don't represent the terrain toolkit, and it's replaced only once a capture shows decent trees and textures. The engine's 480×270 test references are never upscaled into the page.
- Copy is honest: the engine is alpha, scripting is Luau, and drawn visuals are never presented as engine captures.

### Showcase reel
- Vanilla JavaScript: Canvas 2D for the viewport, DOM/SVG for panels, no dependencies.
- Native ES modules under the marketing static area: an entry module (mounting and controls), a timeline module (master clock, scene table, seek), an easing module (expo-out, spring, interpolation), a canvas module (devicePixelRatio scaling capped at 2, resize handling), and one module per scene.
- The scene contract is a pure function of time: each scene exports its start, its duration and render(context, time, size). Play, pause and scrub only set the clock. This is the Remotion porting seam: one scene maps to one sequence, and compact mode becomes a prop.
- Storyboard (~26 s): Scene 1 (0–4 s) boot and multi-monitor workspace, kinetic type and panels snapping into an undocked layout with springs; Scene 2 (4–8 s) the Toolbox opened from the Assets pane, a texture search, and a result dragged onto a part; Scene 3 (8–12 s) the Animation pane keying a clip on the default humanoid's bones with Record, then playing it back; Scene 4 (12–16 s) graybox to lit PBR wipe with ray-traced reflections and AO; Scene 5 (16–20 s) terrain displacement then staggered foliage scatter; Scene 6 (20–24 s) When touched → Spawn decal blocks (the engine's real block names) wired up with their real Luau translation typing out (`part.Touched:Connect(function(otherPart) … workspace:SpawnDecal(…))`); 24–26 s the logo lockup. Each scene starts where the last one ended, and the loop's last frame flows into its first with no visible reset.
- Visual fidelity: palette from the editor theme, Luau colours from the editor's syntax highlighter, node and wire styling from the editor's node graph, real block names from the blocks runtime, and terrain and scatter UI cues from the editor's terrain and scatter panes. The renderer's real features back the Scene 4 claims (hardware ray-traced reflections, AO, GI, shadows; path tracer).
- Compact mode below ~640 px: same timeline and aspect ratio; the viewport plus one docked panel, larger type, fewer Luau lines, shorter labels; from Scene 2 the viewport's place widens to show each scene's pane on its own.
- Playback: autoplay and loop only while at least ~30% is visible; pause when off screen or the tab is hidden. With prefers-reduced-motion it doesn't autoplay and shows the lockup frame with a visible Play button. Controls: play/pause, scrubber with a tick per scene, Space and ←/→. Controls fade in on hover or focus and stay visible on touch. The canvas is aria-hidden with a visually hidden text description; the controls are real labelled buttons and a range input.

### Toolbox page
- A compact product page in the marketing shell: hero line, the three core features, two or three real screenshots captured by running the Toolbox locally, a "run it locally" block with its uv commands, and a GitHub link. It uses the Toolbox's panel styling inside, for visual continuity.
- The Toolbox's code stays in its own repository for now. Porting its catalog, packs and providers apps into the Hub (mounted under the toolbox path, sharing Hub accounts) is a later slice.

### Download page (next slice after the first)
- Server-side fetch of the engine repository's release list through the GitHub REST API (no token needed for public data), choosing the newest non-draft release (prereleases included, clearly marked alpha), with ETag conditional requests and roughly hourly caching. Assets are grouped by OS, the visitor's platform is highlighted, and size, date and the per-asset SHA-256 digest GitHub provides are shown. On failure it falls back to cached data, then to a plain link to GitHub Releases.

### Documentation
- A documentation app serves the engine's guide and API reference at `/docs/` in the marketing shell, so the Hub doesn't depend on GitHub's rendering of the engine's Markdown.
- The engine repository's `documentation/` folder is the source of truth. A management command copies it (Markdown and diagrams) into a committed snapshot and records the engine commit; pages render from the snapshot only, and text fixes are made in the engine and re-synced.
- Markdown is rendered server-side (markdown-it-py, raw HTML off) with Luau highlighted by Pygments in the editor's syntax colours. Relative links are rewritten to Hub URLs, and a test checks every link and image.
- Layout: a sidebar from the docs' table of contents, the article at a readable measure, an "On this page" rail, previous/next, a "View source on GitHub" link per page, status badges and the site's Alpha notice. API pages get member tables and a filterable index; search covers titles, headings and API members.
- The engine's diagrams are labelled as diagrams (illustrative), never as captures.

### Accounts, GitHub and later slices
- django-allauth for registration, login, logout and password recovery, plus its GitHub provider. Start with an OAuth App and no scopes (public data only); move to a GitHub App if private-repository access is confirmed as needed.
- Email: Django's console backend in development and locmem in tests; a provider (Resend or Postmark through django-anymail) once a domain is owned. SendGrid is dropped because its free plan is retired.
- Spam protection: a honeypot plus server-side limits first; Cloudflare Turnstile on signup, password reset and any anonymous form.
- Posting and creation limits (5 projects per user; 5 posts per day; 5 comments per minute; 1 showcase per day; 5 bug reports per day) are enforced as database count checks in model and service logic, not with a cache-backed rate-limit library.
- Models per the proposal: User/Profile, Project (owner, repository info), ProjectMembership (user–project with role: Owner, Maintainer, Viewer), Showcase, Tag (many-to-many with showcases), ForumPost, Comment, BugReport (status with permitted transitions), Report, ModerationAction (recorded admin actions).
- Access: members-only views require login; anything the caller doesn't own or can't see returns 404, never 403; every write is CSRF protected, including HTMX.
- File uploads go through Django's storage setting so that R2 later is a configuration change only.

### Public projects, reviews and report photos (added 2026-11-30)
- A project is private (team only) unless an Owner marks it public. A public project's page is open to everyone, signed out included, and listed in a public directory with search, sort and pages. It never shows the setup, the webhook, the team's controls or GitHub calls; it shows the repository link only while GitHub reports the repository public and not deleted.
- Reviews: 1–5 stars and a written review, one per member per public project, editable and deletable by its author, never by the project's own team. They're members' content: moderated (hidden, removed, restored), reportable, refused while restricted, and five new reviews a day at most. Anyone who can see the page reads them.
- Bug reports and feedback about a public project may come from any verified member; they stay private to the sender, the project's Owners and Maintainers, and admins.
- Report photos: up to 4 per report and 4 per comment, at most 24 per report; PNG, JPEG or WebP up to 5 MB, checked by their bytes, then re-encoded as WebP by Pillow (upright, no metadata). They're kept in private storage outside the public media folder and served only through a view that applies the report's own visibility rule.

### Community and the Account Center (added 2026-12-01)
- The app shell frames two areas, named in its top bar, each with its own rail. **Community** (public): the public projects directory and each public project's page (Phase 18B's page is its about page; no README is fetched), forums, showcases and guides; writing in them still needs a verified account. **Account Center** (members only): Account settings (profile, email, password, two-factor, connected accounts, API tokens), the member's own projects and their team pages, bug reports, notifications and, for moderators, moderation. The bar links both areas; the Account Center's only for a signed-in member.
- Guides: a title, a one-line summary, a topic from a fixed list and a Markdown body (CommonMark, tables, strikethrough; raw HTML off; images not allowed; links only to http(s), mailto and the Hub's own paths; Luau code highlighted like the docs). **Official** guides are written by staff holding a dedicated permission and badged as Axcenity's; **community** guides are written by verified, unrestricted members, at most three new a day. Both are members' content: authors alone edit or delete their own (others 404), reportable, on the moderation queue, hidden and removed ones seen by staff only.

### The Toolbox's chrome and forum attachments (added 2026-12-01)
- The app shell's sidebar is the Toolbox's (the same classes and the same saved choice), for both areas. The scroll ruler and the faint mark appear on the app shell, the marketing pages and the docs; the marketing pages' ruler shows only where it leaves their 1400px column clear. The Toolbox's sidebar drops its Account row.
- A forum post carries at most four attachments. Photos follow the bug reports' rules (checked by their bytes, remade as WebP with no metadata). Files are text only (`.md`, `.markdown`, `.luau`, `.lua`, `.txt`, at most 256 KB, UTF-8), only ever sent as plain-text downloads, with a highlighted preview on the post. All are kept in private storage and sent only to those who may see the post.

### Integrations for superusers (added 2026-12-02)
- `/integrations/` (Account Center → Site → Integrations), active superusers only (others 404), after a fresh re-authentication. Turnstile's keys and the email provider (SendGrid, Mailgun, Postmark, Brevo or any SMTP server, all over SMTP) with its From address. Secrets are encrypted with `SITE_SECRET_KEYS` (Fernet; derived from the secret key in development only) and never rendered. What's saved wins over the environment's variables; removing it falls back to them.

### Game servers (added 2026-12-03)
- The servers run on a Pterodactyl panel (MIT) and its Wings nodes, driven headless: the Hub calls the panel's Application API (users, who owns what) and Client API (state, usage, power, commands, the console's token) with two keys of one panel administrator, set on the Integrations page or in `PTERODACTYL_*`. Members never see the panel or a key. Each member gets a panel user (external id `hub-<pk>`, a random password nobody is told), made on their first visit, or an existing one with their email adopted (never an administrator's). The Hub checks ownership with the panel on every request; anyone else's server is a 404. The console's socket goes from the browser straight to Wings, which must allow the Hub's origin. Servers are made on the panel, not in the Hub.

### Hosting (added 2026-12-08)
- One Ubuntu 24.04 VPS (OVH) runs the Hub (gunicorn behind nginx, SQLite, the database cache), Pterodactyl's panel and Wings, each on its own HTTPS name. `deploy/vps/` sets it up in order and `docs/hosting.md` is the runbook. This settles "the production hosting target" from the open questions.

### Testing
- pytest and pytest-django. Every test runs offline; an autouse guard blocks network access and external HTTP is mocked with the responses library.
- First slice: tests that pages return 200, every nav and content link resolves, every referenced media file exists, the theme and colour rules hold (ported theme tests), and the reduced-motion and no-JavaScript fallback markup is present.
- About five Playwright smoke tests (pytest-playwright, installed through uv) marked as browser tests: the reel mounts with no console errors; play/pause toggles; ←/→ jump scenes; reduced motion shows the lockup and doesn't autoplay; a phone-width viewport has no horizontal scroll. Day to day the fast suite runs without the browser marker.
- Later slices use TDD for at most three key behaviors per phase, listed in the plan (drawn from limits, ownership, roles, unique names, status transitions, admin permissions, API access and GitHub failure handling). Everything else gets tests written alongside the code.

## Out of Scope

From the proposal: advanced legal dispute management, independent repository hosting, Cloudflare R2 (designed for, not built), monetisation, and asset or marketplace features beyond the Toolbox's existing ones.

For the first slice specifically: accounts, GitHub sign-in, projects, forums, showcases, reports, moderation, the REST API, the API-backed download page and porting the Toolbox are later slices. No real email sending, Turnstile or Cloudflare until a domain is owned. No MP4 export of the reel (only a Remotion-ready structure). No JavaScript unit tests, and no pixel-comparison screenshot tests.

## Further Notes

- Reference repositories are read-only: the engine and the Toolbox. Assets and code patterns are copied into the Hub, never edited at the source. The engine showcase scene lives as its own engine project in the user's engine-projects folder.
- The four engine sites (Unity, Unreal, s&box, Godot) are design inspiration only. No code, assets or branding are copied.
- Prototype fixes to carry into the build: a longer, truly seamless loop; no grainy or upscaled images; an animated, engine-faithful workspace recreation in place of the static docs diagram; a fixed-height rotating headline.
- The canonical engine repository is the Axcenity Studios organisation's; the engine README's Releases link names an older account but redirects there.
- Open questions from the research, to settle before the slices they affect: whether GitHub is a sign-in method or only an account link; whether private repos are needed; whether the download page shows the newest prerelease (assumed yes, with an alpha banner); the production hosting target; when the domain gets bought; whether any write form is truly anonymous; and whether MySQL is a course requirement.
- The proposal's workflow "Browse Documentation Information" (public, no authentication) is covered by the documentation site (`/docs/`, plan Phases 6B–6C).
