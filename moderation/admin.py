"""Admin: the moderation log, read-only. Moderators act on the Hub's own pages
(moderation.services), so every action is recorded; nothing here adds, changes or deletes
an entry, for superusers too."""

from django.contrib import admin

from .models import ModerationAction


@admin.register(ModerationAction)
class ModerationActionAdmin(admin.ModelAdmin):
    list_display = ["created", "actor_name", "kind", "target_label", "member_name"]
    list_filter = ["kind"]
    search_fields = ["actor_name", "member_name", "target_label", "reason"]
    readonly_fields = [
        "kind", "actor_name", "member_name", "content_type", "object_id", "target_label",
        "from_state", "to_state", "reason", "until", "created",
    ]  # fmt: skip
    exclude = ["actor", "member"]
    actions = None

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
