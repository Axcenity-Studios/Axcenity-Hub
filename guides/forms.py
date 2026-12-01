"""The guide form: its title, summary, topic, body and, for those who may, Official."""

from django import forms

from . import strings
from .models import Guide, Topic


def _trimmed(**kwargs) -> forms.CharField:
    return forms.CharField(strip=True, **kwargs)


class GuideForm(forms.Form):
    """A guide's words and topic. The `official` box is there only for a member who may
    publish official guides (`may_mark_official`); for anyone else it's left out, so a
    forged `official` field is ignored. The services check the rest again (`full_clean`)."""

    title = _trimmed(
        label=strings.TITLE_LABEL,
        help_text=strings.TITLE_HELP,
        max_length=Guide.TITLE_MAX,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
        error_messages={"required": strings.TITLE_REQUIRED, "max_length": strings.TITLE_TOO_LONG},
    )
    summary = _trimmed(
        label=strings.SUMMARY_LABEL,
        help_text=strings.SUMMARY_HELP,
        max_length=Guide.SUMMARY_MAX,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
        error_messages={
            "required": strings.SUMMARY_REQUIRED,
            "max_length": strings.SUMMARY_TOO_LONG,
        },
    )
    topic = forms.ChoiceField(
        label=strings.TOPIC_LABEL,
        choices=[("", "—"), *Topic.choices],
        error_messages={
            "required": strings.TOPIC_REQUIRED,
            "invalid_choice": strings.TOPIC_INVALID,
        },
    )
    body = _trimmed(
        label=strings.BODY_LABEL,
        help_text=strings.BODY_HELP,
        max_length=Guide.BODY_MAX,
        widget=forms.Textarea(attrs={"rows": 18, "spellcheck": "true", "class": "gd-body-field"}),
        error_messages={"required": strings.BODY_REQUIRED, "max_length": strings.BODY_TOO_LONG},
    )
    official = forms.BooleanField(
        label=strings.OFFICIAL_LABEL, help_text=strings.OFFICIAL_HELP, required=False
    )

    def __init__(self, *args, may_mark_official: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        if not may_mark_official:
            del self.fields["official"]

    @classmethod
    def initial_for(cls, guide: Guide) -> dict:
        """The form's values for editing `guide`."""
        return {
            "title": guide.title,
            "summary": guide.summary,
            "topic": guide.topic,
            "body": guide.body,
            "official": guide.official,
        }

    def clean_summary(self) -> str:
        summary = self.cleaned_data.get("summary", "")
        if "\n" in summary or "\r" in summary:
            raise forms.ValidationError(strings.SUMMARY_ONE_LINE, code="one_line")
        return summary
