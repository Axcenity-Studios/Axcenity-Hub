"""Game servers URLs (namespace "servers"): members with a verified email address."""

from django.urls import path

from . import views

app_name = "servers"

urlpatterns = [
    path("", views.ServerListView.as_view(), name="list"),
    path("<str:identifier>/", views.ServerDetailView.as_view(), name="detail"),
    path("<str:identifier>/power/", views.PowerView.as_view(), name="power"),
    path("<str:identifier>/command/", views.CommandView.as_view(), name="command"),
    path("<str:identifier>/console/", views.ConsoleView.as_view(), name="console"),
]
