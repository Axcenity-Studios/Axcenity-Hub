from django import forms

from .models import ApiToken


class TokenForm(forms.Form):
    """A new token's name."""

    name = forms.CharField(
        max_length=ApiToken.NAME_MAX,
        label="Name",
        help_text="What it's for, so you can tell your tokens apart: “Editor on my laptop”.",
        error_messages={"required": "Give the token a name."},
    )
