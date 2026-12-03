"""Integrations URLs (namespace "integrations"): superusers only."""

from django.urls import path

from . import views

app_name = "integrations"

urlpatterns = [
    path("", views.IntegrationsView.as_view(), name="index"),
    path("turnstile/", views.TurnstileView.as_view(), name="turnstile"),
    path("email/", views.EmailView.as_view(), name="email"),
    path("email/test/", views.EmailTestView.as_view(), name="email_test"),
    path("pterodactyl/", views.PterodactylView.as_view(), name="pterodactyl"),
]
