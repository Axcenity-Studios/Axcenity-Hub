"""Admin: notifications, for looking up. They're written by the Hub only."""

from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["created", "recipient", "kind", "text", "read_at"]
    list_filter = ["kind"]
    readonly_fields = ["recipient", "kind", "text", "url", "created", "read_at"]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False
