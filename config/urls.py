"""Root URLs. Each app has its own namespace."""

from django.contrib import admin
from django.urls import include, path

from accounts.urls import allauth_overrides
from config import errors, media

# Every error status renders the Hub's own page (config/errors.py).
handler400 = "config.errors.bad_request"
handler403 = "config.errors.permission_denied"
handler404 = "config.errors.page_not_found"
handler500 = "config.errors.server_error"
handler429 = "config.errors.too_many_requests"  # allauth's rate limits

urlpatterns = [
    path("admin/", admin.site.urls),
    # The Hub's account pages first, then allauth's (sign-in, sign-up, reset, two-factor).
    path("accounts/", include("accounts.urls")),
    path("accounts/", include(allauth_overrides)),
    path("accounts/", include("allauth.urls")),
    path("docs/", include("documentation.urls")),
    path("projects/", include("projects.urls")),
    path("forums/", include("forums.urls")),
    path("showcases/", include("showcases.urls")),
    path("guides/", include("guides.urls")),
    path("reports/", include("reports.urls")),
    path("moderation/", include("moderation.urls")),
    path("notifications/", include("notifications.urls")),
    path("integrations/", include("integrations.urls")),
    path("servers/", include("servers.urls")),
    path("api/v1/", include("api.urls")),
    # The Toolbox's apps (catalog, packs) under /toolbox/; /toolbox/ itself is marketing's.
    path("toolbox/", include("catalog.urls")),
    path("toolbox/", include("packs.urls")),
    # A development server's preview of each error page (a 404 when DEBUG is off).
    path(
        "errors/",
        include(([path("<slug:kind>/", errors.preview, name="preview")], "errors")),
    ),
    # Members' uploads, served by a development server only (config/media.py).
    path("media/<path:path>", media.development_media, name="media"),
    path("", include("marketing.urls")),
]
