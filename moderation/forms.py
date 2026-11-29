"""Moderation's forms: each action and its reason. The services check everything again."""

from django import forms

from . import strings
from .models import ModerationAction
from .services import DURATIONS


def reason_field() -> forms.CharField:
    return forms.CharField(
        label=strings.REASON_LABEL,
        help_text=strings.REASON_HELP,
        max_length=ModerationAction.REASON_MAX,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={
            "required": strings.REASON_REQUIRED,
            "max_length": strings.REASON_TOO_LONG.format(
                limit=ModerationAction.REASON_MAX, count="%(show_value)d"
            ),
        },
    )


class ContentActionForm(forms.Form):
    """Hide, remove, restore or dismiss: only the actions open to this content (`actions`)."""

    action = forms.ChoiceField(
        label=strings.ACT_LABEL,
        widget=forms.RadioSelect,
        error_messages={
            "required": strings.REFUSED_UNKNOWN_ACTION,
            "invalid_choice": strings.REFUSED_UNKNOWN_ACTION,
        },
    )
    reason = reason_field()

    def __init__(self, *args, actions: list[str], **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["action"].choices = [
            (action, f"{strings.ACTIONS[action][0]}: {strings.ACTIONS[action][1]}")
            for action in actions
        ]


class WarnForm(forms.Form):
    reason = reason_field()


class RestrictForm(forms.Form):
    duration = forms.ChoiceField(
        label=strings.DURATION_LABEL,
        choices=[(value, label) for value, (label, _) in DURATIONS.items()],
        initial="week",
        error_messages={
            "required": strings.REFUSED_UNKNOWN_DURATION,
            "invalid_choice": strings.REFUSED_UNKNOWN_DURATION,
        },
    )
    reason = reason_field()


class LiftForm(forms.Form):
    reason = reason_field()
