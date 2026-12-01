"""Guides: how to build things with the engine, in Markdown.

- Anyone may browse guides and open one; only its author may edit or delete it. Everyone
  else (another member, a staff member who isn't the author, a signed-out visitor) is shown a
  404, never a 403: `Guide.objects.authored_by(user)` is the only way the edit and delete
  views find a guide.
- **Official** guides are badged as Axcenity's. Only members holding
  `guides.publish_official` may mark one official (guides.services); every other guide is a
  community guide.
- Writing and editing need a verified, unrestricted member; a member may publish three
  guides a day (guides.services).
- A guide's address is its slug, made from its title when it's published and kept when the
  title changes, so a shared link keeps working.
- The body is Markdown, rendered when shown by guides.markdown (the safety boundary); the
  HTML is never stored.
- Guides carry a moderation state (reports.moderation): hidden and removed ones are seen by
  staff only.
"""

from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.core.validators import MaxLengthValidator
from django.db import models
from django.urls import reverse

from reports.moderation import ModeratedQuerySet, Visibility

from . import markdown

PUBLISH_OFFICIAL = "guides.publish_official"


class Topic(models.TextChoices):
    """The fixed list of topics a guide is filed under (the docs' Learn section's)."""

    GETTING_STARTED = "getting-started", "Getting started"
    BUILDING = "building", "Building"
    SCRIPTING = "scripting", "Scripting (Luau)"
    BLOCKS = "blocks", "Logic blocks"
    RENDERING = "rendering", "Rendering and lighting"
    TERRAIN = "terrain", "Terrain"
    ANIMATION = "animation", "Animation"
    ASSETS = "assets", "Assets and the Toolbox"
    PUBLISHING = "publishing", "Publishing"


class GuideQuerySet(ModeratedQuerySet):
    def authored_by(self, user) -> "GuideQuerySet":
        """The guides `user` wrote, the only ones they may change (none for a visitor)."""
        if not getattr(user, "is_authenticated", False):
            return self.none()
        return self.filter(author=user)


class Guide(models.Model):
    """A guide: a title, a one-line summary, a topic and a Markdown body."""

    TITLE_MAX = 120
    SUMMARY_MAX = 200
    BODY_MAX = 20_000
    SLUG_MAX = 80
    RESERVED_SLUGS = frozenset({"new"})

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="guides"
    )
    title = models.CharField(max_length=TITLE_MAX)
    slug = models.SlugField(max_length=SLUG_MAX, unique=True, editable=False)
    summary = models.CharField(max_length=SUMMARY_MAX)
    topic = models.CharField(max_length=20, choices=Topic.choices)
    # A TextField's max_length binds only forms; the validator binds full_clean (the services).
    body = models.TextField(max_length=BODY_MAX, validators=[MaxLengthValidator(BODY_MAX)])
    # Set by guides.services only, for holders of PUBLISH_OFFICIAL.
    official = models.BooleanField(default=False, editable=False)
    created = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(null=True, blank=True, editable=False)
    # Set by moderation only (reports.moderation).
    state = models.CharField(
        max_length=10, choices=Visibility.choices, default=Visibility.VISIBLE, editable=False
    )
    # A guide's reports go with it.
    reports = GenericRelation("reports.Report", related_query_name="guide")

    objects = GuideQuerySet.as_manager()

    class Meta:
        ordering = ["-created", "-pk"]
        indexes = [models.Index(fields=["author", "created"], name="guide_author_created")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(state__in=Visibility.values), name="guides_state_valid"
            ),
        ]
        permissions = [("publish_official", "Can publish official guides")]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("guides:detail", kwargs={"slug": self.slug})

    def is_author(self, user) -> bool:
        """Whether `user` wrote this guide (False for a signed-out visitor)."""
        return getattr(user, "is_authenticated", False) and user.pk == self.author_id

    def rendered_body(self) -> str:
        """The body as safe HTML (guides.markdown)."""
        return markdown.render(self.body)
