"""Moderation's forms: each action and its reason. The services check everything again."""

from django import forms

from reports.models import Report

from . import strings
from .models import ModerationAction
from .services import DURATIONS

# A warning's note leaves room for its reason's label in the log's 1,000 characters.
NOTE_MAX = 900


def reason_field(label: str = strings.REASON_LABEL, required: bool = True) -> forms.CharField:
    return forms.CharField(
        label=label,
        help_text=strings.REASON_HELP,
        required=required,
        max_length=ModerationAction.REASON_MAX,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={
            "required": strings.REASON_REQUIRED,
            "max_length": strings.REASON_TOO_LONG.format(
                limit=ModerationAction.REASON_MAX, count="%(show_value)d"
            ),
        },
    )


def warning_fields(required: bool) -> dict[str, forms.Field]:
    """A warning's reason (from the report reasons' menu) and an optional note."""
    return {
        "warn_reason": forms.ChoiceField(
            label=strings.WARN_REASON_LABEL,
            required=required,
            choices=[("", strings.WARN_REASON_CHOOSE), *Report.Reason.choices],
            error_messages={
                "required": strings.WARN_REASON_REQUIRED,
                "invalid_choice": strings.WARN_REASON_REQUIRED,
            },
        ),
        "warn_note": forms.CharField(
            label=strings.WARN_NOTE_LABEL,
            help_text=strings.WARN_NOTE_HELP,
            required=False,
            max_length=NOTE_MAX,
            widget=forms.Textarea(attrs={"rows": 2}),
            error_messages={"max_length": strings.WARN_NOTE_TOO_LONG},
        ),
    }


def clean_warning(form, cleaned: dict) -> None:
    """Check a warning's reason and note, and put its text for the log in `warning`."""
    code, note = cleaned.get("warn_reason") or "", cleaned.get("warn_note") or ""
    if not code:
        if "warn_reason" not in form.errors:
            form.add_error("warn_reason", strings.WARN_REASON_REQUIRED)
        return
    if code == Report.Reason.OTHER and not note:
        form.add_error("warn_note", strings.WARN_NOTE_REQUIRED)
        return
    label = Report.Reason(code).label
    cleaned["warning"] = strings.WARNING_TEXT.format(reason=label, note=note) if note else label


class ContentActionForm(forms.Form):
    """Hide, remove, restore or dismiss (only the actions open to this content: `actions`),
    and, when the author may be warned (`can_warn`), "Also warn the author" with a reason
    from the menu and a note. At least one of the two; an action needs its reason."""

    action = forms.ChoiceField(
        label=strings.ACT_LABEL,
        required=False,
        widget=forms.RadioSelect,
        error_messages={"invalid_choice": strings.REFUSED_UNKNOWN_ACTION},
    )
    reason = reason_field(strings.ACT_REASON_LABEL, required=False)

    def __init__(self, *args, actions: list[str], can_warn: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["action"].choices = [(action, strings.ACTIONS[action][0]) for action in actions]
        self.can_warn = can_warn
        if can_warn:
            self.fields["warn"] = forms.BooleanField(label=strings.WARN_TOGGLE, required=False)
            self.fields.update(warning_fields(required=False))

    def clean(self):
        cleaned = super().clean()
        action, warn = cleaned.get("action"), self.can_warn and cleaned.get("warn")
        if not action and not warn:
            if "action" not in self.errors:
                raise forms.ValidationError(strings.ACT_CHOOSE, "nothing")
            return cleaned
        if action and not (cleaned.get("reason") or "").strip() and "reason" not in self.errors:
            self.add_error("reason", strings.REASON_REQUIRED)
        if warn:
            clean_warning(self, cleaned)
        return cleaned


class WarnForm(forms.Form):
    """A warning on a member's page: a reason from the menu and an optional note."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.update(warning_fields(required=True))

    def clean(self):
        cleaned = super().clean()
        clean_warning(self, cleaned)
        return cleaned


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
