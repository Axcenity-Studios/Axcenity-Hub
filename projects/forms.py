"""The project pages' forms."""

from django import forms

from .models import Project, Review, Role
from .strings import (
    INVITE_USERNAMES_HELP,
    REVIEW_BODY_HELP,
    REVIEW_BODY_LABEL,
    REVIEW_BODY_REQUIRED,
    REVIEW_SCORE_HELP,
    REVIEW_SCORE_LABEL,
    REVIEW_SCORE_REQUIRED,
    REVIEW_STAR,
    REVIEW_TOO_LONG,
    ROLES,
    STEPS,
)

WORDS = STEPS["repository"]


class ProjectForm(forms.ModelForm):
    """A project's name, description and whether it's public: an Owner's form (the model
    checks the name's rules)."""

    class Meta:
        model = Project
        fields = ["name", "description", "is_public"]
        labels = {"is_public": "Public"}
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class DescriptionForm(forms.ModelForm):
    """The description alone: what a Maintainer may change (renaming is an Owner's)."""

    class Meta:
        model = Project
        fields = ["description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


ROLE_CHOICES = [(role.value, ROLES[role.value]) for role in Role]


class InviteForm(forms.Form):
    """Who to invite, by Hub username (several, comma-separated), and in which role. Only
    rendered: the view reads every `username` value sent (projects.js sends one per chosen
    member) through teams.parse_usernames."""

    username = forms.CharField(
        max_length=2000,
        required=False,  # the chips' hidden inputs may carry every username; the view checks
        label="Usernames",
        help_text=INVITE_USERNAMES_HELP,
        # projects.js turns this into a combobox listing matching members as you type.
        widget=forms.TextInput(
            attrs={
                "autocomplete": "off",
                "spellcheck": "false",
                "autocapitalize": "none",
                "data-member-search": "",
            }
        ),
    )
    role = forms.ChoiceField(choices=ROLE_CHOICES, initial=Role.VIEWER.value, label="Role")


class RoleForm(forms.Form):
    """A member's new role."""

    role = forms.ChoiceField(choices=ROLE_CHOICES, label="Role")


class LinkRepositoryForm(forms.Form):
    """The repository to link, as owner/name or its GitHub address."""

    repository = forms.CharField(
        max_length=200,
        label=WORDS["field"],
        help_text=WORDS["help"],
        widget=forms.TextInput(
            attrs={
                "placeholder": WORDS["placeholder"],
                "autocomplete": "off",
                "spellcheck": "false",
            }
        ),
    )


class ReviewForm(forms.Form):
    """A review: 1 to 5 stars and the words. projects.reviews checks them again."""

    score = forms.TypedChoiceField(
        label=REVIEW_SCORE_LABEL,
        help_text=REVIEW_SCORE_HELP,
        choices=[(score, REVIEW_STAR[score]) for score in Review.SCORES],
        coerce=int,
        widget=forms.RadioSelect,
        error_messages={
            "required": REVIEW_SCORE_REQUIRED,
            "invalid_choice": REVIEW_SCORE_REQUIRED,
        },
    )
    body = forms.CharField(
        label=REVIEW_BODY_LABEL,
        help_text=REVIEW_BODY_HELP,
        max_length=Review.BODY_MAX,
        widget=forms.Textarea(attrs={"rows": 5}),
        error_messages={"required": REVIEW_BODY_REQUIRED, "max_length": REVIEW_TOO_LONG},
    )
