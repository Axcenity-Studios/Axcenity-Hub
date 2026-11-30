"""API URLs (namespace "api"), mounted at /api/v1/."""

from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("projects/", views.ProjectListAPI.as_view(), name="project_list"),
    path("projects/<slug:slug>/", views.ProjectDetailAPI.as_view(), name="project_detail"),
]
