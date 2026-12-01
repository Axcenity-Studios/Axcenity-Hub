"""The forum's forms: a post's title, body and attachments; a comment."""

from django import forms
from django.core.exceptions import ValidationError

from . import attachments, strings
from .models import Comment, ForumPost


class AttachmentsInput(forms.FileInput):
    """A file input that sends every file chosen."""

    allow_multiple_selected = True


class AttachmentsField(forms.FileField):
    """Optional photos and text files: up to attachments.PER_POST, each checked and made
    ready here (attachments.prepare), so the cleaned value is a list of
    attachments.Prepared and a refused file is a form error naming it, never a failed save."""

    def __init__(self, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("label", strings.ATTACHMENTS_LABEL)
        kwargs.setdefault("help_text", strings.ATTACHMENTS_HELP.format(count=attachments.PER_POST))
        kwargs.setdefault(
            "widget", AttachmentsInput(attrs={"accept": attachments.ACCEPT, "multiple": True})
        )
        super().__init__(**kwargs)

    def clean(self, data, initial=None) -> list:
        files = (
            [f for f in data if f] if isinstance(data, (list, tuple)) else [data] if data else []
        )
        if len(files) > attachments.PER_POST:
            raise ValidationError(
                strings.ATTACHMENTS_TOO_MANY.format(limit=attachments.PER_POST), "too_many"
            )
        errors, prepared = [], []
        for upload in files:
            try:
                prepared.append(attachments.prepare(super().clean(upload, initial)))
            except ValidationError as error:
                errors.extend(error.error_list)
        if errors:
            raise ValidationError(errors)
        return prepared


class PostForm(forms.ModelForm):
    """A post's title and body (leading and trailing spaces dropped; blank is refused), and
    its attachments. Editing a post that has some (`post`) adds Remove boxes for them; the
    service keeps the total at attachments.PER_POST."""

    attachments = AttachmentsField()

    def __init__(self, *args, post: ForumPost | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        current = list(post.attachments.all()) if post is not None and post.pk else []
        if current:
            self.fields["remove"] = forms.TypedMultipleChoiceField(
                label=strings.REMOVE_LABEL,
                help_text=strings.REMOVE_HELP,
                required=False,
                coerce=int,
                choices=[(a.pk, a.name) for a in current],
                widget=forms.CheckboxSelectMultiple,
            )

    class Meta:
        model = ForumPost
        fields = ["title", "body"]
        labels = {"title": strings.TITLE_LABEL, "body": strings.BODY_LABEL}
        help_texts = {"title": strings.TITLE_HELP, "body": strings.BODY_HELP}
        widgets = {
            "title": forms.TextInput(attrs={"autocomplete": "off"}),
            "body": forms.Textarea(attrs={"rows": 10}),
        }
        error_messages = {
            "title": {"required": strings.TITLE_REQUIRED, "max_length": strings.TITLE_TOO_LONG},
            "body": {"required": strings.BODY_REQUIRED, "max_length": strings.BODY_TOO_LONG},
        }


class CommentForm(forms.ModelForm):
    """A comment's body (trimmed; blank is refused)."""

    class Meta:
        model = Comment
        fields = ["body"]
        labels = {"body": strings.COMMENT_LABEL}
        help_texts = {"body": strings.COMMENT_HELP}
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}
        error_messages = {
            "body": {"required": strings.COMMENT_REQUIRED, "max_length": strings.COMMENT_TOO_LONG}
        }
