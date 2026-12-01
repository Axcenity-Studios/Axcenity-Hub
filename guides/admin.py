"""Admin: guides, for looking up. Changing others' content, its official mark and its
moderation state is the services' and moderation's (which records every action), so the
admin is read-only. Who may publish official guides is the `guides.publish_official`
permission, granted to a member or a group under Users."""

from django.contrib import admin

from .models import Guide


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ["title", "author", "topic", "official", "state", "created", "edited_at"]
    list_filter = ["official", "topic", "state"]
    search_fields = ["title", "slug", "summary", "author__username"]
    readonly_fields = [
        "author", "title", "slug", "summary", "topic", "body", "official", "state", "created",
        "edited_at",
    ]  # fmt: skip

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
