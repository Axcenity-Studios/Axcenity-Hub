"""API URLs (namespace "api"), mounted at /api/v1/.

Projects are the Hub's (api.views); the library and packs are the Toolbox's, in its own
apps (catalog.api, packs.api), on the same token sign-in and throttles.
"""

from django.urls import path

from catalog import api as library
from packs import api as packs

from . import views

app_name = "api"

urlpatterns = [
    path("projects/", views.ProjectListAPI.as_view(), name="project_list"),
    path("projects/<slug:slug>/", views.ProjectDetailAPI.as_view(), name="project_detail"),
    path("library/", library.LibraryAPI.as_view(), name="library_list"),
    path("library/<int:pk>/", library.LibraryEntryAPI.as_view(), name="library_entry"),
    path("packs/", packs.PackListAPI.as_view(), name="pack_list"),
    path("packs/<int:pk>/", packs.PackDetailAPI.as_view(), name="pack_detail"),
    path("packs/<int:pk>/export/", packs.PackExportAPI.as_view(), name="pack_export"),
]
