from django.contrib import admin

from .models import PanelAccount


@admin.register(PanelAccount)
class PanelAccountAdmin(admin.ModelAdmin):
    list_display = ["user", "panel_user_id", "linked_at"]
    search_fields = ["user__username", "user__email"]
    readonly_fields = ["linked_at"]
    raw_id_fields = ["user"]
