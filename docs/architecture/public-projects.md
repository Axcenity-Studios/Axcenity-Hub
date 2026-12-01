# Public projects, the directory and reviews

Read this before touching `Project.is_public`, `projects/reviews.py`, `projects/listing.py`,
the public page or the directory. Teams, roles and repositories:
[projects.md](projects.md). The pages: [../frontend/projects.md](../frontend/projects.md#public-pages).

| Module | Does |
|---|---|
| `models.Project.is_public` | Private (the team only) by default; an Owner's choice (`Action.PUBLISH`) |
| `models.ProjectQuerySet` | `public()`, `viewable_by(user)` (public ones and the user's own; visitors public only), `with_review_stats()` (`review_count`, `review_average`, published reviews only) |
| `models.Review` | One member's 1–5 stars and words (≤ 2,000) on a project; `state` (moderation); `GenericRelation` to its reports |
| `reviews.py` | `refusal`, `own_review`, `limit_message`, `save_review`, `delete_review`, `ReviewRefused` |
| `listing.py` | The directory's `Listing`: search name and description; Newest, Name, Top rated, Most reviewed |
| `views.py` | `public_context`, `review_context`, `public_repository`; `ProjectExploreView`, `ReviewView`, `ReviewDeleteView`; `ProjectDetailView` picks the page |

## Who sees what

| | The team | A member outside it | A visitor |
|---|---|---|---|
| A private project's page | the members' page | **404** | sent to sign in (as for a project that doesn't exist) |
| A public project's page | the members' page, plus Reviews | the public page | the public page |
| Every other project URL (edit, team, repository, setup, webhook) | by role | **404** | sent to sign in |
| The directory (`/projects/explore/`) | ✓ | ✓ | ✓ |

- **The public page** (`projects/public.html`) shows the name, description, the "Public
  project" tag and the alpha note, the repository, reviews, and, for a signed-in member, Report a
  bug and Send feedback. Never the setup checklist, the webhook, the team or its controls, and
  it never calls GitHub (no member token is used for someone outside the team).
- **The repository** is shown only while GitHub last reported it public and not deleted
  (`public_repository`: `private=False`, `deleted_on_github=False`); otherwise "This
  project's source isn't public." Linking needs a public repository already (the no-scope
  OAuth App), so this guards a repository made private or deleted after linking.
- **Visibility** is on the Owner's edit and create forms (`ProjectForm.is_public`); a
  Maintainer's form (`DescriptionForm`) has no such field, so a posted one is ignored.
  Making a project private closes its page to outsiders at once; its reviews stay, shown to
  the team.
- `explore` is a reserved slug, with `new` and `hooks`.

## Reviews

| Rule | Where |
|---|---|
| Verified and unrestricted members (`ensure_can_contribute`) | `save_review`; the views' `VerifiedEmailRequiredMixin` |
| Public projects only; never by the project's team, in any role | `refusal`, re-read under the project's row lock |
| One per member per project; posting again changes it (`edited_at`) | `save_review`; the database (`projects_one_review_per_member`) |
| 1–5 stars, 1–2,000 characters after trimming | `ReviewForm`; `save_review`; the database (`projects_review_score_1_to_5`) |
| 5 new reviews a day (rolling 24 hours, changes don't count) | `save_review` under `lock_member` with `next_allowed` |
| Moderated content: hidden and removed reviews are staff's only, drop out of counts and averages, and their author can't change, delete or replace them | `ModeratedQuerySet`; `refusal` |
| Reportable as `review` (by anyone but its author, the project's team included) while its project is public | `reports.targets` |
| Deleted by their author while published; with their project or the author's account | `delete_review`; `CASCADE` |

The page shows the newest 50 reviews the visitor may see (`REVIEWS_SHOWN`), the published
average to one decimal and count, and for a member outside the team the form, prefilled with
their review, or the reason they can't review (moderated). The team's page shows Reviews
with a note in place of the form, once the project is public or has reviews.

## Bug reports and feedback from outside the team

Any verified member may send a bug report or feedback about a public project
(`reports.bugs.reportable_projects`: `viewable_by`). The form lists the member's own
projects and adds a public one when opened about it (`?about=<slug>`, `&kind=bug` or
`feedback`, the public page's buttons). Who sees and handles the report is unchanged
([reports.md](reports.md#bug-reports)): the sender, the project's Owners and Maintainers,
and admins.

## Not changed

The REST API still shows a member only their own projects ([api.md](api.md)); public
projects aren't in it. Reviews send no notifications.

## Tests

`tests/test_projects_public.py`.
