"""Accounts URLs (namespace "accounts"). allauth's own pages are mounted beside these at
/accounts/ under its un-namespaced names (account_login, account_signup, ...)."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("verify-email/", views.VerifyEmailView.as_view(), name="verify_email"),
    # An account the Toolbox import made: add and verify an address before anything else.
    path("add-email/", views.AddEmailView.as_view(), name="add_email"),
    # API tokens: the list and form; POST only: make one (after re-authenticating), revoke one.
    path("tokens/", views.TokensView.as_view(), name="tokens"),
    path("tokens/new/", views.TokenCreateView.as_view(), name="token_create"),
    # GET: confirm; POST: a new key for the token (after re-authenticating), shown once.
    path("tokens/<int:pk>/rotate/", views.TokenRotateView.as_view(), name="token_rotate"),
    path("tokens/<int:pk>/revoke/", views.TokenRevokeView.as_view(), name="token_revoke"),
]

# Replace allauth's own pages (same URLs and names), mounted ahead of allauth's URLs in
# config/urls.py: the email page (status and resend only, accounts.views.EmailView), the
# connections page, and the GitHub start, which only ever links (never signs in).
allauth_overrides = [
    path("email/", views.EmailView.as_view(), name="account_email"),
    path("3rdparty/", views.ConnectionsView.as_view(), name="socialaccount_connections"),
    path("github/login/", views.GitHubConnectView.as_view(), name="github_login"),
]
