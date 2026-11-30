"""Forms for the library's own pages, the Toolbox Settings page's download defaults, and the
DaisyUI input styling the pack forms share."""

from collections.abc import Mapping

from django import forms
from django.http import QueryDict

from accounts.models import DownloadPreferences

from .files import MAP_CHOICES, MAP_KEYS
from .models import STATUS_REASON_MAX_LENGTH, SavedAsset, StatusChange

# The download defaults a member can change, in the Settings page's order.
PREFERENCE_FIELDS = (
    "resolution",
    "texture_format",
    "hdri_format",
    "model_format",
    "sound_format",
    "maps",
)

# Notes are free text; this keeps one entry's notes to a sensible size.
NOTES_MAX_LENGTH = 10_000
# The parts of an entry its owner reviews: everything else comes from the Asset.
REVIEW_FIELDS = ("status", "rating", "notes")
# Short enough for the drawer's status line, whatever the bad value was.
RATING_ERROR = "Choose a rating from 1 to 5."


class ReviewForm(forms.ModelForm):
    """A change to one entry's status, rating or notes, from the library drawer.

    Only the fields that were posted change: the others are checked at their
    stored values and saved untouched (save() writes `changed_fields` only),
    so a notes autosave and a status click never overwrite each other.
    """

    notes = forms.CharField(
        required=False,
        max_length=NOTES_MAX_LENGTH,
        strip=False,
        error_messages={"max_length": f"Notes can be up to {NOTES_MAX_LENGTH:,} characters."},
    )

    class Meta:
        model = SavedAsset
        fields = REVIEW_FIELDS
        error_messages = {
            "rating": {
                "invalid": RATING_ERROR,
                "min_value": RATING_ERROR,
                "max_value": RATING_ERROR,
            },
            "status": {"invalid_choice": "Choose one of the four statuses."},
        }

    def __init__(self, data: Mapping[str, str], *, instance: SavedAsset):
        self.changed_fields = [name for name in REVIEW_FIELDS if name in data]
        stored = {
            "status": instance.status,
            "rating": "" if instance.rating is None else str(instance.rating),
            "notes": instance.notes,
        }
        bound = {name: data[name] if name in data else stored[name] for name in REVIEW_FIELDS}
        # Browsers send a textarea's line breaks as CRLF; store them as typed (LF), so
        # the box's maxlength and NOTES_MAX_LENGTH count the same characters.
        bound["notes"] = bound["notes"].replace("\r\n", "\n")
        super().__init__(bound, instance=instance)

    @property
    def first_error(self) -> str:
        """The first problem with the posted values, as one sentence for the status line."""
        return next(iter(self.errors.values()))[0] if self.errors else ""

    def save(self, commit: bool = True, *, by=None) -> SavedAsset:
        """Write the posted fields only. A real status change is recorded as made
        by `by` on the website (SavedAsset.save_review)."""
        entry = super().save(commit=False)
        if commit:
            entry.save_review(self.changed_fields, by=by, via=StatusChange.Via.SITE)
        return entry


def clean_status_reason(value: str) -> tuple[str, str]:
    """A posted status reason, trimmed: (reason, error). The error is one sentence,
    or "" when the reason is fine."""
    reason = " ".join(value.split())
    if len(reason) > STATUS_REASON_MAX_LENGTH:
        return reason, f"A reason can be up to {STATUS_REASON_MAX_LENGTH} characters."
    return reason, ""


class StyledFieldsMixin:
    """Give every widget the DaisyUI input class."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "input w-full")


class DownloadPreferencesForm(forms.ModelForm):
    """A member's download defaults, from the Settings page.

    Like the drawer's forms, only the fields that were posted change (the
    rest are checked at their stored values), so each group of chips saves
    on its own. At least one map type must stay chosen.
    """

    maps = forms.MultipleChoiceField(
        choices=MAP_CHOICES,
        error_messages={
            "required": "Choose at least one map type.",
            "invalid_choice": "Choose map types from the list.",
        },
    )

    class Meta:
        model = DownloadPreferences
        fields = PREFERENCE_FIELDS
        error_messages = {
            name: {"invalid_choice": "Choose one of the options shown."}
            for name in PREFERENCE_FIELDS
            if name != "maps"
        }

    def __init__(self, data, *, instance: DownloadPreferences):
        # A form posts its map chips with a marker, so "none ticked" still counts as posted.
        posted_maps = "maps" in data or "maps_posted" in data
        self.changed_fields = [
            name for name in PREFERENCE_FIELDS if name in data or (name == "maps" and posted_maps)
        ]
        bound = QueryDict(mutable=True)
        for name in PREFERENCE_FIELDS:
            if name == "maps":
                bound.setlist("maps", data.getlist("maps") if posted_maps else instance.maps)
            else:
                bound[name] = data[name] if name in data else getattr(instance, name)
        super().__init__(bound, instance=instance)

    @property
    def first_error(self) -> str:
        """The first problem, as one sentence for the status line."""
        return next(iter(self.errors.values()))[0] if self.errors else ""

    def clean_maps(self) -> list[str]:
        chosen = set(self.cleaned_data["maps"])
        return [key for key in MAP_KEYS if key in chosen]

    def save(self, commit: bool = True) -> DownloadPreferences:
        preferences = super().save(commit=False)
        if commit:
            if preferences.pk:
                preferences.save(update_fields=self.changed_fields)
            else:
                preferences.save()
        return preferences
