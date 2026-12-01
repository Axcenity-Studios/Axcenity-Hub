"""Demo guides for trying the guide list's search, filters, sorting and pages on a development
server: a member may publish only three guides a day, so a second page can't be reached by
hand.

    uv run python manage.py seed_guide_demo

Creates 24 community guides (two pages) by the team demo's members (`seed_team_demo`'s
alice, bob, cara, dan, dana and erin, made here too if they don't exist yet, with the same
published password), across every topic, backdated from two days to about seven weeks ago,
so every demo member can still write guides today.

No official guides: those need a member holding `guides.publish_official`, and the demo
members get no staff, group or permission. Write one as a superuser (docs/architecture/guides.md).

It refuses to run unless DEBUG is on and never changes an account or a guide that already
exists: running it again changes nothing. Nothing is deleted.
"""

from datetime import timedelta

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from guides import services
from guides.models import Guide, Topic
from projects.management.commands.seed_team_demo import DEMO_PASSWORD, MEMBERS

LUAU = """```luau
local part = script.Parent

part.Touched:Connect(function(otherPart)
    workspace:SpawnDecal(otherPart.Position)
end)
```"""

SUBJECTS = (
    ("Your first place", Topic.GETTING_STARTED, "Open the editor, make a place and test it with F5."),
    ("Snapping parts into a wall", Topic.BUILDING, "Line parts up with snapping and the transform gizmo."),
    ("Spawning decals on touch", Topic.SCRIPTING, "Read the Luau that When touched → Spawn decal makes."),
    ("When touched → Spawn decal", Topic.BLOCKS, "Wire two logic blocks, then test it with F5."),
    ("Lighting a hall for ray tracing", Topic.RENDERING, "Place lights so reflections and AO read well."),
    ("Rolling hills from a flat grid", Topic.TERRAIN, "Raise terrain, then scatter foliage onto it."),
    ("A walk cycle in the Animation pane", Topic.ANIMATION, "Key a clip with Record and play it back."),
    ("Textures from the Toolbox", Topic.ASSETS, "Find a free texture and drop it onto a part."),
)  # fmt: skip
VARIANTS = ("", " (part two)", " (revisited)")
BODY = """# {title}

A demo guide made by `seed_guide_demo` to try the guide list's search, filters and pages.
The engine is in alpha, so details may change.

## What you'll do

- {summary}
- Check the result in a play test (**F5**).

## The script

The logic blocks **When touched → Spawn decal** translate to this Luau:

{luau}

| Step | Where |
|---|---|
| Wire the blocks | The Logic pane |
| Read the Luau | The script tab |

More in the docs: [scripting](/docs/learn/scripting/).
"""


class Command(BaseCommand):
    help = "Create demo guides for trying the guide list (development only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_guide_demo runs only with DEBUG on (a development server).")
        User = get_user_model()
        people = []
        for username, display_name in MEMBERS.items():
            user = User.objects.filter(username__iexact=username).first()
            if user is None:
                user = User.objects.create_user(username, f"{username}@example.com", DEMO_PASSWORD)
                EmailAddress.objects.create(
                    user=user, email=user.email, primary=True, verified=True
                )
                user.profile.display_name = display_name
                user.profile.save(update_fields=["display_name"])
                self.stdout.write(f"Created {username}")
            people.append(user)

        now = timezone.now()
        made = index = 0
        for variant in VARIANTS:
            for subject, topic, summary in SUBJECTS:
                title = f"{subject}{variant}"
                author = people[index % len(people)]
                age = timedelta(days=2 + index * 2, hours=index)
                index += 1
                if Guide.objects.filter(author=author, title=title).exists():
                    continue
                # Written straight to the database: the three-a-day limit is for members
                # writing by hand.
                guide = Guide(
                    author=author,
                    title=title,
                    summary=summary,
                    topic=topic,
                    body=BODY.format(title=title, summary=summary, luau=LUAU),
                    slug=next(
                        slug
                        for slug in services.slug_candidates(title)
                        if not Guide.objects.filter(slug=slug).exists()
                    ),
                )
                guide.full_clean()
                guide.save()
                Guide.objects.filter(pk=guide.pk).update(created=now - age)
                made += 1
        if made:
            self.stdout.write(self.style.SUCCESS(f"Created {made} demo guides"))
        else:
            self.stdout.write("The demo guides already exist: left as they are")
