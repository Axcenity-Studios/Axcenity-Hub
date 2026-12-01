"""Guide URLs (namespace "guides"). Guides are addressed by their slug."""

from django.urls import path

from . import views

app_name = "guides"

urlpatterns = [
    path("", views.GuideListView.as_view(), name="list"),
    path("new/", views.GuideCreateView.as_view(), name="create"),
    path("<slug:slug>/", views.GuideDetailView.as_view(), name="detail"),
    path("<slug:slug>/edit/", views.GuideEditView.as_view(), name="edit"),
    path("<slug:slug>/delete/", views.GuideDeleteView.as_view(), name="delete"),
]
