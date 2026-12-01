# The project pages

Read this before changing `templates/projects/`, `projects/setup.py`, `static/js/projects.js`
or the `.pj-*` classes. The rules behind them (the limit, permissions, webhooks):
[../architecture/projects.md](../architecture/projects.md). They sit in the app shell
([app-shell.md](app-shell.md)).

| Template | Page |
|---|---|
| `projects/list.html` | `/projects/`: the member's invitations, then a card per project they're in, or the empty state |
| `projects/detail.html` | `/projects/<slug>/`: the role tag, Team link, the setup checklist (Owners), then the repository panel |
| `projects/members.html` | `/projects/<slug>/members/`: the team, and for Owners the controls, pending invitations and the invite form |
| `projects/member_suggestions.html` | The invite field's suggestions (`/projects/<slug>/members/search/?q=`), shown by `projects.js` |
| `projects/form.html`, `confirm_delete.html` | New, edit and delete |
| `projects/public.html` | `/projects/<slug>/` for anyone outside the team of a public project ([below](#public-pages)) |
| `projects/explore.html`, `partials/explore_list.html` | `/projects/explore/`: the directory of public projects |
| `projects/partials/reviews.html` | Reviews (`#reviews`), on the public page and the team's |

Every word is in `projects/strings.py` (copy as data). The app shell already sets `copy`, so
these pages get theirs as `text`.

## Roles on the pages

Each page shows a member only what their role may do (`can` in the project page's context,
from `models.PERMISSIONS`): Edit for Owners and Maintainers, Delete, the setup checklist,
Unlink and the webhook for Owners, Refresh for Owners and Maintainers. A Viewer, or a
Maintainer on a project with no repository, gets a plain repository panel ("An Owner links
it"). The role is a `.pj-tag` (`data-role-tag`) under the description and on each card;
cards of projects the member doesn't own show their role instead of setup progress. The count
("1 of 5 projects") counts owned projects only.

## The team page

- One row per member (`[data-members] > li[data-member][data-role]`): their avatar, name
  (and username when it differs), "(You)" and role tag. Owners get a compact role `<select>`
  (`h-8`, level with the small buttons; not `.app-field`'s full-size field) with "Change role"
  and, for others, "Remove": one row from `sm` up; on a phone the role control takes its own
  line and Remove the next. The wrapper isn't `.app-actions` (its forms are `display:
  contents`). The only Owner's own row has no role control.
- The panel's foot: "Leave project", or for the only Owner the reason they can't
  (`data-last-owner`).
- **The invite field's suggestions** (`projects.js`, the Team page for Owners only): as an
  Owner types two or more characters (150 ms after the last key; earlier requests aborted),
  the field fetches `member_search` and shows the list under its hint. It's a combobox
  (`role="combobox"`, `aria-expanded`, `aria-activedescendant`; options `role="option"`,
  `aria-selected` highlighted with `bg-control`): ↑/↓ move, Enter or a click chooses, Escape
  closes, a polite live region reads the count. Members already in the team or invited,
  yourself, and anyone already chosen ("Added") are tagged, `aria-disabled`, and can't be chosen.
- **Inviting several at once:** each chosen member becomes a chip under "Inviting · n"
  (`[data-inviting] [data-chip]`, above the field): photo or initial, name, username, and a ×
  ("Remove … from the invitation"); Backspace in the empty field removes the last. Each chip
  holds a hidden `username` input; the field clears for the next person; the button reads
  "Send 2 invitations". Up to 10. The wording comes from the form's `data-*` attributes
  (`strings.py`). Without JavaScript the field ("Usernames") takes comma-separated usernames.
- Owners also see **Pending invitations** (`[data-pending]`, each with Cancel) and **Invite a
  member** (`[data-invite]`: username and role).
- Everyone sees **Roles**: what each one may do (`strings.ROLE_NOTES`).
- The invitee's **Invitations** panel heads `/projects/` (`[data-invitations]`): the project,
  who invited them and as what, Accept (opens the project) and Decline.
- Every change is a POST form with redirects and messages; no JavaScript. Rows reuse the
  `.pj-panel`/`.pj-bar`/`.pj-tag` classes with Tailwind utilities (`.app-list` sets `padding: 0`
  outside the layers, so rows carry their own padding).

## The setup checklist

`projects.setup.setup_for(user, link)` turns the real records into four steps, each `done`,
`current`, `attention`, `waiting` or `off`:

| Step | Done when | Otherwise |
|---|---|---|
| 01 Link your GitHub account | the member has a GitHub link | `attention` when GitHub refused its token |
| 02 Link a repository | the project has a link | `attention` when GitHub reports it deleted |
| 03 Add the webhook on GitHub | `webhook_shown_at` is set (or a delivery arrived) | `off` without `GITHUB_WEBHOOK_SECRET` |
| 04 Wait for GitHub's first delivery | `first_webhook_at` is set | `off` likewise |

Only the first unfinished step is `current`; later ones wait. Progress is out of four always:
with webhooks off the setup is never complete ("2 / 4", "Live updates aren't available on this
Hub yet."), and step 3 tells a member their repository is still linked and refreshes hourly.
Only a development server (`DEBUG`) adds the operator's hint (set `GITHUB_WEBHOOK_SECRET`);
members of a hosted Hub never see the server's settings named. The view (`step_rows`) adds
each step's words and summary ("Linked as octocat.", "First delivery …").

- The checklist is a `<details id="setup">`: open until every available step is done, then
  folded to its bar ("Repository connected", the meter, "Show steps"). No JavaScript.
- A step's state is its tag, its numeral (solid for the current step, outlined otherwise) and
  an ink rule down its left edge; done steps' icon tiles turn ink. Never colour.
- The current step opens in place: the Connected accounts button, the link form, or the
  webhook step's **Show webhook settings**.
- **Showing the webhook's values** is `GET ?webhook=show#setup-webhook`: the view runs
  `services.webhook_settings` (an admin check with GitHub, recording `webhook_shown_at`),
  then shows GitHub's Add webhook form field by field (`strings.WEBHOOK_FIELDS`): payload URL,
  content type, secret, events. A refused check shows its reason in the step. A response
  carrying the secret is never cached (`add_never_cache_headers`). The secret never appears
  without `?webhook=show`.
- **Open GitHub's Add webhook page** links to `<repository>/settings/hooks/new` in a new tab.
- The payload URL is built on `HUB_PUBLIC_URL` when set (`views.payload_url`). When the
  URL's host is `localhost`, `127.0.0.1` or `::1`, the step warns that GitHub can't reach it,
  says to set `HUB_PUBLIC_URL` to an `https://` address GitHub can reach.

## Public pages

The rules: [../architecture/public-projects.md](../architecture/public-projects.md).

- **The public page** heads with Explore projects (back), the name, description, the
  "Public project" tag (`data-visibility="public"`) and the alpha note; a signed-in member
  gets Report a bug and Send feedback (`?about=<slug>&kind=…`) and a line saying those reach
  the Owners and Maintainers only. Then the repository panel (`data-public-repository`: name,
  default branch, last push, View on GitHub; or "This project's source isn't public"), then
  Reviews.
- **The team's page** adds a Public or Private tag beside the role, and Reviews at the foot
  once the project is public or has any.
- **Reviews** (`#reviews`): the average and count (the average's words in `sr-only`), each
  review (`article#review-<pk>[data-review][data-score]`) with avatar, name, five stars
  (`.rv-stars`, `role="img"`, "4 stars"), date, "(edited)", "Yours", a staff-only state tag,
  the text, and Report (or "Reported"). Then the form (stars as radios, the review; "Post
  review" or "Save review", with "Delete review" folded in a `.pj-help` disclosure), or the
  refusal, the sign-in line for visitors, or the team's note.
- **The directory** is a shared list ([lists.md](lists.md)): search and Sort by, the count,
  `.pj-cards` of public projects (slug chip, ★ average, name, description, review count,
  "Public repository"), the pager; "No public projects yet" or "No projects match".
- The rail's **Explore** item (`star`) and the Projects page's "Explore public projects"
  lead to it.

## Copy buttons

`static/js/projects.js` (on the project page, and the Team page for Owners): each `button.pj-copy[data-copy]` copies
the text of the element its `data-copy` names, then reads "Copied" (`data-copied`) for two
seconds. The buttons are `hidden` until the script shows them; without JavaScript the values
are plain selectable text.

## Each step's help

There's no separate guide page: the walkthrough lives in the checklist. Every step ends in a
`<details class="pj-help" data-help="<key>">` "Help with this step" (`strings.HELP_STEPS`).
Step 1's adds what the Hub can and can't do (`HELP_ACCESS`); step 4's adds every response
the webhook gives (`HELP_TROUBLE`, from `webhooks.Outcome`; a test keeps them in step), as a
table that stacks into blocks on a phone.

- **A first repository** (`views.first_repository`: none of the member's other projects has
  one): the current (or attention) step's help opens by itself, and "Before you start"
  (`HELP_BEFORE`, `data-help="before"`) heads the checklist, open until a step is done.
- **Later repositories**: every help is folded, and there's no "Before you start".
- The repository panel ends with what unlinking does (`HELP_UNLINK`).

## Icons

New line icons in `partials/icon.html`, each a motif (draws in when seen): `chain` (step 1),
`repo` (step 2, the repository panel), `hook` (step 3), `ping` (step 4), `guide` (the help); plain ones:
`copy`, `external`, `plus`, `check`, `folder`.

## The `.pj-*` classes

Monochrome tokens only, every `:hover` behind the hover gate. The bars use the Toolbox's
chips (`.tb-chip`, `.tb-chip-current`) inside `.pj-bar` (not `.tb-bar`, which the drawn
Toolbox restyles).

- `.pj-head`: title beside its actions (the shell's `.app-column` centres the page).
- `.pj-panel`, `.pj-bar`, `.pj-foot`, `.pj-tag` (`[data-state]`, `[data-complete]` invert it).
- `.pj-meter`: one segment per step, filled when done.
- `.pj-cards`, `.pj-card` (the title's link stretches over the card), `.pj-card-*`,
  `.pj-repo`, `.pj-progress`; `.pj-empty`, `.pj-preview`.
- `.pj-num`: Home's outlined numerals at step size. `.pj-steps`, `.pj-step[data-state]`,
  `.pj-step-head`, `.pj-step-title`, `.pj-step-summary`, `.pj-step-body`, `.pj-icon`.
- `.pj-fields`, `.pj-value`, `.pj-copy`: the webhook's values.
- `.pj-repo-body`, `.pj-repo-name`, `.pj-facts`: the repository panel.
- `.pj-help`, `.pj-help-body`, `.pj-help-title`, `.pj-before`: the help; `.pj-guide-list`,
  `.pj-table` (scrolls in its own box; stacks on a phone).
- `.rv-summary`, `.rv-stars`, `.rv-star-on` (ink, filled; the rest faint): reviews.
- Below 40rem: the checklist's progress wraps under its title, a step's tag sits by its icon,
  numerals shrink, each value takes its row, and a step's buttons wrap their words.

## Tests

`tests/test_projects_public.py` (the public page, the directory and reviews). `tests/test_projects_teams.py` (the pages per role, the team page, invitations on the list).
`tests/test_projects_setup.py` (the steps' states, the checklist at each stage, a real ping
completing it, the webhook values and copy markup, the local warning, the cards, each step's
help and when it opens). `tests/test_projects_browser.py` (`browser`): every page at 360 and
1280 px, dark and light: centred, nothing scrolls sideways or spills past its panel, the
current step's help open on a first repository, the copy button copies; the team pages (an Owner choosing a suggestion with the keyboard, a disabled one refused,
role controls level with their buttons, inviting through the form, the invitations panel and accepting, a Viewer's page without controls); screenshots in `screenshots/projects/` for review by eye.
