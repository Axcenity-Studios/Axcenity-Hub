"""Token sign-in for the API: `Authorization: Token <key>`.

The only way into the API: there's no session sign-in, so the browser's cookies never
authenticate an API request and the API has nothing for CSRF to protect. A missing header is
anonymous (refused with a 401 by the default IsAuthenticated permission, with
`WWW-Authenticate: Token`); a wrong key, a revoked one, or an inactive member's is a 401.
"""

from rest_framework import authentication, exceptions

from . import tokens


class HashedTokenAuthentication(authentication.TokenAuthentication):
    """DRF's token header, checked against the stored digests (api.tokens)."""

    keyword = "Token"

    def authenticate_credentials(self, key: str):
        token = tokens.authenticate_key(key)
        if token is None:
            raise exceptions.AuthenticationFailed("Invalid token.")
        if not token.user.is_active:
            raise exceptions.AuthenticationFailed("Invalid token.")
        return token.user, token
