"""A member's account on the game-server panel (docs/architecture/servers.md).

The panel (Pterodactyl) keeps the servers; the Hub keeps only which panel user is which
member. The panel user's external id is `hub-<member pk>`, so the link can be found again
from either side.
"""

from django.conf import settings
from django.db import models


class PanelAccount(models.Model):
    """The panel user that holds a member's game servers."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="panel_account"
    )
    panel_user_id = models.PositiveIntegerField(unique=True)
    linked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "panel account"

    def __str__(self) -> str:
        return f"Panel user {self.panel_user_id} for member {self.user_id}"
