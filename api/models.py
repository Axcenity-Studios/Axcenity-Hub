"""API tokens: a member's keys for the REST API (`Authorization: Token <key>`).

Only a key's SHA-256 is stored, with its first characters (`prefix`) so the member can tell
their tokens apart. The key itself is shown once, when it's made (api.tokens.create_token),
and can't be shown again. A member has at most `ApiToken.LIMIT_PER_MEMBER` tokens; revoking
one deletes it.
"""

from django.conf import settings
from django.db import models


class ApiToken(models.Model):
    """One of a member's API tokens, by the digest of its key."""

    LIMIT_PER_MEMBER = 10
    NAME_MAX = 60

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="api_tokens"
    )
    name = models.CharField(max_length=NAME_MAX, help_text="What the member uses it for.")
    prefix = models.CharField(
        max_length=16, help_text="The key's first characters, to tell it apart."
    )
    digest = models.CharField(max_length=64, unique=True, editable=False)
    created = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created", "-pk"]
        verbose_name = "API token"

    def __str__(self) -> str:
        return f"{self.name} ({self.prefix}…)"
