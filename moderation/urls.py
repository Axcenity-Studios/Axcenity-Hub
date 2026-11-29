"""Moderation URLs (namespace "moderation"). Members by username under members/; content by
its kind and pk. The fixed paths and members/ come first: members/<username>/ would
otherwise read as content of kind "members"."""

from django.urls import path

from . import views

app_name = "moderation"

urlpatterns = [
    path("", views.QueueView.as_view(), name="queue"),
    path("log/", views.LogView.as_view(), name="log"),
    path("standing/", views.StandingView.as_view(), name="standing"),
    path("members/<str:username>/", views.MemberView.as_view(), name="member"),
    path("members/<str:username>/warn/", views.WarnView.as_view(), name="warn"),
    path("members/<str:username>/restrict/", views.RestrictView.as_view(), name="restrict"),
    path("members/<str:username>/lift/", views.LiftView.as_view(), name="lift"),
    path("<slug:kind>/<int:pk>/", views.ContentView.as_view(), name="content"),
    path("<slug:kind>/<int:pk>/act/", views.ContentActView.as_view(), name="act"),
    path("<slug:kind>/<int:pk>/warn/", views.ContentWarnView.as_view(), name="content_warn"),
]
